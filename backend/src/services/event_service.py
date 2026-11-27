"""Event creation, discovery, ownership enforcement, and moderation."""

import uuid
from typing import Any

from ..repositories.dynamodb_repository import DynamoDBRepository
from ..utils.auth import AuthContext, require_roles
from ..utils.datetime_utils import utc_now_iso
from ..utils.exceptions import ForbiddenError, NotFoundError, ValidationError
from ..utils.validators import decode_next_token, encode_next_token, validate_event_payload


class EventService:
    def __init__(self, repo: DynamoDBRepository | None = None):
        self.repo = repo or DynamoDBRepository()

    def create_event(self, auth: AuthContext, payload: dict[str, Any]) -> dict[str, Any]:
        require_roles(auth, "ORGANIZER", "ADMIN")
        cleaned = validate_event_payload(payload, is_update=False)

        event_id = str(uuid.uuid4())
        now_iso = utc_now_iso()
        status = cleaned["status"]

        event_item = {
            "PK": f"EVENT#{event_id}",
            "SK": "METADATA",
            "entity_type": "EVENT",
            "event_id": event_id,
            "organizer_id": auth.user_id,
            "organizer_name": auth.name,
            **cleaned,
            "registered_count": 0,
            "attended_count": 0,
            "created_at": now_iso,
            "updated_at": now_iso,
            "GSI1PK": f"EVENTS#{status}",
            "GSI1SK": f"{cleaned['event_date']}#{event_id}",
            "GSI2PK": f"ORG#{auth.user_id}",
            "GSI2SK": f"{cleaned['event_date']}#{event_id}",
        }
        self.repo.put_event(event_item)
        return self._format_event(event_item)

    def update_event(self, auth: AuthContext, event_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        require_roles(auth, "ORGANIZER", "ADMIN")
        existing = self.repo.get_event(event_id)
        if not existing:
            raise NotFoundError("Event not found")
        self._assert_event_access(auth, existing)

        cleaned = validate_event_payload(payload, is_update=True)
        if not cleaned:
            raise ValidationError("No valid fields provided for update")

        new_capacity = cleaned.get("capacity", existing["capacity"])
        if int(new_capacity) < int(existing.get("registered_count", 0)):
            raise ValidationError("capacity cannot be less than current registered_count")

        merged = {**existing, **cleaned}
        if merged["end_time"] <= merged["start_time"]:
            raise ValidationError("end_time must be after start_time")

        merged["updated_at"] = utc_now_iso()
        merged["GSI1PK"] = f"EVENTS#{merged['status']}"
        merged["GSI1SK"] = f"{merged['event_date']}#{event_id}"
        merged["GSI2SK"] = f"{merged['event_date']}#{event_id}"

        self.repo.put_event(merged)
        return self._format_event(merged)

    def delete_event(self, auth: AuthContext, event_id: str) -> dict[str, Any]:
        require_roles(auth, "ORGANIZER", "ADMIN")
        existing = self.repo.get_event(event_id)
        if not existing:
            raise NotFoundError("Event not found")
        self._assert_event_access(auth, existing)

        self.repo.delete_event(event_id)
        return {"event_id": event_id, "deleted": True}

    def get_event(self, event_id: str, auth: AuthContext | None = None) -> dict[str, Any]:
        event = self.repo.get_event(event_id)
        if not event:
            raise NotFoundError("Event not found")
        if event["status"] != "PUBLISHED":
            if not auth or (auth.role != "ADMIN" and event["organizer_id"] != auth.user_id):
                raise NotFoundError("Event not found")
        return self._format_event(event)

    def list_public_events(
        self,
        category: str | None = None,
        search: str | None = None,
        limit: int = 20,
        next_token: str | None = None,
    ) -> dict[str, Any]:
        start_key = decode_next_token(next_token)
        res = self.repo.list_events_by_status("PUBLISHED", limit=limit, exclusive_start_key=start_key)
        items = [self._format_event(e) for e in res.get("Items", [])]

        if category and category.upper() != "ALL":
            cat_upper = category.upper()
            items = [e for e in items if e["category"] == cat_upper]
        if search and search.strip():
            q = search.strip().lower()
            items = [
                e
                for e in items
                if q in e["title"].lower()
                or q in e["description"].lower()
                or q in e["venue"].lower()
            ]

        return {
            "items": items,
            "next_token": encode_next_token(res.get("LastEvaluatedKey")),
        }

    def list_organizer_events(
        self, auth: AuthContext, limit: int = 50, next_token: str | None = None
    ) -> dict[str, Any]:
        require_roles(auth, "ORGANIZER", "ADMIN")
        start_key = decode_next_token(next_token)
        res = self.repo.list_events_by_organizer(auth.user_id, limit=limit, exclusive_start_key=start_key)
        items = [self._format_event(e) for e in res.get("Items", [])]
        return {
            "items": items,
            "next_token": encode_next_token(res.get("LastEvaluatedKey")),
        }

    def list_all_events_admin(
        self, auth: AuthContext, status: str | None = None, limit: int = 50
    ) -> list[dict[str, Any]]:
        require_roles(auth, "ADMIN")
        statuses = [status.upper()] if status else ["PUBLISHED", "DRAFT", "CANCELLED", "COMPLETED"]
        all_items: list[dict[str, Any]] = []
        for st in statuses:
            res = self.repo.list_events_by_status(st, limit=limit)
            all_items.extend(self._format_event(e) for e in res.get("Items", []))
        all_items.sort(key=lambda x: x.get("event_date", ""), reverse=True)
        return all_items

    def moderate_event(self, auth: AuthContext, event_id: str, action: str) -> dict[str, Any]:
        require_roles(auth, "ADMIN")
        existing = self.repo.get_event(event_id)
        if not existing:
            raise NotFoundError("Event not found")

        action_upper = action.strip().upper()
        status_map = {
            "PUBLISH": "PUBLISHED",
            "UNPUBLISH": "DRAFT",
            "CANCEL": "CANCELLED",
            "COMPLETE": "COMPLETED",
        }
        if action_upper not in status_map:
            raise ValidationError("action must be PUBLISH, UNPUBLISH, CANCEL, or COMPLETE")

        new_status = status_map[action_upper]
        existing["status"] = new_status
        existing["GSI1PK"] = f"EVENTS#{new_status}"
        existing["updated_at"] = utc_now_iso()
        self.repo.put_event(existing)
        return self._format_event(existing)

    @staticmethod
    def _assert_event_access(auth: AuthContext, event: dict[str, Any]) -> None:
        if auth.role == "ADMIN":
            return
        if event.get("organizer_id") != auth.user_id:
            raise ForbiddenError("You can only manage events you created")

    @staticmethod
    def _format_event(item: dict[str, Any]) -> dict[str, Any]:
        cap = int(item.get("capacity", 0))
        reg = int(item.get("registered_count", 0))
        return {
            "event_id": item["event_id"],
            "title": item["title"],
            "short_description": item.get("short_description", ""),
            "description": item.get("description", ""),
            "category": item.get("category", "OTHER"),
            "organizer_id": item.get("organizer_id", ""),
            "organizer_name": item.get("organizer_name", ""),
            "venue": item.get("venue", ""),
            "event_date": item.get("event_date", ""),
            "start_time": item.get("start_time", ""),
            "end_time": item.get("end_time", ""),
            "registration_deadline": item.get("registration_deadline", ""),
            "capacity": cap,
            "registered_count": reg,
            "available_seats": max(0, cap - reg),
            "attended_count": int(item.get("attended_count", 0)),
            "poster_url": item.get("poster_url", ""),
            "department_restriction": item.get("department_restriction", ""),
            "contact_info": item.get("contact_info", ""),
            "featured": bool(item.get("featured", False)),
            "status": item.get("status", "DRAFT"),
            "created_at": item.get("created_at", ""),
            "updated_at": item.get("updated_at", ""),
        }

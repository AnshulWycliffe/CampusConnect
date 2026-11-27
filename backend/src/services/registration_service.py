"""Student registration, cancellation, and participant list export."""

import csv
import io
import secrets
import uuid
from typing import Any

from ..repositories.dynamodb_repository import DynamoDBRepository
from ..utils.auth import AuthContext, require_roles
from ..utils.datetime_utils import parse_iso_datetime, utc_now, utc_now_iso
from ..utils.exceptions import ConflictError, ForbiddenError, NotFoundError, ValidationError
from ..utils.validators import decode_next_token, encode_next_token
from .user_service import UserService


class RegistrationService:
    def __init__(self, repo: DynamoDBRepository | None = None):
        self.repo = repo or DynamoDBRepository()
        self.user_service = UserService(self.repo)

    def register_for_event(self, auth: AuthContext, event_id: str) -> dict[str, Any]:
        profile = self.user_service.get_or_create_profile(auth)
        event = self.repo.get_event(event_id)
        if not event:
            raise NotFoundError("Event not found")

        if event.get("status") != "PUBLISHED":
            raise ValidationError("Registrations are only open for published events", code="EVENT_NOT_PUBLISHED")

        now = utc_now()
        now_iso = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        deadline = parse_iso_datetime(event["registration_deadline"], "registration_deadline")
        if now > deadline:
            raise ValidationError("Registration deadline has passed", code="DEADLINE_PASSED")

        dept_restriction = (event.get("department_restriction") or "").strip()
        if dept_restriction:
            user_dept = (profile.get("department") or "").strip()
            if user_dept.lower() != dept_restriction.lower():
                raise ForbiddenError(
                    f"This event is restricted to the {dept_restriction} department",
                    code="DEPARTMENT_RESTRICTED",
                )

        if int(event.get("registered_count", 0)) >= int(event.get("capacity", 0)):
            raise ConflictError("Event has reached maximum capacity", code="EVENT_FULL")

        existing = self.repo.get_registration(event_id, auth.user_id)
        if existing and existing.get("registration_status") == "CONFIRMED":
            raise ConflictError("You are already registered for this event", code="DUPLICATE_REGISTRATION")

        registration_id = str(uuid.uuid4())
        # Opaque cryptographic ticket token (never encodes PII)
        ticket_id = secrets.token_urlsafe(32)

        registration_item = {
            "PK": f"EVENT#{event_id}",
            "SK": f"REG#{auth.user_id}",
            "entity_type": "REGISTRATION",
            "registration_id": registration_id,
            "event_id": event_id,
            "event_title": event["title"],
            "event_date": event["event_date"],
            "venue": event["venue"],
            "user_id": auth.user_id,
            "student_name": profile["name"],
            "student_email": profile["email"],
            "department": profile.get("department", ""),
            "ticket_id": ticket_id,
            "registration_status": "CONFIRMED",
            "attendance_status": "NOT_ATTENDED",
            "registered_at": now_iso,
            "GSI1PK": f"USER#{auth.user_id}",
            "GSI1SK": f"REG#{now_iso}#{event_id}",
            "GSI2PK": f"TICKET#{ticket_id}",
            "GSI2SK": f"EVENT#{event_id}",
        }
        lookup_item = {
            "PK": f"REGID#{registration_id}",
            "SK": "LOOKUP",
            "entity_type": "REG_LOOKUP",
            "registration_id": registration_id,
            "event_id": event_id,
            "user_id": auth.user_id,
        }

        self.repo.register_student_transact(event_id, registration_item, lookup_item, now_iso)
        return self._format_registration(registration_item)

    def cancel_registration(self, auth: AuthContext, event_id: str) -> dict[str, Any]:
        reg = self.repo.get_registration(event_id, auth.user_id)
        if not reg:
            raise NotFoundError("Registration not found")
        if reg.get("attendance_status") == "ATTENDED":
            raise ConflictError("Cannot cancel registration after check-in", code="ALREADY_CHECKED_IN")

        now_iso = utc_now_iso()
        self.repo.cancel_registration_transact(event_id, auth.user_id, now_iso)
        return {"event_id": event_id, "registration_status": "CANCELLED"}

    def list_my_registrations(
        self, auth: AuthContext, limit: int = 50, next_token: str | None = None
    ) -> dict[str, Any]:
        start_key = decode_next_token(next_token)
        res = self.repo.list_registrations_for_user(auth.user_id, limit=limit, exclusive_start_key=start_key)
        items = [self._format_registration(r) for r in res.get("Items", [])]
        return {
            "items": items,
            "next_token": encode_next_token(res.get("LastEvaluatedKey")),
        }

    def list_event_registrations(
        self,
        auth: AuthContext,
        event_id: str,
        search: str | None = None,
        limit: int = 100,
        next_token: str | None = None,
    ) -> dict[str, Any]:
        require_roles(auth, "ORGANIZER", "ADMIN")
        event = self.repo.get_event(event_id)
        if not event:
            raise NotFoundError("Event not found")
        if auth.role != "ADMIN" and event.get("organizer_id") != auth.user_id:
            raise ForbiddenError("You can only view participants for your own events")

        start_key = decode_next_token(next_token)
        res = self.repo.list_registrations_for_event(event_id, limit=limit, exclusive_start_key=start_key)
        items = [self._format_registration(r) for r in res.get("Items", [])]

        if search and search.strip():
            q = search.strip().lower()
            items = [
                r
                for r in items
                if q in r["student_name"].lower()
                or q in r["student_email"].lower()
                or q in r["department"].lower()
            ]

        return {
            "items": items,
            "next_token": encode_next_token(res.get("LastEvaluatedKey")),
        }

    def export_registrations_csv(self, auth: AuthContext, event_id: str) -> str:
        result = self.list_event_registrations(auth, event_id, limit=500)
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(
            [
                "Registration ID",
                "Student Name",
                "Email",
                "Department",
                "Registration Status",
                "Attendance Status",
                "Registered At",
                "Checked In At",
            ]
        )
        for reg in result["items"]:
            writer.writerow(
                [
                    reg["registration_id"],
                    reg["student_name"],
                    reg["student_email"],
                    reg["department"],
                    reg["registration_status"],
                    reg["attendance_status"],
                    reg["registered_at"],
                    reg.get("checked_in_at", ""),
                ]
            )
        return output.getvalue()

    @staticmethod
    def _format_registration(item: dict[str, Any]) -> dict[str, Any]:
        return {
            "registration_id": item["registration_id"],
            "event_id": item["event_id"],
            "event_title": item.get("event_title", ""),
            "event_date": item.get("event_date", ""),
            "venue": item.get("venue", ""),
            "user_id": item["user_id"],
            "student_name": item.get("student_name", ""),
            "student_email": item.get("student_email", ""),
            "department": item.get("department", ""),
            "ticket_id": item["ticket_id"],
            "registration_status": item.get("registration_status", "CONFIRMED"),
            "attendance_status": item.get("attendance_status", "NOT_ATTENDED"),
            "registered_at": item.get("registered_at", ""),
            "checked_in_at": item.get("checked_in_at", ""),
        }

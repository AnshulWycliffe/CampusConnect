"""Real-time analytics computed from DynamoDB event and registration records."""

from typing import Any

from ..repositories.dynamodb_repository import DynamoDBRepository
from ..utils.auth import AuthContext, require_roles
from ..utils.exceptions import ForbiddenError, NotFoundError


class AnalyticsService:
    def __init__(self, repo: DynamoDBRepository | None = None):
        self.repo = repo or DynamoDBRepository()

    def get_event_analytics(self, auth: AuthContext, event_id: str) -> dict[str, Any]:
        require_roles(auth, "ORGANIZER", "ADMIN")
        event = self.repo.get_event(event_id)
        if not event:
            raise NotFoundError("Event not found")
        if auth.role != "ADMIN" and event.get("organizer_id") != auth.user_id:
            raise ForbiddenError("You can only view analytics for your own events")

        regs = self.repo.list_registrations_for_event(event_id, limit=500).get("Items", [])
        confirmed = [r for r in regs if r.get("registration_status") == "CONFIRMED"]
        attended = [r for r in confirmed if r.get("attendance_status") == "ATTENDED"]
        cancelled = [r for r in regs if r.get("registration_status") == "CANCELLED"]

        capacity = int(event.get("capacity", 0))
        reg_count = len(confirmed)
        att_count = len(attended)

        dept_breakdown: dict[str, int] = {}
        for r in confirmed:
            dept = (r.get("department") or "Unspecified").strip() or "Unspecified"
            dept_breakdown[dept] = dept_breakdown.get(dept, 0) + 1

        return {
            "event_id": event_id,
            "title": event["title"],
            "capacity": capacity,
            "registered_count": reg_count,
            "attended_count": att_count,
            "cancelled_count": len(cancelled),
            "registration_percentage": round((reg_count / capacity * 100), 1) if capacity else 0.0,
            "attendance_percentage": round((att_count / reg_count * 100), 1) if reg_count else 0.0,
            "department_breakdown": dept_breakdown,
        }

    def get_organizer_overview(self, auth: AuthContext) -> dict[str, Any]:
        require_roles(auth, "ORGANIZER", "ADMIN")
        events = self.repo.list_events_by_organizer(auth.user_id, limit=100).get("Items", [])

        total_events = len(events)
        published_events = sum(1 for e in events if e.get("status") == "PUBLISHED")
        total_capacity = sum(int(e.get("capacity", 0)) for e in events)
        total_registrations = sum(int(e.get("registered_count", 0)) for e in events)
        total_attendees = sum(int(e.get("attended_count", 0)) for e in events)

        return {
            "total_events": total_events,
            "published_events": published_events,
            "total_registrations": total_registrations,
            "total_attendees": total_attendees,
            "registration_percentage": round((total_registrations / total_capacity * 100), 1) if total_capacity else 0.0,
            "attendance_percentage": round((total_attendees / total_registrations * 100), 1) if total_registrations else 0.0,
            "events": [
                {
                    "event_id": e["event_id"],
                    "title": e["title"],
                    "event_date": e["event_date"],
                    "status": e["status"],
                    "capacity": int(e.get("capacity", 0)),
                    "registered_count": int(e.get("registered_count", 0)),
                    "attended_count": int(e.get("attended_count", 0)),
                }
                for e in events
            ],
        }

    def get_admin_dashboard(self, auth: AuthContext) -> dict[str, Any]:
        require_roles(auth, "ADMIN")
        students = self.repo.list_users_by_role("STUDENT", limit=500).get("Items", [])
        organizers = self.repo.list_users_by_role("ORGANIZER", limit=500).get("Items", [])

        all_events: list[dict[str, Any]] = []
        for st in ("PUBLISHED", "DRAFT", "CANCELLED", "COMPLETED"):
            all_events.extend(self.repo.list_events_by_status(st, limit=200).get("Items", []))

        total_registrations = sum(int(e.get("registered_count", 0)) for e in all_events)
        total_attendance = sum(int(e.get("attended_count", 0)) for e in all_events)

        category_counts: dict[str, int] = {}
        for e in all_events:
            cat = e.get("category", "OTHER")
            category_counts[cat] = category_counts.get(cat, 0) + 1

        return {
            "total_students": len(students),
            "total_organizers": len(organizers),
            "total_events": len(all_events),
            "published_events": sum(1 for e in all_events if e.get("status") == "PUBLISHED"),
            "total_registrations": total_registrations,
            "total_attendance": total_attendance,
            "category_breakdown": category_counts,
        }

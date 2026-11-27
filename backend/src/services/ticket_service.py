"""Digital QR ticket retrieval with strict owner/staff authorization."""

from typing import Any

from ..repositories.dynamodb_repository import DynamoDBRepository
from ..utils.auth import AuthContext
from ..utils.exceptions import ForbiddenError, NotFoundError


class TicketService:
    def __init__(self, repo: DynamoDBRepository | None = None):
        self.repo = repo or DynamoDBRepository()

    def get_ticket_by_registration(self, auth: AuthContext, registration_id: str) -> dict[str, Any]:
        reg = self.repo.get_registration_by_id(registration_id)
        if not reg:
            raise NotFoundError("Ticket not found")

        event = self.repo.get_event(reg["event_id"])
        is_owner = reg["user_id"] == auth.user_id
        is_admin = auth.role == "ADMIN"
        is_event_organizer = bool(event and event.get("organizer_id") == auth.user_id)

        if not (is_owner or is_admin or is_event_organizer):
            raise ForbiddenError("You are not authorized to view this ticket")

        ticket_id = reg["ticket_id"]
        return {
            "registration_id": reg["registration_id"],
            "event_id": reg["event_id"],
            "event_title": event["title"] if event else reg.get("event_title", ""),
            "event_date": event["event_date"] if event else reg.get("event_date", ""),
            "start_time": event.get("start_time", "") if event else "",
            "end_time": event.get("end_time", "") if event else "",
            "venue": event["venue"] if event else reg.get("venue", ""),
            "student_name": reg.get("student_name", ""),
            "registration_status": reg.get("registration_status", "CONFIRMED"),
            "attendance_status": reg.get("attendance_status", "NOT_ATTENDED"),
            "ticket_id": ticket_id,
            "ticket_short_code": f"CC-{ticket_id[:8].upper()}",
            # QR payload contains ONLY the opaque ticket token
            "qr_payload": ticket_id,
        }

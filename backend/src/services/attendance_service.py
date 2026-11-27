"""QR attendance validation, atomic check-in, and attendance reporting."""

import csv
import io
from typing import Any

from ..repositories.dynamodb_repository import DynamoDBRepository
from ..utils.auth import AuthContext, require_roles
from ..utils.datetime_utils import utc_now_iso
from ..utils.exceptions import ConflictError, ForbiddenError, NotFoundError, ValidationError


class AttendanceService:
    def __init__(self, repo: DynamoDBRepository | None = None):
        self.repo = repo or DynamoDBRepository()

    def validate_and_check_in(self, auth: AuthContext, event_id: str, ticket_id: str) -> dict[str, Any]:
        """Validate QR ticket against selected event and atomically record attendance."""
        require_roles(auth, "ORGANIZER", "ADMIN")
        if not event_id or not ticket_id:
            raise ValidationError("event_id and ticket_id are required")

        event = self.repo.get_event(event_id)
        if not event:
            raise NotFoundError("Event not found")

        if auth.role != "ADMIN" and event.get("organizer_id") != auth.user_id:
            return {
                "status": "UNAUTHORIZED",
                "message": "You are not authorized to scan tickets for this event",
                "valid": False,
            }

        reg = self.repo.get_registration_by_ticket(ticket_id.strip())
        if not reg:
            return {
                "status": "INVALID_TICKET",
                "message": "Ticket not found or invalid QR code",
                "valid": False,
            }

        if reg["event_id"] != event_id:
            return {
                "status": "WRONG_EVENT",
                "message": "This ticket belongs to a different event",
                "valid": False,
            }

        if reg.get("registration_status") != "CONFIRMED":
            return {
                "status": "REGISTRATION_CANCELLED",
                "message": "This registration has been cancelled",
                "valid": False,
            }

        if reg.get("attendance_status") == "ATTENDED":
            return {
                "status": "ALREADY_CHECKED_IN",
                "message": f"Already checked in at {reg.get('checked_in_at', 'earlier')}",
                "valid": False,
                "participant": {
                    "student_name": reg.get("student_name", ""),
                    "department": reg.get("department", ""),
                    "checked_in_at": reg.get("checked_in_at", ""),
                },
            }

        now_iso = utc_now_iso()
        try:
            updated = self.repo.mark_attendance_transact(
                event_id=event_id,
                user_id=reg["user_id"],
                checked_in_by=auth.user_id,
                now_iso=now_iso,
            )
        except ConflictError:
            return {
                "status": "ALREADY_CHECKED_IN",
                "message": "Ticket was already checked in by another scanner",
                "valid": False,
            }

        return {
            "status": "ATTENDANCE_MARKED",
            "message": "Check-in successful",
            "valid": True,
            "participant": {
                "registration_id": updated["registration_id"],
                "student_name": updated.get("student_name", ""),
                "department": updated.get("department", ""),
                "checked_in_at": updated.get("checked_in_at", now_iso),
            },
        }

    def list_event_attendance(self, auth: AuthContext, event_id: str) -> dict[str, Any]:
        require_roles(auth, "ORGANIZER", "ADMIN")
        event = self.repo.get_event(event_id)
        if not event:
            raise NotFoundError("Event not found")
        if auth.role != "ADMIN" and event.get("organizer_id") != auth.user_id:
            raise ForbiddenError("You can only view attendance for your own events")

        res = self.repo.list_registrations_for_event(event_id, limit=500)
        items = res.get("Items", [])
        confirmed = [r for r in items if r.get("registration_status") == "CONFIRMED"]
        attended = [r for r in confirmed if r.get("attendance_status") == "ATTENDED"]

        return {
            "event_id": event_id,
            "event_title": event["title"],
            "total_registered": len(confirmed),
            "total_attended": len(attended),
            "attendance_rate": round((len(attended) / len(confirmed) * 100), 1) if confirmed else 0.0,
            "records": [
                {
                    "registration_id": r["registration_id"],
                    "student_name": r.get("student_name", ""),
                    "student_email": r.get("student_email", ""),
                    "department": r.get("department", ""),
                    "attendance_status": r.get("attendance_status", "NOT_ATTENDED"),
                    "checked_in_at": r.get("checked_in_at", ""),
                }
                for r in confirmed
            ],
        }

    def export_attendance_csv(self, auth: AuthContext, event_id: str) -> str:
        data = self.list_event_attendance(auth, event_id)
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Registration ID", "Student Name", "Email", "Department", "Attendance Status", "Checked In At"])
        for row in data["records"]:
            writer.writerow(
                [
                    row["registration_id"],
                    row["student_name"],
                    row["student_email"],
                    row["department"],
                    row["attendance_status"],
                    row["checked_in_at"],
                ]
            )
        return output.getvalue()

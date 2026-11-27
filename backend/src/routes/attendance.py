"""Attendance validation, reporting, and event analytics route handlers."""

from typing import Any

from ..services.analytics_service import AnalyticsService
from ..services.attendance_service import AttendanceService
from ..utils.auth import extract_auth_context
from ..utils.responses import csv_response, success_response

_attendance_service = AttendanceService()
_analytics_service = AnalyticsService()


def handle_validate_attendance(event: dict[str, Any], body: dict[str, Any]) -> dict[str, Any]:
    auth = extract_auth_context(event, required=True)
    event_id = str(body.get("event_id", "")).strip()
    ticket_id = str(body.get("ticket_id", "")).strip()
    result = _attendance_service.validate_and_check_in(auth, event_id=event_id, ticket_id=ticket_id)
    return success_response(result, result.get("message", "Validation processed"))


def handle_list_event_attendance(event: dict[str, Any], event_id: str) -> dict[str, Any]:
    auth = extract_auth_context(event, required=True)
    params = event.get("queryStringParameters") or {}
    if params.get("format") == "csv":
        csv_text = _attendance_service.export_attendance_csv(auth, event_id)
        return csv_response(csv_text, f"attendance-{event_id}.csv")

    data = _attendance_service.list_event_attendance(auth, event_id)
    return success_response(data, "Event attendance retrieved")


def handle_get_event_analytics(event: dict[str, Any], event_id: str) -> dict[str, Any]:
    auth = extract_auth_context(event, required=True)
    data = _analytics_service.get_event_analytics(auth, event_id)
    return success_response(data, "Event analytics retrieved")

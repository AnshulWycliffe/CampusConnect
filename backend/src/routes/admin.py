"""Admin governance and platform analytics route handlers."""

from typing import Any

from ..services.analytics_service import AnalyticsService
from ..services.event_service import EventService
from ..services.user_service import UserService
from ..utils.auth import extract_auth_context
from ..utils.responses import success_response

_analytics_service = AnalyticsService()
_user_service = UserService()
_event_service = EventService()


def handle_admin_dashboard(event: dict[str, Any]) -> dict[str, Any]:
    auth = extract_auth_context(event, required=True)
    data = _analytics_service.get_admin_dashboard(auth)
    return success_response(data, "Admin dashboard metrics retrieved")


def handle_list_organizers(event: dict[str, Any]) -> dict[str, Any]:
    auth = extract_auth_context(event, required=True)
    params = event.get("queryStringParameters") or {}
    organizers = _user_service.list_organizers(auth, next_token=params.get("next_token"))
    students = _user_service.list_students(auth, limit=100)
    return success_response(
        {"organizers": organizers["items"], "students": students, "next_token": organizers["next_token"]},
        "Organizers and users retrieved",
    )


def handle_approve_organizer(event: dict[str, Any], user_id: str) -> dict[str, Any]:
    auth = extract_auth_context(event, required=True)
    data = _user_service.approve_organizer(auth, user_id)
    return success_response(data, "Organizer approved")


def handle_suspend_organizer(event: dict[str, Any], user_id: str) -> dict[str, Any]:
    auth = extract_auth_context(event, required=True)
    data = _user_service.suspend_organizer(auth, user_id)
    return success_response(data, "Organizer suspended")


def handle_list_admin_events(event: dict[str, Any]) -> dict[str, Any]:
    auth = extract_auth_context(event, required=True)
    params = event.get("queryStringParameters") or {}
    items = _event_service.list_all_events_admin(auth, status=params.get("status"))
    return success_response({"items": items}, "Platform events retrieved")


def handle_moderate_event(event: dict[str, Any], event_id: str, body: dict[str, Any]) -> dict[str, Any]:
    auth = extract_auth_context(event, required=True)
    action = str(body.get("action", "")).strip()
    data = _event_service.moderate_event(auth, event_id, action)
    return success_response(data, "Event moderation applied")

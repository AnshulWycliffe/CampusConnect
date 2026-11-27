"""Event discovery and organizer event management route handlers."""

from typing import Any

from ..services.analytics_service import AnalyticsService
from ..services.event_service import EventService
from ..utils.auth import extract_auth_context
from ..utils.responses import success_response

_event_service = EventService()
_analytics_service = AnalyticsService()


def handle_list_public_events(event: dict[str, Any]) -> dict[str, Any]:
    params = event.get("queryStringParameters") or {}
    limit = min(max(int(params.get("limit", 20)), 1), 100)
    data = _event_service.list_public_events(
        category=params.get("category"),
        search=params.get("search"),
        limit=limit,
        next_token=params.get("next_token"),
    )
    return success_response(data, "Events retrieved")


def handle_get_event(event: dict[str, Any], event_id: str) -> dict[str, Any]:
    auth = extract_auth_context(event, required=False)
    data = _event_service.get_event(event_id, auth=auth)
    return success_response(data, "Event details retrieved")


def handle_create_event(event: dict[str, Any], body: dict[str, Any]) -> dict[str, Any]:
    auth = extract_auth_context(event, required=True)
    data = _event_service.create_event(auth, body)
    return success_response(data, "Event created", status_code=201)


def handle_update_event(event: dict[str, Any], event_id: str, body: dict[str, Any]) -> dict[str, Any]:
    auth = extract_auth_context(event, required=True)
    data = _event_service.update_event(auth, event_id, body)
    return success_response(data, "Event updated")


def handle_delete_event(event: dict[str, Any], event_id: str) -> dict[str, Any]:
    auth = extract_auth_context(event, required=True)
    data = _event_service.delete_event(auth, event_id)
    return success_response(data, "Event deleted")


def handle_list_organizer_events(event: dict[str, Any]) -> dict[str, Any]:
    auth = extract_auth_context(event, required=True)
    params = event.get("queryStringParameters") or {}
    limit = min(max(int(params.get("limit", 50)), 1), 100)
    data = _event_service.list_organizer_events(auth, limit=limit, next_token=params.get("next_token"))
    return success_response(data, "Organizer events retrieved")


def handle_get_organizer_analytics(event: dict[str, Any]) -> dict[str, Any]:
    auth = extract_auth_context(event, required=True)
    data = _analytics_service.get_organizer_overview(auth)
    return success_response(data, "Organizer analytics retrieved")

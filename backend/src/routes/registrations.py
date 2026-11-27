"""Registration and digital ticket route handlers."""

from typing import Any

from ..services.registration_service import RegistrationService
from ..services.ticket_service import TicketService
from ..utils.auth import extract_auth_context
from ..utils.responses import csv_response, success_response

_reg_service = RegistrationService()
_ticket_service = TicketService()


def handle_register(event: dict[str, Any], event_id: str) -> dict[str, Any]:
    auth = extract_auth_context(event, required=True)
    data = _reg_service.register_for_event(auth, event_id)
    return success_response(data, "Registration confirmed", status_code=201)


def handle_cancel_registration(event: dict[str, Any], event_id: str) -> dict[str, Any]:
    auth = extract_auth_context(event, required=True)
    data = _reg_service.cancel_registration(auth, event_id)
    return success_response(data, "Registration cancelled")


def handle_list_event_registrations(event: dict[str, Any], event_id: str) -> dict[str, Any]:
    auth = extract_auth_context(event, required=True)
    params = event.get("queryStringParameters") or {}
    if params.get("format") == "csv":
        csv_text = _reg_service.export_registrations_csv(auth, event_id)
        return csv_response(csv_text, f"registrations-{event_id}.csv")

    limit = min(max(int(params.get("limit", 100)), 1), 200)
    data = _reg_service.list_event_registrations(
        auth,
        event_id=event_id,
        search=params.get("search"),
        limit=limit,
        next_token=params.get("next_token"),
    )
    return success_response(data, "Event registrations retrieved")


def handle_list_my_registrations(event: dict[str, Any]) -> dict[str, Any]:
    auth = extract_auth_context(event, required=True)
    params = event.get("queryStringParameters") or {}
    limit = min(max(int(params.get("limit", 50)), 1), 100)
    data = _reg_service.list_my_registrations(auth, limit=limit, next_token=params.get("next_token"))
    return success_response(data, "User registrations retrieved")


def handle_get_ticket(event: dict[str, Any], registration_id: str) -> dict[str, Any]:
    auth = extract_auth_context(event, required=True)
    data = _ticket_service.get_ticket_by_registration(auth, registration_id)
    return success_response(data, "Digital ticket retrieved")

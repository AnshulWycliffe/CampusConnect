"""Main AWS Lambda entry point and HTTP API v2 router."""

import json
import re
from typing import Any

from .routes import admin, attendance, events, registrations, uploads, users
from .utils.exceptions import AppError, ValidationError
from .utils.responses import error_response, success_response


def _parse_body(event: dict[str, Any]) -> dict[str, Any]:
    raw = event.get("body")
    if not raw:
        return {}
    if isinstance(raw, dict):
        return raw
    try:
        parsed = json.loads(raw)
        if not isinstance(parsed, dict):
            raise ValidationError("Request body must be a JSON object")
        return parsed
    except json.JSONDecodeError as exc:
        raise ValidationError("Invalid JSON request body") from exc


def lambda_handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    """Route API Gateway HTTP API requests cleanly without leaking stack traces."""
    try:
        http_ctx = (event.get("requestContext") or {}).get("http") or {}
        method = (http_ctx.get("method") or event.get("httpMethod") or "GET").upper()
        path = (event.get("rawPath") or event.get("path") or "/").rstrip("/") or "/"

        if method == "OPTIONS":
            return success_response({}, "OK", status_code=200)

        if method == "GET" and path == "/health":
            return success_response({"status": "healthy", "service": "CampusConnect"}, "OK")

        # User routes
        if path == "/users/me":
            if method == "GET":
                return users.handle_get_me(event)
            if method == "PUT":
                return users.handle_update_me(event, _parse_body(event))

        if path == "/users/me/registrations" and method == "GET":
            return registrations.handle_list_my_registrations(event)

        # Public & Organizer Event routes
        if path == "/events":
            if method == "GET":
                return events.handle_list_public_events(event)
            if method == "POST":
                return events.handle_create_event(event, _parse_body(event))

        if path == "/organizer/events" and method == "GET":
            return events.handle_list_organizer_events(event)

        if path == "/organizer/analytics" and method == "GET":
            return events.handle_get_organizer_analytics(event)

        # Event-scoped routes
        m_event = re.fullmatch(r"/events/([^/]+)", path)
        if m_event:
            event_id = m_event.group(1)
            if method == "GET":
                return events.handle_get_event(event, event_id)
            if method == "PUT":
                return events.handle_update_event(event, event_id, _parse_body(event))
            if method == "DELETE":
                return events.handle_delete_event(event, event_id)

        m_reg = re.fullmatch(r"/events/([^/]+)/register", path)
        if m_reg:
            event_id = m_reg.group(1)
            if method == "POST":
                return registrations.handle_register(event, event_id)
            if method == "DELETE":
                return registrations.handle_cancel_registration(event, event_id)

        m_regs = re.fullmatch(r"/events/([^/]+)/registrations", path)
        if m_regs and method == "GET":
            return registrations.handle_list_event_registrations(event, m_regs.group(1))

        m_att = re.fullmatch(r"/events/([^/]+)/attendance", path)
        if m_att and method == "GET":
            return attendance.handle_list_event_attendance(event, m_att.group(1))

        m_ana = re.fullmatch(r"/events/([^/]+)/analytics", path)
        if m_ana and method == "GET":
            return attendance.handle_get_event_analytics(event, m_ana.group(1))

        # Ticket & Attendance validation
        m_ticket = re.fullmatch(r"/registrations/([^/]+)/ticket", path)
        if m_ticket and method == "GET":
            return registrations.handle_get_ticket(event, m_ticket.group(1))

        if path == "/attendance/validate" and method == "POST":
            return attendance.handle_validate_attendance(event, _parse_body(event))

        # Admin routes
        if path == "/admin/dashboard" and method == "GET":
            return admin.handle_admin_dashboard(event)

        if path == "/admin/organizers" and method == "GET":
            return admin.handle_list_organizers(event)

        m_approve = re.fullmatch(r"/admin/organizers/([^/]+)/approve", path)
        if m_approve and method == "POST":
            return admin.handle_approve_organizer(event, m_approve.group(1))

        m_suspend = re.fullmatch(r"/admin/organizers/([^/]+)/suspend", path)
        if m_suspend and method == "POST":
            return admin.handle_suspend_organizer(event, m_suspend.group(1))

        if path == "/admin/events" and method == "GET":
            return admin.handle_list_admin_events(event)

        m_mod = re.fullmatch(r"/admin/events/([^/]+)/moderate", path)
        if m_mod and method == "POST":
            return admin.handle_moderate_event(event, m_mod.group(1), _parse_body(event))

        # Upload routes
        if path == "/uploads/presigned-url" and method == "POST":
            return uploads.handle_presigned_upload(event, _parse_body(event))

        return error_response("NOT_FOUND", f"Route {method} {path} not found", status_code=404)

    except AppError as exc:
        return error_response(exc.code, exc.message, status_code=exc.status_code)
    except Exception:
        return error_response("INTERNAL_ERROR", "An unexpected error occurred", status_code=500)

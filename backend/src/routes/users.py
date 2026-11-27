"""User profile route handlers."""

from typing import Any

from ..services.user_service import UserService
from ..utils.auth import extract_auth_context
from ..utils.responses import success_response

_service = UserService()


def handle_get_me(event: dict[str, Any]) -> dict[str, Any]:
    auth = extract_auth_context(event, required=True)
    profile = _service.get_or_create_profile(auth)
    return success_response(profile, "User profile retrieved")


def handle_update_me(event: dict[str, Any], body: dict[str, Any]) -> dict[str, Any]:
    auth = extract_auth_context(event, required=True)
    profile = _service.update_own_profile(auth, body)
    return success_response(profile, "User profile updated")

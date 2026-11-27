"""JWT authentication context extraction and role-based authorization."""

from dataclasses import dataclass
from typing import Any

from .exceptions import ForbiddenError, UnauthorizedError

ROLE_PRECEDENCE = {"ADMIN": 3, "ORGANIZER": 2, "STUDENT": 1}


@dataclass(frozen=True)
class AuthContext:
    user_id: str
    email: str
    name: str
    groups: tuple[str, ...]
    role: str
    department: str = ""


def _parse_groups(raw_groups: Any) -> tuple[str, ...]:
    if not raw_groups:
        return ("STUDENT",)
    if isinstance(raw_groups, list):
        parsed = [str(g).strip().upper() for g in raw_groups if str(g).strip()]
    elif isinstance(raw_groups, str):
        cleaned = raw_groups.strip().strip("[]")
        parsed = [g.strip().upper() for g in cleaned.replace(",", " ").split() if g.strip()]
    else:
        parsed = []
    return tuple(parsed) if parsed else ("STUDENT",)


def _highest_role(groups: tuple[str, ...]) -> str:
    best = "STUDENT"
    best_rank = 1
    for grp in groups:
        rank = ROLE_PRECEDENCE.get(grp, 0)
        if rank > best_rank:
            best = grp
            best_rank = rank
    return best


def extract_auth_context(event: dict[str, Any], required: bool = True) -> AuthContext | None:
    """Derive authenticated identity strictly from verified API Gateway JWT claims."""
    request_context = event.get("requestContext") or {}
    authorizer = request_context.get("authorizer") or {}
    jwt_data = authorizer.get("jwt") or {}
    claims = jwt_data.get("claims") or authorizer.get("claims") or {}

    sub = claims.get("sub")
    if not sub:
        if required:
            raise UnauthorizedError("Missing or invalid authentication token")
        return None

    groups = _parse_groups(claims.get("cognito:groups"))
    role = _highest_role(groups)

    return AuthContext(
        user_id=str(sub),
        email=str(claims.get("email", "")),
        name=str(claims.get("name") or claims.get("email", "Campus User")),
        groups=groups,
        role=role,
        department=str(claims.get("custom:department", "")),
    )


def require_roles(auth: AuthContext, *allowed_roles: str) -> None:
    """Enforce that the authenticated user holds at least one allowed role."""
    allowed = {r.upper() for r in allowed_roles}
    if auth.role not in allowed and not any(g in allowed for g in auth.groups):
        raise ForbiddenError("You do not have permission to perform this action")

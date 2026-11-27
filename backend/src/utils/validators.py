"""Input validation, sanitization, and pagination token helpers."""

import base64
import json
from typing import Any

from .datetime_utils import parse_iso_datetime, validate_date_str, validate_time_str
from .exceptions import ValidationError

VALID_CATEGORIES = {
    "TECHNICAL",
    "CULTURAL",
    "SPORTS",
    "WORKSHOP",
    "SEMINAR",
    "HACKATHON",
    "CLUB",
    "OTHER",
}

VALID_EVENT_STATUSES = {"DRAFT", "PUBLISHED", "CANCELLED", "COMPLETED"}
ALLOWED_POSTER_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_POSTER_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB


def require_non_empty_str(data: dict[str, Any], key: str, max_len: int = 200) -> str:
    val = data.get(key)
    if not isinstance(val, str) or not val.strip():
        raise ValidationError(f"{key} is required")
    cleaned = val.strip()
    if len(cleaned) > max_len:
        raise ValidationError(f"{key} must be at most {max_len} characters")
    return cleaned


def optional_str(data: dict[str, Any], key: str, max_len: int = 2000, default: str = "") -> str:
    val = data.get(key)
    if val is None:
        return default
    if not isinstance(val, str):
        raise ValidationError(f"{key} must be a string")
    cleaned = val.strip()
    if len(cleaned) > max_len:
        raise ValidationError(f"{key} must be at most {max_len} characters")
    return cleaned


def validate_event_payload(payload: dict[str, Any], is_update: bool = False) -> dict[str, Any]:
    """Validate and normalize event creation/update fields."""
    if not isinstance(payload, dict):
        raise ValidationError("Request body must be a JSON object")

    cleaned: dict[str, Any] = {}

    if not is_update or "title" in payload:
        cleaned["title"] = require_non_empty_str(payload, "title", max_len=150)

    if not is_update or "short_description" in payload:
        cleaned["short_description"] = optional_str(payload, "short_description", max_len=300)

    if not is_update or "description" in payload:
        cleaned["description"] = require_non_empty_str(payload, "description", max_len=5000)

    if not is_update or "category" in payload:
        category = require_non_empty_str(payload, "category", max_len=40).upper()
        if category not in VALID_CATEGORIES:
            raise ValidationError(f"category must be one of: {', '.join(sorted(VALID_CATEGORIES))}")
        cleaned["category"] = category

    if not is_update or "venue" in payload:
        cleaned["venue"] = require_non_empty_str(payload, "venue", max_len=150)

    if not is_update or "event_date" in payload:
        cleaned["event_date"] = validate_date_str(payload.get("event_date", ""), "event_date")

    if not is_update or "start_time" in payload:
        cleaned["start_time"] = validate_time_str(payload.get("start_time", ""), "start_time")

    if not is_update or "end_time" in payload:
        cleaned["end_time"] = validate_time_str(payload.get("end_time", ""), "end_time")

    if "start_time" in cleaned and "end_time" in cleaned:
        if cleaned["end_time"] <= cleaned["start_time"]:
            raise ValidationError("end_time must be after start_time")

    if not is_update or "registration_deadline" in payload:
        dl = parse_iso_datetime(payload.get("registration_deadline", ""), "registration_deadline")
        cleaned["registration_deadline"] = dl.strftime("%Y-%m-%dT%H:%M:%SZ")

    if not is_update or "capacity" in payload:
        cap = payload.get("capacity")
        try:
            cap_int = int(cap)
        except (TypeError, ValueError) as exc:
            raise ValidationError("capacity must be an integer") from exc
        if cap_int < 1 or cap_int > 50000:
            raise ValidationError("capacity must be between 1 and 50000")
        cleaned["capacity"] = cap_int

    if "poster_url" in payload:
        cleaned["poster_url"] = optional_str(payload, "poster_url", max_len=1000)
    elif not is_update:
        cleaned["poster_url"] = ""

    if "department_restriction" in payload:
        cleaned["department_restriction"] = optional_str(payload, "department_restriction", max_len=100)
    elif not is_update:
        cleaned["department_restriction"] = ""

    if "contact_info" in payload:
        cleaned["contact_info"] = optional_str(payload, "contact_info", max_len=200)
    elif not is_update:
        cleaned["contact_info"] = ""

    if "featured" in payload:
        cleaned["featured"] = bool(payload.get("featured"))
    elif not is_update:
        cleaned["featured"] = False

    if "status" in payload:
        status = require_non_empty_str(payload, "status", max_len=20).upper()
        if status not in VALID_EVENT_STATUSES:
            raise ValidationError(f"status must be one of: {', '.join(sorted(VALID_EVENT_STATUSES))}")
        cleaned["status"] = status
    elif not is_update:
        cleaned["status"] = "DRAFT"

    return cleaned


def validate_upload_request(payload: dict[str, Any]) -> tuple[str, str, int]:
    if not isinstance(payload, dict):
        raise ValidationError("Request body must be a JSON object")
    filename = require_non_empty_str(payload, "filename", max_len=120)
    content_type = require_non_empty_str(payload, "content_type", max_len=60).lower()
    if content_type not in ALLOWED_POSTER_TYPES:
        raise ValidationError("content_type must be image/jpeg, image/png, or image/webp")
    try:
        file_size = int(payload.get("file_size", 0))
    except (TypeError, ValueError) as exc:
        raise ValidationError("file_size must be an integer") from exc
    if file_size <= 0 or file_size > MAX_POSTER_SIZE_BYTES:
        raise ValidationError("file_size must be between 1 byte and 5 MB")
    return filename, content_type, file_size


def encode_next_token(last_evaluated_key: dict[str, Any] | None) -> str | None:
    if not last_evaluated_key:
        return None
    raw = json.dumps(last_evaluated_key).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii")


def decode_next_token(token: str | None) -> dict[str, Any] | None:
    if not token:
        return None
    try:
        raw = base64.urlsafe_b64decode(token.encode("ascii"))
        parsed = json.loads(raw.decode("utf-8"))
        if not isinstance(parsed, dict):
            raise ValueError("Invalid key structure")
        return parsed
    except Exception as exc:
        raise ValidationError("Invalid pagination token") from exc

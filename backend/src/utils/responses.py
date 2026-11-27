"""Standardized JSON and CSV HTTP responses for API Gateway HTTP API."""

import json
from decimal import Decimal
from typing import Any

from .config import settings


class DecimalEncoder(json.JSONEncoder):
    """Convert DynamoDB Decimal values to int or float cleanly."""

    def default(self, obj: Any) -> Any:
        if isinstance(obj, Decimal):
            return int(obj) if obj % 1 == 0 else float(obj)
        return super().default(obj)


def _cors_headers() -> dict[str, str]:
    return {
        "Access-Control-Allow-Origin": settings.allowed_origin,
        "Access-Control-Allow-Headers": "Authorization,Content-Type",
        "Access-Control-Allow-Methods": "GET,POST,PUT,DELETE,OPTIONS",
    }


def success_response(
    data: Any = None,
    message: str = "Operation successful",
    status_code: int = 200,
) -> dict[str, Any]:
    body = {
        "success": True,
        "message": message,
        "data": data if data is not None else {},
    }
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            **_cors_headers(),
        },
        "body": json.dumps(body, cls=DecimalEncoder),
    }


def error_response(
    code: str,
    message: str,
    status_code: int = 400,
) -> dict[str, Any]:
    body = {
        "success": False,
        "error": {
            "code": code,
            "message": message,
        },
    }
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            **_cors_headers(),
        },
        "body": json.dumps(body, cls=DecimalEncoder),
    }


def csv_response(csv_content: str, filename: str) -> dict[str, Any]:
    return {
        "statusCode": 200,
        "headers": {
            "Content-Type": "text/csv; charset=utf-8",
            "Content-Disposition": f'attachment; filename="{filename}"',
            **_cors_headers(),
        },
        "body": csv_content,
    }

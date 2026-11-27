"""S3 presigned upload URL generation for authorized event posters."""

import os
import re
import uuid
from typing import Any

from ..utils.auth import extract_auth_context, require_roles
from ..utils.config import get_s3_client, settings
from ..utils.exceptions import AppError
from ..utils.responses import success_response
from ..utils.validators import validate_upload_request


def handle_presigned_upload(event: dict[str, Any], body: dict[str, Any]) -> dict[str, Any]:
    auth = extract_auth_context(event, required=True)
    require_roles(auth, "ORGANIZER", "ADMIN")

    filename, content_type, _ = validate_upload_request(body)
    bucket_name = settings.bucket_name
    if not bucket_name:
        raise AppError("Poster storage bucket is not configured", code="CONFIG_ERROR", status_code=500)

    ext = os.path.splitext(filename)[1].lower()
    safe_ext = ext if ext in {".jpg", ".jpeg", ".png", ".webp"} else ".png"
    safe_id = re.sub(r"[^a-zA-Z0-9_-]", "", auth.user_id)[:36]
    object_key = f"posters/{safe_id}/{uuid.uuid4()}{safe_ext}"

    s3 = get_s3_client()
    upload_url = s3.generate_presigned_url(
        ClientMethod="put_object",
        Params={
            "Bucket": bucket_name,
            "Key": object_key,
            "ContentType": content_type,
        },
        ExpiresIn=300,
    )
    read_url = s3.generate_presigned_url(
        ClientMethod="get_object",
        Params={"Bucket": bucket_name, "Key": object_key},
        ExpiresIn=604800,
    )

    return success_response(
        {
            "upload_url": upload_url,
            "poster_url": read_url,
            "object_key": object_key,
            "expires_in": 300,
        },
        "Presigned upload URL generated",
    )

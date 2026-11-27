"""User profile management and admin organizer governance."""

from typing import Any

from ..repositories.dynamodb_repository import DynamoDBRepository
from ..utils.auth import AuthContext, require_roles
from ..utils.config import get_cognito_client, settings
from ..utils.datetime_utils import utc_now_iso
from ..utils.exceptions import NotFoundError, ValidationError
from ..utils.validators import decode_next_token, encode_next_token, optional_str, require_non_empty_str


class UserService:
    def __init__(self, repo: DynamoDBRepository | None = None):
        self.repo = repo or DynamoDBRepository()

    def get_or_create_profile(self, auth: AuthContext) -> dict[str, Any]:
        existing = self.repo.get_user(auth.user_id)
        if existing:
            if auth.role in {"STUDENT", "ORGANIZER", "ADMIN"} and existing.get("role") != auth.role:
                now_iso = utc_now_iso()
                existing = self.repo.update_user_profile(
                    auth.user_id,
                    {
                        "role": auth.role,
                        "updated_at": now_iso,
                        "GSI1PK": f"ROLE#{auth.role}",
                        "GSI1SK": f"{existing.get('created_at', now_iso)}#{auth.user_id}",
                    },
                )
            return self._sanitize_user(existing)

        now_iso = utc_now_iso()
        # Default new users to STUDENT unless Cognito group already elevates them
        role = auth.role if auth.role in {"STUDENT", "ORGANIZER", "ADMIN"} else "STUDENT"
        user_item = {
            "PK": f"USER#{auth.user_id}",
            "SK": "PROFILE",
            "entity_type": "USER",
            "user_id": auth.user_id,
            "name": auth.name,
            "email": auth.email,
            "department": auth.department,
            "student_id": "",
            "role": role,
            "status": "ACTIVE",
            "created_at": now_iso,
            "updated_at": now_iso,
            "GSI1PK": f"ROLE#{role}",
            "GSI1SK": f"{now_iso}#{auth.user_id}",
        }
        self.repo.put_user_if_absent(user_item)
        created = self.repo.get_user(auth.user_id) or user_item
        return self._sanitize_user(created)

    def update_own_profile(self, auth: AuthContext, payload: dict[str, Any]) -> dict[str, Any]:
        self.get_or_create_profile(auth)
        if not isinstance(payload, dict):
            raise ValidationError("Request body must be a JSON object")

        updates: dict[str, Any] = {"updated_at": utc_now_iso()}
        if "name" in payload:
            updates["name"] = require_non_empty_str(payload, "name", max_len=100)
        if "department" in payload:
            updates["department"] = optional_str(payload, "department", max_len=100)
        if "student_id" in payload:
            updates["student_id"] = optional_str(payload, "student_id", max_len=50)

        updated = self.repo.update_user_profile(auth.user_id, updates)
        return self._sanitize_user(updated)

    def list_organizers(
        self, auth: AuthContext, limit: int = 50, next_token: str | None = None
    ) -> dict[str, Any]:
        require_roles(auth, "ADMIN")
        start_key = decode_next_token(next_token)
        org_res = self.repo.list_users_by_role("ORGANIZER", limit=limit, exclusive_start_key=start_key)
        items = [self._sanitize_user(u) for u in org_res.get("Items", [])]
        return {
            "items": items,
            "next_token": encode_next_token(org_res.get("LastEvaluatedKey")),
        }

    def list_students(self, auth: AuthContext, limit: int = 50) -> list[dict[str, Any]]:
        require_roles(auth, "ADMIN")
        res = self.repo.list_users_by_role("STUDENT", limit=limit)
        return [self._sanitize_user(u) for u in res.get("Items", [])]

    def approve_organizer(self, auth: AuthContext, target_user_id: str) -> dict[str, Any]:
        require_roles(auth, "ADMIN")
        user = self.repo.get_user(target_user_id)
        if not user:
            raise NotFoundError("User profile not found")

        now_iso = utc_now_iso()
        updated = self.repo.update_user_profile(
            target_user_id,
            {
                "role": "ORGANIZER",
                "status": "ACTIVE",
                "updated_at": now_iso,
                "GSI1PK": "ROLE#ORGANIZER",
                "GSI1SK": f"{user.get('created_at', now_iso)}#{target_user_id}",
            },
        )
        self._sync_cognito_group(target_user_id, add_group="ORGANIZER", enable_user=True)
        return self._sanitize_user(updated)

    def suspend_organizer(self, auth: AuthContext, target_user_id: str) -> dict[str, Any]:
        require_roles(auth, "ADMIN")
        user = self.repo.get_user(target_user_id)
        if not user:
            raise NotFoundError("User profile not found")

        now_iso = utc_now_iso()
        updated = self.repo.update_user_profile(
            target_user_id,
            {
                "status": "SUSPENDED",
                "updated_at": now_iso,
            },
        )
        self._sync_cognito_group(target_user_id, remove_group="ORGANIZER", enable_user=False)
        return self._sanitize_user(updated)

    @staticmethod
    def _sync_cognito_group(
        user_id: str,
        add_group: str | None = None,
        remove_group: str | None = None,
        enable_user: bool | None = None,
    ) -> None:
        pool_id = settings.cognito_user_pool_id
        if not pool_id:
            return
        client = get_cognito_client()
        try:
            if add_group:
                client.admin_add_user_to_group(UserPoolId=pool_id, Username=user_id, GroupName=add_group)
            if remove_group:
                client.admin_remove_user_from_group(UserPoolId=pool_id, Username=user_id, GroupName=remove_group)
            if enable_user is True:
                client.admin_enable_user(UserPoolId=pool_id, Username=user_id)
            elif enable_user is False:
                client.admin_disable_user(UserPoolId=pool_id, Username=user_id)
        except Exception:
            # DynamoDB state remains authoritative if Cognito user is not yet linked in local/mocked runs
            pass

    @staticmethod
    def _sanitize_user(item: dict[str, Any]) -> dict[str, Any]:
        return {
            "user_id": item.get("user_id", ""),
            "name": item.get("name", ""),
            "email": item.get("email", ""),
            "department": item.get("department", ""),
            "student_id": item.get("student_id", ""),
            "role": item.get("role", "STUDENT"),
            "status": item.get("status", "ACTIVE"),
            "created_at": item.get("created_at", ""),
            "updated_at": item.get("updated_at", ""),
        }

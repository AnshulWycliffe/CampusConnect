"""Single-table DynamoDB repository for CampusConnect."""

from typing import Any
from boto3.dynamodb.conditions import Key
from boto3.dynamodb.types import TypeSerializer
from botocore.exceptions import ClientError

from ..utils.config import get_dynamodb_client, get_table, settings
from ..utils.exceptions import ConflictError, NotFoundError

_serializer = TypeSerializer()


def _serialize_item(item: dict[str, Any]) -> dict[str, Any]:
    return {k: _serializer.serialize(v) for k, v in item.items()}


class DynamoDBRepository:
    """Encapsulates all DynamoDB single-table queries, writes, and transactions."""

    def get_user(self, user_id: str) -> dict[str, Any] | None:
        resp = get_table().get_item(Key={"PK": f"USER#{user_id}", "SK": "PROFILE"})
        return resp.get("Item")

    def put_user_if_absent(self, user_item: dict[str, Any]) -> None:
        try:
            get_table().put_item(
                Item=user_item,
                ConditionExpression="attribute_not_exists(PK)",
            )
        except ClientError as exc:
            if exc.response["Error"]["Code"] != "ConditionalCheckFailedException":
                raise

    def update_user_profile(self, user_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        expr_parts = []
        names: dict[str, str] = {}
        values: dict[str, Any] = {}
        for idx, (key, val) in enumerate(updates.items()):
            name_ph = f"#k{idx}"
            val_ph = f":v{idx}"
            names[name_ph] = key
            values[val_ph] = val
            expr_parts.append(f"{name_ph} = {val_ph}")

        resp = get_table().update_item(
            Key={"PK": f"USER#{user_id}", "SK": "PROFILE"},
            UpdateExpression="SET " + ", ".join(expr_parts),
            ExpressionAttributeNames=names,
            ExpressionAttributeValues=values,
            ConditionExpression="attribute_exists(PK)",
            ReturnValues="ALL_NEW",
        )
        return resp["Attributes"]

    def list_users_by_role(
        self, role: str, limit: int = 50, exclusive_start_key: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        kwargs: dict[str, Any] = {
            "IndexName": "GSI1",
            "KeyConditionExpression": Key("GSI1PK").eq(f"ROLE#{role.upper()}"),
            "Limit": limit,
            "ScanIndexForward": False,
        }
        if exclusive_start_key:
            kwargs["ExclusiveStartKey"] = exclusive_start_key
        return get_table().query(**kwargs)

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------
    def put_event(self, event_item: dict[str, Any]) -> None:
        get_table().put_item(Item=event_item)

    def get_event(self, event_id: str) -> dict[str, Any] | None:
        resp = get_table().get_item(Key={"PK": f"EVENT#{event_id}", "SK": "METADATA"})
        return resp.get("Item")

    def list_events_by_status(
        self, status: str, limit: int = 20, exclusive_start_key: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        kwargs: dict[str, Any] = {
            "IndexName": "GSI1",
            "KeyConditionExpression": Key("GSI1PK").eq(f"EVENTS#{status.upper()}"),
            "Limit": limit,
            "ScanIndexForward": True,
        }
        if exclusive_start_key:
            kwargs["ExclusiveStartKey"] = exclusive_start_key
        return get_table().query(**kwargs)

    def list_events_by_organizer(
        self, organizer_id: str, limit: int = 50, exclusive_start_key: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        kwargs: dict[str, Any] = {
            "IndexName": "GSI2",
            "KeyConditionExpression": Key("GSI2PK").eq(f"ORG#{organizer_id}"),
            "Limit": limit,
            "ScanIndexForward": False,
        }
        if exclusive_start_key:
            kwargs["ExclusiveStartKey"] = exclusive_start_key
        return get_table().query(**kwargs)

    def delete_event(self, event_id: str) -> None:
        try:
            get_table().delete_item(
                Key={"PK": f"EVENT#{event_id}", "SK": "METADATA"},
                ConditionExpression="attribute_exists(PK) AND registered_count = :zero",
                ExpressionAttributeValues={":zero": 0},
            )
        except ClientError as exc:
            code = exc.response["Error"]["Code"]
            if code == "ConditionalCheckFailedException":
                raise ConflictError(
                    "Cannot delete event with existing registrations; cancel it instead",
                    code="EVENT_HAS_REGISTRATIONS",
                ) from exc
            raise

    # ------------------------------------------------------------------
    # Registrations & Tickets
    # ------------------------------------------------------------------
    def get_registration(self, event_id: str, user_id: str) -> dict[str, Any] | None:
        resp = get_table().get_item(
            Key={"PK": f"EVENT#{event_id}", "SK": f"REG#{user_id}"}
        )
        return resp.get("Item")

    def get_registration_by_ticket(self, ticket_id: str) -> dict[str, Any] | None:
        resp = get_table().query(
            IndexName="GSI2",
            KeyConditionExpression=Key("GSI2PK").eq(f"TICKET#{ticket_id}"),
            Limit=1,
        )
        items = resp.get("Items", [])
        return items[0] if items else None

    def get_registration_by_id(self, registration_id: str) -> dict[str, Any] | None:
        lookup_resp = get_table().get_item(
            Key={"PK": f"REGID#{registration_id}", "SK": "LOOKUP"}
        )
        lookup = lookup_resp.get("Item")
        if not lookup:
            return None
        return self.get_registration(lookup["event_id"], lookup["user_id"])

    def list_registrations_for_event(
        self, event_id: str, limit: int = 100, exclusive_start_key: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        kwargs: dict[str, Any] = {
            "KeyConditionExpression": Key("PK").eq(f"EVENT#{event_id}") & Key("SK").begins_with("REG#"),
            "Limit": limit,
        }
        if exclusive_start_key:
            kwargs["ExclusiveStartKey"] = exclusive_start_key
        return get_table().query(**kwargs)

    def list_registrations_for_user(
        self, user_id: str, limit: int = 50, exclusive_start_key: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        kwargs: dict[str, Any] = {
            "IndexName": "GSI1",
            "KeyConditionExpression": Key("GSI1PK").eq(f"USER#{user_id}") & Key("GSI1SK").begins_with("REG#"),
            "Limit": limit,
            "ScanIndexForward": False,
        }
        if exclusive_start_key:
            kwargs["ExclusiveStartKey"] = exclusive_start_key
        return get_table().query(**kwargs)

    def register_student_transact(
        self,
        event_id: str,
        registration_item: dict[str, Any],
        lookup_item: dict[str, Any],
        now_iso: str,
    ) -> None:
        """Atomically verify event state/capacity, prevent duplicates, and create registration."""
        client = get_dynamodb_client()
        table_name = settings.table_name
        try:
            client.transact_write_items(
                TransactItems=[
                    {
                        "Update": {
                            "TableName": table_name,
                            "Key": _serialize_item({"PK": f"EVENT#{event_id}", "SK": "METADATA"}),
                            "UpdateExpression": "SET registered_count = registered_count + :one",
                            "ConditionExpression": (
                                "attribute_exists(PK) AND #st = :published "
                                "AND registered_count < #cap "
                                "AND registration_deadline >= :now"
                            ),
                            "ExpressionAttributeNames": {"#st": "status", "#cap": "capacity"},
                            "ExpressionAttributeValues": _serialize_item(
                                {
                                    ":one": 1,
                                    ":published": "PUBLISHED",
                                    ":now": now_iso,
                                }
                            ),
                        }
                    },
                    {
                        "Put": {
                            "TableName": table_name,
                            "Item": _serialize_item(registration_item),
                            "ConditionExpression": "attribute_not_exists(PK) AND attribute_not_exists(SK)",
                        }
                    },
                    {
                        "Put": {
                            "TableName": table_name,
                            "Item": _serialize_item(lookup_item),
                            "ConditionExpression": "attribute_not_exists(PK)",
                        }
                    },
                ]
            )
        except ClientError as exc:
            if exc.response["Error"]["Code"] == "TransactionCanceledException":
                reasons = exc.response.get("CancellationReasons", [])
                if len(reasons) > 1 and reasons[1].get("Code") == "ConditionalCheckFailed":
                    raise ConflictError("You are already registered for this event", code="DUPLICATE_REGISTRATION") from exc
                raise ConflictError(
                    "Registration failed: event may be full, closed, or unpublished",
                    code="REGISTRATION_UNAVAILABLE",
                ) from exc
            raise

    def cancel_registration_transact(self, event_id: str, user_id: str, now_iso: str) -> None:
        """Atomically mark registration CANCELLED and decrement event registered_count."""
        client = get_dynamodb_client()
        table_name = settings.table_name
        try:
            client.transact_write_items(
                TransactItems=[
                    {
                        "Update": {
                            "TableName": table_name,
                            "Key": _serialize_item({"PK": f"EVENT#{event_id}", "SK": f"REG#{user_id}"}),
                            "UpdateExpression": "SET registration_status = :cancelled, cancelled_at = :now",
                            "ConditionExpression": (
                                "attribute_exists(PK) AND registration_status = :confirmed "
                                "AND attendance_status = :not_attended"
                            ),
                            "ExpressionAttributeValues": _serialize_item(
                                {
                                    ":cancelled": "CANCELLED",
                                    ":confirmed": "CONFIRMED",
                                    ":not_attended": "NOT_ATTENDED",
                                    ":now": now_iso,
                                }
                            ),
                        }
                    },
                    {
                        "Update": {
                            "TableName": table_name,
                            "Key": _serialize_item({"PK": f"EVENT#{event_id}", "SK": "METADATA"}),
                            "UpdateExpression": "SET registered_count = registered_count - :one",
                            "ConditionExpression": "registered_count > :zero",
                            "ExpressionAttributeValues": _serialize_item({":one": 1, ":zero": 0}),
                        }
                    },
                ]
            )
        except ClientError as exc:
            if exc.response["Error"]["Code"] == "TransactionCanceledException":
                raise ConflictError(
                    "Cannot cancel registration (already cancelled, checked in, or not found)",
                    code="CANCELLATION_FAILED",
                ) from exc
            raise

    # ------------------------------------------------------------------
    # Attendance
    # ------------------------------------------------------------------
    def mark_attendance_transact(
        self, event_id: str, user_id: str, checked_in_by: str, now_iso: str
    ) -> dict[str, Any]:
        """Atomically mark attendance on registration and increment event attended_count."""
        client = get_dynamodb_client()
        table_name = settings.table_name
        try:
            client.transact_write_items(
                TransactItems=[
                    {
                        "Update": {
                            "TableName": table_name,
                            "Key": _serialize_item({"PK": f"EVENT#{event_id}", "SK": f"REG#{user_id}"}),
                            "UpdateExpression": (
                                "SET attendance_status = :attended, "
                                "checked_in_at = :now, "
                                "checked_in_by = :scanner"
                            ),
                            "ConditionExpression": (
                                "attribute_exists(PK) AND registration_status = :confirmed "
                                "AND attendance_status = :not_attended"
                            ),
                            "ExpressionAttributeValues": _serialize_item(
                                {
                                    ":attended": "ATTENDED",
                                    ":confirmed": "CONFIRMED",
                                    ":not_attended": "NOT_ATTENDED",
                                    ":now": now_iso,
                                    ":scanner": checked_in_by,
                                }
                            ),
                        }
                    },
                    {
                        "Update": {
                            "TableName": table_name,
                            "Key": _serialize_item({"PK": f"EVENT#{event_id}", "SK": "METADATA"}),
                            "UpdateExpression": "SET attended_count = attended_count + :one",
                            "ConditionExpression": "attribute_exists(PK)",
                            "ExpressionAttributeValues": _serialize_item({":one": 1}),
                        }
                    },
                ]
            )
        except ClientError as exc:
            if exc.response["Error"]["Code"] == "TransactionCanceledException":
                raise ConflictError("Ticket already checked in or registration cancelled", code="ATTENDANCE_CONFLICT") from exc
            raise

        updated = self.get_registration(event_id, user_id)
        if not updated:
            raise NotFoundError("Registration not found after update")
        return updated

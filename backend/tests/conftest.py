"""Pytest fixtures with moto-mocked DynamoDB and S3 for CampusConnect."""

import json
import os
import sys
from pathlib import Path

import boto3
import pytest
from moto import mock_aws

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from src.utils.config import get_cognito_client, get_dynamodb_client, get_dynamodb_resource, get_s3_client


@pytest.fixture(autouse=True)
def aws_env(monkeypatch):
    monkeypatch.setenv("TABLE_NAME", "CampusConnect")
    monkeypatch.setenv("BUCKET_NAME", "campusconnect-posters-test")
    monkeypatch.setenv("COGNITO_USER_POOL_ID", "")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-south-1")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    get_dynamodb_resource.cache_clear()
    get_dynamodb_client.cache_clear()
    get_s3_client.cache_clear()
    get_cognito_client.cache_clear()


@pytest.fixture
def aws_mocks():
    with mock_aws():
        ddb = boto3.client("dynamodb", region_name="ap-south-1")
        ddb.create_table(
            TableName="CampusConnect",
            BillingMode="PAY_PER_REQUEST",
            AttributeDefinitions=[
                {"AttributeName": "PK", "AttributeType": "S"},
                {"AttributeName": "SK", "AttributeType": "S"},
                {"AttributeName": "GSI1PK", "AttributeType": "S"},
                {"AttributeName": "GSI1SK", "AttributeType": "S"},
                {"AttributeName": "GSI2PK", "AttributeType": "S"},
                {"AttributeName": "GSI2SK", "AttributeType": "S"},
            ],
            KeySchema=[
                {"AttributeName": "PK", "KeyType": "HASH"},
                {"AttributeName": "SK", "KeyType": "RANGE"},
            ],
            GlobalSecondaryIndexes=[
                {
                    "IndexName": "GSI1",
                    "KeySchema": [
                        {"AttributeName": "GSI1PK", "KeyType": "HASH"},
                        {"AttributeName": "GSI1SK", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
                {
                    "IndexName": "GSI2",
                    "KeySchema": [
                        {"AttributeName": "GSI2PK", "KeyType": "HASH"},
                        {"AttributeName": "GSI2SK", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
            ],
        )
        s3 = boto3.client("s3", region_name="ap-south-1")
        s3.create_bucket(
            Bucket="campusconnect-posters-test",
            CreateBucketConfiguration={"LocationConstraint": "ap-south-1"},
        )
        yield


def make_api_event(
    method: str,
    path: str,
    user_id: str | None = None,
    role: str = "STUDENT",
    name: str = "Test User",
    email: str = "user@campus.edu",
    body: dict | None = None,
    query: dict | None = None,
) -> dict:
    event = {
        "rawPath": path,
        "queryStringParameters": query or {},
        "requestContext": {
            "http": {"method": method.upper()},
        },
        "body": json.dumps(body) if body is not None else None,
    }
    if user_id:
        event["requestContext"]["authorizer"] = {
            "jwt": {
                "claims": {
                    "sub": user_id,
                    "email": email,
                    "name": name,
                    "cognito:groups": [role],
                }
            }
        }
    return event

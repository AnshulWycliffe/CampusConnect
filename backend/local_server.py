"""
CampusConnect Local Development Server
======================================
Runs the Lambda handler as a Flask app with moto-mocked AWS services.
No Docker, no LocalStack, no AWS account needed.

Usage:
    cd e:\\CampusConnect\\backend
    .venv\\Scripts\\activate
    pip install flask
    python local_server.py

Auth header for requests:
    X-Dev-Role: student   (default if omitted)
    X-Dev-Role: organizer
    X-Dev-Role: admin
    X-Dev-User-Id: <uuid>   (optional, auto-generated if omitted)
    X-Dev-Email: <email>    (optional)
    X-Dev-Name: <name>      (optional)
"""

import base64
import json
import os
import sys
import uuid

# ── 1. Configure environment BEFORE any app imports ──────────────────────────
TABLE_NAME = "CampusConnect"
BUCKET_NAME = "campusconnect-local-posters"
REGION = "ap-southeast-2"
USER_POOL_ID = "ap-southeast-2_LOCALDEV"

os.environ.update(
    {
        "TABLE_NAME": TABLE_NAME,
        "BUCKET_NAME": BUCKET_NAME,
        "AWS_DEFAULT_REGION": REGION,
        "AWS_REGION": REGION,
        "COGNITO_USER_POOL_ID": USER_POOL_ID,
        "APP_ENV": "local",
        "ALLOWED_ORIGIN": "*",
        # Fake creds so boto3 doesn't complain
        "AWS_ACCESS_KEY_ID": "test",
        "AWS_SECRET_ACCESS_KEY": "test",
    }
)

# ── 2. Start moto mocks BEFORE boto3 touches anything ───────────────────────
from moto import mock_aws  # noqa: E402

mock = mock_aws()
mock.start()

import boto3  # noqa: E402

# ── 3. Create local AWS resources ────────────────────────────────────────────
dynamodb = boto3.resource("dynamodb", region_name=REGION)
dynamodb.create_table(
    TableName=TABLE_NAME,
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
print(f"✅ DynamoDB table '{TABLE_NAME}' created")

s3 = boto3.client("s3", region_name=REGION)
s3.create_bucket(
    Bucket=BUCKET_NAME,
    CreateBucketConfiguration={"LocationConstraint": REGION},
)
print(f"✅ S3 bucket '{BUCKET_NAME}' created")

cognito = boto3.client("cognito-idp", region_name=REGION)
pool = cognito.create_user_pool(
    PoolName="CampusConnectLocal",
    Schema=[
        {"Name": "email", "AttributeDataType": "String", "Required": True},
        {"Name": "name", "AttributeDataType": "String", "Required": False},
        {"Name": "department", "AttributeDataType": "String", "Required": False, "Mutable": True},
        {"Name": "student_id", "AttributeDataType": "String", "Required": False, "Mutable": True},
    ],
)
REAL_POOL_ID = pool["UserPool"]["Id"]
os.environ["COGNITO_USER_POOL_ID"] = REAL_POOL_ID
print(f"✅ Cognito user pool '{REAL_POOL_ID}' created")

# ── 4. Clear lru_cache on config so it picks up mocked clients ───────────────
sys.path.insert(0, str(os.path.join(os.path.dirname(__file__), "src")))
from src.utils import config as _cfg  # noqa: E402

_cfg.get_dynamodb_resource.cache_clear()
_cfg.get_dynamodb_client.cache_clear()
_cfg.get_s3_client.cache_clear()
_cfg.get_cognito_client.cache_clear()

# ── 5. Import Lambda handler ──────────────────────────────────────────────────
from src.handler import lambda_handler  # noqa: E402

# ── 6. Flask app ─────────────────────────────────────────────────────────────
try:
    from flask import Flask, Response, request
except ImportError:
    print("❌ Flask not installed. Run: pip install flask")
    sys.exit(1)

app = Flask(__name__)


def _decode_jwt_claims(auth_header: str) -> dict | None:
    """Decode JWT payload without signature verification for local dev."""
    if not auth_header.lower().startswith("bearer "):
        return None
    token = auth_header.split(" ", 1)[1].strip()
    parts = token.split(".")
    if len(parts) < 2:
        return None
    try:
        padded = parts[1] + "=" * (-len(parts[1]) % 4)
        raw = base64.urlsafe_b64decode(padded.encode("utf-8"))
        data = json.loads(raw.decode("utf-8"))
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def _make_lambda_event(req) -> dict:
    """Convert Flask request -> Lambda HTTP API v2 payload format."""
    claims = _decode_jwt_claims(req.headers.get("Authorization", ""))
    if claims is None and req.headers.get("X-Dev-Role"):
        role = req.headers.get("X-Dev-Role", "student").upper()
        user_id = req.headers.get("X-Dev-User-Id", f"local-{role.lower()}-001")
        email = req.headers.get("X-Dev-Email", f"{role.lower()}@campusconnect.local")
        name = req.headers.get("X-Dev-Name", f"Local {role.capitalize()}")
        department = req.headers.get("X-Dev-Department", "Computer Science")
        groups_map = {
            "ADMIN": ["ADMIN", "ORGANIZER", "STUDENT"],
            "ORGANIZER": ["ORGANIZER", "STUDENT"],
            "STUDENT": ["STUDENT"],
        }
        claims = {
            "sub": user_id,
            "email": email,
            "name": name,
            "cognito:groups": groups_map.get(role, ["STUDENT"]),
            "custom:department": department,
            "custom:student_id": f"STU{user_id[:8].upper()}",
        }

    path = req.path
    qs = dict(req.args)

    body = None
    if req.data:
        body = req.data.decode("utf-8")

    return {
        "version": "2.0",
        "rawPath": path,
        "rawQueryString": req.query_string.decode("utf-8"),
        "headers": dict(req.headers),
        "queryStringParameters": qs if qs else None,
        "body": body,
        "isBase64Encoded": False,
        "requestContext": {
            "http": {
                "method": req.method,
                "path": path,
            },
            "authorizer": {"jwt": {"claims": claims}} if claims else {},
        },
    }


@app.route("/config", methods=["GET"])
@app.route("/api/config", methods=["GET"])
def get_config():
    return {
        "success": True,
        "data": {
            "cognitoClientId": os.environ.get("COGNITO_CLIENT_ID", "local-dev-client"),
            "cognitoDomain": "http://localhost:8000/auth",
            "appEnv": "local",
            "awsRegion": REGION,
        },
    }


@app.route("/", defaults={"path": ""}, methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"])
@app.route("/<path:path>", methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"])
def proxy(path):
    if request.method == "OPTIONS":
        resp = Response("", status=200)
        resp.headers["Access-Control-Allow-Origin"] = "*"
        resp.headers["Access-Control-Allow-Headers"] = "Authorization,Content-Type,X-Dev-Role,X-Dev-User-Id,X-Dev-Email,X-Dev-Name"
        resp.headers["Access-Control-Allow-Methods"] = "GET,POST,PUT,DELETE,OPTIONS,PATCH"
        return resp

    event = _make_lambda_event(request)
    result = lambda_handler(event, None)

    status = result.get("statusCode", 200)
    headers = result.get("headers", {})
    body = result.get("body", "")

    resp = Response(body, status=status)
    for k, v in headers.items():
        resp.headers[k] = v
    if "Content-Type" not in resp.headers:
        resp.headers["Content-Type"] = "application/json"

    return resp


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("🚀 CampusConnect Local Dev Server")
    print("=" * 60)
    print(f"   API: http://localhost:8000")
    print(f"   Health: http://localhost:8000/health")
    print(f"\n   Auth headers (add to requests):")
    print(f"     X-Dev-Role: student | organizer | admin")
    print(f"     X-Dev-User-Id: <any-uuid>  (optional)")
    print(f"     X-Dev-Email: <email>        (optional)")
    print(f"\n   All AWS calls go to in-memory moto mocks.")
    print(f"   Data resets on server restart.")
    print("=" * 60 + "\n")
    app.run(host="0.0.0.0", port=8000, debug=True, use_reloader=False)

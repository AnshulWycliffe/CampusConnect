"""Vercel Serverless Python entrypoint wrapping CampusConnect backend."""

import os
import sys
from functools import lru_cache
from pathlib import Path

import jwt
from flask import Flask, Response, jsonify, request
from jwt import PyJWKClient

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from src.handler import lambda_handler  # noqa: E402

app = Flask(__name__)


@lru_cache(maxsize=1)
def _get_jwk_client(jwks_url: str) -> PyJWKClient:
    return PyJWKClient(jwks_url, cache_keys=True)


def _verify_cognito_jwt(auth_header: str) -> dict | None:
    """Verify Cognito RS256 Bearer JWT and return claims."""
    if not auth_header.lower().startswith("bearer "):
        return None
    token = auth_header.split(" ", 1)[1].strip()
    if not token:
        return None

    user_pool_id = os.environ.get("COGNITO_USER_POOL_ID", "")
    region = os.environ.get("AWS_REGION", os.environ.get("AWS_DEFAULT_REGION", "ap-southeast-2"))
    client_id = os.environ.get("COGNITO_CLIENT_ID", "")

    if not user_pool_id:
        raise ValueError("COGNITO_USER_POOL_ID is not configured")

    issuer = f"https://cognito-idp.{region}.amazonaws.com/{user_pool_id}"
    jwks_url = f"{issuer}/.well-known/jwks.json"
    jwk_client = _get_jwk_client(jwks_url)
    signing_key = jwk_client.get_signing_key_from_jwt(token)

    claims = jwt.decode(
        token,
        signing_key.key,
        algorithms=["RS256"],
        issuer=issuer,
        options={"verify_aud": False},
    )

    if client_id:
        token_aud = claims.get("aud") or claims.get("client_id")
        if token_aud != client_id:
            raise jwt.InvalidAudienceError("Token audience does not match client_id")

    return claims


def _build_api_event(req, claims: dict | None) -> dict:
    """Convert Flask request to HTTP API v2 event payload expected by router."""
    path = req.path
    if path == "/api":
        path = "/"
    elif path.startswith("/api/"):
        path = path[4:]

    qs = dict(req.args)
    body = req.data.decode("utf-8") if req.data else None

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
def get_public_config():
    """Expose non-sensitive public environment configs to frontend."""
    domain = os.environ.get("COGNITO_DOMAIN", "")
    prefix = os.environ.get("COGNITO_DOMAIN_PREFIX", "")
    region = os.environ.get("AWS_REGION", os.environ.get("AWS_DEFAULT_REGION", "ap-southeast-2"))
    if not domain and prefix:
        domain = f"https://{prefix}.auth.{region}.amazoncognito.com"

    resp = jsonify(
        {
            "success": True,
            "data": {
                "cognitoClientId": os.environ.get("COGNITO_CLIENT_ID", ""),
                "cognitoDomain": domain,
                "appEnv": os.environ.get("APP_ENV", "dev"),
                "awsRegion": region,
            },
        }
    )
    resp.headers["Access-Control-Allow-Origin"] = os.environ.get("ALLOWED_ORIGIN", "*")
    return resp


@app.route("/", defaults={"path": ""}, methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"])
@app.route("/<path:path>", methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"])
def handle_request(path: str):
    if request.method == "OPTIONS":
        resp = Response("", status=200)
        resp.headers["Access-Control-Allow-Origin"] = os.environ.get("ALLOWED_ORIGIN", "*")
        resp.headers["Access-Control-Allow-Headers"] = "Authorization,Content-Type"
        resp.headers["Access-Control-Allow-Methods"] = "GET,POST,PUT,DELETE,OPTIONS,PATCH"
        return resp

    claims = None
    auth_header = request.headers.get("Authorization", "")
    if auth_header.lower().startswith("bearer "):
        try:
            claims = _verify_cognito_jwt(auth_header)
        except Exception as exc:
            return (
                jsonify(
                    {
                        "success": False,
                        "error": {
                            "code": "UNAUTHORIZED",
                            "message": f"Invalid or expired authentication token: {exc}",
                        },
                    }
                ),
                401,
            )

    event = _build_api_event(request, claims)
    result = lambda_handler(event, None)

    resp = Response(result.get("body", ""), status=result.get("statusCode", 200))
    for key, val in result.get("headers", {}).items():
        resp.headers[key] = val
    if "Content-Type" not in resp.headers:
        resp.headers["Content-Type"] = "application/json"
    return resp

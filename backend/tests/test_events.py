"""Tests for event creation, validation, listing, ownership, and deletion."""

import json

from src.handler import lambda_handler
from tests.conftest import make_api_event


def _valid_event_payload(**overrides):
    base = {
        "title": "AWS Cloud Workshop",
        "short_description": "Hands-on serverless lab",
        "description": "Learn Lambda, DynamoDB, and API Gateway.",
        "category": "WORKSHOP",
        "venue": "Main Auditorium",
        "event_date": "2027-03-15",
        "start_time": "10:00",
        "end_time": "16:00",
        "registration_deadline": "2027-03-14T23:59:00Z",
        "capacity": 50,
        "status": "PUBLISHED",
    }
    base.update(overrides)
    return base


def test_create_and_list_public_events(aws_mocks):
    ev = make_api_event("POST", "/events", user_id="org-1", role="ORGANIZER", body=_valid_event_payload())
    resp = lambda_handler(ev)
    assert resp["statusCode"] == 201
    created = json.loads(resp["body"])["data"]
    assert created["title"] == "AWS Cloud Workshop"
    assert created["status"] == "PUBLISHED"

    list_resp = lambda_handler(make_api_event("GET", "/events"))
    assert list_resp["statusCode"] == 200
    items = json.loads(list_resp["body"])["data"]["items"]
    assert len(items) == 1
    assert items[0]["event_id"] == created["event_id"]


def test_student_cannot_create_event(aws_mocks):
    ev = make_api_event("POST", "/events", user_id="stu-1", role="STUDENT", body=_valid_event_payload())
    resp = lambda_handler(ev)
    assert resp["statusCode"] == 403


def test_event_validation_rejects_invalid_times(aws_mocks):
    ev = make_api_event(
        "POST",
        "/events",
        user_id="org-1",
        role="ORGANIZER",
        body=_valid_event_payload(start_time="16:00", end_time="10:00"),
    )
    resp = lambda_handler(ev)
    assert resp["statusCode"] == 400
    assert json.loads(resp["body"])["error"]["code"] == "VALIDATION_ERROR"


def test_organizer_ownership_enforced(aws_mocks):
    create_resp = lambda_handler(
        make_api_event("POST", "/events", user_id="org-1", role="ORGANIZER", body=_valid_event_payload())
    )
    event_id = json.loads(create_resp["body"])["data"]["event_id"]

    # Another organizer attempts to modify org-1's event
    update_resp = lambda_handler(
        make_api_event("PUT", f"/events/{event_id}", user_id="org-2", role="ORGANIZER", body={"title": "Hijacked"})
    )
    assert update_resp["statusCode"] == 403


def test_presigned_poster_upload_url(aws_mocks):
    ev = make_api_event(
        "POST",
        "/uploads/presigned-url",
        user_id="org-1",
        role="ORGANIZER",
        body={"filename": "poster.png", "content_type": "image/png", "file_size": 102400},
    )
    resp = lambda_handler(ev)
    assert resp["statusCode"] == 200
    data = json.loads(resp["body"])["data"]
    assert "upload_url" in data
    assert data["object_key"].startswith("posters/org-1/")

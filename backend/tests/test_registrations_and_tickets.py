"""Tests for student registration, capacity/deadline rules, cancellation, and QR tickets."""

import json

from src.handler import lambda_handler
from tests.conftest import make_api_event


def _create_event(capacity=2, deadline="2027-03-14T23:59:00Z", status="PUBLISHED"):
    resp = lambda_handler(
        make_api_event(
            "POST",
            "/events",
            user_id="org-1",
            role="ORGANIZER",
            body={
                "title": "Hackathon 2027",
                "description": "24-hour coding sprint",
                "category": "HACKATHON",
                "venue": "Innovation Center",
                "event_date": "2027-03-15",
                "start_time": "09:00",
                "end_time": "21:00",
                "registration_deadline": deadline,
                "capacity": capacity,
                "status": status,
            },
        )
    )
    return json.loads(resp["body"])["data"]["event_id"]


def test_registration_and_duplicate_prevention(aws_mocks):
    event_id = _create_event(capacity=10)

    reg1 = lambda_handler(make_api_event("POST", f"/events/{event_id}/register", user_id="stu-1", role="STUDENT"))
    assert reg1["statusCode"] == 201
    reg_data = json.loads(reg1["body"])["data"]
    assert len(reg_data["ticket_id"]) >= 32

    # Duplicate registration must fail with 409
    reg2 = lambda_handler(make_api_event("POST", f"/events/{event_id}/register", user_id="stu-1", role="STUDENT"))
    assert reg2["statusCode"] == 409
    assert json.loads(reg2["body"])["error"]["code"] == "DUPLICATE_REGISTRATION"


def test_capacity_enforcement_prevents_overbooking(aws_mocks):
    event_id = _create_event(capacity=1)

    r1 = lambda_handler(make_api_event("POST", f"/events/{event_id}/register", user_id="stu-1", role="STUDENT"))
    assert r1["statusCode"] == 201

    r2 = lambda_handler(make_api_event("POST", f"/events/{event_id}/register", user_id="stu-2", role="STUDENT"))
    assert r2["statusCode"] == 409
    assert json.loads(r2["body"])["error"]["code"] == "EVENT_FULL"


def test_registration_after_deadline_rejected(aws_mocks):
    event_id = _create_event(capacity=10, deadline="2020-01-01T00:00:00Z")
    resp = lambda_handler(make_api_event("POST", f"/events/{event_id}/register", user_id="stu-1", role="STUDENT"))
    assert resp["statusCode"] == 400
    assert json.loads(resp["body"])["error"]["code"] == "DEADLINE_PASSED"


def test_registration_for_draft_event_rejected(aws_mocks):
    event_id = _create_event(capacity=10, status="DRAFT")
    resp = lambda_handler(make_api_event("POST", f"/events/{event_id}/register", user_id="stu-1", role="STUDENT"))
    assert resp["statusCode"] == 400
    assert json.loads(resp["body"])["error"]["code"] == "EVENT_NOT_PUBLISHED"


def test_ticket_access_control_and_cancellation(aws_mocks):
    event_id = _create_event(capacity=5)
    reg_resp = lambda_handler(make_api_event("POST", f"/events/{event_id}/register", user_id="stu-1", role="STUDENT"))
    reg_id = json.loads(reg_resp["body"])["data"]["registration_id"]

    # Owner can view ticket and QR payload contains only opaque token
    t_owner = lambda_handler(make_api_event("GET", f"/registrations/{reg_id}/ticket", user_id="stu-1", role="STUDENT"))
    assert t_owner["statusCode"] == 200
    ticket = json.loads(t_owner["body"])["data"]
    assert ticket["qr_payload"] == ticket["ticket_id"]
    assert "stu-1" not in ticket["qr_payload"]

    # Another student cannot view stu-1's ticket
    t_other = lambda_handler(make_api_event("GET", f"/registrations/{reg_id}/ticket", user_id="stu-2", role="STUDENT"))
    assert t_other["statusCode"] == 403

    # Cancel registration
    cancel_resp = lambda_handler(make_api_event("DELETE", f"/events/{event_id}/register", user_id="stu-1", role="STUDENT"))
    assert cancel_resp["statusCode"] == 200
    assert json.loads(cancel_resp["body"])["data"]["registration_status"] == "CANCELLED"

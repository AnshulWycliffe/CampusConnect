"""Tests for QR attendance validation, CSV export, analytics, and admin permissions."""

import json

from src.handler import lambda_handler
from tests.conftest import make_api_event


def _setup_event_and_registration(organizer_id="org-1", student_id="stu-1"):
    ev_resp = lambda_handler(
        make_api_event(
            "POST",
            "/events",
            user_id=organizer_id,
            role="ORGANIZER",
            body={
                "title": "AI Seminar",
                "description": "Deep dive into GenAI",
                "category": "SEMINAR",
                "venue": "Hall B",
                "event_date": "2027-04-10",
                "start_time": "14:00",
                "end_time": "17:00",
                "registration_deadline": "2027-04-09T23:59:00Z",
                "capacity": 30,
                "status": "PUBLISHED",
            },
        )
    )
    event_id = json.loads(ev_resp["body"])["data"]["event_id"]
    reg_resp = lambda_handler(make_api_event("POST", f"/events/{event_id}/register", user_id=student_id, role="STUDENT"))
    ticket_id = json.loads(reg_resp["body"])["data"]["ticket_id"]
    return event_id, ticket_id


def test_qr_attendance_valid_and_duplicate_scan(aws_mocks):
    event_id, ticket_id = _setup_event_and_registration()

    # First scan succeeds
    scan1 = lambda_handler(
        make_api_event(
            "POST",
            "/attendance/validate",
            user_id="org-1",
            role="ORGANIZER",
            body={"event_id": event_id, "ticket_id": ticket_id},
        )
    )
    assert scan1["statusCode"] == 200
    d1 = json.loads(scan1["body"])["data"]
    assert d1["status"] == "ATTENDANCE_MARKED"
    assert d1["valid"] is True

    # Second scan is rejected as duplicate
    scan2 = lambda_handler(
        make_api_event(
            "POST",
            "/attendance/validate",
            user_id="org-1",
            role="ORGANIZER",
            body={"event_id": event_id, "ticket_id": ticket_id},
        )
    )
    d2 = json.loads(scan2["body"])["data"]
    assert d2["status"] == "ALREADY_CHECKED_IN"
    assert d2["valid"] is False


def test_qr_invalid_wrong_event_and_unauthorized_scanner(aws_mocks):
    event_1, ticket_1 = _setup_event_and_registration(organizer_id="org-1", student_id="stu-1")
    event_2, _ = _setup_event_and_registration(organizer_id="org-1", student_id="stu-2")

    # Invalid ticket
    inv = lambda_handler(
        make_api_event(
            "POST",
            "/attendance/validate",
            user_id="org-1",
            role="ORGANIZER",
            body={"event_id": event_1, "ticket_id": "non-existent-token"},
        )
    )
    assert json.loads(inv["body"])["data"]["status"] == "INVALID_TICKET"

    # Wrong event
    wrong = lambda_handler(
        make_api_event(
            "POST",
            "/attendance/validate",
            user_id="org-1",
            role="ORGANIZER",
            body={"event_id": event_2, "ticket_id": ticket_1},
        )
    )
    assert json.loads(wrong["body"])["data"]["status"] == "WRONG_EVENT"

    # Unauthorized organizer
    unauth = lambda_handler(
        make_api_event(
            "POST",
            "/attendance/validate",
            user_id="org-other",
            role="ORGANIZER",
            body={"event_id": event_1, "ticket_id": ticket_1},
        )
    )
    assert json.loads(unauth["body"])["data"]["status"] == "UNAUTHORIZED"


def test_csv_export_and_analytics(aws_mocks):
    event_id, ticket_id = _setup_event_and_registration()
    lambda_handler(
        make_api_event(
            "POST",
            "/attendance/validate",
            user_id="org-1",
            role="ORGANIZER",
            body={"event_id": event_id, "ticket_id": ticket_id},
        )
    )

    csv_resp = lambda_handler(
        make_api_event("GET", f"/events/{event_id}/attendance", user_id="org-1", role="ORGANIZER", query={"format": "csv"})
    )
    assert csv_resp["statusCode"] == 200
    assert "text/csv" in csv_resp["headers"]["Content-Type"]
    assert "ATTENDED" in csv_resp["body"]

    ana_resp = lambda_handler(
        make_api_event("GET", f"/events/{event_id}/analytics", user_id="org-1", role="ORGANIZER")
    )
    ana = json.loads(ana_resp["body"])["data"]
    assert ana["registered_count"] == 1
    assert ana["attended_count"] == 1
    assert ana["attendance_percentage"] == 100.0


def test_admin_permissions_and_organizer_approval(aws_mocks):
    # Initialize student profile
    lambda_handler(make_api_event("GET", "/users/me", user_id="stu-promote", role="STUDENT"))

    # Non-admin cannot access admin endpoints
    denied = lambda_handler(make_api_event("GET", "/admin/dashboard", user_id="stu-promote", role="STUDENT"))
    assert denied["statusCode"] == 403

    # Admin approves student as organizer
    approve = lambda_handler(
        make_api_event("POST", "/admin/organizers/stu-promote/approve", user_id="admin-1", role="ADMIN")
    )
    assert approve["statusCode"] == 200
    assert json.loads(approve["body"])["data"]["role"] == "ORGANIZER"

    # Admin dashboard returns real metrics
    dash = lambda_handler(make_api_event("GET", "/admin/dashboard", user_id="admin-1", role="ADMIN"))
    assert dash["statusCode"] == 200
    assert json.loads(dash["body"])["data"]["total_organizers"] == 1

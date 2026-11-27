# CampusConnect — API Documentation

All endpoints return JSON in the standard envelope:
```json
{ "success": true, "message": "Operation successful", "data": {} }
```
Errors return:
```json
{ "success": false, "error": { "code": "ERROR_CODE", "message": "Human-readable message" } }
```

## Public Endpoints (No Auth Required)
- `GET /health` — Service health check.
- `GET /events?category=&search=&limit=20&next_token=` — Paginated list of `PUBLISHED` events.
- `GET /events/{event_id}` — Public event details (or draft/cancelled details for owner/admin).

## User Endpoints (Authenticated: Any Role)
- `GET /users/me` — Returns profile; auto-initializes `STUDENT` profile on first login.
- `PUT /users/me` — Updates `name`, `department`, `student_id` (role cannot be self-elevated).
- `GET /users/me/registrations` — Lists authenticated student's registrations.
- `GET /registrations/{registration_id}/ticket` — Returns digital ticket & opaque `qr_payload` (owner, event organizer, or admin only).

## Registration Endpoints (Authenticated: Student+)
- `POST /events/{event_id}/register` — Atomically registers student, enforces deadline/capacity/duplicates, generates `ticket_id`.
- `DELETE /events/{event_id}/register` — Cancels registration if not yet checked in.

## Organizer Endpoints (`ORGANIZER` or `ADMIN`)
- `POST /events` — Create event.
- `PUT /events/{event_id}` — Update owned event (publish/unpublish/cancel/edit).
- `DELETE /events/{event_id}` — Delete owned event (blocked if `registered_count > 0`).
- `GET /organizer/events` — List events created by authenticated organizer.
- `GET /organizer/analytics` — Aggregated organizer KPIs and per-event stats.
- `GET /events/{event_id}/registrations?search=&format=csv` — Participant list or CSV export.
- `POST /attendance/validate` — Body: `{ "event_id": "...", "ticket_id": "..." }`. Returns `ATTENDANCE_MARKED`, `ALREADY_CHECKED_IN`, `INVALID_TICKET`, `WRONG_EVENT`, `REGISTRATION_CANCELLED`, or `UNAUTHORIZED`.
- `GET /events/{event_id}/attendance?format=csv` — Attendance roster or CSV export.
- `GET /events/{event_id}/analytics` — Event-level registration/attendance percentages & department breakdown.
- `POST /uploads/presigned-url` — Body: `{ "filename": "...", "content_type": "image/png", "file_size": 12345 }`. Returns 300s S3 presigned `PUT` URL.

## Admin Endpoints (`ADMIN` Only)
- `GET /admin/dashboard` — Platform-wide counts and category breakdown.
- `GET /admin/organizers` — List organizers and students.
- `POST /admin/organizers/{user_id}/approve` — Promote user to `ORGANIZER` (DynamoDB + Cognito group).
- `POST /admin/organizers/{user_id}/suspend` — Suspend organizer account.
- `GET /admin/events` — List all events across statuses.
- `POST /admin/events/{event_id}/moderate` — Body: `{ "action": "PUBLISH|UNPUBLISH|CANCEL|COMPLETE" }`.

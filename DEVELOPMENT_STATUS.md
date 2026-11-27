# CampusConnect — Development Status

**Tagline:** One Campus. Every Event. One Platform.  
**Challenge:** Techfest IIT Bombay × AWS ShipIt Challenge 2026  
**Status: ✅ All 8 Phases Complete — 14/14 Tests Passing**

---

## ✅ Phase 1 — Project Initialization — COMPLETE
**Files created:**
- `.gitignore`
- `DEVELOPMENT_STATUS.md`
- `README.md`
- `frontend/assets/css/style.css` — Design tokens, typography, navbar, hero, footer
- `frontend/assets/css/components.css` — Buttons, cards, event cards, badges, forms, tables, skeletons, toasts, ticket
- `frontend/assets/css/dashboard.css` — Sidebar, stat cards, scanner panel, dashboard shell
- `frontend/assets/css/responsive.css` — Breakpoints for mobile / tablet / desktop

---

## ✅ Phase 2 — AWS Infrastructure — COMPLETE
**Files created:**
- `infrastructure/template.yaml` — AWS SAM template provisioning:
  - DynamoDB single-table (`CampusConnect`) with `PAY_PER_REQUEST`, PITR, `GSI1` and `GSI2`
  - Amazon Cognito User Pool + Hosted UI domain + App Client (PKCE, no secret) + Groups (`STUDENT`, `ORGANIZER`, `ADMIN`)
  - Amazon API Gateway HTTP API with native `CognitoJwtAuthorizer`
  - AWS Lambda (Python 3.12) with least-privilege IAM policies (DynamoDB, S3 posters, Cognito admin)
  - Amazon S3 poster bucket (fully private, CORS configured)
  - CloudFormation Outputs: `ApiBaseUrl`, `UserPoolId`, `UserPoolClientId`, `CognitoHostedUiUrl`
- `infrastructure/samconfig.toml` — Default `sam deploy` parameters (region: `ap-south-1`)

---

## ✅ Phase 3 — Backend (Python 3.12 Lambda) — COMPLETE
**Files created:**
- `backend/requirements.txt` — `boto3`, `aws-lambda-powertools`, `pytest`, `moto`
- `backend/src/handler.py` — HTTP API v2 request router (regex path matching, CORS OPTIONS, clean error wrapper)
- `backend/src/utils/config.py` — `Settings` dataclass + `@lru_cache` AWS client factories
- `backend/src/utils/exceptions.py` — Typed `AppError` hierarchy → HTTP status codes
- `backend/src/utils/responses.py` — `success_response`, `error_response`, `csv_response` with CORS headers
- `backend/src/utils/datetime_utils.py` — UTC helpers, ISO parse/validate, date/time string validation
- `backend/src/utils/validators.py` — Event payload validation, upload validation, pagination token encode/decode
- `backend/src/utils/auth.py` — `AuthContext` from verified API Gateway JWT claims only; `require_roles` RBAC
- `backend/src/repositories/dynamodb_repository.py` — All single-table DynamoDB operations using `TransactWriteItems` for registration and attendance atomicity; GSI-based queries; `capacity` reserved-word fix via `#cap` expression attribute name
- `backend/src/services/user_service.py` — Profile init, update, organizer approval/suspension (DynamoDB + Cognito sync)
- `backend/src/services/event_service.py` — CRUD with ownership enforcement, status lifecycle, pagination
- `backend/src/services/registration_service.py` — Atomic registration, deadline/capacity/duplicate enforcement, cancellation, CSV export
- `backend/src/services/ticket_service.py` — Opaque ticket retrieval with owner/organizer/admin ACL
- `backend/src/services/attendance_service.py` — QR validation workflow (`ATTENDANCE_MARKED`/`ALREADY_CHECKED_IN`/`INVALID_TICKET`/`WRONG_EVENT`/`REGISTRATION_CANCELLED`/`UNAUTHORIZED`), atomic conditional check-in, CSV export
- `backend/src/services/analytics_service.py` — Per-event analytics, organizer overview, admin platform dashboard
- `backend/src/routes/` — 6 route modules: `users`, `events`, `registrations`, `attendance`, `admin`, `uploads`

---

## ✅ Phase 4 & 5 — Frontend & Integration — COMPLETE
**Files created:**
- `frontend/assets/js/config.js` — Runtime API/Cognito endpoint config (update after `sam deploy`)
- `frontend/assets/js/utils.js` — `escapeHtml`, `formatDate`, `showToast`, `renderSkeletonCards`, `renderEmptyState`, `statusBadge`
- `frontend/assets/js/auth.js` — Full PKCE OAuth2 flow: `startLogin`, `handleOAuthCallback`, `saveTokens`, `getAuthToken`, `decodeJwtPayload`, `getCurrentUser`, `requireAuth`, `logout`
- `frontend/assets/js/api.js` — Centralized `fetch` wrapper with JWT header injection, 401 session-expiry redirect, CSV download helper
- `frontend/assets/js/events.js` — `renderEventCard`, `loadPublicEvents`, `uploadPosterToS3`, `loadOrganizerEventsTable` with inline publish/unpublish/cancel actions
- `frontend/assets/js/registration.js` — `registerForEvent`, `cancelRegistration`, `loadEventParticipants`
- `frontend/assets/js/tickets.js` — `loadMyTickets`, `renderSingleTicket` (uses `qrcode.js`)
- `frontend/assets/js/scanner.js` — `startQrScanner` / `stopQrScanner` (uses `html5-qrcode`), `validateTicketCode`, `loadAttendanceTable`
- `frontend/assets/js/dashboard.js` — `initStudentDashboard`, `initOrganizerDashboard` (Chart.js bar + doughnut)
- `frontend/assets/js/admin.js` — `initAdminDashboard`, `loadAdminOrganizers`, `loadAdminEvents`
- `frontend/components/layout.js` — Shared navbar, role-based sidebar, footer renderer
- **HTML Pages (13 total):**
  - `frontend/index.html` — Landing page with live event grid
  - `frontend/login.html` — Cognito PKCE OAuth callback handler
  - `frontend/register.html` — Cognito Hosted UI signup redirect
  - `frontend/events.html` — Discovery with search + category filter
  - `frontend/event-details.html` — Full event view + register button (redirects to ticket on success)
  - `frontend/my-tickets.html` — Student ticket list
  - `frontend/ticket.html` — Digital QR ticket (qrcode.js)
  - `frontend/student/dashboard.html` — KPI cards + registrations table + upcoming events
  - `frontend/organizer/dashboard.html` — Analytics KPIs + Chart.js registration/attendance charts
  - `frontend/organizer/create-event.html` — Full event creation form with S3 poster upload
  - `frontend/organizer/manage-events.html` — Event table with inline publish/unpublish/cancel
  - `frontend/organizer/registrations.html` — Participant search + CSV export
  - `frontend/organizer/attendance.html` — QR camera scanner + manual fallback + live check-in roster + CSV export
  - `frontend/admin/dashboard.html` — Platform KPIs + category chart
  - `frontend/admin/organizers.html` — Approve/suspend organizers; promote students
  - `frontend/admin/manage-events.html` — Platform-wide event moderation

---

## ✅ Phase 6 — Testing — COMPLETE

**Test results: 14/14 PASSED** (Python 3.12, pytest-9.2.0, moto-5.2.6)

```
backend/tests/test_attendance_and_admin.py::test_qr_attendance_valid_and_duplicate_scan   PASSED
backend/tests/test_attendance_and_admin.py::test_qr_invalid_wrong_event_and_unauthorized_scanner PASSED
backend/tests/test_attendance_and_admin.py::test_csv_export_and_analytics                PASSED
backend/tests/test_attendance_and_admin.py::test_admin_permissions_and_organizer_approval PASSED
backend/tests/test_events.py::test_create_and_list_public_events                         PASSED
backend/tests/test_events.py::test_student_cannot_create_event                           PASSED
backend/tests/test_events.py::test_event_validation_rejects_invalid_times                PASSED
backend/tests/test_events.py::test_organizer_ownership_enforced                          PASSED
backend/tests/test_events.py::test_presigned_poster_upload_url                           PASSED
backend/tests/test_registrations_and_tickets.py::test_registration_and_duplicate_prevention PASSED
backend/tests/test_registrations_and_tickets.py::test_capacity_enforcement_prevents_overbooking PASSED
backend/tests/test_registrations_and_tickets.py::test_registration_after_deadline_rejected PASSED
backend/tests/test_registrations_and_tickets.py::test_registration_for_draft_event_rejected PASSED
backend/tests/test_registrations_and_tickets.py::test_ticket_access_control_and_cancellation PASSED
======================== 14 passed in 22.92s ==============================
```

**Bug fixed during testing:**
- DynamoDB `capacity` is a reserved keyword. Fixed `TransactWriteItems` ConditionExpression to use `#cap` expression attribute name.

---

## ✅ Phase 7 — Deployment Ready

**Deployment blockers:** None — full `sam build && sam deploy --guided` path documented in `README.md`.

**Post-deploy checklist (requires real AWS credentials):**
1. Run `sam deploy --guided` from `infrastructure/`
2. Copy `ApiBaseUrl`, `UserPoolClientId`, `CognitoHostedUiUrl` from CloudFormation Outputs
3. Update `frontend/assets/js/config.js` with those values + your CloudFront domain
4. Update Cognito App Client `CallbackURLs`/`LogoutURLs` to your CloudFront domain
5. Upload `frontend/` assets to your static hosting S3 bucket (or CloudFront origin)
6. Add first admin user to `ADMIN` Cognito group via AWS Console

---

## ✅ Phase 8 — Documentation & Submission — COMPLETE

| Document | Path |
|---|---|
| README | [`README.md`](README.md) |
| Architecture | [`docs/architecture.md`](docs/architecture.md) |
| API Reference | [`docs/api-documentation.md`](docs/api-documentation.md) |
| Database Design | [`docs/database-design.md`](docs/database-design.md) |
| Testing Checklist | [`docs/testing-checklist.md`](docs/testing-checklist.md) |
| Demo Script | [`docs/demo-script.md`](docs/demo-script.md) |

---

## Security Summary (All Controls Implemented)
- ✅ No AWS keys in frontend code
- ✅ Identity derived strictly from API Gateway verified JWT claims (`sub`, `cognito:groups`)
- ✅ ADMIN role cannot be self-granted by any client request
- ✅ QR codes contain only `secrets.token_urlsafe(32)` — zero PII
- ✅ `TransactWriteItems` for atomic overbooking prevention + duplicate scan prevention
- ✅ Organizer event ownership validated on every mutating request
- ✅ S3 poster bucket fully private; access via short-lived (300s) presigned PUT URLs only
- ✅ Input validation and sanitization on all API endpoints

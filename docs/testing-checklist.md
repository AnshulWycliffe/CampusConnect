# CampusConnect — Manual End-to-End Testing Checklist

## 1. Authentication & Role Governance
- [ ] Sign up as a new student via Cognito Hosted UI (`register.html`).
- [ ] Verify email and complete login (`login.html`); confirm `GET /users/me` initializes role as `STUDENT`.
- [ ] Verify student cannot access `organizer/dashboard.html` or `admin/dashboard.html`.
- [ ] Log in as `ADMIN`, open `admin/organizers.html`, and promote a student to `ORGANIZER`.

## 2. Event Creation & Poster Upload
- [ ] Log in as `ORGANIZER`, open `organizer/create-event.html`.
- [ ] Upload a PNG/JPEG poster (<5 MB) and verify S3 presigned `PUT` succeeds.
- [ ] Create event as `PUBLISHED` and confirm it appears on `events.html` and `index.html`.

## 3. Student Registration & Digital QR Ticket
- [ ] Open an event on `event-details.html` as a `STUDENT` and click **Register Now**.
- [ ] Confirm duplicate registration is rejected with a clear message.
- [ ] Open `ticket.html` and verify QR code renders with shortened `CC-...` ticket code.

## 4. QR Attendance Scanner & Reports
- [ ] Open `organizer/attendance.html`, select the event, and scan the student's QR code (or test manual fallback).
- [ ] Confirm first scan returns `ATTENDANCE_MARKED` and updates the live roster.
- [ ] Scan the same QR code again and confirm `ALREADY_CHECKED_IN` is returned.
- [ ] Export Attendance CSV and Registration CSV and verify columns in Excel/Sheets.
- [ ] Open `organizer/dashboard.html` and verify Chart.js charts reflect live counts.

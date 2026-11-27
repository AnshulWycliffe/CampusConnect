# CampusConnect — 75-Second Demo Video Script

**Target:** Techfest IIT Bombay × AWS ShipIt Challenge 2026

- **[0:00–0:15] Problem & Vision:** Show `index.html`. *"Colleges still run events on scattered Google Forms, WhatsApp forwards, and paper attendance sheets. CampusConnect unifies discovery, registration, QR ticketing, and live analytics on a 100% serverless AWS stack."*
- **[0:15–0:30] Student Flow:** Log in via Cognito PKCE, browse `events.html`, open `event-details.html`, click **Register Now**. Show instant redirect to `ticket.html` with the opaque QR pass.
- **[0:30–0:50] Organizer QR Check-In:** Switch to `organizer/attendance.html`, scan the student's QR pass. Highlight `ATTENDANCE_MARKED` green banner, then scan again to demonstrate atomic duplicate prevention (`ALREADY_CHECKED_IN`).
- **[0:50–1:05] Analytics & CSV Export:** Open `organizer/dashboard.html` showing live Chart.js registration vs. attendance charts, then export CSV from `organizer/registrations.html`.
- **[1:05–1:15] Admin Governance & Architecture:** Briefly show `admin/dashboard.html` and `docs/architecture.md` — *"Zero servers to manage, Free-Tier friendly, and ready for any college campus."*

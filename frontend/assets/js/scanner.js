// QR Attendance Scanner (html5-qrcode) + Manual Fallback
import { api } from "./api.js";
import { escapeHtml, formatDateTime, showToast, statusBadge } from "./utils.js";

let html5QrScanner = null;
let lastScannedToken = "";
let lastScannedAt = 0;

export async function validateTicketCode(eventId, ticketId, resultEl, onSuccess) {
  if (!eventId || !ticketId) {
    showToast("Please select an event and provide a ticket code.", "warning");
    return;
  }

  try {
    const res = await api.post("/attendance/validate", {
      event_id: eventId,
      ticket_id: ticketId.trim(),
    });

    const bannerType =
      res.status === "ATTENDANCE_MARKED"
        ? "success"
        : res.status === "ALREADY_CHECKED_IN"
        ? "warning"
        : "danger";

    const participantInfo = res.participant
      ? `<div class="small mt-1">Participant: <strong>${escapeHtml(res.participant.student_name)}</strong> (${escapeHtml(
          res.participant.department || "Student"
        )})</div>`
      : "";

    resultEl.innerHTML = `
      <div class="cc-scan-result-banner ${bannerType}">
        <div class="d-flex align-items-center justify-content-between">
          <span><strong>${escapeHtml(res.status.replaceAll("_", " "))}</strong> &mdash; ${escapeHtml(res.message)}</span>
        </div>
        ${participantInfo}
      </div>
    `;

    if (res.valid && typeof onSuccess === "function") {
      onSuccess();
    }
  } catch (err) {
    resultEl.innerHTML = `<div class="cc-scan-result-banner danger">${escapeHtml(err.message)}</div>`;
  }
}

export async function startQrScanner(readerElementId, getEventId, resultEl, onSuccess) {
  if (!window.Html5Qrcode) {
    showToast("QR scanner library failed to load.", "danger");
    return;
  }
  await stopQrScanner();

  html5QrScanner = new window.Html5Qrcode(readerElementId);
  try {
    await html5QrScanner.start(
      { facingMode: "environment" },
      { fps: 10, qrbox: { width: 240, height: 240 } },
      async (decodedText) => {
        const now = Date.now();
        if (decodedText === lastScannedToken && now - lastScannedAt < 3000) {
          return;
        }
        lastScannedToken = decodedText;
        lastScannedAt = now;
        await validateTicketCode(getEventId(), decodedText, resultEl, onSuccess);
      },
      () => {}
    );
  } catch (err) {
    showToast("Camera permission denied or unavailable. Use manual ticket lookup below.", "warning");
  }
}

export async function stopQrScanner() {
  if (html5QrScanner) {
    try {
      await html5QrScanner.stop();
    } catch {
      // ignore if already stopped
    }
    html5QrScanner = null;
  }
}

export async function loadAttendanceTable(eventId, tbody, summaryEl) {
  if (!eventId) return;
  try {
    const data = await api.get(`/events/${encodeURIComponent(eventId)}/attendance`);
    if (summaryEl) {
      summaryEl.textContent = `${data.total_attended} / ${data.total_registered} checked in (${data.attendance_rate}%)`;
    }
    const records = data.records || [];
    if (records.length === 0) {
      tbody.innerHTML = `<tr><td colspan="5" class="text-center py-4 text-muted-cc">No confirmed registrations for this event.</td></tr>`;
      return;
    }
    tbody.innerHTML = records
      .map(
        (r) => `
      <tr>
        <td class="fw-medium">${escapeHtml(r.student_name)}</td>
        <td>${escapeHtml(r.student_email)}</td>
        <td>${escapeHtml(r.department || "—")}</td>
        <td>${statusBadge(r.attendance_status)}</td>
        <td class="small text-muted-cc">${r.checked_in_at ? escapeHtml(formatDateTime(r.checked_in_at)) : "—"}</td>
      </tr>`
      )
      .join("");
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="5" class="text-center text-danger py-4">${escapeHtml(err.message)}</td></tr>`;
  }
}

// Student Registration & Organizer Participant Management
import { api } from "./api.js";
import { escapeHtml, formatDateTime, showToast, statusBadge } from "./utils.js";

export async function registerForEvent(eventId) {
  return api.post(`/events/${encodeURIComponent(eventId)}/register`, {});
}

export async function cancelRegistration(eventId) {
  return api.delete(`/events/${encodeURIComponent(eventId)}/register`);
}

export async function loadMyRegistrations() {
  const data = await api.get("/users/me/registrations");
  return data.items || [];
}

export async function loadEventParticipants(eventId, tbody, search = "") {
  tbody.innerHTML = `<tr><td colspan="6" class="text-center py-4 text-muted-cc">Loading participants...</td></tr>`;
  try {
    const params = new URLSearchParams();
    if (search) params.set("search", search);
    const data = await api.get(`/events/${encodeURIComponent(eventId)}/registrations?${params.toString()}`);
    const rows = data.items || [];
    if (rows.length === 0) {
      tbody.innerHTML = `<tr><td colspan="6" class="text-center py-4 text-muted-cc">No participants found.</td></tr>`;
      return;
    }
    tbody.innerHTML = rows
      .map(
        (r) => `
      <tr>
        <td class="fw-medium">${escapeHtml(r.student_name)}</td>
        <td>${escapeHtml(r.student_email)}</td>
        <td>${escapeHtml(r.department || "—")}</td>
        <td>${statusBadge(r.registration_status)}</td>
        <td>${statusBadge(r.attendance_status)}</td>
        <td class="small text-muted-cc">${escapeHtml(formatDateTime(r.registered_at))}</td>
      </tr>`
      )
      .join("");
  } catch (err) {
    showToast(err.message, "danger");
    tbody.innerHTML = `<tr><td colspan="6" class="text-center text-danger py-4">${escapeHtml(err.message)}</td></tr>`;
  }
}

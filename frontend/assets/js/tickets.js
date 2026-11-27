// Digital QR Tickets (qrcode.js)
import { api } from "./api.js";
import { escapeHtml, formatDate, renderEmptyState, statusBadge } from "./utils.js";

export async function loadMyTickets(container) {
  container.innerHTML = `<div class="col-12 text-center py-4 text-muted-cc">Loading your tickets...</div>`;
  try {
    const data = await api.get("/users/me/registrations");
    const items = data.items || [];
    if (items.length === 0) {
      renderEmptyState(
        container,
        "No tickets yet",
        "Register for a campus event to receive your digital QR pass.",
        "bi-ticket-perforated",
        `<a href="events.html" class="btn btn-cc-primary">Browse Events</a>`
      );
      return;
    }

    container.innerHTML = items
      .map(
        (reg) => `
      <div class="col-md-6 col-lg-4">
        <div class="cc-card p-3 h-100 d-flex flex-column">
          <div class="d-flex justify-content-between align-items-center mb-2">
            ${statusBadge(reg.registration_status)}
            ${statusBadge(reg.attendance_status)}
          </div>
          <h5 class="mb-1">${escapeHtml(reg.event_title)}</h5>
          <div class="small text-muted-cc mb-3 flex-grow-1">
            <div><i class="bi bi-calendar3 me-1"></i>${escapeHtml(formatDate(reg.event_date))}</div>
            <div><i class="bi bi-geo-alt me-1"></i>${escapeHtml(reg.venue)}</div>
          </div>
          <a href="ticket.html?registration_id=${encodeURIComponent(reg.registration_id)}" class="btn btn-cc-primary w-100">
            <i class="bi bi-qr-code me-1"></i>Open Digital Ticket
          </a>
        </div>
      </div>`
      )
      .join("");
  } catch (err) {
    renderEmptyState(container, "Failed to load tickets", err.message, "bi-exclamation-triangle");
  }
}

export async function renderSingleTicket(registrationId, container, qrContainerId) {
  try {
    const ticket = await api.get(`/registrations/${encodeURIComponent(registrationId)}/ticket`);
    container.innerHTML = `
      <div class="cc-ticket-card">
        <div class="cc-ticket-header">
          <div class="small text-uppercase opacity-75 mb-1">CampusConnect Official Pass</div>
          <h4 class="text-white mb-1">${escapeHtml(ticket.event_title)}</h4>
          <div class="small opacity-75">
            <i class="bi bi-calendar3 me-1"></i>${escapeHtml(formatDate(ticket.event_date))}
            ${ticket.start_time ? ` &middot; ${escapeHtml(ticket.start_time)}` : ""}
          </div>
        </div>
        <div class="p-4 text-center">
          <div class="cc-ticket-qr-box mb-3">
            <div id="${escapeHtml(qrContainerId)}"></div>
          </div>
          <div class="fw-bold fs-5 mb-1">${escapeHtml(ticket.student_name)}</div>
          <div class="small text-muted-cc mb-3">${escapeHtml(ticket.venue)}</div>
          <div class="d-flex justify-content-center gap-2 mb-3">
            ${statusBadge(ticket.registration_status)}
            ${statusBadge(ticket.attendance_status)}
          </div>
          <div class="p-2 bg-light rounded border small font-monospace">
            Ticket ID: <strong>${escapeHtml(ticket.ticket_short_code)}</strong>
          </div>
        </div>
      </div>
    `;

    const qrEl = document.getElementById(qrContainerId);
    if (qrEl && window.QRCode) {
      new window.QRCode(qrEl, {
        text: ticket.qr_payload,
        width: 196,
        height: 196,
        colorDark: "#0F172A",
        colorLight: "#FFFFFF",
        correctLevel: window.QRCode.CorrectLevel.M,
      });
    }
  } catch (err) {
    container.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
  }
}

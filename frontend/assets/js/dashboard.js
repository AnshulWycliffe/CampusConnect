// Student & Organizer Analytics Dashboards (Chart.js)
import { api } from "./api.js";
import { renderEventCard } from "./events.js";
import { escapeHtml, formatDate, renderEmptyState, statusBadge } from "./utils.js";

let regChartInstance = null;
let attChartInstance = null;

export async function initStudentDashboard() {
  const upcomingContainer = document.getElementById("student-upcoming-events");
  const myRegsBody = document.getElementById("student-my-registrations");
  const statRegistered = document.getElementById("stat-registered");
  const statAttended = document.getElementById("stat-attended");
  const statUpcoming = document.getElementById("stat-upcoming");

  try {
    const [eventsRes, regsRes] = await Promise.all([
      api.get("/events?limit=6"),
      api.get("/users/me/registrations"),
    ]);

    const events = eventsRes.items || [];
    const regs = regsRes.items || [];
    const confirmed = regs.filter((r) => r.registration_status === "CONFIRMED");
    const attended = confirmed.filter((r) => r.attendance_status === "ATTENDED");

    if (statRegistered) statRegistered.textContent = String(confirmed.length);
    if (statAttended) statAttended.textContent = String(attended.length);
    if (statUpcoming) statUpcoming.textContent = String(events.length);

    if (upcomingContainer) {
      if (events.length === 0) {
        renderEmptyState(upcomingContainer, "No upcoming events", "Check back soon for new campus events.");
      } else {
        upcomingContainer.innerHTML = events.map(renderEventCard).join("");
      }
    }

    if (myRegsBody) {
      if (regs.length === 0) {
        myRegsBody.innerHTML = `<tr><td colspan="5" class="text-center py-4 text-muted-cc">You have not registered for any events yet.</td></tr>`;
      } else {
        myRegsBody.innerHTML = regs
          .map(
            (r) => `
          <tr>
            <td class="fw-medium">${escapeHtml(r.event_title)}</td>
            <td>${escapeHtml(formatDate(r.event_date))}</td>
            <td>${statusBadge(r.registration_status)}</td>
            <td>${statusBadge(r.attendance_status)}</td>
            <td><a href="../ticket.html?registration_id=${encodeURIComponent(r.registration_id)}" class="btn btn-sm btn-cc-outline">Ticket</a></td>
          </tr>`
          )
          .join("");
      }
    }
  } catch (err) {
    if (upcomingContainer) renderEmptyState(upcomingContainer, "Error loading dashboard", err.message, "bi-exclamation-triangle");
  }
}

export async function initOrganizerDashboard() {
  try {
    const data = await api.get("/organizer/analytics");

    document.getElementById("org-total-events").textContent = String(data.total_events);
    document.getElementById("org-published-events").textContent = String(data.published_events);
    document.getElementById("org-total-regs").textContent = String(data.total_registrations);
    document.getElementById("org-total-att").textContent = String(data.total_attendees);

    const events = data.events || [];
    const tbody = document.getElementById("org-performance-table");
    if (tbody) {
      tbody.innerHTML =
        events.length === 0
          ? `<tr><td colspan="5" class="text-center py-4 text-muted-cc">No events created yet.</td></tr>`
          : events
              .map(
                (e) => `
            <tr>
              <td class="fw-medium">${escapeHtml(e.title)}</td>
              <td>${escapeHtml(formatDate(e.event_date))}</td>
              <td>${statusBadge(e.status)}</td>
              <td>${e.registered_count} / ${e.capacity}</td>
              <td>${e.attended_count}</td>
            </tr>`
              )
              .join("");
    }

    if (window.Chart && events.length > 0) {
      const labels = events.slice(0, 8).map((e) => e.title.slice(0, 18));
      const regCounts = events.slice(0, 8).map((e) => e.registered_count);
      const attCounts = events.slice(0, 8).map((e) => e.attended_count);

      const regCtx = document.getElementById("orgRegistrationChart");
      if (regCtx) {
        if (regChartInstance) regChartInstance.destroy();
        regChartInstance = new window.Chart(regCtx, {
          type: "bar",
          data: {
            labels,
            datasets: [
              { label: "Registrations", data: regCounts, backgroundColor: "#3B82F6", borderRadius: 6 },
              { label: "Checked In", data: attCounts, backgroundColor: "#22ADAE", borderRadius: 6 },
            ],
          },
          options: { responsive: true, plugins: { legend: { position: "bottom" } } },
        });
      }

      const attCtx = document.getElementById("orgAttendanceChart");
      if (attCtx) {
        if (attChartInstance) attChartInstance.destroy();
        const notAttended = Math.max(0, data.total_registrations - data.total_attendees);
        attChartInstance = new window.Chart(attCtx, {
          type: "doughnut",
          data: {
            labels: ["Attended", "Not Yet Checked In"],
            datasets: [{ data: [data.total_attendees, notAttended], backgroundColor: ["#16A34A", "#E2E8F0"] }],
          },
          options: { responsive: true, plugins: { legend: { position: "bottom" } } },
        });
      }
    }
  } catch (err) {
    console.error(err);
  }
}

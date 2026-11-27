// Admin Platform Overview, Organizer Governance, and Event Moderation
import { api } from "./api.js";
import { escapeHtml, formatDate, showToast, statusBadge } from "./utils.js";

export async function initAdminDashboard() {
  try {
    const data = await api.get("/admin/dashboard");
    document.getElementById("admin-students").textContent = String(data.total_students);
    document.getElementById("admin-organizers").textContent = String(data.total_organizers);
    document.getElementById("admin-events").textContent = String(data.total_events);
    document.getElementById("admin-registrations").textContent = String(data.total_registrations);
    document.getElementById("admin-attendance").textContent = String(data.total_attendance);

    const catEl = document.getElementById("adminCategoryChart");
    if (catEl && window.Chart) {
      const breakdown = data.category_breakdown || {};
      new window.Chart(catEl, {
        type: "bar",
        data: {
          labels: Object.keys(breakdown),
          datasets: [{ label: "Events by Category", data: Object.values(breakdown), backgroundColor: "#1E3A8A", borderRadius: 6 }],
        },
        options: { responsive: true, plugins: { legend: { display: false } } },
      });
    }
  } catch (err) {
    showToast(err.message, "danger");
  }
}

export async function loadAdminOrganizers(orgTbody, studentTbody) {
  try {
    const data = await api.get("/admin/organizers");
    const organizers = data.organizers || [];
    const students = data.students || [];

    if (orgTbody) {
      orgTbody.innerHTML =
        organizers.length === 0
          ? `<tr><td colspan="5" class="text-center py-4 text-muted-cc">No organizers found.</td></tr>`
          : organizers
              .map(
                (u) => `
            <tr>
              <td class="fw-medium">${escapeHtml(u.name)}</td>
              <td>${escapeHtml(u.email)}</td>
              <td>${escapeHtml(u.department || "—")}</td>
              <td>${statusBadge(u.status)}</td>
              <td>
                <button class="btn btn-sm btn-outline-danger" data-suspend="${escapeHtml(u.user_id)}">Suspend</button>
              </td>
            </tr>`
              )
              .join("");

      orgTbody.querySelectorAll("button[data-suspend]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          btn.disabled = true;
          try {
            await api.post(`/admin/organizers/${btn.dataset.suspend}/suspend`, {});
            showToast("Organizer suspended", "warning");
            await loadAdminOrganizers(orgTbody, studentTbody);
          } catch (err) {
            showToast(err.message, "danger");
            btn.disabled = false;
          }
        });
      });
    }

    if (studentTbody) {
      studentTbody.innerHTML =
        students.length === 0
          ? `<tr><td colspan="5" class="text-center py-4 text-muted-cc">No students found.</td></tr>`
          : students
              .map(
                (u) => `
            <tr>
              <td class="fw-medium">${escapeHtml(u.name)}</td>
              <td>${escapeHtml(u.email)}</td>
              <td>${escapeHtml(u.department || "—")}</td>
              <td>${statusBadge(u.status)}</td>
              <td>
                <button class="btn btn-sm btn-cc-primary" data-approve="${escapeHtml(u.user_id)}">Promote to Organizer</button>
              </td>
            </tr>`
              )
              .join("");

      studentTbody.querySelectorAll("button[data-approve]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          btn.disabled = true;
          try {
            await api.post(`/admin/organizers/${btn.dataset.approve}/approve`, {});
            showToast("User approved as Organizer", "success");
            await loadAdminOrganizers(orgTbody, studentTbody);
          } catch (err) {
            showToast(err.message, "danger");
            btn.disabled = false;
          }
        });
      });
    }
  } catch (err) {
    showToast(err.message, "danger");
  }
}

export async function loadAdminEvents(tbody) {
  try {
    const data = await api.get("/admin/events");
    const events = data.items || [];
    tbody.innerHTML =
      events.length === 0
        ? `<tr><td colspan="6" class="text-center py-4 text-muted-cc">No events on platform.</td></tr>`
        : events
            .map(
              (e) => `
          <tr>
            <td class="fw-medium">${escapeHtml(e.title)}</td>
            <td>${escapeHtml(e.organizer_name || "Organizer")}</td>
            <td>${escapeHtml(formatDate(e.event_date))}</td>
            <td>${e.registered_count} / ${e.capacity}</td>
            <td>${statusBadge(e.status)}</td>
            <td>
              <div class="d-flex gap-1">
                <button class="btn btn-sm btn-success" data-mod="PUBLISH" data-id="${escapeHtml(e.event_id)}">Publish</button>
                <button class="btn btn-sm btn-outline-danger" data-mod="CANCEL" data-id="${escapeHtml(e.event_id)}">Cancel</button>
              </div>
            </td>
          </tr>`
            )
            .join("");

    tbody.querySelectorAll("button[data-mod]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        btn.disabled = true;
        try {
          await api.post(`/admin/events/${btn.dataset.id}/moderate`, { action: btn.dataset.mod });
          showToast(`Event moderation applied: ${btn.dataset.mod}`, "success");
          await loadAdminEvents(tbody);
        } catch (err) {
          showToast(err.message, "danger");
          btn.disabled = false;
        }
      });
    });
  } catch (err) {
    showToast(err.message, "danger");
  }
}

// Event Discovery, Details, Creation, Editing, and S3 Poster Upload
import { api } from "./api.js";
import { getBasePath } from "./config.js";
import { escapeHtml, formatDate, renderEmptyState, renderSkeletonCards, showToast, statusBadge } from "./utils.js";

export function renderEventCard(event) {
  const base = getBasePath();
  const isFull = event.available_seats <= 0;
  const posterHtml = event.poster_url
    ? `<img src="${escapeHtml(event.poster_url)}" alt="${escapeHtml(event.title)}" class="cc-event-poster" />`
    : `<div class="cc-event-poster-placeholder"><i class="bi bi-calendar-event"></i></div>`;

  return `
    <div class="col-md-6 col-lg-4">
      <div class="cc-card cc-card-hover cc-event-card">
        ${posterHtml}
        <div class="p-3 d-flex flex-column flex-grow-1">
          <div class="d-flex justify-content-between align-items-center mb-2">
            <span class="cc-badge cc-badge-category">${escapeHtml(event.category)}</span>
            <span class="small ${isFull ? "text-danger fw-semibold" : "text-muted-cc"}">
              ${isFull ? "Full" : `${event.available_seats} seats left`}
            </span>
          </div>
          <h5 class="mb-1">${escapeHtml(event.title)}</h5>
          <p class="small text-muted-cc mb-3 flex-grow-1">${escapeHtml(event.short_description || event.description.slice(0, 95))}</p>
          <div class="small text-muted-cc mb-3">
            <div><i class="bi bi-calendar3 me-1"></i>${escapeHtml(formatDate(event.event_date))} &middot; ${escapeHtml(event.start_time)}</div>
            <div><i class="bi bi-geo-alt me-1"></i>${escapeHtml(event.venue)}</div>
            <div><i class="bi bi-person me-1"></i>${escapeHtml(event.organizer_name || "Campus Organizer")}</div>
          </div>
          <a href="${base}/event-details.html?id=${encodeURIComponent(event.event_id)}" class="btn btn-cc-primary w-100">
            View Details
          </a>
        </div>
      </div>
    </div>
  `;
}

export async function loadPublicEvents(container, { category = "ALL", search = "", limit = 20 } = {}) {
  renderSkeletonCards(container, 3);
  try {
    const params = new URLSearchParams({ limit: String(limit) });
    if (category && category !== "ALL") params.set("category", category);
    if (search) params.set("search", search);

    const data = await api.get(`/events?${params.toString()}`);
    const items = data.items || [];
    if (items.length === 0) {
      renderEmptyState(container, "No events found", "Try adjusting your search or category filter.");
      return [];
    }
    container.innerHTML = items.map(renderEventCard).join("");
    return items;
  } catch (err) {
    renderEmptyState(container, "Unable to load events", err.message, "bi-exclamation-triangle");
    return [];
  }
}

export async function uploadPosterToS3(file) {
  const presign = await api.post("/uploads/presigned-url", {
    filename: file.name,
    content_type: file.type,
    file_size: file.size,
  });

  const putResp = await fetch(presign.upload_url, {
    method: "PUT",
    headers: { "Content-Type": file.type },
    body: file,
  });
  if (!putResp.ok) {
    throw new Error("Failed to upload poster to S3");
  }
  return presign.poster_url;
}

export async function loadOrganizerEventsTable(tbody) {
  tbody.innerHTML = `<tr><td colspan="6" class="text-center py-4 text-muted-cc">Loading events...</td></tr>`;
  try {
    const data = await api.get("/organizer/events");
    const events = data.items || [];
    if (events.length === 0) {
      tbody.innerHTML = `<tr><td colspan="6" class="text-center py-4 text-muted-cc">No events created yet.</td></tr>`;
      return;
    }
    tbody.innerHTML = events
      .map(
        (ev) => `
      <tr>
        <td>
          <div class="fw-semibold">${escapeHtml(ev.title)}</div>
          <div class="small text-muted-cc">${escapeHtml(ev.category)} &middot; ${escapeHtml(ev.venue)}</div>
        </td>
        <td>${escapeHtml(formatDate(ev.event_date))}<div class="small text-muted-cc">${escapeHtml(ev.start_time)} - ${escapeHtml(ev.end_time)}</div></td>
        <td>${ev.registered_count} / ${ev.capacity}</td>
        <td>${ev.attended_count}</td>
        <td>${statusBadge(ev.status)}</td>
        <td>
          <div class="d-flex flex-wrap gap-1">
            ${
              ev.status === "DRAFT"
                ? `<button class="btn btn-sm btn-success" data-action="publish" data-id="${escapeHtml(ev.event_id)}">Publish</button>`
                : ""
            }
            ${
              ev.status === "PUBLISHED"
                ? `<button class="btn btn-sm btn-outline-secondary" data-action="unpublish" data-id="${escapeHtml(ev.event_id)}">Unpublish</button>`
                : ""
            }
            ${
              ev.status !== "CANCELLED"
                ? `<button class="btn btn-sm btn-outline-danger" data-action="cancel" data-id="${escapeHtml(ev.event_id)}">Cancel</button>`
                : ""
            }
            <a href="registrations.html?event_id=${encodeURIComponent(ev.event_id)}" class="btn btn-sm btn-cc-outline">Participants</a>
            <a href="attendance.html?event_id=${encodeURIComponent(ev.event_id)}" class="btn btn-sm btn-cc-primary">Scan QR</a>
          </div>
        </td>
      </tr>`
      )
      .join("");

    tbody.querySelectorAll("button[data-action]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = btn.dataset.id;
        const action = btn.dataset.action;
        const statusMap = { publish: "PUBLISHED", unpublish: "DRAFT", cancel: "CANCELLED" };
        btn.disabled = true;
        try {
          await api.put(`/events/${id}`, { status: statusMap[action] });
          showToast(`Event updated to ${statusMap[action]}`, "success");
          await loadOrganizerEventsTable(tbody);
        } catch (err) {
          showToast(err.message, "danger");
          btn.disabled = false;
        }
      });
    });
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="6" class="text-center text-danger py-4">${escapeHtml(err.message)}</td></tr>`;
  }
}

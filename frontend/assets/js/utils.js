// CampusConnect Shared Utilities

export function escapeHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

export function getQueryParam(name) {
  return new URLSearchParams(window.location.search).get(name);
}

export function formatDate(dateStr) {
  if (!dateStr) return "TBD";
  const d = new Date(dateStr + "T00:00:00");
  if (Number.isNaN(d.getTime())) return dateStr;
  return d.toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric", year: "numeric" });
}

export function formatDateTime(isoStr) {
  if (!isoStr) return "TBD";
  const d = new Date(isoStr);
  if (Number.isNaN(d.getTime())) return isoStr;
  return d.toLocaleString(undefined, { month: "short", day: "numeric", year: "numeric", hour: "2-digit", minute: "2-digit" });
}

export function showToast(message, type = "info") {
  let container = document.getElementById("cc-toast-container");
  if (!container) {
    container = document.createElement("div");
    container.id = "cc-toast-container";
    container.className = "cc-toast-container";
    document.body.appendChild(container);
  }
  const iconMap = {
    success: "bi-check-circle-fill text-success",
    warning: "bi-exclamation-triangle-fill text-warning",
    danger: "bi-x-circle-fill text-danger",
    info: "bi-info-circle-fill text-primary",
  };
  const toast = document.createElement("div");
  toast.className = `cc-toast cc-toast-${type}`;
  toast.innerHTML = `
    <i class="bi ${iconMap[type] || iconMap.info} fs-5"></i>
    <div class="flex-grow-1">${escapeHtml(message)}</div>
    <button type="button" class="btn-close btn-sm" aria-label="Close"></button>
  `;
  toast.querySelector(".btn-close").addEventListener("click", () => toast.remove());
  container.appendChild(toast);
  setTimeout(() => toast.remove(), 4500);
}

export function renderSkeletonCards(container, count = 3) {
  if (!container) return;
  container.innerHTML = Array.from({ length: count })
    .map(
      () => `
      <div class="col-md-6 col-lg-4">
        <div class="cc-card p-3">
          <div class="cc-skeleton mb-3" style="height: 160px;"></div>
          <div class="cc-skeleton mb-2" style="height: 20px; width: 70%;"></div>
          <div class="cc-skeleton mb-2" style="height: 14px; width: 90%;"></div>
          <div class="cc-skeleton" style="height: 36px; width: 100%;"></div>
        </div>
      </div>`
    )
    .join("");
}

export function renderEmptyState(container, title, subtitle, icon = "bi-calendar-x", actionHtml = "") {
  if (!container) return;
  container.innerHTML = `
    <div class="col-12">
      <div class="cc-empty-state">
        <i class="bi ${escapeHtml(icon)} d-block"></i>
        <h5 class="mb-1">${escapeHtml(title)}</h5>
        <p class="text-muted-cc mb-3">${escapeHtml(subtitle)}</p>
        ${actionHtml}
      </div>
    </div>
  `;
}

export function statusBadge(status) {
  const normalized = (status || "").toUpperCase();
  const clsMap = {
    PUBLISHED: "cc-badge-published",
    CONFIRMED: "cc-badge-confirmed",
    ACTIVE: "cc-badge-active",
    ATTENDED: "cc-badge-attended",
    DRAFT: "cc-badge-draft",
    NOT_ATTENDED: "cc-badge-pending",
    CANCELLED: "cc-badge-cancelled",
    SUSPENDED: "cc-badge-suspended",
    COMPLETED: "cc-badge-completed",
  };
  const cls = clsMap[normalized] || "cc-badge-category";
  return `<span class="cc-badge ${cls}">${escapeHtml(normalized.replace("_", " "))}</span>`;
}

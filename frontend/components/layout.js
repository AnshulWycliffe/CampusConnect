// Shared Navbar, Sidebar, and Footer Components
import { getBasePath } from "../assets/js/config.js";
import { getCurrentUser, logout } from "../assets/js/auth.js";
import { escapeHtml } from "../assets/js/utils.js";

export function renderLayout(activeSidebarKey = "") {
  const base = getBasePath();
  const user = getCurrentUser();

  const navEl = document.getElementById("cc-navbar");
  if (navEl) {
    let dashboardHref = `${base}/student/dashboard.html`;
    if (user?.role === "ORGANIZER") dashboardHref = `${base}/organizer/dashboard.html`;
    if (user?.role === "ADMIN") dashboardHref = `${base}/admin/dashboard.html`;

    navEl.innerHTML = `
      <nav class="navbar navbar-expand-lg cc-navbar sticky-top">
        <div class="container-fluid px-3 px-lg-4">
          <a class="cc-brand" href="${base}/index.html">
            <span class="cc-brand-badge"><i class="bi bi-calendar2-check-fill"></i></span>
            <span>CampusConnect</span>
          </a>
          <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#ccNavMenu">
            <span class="navbar-toggler-icon"></span>
          </button>
          <div class="collapse navbar-collapse" id="ccNavMenu">
            <ul class="navbar-nav me-auto ms-lg-4 gap-lg-2">
              <li class="nav-item"><a class="nav-link" href="${base}/events.html">Events</a></li>
              ${user ? `<li class="nav-item"><a class="nav-link" href="${base}/my-tickets.html">My Tickets</a></li>` : ""}
              ${user ? `<li class="nav-item"><a class="nav-link" href="${dashboardHref}">Dashboard</a></li>` : ""}
            </ul>
            <div class="d-flex align-items-center gap-2">
              ${
                user
                  ? `
                <span class="badge bg-light text-dark border px-2 py-1">${escapeHtml(user.role)}</span>
                <span class="small fw-medium d-none d-md-inline">${escapeHtml(user.name)}</span>
                <button id="cc-logout-btn" class="btn btn-sm btn-cc-outline">
                  <i class="bi bi-box-arrow-right me-1"></i>Logout
                </button>`
                  : `
                <a href="${base}/login.html" class="btn btn-sm btn-cc-outline">Sign In</a>
                <a href="${base}/register.html" class="btn btn-sm btn-cc-primary">Get Started</a>`
              }
            </div>
          </div>
        </div>
      </nav>
    `;

    const logoutBtn = document.getElementById("cc-logout-btn");
    if (logoutBtn) logoutBtn.addEventListener("click", logout);
  }

  const sidebarEl = document.getElementById("cc-sidebar");
  if (sidebarEl && user) {
    const menus = {
      STUDENT: [
        { key: "dashboard", label: "Dashboard", icon: "bi-grid-1x2", href: `${base}/student/dashboard.html` },
        { key: "events", label: "Discover Events", icon: "bi-compass", href: `${base}/events.html` },
        { key: "tickets", label: "My Tickets", icon: "bi-qr-code", href: `${base}/my-tickets.html` },
      ],
      ORGANIZER: [
        { key: "dashboard", label: "Overview", icon: "bi-bar-chart-line", href: `${base}/organizer/dashboard.html` },
        { key: "create", label: "Create Event", icon: "bi-plus-circle", href: `${base}/organizer/create-event.html` },
        { key: "manage", label: "Manage Events", icon: "bi-calendar-event", href: `${base}/organizer/manage-events.html` },
        { key: "registrations", label: "Participants", icon: "bi-people", href: `${base}/organizer/registrations.html` },
        { key: "attendance", label: "QR Scanner", icon: "bi-qr-code-scan", href: `${base}/organizer/attendance.html` },
      ],
      ADMIN: [
        { key: "dashboard", label: "Platform Overview", icon: "bi-speedometer2", href: `${base}/admin/dashboard.html` },
        { key: "organizers", label: "Organizers", icon: "bi-person-check", href: `${base}/admin/organizers.html` },
        { key: "events", label: "Moderate Events", icon: "bi-shield-check", href: `${base}/admin/manage-events.html` },
      ],
    };

    const items = menus[user.role] || menus.STUDENT;
    sidebarEl.innerHTML = `
      <aside class="cc-sidebar">
        <ul class="cc-sidebar-nav">
          ${items
            .map(
              (item) => `
            <li>
              <a href="${item.href}" class="cc-sidebar-link ${item.key === activeSidebarKey ? "active" : ""}">
                <i class="bi ${item.icon}"></i>
                <span>${escapeHtml(item.label)}</span>
              </a>
            </li>`
            )
            .join("")}
        </ul>
      </aside>
    `;
  }

  const footerEl = document.getElementById("cc-footer");
  if (footerEl) {
    footerEl.innerHTML = `
      <footer class="cc-footer mt-auto">
        <div class="container d-flex flex-column flex-md-row justify-content-between align-items-center gap-2">
          <div><strong>CampusConnect</strong> &middot; One Campus. Every Event. One Platform.</div>
          <div class="small">Built on AWS Serverless &middot; Techfest IIT Bombay &times; AWS ShipIt 2026</div>
        </div>
      </footer>
    `;
  }
}

// Shared App Shell builder for SEARS dashboard pages.
// Renders the 240px sidebar, role-coloured avatar, white header bar, and responsive toggle.

const SHELL_ICONS = {
  brand: `<svg width="24" height="24" viewBox="0 0 64 64" fill="none" aria-hidden="true"><rect x="4" y="4" width="56" height="56" rx="16" fill="#0052CC"/><rect x="26" y="14" width="12" height="36" rx="3" fill="#FFFFFF"/><rect x="14" y="26" width="36" height="12" rx="3" fill="#FFFFFF"/><path d="M12 32H22L26 24L31 40L36 27L39 32H52" stroke="#0052CC" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/><circle cx="51" cy="13" r="7" fill="#22C55E" stroke="#FFFFFF" stroke-width="2.2"/></svg>`,
  dashboard: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="7" height="9" rx="1"/><rect x="14" y="3" width="7" height="5" rx="1"/><rect x="14" y="12" width="7" height="9" rx="1"/><rect x="3" y="16" width="7" height="5" rx="1"/></svg>`,
  list: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 5H7a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-2"/><rect x="9" y="3" width="6" height="4" rx="1"/><path d="M9 12h6M9 16h6"/></svg>`,
  dispatch: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>`,
  ambulance: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 10H6M8 8v4"/><path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2"/><path d="M19 18h2a1 1 0 0 0 1-1v-3.65a1 1 0 0 0-.22-.624l-3.48-4.35A1 1 0 0 0 17.52 8H14"/><circle cx="17" cy="18" r="2"/><circle cx="7" cy="18" r="2"/></svg>`,
  users: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>`,
  reports: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 3v18h18"/><path d="M18 17V9M13 17V5M8 17v-3"/></svg>`,
  map: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polygon points="3 6 9 3 15 6 21 3 21 18 15 21 9 18 3 21"/><line x1="9" y1="3" x2="9" y2="18"/><line x1="15" y1="6" x2="15" y2="21"/></svg>`,
  plus: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M12 8v8M8 12h8"/></svg>`,
  history: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l4 2"/></svg>`,
  profile: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>`,
  logout: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/></svg>`,
  menu: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><line x1="4" y1="7" x2="20" y2="7"/><line x1="4" y1="12" x2="20" y2="12"/><line x1="4" y1="17" x2="20" y2="17"/></svg>`,
  calendar: `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>`,
};

const ROLE_LABELS = {
  admin: "Admin | System Admin",
  driver: "Ambulance Driver",
  dispatcher: "Dispatcher",
  citizen: "Patient",
};

function formatTodayDate() {
  return new Date().toLocaleDateString("en-US", {
    weekday: "long",
    day: "2-digit",
    month: "long",
    year: "numeric",
  });
}

// Wrap page content inside the 240px sidebar + white header shell.
// options: { pageTitle, role, navItems: [{ id, label, icon }], onNavigate }
function mountShell(options) {
  const role = options.role || localStorage.getItem("sears_role") || "citizen";
  const userName = localStorage.getItem("sears_name") || "User";
  const initial = userName.trim().charAt(0).toUpperCase() || "S";
  const roleLabel = ROLE_LABELS[role] || role;
  const navItems = options.navItems || [];

  const mainContent = document.getElementById("pageContent");
  if (!mainContent) return;

  const shell = document.createElement("div");
  shell.className = "app-shell";

  const navMarkup = navItems.map((item, index) => {
    const iconSvg = SHELL_ICONS[item.icon] || SHELL_ICONS.dashboard;
    const activeClass = index === 0 ? " is-active" : "";
    return `<button type="button" class="sidebar-link${activeClass}" data-view="${esc(item.id)}">
      <span class="sidebar-link-icon">${iconSvg}</span>
      <span>${esc(item.label)}</span>
    </button>`;
  }).join("");

  shell.innerHTML = `
    <div class="sidebar-backdrop" id="sidebarBackdrop" aria-hidden="true"></div>
    <aside class="sidebar" id="appSidebar" aria-label="Primary Navigation">
      <div class="sidebar-brand">
        <span class="sidebar-brand-icon">${SHELL_ICONS.brand}</span>
        <span class="sidebar-brand-name">SEARS</span>
      </div>

      <div class="sidebar-profile">
        <div class="sidebar-avatar sidebar-avatar--${esc(role)}">${esc(initial)}</div>
        <p class="sidebar-user-name">${esc(userName)}</p>
        <span class="sidebar-user-role">
          <span class="sidebar-role-dot sidebar-role-dot--${esc(role)}"></span>
          <span>${esc(roleLabel)}</span>
        </span>
      </div>

      <nav class="sidebar-nav" id="sidebarNav">
        ${navMarkup}
      </nav>

      <div class="sidebar-footer">
        <button type="button" class="sidebar-logout" id="shellLogoutBtn">
          ${SHELL_ICONS.logout}
          <span>Logout</span>
        </button>
        <div class="sidebar-version">SEARS v1.0</div>
      </div>
    </aside>

    <div class="app-main">
      <header class="app-header">
        <div class="app-header-left">
          <button type="button" class="menu-toggle" id="sidebarToggleBtn" aria-label="Toggle navigation menu" aria-expanded="true">
            ${SHELL_ICONS.menu}
          </button>
          <h1 class="app-header-title" id="headerPageTitle">${esc(options.pageTitle || "SEARS")}</h1>
        </div>
        <div class="app-header-date">
          ${SHELL_ICONS.calendar}
          <span>${esc(formatTodayDate())}</span>
        </div>
      </header>
      <main class="app-content" id="appMainArea"></main>
    </div>
  `;

  // Move existing page sections into the shell main area.
  const mainArea = shell.querySelector("#appMainArea");
  mainContent.parentNode.insertBefore(shell, mainContent);
  mainArea.appendChild(mainContent);

  const toggleBtn = shell.querySelector("#sidebarToggleBtn");
  const backdrop = shell.querySelector("#sidebarBackdrop");
  const navEl = shell.querySelector("#sidebarNav");
  const logoutBtn = shell.querySelector("#shellLogoutBtn");

  function closeMobileDrawer() {
    document.body.classList.remove("sidebar-open");
    backdrop.classList.remove("is-open");
    toggleBtn.setAttribute("aria-expanded", "false");
  }

  toggleBtn.addEventListener("click", () => {
    const isMobile = window.innerWidth <= 900;
    if (isMobile) {
      const opening = !document.body.classList.contains("sidebar-open");
      document.body.classList.toggle("sidebar-open", opening);
      backdrop.classList.toggle("is-open", opening);
      toggleBtn.setAttribute("aria-expanded", String(opening));
    } else {
      const collapsed = document.body.classList.toggle("sidebar-collapsed");
      toggleBtn.setAttribute("aria-expanded", String(!collapsed));
      setTimeout(() => window.dispatchEvent(new Event("resize")), 240);
    }
  });

  backdrop.addEventListener("click", closeMobileDrawer);
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && document.body.classList.contains("sidebar-open")) {
      closeMobileDrawer();
    }
  });

  logoutBtn.addEventListener("click", logout);

  function activateView(viewId) {
    navEl.querySelectorAll(".sidebar-link").forEach((btn) => {
      btn.classList.toggle("is-active", btn.dataset.view === viewId);
    });

    const sections = mainContent.querySelectorAll(".view-section");
    if (sections.length) {
      sections.forEach((sec) => {
        sec.classList.toggle("is-active", sec.id === "view-" + viewId);
      });
    }

    if (window.innerWidth <= 900) {
      closeMobileDrawer();
    }

    if (typeof options.onNavigate === "function") {
      options.onNavigate(viewId);
    }

    // Help Leaflet maps recalculate size when becoming visible.
    setTimeout(() => window.dispatchEvent(new Event("resize")), 60);
  }

  navEl.addEventListener("click", (e) => {
    const btn = e.target.closest(".sidebar-link");
    if (!btn) return;
    activateView(btn.dataset.view);
  });

  return { activateView };
}

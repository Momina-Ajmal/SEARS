// Admin Control Panel controller for admin.html.

requireRole("admin");

const adminName = localStorage.getItem("sears_name") || "System Admin";
document.getElementById("adminWelcomeName").textContent = adminName;

const VIEW_TITLES = {
  dashboard: "Admin Control Panel",
  requests: "Emergency Queue & Dispatches",
  approvals: "Pending User Approvals",
  drivers: "Driver Management",
  ambulances: "Ambulance Fleet",
  reports: "Operations Reports",
  profile: "My Profile",
};

const shell = mountShell({
  pageTitle: "Admin Control Panel",
  role: "admin",
  navItems: [
    { id: "dashboard", label: "Dashboard", icon: "dashboard" },
    { id: "requests", label: "All Requests", icon: "list" },
    { id: "approvals", label: "User Approvals", icon: "users" },
    { id: "drivers", label: "Drivers", icon: "dispatch" },
    { id: "ambulances", label: "Ambulances", icon: "ambulance" },
    { id: "reports", label: "Reports", icon: "reports" },
    { id: "profile", label: "My Profile", icon: "profile" },
  ],
  onNavigate(viewId) {
    const titleEl = document.getElementById("headerPageTitle");
    if (titleEl) {
      titleEl.textContent = VIEW_TITLES[viewId] || "Admin Control Panel";
    }
  },
});

let cachedAmbs = [];
let cachedDispatches = [];

// Load dashboard stats and pending emergency queue together.
async function loadDashboard() {
  const queueBody = document.getElementById("dashQueueBody");
  queueBody.innerHTML = renderLoadingRow(6, "Loading pending requests...");
  clearFlash("dashMsg");

  const results = await Promise.allSettled([
    api("/api/emergencies/queue"),
    api("/api/ambulances/"),
    api("/api/dispatches/"),
    api("/api/admin/pending-users"),
  ]);

  const [queueRes, ambRes, dispRes, usersRes] = results;
  const errors = [];

  if (queueRes.status === "fulfilled") {
    const queueList = queueRes.value.queue || [];
    document.getElementById("statPendingRequests").textContent = String(queueList.length);
    renderDashboardQueue(queueList);
  } else {
    document.getElementById("statPendingRequests").textContent = "-";
    queueBody.innerHTML = `<tr><td colspan="6">${renderErrorState(queueRes.reason.message)}</td></tr>`;
    errors.push(queueRes.reason.message);
  }

  if (ambRes.status === "fulfilled") {
    cachedAmbs = listOf(ambRes.value, "ambulances");
    const availableCount = cachedAmbs.filter((a) => a.status === "available").length;
    document.getElementById("statAvailableAmbs").textContent = String(availableCount);
    renderAmbulancesTable(cachedAmbs);
  } else {
    document.getElementById("statAvailableAmbs").textContent = "-";
    errors.push(ambRes.reason.message);
  }

  if (dispRes.status === "fulfilled") {
    cachedDispatches = listOf(dispRes.value, "dispatches");
    const completedCount = cachedDispatches.filter((d) => d.status === "completed").length;
    document.getElementById("statCompletedDispatches").textContent = String(completedCount);
    renderDispatchesTable(cachedDispatches);
  } else {
    document.getElementById("statCompletedDispatches").textContent = "-";
    errors.push(dispRes.reason.message);
  }

  if (usersRes.status === "fulfilled") {
    const pendingList = listOf(usersRes.value, "users");
    document.getElementById("statPendingUsers").textContent = String(pendingList.length);
    renderPendingUsersTable(pendingList);
  } else {
    document.getElementById("statPendingUsers").textContent = "-";
    errors.push(usersRes.reason.message);
  }

  renderReportsSummary();

  if (errors.length) {
    flash("dashMsg", errors[0], false);
  }
}

function renderDashboardQueue(list) {
  const body = document.getElementById("dashQueueBody");
  if (!list.length) {
    body.innerHTML = renderEmptyRow(6, "No pending emergency requests right now.");
    return;
  }

  body.innerHTML = list.map((e) => {
    const urgentClass = Number(e.severity) >= 4 ? "is-urgent-row" : "";
    return `<tr class="${urgentClass}">
      <td>#${esc(e.emergency_id)}</td>
      <td>${esc(e.citizen_name)}<br><span class="muted-text">${esc(e.citizen_phone)}</span></td>
      <td>${esc(e.emergency_type)}</td>
      <td>${severityBadge(e.severity)}</td>
      <td>${esc(e.address || "Coordinates only")}</td>
      <td>${esc(fmtTime(e.created_at))}</td>
    </tr>`;
  }).join("");
}

function renderPendingUsersTable(list) {
  const body = document.getElementById("pending");
  if (!list.length) {
    body.innerHTML = renderEmptyRow(8, "No accounts are waiting for approval.");
    return;
  }

  body.innerHTML = list.map((u) => `<tr>
    <td>${esc(u.user_id)}</td>
    <td>${esc(u.first_name)} ${esc(u.last_name)}</td>
    <td>${esc(u.email)}</td>
    <td>${esc(u.phone_number)}</td>
    <td>${esc(u.username)}</td>
    <td>${badge(u.role, "pending")}</td>
    <td>${esc(fmtTime(u.created_at))}</td>
    <td>
      <div class="inline-actions">
        <button type="button" class="btn btn-success-soft btn-sm" data-act="approve" data-id="${esc(u.user_id)}">Approve</button>
        <button type="button" class="btn btn-danger-soft btn-sm" data-act="reject" data-id="${esc(u.user_id)}">Reject</button>
      </div>
    </td>
  </tr>`).join("");
}

async function loadPending() {
  const body = document.getElementById("pending");
  body.innerHTML = renderLoadingRow(8, "Loading pending accounts...");
  try {
    const list = listOf(await api("/api/admin/pending-users"), "users");
    document.getElementById("statPendingUsers").textContent = String(list.length);
    renderPendingUsersTable(list);
  } catch (err) {
    body.innerHTML = `<tr><td colspan="8">${renderErrorState(err.message)}</td></tr>`;
    flash("msg1", err.message, false);
  }
}

async function loadDrivers() {
  const body = document.getElementById("drivers");
  body.innerHTML = renderLoadingRow(5, "Loading drivers...");
  try {
    const list = listOf(await api("/api/drivers/"), "drivers");
    if (!list.length) {
      body.innerHTML = renderEmptyRow(5, "No driver profiles yet.");
      return;
    }
    body.innerHTML = list.map((d) => `<tr>
      <td>${esc(pick(d, "driver_id", "id"))}</td>
      <td>${esc(pick(d, "user_id"))}</td>
      <td>${esc(d.first_name)} ${esc(d.last_name)}</td>
      <td>${esc(d.phone_number)}</td>
      <td>${esc(pick(d, "license_number", "licence_number"))}</td>
    </tr>`).join("");
  } catch (err) {
    body.innerHTML = `<tr><td colspan="5">${renderErrorState(err.message)}</td></tr>`;
    flash("msg2", err.message, false);
  }
}

function renderAmbulancesTable(list) {
  const body = document.getElementById("ambulances");
  if (!list.length) {
    body.innerHTML = renderEmptyRow(5, "No ambulances added yet.");
    return;
  }

  body.innerHTML = list.map((a) => `<tr>
    <td>${esc(pick(a, "ambulance_id", "id"))}</td>
    <td><strong>${esc(pick(a, "plate_number"))}</strong></td>
    <td>${esc(pick(a, "model") || "-")}</td>
    <td>${esc(a.driver_name || (a.driver_id ? "Driver #" + a.driver_id : "Unassigned"))}</td>
    <td>${statusBadge(pick(a, "status"))}</td>
  </tr>`).join("");
}

async function loadAmbulances() {
  const body = document.getElementById("ambulances");
  body.innerHTML = renderLoadingRow(5, "Loading ambulances...");
  try {
    cachedAmbs = listOf(await api("/api/ambulances/"), "ambulances");
    const availableCount = cachedAmbs.filter((a) => a.status === "available").length;
    document.getElementById("statAvailableAmbs").textContent = String(availableCount);
    renderAmbulancesTable(cachedAmbs);
    renderReportsSummary();
  } catch (err) {
    body.innerHTML = `<tr><td colspan="5">${renderErrorState(err.message)}</td></tr>`;
    flash("msg3", err.message, false);
  }
}

function renderDispatchesTable(list) {
  const body = document.getElementById("adminDispatchesBody");
  if (!list.length) {
    body.innerHTML = renderEmptyRow(8, "No dispatches recorded yet.");
    return;
  }

  body.innerHTML = list.map((d) => {
    const done = ["completed", "cancelled"].includes(d.status);
    const actionBtn = done
      ? `<span class="muted-text">Closed</span>`
      : `<button type="button" class="btn btn-success-soft btn-sm" data-done="${esc(d.dispatch_id)}">Mark Completed</button>`;

    return `<tr>
      <td>#${esc(d.dispatch_id)}</td>
      <td>#${esc(d.emergency_id)} ${esc(d.emergency_type)} ${severityBadge(d.severity)}</td>
      <td>${esc(d.plate_number)}</td>
      <td>${d.distance_km == null ? "-" : esc(d.distance_km) + " km"}</td>
      <td>${d.eta_minutes == null ? "-" : esc(d.eta_minutes) + " min"}</td>
      <td>${statusBadge(d.status)}</td>
      <td>${esc(fmtTime(d.assigned_at))}</td>
      <td>${actionBtn}</td>
    </tr>`;
  }).join("");
}

async function loadDispatches() {
  const body = document.getElementById("adminDispatchesBody");
  body.innerHTML = renderLoadingRow(8, "Loading dispatches...");
  try {
    cachedDispatches = listOf(await api("/api/dispatches/"), "dispatches");
    const completedCount = cachedDispatches.filter((d) => d.status === "completed").length;
    document.getElementById("statCompletedDispatches").textContent = String(completedCount);
    renderDispatchesTable(cachedDispatches);
    renderReportsSummary();
  } catch (err) {
    body.innerHTML = `<tr><td colspan="8">${renderErrorState(err.message)}</td></tr>`;
    flash("requestsMsg", err.message, false);
  }
}

function renderReportsSummary() {
  const container = document.getElementById("reportsBody");
  const avail = cachedAmbs.filter((a) => a.status === "available").length;
  const busy = cachedAmbs.filter((a) => a.status === "busy").length;
  const offline = cachedAmbs.filter((a) => a.status === "offline").length;

  const activeDisp = cachedDispatches.filter((d) => ["assigned", "en_route", "arrived"].includes(d.status)).length;
  const doneDisp = cachedDispatches.filter((d) => d.status === "completed").length;
  const cancelledDisp = cachedDispatches.filter((d) => d.status === "cancelled").length;

  container.innerHTML = `<div class="grid-2">
    <div class="card card--accent-blue" style="margin-bottom:0">
      <h3 class="card-title">Fleet Breakdown</h3>
      <p class="card-sub">Total vehicles: ${cachedAmbs.length}</p>
      <p>${statusBadge("available")}: <strong>${avail}</strong></p>
      <p>${statusBadge("busy")}: <strong>${busy}</strong></p>
      <p>${statusBadge("offline")}: <strong>${offline}</strong></p>
    </div>
    <div class="card card--accent-green" style="margin-bottom:0">
      <h3 class="card-title">Dispatch Breakdown</h3>
      <p class="card-sub">Total dispatches: ${cachedDispatches.length}</p>
      <p>${statusBadge("en_route")}: <strong>${activeDisp}</strong> active</p>
      <p>${statusBadge("completed")}: <strong>${doneDisp}</strong> completed</p>
      <p>${statusBadge("cancelled")}: <strong>${cancelledDisp}</strong> cancelled</p>
    </div>
  </div>`;
}

function renderProfile() {
  const userId = localStorage.getItem("sears_user_id") || "Not cached (re-login to view)";
  document.getElementById("adminProfileBody").innerHTML = `
    <div class="form-row">
      <div class="form-field">
        <label class="form-label">First Name</label>
        <input class="form-input" value="${esc(adminName)}" readonly>
      </div>
      <div class="form-field">
        <label class="form-label">Role</label>
        <input class="form-input" value="Administrator" readonly>
      </div>
    </div>
    <div class="form-field">
      <label class="form-label">User ID</label>
      <input class="form-input" value="${esc(userId)}" readonly>
    </div>
    <p class="muted-text">Email and phone details are not shown because no profile read endpoint exists in the backend yet.</p>
  `;
}

// Button and form handlers
document.getElementById("refreshDashBtn").addEventListener("click", loadDashboard);
document.getElementById("refreshPendingBtn").addEventListener("click", loadPending);
document.getElementById("refreshDriversBtn").addEventListener("click", loadDrivers);
document.getElementById("refreshAmbsBtn").addEventListener("click", loadAmbulances);

document.getElementById("pending").addEventListener("click", async (e) => {
  const btn = e.target.closest("button[data-act]");
  if (!btn) return;
  const { act, id } = btn.dataset;
  btn.disabled = true;
  try {
    await api("/api/admin/users/" + id + "/" + act, "POST");
    const pastTense = act === "approve" ? "approved" : "rejected";
    flash("msg1", "User #" + id + " " + pastTense + ".", true);
    loadPending();
  } catch (err) {
    flash("msg1", err.message, false);
    btn.disabled = false;
  }
});

document.getElementById("driverForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const btn = document.getElementById("createDriverBtn");
  btn.disabled = true;
  try {
    await api("/api/drivers/", "POST", {
      user_id: parseInt(document.getElementById("duser").value, 10),
      license_number: document.getElementById("dlic").value.trim(),
    });
    flash("msg2", "Driver profile created.", true);
    e.target.reset();
    loadDrivers();
  } catch (err) {
    flash("msg2", err.message, false);
  } finally {
    btn.disabled = false;
  }
});

document.getElementById("ambForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const btn = document.getElementById("addAmbBtn");
  btn.disabled = true;
  try {
    await api("/api/ambulances/", "POST", {
      plate_number: document.getElementById("plate").value.trim(),
      model: document.getElementById("model").value.trim() || null,
    });
    flash("msg3", "Ambulance added.", true);
    e.target.reset();
    loadAmbulances();
  } catch (err) {
    flash("msg3", err.message, false);
  } finally {
    btn.disabled = false;
  }
});

document.getElementById("assignForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const btn = document.getElementById("assignDriverBtn");
  const id = parseInt(document.getElementById("aid").value, 10);
  btn.disabled = true;
  try {
    await api("/api/ambulances/" + id + "/assign-driver", "PATCH", {
      driver_id: parseInt(document.getElementById("did").value, 10),
    });
    flash("msg3", "Driver assigned to ambulance #" + id + ".", true);
    e.target.reset();
    loadAmbulances();
  } catch (err) {
    flash("msg3", err.message, false);
  } finally {
    btn.disabled = false;
  }
});

document.getElementById("adminAutoDispatchBtn").addEventListener("click", async (e) => {
  const btn = e.currentTarget;
  btn.disabled = true;
  clearFlash("requestsMsg");
  try {
    const d = await api("/api/dispatches/auto", "POST");
    flash(
      "requestsMsg",
      "Dispatched " + d.ambulance.plate_number + " to emergency #" + d.emergency.emergency_id + " (" + d.distance_km + " km, ~" + d.eta_minutes + " min).",
      true
    );
    loadDashboard();
  } catch (err) {
    flash("requestsMsg", err.message, false);
  } finally {
    btn.disabled = false;
  }
});

document.getElementById("adminDispatchesBody").addEventListener("click", async (e) => {
  const btn = e.target.closest("button[data-done]");
  if (!btn) return;
  const id = btn.dataset.done;
  btn.disabled = true;
  try {
    await api("/api/dispatches/" + id + "/complete", "PATCH");
    flash("requestsMsg", "Dispatch #" + id + " marked completed.", true);
    loadDashboard();
  } catch (err) {
    flash("requestsMsg", err.message, false);
    btn.disabled = false;
  }
});

// Initial loads
renderProfile();
loadDashboard();
loadDrivers();

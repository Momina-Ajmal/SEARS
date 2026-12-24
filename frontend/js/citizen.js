// Patient / Citizen Dashboard controller for citizen.html.

requireRole("citizen");

const patientName = localStorage.getItem("sears_name") || "Patient";
document.getElementById("patientWelcomeName").textContent = patientName;

const VIEW_TITLES = {
  dashboard: "Patient Dashboard",
  requests: "My Requests",
  track: "Track Request",
  report: "Report an Emergency",
  profile: "My Profile",
};

const shell = mountShell({
  pageTitle: "Patient Dashboard",
  role: "citizen",
  navItems: [
    { id: "dashboard", label: "Dashboard", icon: "dashboard" },
    { id: "requests", label: "My Requests", icon: "list" },
    { id: "track", label: "Track Request", icon: "map" },
    { id: "report", label: "Report Emergency", icon: "plus" },
    { id: "profile", label: "My Profile", icon: "profile" },
  ],
  onNavigate(viewId) {
    const titleEl = document.getElementById("headerPageTitle");
    if (titleEl) {
      titleEl.textContent = VIEW_TITLES[viewId] || "Patient Dashboard";
    }
    if (viewId === "report") {
      setTimeout(() => reportMap.invalidateSize(), 80);
    }
    if (viewId === "track") {
      const selectedId = document.getElementById("trackSelect").value;
      const item = myRequests.find((r) => String(r.emergency_id) === selectedId) || null;
      if (item) renderTrackDetail(item);
    }
  },
});

const reportMap = makeMap("map");
let reportPin = null;

let trackMap = null;
let trackPin = null;
let myRequests = [];
let firstLoadDone = false;

function setPoint(lat, lng) {
  document.getElementById("lat").value = lat.toFixed(6);
  document.getElementById("lng").value = lng.toFixed(6);
  if (reportPin) {
    reportPin.setLatLng([lat, lng]);
  } else {
    reportPin = L.marker([lat, lng]).addTo(reportMap);
  }
}

reportMap.on("click", (e) => setPoint(e.latlng.lat, e.latlng.lng));

document.getElementById("gps").addEventListener("click", () => {
  clearFlash("msg");
  if (!navigator.geolocation) {
    return flash("msg", "This browser cannot read your location. Click the map instead.", false);
  }
  navigator.geolocation.getCurrentPosition(
    (p) => {
      setPoint(p.coords.latitude, p.coords.longitude);
      reportMap.setView([p.coords.latitude, p.coords.longitude], 15);
    },
    () => flash("msg", "Location was blocked. Click the map to choose the spot.", false)
  );
});

document.getElementById("f").addEventListener("submit", async (e) => {
  e.preventDefault();
  clearFlash("msg");
  const lat = parseFloat(document.getElementById("lat").value);
  const lng = parseFloat(document.getElementById("lng").value);
  if (isNaN(lat) || isNaN(lng)) {
    return flash("msg", "Click the map to choose the emergency location first.", false);
  }

  const go = document.getElementById("go");
  go.disabled = true;
  go.textContent = "Sending Request...";
  try {
    const d = await api("/api/emergencies/", "POST", {
      emergency_type: document.getElementById("type").value,
      description: document.getElementById("desc").value.trim() || null,
      severity: parseInt(document.getElementById("severity").value, 10),
      latitude: lat,
      longitude: lng,
      address: document.getElementById("address").value.trim() || null,
    });
    flash("msg", "Emergency #" + d.emergency_id + " reported. A dispatcher will assign an ambulance.", true);
    document.getElementById("desc").value = "";
    await loadRequests();
  } catch (err) {
    flash("msg", err.message, false);
  } finally {
    go.disabled = false;
    go.textContent = "Request an Ambulance";
  }
});

async function loadRequests() {
  const recentBody = document.getElementById("recentRows");
  const fullBody = document.getElementById("rows");

  if (!firstLoadDone) {
    recentBody.innerHTML = renderLoadingRow(7, "Loading your requests...");
    fullBody.innerHTML = renderLoadingRow(7, "Loading your requests...");
  }

  try {
    myRequests = listOf(await api("/api/emergencies/my"), "emergencies");
    firstLoadDone = true;
    clearFlash("dashMsg");
    updateStats();
    renderRecentTable();
    renderFullTable();
    populateTrackSelect();
  } catch (err) {
    firstLoadDone = true;
    recentBody.innerHTML = `<tr><td colspan="7">${renderErrorState(err.message)}</td></tr>`;
    fullBody.innerHTML = `<tr><td colspan="7">${renderErrorState(err.message)}</td></tr>`;
    flash("dashMsg", err.message, false);
  }
}

function updateStats() {
  const total = myRequests.length;
  const active = myRequests.filter((r) => ["pending", "assigned", "en_route", "arrived"].includes(r.status)).length;
  const completed = myRequests.filter((r) => r.status === "completed").length;
  const urgent = myRequests.filter((r) => Number(r.severity) >= 4).length;

  document.getElementById("statTotalRequests").textContent = String(total);
  document.getElementById("statActiveRequests").textContent = String(active);
  document.getElementById("statCompletedRequests").textContent = String(completed);
  document.getElementById("statUrgentRequests").textContent = String(urgent);
}

function renderRecentTable() {
  const body = document.getElementById("recentRows");
  if (!myRequests.length) {
    body.innerHTML = renderEmptyRow(7, "You have not reported any emergency yet.");
    return;
  }

  const recent = myRequests.slice(0, 8);
  body.innerHTML = recent.map((r) => `<tr>
    <td>#${esc(r.emergency_id)}</td>
    <td>${esc(r.emergency_type)}</td>
    <td>${severityBadge(r.severity)}</td>
    <td>${esc(r.address || "Pinned GPS")}</td>
    <td>${statusBadge(r.status)}</td>
    <td>${esc(fmtTime(r.created_at))}</td>
    <td>
      <div class="inline-actions">
        <button type="button" class="btn btn-secondary btn-sm" data-track="${esc(r.emergency_id)}">Track</button>
        ${r.status === "pending" ? `<button type="button" class="btn btn-danger-soft btn-sm" data-cancel="${esc(r.emergency_id)}">Cancel</button>` : ""}
      </div>
    </td>
  </tr>`).join("");
}

function renderFullTable() {
  const body = document.getElementById("rows");
  if (!myRequests.length) {
    body.innerHTML = renderEmptyRow(7, "You have not reported any emergency yet.");
    return;
  }

  body.innerHTML = myRequests.map((r) => `<tr>
    <td>#${esc(r.emergency_id)}</td>
    <td>${esc(r.emergency_type)}</td>
    <td>${severityBadge(r.severity)}</td>
    <td>${statusBadge(r.status)}</td>
    <td>${esc(r.address || "Pinned GPS")}</td>
    <td>${esc(fmtTime(r.created_at))}</td>
    <td>
      <div class="inline-actions">
        <button type="button" class="btn btn-secondary btn-sm" data-track="${esc(r.emergency_id)}">Track</button>
        ${r.status === "pending" ? `<button type="button" class="btn btn-danger-soft btn-sm" data-cancel="${esc(r.emergency_id)}">Cancel</button>` : ""}
      </div>
    </td>
  </tr>`).join("");
}

function populateTrackSelect() {
  const select = document.getElementById("trackSelect");
  const prev = select.value;
  if (!myRequests.length) {
    select.innerHTML = `<option value="">No requests</option>`;
    renderTrackDetail(null);
    return;
  }

  select.innerHTML = myRequests.map((r) =>
    `<option value="${esc(r.emergency_id)}">#${esc(r.emergency_id)} &mdash; ${esc(r.emergency_type)} (${esc(r.status)})</option>`
  ).join("");

  if (prev && myRequests.some((r) => String(r.emergency_id) === prev)) {
    select.value = prev;
  }
  const chosen = myRequests.find((r) => String(r.emergency_id) === select.value) || myRequests[0];
  renderTrackDetail(chosen);
}

function renderTrackDetail(item) {
  const body = document.getElementById("trackBody");
  const mapWrap = document.getElementById("trackMapWrap");

  if (!item) {
    mapWrap.style.display = "none";
    body.innerHTML = renderEmptyState("No emergency requests to track", "Submit an emergency request first to track its status.");
    return;
  }

  const stages = ["pending", "assigned", "en_route", "arrived", "completed"];
  const idx = stages.indexOf(item.status);
  const timelineHtml = item.status === "cancelled"
    ? `<p style="margin-top:12px">${statusBadge("cancelled")} This emergency request was cancelled.</p>`
    : `<ul class="timeline-steps">${stages.map((st, i) => {
      const cls = i < idx ? "is-done" : i === idx ? "is-current" : "";
      const label = st.replace("_", " ").replace(/\b\w/g, (c) => c.toUpperCase());
      return `<li class="timeline-step ${cls}">${esc(label)}</li>`;
    }).join("")}</ul>`;

  body.innerHTML = `
    <div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center">
      <strong>Request #${esc(item.emergency_id)} &mdash; ${esc(item.emergency_type)}</strong>
      ${severityBadge(item.severity)}
      ${statusBadge(item.status)}
    </div>
    <p class="muted-text" style="margin:6px 0">Location: ${esc(item.address || item.latitude + ", " + item.longitude)}</p>
    ${timelineHtml}
    <p class="muted-text" style="margin:12px 0 0">Live ambulance GPS coordinates are not shown here because no citizen ambulance-tracking endpoint exists in the backend yet.</p>
  `;

  const trackViewVisible = document.getElementById("view-track").classList.contains("is-active");
  mapWrap.style.display = "block";
  if (!trackViewVisible) return;

  setTimeout(() => {
    if (!trackMap) {
      trackMap = makeMap("trackMap");
    }
    trackMap.invalidateSize();
    const pos = [item.latitude, item.longitude];
    if (trackPin) {
      trackPin.setLatLng(pos);
    } else {
      trackPin = L.marker(pos).addTo(trackMap);
    }
    trackPin.bindPopup("#" + item.emergency_id + " " + esc(item.emergency_type)).openPopup();
    trackMap.setView(pos, 14);
  }, 60);
}

async function handleTableAction(e) {
  const trackBtn = e.target.closest("button[data-track]");
  if (trackBtn) {
    const id = trackBtn.dataset.track;
    document.getElementById("trackSelect").value = id;
    const item = myRequests.find((r) => String(r.emergency_id) === id);
    renderTrackDetail(item);
    shell.activateView("track");
    return;
  }

  const cancelBtn = e.target.closest("button[data-cancel]");
  if (!cancelBtn) return;
  const id = cancelBtn.dataset.cancel;
  if (!confirm("Cancel emergency #" + id + "?")) return;

  cancelBtn.disabled = true;
  try {
    await api("/api/emergencies/" + id + "/cancel", "PATCH");
    flash("msg2", "Emergency #" + id + " cancelled.", true);
    flash("dashMsg", "Emergency #" + id + " cancelled.", true);
    await loadRequests();
  } catch (err) {
    flash("msg2", err.message, false);
    flash("dashMsg", err.message, false);
    cancelBtn.disabled = false;
  }
}

function renderPatientProfile() {
  const userId = localStorage.getItem("sears_user_id") || "Not cached (re-login to view)";
  document.getElementById("patientProfileBody").innerHTML = `
    <div class="form-row">
      <div class="form-field">
        <label class="form-label">First Name</label>
        <input class="form-input" value="${esc(patientName)}" readonly>
      </div>
      <div class="form-field">
        <label class="form-label">Role</label>
        <input class="form-input" value="Patient / Caller" readonly>
      </div>
    </div>
    <div class="form-field">
      <label class="form-label">User ID</label>
      <input class="form-input" value="${esc(userId)}" readonly>
    </div>
    <p class="muted-text">Email and phone details require a dedicated profile read endpoint in the backend.</p>
  `;
}

// Event bindings
document.getElementById("quickReportBtn").addEventListener("click", () => shell.activateView("report"));
document.getElementById("requestsReportBtn").addEventListener("click", () => shell.activateView("report"));
document.getElementById("refreshDashBtn").addEventListener("click", loadRequests);
document.getElementById("recentRows").addEventListener("click", handleTableAction);
document.getElementById("rows").addEventListener("click", handleTableAction);
document.getElementById("trackSelect").addEventListener("change", (e) => {
  const item = myRequests.find((r) => String(r.emergency_id) === e.target.value) || null;
  renderTrackDetail(item);
});

// Initial loads + 10s polling
renderPatientProfile();
loadRequests();
setInterval(loadRequests, 10000);

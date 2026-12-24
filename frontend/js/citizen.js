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
let trackLayer = null;
let trackRequestSeq = 0;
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

async function renderTrackDetail(item) {
  const body = document.getElementById("trackBody");
  const mapWrap = document.getElementById("trackMapWrap");
  const seq = ++trackRequestSeq;

  if (!item) {
    mapWrap.style.display = "none";
    body.innerHTML = renderEmptyState("No emergency requests to track", "Submit an emergency request first to track its status.");
    return;
  }

  const trackViewVisible = document.getElementById("view-track").classList.contains("is-active");
  let live = item;
  let dispatchInfo = null;
  if (trackViewVisible) {
    try {
      const tracked = await api("/api/emergencies/" + item.emergency_id + "/tracking");
      if (seq !== trackRequestSeq) return;
      live = tracked;
      dispatchInfo = tracked.dispatch || null;
    } catch (e) { /* fall back to cached list item if transient */ }
  }
  if (seq !== trackRequestSeq) return;

  const stages = ["pending", "assigned", "en_route", "arrived", "completed"];
  const idx = stages.indexOf(live.status);
  const timelineHtml = live.status === "cancelled"
    ? `<p style="margin-top:12px">${statusBadge("cancelled")} This emergency request was cancelled.</p>`
    : `<ul class="timeline-steps">${stages.map((st, i) => {
      const cls = i < idx ? "is-done" : i === idx ? "is-current" : "";
      const label = st.replace("_", " ").replace(/\b\w/g, (c) => c.toUpperCase());
      return `<li class="timeline-step ${cls}">${esc(label)}</li>`;
    }).join("")}</ul>`;

  const dispatchSummary = dispatchInfo
    ? `<div style="margin-top:14px;padding:12px 14px;border-radius:10px;background:var(--color-surface-subtle);border:1px solid var(--color-border);display:flex;gap:18px;flex-wrap:wrap;font-size:0.86rem">
        <span><strong>Ambulance:</strong> ${esc(dispatchInfo.plate_number)}${dispatchInfo.model ? " (" + esc(dispatchInfo.model) + ")" : ""}</span>
        ${dispatchInfo.driver_name ? `<span><strong>Driver:</strong> ${esc(dispatchInfo.driver_name)}</span>` : ""}
        <span><strong>Distance:</strong> ${dispatchInfo.distance_km == null ? "-" : esc(dispatchInfo.distance_km) + " km"}</span>
        <span><strong>Est. ETA:</strong> ${dispatchInfo.eta_minutes == null ? "-" : "~" + esc(dispatchInfo.eta_minutes) + " min"}</span>
      </div>`
    : live.status === "pending"
      ? `<p class="muted-text" style="margin:12px 0 0">Waiting for a dispatcher to assign an available ambulance.</p>`
      : "";

  body.innerHTML = `
    <div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center">
      <strong>Request #${esc(live.emergency_id)} &mdash; ${esc(live.emergency_type)}</strong>
      ${severityBadge(live.severity)}
      ${statusBadge(live.status)}
    </div>
    <p class="muted-text" style="margin:6px 0">Location: ${esc(live.address || live.latitude + ", " + live.longitude)}</p>
    ${timelineHtml}
    ${dispatchSummary}
  `;

  mapWrap.style.display = "block";
  if (!trackViewVisible) return;

  setTimeout(() => {
    if (!trackMap) {
      trackMap = makeMap("trackMap");
      trackLayer = L.layerGroup().addTo(trackMap);
    }
    trackMap.invalidateSize();
    trackLayer.clearLayers();

    const pos = [live.latitude, live.longitude];
    const emergMarker = L.circleMarker(pos, {
      radius: 10,
      color: "#EF4444",
      fillColor: "#EF4444",
      fillOpacity: 0.9,
    }).bindPopup("#" + live.emergency_id + " " + esc(live.emergency_type)).addTo(trackLayer);

    if (dispatchInfo && dispatchInfo.ambulance_lat != null && dispatchInfo.ambulance_lng != null) {
      const ambPos = [dispatchInfo.ambulance_lat, dispatchInfo.ambulance_lng];
      L.circleMarker(ambPos, {
        radius: 9,
        color: "#0052CC",
        fillColor: "#0052CC",
        fillOpacity: 0.9,
      }).bindPopup("Ambulance " + esc(dispatchInfo.plate_number)).addTo(trackLayer);

      const lineCoords = Array.isArray(dispatchInfo.route_path) && dispatchInfo.route_path.length >= 2
        ? dispatchInfo.route_path
        : [ambPos, pos];
      L.polyline(lineCoords, { color: "#0052CC", weight: 4, opacity: 0.88 }).addTo(trackLayer);
      trackMap.fitBounds(lineCoords, { padding: [45, 45] });
    } else {
      trackMap.setView(pos, 14);
      emergMarker.openPopup();
    }
  }, 60);
}

async function handleTableAction(e) {
  const trackBtn = e.target.closest("button[data-track]");
  if (trackBtn) {
    const id = trackBtn.dataset.track;
    document.getElementById("trackSelect").value = id;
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
  loadProfileCard("patientProfileBody", "Patient / Caller");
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

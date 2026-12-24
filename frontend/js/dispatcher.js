// Dispatcher Console controller for dispatcher.html.

requireRole("dispatcher");

const VIEW_TITLES = {
  dispatch: "Dispatcher Control Panel",
  queue: "Waiting Queue & Fleet Map",
  dispatches: "All Dispatches",
  profile: "My Profile",
};

mountShell({
  pageTitle: "Dispatcher Control Panel",
  role: "dispatcher",
  navItems: [
    { id: "dispatch", label: "Assign Dispatch", icon: "dispatch" },
    { id: "queue", label: "Queue & Map", icon: "map" },
    { id: "dispatches", label: "All Dispatches", icon: "list" },
    { id: "profile", label: "My Profile", icon: "profile" },
  ],
  onNavigate(viewId) {
    const titleEl = document.getElementById("headerPageTitle");
    if (titleEl) {
      titleEl.textContent = VIEW_TITLES[viewId] || "Dispatcher Control Panel";
    }
    if (viewId === "queue") {
      setTimeout(() => fleetMap.invalidateSize(), 80);
    }
  },
});

const fleetMap = makeMap("map");
const fleetLayer = L.layerGroup().addTo(fleetMap);

let previewMap = null;
let previewLayer = null;

let queueItems = [];
let ambulancesList = [];
let driversList = [];
let selectedEmergencyId = null;

// Straight-line Haversine distance in km for map previews.
function haversineKm(lat1, lng1, lat2, lng2) {
  const toRad = (deg) => (deg * Math.PI) / 180;
  const r = 6371;
  const dLat = toRad(lat2 - lat1);
  const dLng = toRad(lng2 - lng1);
  const a = Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLng / 2) ** 2;
  return 2 * r * Math.asin(Math.sqrt(a));
}

function estimateMinutes(distanceKm) {
  return Math.max(1, Math.round((distanceKm / 40) * 60));
}

function getSelectedEmergency() {
  if (!queueItems.length) return null;
  const match = queueItems.find((e) => e.emergency_id === selectedEmergencyId);
  return match || queueItems[0];
}

function findNearestAvailableAmbulance(emergency) {
  if (!emergency) return null;
  let best = null;
  let bestKm = Infinity;
  ambulancesList.forEach((a) => {
    if (a.status !== "available" || a.current_lat == null || a.current_lng == null) return;
    const km = haversineKm(a.current_lat, a.current_lng, emergency.latitude, emergency.longitude);
    if (km < bestKm) {
      bestKm = km;
      best = a;
    }
  });
  return best;
}

async function refreshAll() {
  const modalOpen = document.getElementById("routeModal").classList.contains("is-open");
  if (modalOpen) return;

  fleetLayer.clearLayers();
  const [qRes, aRes, dRes, dispRes] = await Promise.allSettled([
    api("/api/emergencies/queue"),
    api("/api/ambulances/"),
    api("/api/drivers/"),
    api("/api/dispatches/"),
  ]);

  if (qRes.status === "fulfilled") {
    queueItems = qRes.value.queue || [];
    if (!queueItems.some((e) => e.emergency_id === selectedEmergencyId)) {
      selectedEmergencyId = queueItems.length ? queueItems[0].emergency_id : null;
    }
    renderPendingCards();
    renderQueueTable();
    plotEmergencyMarkers();
  } else {
    document.getElementById("pendingCardsBox").innerHTML = renderErrorState(qRes.reason.message);
    document.getElementById("queue").innerHTML = `<tr><td colspan="6">${renderErrorState(qRes.reason.message)}</td></tr>`;
  }

  if (dRes.status === "fulfilled") {
    driversList = listOf(dRes.value, "drivers");
  }

  if (aRes.status === "fulfilled") {
    ambulancesList = listOf(aRes.value, "ambulances");
    renderDriverCards();
    plotAmbulanceMarkers();
  } else {
    document.getElementById("driverCardsBox").innerHTML = renderErrorState(aRes.reason.message);
  }

  if (dispRes.status === "fulfilled") {
    renderDispatchesTable(listOf(dispRes.value, "dispatches"));
  } else {
    document.getElementById("dispatches").innerHTML = `<tr><td colspan="8">${renderErrorState(dispRes.reason.message)}</td></tr>`;
  }
}

function renderPendingCards() {
  const box = document.getElementById("pendingCardsBox");
  document.getElementById("pendingCount").textContent = String(queueItems.length);

  if (!queueItems.length) {
    box.innerHTML = renderEmptyState("No pending requests", "New emergency calls will appear here automatically.");
    return;
  }

  const selected = getSelectedEmergency();
  box.innerHTML = queueItems.map((e) => {
    const isUrgent = Number(e.severity) >= 4;
    const isSelected = selected && selected.emergency_id === e.emergency_id;
    const classes = [
      "dispatch-item-card",
      isUrgent ? "is-urgent" : "",
      isSelected ? "is-selected" : "",
    ].filter(Boolean).join(" ");

    return `<div class="${classes}" data-select-emergency="${esc(e.emergency_id)}">
      <div class="dispatch-item-top">
        <h4 class="dispatch-item-title">#${esc(e.emergency_id)} ${esc(e.emergency_type)}</h4>
        <div class="inline-actions">
          ${badge("Rank #" + e.rank, "badge--blue")}
          ${severityBadge(e.severity)}
        </div>
      </div>
      <p style="margin:4px 0;font-size:0.86rem">${esc(e.address || "GPS coordinates only")}</p>
      <p class="dispatch-item-meta">
        <span>Caller: ${esc(e.citizen_name)}</span>
        <span>Phone: ${esc(e.citizen_phone)}</span>
        <span>${esc(fmtTime(e.created_at))}</span>
      </p>
      <div style="margin-top:10px">
        <button type="button" class="btn btn-secondary btn-sm" data-pick-emergency="${esc(e.emergency_id)}">
          ${isSelected ? "Selected for Preview" : "Select Request"}
        </button>
      </div>
    </div>`;
  }).join("");
}

function renderDriverCards() {
  const box = document.getElementById("driverCardsBox");
  const available = ambulancesList.filter((a) => a.status === "available");
  document.getElementById("availableCount").textContent = String(available.length);

  if (!available.length) {
    box.innerHTML = renderEmptyState("No available ambulances", "All fleet vehicles are busy or offline.");
    return;
  }

  const selected = getSelectedEmergency();
  const driverPhoneMap = new Map();
  driversList.forEach((d) => driverPhoneMap.set(d.driver_id, d.phone_number));

  box.innerHTML = available.map((a) => {
    const hasGps = a.current_lat != null && a.current_lng != null;
    let distNote = "GPS location not reported yet";
    if (hasGps && selected) {
      const km = haversineKm(a.current_lat, a.current_lng, selected.latitude, selected.longitude);
      distNote = "~" + km.toFixed(1) + " km straight-line";
    }
    const phone = a.driver_id ? driverPhoneMap.get(a.driver_id) : null;

    return `<div class="dispatch-driver-card">
      <div class="dispatch-driver-info">
        <div class="dispatch-item-top" style="margin-bottom:4px">
          <h4 class="dispatch-item-title">${esc(a.driver_name || "Unassigned Driver")}</h4>
          ${statusBadge(a.status)}
        </div>
        <p style="margin:2px 0;font-size:0.84rem">
          Ambulance <strong>${esc(a.plate_number)}</strong>${a.model ? " &middot; " + esc(a.model) : ""}
        </p>
        <p class="dispatch-item-meta">
          <span>${esc(distNote)}</span>
          ${phone ? `<span>${esc(phone)}</span>` : ""}
        </p>
      </div>
      <button type="button" class="btn btn-primary btn-sm" data-assign-amb="${esc(a.ambulance_id)}">
        Assign &rarr;
      </button>
    </div>`;
  }).join("");
}

function renderQueueTable() {
  const body = document.getElementById("queue");
  if (!queueItems.length) {
    body.innerHTML = renderEmptyRow(6, "No emergencies are waiting.");
    return;
  }

  body.innerHTML = queueItems.map((e) => `<tr class="${e.rank === 1 ? "is-urgent-row" : ""}">
    <td>${esc(e.rank)}</td>
    <td>${severityBadge(e.severity)}</td>
    <td>${esc(e.emergency_type)}</td>
    <td>${esc(e.citizen_name)}<br><span class="muted-text">${esc(e.citizen_phone)}</span></td>
    <td>${esc(e.address || "-")}</td>
    <td>${esc(fmtTime(e.created_at))}</td>
  </tr>`).join("");
}

function plotEmergencyMarkers() {
  queueItems.forEach((e) => {
    L.circleMarker([e.latitude, e.longitude], {
      radius: 9,
      color: "#EF4444",
      fillColor: "#EF4444",
      fillOpacity: 0.88,
    })
      .bindPopup("#" + e.rank + " " + esc(e.emergency_type) + " (Severity " + e.severity + ")")
      .addTo(fleetLayer);
  });
}

function plotAmbulanceMarkers() {
  ambulancesList.forEach((a) => {
    const lat = parseFloat(pick(a, "current_lat", "latitude", "lat"));
    const lng = parseFloat(pick(a, "current_lng", "longitude", "lng"));
    if (isNaN(lat) || isNaN(lng)) return;

    L.circleMarker([lat, lng], {
      radius: 7,
      color: "#0052CC",
      fillColor: "#0052CC",
      fillOpacity: 0.88,
    })
      .bindPopup(esc(pick(a, "plate_number")) + " (" + esc(pick(a, "status")) + ")")
      .addTo(fleetLayer);
  });
}

function renderDispatchesTable(list) {
  const body = document.getElementById("dispatches");
  if (!list.length) {
    body.innerHTML = renderEmptyRow(8, "No dispatches recorded yet.");
    return;
  }

  body.innerHTML = list.map((d) => {
    const closed = ["completed", "cancelled"].includes(d.status);
    return `<tr>
      <td>#${esc(d.dispatch_id)}</td>
      <td>#${esc(d.emergency_id)} ${esc(d.emergency_type)} ${severityBadge(d.severity)}</td>
      <td>${esc(d.plate_number)}</td>
      <td>${d.distance_km == null ? "-" : esc(d.distance_km) + " km"}</td>
      <td>${d.eta_minutes == null ? "-" : esc(d.eta_minutes) + " min"}</td>
      <td>${statusBadge(d.status)}</td>
      <td>${esc(fmtTime(d.assigned_at))}</td>
      <td>${closed ? '<span class="muted-text">Closed</span>' : `<button type="button" class="btn btn-success-soft btn-sm" data-done="${esc(d.dispatch_id)}">Mark Completed</button>`}</td>
    </tr>`;
  }).join("");
}

function openRoutePreview(ambulanceId) {
  clearFlash("modalMsg");
  const emergency = getSelectedEmergency();
  if (!emergency) {
    flash("msg", "There are no pending emergencies to dispatch.", false);
    return;
  }

  const ambulance = ambulancesList.find((a) => a.ambulance_id === ambulanceId)
    || findNearestAvailableAmbulance(emergency)
    || ambulancesList.find((a) => a.status === "available");

  if (!ambulance) {
    flash("msg", "No available ambulance found.", false);
    return;
  }

  const nearest = findNearestAvailableAmbulance(emergency);
  const hasGps = ambulance.current_lat != null && ambulance.current_lng != null;
  const distKm = hasGps
    ? haversineKm(ambulance.current_lat, ambulance.current_lng, emergency.latitude, emergency.longitude)
    : null;
  const etaMin = distKm != null ? estimateMinutes(distKm) : null;

  const driverTitle = ambulance.driver_name || ambulance.plate_number;
  document.getElementById("routeModalTitle").textContent =
    "Route Preview — Request #" + emergency.emergency_id + " → " + driverTitle;

  document.getElementById("modalRequestDetails").innerHTML = `
    <span class="route-kv-label">Request ID</span><span class="route-kv-value">#${esc(emergency.emergency_id)} (Rank #${esc(emergency.rank)})</span>
    <span class="route-kv-label">Emergency</span><span class="route-kv-value">${esc(emergency.emergency_type)}</span>
    <span class="route-kv-label">Severity</span><span class="route-kv-value">${severityBadge(emergency.severity)}</span>
    <span class="route-kv-label">Caller</span><span class="route-kv-value">${esc(emergency.citizen_name)} (${esc(emergency.citizen_phone)})</span>
    <span class="route-kv-label">Location</span><span class="route-kv-value">${esc(emergency.address || emergency.latitude + ", " + emergency.longitude)}</span>
  `;

  document.getElementById("modalDriverDetails").innerHTML = `
    <span class="route-kv-label">Driver</span><span class="route-kv-value">${esc(ambulance.driver_name || "No driver linked")}</span>
    <span class="route-kv-label">Ambulance</span><span class="route-kv-value">${esc(ambulance.plate_number)}${ambulance.model ? " (" + esc(ambulance.model) + ")" : ""}</span>
    <span class="route-kv-label">Status</span><span class="route-kv-value">${statusBadge(ambulance.status)}</span>
    <span class="route-kv-label">Est. Distance</span><span class="route-kv-value">${distKm == null ? "Unknown (no GPS)" : distKm.toFixed(1) + " km (straight-line preview)"}</span>
  `;

  const checks = [];
  checks.push(emergency.rank === 1
    ? `<li class="route-check-ok">&#10003; Top priority request (Rank #1)</li>`
    : `<li class="route-check-warn">! Rank #${esc(emergency.rank)} selected — auto-dispatch sends Rank #1 first</li>`);
  checks.push(ambulance.status === "available"
    ? `<li class="route-check-ok">&#10003; Ambulance status is available</li>`
    : `<li class="route-check-fail">&#10007; Ambulance is ${esc(ambulance.status)}</li>`);
  checks.push(hasGps
    ? `<li class="route-check-ok">&#10003; GPS coordinates known</li>`
    : `<li class="route-check-fail">&#10007; Ambulance GPS missing (auto-dispatch skips units without GPS)</li>`);
  if (nearest && nearest.ambulance_id !== ambulance.ambulance_id) {
    checks.push(`<li class="route-check-warn">! Note: ${esc(nearest.plate_number)} is closer — auto-dispatch picks the nearest reachable unit via Dijkstra</li>`);
  }

  document.getElementById("modalChecks").innerHTML = checks.join("");

  document.getElementById("previewFloatCard").innerHTML = `
    <div style="font-weight:700;margin-bottom:6px;color:var(--color-text)">SEARS &mdash; Route Info</div>
    <div class="route-float-row"><span>Preview Distance</span><span>${distKm == null ? "N/A" : distKm.toFixed(1) + " km"}</span></div>
    <div class="route-float-row"><span>Est. Time</span><span>${etaMin == null ? "N/A" : "~" + etaMin + " min"}</span></div>
    <div class="route-float-row"><span>Ambulance</span><span>${esc(ambulance.plate_number)}</span></div>
    <div class="route-float-row"><span>Destination</span><span>${esc(emergency.address || "Pinned GPS")}</span></div>
  `;

  openModal("routeModal");

  setTimeout(() => {
    if (!previewMap) {
      previewMap = makeMap("previewMap");
      previewLayer = L.layerGroup().addTo(previewMap);
    }
    previewMap.invalidateSize();
    previewLayer.clearLayers();

    const emergPoint = [emergency.latitude, emergency.longitude];
    const emergMarker = L.circleMarker(emergPoint, {
      radius: 10,
      color: "#EF4444",
      fillColor: "#EF4444",
      fillOpacity: 0.9,
    }).bindPopup("Emergency: " + esc(emergency.emergency_type)).addTo(previewLayer);

    if (hasGps) {
      const ambPoint = [ambulance.current_lat, ambulance.current_lng];
      L.circleMarker(ambPoint, {
        radius: 9,
        color: "#0052CC",
        fillColor: "#0052CC",
        fillOpacity: 0.9,
      }).bindPopup("Ambulance " + esc(ambulance.plate_number)).addTo(previewLayer);

      L.polyline([ambPoint, emergPoint], { color: "#0052CC", weight: 4, opacity: 0.85 }).addTo(previewLayer);
      previewMap.fitBounds([ambPoint, emergPoint], { padding: [45, 45] });
    } else {
      previewMap.setView(emergPoint, 14);
      emergMarker.openPopup();
    }
  }, 80);
}

function renderProfile() {
  const name = localStorage.getItem("sears_name") || "Dispatcher";
  const userId = localStorage.getItem("sears_user_id") || "Not cached (re-login to view)";
  document.getElementById("dispatcherProfileBody").innerHTML = `
    <div class="form-row">
      <div class="form-field">
        <label class="form-label">First Name</label>
        <input class="form-input" value="${esc(name)}" readonly>
      </div>
      <div class="form-field">
        <label class="form-label">Role</label>
        <input class="form-input" value="Dispatcher" readonly>
      </div>
    </div>
    <div class="form-field">
      <label class="form-label">User ID</label>
      <input class="form-input" value="${esc(userId)}" readonly>
    </div>
    <p class="muted-text">Full user profile fields require a dedicated profile read endpoint in the backend.</p>
  `;
}

// Event handlers
document.getElementById("pendingCardsBox").addEventListener("click", (e) => {
  const card = e.target.closest("[data-select-emergency]");
  if (!card) return;
  selectedEmergencyId = parseInt(card.dataset.selectEmergency, 10);
  renderPendingCards();
  renderDriverCards();
});

document.getElementById("driverCardsBox").addEventListener("click", (e) => {
  const btn = e.target.closest("button[data-assign-amb]");
  if (!btn) return;
  openRoutePreview(parseInt(btn.dataset.assignAmb, 10));
});

document.getElementById("autoDispatchQuickBtn").addEventListener("click", () => {
  const topEmergency = queueItems[0];
  const nearest = findNearestAvailableAmbulance(topEmergency);
  openRoutePreview(nearest ? nearest.ambulance_id : null);
});

document.getElementById("confirmDispatchBtn").addEventListener("click", async (e) => {
  const btn = e.currentTarget;
  btn.disabled = true;
  clearFlash("modalMsg");
  clearFlash("msg");

  try {
    const d = await api("/api/dispatches/auto", "POST");
    closeModal("routeModal");
    flash(
      "msg",
      "Dispatched " + d.ambulance.plate_number + " to emergency #" + d.emergency.emergency_id +
      " (" + d.emergency.emergency_type + "). Road distance " + d.distance_km + " km, ~" + d.eta_minutes + " min.",
      true
    );
    await refreshAll();
  } catch (err) {
    flash("modalMsg", err.message, false);
  } finally {
    btn.disabled = false;
  }
});

document.getElementById("closeRouteModalBtn").addEventListener("click", () => closeModal("routeModal"));
document.getElementById("routeModal").addEventListener("click", (e) => {
  if (e.target.id === "routeModal") closeModal("routeModal");
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && document.getElementById("routeModal").classList.contains("is-open")) {
    closeModal("routeModal");
  }
});

document.getElementById("dispatches").addEventListener("click", async (e) => {
  const btn = e.target.closest("button[data-done]");
  if (!btn) return;
  const id = btn.dataset.done;
  btn.disabled = true;
  try {
    await api("/api/dispatches/" + id + "/complete", "PATCH");
    flash("msg2", "Dispatch #" + id + " marked completed. Ambulance is available again.", true);
    refreshAll();
  } catch (err) {
    flash("msg2", err.message, false);
    btn.disabled = false;
  }
});

document.getElementById("refreshBoardBtn").addEventListener("click", refreshAll);
document.getElementById("refreshDispatchesBtn").addEventListener("click", refreshAll);

// Initial load + 10s polling
renderProfile();
refreshAll();
setInterval(refreshAll, 10000);

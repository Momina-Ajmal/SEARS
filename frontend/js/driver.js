// Driver Dashboard controller for driver.html.

requireRole("driver");

const VIEW_TITLES = {
  trip: "Driver Dashboard",
  location: "Share Ambulance Location",
  history: "Trip History",
  profile: "My Profile",
};

const shell = mountShell({
  pageTitle: "Driver Dashboard",
  role: "driver",
  navItems: [
    { id: "trip", label: "Active Trip", icon: "ambulance" },
    { id: "location", label: "Share Location", icon: "map" },
    { id: "history", label: "Trip History", icon: "history" },
    { id: "profile", label: "My Profile", icon: "profile" },
  ],
  onNavigate(viewId) {
    const titleEl = document.getElementById("headerPageTitle");
    if (titleEl) {
      titleEl.textContent = VIEW_TITLES[viewId] || "Driver Dashboard";
    }
    if (viewId === "trip" && activeDispatch) {
      renderTripMap(activeDispatch);
    }
  },
});

let tripMap = null;
let tripLayer = null;
let activeDispatch = null;
let firstLoadDone = false;

function getSavedDriverCoords() {
  const raw = sessionStorage.getItem("sears_driver_coords");
  if (!raw) return null;
  try {
    const parsed = JSON.parse(raw);
    if (typeof parsed.lat === "number" && typeof parsed.lng === "number") return parsed;
  } catch (e) { /* ignore invalid cache */ }
  return null;
}

function getProgressPercent(status) {
  if (status === "assigned") return 33;
  if (status === "en_route") return 66;
  if (status === "arrived") return 100;
  return 0;
}

async function loadActiveTrip() {
  const loadingEl = document.getElementById("tripLoading");
  const emptyEl = document.getElementById("tripEmpty");
  const layoutEl = document.getElementById("tripLayout");
  const urgentEl = document.getElementById("urgentBanner");

  if (!firstLoadDone) {
    loadingEl.innerHTML = renderLoadingState("Loading your active dispatch...");
  }

  try {
    const d = await api("/api/dispatches/my-active");
    firstLoadDone = true;
    loadingEl.innerHTML = "";

    if (!d.active) {
      activeDispatch = null;
      urgentEl.style.display = "none";
      layoutEl.style.display = "none";
      emptyEl.style.display = "block";
      emptyEl.innerHTML = renderEmptyState(
        "No active trip right now",
        "When a dispatcher assigns your ambulance, your route and request details will appear here."
      ) + `<div style="text-align:center;margin-top:8px">
        <button type="button" class="btn btn-primary btn-sm" id="goToLocBtn">Share Ambulance Location</button>
      </div>`;

      const goBtn = document.getElementById("goToLocBtn");
      if (goBtn) {
        goBtn.addEventListener("click", () => shell.activateView("location"));
      }
      return;
    }

    activeDispatch = d;
    emptyEl.style.display = "none";
    layoutEl.style.display = "grid";

    const e = d.emergency;
    urgentEl.style.display = Number(e.severity) >= 4 ? "flex" : "none";

    document.getElementById("tripDetailsGrid").innerHTML = `
      <div class="trip-kv-item">
        <p class="trip-kv-label">Request ID</p>
        <p class="trip-kv-value">#${esc(e.emergency_id)}</p>
      </div>
      <div class="trip-kv-item">
        <p class="trip-kv-label">Severity</p>
        <p class="trip-kv-value">${severityBadge(e.severity)}</p>
      </div>
      <div class="trip-kv-item">
        <p class="trip-kv-label">Emergency Type</p>
        <p class="trip-kv-value">${esc(e.emergency_type)}</p>
      </div>
      <div class="trip-kv-item">
        <p class="trip-kv-label">Dispatch ID</p>
        <p class="trip-kv-value">#${esc(d.dispatch_id)}</p>
      </div>
      <div class="trip-kv-item" style="grid-column:1 / -1">
        <p class="trip-kv-label">Destination Address</p>
        <p class="trip-kv-value">${esc(e.address || e.latitude + ", " + e.longitude)}</p>
      </div>
    `;

    const pct = getProgressPercent(d.status);
    document.getElementById("tripPlateBadge").textContent = d.plate_number || "-";
    document.getElementById("tripStatusLabel").innerHTML = "Current status: " + statusBadge(d.status);
    document.getElementById("tripProgressBar").style.width = pct + "%";
    document.getElementById("tripProgressPct").textContent = pct + "%";

    const nextBtn = document.getElementById("tripNextBtn");
    const actionNote = document.getElementById("tripActionNote");

    if (d.status === "assigned") {
      nextBtn.disabled = false;
      nextBtn.dataset.next = "en_route";
      nextBtn.textContent = "Start Trip (En Route)";
      actionNote.textContent = "Confirm departure to notify dispatchers you are on the way.";
    } else if (d.status === "en_route") {
      nextBtn.disabled = false;
      nextBtn.dataset.next = "arrived";
      nextBtn.innerHTML = "&#10003; Mark Arrived";
      actionNote.textContent = "Mark arrived when your ambulance reaches the emergency location.";
    } else {
      nextBtn.disabled = true;
      nextBtn.dataset.next = "";
      nextBtn.innerHTML = "&#10003; Arrived at Scene";
      actionNote.textContent = "Dispatcher will mark this dispatch completed once handover finishes.";
    }

    document.getElementById("tripFloatCard").innerHTML = `
      <div style="font-weight:700;margin-bottom:6px;color:var(--color-text)">Live Trip</div>
      <div style="display:flex;justify-content:space-between;padding:2px 0;font-size:0.78rem">
        <span style="color:var(--color-muted)">Route</span>
        <strong>${d.distance_km == null ? "Unknown" : esc(d.distance_km) + " km"}</strong>
      </div>
      <div style="display:flex;justify-content:space-between;padding:2px 0;font-size:0.78rem">
        <span style="color:var(--color-muted)">Est. ETA</span>
        <strong>${d.eta_minutes == null ? "Unknown" : "~" + esc(d.eta_minutes) + " min"}</strong>
      </div>
      <div style="display:flex;justify-content:space-between;gap:8px;padding:2px 0;font-size:0.78rem">
        <span style="color:var(--color-muted)">Destination</span>
        <strong style="text-align:right">${esc(e.address || "Pinned GPS")}</strong>
      </div>
      <div style="display:flex;justify-content:space-between;padding:4px 0 3px;font-size:0.78rem">
        <span style="color:var(--color-muted)">Progress</span>
        <strong style="color:var(--color-primary)">${pct}%</strong>
      </div>
      <div class="progress-track">
        <div class="progress-fill progress-fill--orange" style="width:${pct}%"></div>
      </div>
    `;

    renderTripMap(d);
  } catch (err) {
    firstLoadDone = true;
    loadingEl.innerHTML = renderErrorState(err.message);
    flash("msg", err.message, false);
  }
}

function renderTripMap(d) {
  const e = d.emergency;
  if (!tripMap) {
    tripMap = makeMap("tripMap");
    tripLayer = L.layerGroup().addTo(tripMap);
  }

  setTimeout(() => {
    tripMap.invalidateSize();
    tripLayer.clearLayers();

    const emergPoint = [e.latitude, e.longitude];
    const emergMarker = L.circleMarker(emergPoint, {
      radius: 10,
      color: "#EF4444",
      fillColor: "#EF4444",
      fillOpacity: 0.9,
    }).bindPopup("Emergency: " + esc(e.emergency_type)).addTo(tripLayer);

    const driverCoords = getSavedDriverCoords();
    if (driverCoords) {
      const ambPoint = [driverCoords.lat, driverCoords.lng];
      L.circleMarker(ambPoint, {
        radius: 9,
        color: "#0052CC",
        fillColor: "#0052CC",
        fillOpacity: 0.9,
      }).bindPopup("Ambulance " + esc(d.plate_number)).addTo(tripLayer);

      L.polyline([ambPoint, emergPoint], { color: "#0052CC", weight: 4, opacity: 0.85 }).addTo(tripLayer);
      tripMap.fitBounds([ambPoint, emergPoint], { padding: [50, 50] });
    } else {
      tripMap.setView(emergPoint, 14);
      emergMarker.openPopup();
    }
  }, 60);
}

function renderHistoryEmptyState() {
  document.getElementById("driverHistoryBody").innerHTML = renderEmptyState(
    "Trip history endpoint not available",
    "The backend does not provide a driver-accessible history route yet (dispatches history is restricted to dispatchers and admins)."
  );
}

function renderDriverProfile() {
  const name = localStorage.getItem("sears_name") || "Driver";
  const userId = localStorage.getItem("sears_user_id") || "Not cached (re-login to view)";
  document.getElementById("driverProfileBody").innerHTML = `
    <div class="form-row">
      <div class="form-field">
        <label class="form-label">First Name</label>
        <input class="form-input" value="${esc(name)}" readonly>
      </div>
      <div class="form-field">
        <label class="form-label">Role</label>
        <input class="form-input" value="Ambulance Driver" readonly>
      </div>
    </div>
    <div class="form-field">
      <label class="form-label">User ID</label>
      <input class="form-input" value="${esc(userId)}" readonly>
    </div>
    <p class="muted-text">Licence number and full contact profile require a dedicated profile read endpoint.</p>
  `;
}

// Event handlers
document.getElementById("tripNextBtn").addEventListener("click", async (e) => {
  const btn = e.currentTarget;
  const next = btn.dataset.next;
  if (!next || !activeDispatch) return;

  btn.disabled = true;
  clearFlash("msg");
  try {
    await api("/api/dispatches/" + activeDispatch.dispatch_id + "/driver-status", "PATCH", { status: next });
    flash("msg", "Trip status updated to " + next.replace("_", " ") + ".", true);
    await loadActiveTrip();
  } catch (err) {
    flash("msg", err.message, false);
    btn.disabled = false;
  }
});

document.getElementById("reportProblemBtn").addEventListener("click", () => {
  flash("msg", "Problem reporting is not connected yet because no incident-report API endpoint exists. Please contact your dispatcher directly.", false);
});

document.getElementById("refreshTripBtn").addEventListener("click", loadActiveTrip);

document.getElementById("gpsBtn").addEventListener("click", () => {
  clearFlash("msg2");
  if (!navigator.geolocation) {
    return flash("msg2", "This browser cannot read your location.", false);
  }
  navigator.geolocation.getCurrentPosition(
    (p) => {
      document.getElementById("lat").value = p.coords.latitude.toFixed(6);
      document.getElementById("lng").value = p.coords.longitude.toFixed(6);
      flash("msg2", "GPS coordinates filled. Click Send Location to update the server.", true);
    },
    () => flash("msg2", "Location permission was blocked. Enter coordinates manually instead.", false)
  );
});

document.getElementById("sendLocBtn").addEventListener("click", async (e) => {
  const btn = e.currentTarget;
  clearFlash("msg2");
  const latitude = parseFloat(document.getElementById("lat").value);
  const longitude = parseFloat(document.getElementById("lng").value);
  if (isNaN(latitude) || isNaN(longitude)) {
    return flash("msg2", "Enter a valid latitude and longitude.", false);
  }

  btn.disabled = true;
  try {
    await api("/api/tracking/location", "POST", { latitude, longitude });
    sessionStorage.setItem("sears_driver_coords", JSON.stringify({ lat: latitude, lng: longitude }));
    flash("msg2", "Ambulance location sent (" + latitude.toFixed(4) + ", " + longitude.toFixed(4) + ").", true);
    if (activeDispatch) {
      renderTripMap(activeDispatch);
    }
  } catch (err) {
    flash("msg2", err.message, false);
  } finally {
    btn.disabled = false;
  }
});

// Initial loads + 10s polling
renderHistoryEmptyState();
renderDriverProfile();
loadActiveTrip();
setInterval(loadActiveTrip, 10000);

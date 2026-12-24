// Shared API and session helpers for every SEARS page.
// If Uvicorn runs on another address, change API_BASE only here.
const API_BASE = "http://127.0.0.1:8000";

const HOME_PAGE = {
  citizen: "citizen.html",
  dispatcher: "dispatcher.html",
  driver: "driver.html",
  admin: "admin.html",
};

// Escape text before inserting into HTML to prevent script injection.
function esc(value) {
  return String(value == null ? "" : value).replace(/[&<>"']/g, (c) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
  ));
}

function badge(text, cls) {
  return `<span class="badge ${esc(cls)}">${esc(text)}</span>`;
}

function fmtTime(s) {
  return s ? String(s).replace("T", " ").slice(0, 16) : "";
}

// First defined value among several possible field names.
function pick(obj, ...keys) {
  for (const k of keys) {
    if (obj && obj[k] !== undefined && obj[k] !== null) return obj[k];
  }
  return "";
}

// Accept either a plain array or an object holding the array under a key.
function listOf(data, key) {
  return Array.isArray(data) ? data : (data && data[key]) || [];
}

function flash(id, text, ok) {
  const el = document.getElementById(id);
  if (!el) return;
  el.textContent = text;
  el.className = "msg show " + (ok ? "good" : "err");
}

function clearFlash(id) {
  const el = document.getElementById(id);
  if (!el) return;
  el.textContent = "";
  el.className = "msg";
}

function saveSession(data) {
  localStorage.setItem("sears_token", data.access_token);
  localStorage.setItem("sears_role", data.role);
  localStorage.setItem("sears_name", data.first_name || "");
  if (data.user_id !== undefined && data.user_id !== null) {
    localStorage.setItem("sears_user_id", String(data.user_id));
  }
}

function logout() {
  localStorage.clear();
  location.href = "login.html";
}

// Redirect to login unless signed in with the expected role.
function requireRole(role) {
  if (localStorage.getItem("sears_token") && localStorage.getItem("sears_role") === role) return;
  location.href = "login.html";
  throw new Error("Not signed in as " + role);
}

// Legacy header fallback kept until all pages switch to mountShell().
function mountHeader(title) {
  const name = localStorage.getItem("sears_name") || "";
  document.body.insertAdjacentHTML("afterbegin",
    `<div class="top"><b>SEARS ${esc(title)}</b>
     <div><span class="who">${esc(name)}</span><button onclick="logout()">Log out</button></div></div>`);
}

async function api(path, method = "GET", body = null) {
  const headers = { "Content-Type": "application/json" };
  const token = localStorage.getItem("sears_token");
  if (token) headers.Authorization = "Bearer " + token;

  let res;
  try {
    res = await fetch(API_BASE + path, {
      method,
      headers,
      body: body ? JSON.stringify(body) : null,
    });
  } catch (e) {
    throw new Error("Cannot reach the server. Check that Uvicorn is running.");
  }

  let data = null;
  try { data = await res.json(); } catch (e) { /* no JSON body */ }

  // Redirect on expired token for protected routes, never during login/register.
  const isAuthCall = path.startsWith("/api/auth/");
  if (res.status === 401 && token && !isAuthCall) {
    logout();
  }

  if (!res.ok) {
    let detail = data && data.detail;
    if (Array.isArray(detail)) {
      detail = detail.map((d) => d.loc[d.loc.length - 1] + ": " + d.msg).join("; ");
    }
    throw new Error(detail || "Request failed (" + res.status + ")");
  }
  return data;
}

// Leaflet map centred on Lahore with OpenStreetMap tiles.
function makeMap(id) {
  const map = L.map(id).setView([31.5204, 74.3587], 12);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: "© OpenStreetMap contributors",
  }).addTo(map);
  return map;
}

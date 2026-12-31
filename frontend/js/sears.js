// Shared helpers for every SEARS page.
// If Uvicorn runs on another address, change API_BASE only here.
const API_BASE = location.port === "5500" ? "http://127.0.0.1:8000" : "";

const HOME_PAGE = {
  citizen: "citizen.html",
  dispatcher: "dispatcher.html",
  driver: "driver.html",
  admin: "admin.html",
};

const REDUCED = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/* ---------------- small utilities ---------------- */
// Escape text before putting it into HTML (stops script injection).
function esc(value) {
  return String(value == null ? "" : value).replace(/[&<>"']/g, (c) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
  ));
}
function badge(text, cls) { return `<span class="chip ${esc(cls)}">${esc(text)}</span>`; }
function statusText(s) { return String(s).replace("_", " ").replace(/^./, (c) => c.toUpperCase()); }
function fmtTime(s) { return s ? String(s).replace("T", " ").slice(0, 16) : ""; }
function pick(obj, ...keys) {
  for (const k of keys) { if (obj[k] !== undefined && obj[k] !== null) return obj[k]; }
  return "";
}
function listOf(data, key) { return Array.isArray(data) ? data : (data && data[key]) || []; }

function flash(id, text, ok) {
  const el = document.getElementById(id);
  el.textContent = text;
  el.className = "msg show " + (ok ? "good" : "err");
}
function clearFlash(id) {
  const el = document.getElementById(id);
  el.textContent = "";
  el.className = "msg";
}
function toast(text, ok = true) {
  const t = document.createElement("div");
  t.className = "toast" + (ok ? "" : " bad");
  t.setAttribute("role", "status");
  t.textContent = text;
  document.body.appendChild(t);
  setTimeout(() => t.remove(), 4200);
}

// Animate a number from its old value to a new one.
function countUp(el, to, suffix = "") {
  const n = Number(to);
  if (isNaN(n)) { el.textContent = to + suffix; return; }
  const from = Number(el.dataset.v || 0);
  el.dataset.v = n;
  if (REDUCED || from === n) { el.textContent = n + suffix; return; }
  const t0 = performance.now();
  (function step(t) {
    const p = Math.min(1, (t - t0) / 600);
    el.textContent = Math.round(from + (n - from) * p) + suffix;
    if (p < 1) requestAnimationFrame(step);
  })(t0);
}

/* ---------------- session ---------------- */
function saveSession(data) {
  localStorage.setItem("sears_token", data.access_token);
  localStorage.setItem("sears_role", data.role);
  localStorage.setItem("sears_name", data.first_name || "");
}
function logout() { localStorage.clear(); location.href = "login.html"; }
function requireRole(role) {
  if (localStorage.getItem("sears_token") && localStorage.getItem("sears_role") === role) return;
  location.href = "login.html";
  throw new Error("Not signed in as " + role);
}

async function api(path, method = "GET", body = null) {
  const headers = { "Content-Type": "application/json" };
  const token = localStorage.getItem("sears_token");
  if (token) headers.Authorization = "Bearer " + token;
  let res;
  try {
    res = await fetch(API_BASE + path, { method, headers, body: body ? JSON.stringify(body) : null });
  } catch (e) {
    throw new Error("Cannot reach the server. Check that Uvicorn is running.");
  }
  let data = null;
  try { data = await res.json(); } catch (e) { /* no JSON body */ }
  if (res.status === 401 && token) { logout(); }
  if (!res.ok) {
    let detail = data && data.detail;
    if (Array.isArray(detail)) detail = detail.map((d) => d.loc[d.loc.length - 1] + ": " + d.msg).join("; ");
    throw new Error(detail || "Request failed (" + res.status + ")");
  }
  return data;
}

/* ---------------- maps ---------------- */
function makeMap(id) {
  const map = L.map(id).setView([31.5204, 74.3587], 12);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19, attribution: "© OpenStreetMap contributors",
  }).addTo(map);
  return map;
}
const pinIcon = () => L.divIcon({ className: "", html: '<div class="pin"></div>', iconSize: [16, 16] });
const ambIcon = () => L.divIcon({ className: "", html: '<div class="amb"></div>', iconSize: [14, 14] });

/* ---------------- icons and logo ---------------- */
const ICONS = {
  home: '<path d="M3 11l9-8 9 8v10H3z"/>',
  plus: '<circle cx="12" cy="12" r="9"/><path d="M12 8v8M8 12h8"/>',
  nav: '<path d="M3 11l19-9-9 19-2-8z"/>',
  list: '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
  heart: '<path d="M20.8 4.6a5.5 5.5 0 00-7.8 0L12 5.7l-1-1.1a5.5 5.5 0 00-7.8 7.8l1 1.1L12 21l7.8-7.5 1-1.1a5.5 5.5 0 000-7.8z"/>',
  activity: '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
  truck: '<path d="M1 6h13v10H1zM14 10h4l3 3v3h-7"/><circle cx="5.5" cy="18" r="1.8"/><circle cx="17.5" cy="18" r="1.8"/>',
  pin: '<path d="M12 21s-7-6-7-11a7 7 0 0114 0c0 5-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/>',
  users: '<path d="M17 21v-2a4 4 0 00-4-4H5a4 4 0 00-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 00-3-3.9M16 3.1a4 4 0 010 7.8"/>',
  shield: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M9 12l2 2 4-4"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  send: '<path d="M22 2L11 13M22 2l-7 20-4-9-9-4z"/>',
  logout: '<path d="M9 21H5a2 2 0 01-2-2V5a2 2 0 012-2h4M16 17l5-5-5-5M21 12H9"/>',
  menu: '<path d="M3 6h18M3 12h18M3 18h18"/>',
  user: '<path d="M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2"/><circle cx="12" cy="7" r="4"/>',
  chart: '<path d="M18 20V10M12 20V4M6 20v-6"/>',
  back: '<path d="M19 12H5M12 19l-7-7 7-7"/>',
  sliders: '<path d="M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6"/>',
};
function icon(name) {
  return `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[name] || ""}</svg>`;
}
function logoSvg(size) {
  return `<svg width="${size}" height="${size}" viewBox="0 0 44 44" role="img" aria-label="SEARS logo"><rect width="44" height="44" rx="14" fill="#4F65C4"/><path d="M22 9v26" stroke="#fff" stroke-width="5" stroke-linecap="round"/><path d="M8 24h8l3-7 4 12 3-5h10" stroke="#fff" stroke-width="3" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
}
function logoLockup(size) {
  return `<div class="lockup">${logoSvg(size)}<div><b>SEARS</b><span>Smart Emergency Ambulance Response</span></div></div>`;
}
function brandHTML() {
  return `<i class="blob b1"></i><i class="blob b2"></i><i class="blob b3"></i>
  ${logoLockup(44)}
  <div><p class="hero">Every minute counts. The nearest ambulance is already on its way.</p>
  <div class="pills"><span>Priority queue</span><span>Road routing</span><span>Live tracking</span></div></div>
  <div><svg class="ecgsvg" viewBox="0 0 600 100" preserveAspectRatio="none" aria-hidden="true"><path class="ecg" pathLength="1000" vector-effect="non-scaling-stroke" d="M0 55H120L140 55L158 18L182 90L200 55H330L350 55L368 30L388 76L404 55H600" fill="none" stroke="#4F65C4" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>
  <p class="foot">Academic prototype. Not connected to real emergency services.</p></div>`;
}
document.querySelectorAll("[data-brand]").forEach((el) => { el.innerHTML = brandHTML(); });
document.querySelectorAll("[data-logo]").forEach((el) => { el.innerHTML = logoLockup(+el.dataset.logo); });

/* ---------------- app shell (sidebar + top bar) ---------------- */
// cfg: { roleLabel, nav:[{id,label,icon,title,sub,soon}], action:{label,onClick}, onShow(id) }
// The page holds <main id="views"> with one <section class="view" id="v-ID"> per nav item.
function initShell(cfg) {
  const views = document.getElementById("views");
  const name = localStorage.getItem("sears_name") || "";
  const role = localStorage.getItem("sears_role");
  const baseNav = (cfg.analyticsLink !== false && ["admin", "dispatcher"].includes(role))
    ? cfg.nav.concat([{ id: "analytics", label: "Analytics", icon: "chart", href: "insights.html" }])
    : cfg.nav;
  const allNav = cfg.profile === false ? baseNav : baseNav.concat([PROFILE_NAV]);
  const navHtml = allNav.map((n) => {
    const attrs = n.soon ? ' data-soon="1"' : (n.href ? ` data-href="${esc(n.href)}"` : "");
    return `<button class="nav" data-nav="${esc(n.id)}"${attrs}>${icon(n.icon)}<span>${esc(n.label)}</span>${n.soon ? '<span class="tag">Soon</span>' : ""}</button>`;
  }).join("");

  const app = document.createElement("div");
  app.className = "app";
  app.innerHTML = `
    <aside class="side" id="side">
      <div><div class="brandrow">${logoSvg(38)}<span>SEARS</span></div><nav aria-label="Main">${navHtml}</nav></div>
      <div class="user"><div class="av">${esc(name.slice(0, 2).toUpperCase() || "U")}</div>
        <div><b>${esc(name)}</b><br><span>${esc(cfg.roleLabel)}</span></div>
        <button class="out" aria-label="Log out" title="Log out" onclick="logout()">${icon("logout")}</button></div>
    </aside>
    <div class="main">
      <header class="bar">
        <div class="row0"><button class="menu soft" id="menu" aria-label="Open menu">${icon("menu")}</button>
          <div><h1 id="ttl"></h1><p id="sub"></p></div></div>
        <div>${cfg.action ? `<button id="actbtn">${esc(cfg.action.label)}</button>` : ""}</div>
      </header>
      <div class="content" id="content"></div>
    </div>`;
  document.body.prepend(app);
  const content = document.getElementById("content");
  while (views.firstChild) content.appendChild(views.firstChild);
  views.remove();
  if (cfg.profile !== false) setupProfile(content);

  function show(id) {
    const item = allNav.find((n) => n.id === id);
    document.querySelectorAll(".view").forEach((v) => { v.hidden = v.id !== "v-" + id; });
    document.querySelectorAll(".nav").forEach((b) => b.classList.toggle("on", b.dataset.nav === id));
    document.getElementById("ttl").textContent = item.title || item.label;
    document.getElementById("sub").textContent = item.sub || "";
    if (id === "profile") loadProfile();
    if (cfg.onShow) cfg.onShow(id);
  }
  // Slide and fade between sections where the browser supports it.
  function go(id) {
    if (document.startViewTransition && !REDUCED) document.startViewTransition(() => show(id));
    else show(id);
  }

  app.addEventListener("click", (e) => {
    const b = e.target.closest(".nav");
    if (!b) return;
    document.getElementById("side").classList.remove("open");
    if (b.dataset.soon) return toast("This feature is coming soon.");
    if (b.dataset.href) { location.href = b.dataset.href; return; }
    go(b.dataset.nav);
  });
  document.getElementById("menu").onclick = () => document.getElementById("side").classList.toggle("open");
  if (cfg.action) document.getElementById("actbtn").onclick = cfg.action.onClick;

  show(allNav.find((n) => !n.soon && !n.href).id);
  return { go, show };
}

/* ---------------- dispatch table (dispatcher and admin) ---------------- */
const DISPATCH_HEAD = "<tr><th>#</th><th>Emergency</th><th>Ambulance</th><th>Distance</th><th>ETA</th><th>Status</th><th>Assigned</th><th></th></tr>";
function dispatchRows(list, canComplete) {
  if (!list.length) return '<tr><td colspan="8" class="empty">No dispatches yet.</td></tr>';
  return list.map((d) => `<tr>
    <td>${d.dispatch_id}</td>
    <td>#${d.emergency_id} ${esc(d.emergency_type)} ${badge(d.severity, "s" + d.severity)}</td>
    <td><b>${esc(d.plate_number)}</b></td>
    <td>${d.distance_km == null ? "" : d.distance_km + " km"}</td>
    <td>${d.eta_minutes == null ? "" : d.eta_minutes + " min"}</td>
    <td>${badge(statusText(d.status), d.status)}</td>
    <td>${fmtTime(d.assigned_at)}</td>
    <td>${canComplete && !["completed", "cancelled"].includes(d.status) ? `<button class="sm soft" data-done="${d.dispatch_id}">Mark completed</button>` : ""}</td>
  </tr>`).join("");
}

/* ---------------- profile page (added to every dashboard) ---------------- */
const PROFILE_NAV = { id: "profile", label: "My profile", icon: "user", title: "My profile", sub: "Your account details and password." };
const ROLE_LABEL = { citizen: "Citizen", driver: "Ambulance driver", dispatcher: "Dispatcher", admin: "Administrator" };

function setupProfile(content) {
  const sec = document.createElement("section");
  sec.className = "view";
  sec.id = "v-profile";
  sec.innerHTML = `
    <div class="card"><div class="pro">
      <div class="bigav" id="pAv">?</div>
      <div><h2 id="pName" style="font-size:26px">Loading...</h2>
        <p class="muted" id="pUser"></p><p class="muted" id="pRole"></p>
        <p id="pActive" style="font-weight:700"></p><p class="muted" id="pSince"></p></div>
    </div></div>
    <div class="card"><h2>Account information</h2><p class="sub">These details come from your registration.</p>
      <div class="dl">
        <div><span>First name</span><b id="pFirst"></b></div><div><span>Last name</span><b id="pLast"></b></div>
        <div><span>Email</span><b id="pEmail"></b></div><div><span>Phone</span><b id="pPhone"></b></div>
        <div><span>Username</span><b id="pUname"></b></div><div><span>User ID</span><b id="pId"></b></div>
      </div></div>
    <div class="card"><h2>Change password</h2><p class="sub">Use at least 8 characters.</p>
      <form id="pwForm"><div class="row">
        <div><label for="pw0">Current password</label><input id="pw0" type="password" autocomplete="current-password" required></div>
        <div><label for="pw1">New password</label><input id="pw1" type="password" minlength="8" maxlength="72" autocomplete="new-password" required></div>
        <div><label for="pw2">Confirm password</label><input id="pw2" type="password" minlength="8" maxlength="72" autocomplete="new-password" required></div>
        <button>Update password</button></div></form></div>`;
  content.appendChild(sec);

  document.getElementById("pwForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const n1 = document.getElementById("pw1").value;
    if (n1 !== document.getElementById("pw2").value) return toast("The new passwords do not match.", false);
    try {
      await api("/api/profile/change-password", "POST", {
        current_password: document.getElementById("pw0").value, new_password: n1,
      });
      toast("Password updated.");
      e.target.reset();
    } catch (err) { toast(err.message === "Not Found" ? PROFILE_MISSING : err.message, false); }
  });
}

const PROFILE_MISSING = "Profile service not found. Add routes/profile.py to the backend and include it in main.py.";

async function loadProfile() {
  const set = (id, text) => { document.getElementById(id).textContent = text; };
  try {
    const u = await api("/api/profile/me");
    set("pAv", ((u.first_name[0] || "") + (u.last_name[0] || "")).toUpperCase());
    set("pName", u.first_name + " " + u.last_name);
    set("pUser", "@" + u.username);
    set("pRole", "Role: " + (ROLE_LABEL[u.role] || u.role));
    const ok = u.is_active && u.approval_status === "approved";
    set("pActive", ok ? "Active account" : "Account not active");
    document.getElementById("pActive").style.color = ok ? "var(--mint-ink)" : "var(--blush-ink)";
    const d = new Date(String(u.created_at).slice(0, 10));
    set("pSince", "Member since: " + (isNaN(d) ? "" : d.toLocaleDateString("en-GB", { month: "long", year: "numeric" })));
    set("pFirst", u.first_name); set("pLast", u.last_name); set("pEmail", u.email);
    set("pPhone", u.phone_number); set("pUname", u.username); set("pId", u.user_id);
  } catch (err) { toast(err.message === "Not Found" ? PROFILE_MISSING : err.message, false); }
}
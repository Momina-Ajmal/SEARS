// Shared UI rendering helpers for loading, empty, error, badges, and modals.

function renderLoadingState(message = "Loading data...") {
  return `<div class="state-box" role="status" aria-live="polite">
    <div class="spinner" aria-hidden="true"></div>
    <p class="state-box-title">${esc(message)}</p>
  </div>`;
}

function renderEmptyState(title, detail = "") {
  return `<div class="state-box">
    <svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="#7A8AA8" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <circle cx="12" cy="12" r="10"/><path d="M8 12h8"/>
    </svg>
    <p class="state-box-title">${esc(title)}</p>
    ${detail ? `<p class="state-box-text">${esc(detail)}</p>` : ""}
  </div>`;
}

function renderErrorState(message, retryAttr = "") {
  const retryBtn = retryAttr
    ? `<button type="button" class="btn btn-secondary btn-sm" style="margin-top:12px" ${retryAttr}>Try Again</button>`
    : "";
  return `<div class="state-box" role="alert">
    <svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="#EF4444" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>
    </svg>
    <p class="state-box-title">Could not load data</p>
    <p class="state-box-text">${esc(message)}</p>
    ${retryBtn}
  </div>`;
}

function renderEmptyRow(colSpan, text) {
  return `<tr><td colspan="${colSpan}">${renderEmptyState(text)}</td></tr>`;
}

function renderLoadingRow(colSpan, text = "Loading...") {
  return `<tr><td colspan="${colSpan}">${renderLoadingState(text)}</td></tr>`;
}

// Convert numeric severity (1-5) into a readable badge.
function severityBadge(severity) {
  const num = Number(severity);
  const label = num >= 5 ? "Critical (5)"
    : num === 4 ? "Urgent (4)"
    : num === 3 ? "Serious (3)"
    : num === 2 ? "Moderate (2)"
    : "Low (1)";
  return badge(label, "s" + num);
}

// Convert snake_case status strings into readable badges.
function statusBadge(status) {
  const clean = String(status || "").replace(/_/g, " ");
  const title = clean.replace(/\b\w/g, (c) => c.toUpperCase());
  return badge(title, status);
}

// Accessible modal open/close helper.
let lastFocusedBeforeModal = null;

function openModal(modalId) {
  const backdrop = document.getElementById(modalId);
  if (!backdrop) return;
  lastFocusedBeforeModal = document.activeElement;
  backdrop.classList.add("is-open");
  backdrop.setAttribute("aria-hidden", "false");
  const closeBtn = backdrop.querySelector("[data-modal-close]");
  if (closeBtn) closeBtn.focus();
}

function closeModal(modalId) {
  const backdrop = document.getElementById(modalId);
  if (!backdrop) return;
  backdrop.classList.remove("is-open");
  backdrop.setAttribute("aria-hidden", "true");
  if (lastFocusedBeforeModal && typeof lastFocusedBeforeModal.focus === "function") {
    lastFocusedBeforeModal.focus();
  }
}

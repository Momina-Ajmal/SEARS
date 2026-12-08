// frontend/js/dashboard.js
// Used by citizen.html, driver.html, dispatcher.html and admin.html.
// 1) Sends the user back to login if they are not logged in as the right role.
// 2) Shows their first name.
// 3) Makes the Log out button work.

// Each page says which role it is for, e.g. <body data-role="citizen">
const pageRole = document.body.dataset.role;

const token = localStorage.getItem("access_token");
const savedRole = localStorage.getItem("role");

// Not logged in, or logged in as a different role -> go to login
if (!token || savedRole !== pageRole) {
    window.location.href = "login.html";
}

// Show the first name saved at login
const nameSpot = document.getElementById("userName");
if (nameSpot) {
    nameSpot.textContent = localStorage.getItem("first_name") || "";
}

// Log out: forget everything we saved, then go to login
document.getElementById("logoutBtn").addEventListener("click", function () {
    localStorage.removeItem("access_token");
    localStorage.removeItem("role");
    localStorage.removeItem("user_id");
    localStorage.removeItem("first_name");
    window.location.href = "login.html";
});
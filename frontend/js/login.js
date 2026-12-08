// frontend/js/login.js
// Handles the login form: sends username, password and role to the backend,
// saves the token, then sends the user to the page for their role.

const form = document.getElementById("loginForm");
const messageBox = document.getElementById("message");
const submitBtn = document.getElementById("submitBtn");

// Which page each role goes to after login
const rolePages = {
    citizen: "citizen.html",
    driver: "driver.html",
    dispatcher: "dispatcher.html",
    admin: "admin.html"
};

function showMessage(text, type) {
    messageBox.textContent = text;
    messageBox.className = "message " + type;
}

function setFieldError(name, text) {
    document.getElementById("err_" + name).textContent = text;
}

form.addEventListener("submit", async function (event) {
    event.preventDefault();
    messageBox.className = "message"; // hide old message
    setFieldError("username", "");
    setFieldError("password", "");

    const values = {
        username: document.getElementById("username").value.trim(),
        password: document.getElementById("password").value,
        role: document.getElementById("role").value
    };

    // Browser-side checks (the backend checks again)
    let ok = true;
    if (values.username === "") { setFieldError("username", "Username is required."); ok = false; }
    if (values.password === "") { setFieldError("password", "Password is required."); ok = false; }
    if (!ok) return;

    submitBtn.disabled = true;
    submitBtn.textContent = "Please wait...";

    try {
        const data = await apiRequest("/api/auth/login", "POST", values);

        // Save what we need for later pages
        localStorage.setItem("access_token", data.access_token);
        localStorage.setItem("role", data.role);
        localStorage.setItem("user_id", data.user_id);
        localStorage.setItem("first_name", data.first_name);

        // Go to the page for this role
        window.location.href = rolePages[data.role];

    } catch (error) {
        // Shows the server's message, e.g. "Account is waiting for admin approval"
        showMessage(error.message, "error");
        submitBtn.disabled = false;
        submitBtn.textContent = "Log in";
    }
});
// frontend/js/signup.js
// Handles the signup form: checks fields, sends them to the backend, shows the result.

const form = document.getElementById("signupForm");
const messageBox = document.getElementById("message");
const submitBtn = document.getElementById("submitBtn");

// List of text fields we validate (each has an input and an error line)
const fields = ["first_name", "last_name", "email", "phone_number", "username", "password"];

// Show a message at the top of the form. type is "error" or "success".
function showMessage(text, type) {
    messageBox.textContent = text;
    messageBox.className = "message " + type;
}

// Show or clear the small red error under one field
function setFieldError(name, text) {
    document.getElementById("err_" + name).textContent = text;
}

// Browser-side checks, only for convenience. The backend checks again.
// Returns true if everything is fine.
function validate(values) {
    let ok = true;
    fields.forEach(f => setFieldError(f, "")); // clear old errors

    if (values.first_name === "") { setFieldError("first_name", "First name is required."); ok = false; }
    if (values.last_name === "") { setFieldError("last_name", "Last name is required."); ok = false; }

    // Simple email shape check: something@something.something
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(values.email)) {
        setFieldError("email", "Enter a valid email address."); ok = false;
    }
    if (values.phone_number.length < 7) {
        setFieldError("phone_number", "Enter a valid phone number."); ok = false;
    }
    if (values.username.length < 3) {
        setFieldError("username", "Username must be at least 3 characters."); ok = false;
    }
    if (values.password.length < 8) {
        setFieldError("password", "Password must be at least 8 characters."); ok = false;
    }
    return ok;
}

// Runs when the user clicks "Sign up"
form.addEventListener("submit", async function (event) {
    event.preventDefault(); // stop the browser from reloading the page
    messageBox.className = "message"; // hide old message

    // Read what the user typed
    const values = {
        first_name: document.getElementById("first_name").value.trim(),
        last_name: document.getElementById("last_name").value.trim(),
        email: document.getElementById("email").value.trim(),
        phone_number: document.getElementById("phone_number").value.trim(),
        username: document.getElementById("username").value.trim(),
        password: document.getElementById("password").value,
        role: document.getElementById("role").value
    };

    if (!validate(values)) return; // stop if something is wrong

    submitBtn.disabled = true;           // prevent double clicks
    submitBtn.textContent = "Please wait...";

    try {
        await apiRequest("/api/auth/register", "POST", values);

        if (values.role === "citizen") {
            showMessage("Account created! Redirecting to login...", "success");
        } else {
            showMessage("Account created! An admin must approve it before you can log in.", "success");
        }
        form.reset();
        setTimeout(() => { window.location.href = "login.html"; }, 2500);

    } catch (error) {
        // Shows the server's message, e.g. "Username already exists"
        showMessage(error.message, "error");
    } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = "Sign up";
    }
});
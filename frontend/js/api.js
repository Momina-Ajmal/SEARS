// frontend/js/api.js
// Shared helper functions used by every page.

// Address of our backend (FastAPI). Change it here if it ever changes.
const API_URL = "http://127.0.0.1:8000";

// Sends a request to the backend and returns the result.
// path   : for example "/api/auth/login"
// method : "GET" or "POST"
// body   : data to send (a JavaScript object) or null
// auth   : true if the request needs the login token
async function apiRequest(path, method = "GET", body = null, auth = false) {
  const headers = { "Content-Type": "application/json" };

  // For protected pages, send the saved token: Authorization: Bearer <token>
  if (auth) {
    const token = localStorage.getItem("access_token");
    if (token) {
      headers["Authorization"] = "Bearer " + token;
    }
  }

  const options = { method: method, headers: headers };
  if (body) {
    options.body = JSON.stringify(body); // turn the object into JSON text
  }

  let response;
  try {
    response = await fetch(API_URL + path, options);
  } catch (error) {
    // This happens when the backend is not running or CORS is not set up
    throw new Error("Cannot reach the server. Is the backend running?");
  }

  // Try to read the JSON answer (it can be empty on some errors)
  let data = null;
  try {
    data = await response.json();
  } catch (error) {
    data = null;
  }

  // If the server says error (400, 401, 403, 409...), show its message
  if (!response.ok) {
    let message = "Something went wrong.";
    if (data && typeof data.detail === "string") {
      message = data.detail;            // e.g. "Account is waiting for admin approval"
    } else if (data && Array.isArray(data.detail)) {
      message = data.detail[0].msg;     // validation error from FastAPI
    }
    throw new Error(message);
  }

  return data;
}
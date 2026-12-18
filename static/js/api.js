// Every call to the back-end goes through here, so errors look the same everywhere.

export class ApiError extends Error {
  constructor(status, code, message, fields = []) {
    super(message);
    this.status = status;
    this.code = code;
    this.fields = fields;
  }
}

export async function api(path, { method = "GET", body } = {}) {
  const options = { method, credentials: "same-origin", headers: {} };
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }

  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new ApiError(0, "network_error", "Could not reach the server. Check your connection.");
  }

  if (response.status === 204) return null;
  if (!response.ok) throw await errorFrom(response);
  return response.json().catch(() => null);
}

// The ApiError for a failed response, read from the API's error body when it has one.
export async function errorFrom(response) {
  const data = await response.json().catch(() => null);
  const error = data?.error ?? {};
  return new ApiError(
    response.status,
    error.code ?? "unknown_error",
    error.message ?? "Something went wrong. Try again.",
    error.fields ?? [],
  );
}

// For pages that need a logged-in user: returns the user or sends them to log in.
export async function requireUser() {
  try {
    return await api("/api/auth/me");
  } catch (error) {
    if (error.status === 401) {
      window.location.replace("/login.html");
      return new Promise(() => {}); // stop the page script while the browser navigates
    }
    throw error;
  }
}

// For the login and register pages: skip them if already logged in.
export async function redirectIfLoggedIn(target = "/trips.html") {
  try {
    await api("/api/auth/me");
    window.location.replace(target);
  } catch {
    // Not logged in: stay on the page.
  }
}

export async function logout() {
  try {
    await api("/api/auth/logout", { method: "POST" });
  } finally {
    window.location.assign("/");
  }
}

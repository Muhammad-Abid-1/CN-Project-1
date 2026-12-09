// All API calls use relative URLs (/api/v1/...): the browser talks only to VM1,
// which serves this page. No secrets and no cryptography live in the frontend.
// The JWT is in an HttpOnly cookie that the browser attaches automatically.

export class ApiError extends Error {
  constructor(status, code, message, details) {
    super(message);
    this.status = status;
    this.code = code;
    this.details = details || {};
  }
}

const FALLBACK = {
  429: "Too many attempts. Please wait a minute and try again.",
  502: "The backend is unreachable (502 Bad Gateway).",
  503: "Service unavailable.",
  504: "The backend did not answer in time (504).",
};

export async function api(path, { method = "GET", body } = {}) {
  let res;
  try {
    res = await fetch(`/api/v1${path}`, {
      method,
      credentials: "same-origin",
      headers: body !== undefined ? { "Content-Type": "application/json" } : {},
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError(0, "NETWORK_ERROR", "Network error: cannot reach the server.");
  }

  let json = null;
  try {
    json = await res.json(); // Nginx error pages (429, 502) are HTML, not JSON
  } catch {
    /* ignore */
  }

  if (!res.ok) {
    const e = json?.error;
    throw new ApiError(
      res.status,
      e?.code || `HTTP_${res.status}`,
      e?.message || FALLBACK[res.status] || `Request failed (${res.status})`,
      e?.details
    );
  }
  return json?.data;
}

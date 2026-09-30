// All requests go through one small helper. The HttpOnly session cookie is
// handled by the browser; passwords/tokens are never kept in browser storage.
export const apiBaseUrl = (
  import.meta.env.VITE_API_BASE_URL ||
  "http://" + window.location.hostname + ":8000"
).replace(/\/$/, "");

export async function apiRequest(path, { method = "GET", body } = {}) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 20000);
  try {
    const response = await fetch(apiBaseUrl + "/api" + path, {
      method,
      credentials: "include",
      signal: controller.signal,
      headers: body === undefined ? {} : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    let data;
    try {
      data = await response.json();
    } catch {
      throw new Error(
        "The server returned an unreadable response. Please try again.",
      );
    }
    if (!response.ok) {
      if (response.status === 401 && !path.startsWith("/auth/")) {
        window.dispatchEvent(new Event("workbloom:unauthorized"));
      }
      let message =
        typeof data.detail === "string"
          ? data.detail
          : "Please check the entered values.";
      if (Array.isArray(data.detail)) {
        message = data.detail
          .map((item) => item.loc.at(-1) + ": " + item.msg)
          .join(" ");
      }
      const error = new Error(message);
      error.status = response.status;
      throw error;
    }
    return data;
  } catch (error) {
    if (error.name === "AbortError")
      throw new Error(
        "The request took too long. Your answers are still here; please retry.",
      );
    if (error instanceof TypeError)
      throw new Error(
        "Cannot reach the server. Start Python with .venv/Scripts/python.exe -B api.py.",
      );
    throw error;
  } finally {
    clearTimeout(timeout);
  }
}

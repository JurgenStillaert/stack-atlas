let token = "";
let profileId = null;

export async function api(path, method = "GET", body, options = {}) {
  const upload = body instanceof FormData;
  const response = await fetch("/api" + path, {
    method,
    credentials: "same-origin",
    ...options,
    headers: {
      ...(!upload && { "Content-Type": "application/json" }),
      "X-CSRFToken": token,
      ...(profileId != null && method !== "GET" && { "X-Stack-Atlas-Profile": String(profileId) }),
      ...options.headers,
    },
    ...(body === undefined ? {} : { body: upload ? body : JSON.stringify(body) }),
  });
  const result = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(
      result.error || "The request failed. Please try again.",
    );
    error.status = response.status;
    error.detail = result;
    throw error;
  }
  if (result.csrfToken) {
    token = result.csrfToken;
    profileId = result.user?.id ?? null;
  }
  return result;
}

export function coursePath(courseId) {
  return courseId ? "/courses/" + encodeURIComponent(courseId) : "";
}

export function lessonPath(courseId, id) {
  return coursePath(courseId) + "/lessons/" + encodeURIComponent(id);
}

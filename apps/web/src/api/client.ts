export async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const correlationId = crypto.randomUUID();
  const token = localStorage.getItem("tripsphere_access_token");

  const headers = new Headers(options.headers || {});
  headers.set("X-Correlation-ID", correlationId);
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(path, { ...options, headers });
  const text = await response.text();
  let data: Record<string, unknown> = {};
  try {
    data = text ? (JSON.parse(text) as Record<string, unknown>) : {};
  } catch {
    throw new Error(`Unexpected server response (${response.status})`);
  }

  if (!response.ok) {
    const errObj = data.error as { message?: string } | undefined;
    const msg = errObj?.message || `Request failed (${response.status})`;
    throw new Error(msg);
  }
  return data as T;
}
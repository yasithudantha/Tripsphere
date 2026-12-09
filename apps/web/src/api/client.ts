export async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const correlationId = crypto.randomUUID();
  const token = localStorage.getItem("tripsphere_access_token");

  const headers = new Headers(options.headers || {});
  headers.set("X-Correlation-ID", correlationId);
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(path, { ...options, headers });
  const text = await response.text();
  let data: any = {};
  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    throw new Error(`Unexpected server response (${response.status})`);
  }

  if (!response.ok) {
    const msg = data?.error?.message || `Request failed (${response.status})`;
    throw new Error(msg);
  }
  return data as T;
}
export class ApiError extends Error {
  status: number;
  currentRevision?: string;

  constructor(message: string, status: number, currentRevision?: string) {
    super(message);
    this.status = status;
    this.currentRevision = currentRevision;
  }
}

interface RequestOptions {
  method?: string;
  body?: unknown;
  revision?: string;
}

/** Network failures surface as ApiError with status 0, so callers handle one error type. */
export async function request<T>(path: string, { method = "GET", body, revision }: RequestOptions = {}): Promise<T> {
  const headers: Record<string, string> = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (revision !== undefined) headers["If-Match"] = `"${revision}"`;
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("Cannot reach the server", 0);
  }
  if (!response.ok) {
    const data = (await response.json().catch(() => ({}))) as { detail?: unknown; current_revision?: string };
    const detail = typeof data.detail === "string" ? data.detail : `Request failed (${response.status})`;
    throw new ApiError(detail, response.status, data.current_revision);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

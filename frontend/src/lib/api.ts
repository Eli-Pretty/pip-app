import type {
  DeleteScope,
  GameState,
  NewTask,
  Task,
  UpgradeKey,
} from "./types";

/** Returns a Clerk session token, or null when the user is signed out. */
export type TokenGetter = () => Promise<string | null>;

/**
 * A failed API call. `status` is the HTTP status (401, 404, 409, 422, 503...)
 * and `message` is the server's `detail` text when it sent one, so the UI can
 * show something meaningful instead of "Request failed".
 */
export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

function baseUrl(): string {
  // Inlined at build time. Falls back to the local dev API.
  return (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(
    /\/+$/,
    "",
  );
}

async function errorMessage(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: unknown };
    // FastAPI sends a string for our own errors and a list of objects for
    // request-validation errors.
    if (typeof body.detail === "string") return body.detail;
    if (Array.isArray(body.detail)) return "Some of the details were invalid.";
  } catch {
    // Not JSON (for example a proxy error page): fall through.
  }
  return `Request failed (${response.status})`;
}

async function request<T>(
  getToken: TokenGetter,
  method: string,
  path: string,
  body?: unknown,
): Promise<T> {
  const token = await getToken();
  if (!token) throw new ApiError(401, "You are signed out.");

  const response = await fetch(`${baseUrl()}${path}`, {
    method,
    headers: {
      Authorization: `Bearer ${token}`,
      ...(body === undefined ? {} : { "Content-Type": "application/json" }),
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  });

  if (!response.ok) {
    throw new ApiError(response.status, await errorMessage(response));
  }
  return (await response.json()) as T;
}

/** One small object per signed-in user; every method returns fresh state. */
export function createApi(getToken: TokenGetter) {
  return {
    /** Open the app: apply any missed days, then return the current state. */
    refresh: () => request<GameState>(getToken, "POST", "/api/refresh"),

    /** Every task that is still running (for the full task list). */
    tasks: () => request<Task[]>(getToken, "GET", "/api/tasks"),

    createTask: (task: NewTask) =>
      request<GameState>(getToken, "POST", "/api/tasks", task),

    completeOccurrence: (occurrenceId: number) =>
      request<GameState>(
        getToken,
        "POST",
        `/api/occurrences/${occurrenceId}/complete`,
      ),

    resumeTask: (taskId: number) =>
      request<GameState>(getToken, "POST", `/api/tasks/${taskId}/resume`),

    /** "this" removes one occurrence (needs its id); "following" ends the series. */
    deleteTask: (taskId: number, scope: DeleteScope, occurrenceId?: number) => {
      const query = new URLSearchParams({ scope });
      if (occurrenceId !== undefined) {
        query.set("occurrence_id", String(occurrenceId));
      }
      return request<GameState>(
        getToken,
        "DELETE",
        `/api/tasks/${taskId}?${query.toString()}`,
      );
    },

    purchaseUpgrade: (key: UpgradeKey) =>
      request<GameState>(getToken, "POST", `/api/upgrades/${key}/purchase`),

    me: () => request<{ timezone: string }>(getToken, "GET", "/api/me"),

    setTimezone: (timezone: string) =>
      request<{ timezone: string }>(getToken, "PATCH", "/api/me", { timezone }),
  };
}

export type Api = ReturnType<typeof createApi>;

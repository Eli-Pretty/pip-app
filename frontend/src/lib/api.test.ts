import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, createApi } from "./api";

const state = { today: "2026-12-13", pet: { name: "Pip" } };

// A Response body can be read only once, so build a fresh one per call.
function mockFetch(response: Response) {
  const fn = vi.fn().mockImplementation(async () => response.clone());
  vi.stubGlobal("fetch", fn);
  return fn;
}

afterEach(() => vi.unstubAllGlobals());

describe("createApi", () => {
  it("sends the Clerk token as a Bearer header to the refresh endpoint", async () => {
    const fetchMock = mockFetch(Response.json(state));
    const api = createApi(async () => "tok_123");

    const result = await api.refresh();

    expect(result).toEqual(state);
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("http://localhost:8000/api/refresh");
    expect(init.method).toBe("POST");
    expect(init.headers.Authorization).toBe("Bearer tok_123");
  });

  it("does not call the API at all when signed out", async () => {
    const fetchMock = mockFetch(Response.json(state));
    const api = createApi(async () => null);

    await expect(api.refresh()).rejects.toMatchObject({ status: 401 });
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("turns the server's detail text into an ApiError message", async () => {
    mockFetch(Response.json({ detail: "Task not found" }, { status: 404 }));
    const api = createApi(async () => "tok");

    const error = await api.refresh().catch((e: unknown) => e);

    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 404, message: "Task not found" });
  });

  it("copes with validation-error lists and non-JSON failures", async () => {
    mockFetch(Response.json({ detail: [{ msg: "bad" }] }, { status: 422 }));
    const api = createApi(async () => "tok");
    await expect(api.refresh()).rejects.toMatchObject({ status: 422 });

    mockFetch(new Response("<html>Bad gateway</html>", { status: 502 }));
    await expect(api.refresh()).rejects.toMatchObject({
      status: 502,
      message: "Request failed (502)",
    });
  });

  it("posts a new task as JSON with a content type", async () => {
    const fetchMock = mockFetch(Response.json(state, { status: 201 }));
    const api = createApi(async () => "tok");

    await api.createTask({ title: "Walk", recurrence_type: "daily" });

    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("http://localhost:8000/api/tasks");
    expect(init.method).toBe("POST");
    expect(init.headers["Content-Type"]).toBe("application/json");
    expect(JSON.parse(init.body)).toEqual({
      title: "Walk",
      recurrence_type: "daily",
    });
  });

  it("builds the complete, resume and purchase URLs", async () => {
    const fetchMock = mockFetch(Response.json(state));
    const api = createApi(async () => "tok");

    await api.completeOccurrence(7);
    await api.resumeTask(3);
    await api.purchaseUpgrade("chew_toy");

    expect(fetchMock.mock.calls.map((c) => c[0])).toEqual([
      "http://localhost:8000/api/occurrences/7/complete",
      "http://localhost:8000/api/tasks/3/resume",
      "http://localhost:8000/api/upgrades/chew_toy/purchase",
    ]);
  });

  it("deletes with a scope, and adds the occurrence id only when given", async () => {
    const fetchMock = mockFetch(Response.json(state));
    const api = createApi(async () => "tok");

    await api.deleteTask(5, "following");
    await api.deleteTask(5, "this", 12);

    const [first, second] = fetchMock.mock.calls;
    expect(first[0]).toBe("http://localhost:8000/api/tasks/5?scope=following");
    expect(first[1].method).toBe("DELETE");
    expect(second[0]).toBe(
      "http://localhost:8000/api/tasks/5?scope=this&occurrence_id=12",
    );
  });

  it("patches the timezone", async () => {
    const fetchMock = mockFetch(Response.json({ timezone: "America/Edmonton" }));
    const api = createApi(async () => "tok");

    await api.setTimezone("America/Edmonton");

    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("http://localhost:8000/api/me");
    expect(init.method).toBe("PATCH");
    expect(JSON.parse(init.body)).toEqual({ timezone: "America/Edmonton" });
  });
});

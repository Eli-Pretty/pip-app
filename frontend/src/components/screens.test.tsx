// @vitest-environment jsdom
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { GameState } from "@/lib/types";
import { AddTaskDialog } from "./add-task-dialog";
import { HomeScreen } from "./home-screen";

// A stable fake Clerk session: signed in, with a token.
const getToken = async () => "tok_test";
vi.mock("@clerk/nextjs", () => ({
  useAuth: () => ({ getToken, isLoaded: true, isSignedIn: true }),
}));

function makeState(overrides: Partial<GameState> = {}): GameState {
  return {
    today: "2026-12-14",
    pet: {
      name: "Pip",
      species: "corgi",
      health: 250,
      max_health: 250,
      in_peril: false,
      surplus_points: 35,
      upgrades: [],
    },
    completions_today: 0,
    rewarded_completions_remaining: 7,
    occurrences: [
      { id: 2, task_id: 20, title: "Feed Pip", due_date: "2026-12-14", status: "done" },
      { id: 1, task_id: 10, title: "Walk Pip", due_date: "2026-12-14", status: "pending" },
    ],
    paused_tasks: [],
    ...overrides,
  };
}

/** Fake API: answers by "METHOD /path", records every call. */
function fakeApi(routes: Record<string, () => Response>) {
  const calls: { key: string; body: unknown }[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string, init?: RequestInit) => {
      const path = new URL(url).pathname;
      const key = `${init?.method ?? "GET"} ${path}`;
      calls.push({ key, body: init?.body ? JSON.parse(init.body as string) : undefined });
      const handler = routes[key];
      if (!handler) throw new Error(`Unexpected request: ${key}`);
      return handler();
    }),
  );
  return calls;
}

function renderWithClient(ui: ReactNode) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

beforeEach(() => vi.stubGlobal("scrollTo", vi.fn()));
afterEach(() => vi.unstubAllGlobals());

describe("HomeScreen", () => {
  it("shows the pet, its health and today's tasks, unfinished first", async () => {
    fakeApi({ "POST /api/refresh": () => Response.json(makeState()) });
    renderWithClient(<HomeScreen />);

    expect(await screen.findByRole("heading", { name: "Pip" })).toBeInTheDocument();
    expect(screen.getByRole("progressbar", { name: "Pip's health" })).toHaveAttribute(
      "aria-valuenow",
      "250",
    );
    expect(screen.getByRole("img", { name: /happy/ })).toBeInTheDocument();

    const rows = within(screen.getByRole("list")).getAllByRole("listitem");
    expect(rows[0]).toHaveTextContent("Walk Pip"); // pending before done
    expect(rows[1]).toHaveTextContent("Feed Pip");
  });

  it("completes a task and shows the state the server sends back", async () => {
    const after = makeState({
      pet: { ...makeState().pet, surplus_points: 40 },
      occurrences: makeState().occurrences.map((o) => ({ ...o, status: "done" as const })),
    });
    const calls = fakeApi({
      "POST /api/refresh": () => Response.json(makeState()),
      "POST /api/occurrences/1/complete": () => Response.json(after),
      "GET /api/tasks": () => Response.json([]),
    });
    renderWithClient(<HomeScreen />);

    await userEvent.click(await screen.findByRole("button", { name: "Complete Walk Pip" }));

    expect(await screen.findByText(/★ 40 surplus/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Complete Walk Pip" })).not.toBeInTheDocument();
    expect(calls.map((c) => c.key)).toContain("POST /api/occurrences/1/complete");
  });

  it("shows the pet in peril with a warning", async () => {
    fakeApi({
      "POST /api/refresh": () =>
        Response.json(makeState({ pet: { ...makeState().pet, health: 25, in_peril: true } })),
    });
    renderWithClient(<HomeScreen />);

    expect(await screen.findByRole("img", { name: /in peril/ })).toBeInTheDocument();
    expect(screen.getByText(/Pip is in peril/)).toBeInTheDocument();
  });

  it("offers to resume a paused task", async () => {
    const paused = {
      id: 10,
      title: "Walk Pip",
      recurrence_type: "daily" as const,
      days_of_week: null,
      start_date: "2026-12-01",
      end_date: null,
      status: "paused" as const,
      missed_streak: 3,
    };
    const calls = fakeApi({
      "POST /api/refresh": () => Response.json(makeState({ paused_tasks: [paused] })),
      "POST /api/tasks/10/resume": () => Response.json(makeState()),
      "GET /api/tasks": () => Response.json([]),
    });
    renderWithClient(<HomeScreen />);

    expect(await screen.findByText(/is paused after 3 misses/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Resume" }));

    await waitFor(() => expect(screen.queryByText(/is paused/)).not.toBeInTheDocument());
    expect(calls.map((c) => c.key)).toContain("POST /api/tasks/10/resume");
  });

  it("shows a readable message with a retry when the API is down", async () => {
    fakeApi({
      "POST /api/refresh": () => Response.json({ detail: "Authentication is not configured" }, { status: 503 }),
    });
    renderWithClient(<HomeScreen />);

    expect(await screen.findByText("Authentication is not configured")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
  });
});

describe("AddTaskDialog", () => {
  const open = (onClose = vi.fn()) => {
    renderWithClient(<AddTaskDialog open onClose={onClose} today="2026-12-14" />);
    return onClose;
  };

  it("won't submit without a name, and says why", async () => {
    const calls = fakeApi({});
    open();

    await userEvent.click(screen.getByRole("button", { name: "Add task" }));

    expect(screen.getByRole("alert")).toHaveTextContent("Give the task a name.");
    expect(calls).toHaveLength(0);
  });

  it("only shows the weekday choices for 'Some days'", async () => {
    open();
    expect(screen.queryByRole("checkbox", { name: "Mon" })).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole("radio", { name: "Some days" }));

    expect(screen.getByRole("checkbox", { name: "Mon" })).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Add task" }));
    expect(screen.getByRole("alert")).toHaveTextContent("Give the task a name.");
  });

  it("creates the task, sends the right body, and closes", async () => {
    const calls = fakeApi({
      "POST /api/tasks": () => Response.json(makeState(), { status: 201 }),
      "GET /api/tasks": () => Response.json([]),
    });
    const onClose = open();

    await userEvent.type(screen.getByLabelText("What needs doing?"), "Stretch");
    await userEvent.click(screen.getByRole("radio", { name: "Some days" }));
    await userEvent.click(screen.getByRole("checkbox", { name: "Wed" }));
    await userEvent.click(screen.getByRole("checkbox", { name: "Mon" }));
    await userEvent.click(screen.getByRole("button", { name: "Add task" }));

    await waitFor(() => expect(onClose).toHaveBeenCalled());
    expect(calls.find((c) => c.key === "POST /api/tasks")?.body).toEqual({
      title: "Stretch",
      recurrence_type: "specific_days",
      start_date: "2026-12-14",
      days_of_week: [0, 2],
    });
  });

  it("shows the server's message and stays open when the server says no", async () => {
    fakeApi({
      "POST /api/tasks": () => Response.json({ detail: "A task cannot start in the past" }, { status: 422 }),
    });
    const onClose = open();

    await userEvent.type(screen.getByLabelText("What needs doing?"), "Stretch");
    await userEvent.click(screen.getByRole("button", { name: "Add task" }));

    expect(await screen.findByText("A task cannot start in the past")).toBeInTheDocument();
    expect(onClose).not.toHaveBeenCalled();
  });

  it("closes on Escape", async () => {
    const onClose = open();
    await userEvent.keyboard("{Escape}");
    expect(onClose).toHaveBeenCalled();
  });
});

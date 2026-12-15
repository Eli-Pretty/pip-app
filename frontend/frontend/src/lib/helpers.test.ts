import { describe, expect, it } from "vitest";
import { dayLabel, parseIsoDate } from "./dates";
import { buildNewTask } from "./new-task";
import { describeRecurrence, toggleDay } from "./recurrence";

describe("dates", () => {
  it("reads an ISO day as local, never shifted by timezone", () => {
    const d = parseIsoDate("2026-12-14");
    expect([d.getFullYear(), d.getMonth(), d.getDate()]).toEqual([2026, 11, 14]);
  });

  it("labels today, yesterday and older days", () => {
    expect(dayLabel("2026-12-14", "2026-12-14")).toBe("Today");
    expect(dayLabel("2026-12-13", "2026-12-14")).toBe("Yesterday");
    expect(dayLabel("2026-12-07", "2026-12-14")).toMatch(/Dec/);
  });
});

describe("describeRecurrence", () => {
  const base = { days_of_week: null, start_date: "2026-12-14" }; // a Monday

  it("describes each recurrence type", () => {
    expect(describeRecurrence({ ...base, recurrence_type: "once" })).toBe("One time");
    expect(describeRecurrence({ ...base, recurrence_type: "daily" })).toBe("Every day");
    expect(describeRecurrence({ ...base, recurrence_type: "weekly" })).toBe("Every Monday");
    expect(describeRecurrence({ ...base, recurrence_type: "monthly" })).toBe("Monthly on day 14");
  });

  it("lists chosen days Monday first, however they arrive", () => {
    expect(
      describeRecurrence({ ...base, recurrence_type: "specific_days", days_of_week: [4, 0, 2] }),
    ).toBe("Mon, Wed, Fri");
  });

  it("maps Sunday correctly (JavaScript's 0 is the API's 6)", () => {
    expect(
      describeRecurrence({ recurrence_type: "weekly", days_of_week: null, start_date: "2026-12-20" }),
    ).toBe("Every Sunday");
  });
});

describe("toggleDay", () => {
  it("adds, removes and keeps the list sorted", () => {
    expect(toggleDay([], 4)).toEqual([4]);
    expect(toggleDay([4], 0)).toEqual([0, 4]);
    expect(toggleDay([0, 4], 4)).toEqual([0]);
  });
});

describe("buildNewTask", () => {
  const today = "2026-12-14";
  const draft = { title: "Walk Pip", recurrence: "daily" as const, days: [], startDate: today };

  it("builds a valid task and trims the title", () => {
    expect(buildNewTask({ ...draft, title: "  Walk Pip  " }, today)).toEqual({
      ok: true,
      task: { title: "Walk Pip", recurrence_type: "daily", start_date: today },
    });
  });

  it("rejects an empty or whitespace title", () => {
    expect(buildNewTask({ ...draft, title: "   " }, today)).toMatchObject({ ok: false });
  });

  it("rejects a title over 200 characters", () => {
    expect(buildNewTask({ ...draft, title: "x".repeat(201) }, today)).toMatchObject({ ok: false });
  });

  it("rejects a start date in the past but allows the future", () => {
    expect(buildNewTask({ ...draft, startDate: "2026-12-13" }, today)).toMatchObject({ ok: false });
    expect(buildNewTask({ ...draft, startDate: "2026-12-20" }, today)).toMatchObject({ ok: true });
  });

  it("needs at least one day for 'some days' and sends them sorted", () => {
    const some = { ...draft, recurrence: "specific_days" as const };
    expect(buildNewTask(some, today)).toMatchObject({ ok: false });
    expect(buildNewTask({ ...some, days: [4, 1] }, today)).toMatchObject({
      ok: true,
      task: { days_of_week: [1, 4] },
    });
  });

  it("does not send days for other recurrence types", () => {
    const result = buildNewTask({ ...draft, days: [1, 2] }, today);
    expect(result.ok && "days_of_week" in result.task).toBe(false);
  });
});

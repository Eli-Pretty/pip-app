import type { NewTask, RecurrenceType } from "./types";

export interface TaskDraft {
  title: string;
  recurrence: RecurrenceType;
  /** Selected weekdays (Monday is 0); used only for "specific_days". */
  days: number[];
  /** ISO date the task starts. */
  startDate: string;
}

export type BuildResult =
  | { ok: true; task: NewTask }
  | { ok: false; error: string };

/**
 * Check the form before it goes to the server, so obvious mistakes get an
 * instant message. The server validates again; it is the real authority.
 */
export function buildNewTask(draft: TaskDraft, todayIso: string): BuildResult {
  const title = draft.title.trim();
  if (!title) return { ok: false, error: "Give the task a name." };
  if (title.length > 200) {
    return { ok: false, error: "Keep the name under 200 characters." };
  }
  if (draft.startDate < todayIso) {
    return { ok: false, error: "A task can't start in the past." };
  }
  if (draft.recurrence === "specific_days" && draft.days.length === 0) {
    return { ok: false, error: "Pick at least one day." };
  }

  const task: NewTask = {
    title,
    recurrence_type: draft.recurrence,
    start_date: draft.startDate,
  };
  if (draft.recurrence === "specific_days") {
    task.days_of_week = [...draft.days].sort((a, b) => a - b);
  }
  return { ok: true, task };
}

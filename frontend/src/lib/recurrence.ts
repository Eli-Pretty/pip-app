import type { RecurrenceType, Task } from "./types";
import { parseIsoDate } from "./dates";

/** Monday is 0, matching the API. */
export const WEEKDAYS_SHORT = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const WEEKDAYS_LONG = [
  "Monday",
  "Tuesday",
  "Wednesday",
  "Thursday",
  "Friday",
  "Saturday",
  "Sunday",
];

export const RECURRENCE_CHOICES: { value: RecurrenceType; label: string }[] = [
  { value: "once", label: "Once" },
  { value: "daily", label: "Daily" },
  { value: "weekly", label: "Weekly" },
  { value: "specific_days", label: "Some days" },
  { value: "monthly", label: "Monthly" },
];

/** JavaScript counts Sunday as 0; the API counts Monday as 0. */
function weekdayOf(iso: string): number {
  return (parseIsoDate(iso).getDay() + 6) % 7;
}

export function describeRecurrence(
  task: Pick<Task, "recurrence_type" | "days_of_week" | "start_date">,
): string {
  switch (task.recurrence_type) {
    case "once":
      return "One time";
    case "daily":
      return "Every day";
    case "weekly":
      return `Every ${WEEKDAYS_LONG[weekdayOf(task.start_date)]}`;
    case "specific_days":
      return [...(task.days_of_week ?? [])]
        .sort((a, b) => a - b)
        .map((day) => WEEKDAYS_SHORT[day])
        .join(", ");
    case "monthly":
      return `Monthly on day ${parseIsoDate(task.start_date).getDate()}`;
  }
}

/** Add the day if absent, remove it if present; always sorted Monday first. */
export function toggleDay(days: number[], day: number): number[] {
  return (days.includes(day) ? days.filter((d) => d !== day) : [...days, day]).sort(
    (a, b) => a - b,
  );
}

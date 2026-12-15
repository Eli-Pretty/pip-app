/**
 * Dates from the API are plain calendar days ("2026-12-14"), not moments in
 * time. new Date("2026-12-14") would be read as UTC midnight and can show as
 * the previous day in North America, so we build the date from its parts.
 */
export function parseIsoDate(iso: string): Date {
  const [year, month, day] = iso.split("-").map(Number);
  return new Date(year, month - 1, day);
}

/** "Today", "Yesterday", or a short date like "Mon, Dec 7". */
export function dayLabel(iso: string, todayIso: string): string {
  if (iso === todayIso) return "Today";
  const days = Math.round(
    (parseIsoDate(todayIso).getTime() - parseIsoDate(iso).getTime()) / 86_400_000,
  );
  if (days === 1) return "Yesterday";
  return new Intl.DateTimeFormat("en-CA", {
    weekday: "short",
    month: "short",
    day: "numeric",
  }).format(parseIsoDate(iso));
}

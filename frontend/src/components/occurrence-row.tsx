"use client";

import type { Occurrence } from "@/lib/types";
import { useCompleteOccurrence } from "@/lib/use-mutations";

const STATUS_NOTE = {
  missed: { text: "Missed", className: "text-red-600" },
  done_late: { text: "Done late, no points", className: "text-amber-600" },
} as const;

/**
 * One task on one day. Today's pending tasks get a button to complete them;
 * anything already settled shows how it ended.
 */
export function OccurrenceRow({ occurrence }: { occurrence: Occurrence }) {
  const complete = useCompleteOccurrence();
  const { status, title } = occurrence;
  const note = status === "missed" || status === "done_late" ? STATUS_NOTE[status] : null;

  return (
    <li className="flex items-center gap-3 py-2">
      {status === "pending" ? (
        <button
          type="button"
          onClick={() => complete.mutate(occurrence.id)}
          disabled={complete.isPending}
          aria-label={`Complete ${title}`}
          className="h-7 w-7 shrink-0 rounded-full border-2 border-emerald-500 hover:bg-emerald-50 disabled:opacity-50"
        />
      ) : (
        <span
          aria-hidden="true"
          className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-sm text-white ${
            status === "done"
              ? "bg-emerald-500"
              : status === "done_late"
                ? "bg-amber-400"
                : "bg-red-400"
          }`}
        >
          {status === "missed" ? "✕" : "✓"}
        </span>
      )}
      <div className="min-w-0 flex-1">
        <p className={`truncate ${status === "done" ? "text-neutral-400 line-through" : ""}`}>
          {title}
        </p>
        {note && <p className={`text-xs ${note.className}`}>{note.text}</p>}
        {complete.error && (
          <p role="alert" className="text-xs text-red-600">
            {complete.error.message}
          </p>
        )}
      </div>
    </li>
  );
}

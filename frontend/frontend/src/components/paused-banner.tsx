"use client";

import type { Task } from "@/lib/types";
import { useResumeTask } from "@/lib/use-mutations";

/**
 * A task that was missed three times in a row stops hurting the pet and waits
 * here until the user decides to take it up again.
 */
export function PausedBanner({ tasks }: { tasks: Task[] }) {
  const resume = useResumeTask();
  if (tasks.length === 0) return null;

  return (
    <ul className="space-y-2">
      {tasks.map((task) => (
        <li
          key={task.id}
          className="flex items-center justify-between gap-3 rounded-lg border border-amber-200 bg-amber-50 p-3"
        >
          <p className="min-w-0 text-sm text-amber-900">
            <span className="font-medium">{task.title}</span> is paused after 3
            misses in a row.
          </p>
          <button
            type="button"
            onClick={() => resume.mutate(task.id)}
            disabled={resume.isPending}
            className="shrink-0 rounded-lg bg-amber-500 px-3 py-1.5 text-sm font-semibold text-white disabled:opacity-60"
          >
            Resume
          </button>
        </li>
      ))}
      {resume.error && (
        <li role="alert" className="text-sm text-red-600">
          {resume.error.message}
        </li>
      )}
    </ul>
  );
}

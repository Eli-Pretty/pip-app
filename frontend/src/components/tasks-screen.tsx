"use client";

import { useState } from "react";
import { dayLabel } from "@/lib/dates";
import { describeRecurrence } from "@/lib/recurrence";
import type { Task } from "@/lib/types";
import { useGameState } from "@/lib/use-game-state";
import { useResumeTask, useTasks } from "@/lib/use-mutations";
import { DeleteTaskDialog } from "./delete-task-dialog";
import { OccurrenceRow } from "./occurrence-row";

export function TasksScreen() {
  const state = useGameState();
  const tasks = useTasks();
  const resume = useResumeTask();
  const [deleting, setDeleting] = useState<Task | null>(null);

  if (state.isPending || tasks.isPending) {
    return <p className="text-neutral-500">Loading your tasks...</p>;
  }
  if (state.error || tasks.error) {
    const message = (state.error ?? tasks.error)?.message ?? "Something went wrong.";
    return (
      <p role="alert" className="rounded-lg border border-red-200 bg-red-50 p-4 text-red-700">
        {message}
      </p>
    );
  }

  const { occurrences, today } = state.data;
  const dueToday = occurrences.filter((o) => o.due_date === today);
  const earlier = occurrences.filter((o) => o.due_date !== today);
  const pendingTodayByTask = new Map(
    dueToday.filter((o) => o.status === "pending").map((o) => [o.task_id, o.id]),
  );

  // Group earlier days under their date, newest first (the API sorts them so).
  const byDay = new Map<string, typeof earlier>();
  for (const occurrence of earlier) {
    byDay.set(occurrence.due_date, [...(byDay.get(occurrence.due_date) ?? []), occurrence]);
  }

  return (
    <div className="space-y-8">
      <section aria-labelledby="today-heading">
        <h2 id="today-heading" className="mb-1 text-lg font-semibold">
          Today
        </h2>
        {dueToday.length === 0 ? (
          <p className="py-2 text-sm text-neutral-500">Nothing due today.</p>
        ) : (
          <ul className="divide-y divide-neutral-200">
            {dueToday.map((o) => (
              <OccurrenceRow key={o.id} occurrence={o} />
            ))}
          </ul>
        )}
      </section>

      <section aria-labelledby="all-heading">
        <h2 id="all-heading" className="mb-1 text-lg font-semibold">
          All tasks
        </h2>
        {tasks.data.length === 0 ? (
          <p className="py-2 text-sm text-neutral-500">
            No tasks yet. Tap + to add one.
          </p>
        ) : (
          <ul className="divide-y divide-neutral-200">
            {tasks.data.map((task) => (
              <li key={task.id} className="flex items-center gap-3 py-3">
                <div className="min-w-0 flex-1">
                  <p className="truncate font-medium">{task.title}</p>
                  <p className="text-xs text-neutral-500">
                    {describeRecurrence(task)}
                    {task.status === "paused" && " · paused"}
                    {task.status === "active" && task.missed_streak > 0 &&
                      ` · ${task.missed_streak} missed in a row`}
                  </p>
                </div>
                {task.status === "paused" && (
                  <button
                    type="button"
                    onClick={() => resume.mutate(task.id)}
                    disabled={resume.isPending}
                    className="rounded-lg bg-amber-500 px-3 py-1 text-sm font-semibold text-white disabled:opacity-60"
                  >
                    Resume
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => setDeleting(task)}
                  aria-label={`Delete ${task.title}`}
                  className="rounded-lg px-2 py-1 text-sm text-neutral-500 hover:bg-red-50 hover:text-red-600"
                >
                  Delete
                </button>
              </li>
            ))}
          </ul>
        )}
        {resume.error && (
          <p role="alert" className="mt-2 text-sm text-red-600">
            {resume.error.message}
          </p>
        )}
      </section>

      {byDay.size > 0 && (
        <section aria-labelledby="recent-heading">
          <h2 id="recent-heading" className="mb-1 text-lg font-semibold">
            Recent days
          </h2>
          {[...byDay.entries()].map(([day, items]) => (
            <div key={day} className="mb-3">
              <h3 className="mt-2 text-xs font-medium uppercase tracking-wide text-neutral-500">
                {dayLabel(day, today)}
              </h3>
              <ul className="divide-y divide-neutral-200">
                {items.map((o) => (
                  <OccurrenceRow key={o.id} occurrence={o} />
                ))}
              </ul>
            </div>
          ))}
        </section>
      )}

      <DeleteTaskDialog
        task={deleting}
        todayOccurrenceId={deleting ? pendingTodayByTask.get(deleting.id) : undefined}
        onClose={() => setDeleting(null)}
      />
    </div>
  );
}

"use client";

import type { Task } from "@/lib/types";
import { useDeleteTask } from "@/lib/use-mutations";
import { Sheet } from "./sheet";

interface Props {
  /** The task to delete, or null when the dialog is closed. */
  task: Task | null;
  /** Today's pending occurrence of this task, if there is one. */
  todayOccurrenceId: number | undefined;
  onClose: () => void;
}

export function DeleteTaskDialog({ task, todayOccurrenceId, onClose }: Props) {
  const remove = useDeleteTask();

  if (!task) return null;

  const run = (scope: "this" | "following", occurrenceId?: number) =>
    remove.mutate(
      { taskId: task.id, scope, occurrenceId },
      { onSuccess: onClose },
    );

  return (
    <Sheet open onClose={onClose} title={`Delete "${task.title}"?`}>
      <p className="mb-4 text-sm text-neutral-600">
        Health already lost to missed days is not given back.
      </p>
      <div className="space-y-2">
        {todayOccurrenceId !== undefined && (
          <button
            type="button"
            disabled={remove.isPending}
            onClick={() => run("this", todayOccurrenceId)}
            className="w-full rounded-lg border border-neutral-300 py-2.5 font-medium hover:bg-neutral-50 disabled:opacity-60"
          >
            Just today&apos;s one
          </button>
        )}
        <button
          type="button"
          disabled={remove.isPending}
          onClick={() => run("following")}
          className="w-full rounded-lg bg-red-600 py-2.5 font-semibold text-white hover:bg-red-700 disabled:opacity-60"
        >
          {todayOccurrenceId !== undefined
            ? "This and all following"
            : "Delete the task"}
        </button>
      </div>
      {remove.error && (
        <p role="alert" className="mt-3 text-sm text-red-600">
          {remove.error.message}
        </p>
      )}
    </Sheet>
  );
}

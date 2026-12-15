"use client";

import { useState, type FormEvent } from "react";
import { buildNewTask } from "@/lib/new-task";
import { RECURRENCE_CHOICES, WEEKDAYS_SHORT, toggleDay } from "@/lib/recurrence";
import type { RecurrenceType } from "@/lib/types";
import { useCreateTask } from "@/lib/use-mutations";
import { Sheet } from "./sheet";

interface Props {
  open: boolean;
  onClose: () => void;
  /** The server's "today", so the date field matches the game's calendar. */
  today: string;
}

export function AddTaskDialog({ open, onClose, today }: Props) {
  return (
    <Sheet open={open} onClose={onClose} title="New task">
      {/* Mounted only while open, so the form starts fresh every time. */}
      <AddTaskForm today={today} onDone={onClose} />
    </Sheet>
  );
}

function AddTaskForm({ today, onDone }: { today: string; onDone: () => void }) {
  const [title, setTitle] = useState("");
  const [recurrence, setRecurrence] = useState<RecurrenceType>("once");
  const [days, setDays] = useState<number[]>([]);
  const [startDate, setStartDate] = useState(today);
  const [formError, setFormError] = useState<string | null>(null);
  const create = useCreateTask();

  function submit(event: FormEvent) {
    event.preventDefault();
    const result = buildNewTask({ title, recurrence, days, startDate }, today);
    if (!result.ok) {
      setFormError(result.error);
      return;
    }
    setFormError(null);
    create.mutate(result.task, { onSuccess: onDone });
  }

  const error = formError ?? create.error?.message ?? null;

  return (
    <form onSubmit={submit} className="space-y-4">
      <div>
        <label htmlFor="task-title" className="mb-1 block text-sm font-medium">
          What needs doing?
        </label>
        <input
          id="task-title"
          autoFocus
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          maxLength={200}
          placeholder="Walk Pip"
          className="w-full rounded-lg border border-neutral-300 px-3 py-2 text-base focus:border-emerald-500 focus:outline-none focus:ring-2 focus:ring-emerald-200"
        />
      </div>

      <fieldset>
        <legend className="mb-1 text-sm font-medium">How often?</legend>
        <div className="flex flex-wrap gap-2">
          {RECURRENCE_CHOICES.map((choice) => (
            <label key={choice.value} className="cursor-pointer">
              <input
                type="radio"
                name="recurrence"
                value={choice.value}
                checked={recurrence === choice.value}
                onChange={() => setRecurrence(choice.value)}
                className="peer sr-only"
              />
              <span className="inline-block rounded-full border border-neutral-300 px-3 py-1.5 text-sm peer-checked:border-emerald-600 peer-checked:bg-emerald-600 peer-checked:text-white peer-focus-visible:ring-2 peer-focus-visible:ring-emerald-300">
                {choice.label}
              </span>
            </label>
          ))}
        </div>
      </fieldset>

      {recurrence === "specific_days" && (
        <fieldset>
          <legend className="mb-1 text-sm font-medium">Which days?</legend>
          <div className="flex gap-1.5">
            {WEEKDAYS_SHORT.map((name, index) => (
              <label key={name} className="flex-1 cursor-pointer">
                <input
                  type="checkbox"
                  checked={days.includes(index)}
                  onChange={() => setDays((current) => toggleDay(current, index))}
                  className="peer sr-only"
                />
                <span className="block rounded-lg border border-neutral-300 py-1.5 text-center text-sm peer-checked:border-emerald-600 peer-checked:bg-emerald-600 peer-checked:text-white peer-focus-visible:ring-2 peer-focus-visible:ring-emerald-300">
                  {name}
                </span>
              </label>
            ))}
          </div>
        </fieldset>
      )}

      <div>
        <label htmlFor="task-start" className="mb-1 block text-sm font-medium">
          {recurrence === "once" ? "On" : "Starts"}
        </label>
        <input
          id="task-start"
          type="date"
          min={today}
          value={startDate}
          onChange={(e) => setStartDate(e.target.value)}
          className="rounded-lg border border-neutral-300 px-3 py-2 text-base"
        />
      </div>

      {error && (
        <p role="alert" className="text-sm text-red-600">
          {error}
        </p>
      )}

      <button
        type="submit"
        disabled={create.isPending}
        className="w-full rounded-lg bg-emerald-600 py-2.5 font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
      >
        {create.isPending ? "Adding..." : "Add task"}
      </button>
    </form>
  );
}

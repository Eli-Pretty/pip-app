"use client";

import Link from "next/link";
import { useState } from "react";
import { ApiError } from "@/lib/api";
import { moodFor, type Mood } from "@/lib/mood";
import { useGameState } from "@/lib/use-game-state";
import { CorgiScene } from "./corgi-scene";
import { HealthBar } from "./health-bar";
import { OccurrenceRow } from "./occurrence-row";
import { PausedBanner } from "./paused-banner";
import { ShopDialog } from "./shop-dialog";

const SNIPPET_SIZE = 4;

const MOOD_TEXT: Record<Mood, string> = {
  happy: "happy",
  okay: "doing okay",
  peril: "in peril",
  faint: "too tired to move",
};

export function HomeScreen() {
  const { data, error, isPending, refetch } = useGameState();
  const [shopOpen, setShopOpen] = useState(false);

  if (isPending && !error) {
    return <p className="text-neutral-500">Waking up the pet...</p>;
  }

  if (error) {
    const unauthorized = error instanceof ApiError && error.status === 401;
    return (
      <div role="alert" className="rounded-lg border border-red-200 bg-red-50 p-4">
        <p className="font-medium text-red-800">
          {unauthorized
            ? "The API did not accept your sign-in."
            : "Could not reach the API."}
        </p>
        <p className="mt-1 text-sm text-red-700">{error.message}</p>
        <button
          onClick={() => refetch()}
          className="mt-3 rounded bg-red-600 px-3 py-1.5 text-sm font-medium text-white"
        >
          Try again
        </button>
      </div>
    );
  }

  const { pet } = data;
  const mood = moodFor(pet);
  const today = data.occurrences.filter((o) => o.due_date === data.today);
  // Unfinished tasks first, so the next thing to do is always at the top.
  const ordered = [...today].sort(
    (a, b) => Number(a.status !== "pending") - Number(b.status !== "pending"),
  );
  const shown = ordered.slice(0, SNIPPET_SIZE);

  return (
    <div className="space-y-5">
      <CorgiScene
        mood={mood}
        upgrades={pet.upgrades}
        label={`${pet.name} the corgi is ${MOOD_TEXT[mood]}`}
      />

      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-semibold">{pet.name}</h2>
        <button
          type="button"
          onClick={() => setShopOpen(true)}
          className="rounded-full bg-amber-100 px-3 py-1 text-sm font-medium text-amber-800 hover:bg-amber-200"
        >
          ★ {pet.surplus_points} surplus
        </button>
      </div>

      <HealthBar pet={pet} />

      <PausedBanner tasks={data.paused_tasks} />

      <section aria-labelledby="today-heading">
        <div className="mb-1 flex items-baseline justify-between">
          <h3 id="today-heading" className="font-semibold">
            Today
          </h3>
          <Link href="/tasks" className="text-sm text-emerald-700 hover:underline">
            {ordered.length > shown.length
              ? `See all ${ordered.length}`
              : "All tasks"}
          </Link>
        </div>
        {shown.length === 0 ? (
          <p className="py-4 text-sm text-neutral-500">
            Nothing due today. Tap + to add a task.
          </p>
        ) : (
          <ul className="divide-y divide-neutral-200">
            {shown.map((occurrence) => (
              <OccurrenceRow key={occurrence.id} occurrence={occurrence} />
            ))}
          </ul>
        )}
        <p className="mt-2 text-xs text-neutral-500">
          {data.rewarded_completions_remaining} bonus-point completions left
          today.
        </p>
      </section>

      <ShopDialog open={shopOpen} onClose={() => setShopOpen(false)} pet={pet} />
    </div>
  );
}

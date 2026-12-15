import type { Pet } from "@/lib/types";

export function HealthBar({ pet }: { pet: Pet }) {
  const percent = Math.round((pet.health / pet.max_health) * 100);

  return (
    <div>
      <div className="mb-1 flex items-baseline justify-between text-sm">
        <span className="font-medium">Health</span>
        <span className="tabular-nums text-neutral-600">
          {pet.health} / {pet.max_health}
        </span>
      </div>
      <div
        role="progressbar"
        aria-label={`${pet.name}'s health`}
        aria-valuemin={0}
        aria-valuemax={pet.max_health}
        aria-valuenow={pet.health}
        className="h-3 overflow-hidden rounded-full bg-neutral-200"
      >
        <div
          className={`h-full rounded-full transition-all ${
            pet.in_peril ? "bg-red-500" : "bg-emerald-500"
          }`}
          style={{ width: `${percent}%` }}
        />
      </div>
      {pet.in_peril && (
        <p className="mt-2 text-sm text-red-600">
          {pet.name} is in peril. Completing a task heals extra right now.
        </p>
      )}
    </div>
  );
}

"use client";

import { UPGRADES, UPGRADE_COST } from "@/lib/upgrades";
import type { Pet } from "@/lib/types";
import { usePurchaseUpgrade } from "@/lib/use-mutations";
import { Sheet } from "./sheet";

interface Props {
  open: boolean;
  onClose: () => void;
  pet: Pet;
}

export function ShopDialog({ open, onClose, pet }: Props) {
  const purchase = usePurchaseUpgrade();

  return (
    <Sheet open={open} onClose={onClose} title={`Spoil ${pet.name}`}>
      <p className="mb-4 text-sm text-neutral-600">
        You have <strong className="tabular-nums">{pet.surplus_points}</strong>{" "}
        surplus points. Each upgrade costs {UPGRADE_COST} and is a one-time buy.
      </p>
      <ul className="space-y-3">
        {UPGRADES.map((upgrade) => {
          const owned = pet.upgrades.includes(upgrade.key);
          const affordable = pet.surplus_points >= UPGRADE_COST;
          return (
            <li
              key={upgrade.key}
              className="flex items-center justify-between gap-3 rounded-lg border border-neutral-200 p-3"
            >
              <div>
                <p className="font-medium">{upgrade.name}</p>
                <p className="text-sm text-neutral-500">{upgrade.blurb}</p>
              </div>
              {owned ? (
                <span className="text-sm font-medium text-emerald-700">Owned</span>
              ) : (
                <button
                  type="button"
                  disabled={!affordable || purchase.isPending}
                  onClick={() => purchase.mutate(upgrade.key)}
                  aria-label={`Buy ${upgrade.name} for ${UPGRADE_COST} points`}
                  className="shrink-0 rounded-lg bg-amber-500 px-3 py-1.5 text-sm font-semibold text-white disabled:bg-neutral-300"
                >
                  {UPGRADE_COST} pts
                </button>
              )}
            </li>
          );
        })}
      </ul>
      {purchase.error && (
        <p role="alert" className="mt-3 text-sm text-red-600">
          {purchase.error.message}
        </p>
      )}
    </Sheet>
  );
}

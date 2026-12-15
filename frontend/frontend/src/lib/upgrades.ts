import type { UpgradeKey } from "./types";

/**
 * The upgrade shop. The keys and the price mirror backend/app/game_rules.py
 * (UPGRADE_KEYS and UPGRADE_COST). The server is the authority: it rejects a
 * purchase that is unaffordable or already owned. Later the API can serve this
 * catalog so the two cannot drift.
 */
export const UPGRADE_COST = 30;

export const UPGRADES: { key: UpgradeKey; name: string; blurb: string }[] = [
  { key: "large_field", name: "Bigger field", blurb: "Room to roam, with a tree and flowers." },
  { key: "chew_toy", name: "Red ball", blurb: "Something to play with." },
  { key: "bone_treat", name: "Bone treat", blurb: "A bowl of treats for a good dog." },
];

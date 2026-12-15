import type { Pet } from "./types";

export type Mood = "happy" | "okay" | "peril" | "faint";

/**
 * How the pet looks, from its health.
 *
 * "In peril" comes straight from the server (health at or below the level
 * where heals are buffed), so the art and the game rules can never disagree.
 * At zero the pet stays alive but is too tired to open its eyes.
 */
export function moodFor(pet: Pick<Pet, "health" | "max_health" | "in_peril">): Mood {
  if (pet.health <= 0) return "faint";
  if (pet.in_peril) return "peril";
  return pet.health >= pet.max_health * 0.6 ? "happy" : "okay";
}

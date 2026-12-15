/**
 * Shapes returned by the Pip API.
 *
 * These mirror backend/app/schemas.py by hand. Dates are ISO strings
 * ("2026-12-13"), exactly as FastAPI serialises them. If the backend contract
 * changes, this file is the one place to update. (Later we can generate it
 * from the API's OpenAPI document so it cannot drift.)
 */

export type OccurrenceStatus = "pending" | "done" | "missed" | "done_late";
export type TaskStatus = "active" | "paused";
export type RecurrenceType =
  | "once"
  | "daily"
  | "weekly"
  | "specific_days"
  | "monthly";

export interface Pet {
  name: string;
  species: string;
  health: number;
  max_health: number;
  in_peril: boolean;
  surplus_points: number;
  upgrades: string[];
}

export interface Occurrence {
  id: number;
  task_id: number;
  title: string;
  due_date: string;
  status: OccurrenceStatus;
}

export interface Task {
  id: number;
  title: string;
  recurrence_type: RecurrenceType;
  days_of_week: number[] | null;
  start_date: string;
  end_date: string | null;
  status: TaskStatus;
  missed_streak: number;
}

/** What every state-changing call returns: the whole picture, freshly computed. */
export interface GameState {
  today: string;
  pet: Pet;
  completions_today: number;
  rewarded_completions_remaining: number;
  occurrences: Occurrence[];
  paused_tasks: Task[];
}

export interface NewTask {
  title: string;
  recurrence_type: RecurrenceType;
  /** Only for "specific_days". Monday is 0, Sunday is 6. */
  days_of_week?: number[];
  /** Defaults to today on the server. Tasks cannot start in the past. */
  start_date?: string;
  end_date?: string;
}

export type DeleteScope = "this" | "following";

/** Keys of the upgrade catalog (see backend/app/game_rules.py). */
export type UpgradeKey = "large_field" | "chew_toy" | "bone_treat";

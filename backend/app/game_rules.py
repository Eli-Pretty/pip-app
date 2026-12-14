"""Pure game rules for the task pet.

Nothing in this file touches a database, the web framework or the clock.
Every function takes plain numbers in and returns plain values out, so each
rule can be tested in isolation. The API layer will call these functions
and handle saving the results.
"""

# --- Rule constants: change a number here and every rule follows. ---
MAX_HEALTH = 250
MISS_DAMAGE = 25
MAX_MISS = 3

HEAL = 25
BUFF_HEAL = 38  # stronger heal when the pet is struggling
BUFF_THRESHOLD = 50  # buff applies at this health or below

MAX_SURPLUS_PER_COMPLETION = 5
MAX_REWARDED_PER_DAY = 7  # only the first 7 completions a day earn surplus
UPGRADE_COST = 30
# The MVP catalog. Every upgrade costs UPGRADE_COST and is bought once.
UPGRADE_KEYS = ("large_field", "chew_toy", "bone_treat")


class InsufficientSurplusError(ValueError):
    """Raised when the user tries to buy an upgrade they cannot afford."""


def apply_miss(health, streak, paused):
    if paused:
        return health, streak, paused

    new_health = max(0, health - MISS_DAMAGE)
    new_streak = streak + 1
    if new_streak >= MAX_MISS:
        paused = True
    return new_health, new_streak, paused


def apply_completion(health, surplus, completions_today):
    """Apply an on-time completion to the pet.

    Returns (new_health, new_surplus).

    - Heals 25, or 38 when health is at or below the buff threshold.
    - Health is capped at MAX_HEALTH.
    - Healing beyond the cap (the overflow) becomes surplus, but only for
      the first MAX_REWARDED_PER_DAY completions of the day, and at most
      MAX_SURPLUS_PER_COMPLETION points each time.
    - Healing itself is never limited, so a struggling pet can always recover.
    """
    heal = BUFF_HEAL if health <= BUFF_THRESHOLD else HEAL
    uncapped_health = health + heal
    new_health = min(MAX_HEALTH, uncapped_health)

    overflow = uncapped_health - new_health
    new_surplus = surplus
    if completions_today < MAX_REWARDED_PER_DAY:
        new_surplus += min(overflow, MAX_SURPLUS_PER_COMPLETION)

    return new_health, new_surplus


def apply_task_completion(streak, paused):
    """Update a task after an on-time completion.

    Completing resets the missed streak but does NOT unpause the task.
    Only resume_task does that, because pausing asks the user to decide.
    Returns (new_streak, paused).
    """
    return 0, paused


def resume_task(streak, paused):
    """The user chose to resume a paused task: clear the streak and unpause."""
    return 0, False


def purchase_upgrade(surplus, cost=UPGRADE_COST):
    """Spend surplus points on an upgrade. Returns the remaining surplus.

    Raises InsufficientSurplusError if the balance is too low, so the
    caller can never create a negative balance.
    """
    if surplus < cost:
        raise InsufficientSurplusError(f"Need {cost} surplus points, have {surplus}")
    return surplus - cost

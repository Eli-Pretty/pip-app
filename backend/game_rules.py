MISS_DAMAGE = 25
MAX_MISS = 3

def apply_miss(health, streak, paused):
    if paused:
        return health, streak, paused

    new_health = max(0, health - MISS_DAMAGE)
    new_streak = streak + 1
    if new_streak >= MAX_MISS:
        paused = True
    return new_health, new_streak, paused

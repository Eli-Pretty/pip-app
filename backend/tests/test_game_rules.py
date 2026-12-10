from game_rules import apply_miss

def test_miss_reduces_health_by_25():
    health, streak, paused = apply_miss(250, 0, False)
    assert health == 225
    assert streak == 1
    assert paused is False

def test_low_health_miss():
    health, streak, paused = apply_miss(10, 0, False)
    assert health == 0
    assert streak == 1
    assert paused is False

def test_streak_pause():
    health, streak, paused = apply_miss(250, 3, True)
    assert health == 250
    assert streak == 3
    assert paused is True

def test_streak_pausing_when_threshold():
    health, streak, paused = apply_miss(250, 2, False)
    assert health == 225
    assert streak == 3
    assert paused is True
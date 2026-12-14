import pytest

from app.game_rules import (
    InsufficientSurplusError,
    apply_completion,
    apply_miss,
    apply_task_completion,
    purchase_upgrade,
    resume_task,
)

# --- apply_miss (your original tests, unchanged) ---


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


# --- apply_completion: (health, surplus, completions_today) -> (health, surplus) ---


@pytest.mark.parametrize(
    "start, expected",
    [
        ((250, 0, 0), (250, 5)),  # full health: overflow 25, capped at 5
        ((250, 25, 0), (250, 30)),  # surplus accumulates
        ((240, 0, 0), (250, 5)),  # overflow 15, capped at 5
        ((230, 0, 0), (250, 5)),  # overflow 5
        ((225, 0, 0), (250, 0)),  # exactly full: no overflow
        ((75, 0, 0), (100, 0)),  # normal heal
        ((50, 0, 0), (88, 0)),  # buffed heal at the threshold
        ((10, 0, 0), (48, 0)),  # buffed heal
        ((250, 0, 7), (250, 0)),  # daily cap reached: no surplus
        ((200, 0, 7), (225, 0)),  # daily cap reached: still heals
        ((250, 0, 6), (250, 5)),  # 7th completion still counts
    ],
)
def test_apply_completion(start, expected):
    assert apply_completion(*start) == expected


# --- task-level rules ---


def test_completion_resets_streak_but_keeps_pause():
    assert apply_task_completion(2, False) == (0, False)
    assert apply_task_completion(3, True) == (0, True)


def test_resume_resets_streak_and_unpauses():
    assert resume_task(3, True) == (0, False)


# --- purchase_upgrade ---


def test_purchase_spends_surplus():
    assert purchase_upgrade(30) == 0
    assert purchase_upgrade(45) == 15


def test_purchase_fails_when_too_poor():
    with pytest.raises(InsufficientSurplusError):
        purchase_upgrade(29)

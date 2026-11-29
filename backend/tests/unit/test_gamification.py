import pytest

from app.domain.gamification import RANK_TITLES, XP_PER_LEVEL, chapter_rank, player_level, xp_for_answer


def test_xp_rewards_effort_and_completion():
    assert xp_for_answer(True) > xp_for_answer(False) > 0
    assert xp_for_answer(True, newly_completed=1) == xp_for_answer(True) + 50


def test_player_level():
    assert player_level(0).level == 1
    lvl = player_level(XP_PER_LEVEL + 30)
    assert (lvl.level, lvl.xp_in_level, lvl.xp_to_next) == (2, 30, XP_PER_LEVEL - 30)


def test_chapter_rank_spans_ten_stages():
    assert chapter_rank(0).title == RANK_TITLES[0]
    assert chapter_rank(1.0).level == 10
    r = chapter_rank(0.55)
    assert r.level == 6 and 0 <= r.progress < 1


from datetime import date, datetime, timedelta

from app.domain.gamification import (
    Stats,
    active_minutes,
    badge_progress,
    compute_streak,
    earned_badges,
    limits_status,
    unlocked_avatars,
)

TODAY = date(2026, 11, 29)


def test_streak_counts_consecutive_days_ending_today_or_yesterday():
    days = {TODAY - timedelta(days=i) for i in range(4)}
    assert compute_streak(days, TODAY) == 4
    assert compute_streak(days - {TODAY}, TODAY) == 3  # ainda não estudou hoje: a sequência segue viva
    assert compute_streak({TODAY - timedelta(days=2)}, TODAY) == 0
    assert compute_streak(set(), TODAY) == 0


def test_badges_and_avatars():
    stats = Stats(answers=12, nodes_completed=6, reviews_completed=1, games_finished=0, streak=3, level=2,
                  placement_done=True)
    earned = earned_badges(stats)
    assert {"primeiro_passo", "trilha_montada", "detetive", "cinco_nos", "sequencia_3"} <= earned
    assert "jogador" not in earned and "dez_nos" not in earned
    progress = {b["id"]: b for b in badge_progress(stats)}
    assert progress["dez_nos"]["value"] == 6 and progress["dez_nos"]["goal"] == 10
    avatars = unlocked_avatars(earned)
    assert "🌱" in avatars and "🦉" in avatars and "🐢" not in avatars


def test_active_minutes_caps_long_gaps():
    t0 = datetime(2026, 11, 29, 15, 0)
    times = [t0, t0 + timedelta(minutes=2), t0 + timedelta(minutes=4), t0 + timedelta(hours=2)]
    assert active_minutes(times) == pytest.approx(1 + 2 + 2 + 5)
    assert active_minutes([]) == 0


def test_limits_are_off_by_default_and_work_when_set():
    off = limits_status(0, 0, 500, 500)
    assert not off.enabled and not off.cap_reached and not off.break_due
    on = limits_status(60, 20, 61, 25)
    assert on.enabled and on.cap_reached and on.break_due
    assert not limits_status(60, 20, 30, 5).cap_reached

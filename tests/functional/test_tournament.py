"""Epitech Step 2 ('outsmart local bots') tournament tests against baseline opponents."""

from __future__ import annotations

import pytest

from harness import play_match


@pytest.mark.parametrize("bot_starts", [True, False], ids=["black", "white"])
@pytest.mark.parametrize("seed", [1, 2])
def test_beats_random_bot(bot_starts: bool, seed: int) -> None:
    winner, total_moves, max_bot_ms = play_match(
        opponent_kind="random",
        bot_starts=bot_starts,
        seed=seed,
        timeout_turn_ms=150,
    )
    assert winner == 1, f"Expected bot victory vs random (seed={seed}, start={bot_starts})"
    assert total_moves <= 40
    assert max_bot_ms < 5000.0


@pytest.mark.parametrize("bot_starts", [True, False], ids=["black", "white"])
def test_beats_greedy_pattern_bot(bot_starts: bool) -> None:
    winner, total_moves, max_bot_ms = play_match(
        opponent_kind="greedy",
        bot_starts=bot_starts,
        seed=7,
        timeout_turn_ms=250,
    )
    assert winner == 1, f"Expected bot victory vs greedy bot (start={bot_starts})"
    assert total_moves < 150
    assert max_bot_ms < 5000.0

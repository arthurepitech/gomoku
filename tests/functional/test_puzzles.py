"""Epitech Step 1 ('play to win') tactical puzzle suite run against the real binary."""

from __future__ import annotations

import json
from typing import Any

import pytest

from harness import ROOT, PiskvorkClient


def load_puzzles() -> list[dict[str, Any]]:
    path = ROOT / "tests" / "puzzles" / "tactics.json"
    data: list[dict[str, Any]] = json.loads(path.read_text(encoding="utf-8"))
    return data


@pytest.mark.parametrize("puzzle", load_puzzles(), ids=lambda p: str(p["id"]))
def test_tactical_puzzle(puzzle: dict[str, Any]) -> None:
    with PiskvorkClient() as client:
        client.send_cmd(f"START {puzzle['boardSize']}")
        assert client.read_line()[0] == "OK"
        client.send_cmd("INFO timeout_turn 1500")
        client.send_cmd("BOARD")
        for stone in puzzle["stones"]:
            client.send_cmd(f"{stone['x']},{stone['y']},{stone['player']}")
        client.send_cmd("DONE")

        reply, elapsed = client.read_line()
        move = client.parse_move(reply, elapsed)
        expected = {(int(s["x"]), int(s["y"])) for s in puzzle["solutions"]}
        assert (move.x, move.y) in expected, (
            f"Puzzle {puzzle['id']}: expected one of {expected}, got {(move.x, move.y)}"
        )
        assert move.elapsed_ms < 5000.0

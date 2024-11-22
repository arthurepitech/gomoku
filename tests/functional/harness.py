"""Subprocess Piskvork client and baseline opponent bots for functional and tournament tests."""

from __future__ import annotations

import os
import random
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIRECTIONS: tuple[tuple[int, int], ...] = ((1, 0), (0, 1), (1, 1), (1, -1))


def binary_path() -> Path:
    override = os.environ.get("GOMOKU_BIN")
    if override:
        return Path(override)
    return ROOT / "pbrain-gomoku-ai"


@dataclass(frozen=True)
class MoveReply:
    x: int
    y: int
    elapsed_ms: float


class PiskvorkClient:
    """Interactive Piskvork / Gomoku Cup protocol driver over stdin/stdout pipes."""

    def __init__(self, path: Path | None = None) -> None:
        exe = path or binary_path()
        self._proc = subprocess.Popen(
            [str(exe)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )

    def send_raw(self, line: str) -> None:
        assert self._proc.stdin is not None
        self._proc.stdin.write(line)
        self._proc.stdin.flush()

    def send_cmd(self, cmd: str, crlf: bool = False) -> None:
        eol = "\r\n" if crlf else "\n"
        self.send_raw(f"{cmd}{eol}")

    def read_line(self, timeout_s: float = 5.0) -> tuple[str, float]:
        assert self._proc.stdout is not None
        start = time.perf_counter()
        line = self._proc.stdout.readline()
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        if not line:
            stderr = self._proc.stderr.read() if self._proc.stderr else ""
            raise RuntimeError(f"Bot exited unexpectedly (stderr={stderr!r})")
        if elapsed_ms > timeout_s * 1000.0:
            raise TimeoutError(f"Bot exceeded {timeout_s}s limit ({elapsed_ms:.1f} ms)")
        return line.strip(), elapsed_ms

    def parse_move(self, reply: str, elapsed_ms: float) -> MoveReply:
        parts = reply.split(",")
        if len(parts) != 2:
            raise AssertionError(f"Expected 'x,y' move, got {reply!r}")
        return MoveReply(int(parts[0]), int(parts[1]), elapsed_ms)

    def close(self) -> int:
        try:
            if self._proc.poll() is None and self._proc.stdin is not None:
                self._proc.stdin.write("END\n")
                self._proc.stdin.flush()
                self._proc.stdin.close()
        except BrokenPipeError:
            pass
        return self._proc.wait(timeout=5.0)

    def __enter__(self) -> PiskvorkClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


class RefBoard:
    """Minimal 20x20 Gomoku referee board."""

    def __init__(self, size: int = 20) -> None:
        self.size = size
        self.grid: list[list[int]] = [[0] * size for _ in range(size)]
        self.moves = 0

    def in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.size and 0 <= y < self.size

    def is_empty(self, x: int, y: int) -> bool:
        return self.in_bounds(x, y) and self.grid[y][x] == 0

    def place(self, x: int, y: int, player: int) -> bool:
        if not self.is_empty(x, y):
            return False
        self.grid[y][x] = player
        self.moves += 1
        return True

    def check_win(self, x: int, y: int, player: int) -> bool:
        for dx, dy in DIRECTIONS:
            count = 1
            for sign in (1, -1):
                for step in range(1, 5):
                    nx, ny = x + dx * step * sign, y + dy * step * sign
                    if not self.in_bounds(nx, ny) or self.grid[ny][nx] != player:
                        break
                    count += 1
            if count >= 5:
                return True
        return False

    def candidates(self) -> list[tuple[int, int]]:
        if self.moves == 0:
            return [(self.size // 2, self.size // 2)]
        found: set[tuple[int, int]] = set()
        for y in range(self.size):
            for x in range(self.size):
                if self.grid[y][x] != 0:
                    for dy in range(-2, 3):
                        for dx in range(-2, 3):
                            nx, ny = x + dx, y + dy
                            if self.is_empty(nx, ny):
                                found.add((nx, ny))
        return sorted(found)


def _line_score(board: RefBoard, x: int, y: int, player: int) -> int:
    total = 0
    for dx, dy in DIRECTIONS:
        run = 1
        open_ends = 0
        for sign in (1, -1):
            step = 1
            while step < 5:
                nx, ny = x + dx * step * sign, y + dy * step * sign
                if not board.in_bounds(nx, ny) or board.grid[ny][nx] != player:
                    if board.in_bounds(nx, ny) and board.grid[ny][nx] == 0:
                        open_ends += 1
                    break
                run += 1
                step += 1
        if run >= 5:
            total += 1_000_000
        elif run == 4:
            total += 100_000 if open_ends == 2 else (15_000 if open_ends == 1 else 0)
        elif run == 3:
            total += 8_000 if open_ends == 2 else (1_000 if open_ends == 1 else 0)
        elif run == 2:
            total += 400 if open_ends == 2 else (80 if open_ends == 1 else 0)
    return total


def pick_random_move(board: RefBoard, rng: random.Random) -> tuple[int, int]:
    return rng.choice(board.candidates())


def pick_greedy_move(board: RefBoard, player: int) -> tuple[int, int]:
    opp = 3 - player
    best_move = board.candidates()[0]
    best_score = -1
    center = board.size // 2
    for x, y in board.candidates():
        atk = _line_score(board, x, y, player)
        dfn = _line_score(board, x, y, opp)
        bias = max(0, board.size - abs(x - center) - abs(y - center))
        score = atk * 11 + dfn * 10 + bias
        if score > best_score:
            best_score = score
            best_move = (x, y)
    return best_move


def play_match(
    opponent_kind: str,
    bot_starts: bool,
    seed: int = 42,
    timeout_turn_ms: int = 200,
) -> tuple[int, int, float]:
    """Play a complete 20x20 game. Returns (winner: 1=bot 2=opp 0=draw, total_moves, max_bot_ms)."""
    rng = random.Random(seed)
    board = RefBoard(20)
    max_bot_ms = 0.0

    with PiskvorkClient() as client:
        client.send_cmd("START 20")
        ok, _ = client.read_line()
        assert ok == "OK"
        client.send_cmd(f"INFO timeout_turn {timeout_turn_ms}")

        if bot_starts:
            client.send_cmd("BEGIN")
            reply, elapsed = client.read_line()
            move = client.parse_move(reply, elapsed)
            max_bot_ms = max(max_bot_ms, move.elapsed_ms)
            assert board.place(move.x, move.y, 1), f"Bot played illegal move {move}"
            if board.check_win(move.x, move.y, 1):
                return 1, board.moves, max_bot_ms

        while board.moves < 20 * 20:
            if opponent_kind == "random":
                ox, oy = pick_random_move(board, rng)
            else:
                ox, oy = pick_greedy_move(board, 2)
            assert board.place(ox, oy, 2)
            if board.check_win(ox, oy, 2):
                return 2, board.moves, max_bot_ms
            if board.moves >= 20 * 20:
                break

            client.send_cmd(f"TURN {ox},{oy}")
            reply, elapsed = client.read_line()
            move = client.parse_move(reply, elapsed)
            max_bot_ms = max(max_bot_ms, move.elapsed_ms)
            assert board.place(move.x, move.y, 1), f"Bot played illegal move {move}"
            if board.check_win(move.x, move.y, 1):
                return 1, board.moves, max_bot_ms

    return 0, board.moves, max_bot_ms

"""Functional tests of the real pbrain-gomoku-ai binary against the Piskvork protocol."""

from __future__ import annotations

import resource
import subprocess

from harness import PiskvorkClient, binary_path


def test_cli_help_and_invalid_arguments() -> None:
    exe = str(binary_path())
    help_res = subprocess.run([exe, "--help"], capture_output=True, text=True, check=False)
    assert help_res.returncode == 0
    assert "pbrain-gomoku-ai" in help_res.stdout

    short_help = subprocess.run([exe, "-h"], capture_output=True, text=True, check=False)
    assert short_help.returncode == 0

    bad = subprocess.run([exe, "--unknown"], capture_output=True, text=True, check=False)
    assert bad.returncode == 84
    assert bad.stderr.strip() != ""

    too_many = subprocess.run([exe, "a", "b"], capture_output=True, text=True, check=False)
    assert too_many.returncode == 84
    assert too_many.stderr.strip() != ""


def test_mandatory_piskvork_commands_and_crlf() -> None:
    with PiskvorkClient() as client:
        client.send_cmd("ABOUT", crlf=True)
        about, _ = client.read_line()
        assert 'name="pbrain-gomoku-ai"' in about
        assert 'author="Arthur Dos Santos"' in about

        client.send_cmd("START 20", crlf=True)
        ok, _ = client.read_line()
        assert ok == "OK"

        client.send_cmd("INFO timeout_turn 500", crlf=True)
        client.send_cmd("INFO max_memory 67108864", crlf=True)

        client.send_cmd("BEGIN", crlf=True)
        first, elapsed = client.read_line()
        move = client.parse_move(first, elapsed)
        assert (move.x, move.y) == (10, 10)
        assert move.elapsed_ms < 5000.0

        client.send_cmd("TURN 10,11", crlf=True)
        second, elapsed2 = client.read_line()
        move2 = client.parse_move(second, elapsed2)
        assert 0 <= move2.x < 20 and 0 <= move2.y < 20
        assert (move2.x, move2.y) not in {(10, 10), (10, 11)}
        assert move2.elapsed_ms < 5000.0

        client.send_cmd("UNKNOWN_COMMAND", crlf=True)
        unk, _ = client.read_line()
        assert unk == "UNKNOWN"


def test_error_handling_and_optional_commands() -> None:
    with PiskvorkClient() as client:
        client.send_cmd("START 2")
        assert client.read_line()[0].startswith("ERROR")

        client.send_cmd("START 25")
        assert client.read_line()[0].startswith("ERROR")

        client.send_cmd("RECTSTART 10,15")
        assert client.read_line()[0].startswith("ERROR")

        client.send_cmd("START 20")
        assert client.read_line()[0] == "OK"

        client.send_cmd("PLAY 4,4")
        assert client.read_line()[0] == "4,4"

        client.send_cmd("TURN 4,4")
        assert client.read_line()[0].startswith("ERROR")

        client.send_cmd("TAKEBACK 4,4")
        assert client.read_line()[0] == "OK"

        client.send_cmd("RESTART")
        assert client.read_line()[0] == "OK"


def test_board_command_immediate_win() -> None:
    with PiskvorkClient() as client:
        client.send_cmd("START 20")
        assert client.read_line()[0] == "OK"
        client.send_cmd("BOARD")
        for x in (7, 8, 9, 10):
            client.send_cmd(f"{x},10,1")
        client.send_cmd("DONE")
        reply, elapsed = client.read_line()
        move = client.parse_move(reply, elapsed)
        assert (move.x, move.y) in {(6, 10), (11, 10)}
        assert move.elapsed_ms < 1000.0


def test_memory_stays_below_70mb_subject_limit() -> None:
    exe = str(binary_path())
    script = "START 20\nINFO timeout_turn 250\nBEGIN\nTURN 10,11\nTURN 9,9\nTURN 11,10\nEND\n"
    res = subprocess.run([exe], input=script, capture_output=True, text=True, check=True)
    assert res.returncode == 0
    if exe.endswith("-san") or exe.endswith("-cov"):
        return
    # ru_maxrss is in kilobytes on Linux and bytes on macOS; verify comfortably under 70 MB.
    usage = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    rss_mb = usage / (1024.0 * 1024.0) if usage > 10_000_000 else usage / 1024.0
    assert rss_mb < 70.0, f"Child peak RSS {rss_mb:.1f} MB exceeded 70 MB subject limit"

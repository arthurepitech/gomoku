"""Verify Epitech B-AIA-500 Gomoku subject rules on the Makefile builds and record rules.json."""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import resource
import subprocess
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]

ALLOWED_LINUX_LIBS = re.compile(
    r"^(libc\.so|libstdc\+\+\.so|libm\.so|libgcc_s\.so|ld-linux-.*\.so)"
)
ALLOWED_WINDOWS_DLLS = re.compile(
    r"^(kernel32\.dll|msvcrt\.dll|ucrtbase\.dll|api-ms-win-.*\.dll)$", re.IGNORECASE
)
ALLOWED_STD_HEADERS = {
    "algorithm", "array", "atomic", "bit", "bitset", "cassert", "cctype", "cerrno",
    "charconv", "chrono", "climits", "cmath", "compare", "concepts", "cstddef",
    "cstdint", "cstdio", "cstdlib", "cstring", "deque", "exception", "functional",
    "initializer_list", "iomanip", "ios", "iosfwd", "iostream", "istream", "iterator",
    "limits", "list", "map", "memory", "new", "numeric", "optional", "ostream",
    "queue", "random", "ranges", "ratio", "set", "span", "sstream", "stack",
    "stdexcept", "string", "string_view", "tuple", "type_traits", "unordered_map",
    "unordered_set", "utility", "variant", "vector",
}


def run_cmd(cmd: list[str], cwd: Path = ROOT) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)


def check_makefile_rules() -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []

    res_fclean = run_cmd(["make", "fclean"])
    fclean_ok = (
        res_fclean.returncode == 0
        and not (ROOT / "pbrain-gomoku-ai").exists()
        and not (ROOT / "pbrain-gomoku-ai.exe").exists()
    )
    results.append({"rule": "fclean", "works": fclean_ok})

    res_all = run_cmd(["make", "all"])
    all_ok = res_all.returncode == 0 and (ROOT / "pbrain-gomoku-ai").is_file()
    results.append({"rule": "all", "works": all_ok})

    res_clean = run_cmd(["make", "clean"])
    clean_ok = (
        res_clean.returncode == 0
        and not (ROOT / "build" / "obj").exists()
        and (ROOT / "pbrain-gomoku-ai").is_file()
    )
    results.append({"rule": "clean", "works": clean_ok})

    res_re = run_cmd(["make", "re"])
    re_ok = res_re.returncode == 0 and (ROOT / "pbrain-gomoku-ai").is_file()
    results.append({"rule": "re", "works": re_ok})

    res_win = run_cmd(["make", "windows"])
    win_ok = res_win.returncode == 0 and (ROOT / "pbrain-gomoku-ai.exe").is_file()
    results.append({"rule": "windows", "works": win_ok})

    return results


def inspect_linux_libraries(binary: Path) -> list[dict[str, Any]]:
    res = run_cmd(["readelf", "-d", str(binary)])
    libs: list[dict[str, Any]] = []
    if res.returncode != 0:
        return libs
    for match in re.finditer(r"Shared library:\s+\[([^\]]+)\]", res.stdout):
        name = match.group(1)
        libs.append({"name": name, "authorized": bool(ALLOWED_LINUX_LIBS.match(name))})
    return libs


def inspect_windows_libraries(binary: Path) -> list[dict[str, Any]]:
    res = run_cmd(["x86_64-w64-mingw32-objdump", "-p", str(binary)])
    libs: list[dict[str, Any]] = []
    if res.returncode != 0:
        return libs
    seen: set[str] = set()
    for match in re.finditer(r"DLL Name:\s+(\S+)", res.stdout):
        name = match.group(1)
        if name not in seen:
            seen.add(name)
            libs.append({"name": name, "authorized": bool(ALLOWED_WINDOWS_DLLS.match(name))})
    return libs


def inspect_headers() -> list[dict[str, Any]]:
    found: set[str] = set()
    for folder in (ROOT / "include", ROOT / "src"):
        for path in folder.rglob("*.[ch]pp"):
            text = path.read_text(encoding="utf-8")
            for match in re.finditer(r'^\s*#include\s*<([^>]+)>', text, re.MULTILINE):
                found.add(match.group(1))
    return [
        {"name": h, "authorized": h in ALLOWED_STD_HEADERS}
        for h in sorted(found)
    ]


def measure_runtime_limits(binary: Path) -> tuple[float, float]:
    script = (
        "ABOUT\nSTART 20\nINFO timeout_turn 500\n"
        "BEGIN\nTURN 10,11\nTURN 9,9\nTURN 11,10\nTURN 8,10\nEND\n"
    )
    start = time.perf_counter()
    if Path("/usr/bin/time").is_file():
        res = subprocess.run(
            ["/usr/bin/time", "-f", "%M", str(binary)],
            input=script,
            capture_output=True,
            text=True,
            check=True,
        )
        rss_kb = int(res.stderr.strip().splitlines()[-1])
        rss_mb = rss_kb / 1024.0
    else:
        res = subprocess.run([str(binary)], input=script, capture_output=True, text=True, check=True)
        usage = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        rss_mb = usage / (1024.0 * 1024.0) if usage > 10_000_000 else usage / 1024.0
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    assert res.returncode == 0
    avg_turn_ms = round(elapsed_ms / 5.0, 1)
    return round(rss_mb, 2), avg_turn_ms


def compiler_version() -> str:
    res = run_cmd(["g++", "--version"])
    if res.returncode == 0 and res.stdout:
        return res.stdout.splitlines()[0].strip()
    return "unknown"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "rules.json")
    args = parser.parse_args()

    makefile = check_makefile_rules()
    linux_bin = ROOT / "pbrain-gomoku-ai"
    win_bin = ROOT / "pbrain-gomoku-ai.exe"

    linux_libs = inspect_linux_libraries(linux_bin) if linux_bin.is_file() else []
    win_libs = inspect_windows_libraries(win_bin) if win_bin.is_file() else []
    headers = inspect_headers()
    peak_rss_mb, avg_turn_ms = measure_runtime_limits(linux_bin) if linux_bin.is_file() else (0.0, 0.0)

    all_passed = (
        all(r["works"] for r in makefile)
        and bool(linux_libs)
        and all(lib["authorized"] for lib in linux_libs)
        and bool(win_libs)
        and all(lib["authorized"] for lib in win_libs)
        and bool(headers)
        and all(h["authorized"] for h in headers)
        and peak_rss_mb < 70.0
        and avg_turn_ms < 5000.0
    )

    recording = {
        "commit": os.environ.get("GITHUB_SHA", "unknown"),
        "image": os.environ.get("CHECK_IMAGE", ""),
        "runner": f"{platform.system()} {platform.machine()}",
        "compiler": compiler_version(),
        "binary": "pbrain-gomoku-ai",
        "windowsBinary": "pbrain-gomoku-ai.exe",
        "makefile": makefile,
        "linuxLibraries": linux_libs,
        "windowsLibraries": win_libs,
        "headers": headers,
        "peakRssMb": peak_rss_mb,
        "memoryLimitMb": 70,
        "avgTurnMs": avg_turn_ms,
        "turnLimitMs": 5000,
        "passed": all_passed,
    }

    args.output.write_text(json.dumps(recording, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {args.output} (passed={all_passed}, rss={peak_rss_mb} MB, avg_turn={avg_turn_ms} ms)")
    if not all_passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

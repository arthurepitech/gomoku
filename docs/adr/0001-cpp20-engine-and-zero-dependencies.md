# ADR 0001: C++20 Engine with Standard Library Only

## Context

The Epitech B-AIA-500 Gomoku subject permits C, C++, or Python 3 (standard library only), requires
building via a `Makefile` on both Linux and Windows, imposes strict runtime limits (5 seconds per
move, 70 MB of RAM), and evaluates bots solely on playing efficiency.

The initial 2024 implementation was written in Python 3 and relied on `pyinstaller` inside a virtual
environment to generate `pbrain-gomoku-ai.exe`, which suffered from interpreter overhead and a third-party
packaging dependency.

## Decision

Implement `pbrain-gomoku-ai` in C++20 using strictly the C++ standard library (zero third-party
dependencies), compiling natively with `g++` on Linux/macOS and statically cross-compiling to
`pbrain-gomoku-ai.exe` with `x86_64-w64-mingw32-g++` via the project `Makefile`.

## Consequences

- Roughly two orders of magnitude higher node throughput than Python, enabling deep iterative
  deepening and threat-space search well within 500 ms.
- Zero external runtime or packaging dependencies, verified in CI by `readelf -d` (Linux ELF),
  `objdump -p` (Windows PE), and a `#include` header scan.
- The exact same C++20 source compiles directly to WebAssembly with Emscripten (`em++`) for the
  interactive web demo.

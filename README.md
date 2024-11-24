# pbrain-gomoku-ai

Gomoku Narabe AI for the Epitech third-year Artificial Intelligence project (`B-AIA-500`),
implemented in C++20 with the standard library alone. It compiles natively on Linux and macOS,
cross-compiles to a standalone Windows executable (`pbrain-gomoku-ai.exe`) for Piskvork, and
compiles to WebAssembly to run directly in the browser at
[gomoku.adsdevelopment.site](https://gomoku.adsdevelopment.site).

```bash
make                        # build native pbrain-gomoku-ai
make windows                # cross-compile standalone pbrain-gomoku-ai.exe (MinGW-w64)
printf "ABOUT\nSTART 20\nBEGIN\nTURN 10,11\nEND\n" | ./pbrain-gomoku-ai
```

## The subject's rules, and how they are checked

The official Epitech subject is public in
[Studio-17/Epitech-Subjects](https://github.com/Studio-17/Epitech-Subjects/blob/main/Semester-5/B-AIA-500/Gomoku/Gomoku/B-AIA-500_Gomoku.pdf)
(along with the
[Bootstrap PDF](https://github.com/Studio-17/Epitech-Subjects/blob/main/Semester-5/B-AIA-500/Gomoku/Bootstrap/B-AIA-500_Gomoku_Bootstrap.pdf)).

| Rule | Where | Checked by |
| --- | --- | --- |
| Binary `pbrain-gomoku-ai` (Linux & Windows) via `Makefile` (`re`, `clean`, `fclean`) | `Makefile`, `src/` | `ci/check_subject.py` builds both Linux ELF and Windows PE binaries and verifies every Makefile target |
| Standard library only (no external or ML libraries) | `include/gomoku/`, `src/` | `ci/check_subject.py`: ELF `readelf -d`, Windows PE `objdump -p`, and `#include <...>` header audit |
| 20×20 goban, freestyle 5-in-a-row | `src/board.cpp` | C++ unit tests across all four axes, borders, and random undo sequences |
| Mandatory Piskvork / Gomoku Cup protocol (`START`, `TURN`, `BEGIN`, `BOARD`, `INFO`, `END`, `ABOUT`) | `src/protocol.cpp` | Unit tests + functional pipe tests with LF and CRLF line endings + optional `RECTSTART`, `RESTART`, `TAKEBACK`, `PLAY` |
| ≤ 5 seconds per move and ≤ 70 MB of memory | `src/search.cpp`, `src/tt.cpp` | Hard `steady_clock` deadline, fixed 16 MB Transposition Table, RSS and turn latency verified in CI |
| Zero forbidden moves | `src/board.cpp`, `src/search.cpp` | Bounds and occupancy validation + legal fallback verified across full games |

`rules.json`, recorded by CI on every push, is embedded into the web demo so the page displays a
verified compliance badge only when its recording matches the exact commit being served.

## Architecture

Decisions are documented in [docs/adr](docs/adr):

- **Board & Zobrist (`src/board.cpp`)**: flat 20×20 grid with incremental 64-bit SplitMix64 Zobrist
  hashing and an O(1) radius-2 active neighbor mask.
- **Pattern Evaluator (`src/evaluator.cpp`)**: 9-cell 4-axis window analysis classifying contiguous
  and split shapes (`FIVE`, `OPEN_FOUR`, `HALF_FOUR`, `XX_XX`, `OPEN_THREE`, `_X_XX_`, `SLEEP_THREE`,
  `OPEN_TWO`) and tactical forks (`4×4`, `4×3`, `3×3`).
- **VCF Threat Solver (`src/vcf.cpp`)**: Victory-by-Continuous-Four search up to 14 plies deep, plus
  defensive VCF neutralization when the opponent threatens a forced win.
- **Search Engine (`src/search.cpp`, `src/tt.cpp`)**: Iterative Deepening Negamax with Principal
  Variation Search (PVS), aspiration windows, killer moves, history heuristics, and a fixed-size
  power-of-two Transposition Table.
- **Piskvork Protocol (`src/protocol.cpp`)**: strict parser supporting both Piskvork (Windows) and
  Liskvork (Linux) managers with explicit stdout flushing.
- **WebAssembly Demo (`web/`)**: the exact same C++20 modules compiled via Emscripten into a Web
  Worker with interactive 20×20 goban, live PV & threat heatmap, tactical puzzle trainer, and raw
  Piskvork wire console.

## Repository layout

```text
├── include/gomoku/     # C++20 headers (types, board, evaluator, tt, vcf, search, protocol)
├── src/                # C++20 engine implementation and CLI entry point
├── tests/
│   ├── unit/           # C++ unit & Zobrist property tests
│   ├── puzzles/        # Shared Epitech "play to win" tactical puzzles (tactics.json)
│   └── functional/     # Pytest protocol, puzzle, RSS, and tournament match suites
├── ci/                 # Pinned Debian 13 CI Dockerfile, subject rule checker, figures recorder
├── docs/adr/           # Architecture Decision Records
└── web/                # Emscripten WebAssembly build, Vite + TypeScript UI, Vitest, Playwright
```

## Tests

| Command | What runs |
| --- | --- |
| `make unit` | 14 C++ unit and Zobrist property tests |
| `make functional` | 21 pytest cases: CLI, Piskvork protocol (CRLF), RSS < 70 MB, 10 tactical puzzles, and full 20×20 matches against Random and Greedy opponents |
| `make sanitize` | Unit and protocol suites compiled with AddressSanitizer and UndefinedBehaviorSanitizer |
| `make memcheck` | Unit and binary runs under Valgrind (`--errors-for-leak-kinds=all`) |
| `make coverage` | Line and branch coverage via `gcovr` |
| `make lint` | `ruff check` and `mypy --strict` across `tests/functional` and `ci` |
| `make check` | Automated B-AIA-500 subject rule verification (Linux + Windows builds) into `rules.json` |
| `sh ci/docker.sh 'make tests_run'` | Entire engine verification suite inside the pinned Debian 13 CI container |
| `make -C web test` | Emscripten WASM compile, TypeScript check, Vitest unit + WASM tests, Vite build, Playwright E2E |

CI also validates workflows with `actionlint` and `zizmor`, scans full git history with `gitleaks`,
validates the CycloneDX 1.6 SBOM, scans the `FROM scratch` site image with Trivy, signs it keyless
with Sigstore Cosign, and publishes SLSA build provenance and SBOM attestations to
`ghcr.io/arthurepitech/gomoku-web`.

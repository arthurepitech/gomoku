# ADR 0003: Piskvork Protocol Compliance and Resource Limits

## Context

Tournament managers (Piskvork on Windows, Liskvork on Linux) drive bots over stdin/stdout pipes
using LF or CRLF line endings. Any protocol violation, delayed stdout flush, forbidden move, timeout
over 5 seconds, or memory usage over 70 MB results in immediate defeat.

## Decision

- Implement every mandatory Piskvork command (`START`, `TURN`, `BEGIN`, `BOARD ... DONE`, `INFO`,
  `END`, `ABOUT`) plus optional commands (`RECTSTART`, `RESTART`, `TAKEBACK`, `PLAY`), returning
  `UNKNOWN` for unrecognized commands and `ERROR <reason>` for invalid inputs.
- Strip both `\r` and `\n` on every input line and explicitly flush `std::cout` on every response.
- Enforce a hard `std::chrono::steady_clock` deadline with a safety buffer (at least 180 ms below
  `timeout_turn`, capped at 5000 ms) and honor `INFO max_memory` by resizing the Transposition Table
  with headroom below 70 MB.
- Validate bounds and cell occupancy before every emitted move, with a deterministic legal fallback.

## Consequences

- Deterministic, zero-crash interaction across both Windows Piskvork and Linux Liskvork managers.
- Functional tests drive the real binary over pipes with CRLF payloads, verifying peak RSS and turn
  latency on every CI run.

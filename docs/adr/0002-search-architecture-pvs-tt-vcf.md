# ADR 0002: Search Architecture (PVS, Zobrist TT, and VCF Solver)

## Context

A 20×20 Gomoku board has 400 intersections, making naive Minimax intractable beyond depth 2–3. At
the same time, Gomoku tactics frequently involve forced sequences of consecutive fours (VCF) that
extend 6–14 plies deep.

## Decision

Combine four complementary components:

1. **Flat board with incremental O(1) Zobrist hashing and radius-2 candidate mask**: avoids scanning
   empty corners and avoids heap allocations during candidate collection.
2. **Window-based 4-axis pattern evaluator**: evaluates 9-cell windows around candidate stones to
   classify contiguous and split shapes (`XX_XX`, `_X_XX_`), forks (`4×4`, `4×3`, `3×3`), and exact
   forced defense squares.
3. **Dedicated VCF threat-space solver**: proves forced mate by continuous fours up to 14 plies deep
   and checks defensive counter-moves whenever the opponent threatens a VCF.
4. **Iterative deepening Negamax with Principal Variation Search (PVS)**: backed by a fixed-size
   power-of-two Transposition Table (16 MB native, 4 MB WASM), aspiration windows, killer moves, and
   history heuristics.

## Consequences

- Forced tactical wins and blocks are found in a few milliseconds without deep full-width search.
- Fixed-size TT guarantees predictable memory usage well below the 70 MB limit.
- Search telemetry (depth, nodes, PV, top candidate heatmap) is exposed identically to CLI debugging
  and the WebAssembly UI.

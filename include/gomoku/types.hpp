#pragma once

#include <array>
#include <cstdint>
#include <vector>

namespace gomoku {

inline constexpr int kMinBoardSize = 5;
inline constexpr int kMaxBoardSize = 20;
inline constexpr int kDefaultBoardSize = 20;
inline constexpr int kMaxCells = kMaxBoardSize * kMaxBoardSize;
inline constexpr int kWinLength = 5;
inline constexpr int kMaxPly = 64;

inline constexpr int kInfScore = 100'000'000;
inline constexpr int kMateScore = 50'000'000;
inline constexpr int kMateThreshold = 40'000'000;

enum class Cell : std::uint8_t {
    Empty = 0,
    Me = 1,
    Opponent = 2,
};

constexpr Cell opponentOf(Cell c) noexcept {
    if (c == Cell::Me) {
        return Cell::Opponent;
    }
    if (c == Cell::Opponent) {
        return Cell::Me;
    }
    return Cell::Empty;
}

struct Move {
    int x = -1;
    int y = -1;

    constexpr bool isValid() const noexcept {
        return x >= 0 && y >= 0;
    }

    constexpr bool operator==(const Move& other) const noexcept = default;
};

struct WinLine {
    bool hasWin = false;
    Cell winner = Cell::Empty;
    std::array<Move, kWinLength> cells{};
};

struct CandidateScore {
    Move move{};
    int score = 0;
};

struct SearchLimits {
    int timeoutTurnMs = 5000;
    int timeoutMatchMs = 0;
    int timeLeftMs = 0;
    std::size_t maxMemoryBytes = 64ULL * 1024ULL * 1024ULL; // Stay well below 70 MB limit.
    int maxDepth = 14;
    bool enableVcf = true;
};

struct SearchResult {
    Move bestMove{};
    int score = 0;
    int depth = 0;
    std::uint64_t nodes = 0;
    std::uint64_t ttHits = 0;
    int elapsedMs = 0;
    bool isVcf = false;
    bool timedOut = false;
    std::vector<Move> pv;
    std::vector<CandidateScore> candidates;
};

struct Direction {
    int dx;
    int dy;
};

inline constexpr std::array<Direction, 4> kDirections = {{
    {1, 0},
    {0, 1},
    {1, 1},
    {1, -1},
}};

} // namespace gomoku

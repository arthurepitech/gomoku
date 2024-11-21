#pragma once

#include "gomoku/board.hpp"
#include "gomoku/tt.hpp"
#include "gomoku/types.hpp"
#include "gomoku/vcf.hpp"

#include <array>
#include <chrono>
#include <cstdint>
#include <vector>

namespace gomoku {

class SearchEngine {
public:
    explicit SearchEngine(std::size_t ttBytes = 16ULL * 1024ULL * 1024ULL);

    void clearState();
    void setMemoryBudget(std::size_t maxMemoryBytes);
    [[nodiscard]] std::size_t ttMemoryBytes() const noexcept { return tt_.memoryBytes(); }

    [[nodiscard]] SearchResult findBestMove(Board& board, Cell sideToMove, const SearchLimits& limits);

private:
    struct OrderedMove {
        Move move;
        int priority;
    };

    int negamax(
        Board& board,
        int depth,
        int ply,
        int alpha,
        int beta,
        Cell sideToMove,
        std::vector<Move>& pvOut
    );

    void generateOrderedMoves(
        const Board& board,
        Cell sideToMove,
        int ply,
        int ttBestMoveIdx,
        std::vector<OrderedMove>& out
    ) const;

    [[nodiscard]] bool shouldStop() noexcept;
    [[nodiscard]] int computeTimeBudgetMs(const SearchLimits& limits) const noexcept;

    TranspositionTable tt_;
    VcfSolver vcf_;

    std::array<std::array<int, 2>, kMaxPly> killers_{};
    std::array<std::array<int, kMaxCells>, 2> history_{};

    std::chrono::steady_clock::time_point startTime_{};
    std::chrono::steady_clock::time_point hardDeadline_{};
    std::uint64_t nodes_ = 0;
    std::uint64_t ttHits_ = 0;
    bool stopped_ = false;
};

} // namespace gomoku

#pragma once

#include "gomoku/board.hpp"
#include "gomoku/types.hpp"

#include <chrono>
#include <cstdint>
#include <unordered_set>
#include <vector>

namespace gomoku {

struct VcfResult {
    bool found = false;
    Move firstMove{};
    std::vector<Move> line;
    std::uint64_t nodes = 0;
};

class VcfSolver {
public:
    /// Search for a Victory by Continuous Four (VCF) for `attacker`.
    [[nodiscard]] VcfResult solve(
        Board& board,
        Cell attacker,
        int maxDepth,
        std::chrono::steady_clock::time_point deadline,
        std::uint64_t maxNodes = 60'000
    );

private:
    bool search(
        Board& board,
        Cell attacker,
        int depthLeft,
        std::vector<Move>& line,
        std::chrono::steady_clock::time_point deadline,
        std::uint64_t maxNodes
    );

    bool isExpired(std::chrono::steady_clock::time_point deadline, std::uint64_t maxNodes) const noexcept;

    std::uint64_t nodes_ = 0;
    bool aborted_ = false;
    std::unordered_set<std::uint64_t> failedHashes_;
};

} // namespace gomoku

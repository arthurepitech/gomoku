#pragma once

#include "gomoku/types.hpp"

#include <cstddef>
#include <cstdint>
#include <vector>

namespace gomoku {

enum class BoundFlag : std::uint8_t {
    None = 0,
    Exact = 1,
    Lower = 2,
    Upper = 3,
};

struct TTEntry {
    std::uint64_t key = 0;
    std::int32_t score = 0;
    std::int16_t bestMoveIdx = -1;
    std::int8_t depth = -1;
    BoundFlag flag = BoundFlag::None;
    std::uint8_t age = 0;
};

class TranspositionTable {
public:
    explicit TranspositionTable(std::size_t budgetBytes = 16ULL * 1024ULL * 1024ULL);

    void resize(std::size_t budgetBytes);
    void clear();
    void nextGeneration() noexcept { ++generation_; }

    [[nodiscard]] const TTEntry* probe(std::uint64_t key) const noexcept;
    void store(std::uint64_t key, int depth, int score, BoundFlag flag, int bestMoveIdx) noexcept;

    [[nodiscard]] std::size_t entryCount() const noexcept { return entries_.size(); }
    [[nodiscard]] std::size_t memoryBytes() const noexcept { return entries_.size() * sizeof(TTEntry); }

private:
    std::vector<TTEntry> entries_;
    std::size_t mask_ = 0;
    std::uint8_t generation_ = 1;
};

} // namespace gomoku

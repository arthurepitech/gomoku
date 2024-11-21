#include "gomoku/tt.hpp"

#include <algorithm>

namespace gomoku {

TranspositionTable::TranspositionTable(std::size_t budgetBytes) {
    resize(budgetBytes);
}

void TranspositionTable::resize(std::size_t budgetBytes) {
    constexpr std::size_t kMinEntries = 1024;
    constexpr std::size_t kMaxBytes = 32ULL * 1024ULL * 1024ULL; // Keep plenty of headroom under 70 MB RSS.

    const std::size_t clampedBytes = std::min(budgetBytes, kMaxBytes);
    const std::size_t rawEntries = std::max(kMinEntries, clampedBytes / sizeof(TTEntry));

    std::size_t powerOfTwo = kMinEntries;
    while ((powerOfTwo << 1U) <= rawEntries) {
        powerOfTwo <<= 1U;
    }

    entries_.assign(powerOfTwo, TTEntry{});
    mask_ = powerOfTwo - 1U;
    generation_ = 1;
}

void TranspositionTable::clear() {
    std::fill(entries_.begin(), entries_.end(), TTEntry{});
    generation_ = 1;
}

const TTEntry* TranspositionTable::probe(std::uint64_t key) const noexcept {
    if (entries_.empty()) {
        return nullptr;
    }
    const TTEntry& entry = entries_[static_cast<std::size_t>(key) & mask_];
    if (entry.flag != BoundFlag::None && entry.key == key) {
        return &entry;
    }
    return nullptr;
}

void TranspositionTable::store(
    std::uint64_t key, int depth, int score, BoundFlag flag, int bestMoveIdx
) noexcept {
    if (entries_.empty()) {
        return;
    }
    TTEntry& slot = entries_[static_cast<std::size_t>(key) & mask_];
    if (slot.flag == BoundFlag::None || slot.age != generation_ ||
        depth >= static_cast<int>(slot.depth) || slot.key == key) {
        slot.key = key;
        slot.score = score;
        slot.bestMoveIdx = static_cast<std::int16_t>(bestMoveIdx);
        slot.depth = static_cast<std::int8_t>(depth);
        slot.flag = flag;
        slot.age = generation_;
    }
}

} // namespace gomoku

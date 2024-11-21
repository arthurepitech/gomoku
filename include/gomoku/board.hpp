#pragma once

#include "gomoku/types.hpp"

#include <array>
#include <cstdint>
#include <vector>

namespace gomoku {

class Board {
public:
    explicit Board(int size = kDefaultBoardSize);

    void reset(int size);
    void clear();

    [[nodiscard]] int size() const noexcept { return size_; }
    [[nodiscard]] int cellCount() const noexcept { return size_ * size_; }
    [[nodiscard]] int moveCount() const noexcept { return static_cast<int>(history_.size()); }
    [[nodiscard]] bool isEmpty() const noexcept { return history_.empty(); }
    [[nodiscard]] bool isFull() const noexcept { return moveCount() >= cellCount(); }
    [[nodiscard]] std::uint64_t hash() const noexcept { return hash_; }

    [[nodiscard]] bool inBounds(int x, int y) const noexcept {
        return x >= 0 && x < size_ && y >= 0 && y < size_;
    }

    [[nodiscard]] int indexOf(int x, int y) const noexcept {
        return y * size_ + x;
    }

    [[nodiscard]] Move coordOf(int idx) const noexcept {
        return Move{idx % size_, idx / size_};
    }

    [[nodiscard]] Cell at(int x, int y) const noexcept {
        return cells_[static_cast<std::size_t>(indexOf(x, y))];
    }

    [[nodiscard]] Cell atIndex(int idx) const noexcept {
        return cells_[static_cast<std::size_t>(idx)];
    }

    [[nodiscard]] bool isCellEmpty(int x, int y) const noexcept {
        return inBounds(x, y) && at(x, y) == Cell::Empty;
    }

    [[nodiscard]] bool isNearStone(int x, int y) const noexcept {
        return nearCount_[static_cast<std::size_t>(indexOf(x, y))] > 0;
    }

    bool place(int x, int y, Cell color);
    bool undo();
    bool removeAt(int x, int y);

    [[nodiscard]] Move lastMove() const noexcept;
    [[nodiscard]] const std::vector<std::pair<Move, Cell>>& history() const noexcept {
        return history_;
    }

    [[nodiscard]] bool isWinningMove(int x, int y, Cell color) const noexcept;
    [[nodiscard]] WinLine findWinLine() const noexcept;

    void collectCandidates(std::vector<Move>& out) const;
    [[nodiscard]] Move firstEmptyCell() const noexcept;

private:
    void initZobrist();
    void updateNeighborhood(int x, int y, int delta) noexcept;

    int size_ = kDefaultBoardSize;
    std::array<Cell, kMaxCells> cells_{};
    std::array<std::int16_t, kMaxCells> nearCount_{};
    std::uint64_t hash_ = 0;
    std::vector<std::pair<Move, Cell>> history_;

    static const std::array<std::array<std::uint64_t, 2>, kMaxCells>& zobristTable() noexcept;
};

} // namespace gomoku

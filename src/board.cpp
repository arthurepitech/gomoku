#include "gomoku/board.hpp"

#include <algorithm>

namespace gomoku {

namespace {

constexpr std::uint64_t splitMix64(std::uint64_t& state) noexcept {
    state += 0x9e3779b97f4a7c15ULL;
    std::uint64_t z = state;
    z = (z ^ (z >> 30U)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27U)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31U);
}

constexpr int colorSlot(Cell c) noexcept {
    return c == Cell::Me ? 0 : 1;
}

} // namespace

const std::array<std::array<std::uint64_t, 2>, kMaxCells>& Board::zobristTable() noexcept {
    static const auto table = [] {
        std::array<std::array<std::uint64_t, 2>, kMaxCells> t{};
        std::uint64_t seed = 0x51a7f39c2b8e4d17ULL;
        for (int i = 0; i < kMaxCells; ++i) {
            t[static_cast<std::size_t>(i)][0] = splitMix64(seed);
            t[static_cast<std::size_t>(i)][1] = splitMix64(seed);
        }
        return t;
    }();
    return table;
}

Board::Board(int size) {
    reset(size);
}

void Board::reset(int size) {
    size_ = std::clamp(size, kMinBoardSize, kMaxBoardSize);
    clear();
}

void Board::clear() {
    cells_.fill(Cell::Empty);
    nearCount_.fill(0);
    hash_ = 0;
    history_.clear();
    history_.reserve(static_cast<std::size_t>(size_ * size_));
}

void Board::updateNeighborhood(int x, int y, int delta) noexcept {
    const int minX = std::max(0, x - 2);
    const int maxX = std::min(size_ - 1, x + 2);
    const int minY = std::max(0, y - 2);
    const int maxY = std::min(size_ - 1, y + 2);
    for (int ny = minY; ny <= maxY; ++ny) {
        const int rowOffset = ny * size_;
        for (int nx = minX; nx <= maxX; ++nx) {
            nearCount_[static_cast<std::size_t>(rowOffset + nx)] =
                static_cast<std::int16_t>(nearCount_[static_cast<std::size_t>(rowOffset + nx)] + delta);
        }
    }
}

bool Board::place(int x, int y, Cell color) {
    if (color == Cell::Empty || !inBounds(x, y)) {
        return false;
    }
    const int idx = indexOf(x, y);
    if (cells_[static_cast<std::size_t>(idx)] != Cell::Empty) {
        return false;
    }
    cells_[static_cast<std::size_t>(idx)] = color;
    hash_ ^= zobristTable()[static_cast<std::size_t>(idx)][static_cast<std::size_t>(colorSlot(color))];
    updateNeighborhood(x, y, +1);
    history_.emplace_back(Move{x, y}, color);
    return true;
}

bool Board::undo() {
    if (history_.empty()) {
        return false;
    }
    const auto [move, color] = history_.back();
    history_.pop_back();
    const int idx = indexOf(move.x, move.y);
    cells_[static_cast<std::size_t>(idx)] = Cell::Empty;
    hash_ ^= zobristTable()[static_cast<std::size_t>(idx)][static_cast<std::size_t>(colorSlot(color))];
    updateNeighborhood(move.x, move.y, -1);
    return true;
}

bool Board::removeAt(int x, int y) {
    if (!inBounds(x, y)) {
        return false;
    }
    const int idx = indexOf(x, y);
    const Cell existing = cells_[static_cast<std::size_t>(idx)];
    if (existing == Cell::Empty) {
        return false;
    }
    cells_[static_cast<std::size_t>(idx)] = Cell::Empty;
    hash_ ^= zobristTable()[static_cast<std::size_t>(idx)][static_cast<std::size_t>(colorSlot(existing))];
    updateNeighborhood(x, y, -1);

    for (auto it = history_.rbegin(); it != history_.rend(); ++it) {
        if (it->first.x == x && it->first.y == y) {
            history_.erase(std::next(it).base());
            break;
        }
    }
    return true;
}

Move Board::lastMove() const noexcept {
    if (history_.empty()) {
        return Move{-1, -1};
    }
    return history_.back().first;
}

bool Board::isWinningMove(int x, int y, Cell color) const noexcept {
    if (color == Cell::Empty || !inBounds(x, y)) {
        return false;
    }
    for (const auto& dir : kDirections) {
        int count = 1;
        for (int step = 1; step < kWinLength; ++step) {
            const int nx = x + dir.dx * step;
            const int ny = y + dir.dy * step;
            if (!inBounds(nx, ny) || at(nx, ny) != color) {
                break;
            }
            ++count;
        }
        for (int step = 1; step < kWinLength; ++step) {
            const int nx = x - dir.dx * step;
            const int ny = y - dir.dy * step;
            if (!inBounds(nx, ny) || at(nx, ny) != color) {
                break;
            }
            ++count;
        }
        if (count >= kWinLength) {
            return true;
        }
    }
    return false;
}

WinLine Board::findWinLine() const noexcept {
    WinLine result{};
    for (int y = 0; y < size_; ++y) {
        for (int x = 0; x < size_; ++x) {
            const Cell c = at(x, y);
            if (c == Cell::Empty) {
                continue;
            }
            for (const auto& dir : kDirections) {
                int count = 1;
                for (int step = 1; step < kWinLength; ++step) {
                    const int nx = x + dir.dx * step;
                    const int ny = y + dir.dy * step;
                    if (!inBounds(nx, ny) || at(nx, ny) != c) {
                        break;
                    }
                    ++count;
                }
                if (count == kWinLength) {
                    result.hasWin = true;
                    result.winner = c;
                    for (int step = 0; step < kWinLength; ++step) {
                        result.cells[static_cast<std::size_t>(step)] =
                            Move{x + dir.dx * step, y + dir.dy * step};
                    }
                    return result;
                }
            }
        }
    }
    return result;
}

void Board::collectCandidates(std::vector<Move>& out) const {
    out.clear();
    if (isEmpty()) {
        out.push_back(Move{size_ / 2, size_ / 2});
        return;
    }
    const int total = cellCount();
    for (int idx = 0; idx < total; ++idx) {
        if (cells_[static_cast<std::size_t>(idx)] == Cell::Empty &&
            nearCount_[static_cast<std::size_t>(idx)] > 0) {
            out.push_back(coordOf(idx));
        }
    }
}

Move Board::firstEmptyCell() const noexcept {
    const int center = size_ / 2;
    if (isCellEmpty(center, center)) {
        return Move{center, center};
    }
    for (int y = 0; y < size_; ++y) {
        for (int x = 0; x < size_; ++x) {
            if (at(x, y) == Cell::Empty) {
                return Move{x, y};
            }
        }
    }
    return Move{-1, -1};
}

} // namespace gomoku

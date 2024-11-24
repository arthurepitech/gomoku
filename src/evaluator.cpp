#include "gomoku/evaluator.hpp"

#include <algorithm>
#include <array>
#include <cmath>

namespace gomoku {

namespace {

// Encoded cell value inside a local 1D window: 0 = empty, 1 = self, 2 = wall/opponent.
constexpr std::uint8_t kWinEmpty = 0;
constexpr std::uint8_t kWinSelf = 1;
constexpr std::uint8_t kWinBlocked = 2;

constexpr int kScoreFive = 10'000'000;
constexpr int kScoreOpenFour = 1'000'000;
constexpr int kScoreDoubleFour = 950'000;
constexpr int kScoreFourThree = 500'000;
constexpr int kScoreDoubleThree = 120'000;
constexpr int kScoreHalfFour = 18'000;
constexpr int kScoreOpenThree = 14'000;
constexpr int kScoreSleepThree = 1'600;
constexpr int kScoreOpenTwo = 1'100;
constexpr int kScoreSleepTwo = 180;

constexpr bool hasFiveAtCenter(const std::array<std::uint8_t, 9>& line) noexcept {
    int run = 1;
    for (int i = 3; i >= 0 && line[static_cast<std::size_t>(i)] == kWinSelf; --i) {
        ++run;
    }
    for (int i = 5; i < 9 && line[static_cast<std::size_t>(i)] == kWinSelf; ++i) {
        ++run;
    }
    return run >= kWinLength;
}

constexpr bool containsAnyFive(const std::array<std::uint8_t, 9>& line) noexcept {
    int run = 0;
    for (int i = 0; i < 9; ++i) {
        if (line[static_cast<std::size_t>(i)] == kWinSelf) {
            ++run;
            if (run >= kWinLength) {
                return true;
            }
        } else {
            run = 0;
        }
    }
    return false;
}

constexpr int countWinningExtensions(const std::array<std::uint8_t, 9>& line, int& firstWinIdx) noexcept {
    int wins = 0;
    firstWinIdx = -1;
    auto copy = line;
    for (int i = 0; i < 9; ++i) {
        if (copy[static_cast<std::size_t>(i)] != kWinEmpty) {
            continue;
        }
        copy[static_cast<std::size_t>(i)] = kWinSelf;
        if (containsAnyFive(copy)) {
            ++wins;
            if (firstWinIdx == -1) {
                firstWinIdx = i;
            }
        }
        copy[static_cast<std::size_t>(i)] = kWinEmpty;
    }
    return wins;
}

constexpr bool createsOpenFourOnNextMove(const std::array<std::uint8_t, 9>& line) noexcept {
    auto copy = line;
    for (int i = 1; i <= 7; ++i) {
        if (copy[static_cast<std::size_t>(i)] != kWinEmpty) {
            continue;
        }
        copy[static_cast<std::size_t>(i)] = kWinSelf;
        int dummy = -1;
        const int wins = countWinningExtensions(copy, dummy);
        copy[static_cast<std::size_t>(i)] = kWinEmpty;
        if (wins >= 2) {
            return true;
        }
    }
    return false;
}

constexpr int maxStonesInUnblockedWindow(const std::array<std::uint8_t, 9>& line, int windowLen) noexcept {
    int best = 0;
    const int minStart = std::max(0, 4 - windowLen + 1);
    const int maxStart = std::min(9 - windowLen, 4);
    for (int s = minStart; s <= maxStart; ++s) {
        int stones = 0;
        bool blocked = false;
        for (int k = 0; k < windowLen; ++k) {
            const std::uint8_t v = line[static_cast<std::size_t>(s + k)];
            if (v == kWinBlocked) {
                blocked = true;
                break;
            }
            if (v == kWinSelf) {
                ++stones;
            }
        }
        if (!blocked && stones > best) {
            best = stones;
        }
    }
    return best;
}

constexpr bool hasOpenTwo(const std::array<std::uint8_t, 9>& line) noexcept {
    // 6-cell window with empty outer ends and 2 self stones inside, covering center index 4.
    for (int s = 0; s <= 3; ++s) {
        if (4 < s + 1 || 4 > s + 4) {
            continue;
        }
        if (line[static_cast<std::size_t>(s)] != kWinEmpty ||
            line[static_cast<std::size_t>(s + 5)] != kWinEmpty) {
            continue;
        }
        int stones = 0;
        bool blocked = false;
        for (int k = 1; k <= 4; ++k) {
            const std::uint8_t v = line[static_cast<std::size_t>(s + k)];
            if (v == kWinBlocked) {
                blocked = true;
                break;
            }
            if (v == kWinSelf) {
                ++stones;
            }
        }
        if (!blocked && stones >= 2) {
            return true;
        }
    }
    return false;
}

} // namespace

Evaluator::AxisAnalysis Evaluator::analyzeAxis(
    const Board& board, int x, int y, int dx, int dy, Cell color
) noexcept {
    std::array<std::uint8_t, 9> line{};
    for (int offset = -4; offset <= 4; ++offset) {
        const std::size_t slot = static_cast<std::size_t>(offset + 4);
        if (offset == 0) {
            line[slot] = kWinSelf;
            continue;
        }
        const int nx = x + dx * offset;
        const int ny = y + dy * offset;
        if (!board.inBounds(nx, ny)) {
            line[slot] = kWinBlocked;
        } else {
            const Cell c = board.at(nx, ny);
            if (c == Cell::Empty) {
                line[slot] = kWinEmpty;
            } else if (c == color) {
                line[slot] = kWinSelf;
            } else {
                line[slot] = kWinBlocked;
            }
        }
    }

    AxisAnalysis res{};
    if (hasFiveAtCenter(line)) {
        res.shape = LineShape::Five;
        return res;
    }

    int firstWinIdx = -1;
    const int winningExt = countWinningExtensions(line, firstWinIdx);
    if (winningExt >= 2) {
        res.shape = LineShape::OpenFour;
        return res;
    }
    if (winningExt == 1) {
        res.shape = LineShape::HalfFour;
        const int delta = firstWinIdx - 4;
        res.winningExtension = Move{x + dx * delta, y + dy * delta};
        return res;
    }

    if (createsOpenFourOnNextMove(line)) {
        res.shape = LineShape::OpenThree;
        return res;
    }

    const int maxInFive = maxStonesInUnblockedWindow(line, 5);
    if (maxInFive >= 3) {
        res.shape = LineShape::SleepThree;
        return res;
    }
    if (hasOpenTwo(line)) {
        res.shape = LineShape::OpenTwo;
        return res;
    }
    if (maxInFive >= 2) {
        res.shape = LineShape::SleepTwo;
        return res;
    }
    return res;
}

PointEvaluation Evaluator::evaluateMove(const Board& board, int x, int y, Cell color) noexcept {
    PointEvaluation eval{};
    for (const auto& dir : kDirections) {
        const AxisAnalysis axis = analyzeAxis(board, x, y, dir.dx, dir.dy, color);
        switch (axis.shape) {
            case LineShape::Five:
                ++eval.five;
                break;
            case LineShape::OpenFour:
                ++eval.openFour;
                break;
            case LineShape::HalfFour:
                ++eval.halfFour;
                if (!eval.forcedDefense.isValid()) {
                    eval.forcedDefense = axis.winningExtension;
                }
                break;
            case LineShape::OpenThree:
                ++eval.openThree;
                break;
            case LineShape::SleepThree:
                ++eval.sleepThree;
                break;
            case LineShape::OpenTwo:
                ++eval.openTwo;
                break;
            case LineShape::SleepTwo:
                ++eval.sleepTwo;
                break;
            case LineShape::None:
                break;
        }
    }

    if (eval.five > 0) {
        eval.score = kScoreFive;
        return eval;
    }

    int score = 0;
    if (eval.openFour > 0) {
        score += kScoreOpenFour * eval.openFour;
    }
    if (eval.halfFour >= 2) {
        score += kScoreDoubleFour;
    } else if (eval.halfFour == 1 && eval.openThree >= 1) {
        score += kScoreFourThree;
    } else if (eval.openThree >= 2) {
        score += kScoreDoubleThree;
    }

    score += eval.halfFour * kScoreHalfFour;
    score += eval.openThree * kScoreOpenThree;
    score += eval.sleepThree * kScoreSleepThree;
    score += eval.openTwo * kScoreOpenTwo;
    score += eval.sleepTwo * kScoreSleepTwo;

    eval.score = score;
    return eval;
}

int Evaluator::movePriority(const Board& board, int x, int y, Cell sideToMove) noexcept {
    const Cell opp = opponentOf(sideToMove);
    const PointEvaluation attack = evaluateMove(board, x, y, sideToMove);
    const PointEvaluation defense = evaluateMove(board, x, y, opp);

    if (attack.isImmediateWin()) {
        return 20'000'000;
    }
    if (defense.isImmediateWin()) {
        return 15'000'000;
    }
    if (attack.isUnstoppableFour()) {
        return 10'000'000 + defense.score;
    }
    if (defense.isUnstoppableFour()) {
        return 8'000'000 + attack.score;
    }
    if (attack.isFourThreeFork()) {
        return 6'000'000 + defense.score;
    }
    if (defense.isFourThreeFork()) {
        return 5'000'000 + attack.score;
    }
    if (attack.isDoubleThreeFork()) {
        return 3'000'000 + defense.score;
    }
    if (defense.isDoubleThreeFork()) {
        return 2'500'000 + attack.score;
    }

    const int center = board.size() / 2;
    const int dist = std::abs(x - center) + std::abs(y - center);
    const int centerBias = std::max(0, (board.size() - dist) * 8);

    // Slight initiative preference for attack while staying alert to opponent threats.
    return attack.score + (defense.score * 9) / 10 + centerBias;
}

void Evaluator::scoreLineSegment(
    const Cell* line, int length, Cell color, LineTotals& totals
) noexcept {
    if (length < kWinLength) {
        return;
    }
    int i = 0;
    while (i < length) {
        if (line[i] != color) {
            ++i;
            continue;
        }
        const int start = i;
        while (i < length && line[i] == color) {
            ++i;
        }
        const int run = i - start;

        // Check for a single-gap broken pattern extending to the right (e.g. XX_XX, XXX_X, X_XX).
        int rightGapRun = 0;
        if (i + 1 < length && line[i] == Cell::Empty && line[i + 1] == color) {
            int j = i + 1;
            while (j < length && line[j] == color) {
                ++j;
            }
            rightGapRun = j - (i + 1);
        }

        const bool leftOpen = (start > 0 && line[start - 1] == Cell::Empty);
        const bool rightOpen = (i < length && line[i] == Cell::Empty);
        const int openEnds = (leftOpen ? 1 : 0) + (rightOpen ? 1 : 0);

        if (run >= 5) {
            totals.fives += 1;
            totals.score += kScoreFive;
            continue;
        }

        // Check if contiguous space around the run can even reach 5.
        int leftSpace = 0;
        for (int k = start - 1; k >= 0 && line[k] != opponentOf(color) && leftSpace < 4; --k) {
            ++leftSpace;
        }
        int rightSpace = 0;
        for (int k = i; k < length && line[k] != opponentOf(color) && rightSpace < 4; ++k) {
            ++rightSpace;
        }
        if (run + leftSpace + rightSpace < kWinLength) {
            continue;
        }

        if (run == 4) {
            if (openEnds == 2) {
                totals.openFours += 1;
                totals.score += kScoreOpenFour;
            } else if (openEnds == 1) {
                totals.halfFours += 1;
                totals.score += kScoreHalfFour;
            }
        } else if (run == 3) {
            if (openEnds == 2 && (leftSpace + rightSpace + run >= 6)) {
                totals.openThrees += 1;
                totals.score += kScoreOpenThree;
            } else if (openEnds >= 1) {
                totals.score += kScoreSleepThree;
            }
        } else if (run == 2) {
            if (openEnds == 2 && (leftSpace + rightSpace + run >= 6)) {
                totals.score += kScoreOpenTwo;
            } else if (openEnds >= 1) {
                totals.score += kScoreSleepTwo;
            }
        }

        // Broken four / broken open three bonus (counted once from the left segment).
        if (rightGapRun > 0) {
            const int combined = run + rightGapRun;
            if (combined >= 4) {
                totals.halfFours += 1;
                totals.score += kScoreHalfFour;
            } else if (combined == 3) {
                const int afterRight = i + 1 + rightGapRun;
                const bool farRightOpen = (afterRight < length && line[afterRight] == Cell::Empty);
                if (leftOpen && farRightOpen) {
                    totals.openThrees += 1;
                    totals.score += (kScoreOpenThree * 8) / 10;
                } else if (leftOpen || farRightOpen) {
                    totals.score += kScoreSleepThree;
                }
            }
        }
    }
}

int Evaluator::evaluateBoard(const Board& board, Cell sideToMove) noexcept {
    const int n = board.size();
    std::array<Cell, kMaxBoardSize> line{};
    const Cell opp = opponentOf(sideToMove);

    LineTotals mine{};
    LineTotals theirs{};

    auto evalCurrentLine = [&](int len) {
        if (len < kWinLength) {
            return;
        }
        scoreLineSegment(line.data(), len, sideToMove, mine);
        scoreLineSegment(line.data(), len, opp, theirs);
    };

    // Horizontal rows
    for (int y = 0; y < n; ++y) {
        for (int x = 0; x < n; ++x) {
            line[static_cast<std::size_t>(x)] = board.at(x, y);
        }
        evalCurrentLine(n);
    }

    // Vertical columns
    for (int x = 0; x < n; ++x) {
        for (int y = 0; y < n; ++y) {
            line[static_cast<std::size_t>(y)] = board.at(x, y);
        }
        evalCurrentLine(n);
    }

    // Main diagonals (dx = +1, dy = +1)
    for (int startX = 0; startX < n; ++startX) {
        int len = 0;
        for (int x = startX, y = 0; x < n && y < n; ++x, ++y) {
            line[static_cast<std::size_t>(len++)] = board.at(x, y);
        }
        evalCurrentLine(len);
    }
    for (int startY = 1; startY < n; ++startY) {
        int len = 0;
        for (int x = 0, y = startY; x < n && y < n; ++x, ++y) {
            line[static_cast<std::size_t>(len++)] = board.at(x, y);
        }
        evalCurrentLine(len);
    }

    // Anti-diagonals (dx = +1, dy = -1)
    for (int startY = kWinLength - 1; startY < n; ++startY) {
        int len = 0;
        for (int x = 0, y = startY; x < n && y >= 0; ++x, --y) {
            line[static_cast<std::size_t>(len++)] = board.at(x, y);
        }
        evalCurrentLine(len);
    }
    for (int startX = 1; startX <= n - kWinLength; ++startX) {
        int len = 0;
        for (int x = startX, y = n - 1; x < n && y >= 0; ++x, --y) {
            line[static_cast<std::size_t>(len++)] = board.at(x, y);
        }
        evalCurrentLine(len);
    }

    // Tempo-aware terminal threat resolution (eliminates odd-depth horizon blindness).
    if (mine.fives > 0) {
        return kScoreFive;
    }
    if (theirs.fives > 0) {
        return -kScoreFive;
    }
    // Side to move has a live 4 -> completes 5 immediately on this turn.
    if (mine.openFours > 0 || mine.halfFours > 0) {
        return kScoreOpenFour * 6 + mine.score - theirs.score;
    }
    // Opponent has an unstoppable open four or double four -> side to move loses next turn.
    if (theirs.openFours > 0 || theirs.halfFours >= 2) {
        return -kScoreOpenFour * 5 + mine.score - theirs.score;
    }
    // Opponent has a forcing half-four -> side to move is forced to block.
    if (theirs.halfFours == 1) {
        int penalty = 0;
        if (theirs.openThrees > 0) {
            penalty = kScoreFourThree * 2;
        }
        return mine.score - theirs.score * 2 - penalty;
    }
    // No fours on board: side to move with an open three converts into an unstoppable open four.
    if (mine.openThrees > 0) {
        return kScoreOpenFour * 2 + mine.score - theirs.score;
    }
    // Opponent has double open three -> unstoppable fork.
    if (theirs.openThrees >= 2) {
        return -kScoreOpenFour + mine.score - theirs.score;
    }

    // General positional balance with slight initiative bonus for side to move.
    return (mine.score * 11) / 10 - theirs.score;
}

} // namespace gomoku

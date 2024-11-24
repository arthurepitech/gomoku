#pragma once

#include "gomoku/board.hpp"
#include "gomoku/types.hpp"

namespace gomoku {

enum class LineShape : std::uint8_t {
    None = 0,
    SleepTwo,
    OpenTwo,
    SleepThree,
    OpenThree,
    HalfFour,
    OpenFour,
    Five,
};

struct PointEvaluation {
    int five = 0;
    int openFour = 0;
    int halfFour = 0;
    int openThree = 0;
    int sleepThree = 0;
    int openTwo = 0;
    int sleepTwo = 0;
    Move forcedDefense{};
    int score = 0;

    [[nodiscard]] bool isImmediateWin() const noexcept { return five > 0; }
    [[nodiscard]] bool isUnstoppableFour() const noexcept {
        return openFour > 0 || halfFour >= 2;
    }
    [[nodiscard]] bool isFourThreeFork() const noexcept {
        return halfFour >= 1 && openThree >= 1;
    }
    [[nodiscard]] bool isDoubleThreeFork() const noexcept {
        return openThree >= 2;
    }
};

class Evaluator {
public:
    /// Analyze placing `color` at an empty cell `(x, y)` across all four axes.
    [[nodiscard]] static PointEvaluation evaluateMove(const Board& board, int x, int y, Cell color) noexcept;

    /// Combined offensive + defensive priority score for move ordering at `(x, y)`.
    [[nodiscard]] static int movePriority(const Board& board, int x, int y, Cell sideToMove) noexcept;

    /// Full-board static evaluation from `sideToMove`'s perspective.
    [[nodiscard]] static int evaluateBoard(const Board& board, Cell sideToMove) noexcept;

private:
    struct AxisAnalysis {
        LineShape shape = LineShape::None;
        Move winningExtension{};
    };

    struct LineTotals {
        int score = 0;
        int fives = 0;
        int openFours = 0;
        int halfFours = 0;
        int openThrees = 0;
    };

    [[nodiscard]] static AxisAnalysis analyzeAxis(
        const Board& board, int x, int y, int dx, int dy, Cell color
    ) noexcept;

    static void scoreLineSegment(
        const Cell* line, int length, Cell color, LineTotals& totals
    ) noexcept;
};

} // namespace gomoku

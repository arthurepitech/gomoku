#include "gomoku/vcf.hpp"

#include "gomoku/evaluator.hpp"

#include <algorithm>
#include <vector>

namespace gomoku {

namespace {

struct ForcingMove {
    Move attack{};
    Move defense{};
    int priority = 0;
};

} // namespace

bool VcfSolver::isExpired(
    std::chrono::steady_clock::time_point deadline, std::uint64_t maxNodes
) const noexcept {
    if (nodes_ >= maxNodes) {
        return true;
    }
    if ((nodes_ & 127U) == 0U && std::chrono::steady_clock::now() >= deadline) {
        return true;
    }
    return false;
}

VcfResult VcfSolver::solve(
    Board& board,
    Cell attacker,
    int maxDepth,
    std::chrono::steady_clock::time_point deadline,
    std::uint64_t maxNodes
) {
    VcfResult result{};
    nodes_ = 0;
    aborted_ = false;
    failedHashes_.clear();
    failedHashes_.reserve(4096);

    std::vector<Move> line;
    line.reserve(static_cast<std::size_t>(maxDepth + 2));

    if (search(board, attacker, maxDepth, line, deadline, maxNodes) && !line.empty()) {
        result.found = true;
        result.firstMove = line.front();
        result.line = std::move(line);
    }
    result.nodes = nodes_;
    return result;
}

bool VcfSolver::search(
    Board& board,
    Cell attacker,
    int depthLeft,
    std::vector<Move>& line,
    std::chrono::steady_clock::time_point deadline,
    std::uint64_t maxNodes
) {
    ++nodes_;
    if (aborted_ || isExpired(deadline, maxNodes)) {
        aborted_ = true;
        return false;
    }
    if (failedHashes_.contains(board.hash())) {
        return false;
    }

    const Cell defender = opponentOf(attacker);
    std::vector<Move> candidates;
    candidates.reserve(128);
    board.collectCandidates(candidates);

    Move defenderWinMove{};
    int defenderWinCount = 0;
    std::vector<ForcingMove> forcing;
    forcing.reserve(24);

    for (const Move& m : candidates) {
        const PointEvaluation atk = Evaluator::evaluateMove(board, m.x, m.y, attacker);
        if (atk.isImmediateWin()) {
            line.push_back(m);
            return true;
        }
        const PointEvaluation def = Evaluator::evaluateMove(board, m.x, m.y, defender);
        if (def.isImmediateWin()) {
            ++defenderWinCount;
            defenderWinMove = m;
        }
        if (depthLeft > 0) {
            if (atk.isUnstoppableFour()) {
                forcing.push_back(ForcingMove{m, Move{-1, -1}, 1'000'000 + atk.score});
            } else if (atk.halfFour >= 1 && atk.forcedDefense.isValid()) {
                forcing.push_back(ForcingMove{m, atk.forcedDefense, atk.score});
            }
        }
    }

    // Opponent has two immediate winning threats: no single move can save attacker.
    if (defenderWinCount >= 2) {
        failedHashes_.insert(board.hash());
        return false;
    }

    // If opponent has one immediate 5-in-a-row threat, attacker MUST block it;
    // VCF can only continue if that blocking move itself creates a four!
    if (defenderWinCount == 1) {
        if (depthLeft <= 0) {
            return false;
        }
        const PointEvaluation blockEval =
            Evaluator::evaluateMove(board, defenderWinMove.x, defenderWinMove.y, attacker);
        if (blockEval.isUnstoppableFour()) {
            line.push_back(defenderWinMove);
            return true;
        }
        if (blockEval.halfFour == 0 || !blockEval.forcedDefense.isValid()) {
            failedHashes_.insert(board.hash());
            return false;
        }
        forcing.clear();
        forcing.push_back(ForcingMove{defenderWinMove, blockEval.forcedDefense, blockEval.score});
    }

    if (depthLeft <= 0 || forcing.empty()) {
        return false;
    }

    std::sort(forcing.begin(), forcing.end(), [](const ForcingMove& a, const ForcingMove& b) {
        return a.priority > b.priority;
    });

    for (const ForcingMove& fm : forcing) {
        // An unstoppable open four or double four wins on the very next turn (unless defender
        // already had an immediate five, handled above).
        if (!fm.defense.isValid()) {
            line.push_back(fm.attack);
            return true;
        }

        if (!board.place(fm.attack.x, fm.attack.y, attacker)) {
            continue;
        }

        // If defender's forced reply simultaneously completes 5 for defender, this line fails.
        const bool defenderWinsOnReply =
            board.isWinningMove(fm.defense.x, fm.defense.y, defender);
        if (!defenderWinsOnReply && board.place(fm.defense.x, fm.defense.y, defender)) {
            std::vector<Move> subLine;
            if (search(board, attacker, depthLeft - 2, subLine, deadline, maxNodes)) {
                board.undo();
                board.undo();
                line.push_back(fm.attack);
                line.push_back(fm.defense);
                line.insert(line.end(), subLine.begin(), subLine.end());
                return true;
            }
            board.undo();
        }
        board.undo();

        if (aborted_) {
            return false;
        }
    }

    if (!aborted_ && failedHashes_.size() < 65'536) {
        failedHashes_.insert(board.hash());
    }
    return false;
}

} // namespace gomoku

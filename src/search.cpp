#include "gomoku/search.hpp"

#include "gomoku/evaluator.hpp"

#include <algorithm>
#include <cmath>
#include <limits>

namespace gomoku {

namespace {

constexpr int kRootBranchLimit = 24;
constexpr int kInnerBranchLimit = 14;
constexpr int kDeepBranchLimit = 10;

std::uint64_t sideHash(std::uint64_t boardHash, Cell sideToMove) noexcept {
    constexpr std::uint64_t kSideSalt = 0xa5d3c7b19e8f6421ULL;
    return sideToMove == Cell::Me ? boardHash : (boardHash ^ kSideSalt);
}

int toTTScore(int score, int ply) noexcept {
    if (score > kMateThreshold) {
        return score + ply;
    }
    if (score < -kMateThreshold) {
        return score - ply;
    }
    return score;
}

int fromTTScore(int score, int ply) noexcept {
    if (score > kMateThreshold) {
        return score - ply;
    }
    if (score < -kMateThreshold) {
        return score + ply;
    }
    return score;
}

} // namespace

SearchEngine::SearchEngine(std::size_t ttBytes) : tt_(ttBytes) {
    clearState();
}

void SearchEngine::clearState() {
    tt_.clear();
    for (auto& pair : killers_) {
        pair = {-1, -1};
    }
    for (auto& row : history_) {
        row.fill(0);
    }
}

void SearchEngine::setMemoryBudget(std::size_t maxMemoryBytes) {
    // Keep at least 16 MB for process overhead/stack so total RSS stays well below limit.
    constexpr std::size_t kOverheadBytes = 16ULL * 1024ULL * 1024ULL;
    constexpr std::size_t kHardMaxTTBytes = 24ULL * 1024ULL * 1024ULL;
    std::size_t target = 16ULL * 1024ULL * 1024ULL;
    if (maxMemoryBytes > kOverheadBytes) {
        target = std::min(kHardMaxTTBytes, (maxMemoryBytes - kOverheadBytes) / 2U);
    } else if (maxMemoryBytes > 0) {
        target = std::max<std::size_t>(64ULL * 1024ULL, maxMemoryBytes / 4U);
    }
    tt_.resize(target);
}

int SearchEngine::computeTimeBudgetMs(const SearchLimits& limits) const noexcept {
    int turnMs = limits.timeoutTurnMs > 0 ? limits.timeoutTurnMs : 5000;
    // Hard subject rule: never exceed 5000 ms per move; keep a safety buffer for I/O and jitter.
    turnMs = std::min(turnMs, 5000);

    if (limits.timeLeftMs > 0) {
        // Reserve enough time for ~25 remaining moves in long matches.
        const int matchShare = std::max(50, limits.timeLeftMs / 25);
        turnMs = std::min(turnMs, matchShare);
    }

    if (turnMs >= 400) {
        return turnMs - 180;
    }
    if (turnMs >= 100) {
        return (turnMs * 80) / 100;
    }
    return std::max(10, turnMs - 10);
}

bool SearchEngine::shouldStop() noexcept {
    if (stopped_) {
        return true;
    }
    if ((nodes_ & 1023U) == 0U && std::chrono::steady_clock::now() >= hardDeadline_) {
        stopped_ = true;
        return true;
    }
    return false;
}

void SearchEngine::generateOrderedMoves(
    const Board& board,
    Cell sideToMove,
    int ply,
    int ttBestMoveIdx,
    std::vector<OrderedMove>& out
) const {
    std::vector<Move> raw;
    raw.reserve(128);
    board.collectCandidates(raw);

    out.clear();
    out.reserve(raw.size());

    const std::size_t colorIdx = sideToMove == Cell::Me ? 0U : 1U;
    const int killer0 = ply < kMaxPly ? killers_[static_cast<std::size_t>(ply)][0] : -1;
    const int killer1 = ply < kMaxPly ? killers_[static_cast<std::size_t>(ply)][1] : -1;

    for (const Move& m : raw) {
        const int idx = board.indexOf(m.x, m.y);
        int prio = Evaluator::movePriority(board, m.x, m.y, sideToMove);
        if (idx == ttBestMoveIdx) {
            prio += 50'000'000;
        } else if (idx == killer0) {
            prio += 80'000;
        } else if (idx == killer1) {
            prio += 40'000;
        }
        prio += history_[colorIdx][static_cast<std::size_t>(idx)] / 4;
        out.push_back(OrderedMove{m, prio});
    }

    std::sort(out.begin(), out.end(), [](const OrderedMove& a, const OrderedMove& b) {
        return a.priority > b.priority;
    });
}

int SearchEngine::negamax(
    Board& board,
    int depth,
    int ply,
    int alpha,
    int beta,
    Cell sideToMove,
    std::vector<Move>& pvOut
) {
    pvOut.clear();
    ++nodes_;
    if (shouldStop()) {
        return 0;
    }

    if (board.isFull()) {
        return 0;
    }

    const int origAlpha = alpha;
    const std::uint64_t key = sideHash(board.hash(), sideToMove);
    int ttBestMoveIdx = -1;

    if (const TTEntry* entry = tt_.probe(key)) {
        ++ttHits_;
        ttBestMoveIdx = entry->bestMoveIdx;
        if (ply > 0 && static_cast<int>(entry->depth) >= depth) {
            const int ttScore = fromTTScore(entry->score, ply);
            if (entry->flag == BoundFlag::Exact) {
                return ttScore;
            }
            if (entry->flag == BoundFlag::Lower) {
                alpha = std::max(alpha, ttScore);
            } else if (entry->flag == BoundFlag::Upper) {
                beta = std::min(beta, ttScore);
            }
            if (alpha >= beta) {
                return ttScore;
            }
        }
    }

    if (depth <= 0 || ply >= kMaxPly - 1) {
        return Evaluator::evaluateBoard(board, sideToMove);
    }

    std::vector<OrderedMove> moves;
    generateOrderedMoves(board, sideToMove, ply, ttBestMoveIdx, moves);
    if (moves.empty()) {
        return 0;
    }

    // Immediate winning move at this node.
    if (board.isWinningMove(moves.front().move.x, moves.front().move.y, sideToMove)) {
        pvOut.push_back(moves.front().move);
        return kMateScore - ply;
    }

    // If opponent has immediate winning move(s), only consider forced blocking cells.
    const Cell opp = opponentOf(sideToMove);
    std::vector<OrderedMove> forcedBlocks;
    for (const auto& om : moves) {
        if (board.isWinningMove(om.move.x, om.move.y, opp)) {
            forcedBlocks.push_back(om);
        }
    }
    if (!forcedBlocks.empty()) {
        moves = std::move(forcedBlocks);
    } else {
        const std::size_t limit = static_cast<std::size_t>(
            ply == 0 ? kRootBranchLimit : (depth >= 4 ? kInnerBranchLimit : kDeepBranchLimit)
        );
        if (moves.size() > limit) {
            moves.resize(limit);
        }
    }

    int bestScore = -kInfScore;
    Move bestMove = moves.front().move;
    std::vector<Move> childPv;
    childPv.reserve(static_cast<std::size_t>(depth));

    for (std::size_t i = 0; i < moves.size(); ++i) {
        const Move m = moves[i].move;
        board.place(m.x, m.y, sideToMove);

        int score = 0;
        if (i == 0) {
            score = -negamax(board, depth - 1, ply + 1, -beta, -alpha, opp, childPv);
        } else {
            // Principal Variation Search: zero-window scout search, re-search if it improves alpha.
            score = -negamax(board, depth - 1, ply + 1, -alpha - 1, -alpha, opp, childPv);
            if (!stopped_ && score > alpha && score < beta) {
                score = -negamax(board, depth - 1, ply + 1, -beta, -alpha, opp, childPv);
            }
        }

        board.undo();

        if (stopped_) {
            return 0;
        }

        if (score > bestScore) {
            bestScore = score;
            bestMove = m;
            pvOut.clear();
            pvOut.push_back(m);
            pvOut.insert(pvOut.end(), childPv.begin(), childPv.end());
        }

        if (score > alpha) {
            alpha = score;
        }

        if (alpha >= beta) {
            const int moveIdx = board.indexOf(m.x, m.y);
            if (ply < kMaxPly) {
                if (killers_[static_cast<std::size_t>(ply)][0] != moveIdx) {
                    killers_[static_cast<std::size_t>(ply)][1] = killers_[static_cast<std::size_t>(ply)][0];
                    killers_[static_cast<std::size_t>(ply)][0] = moveIdx;
                }
            }
            const std::size_t colorIdx = sideToMove == Cell::Me ? 0U : 1U;
            auto& hist = history_[colorIdx][static_cast<std::size_t>(moveIdx)];
            hist = std::min(1'000'000, hist + depth * depth * 32);
            break;
        }
    }

    BoundFlag flag = BoundFlag::Exact;
    if (bestScore <= origAlpha) {
        flag = BoundFlag::Upper;
    } else if (bestScore >= beta) {
        flag = BoundFlag::Lower;
    }

    const int bestIdx = bestMove.isValid() ? board.indexOf(bestMove.x, bestMove.y) : -1;
    tt_.store(key, depth, toTTScore(bestScore, ply), flag, bestIdx);
    return bestScore;
}

SearchResult SearchEngine::findBestMove(Board& board, Cell sideToMove, const SearchLimits& limits) {
    SearchResult result{};
    startTime_ = std::chrono::steady_clock::now();
    const int budgetMs = computeTimeBudgetMs(limits);
    hardDeadline_ = startTime_ + std::chrono::milliseconds(budgetMs);
    const auto softDeadline = startTime_ + std::chrono::milliseconds((budgetMs * 60) / 100);

    nodes_ = 0;
    ttHits_ = 0;
    stopped_ = false;
    tt_.nextGeneration();

    // Decay history table slightly between moves to keep recent tactical relevance.
    for (auto& row : history_) {
        for (int& v : row) {
            v >>= 1;
        }
    }
    for (auto& pair : killers_) {
        pair = {-1, -1};
    }

    auto finalize = [&](SearchResult& r) -> SearchResult {
        const auto elapsed = std::chrono::duration_cast<std::chrono::milliseconds>(
            std::chrono::steady_clock::now() - startTime_
        );
        r.elapsedMs = static_cast<int>(elapsed.count());
        r.nodes = nodes_;
        r.ttHits = ttHits_;
        r.timedOut = stopped_;
        if (!r.bestMove.isValid() || !board.isCellEmpty(r.bestMove.x, r.bestMove.y)) {
            r.bestMove = board.firstEmptyCell();
        }
        return r;
    };

    if (board.isFull()) {
        return finalize(result);
    }

    // Opening move on empty board: exact center.
    if (board.isEmpty()) {
        const Move center{board.size() / 2, board.size() / 2};
        result.bestMove = center;
        result.depth = 1;
        result.pv = {center};
        result.candidates.push_back(CandidateScore{center, 100});
        return finalize(result);
    }

    std::vector<OrderedMove> rootMoves;
    generateOrderedMoves(board, sideToMove, 0, -1, rootMoves);
    if (rootMoves.empty()) {
        result.bestMove = board.firstEmptyCell();
        return finalize(result);
    }

    // Record top static candidates for UI heatmap telemetry.
    const std::size_t heatCount = std::min<std::size_t>(rootMoves.size(), 16U);
    result.candidates.reserve(heatCount);
    for (std::size_t i = 0; i < heatCount; ++i) {
        result.candidates.push_back(CandidateScore{rootMoves[i].move, rootMoves[i].priority});
    }

    // 1. Immediate winning move (5 in a row).
    for (const auto& om : rootMoves) {
        if (board.isWinningMove(om.move.x, om.move.y, sideToMove)) {
            result.bestMove = om.move;
            result.score = kMateScore;
            result.depth = 1;
            result.pv = {om.move};
            nodes_ += 1;
            return finalize(result);
        }
    }

    // 2. Immediate forced block (opponent has 4 in a row threatening 5 next move).
    const Cell opp = opponentOf(sideToMove);
    std::vector<OrderedMove> mustBlock;
    for (const auto& om : rootMoves) {
        if (board.isWinningMove(om.move.x, om.move.y, opp)) {
            mustBlock.push_back(om);
        }
    }
    if (mustBlock.size() == 1) {
        result.bestMove = mustBlock.front().move;
        result.score = Evaluator::movePriority(board, result.bestMove.x, result.bestMove.y, sideToMove);
        result.depth = 1;
        result.pv = {result.bestMove};
        nodes_ += 1;
        return finalize(result);
    }

    // 3. Dedicated VCF (Victory by Continuous Four) solver for forced mate.
    if (limits.enableVcf && mustBlock.empty()) {
        const int vcfBudgetMs = std::clamp(budgetMs / 4, 15, 250);
        const auto vcfDeadline = std::min(
            hardDeadline_, std::chrono::steady_clock::now() + std::chrono::milliseconds(vcfBudgetMs)
        );
        const VcfResult vcfRes = vcf_.solve(board, sideToMove, 14, vcfDeadline, 45'000);
        nodes_ += vcfRes.nodes;
        if (vcfRes.found && vcfRes.firstMove.isValid()) {
            result.bestMove = vcfRes.firstMove;
            result.score = kMateScore - static_cast<int>(vcfRes.line.size());
            result.depth = static_cast<int>(vcfRes.line.size());
            result.isVcf = true;
            result.pv = vcfRes.line;
            return finalize(result);
        }
    }

    // 4. Defensive VCF awareness: if opponent has a forced VCF win, restrict candidates
    //    to moves that actually neutralize opponent's VCF!
    std::vector<OrderedMove> activeRootMoves = mustBlock.empty() ? rootMoves : mustBlock;
    if (limits.enableVcf && mustBlock.empty() && activeRootMoves.size() > 1) {
        const int defBudgetMs = std::clamp(budgetMs / 8, 10, 120);
        const auto defCheckDeadline = std::min(
            hardDeadline_, std::chrono::steady_clock::now() + std::chrono::milliseconds(defBudgetMs)
        );
        const VcfResult oppVcf = vcf_.solve(board, opp, 10, defCheckDeadline, 15'000);
        nodes_ += oppVcf.nodes;
        if (oppVcf.found) {
            std::vector<OrderedMove> safeMoves;
            const std::size_t testCount = std::min<std::size_t>(activeRootMoves.size(), 16U);
            const auto perMoveDeadline = std::min(
                hardDeadline_,
                std::chrono::steady_clock::now() + std::chrono::milliseconds(std::clamp(budgetMs / 4, 20, 250))
            );
            for (std::size_t i = 0; i < testCount; ++i) {
                if (std::chrono::steady_clock::now() >= perMoveDeadline) {
                    break;
                }
                const Move m = activeRootMoves[i].move;
                board.place(m.x, m.y, sideToMove);
                const VcfResult replyVcf = vcf_.solve(board, opp, 10, perMoveDeadline, 8'000);
                nodes_ += replyVcf.nodes;
                board.undo();
                if (!replyVcf.found) {
                    safeMoves.push_back(activeRootMoves[i]);
                }
            }
            if (!safeMoves.empty()) {
                activeRootMoves = std::move(safeMoves);
            }
        }
    }

    if (activeRootMoves.size() > static_cast<std::size_t>(kRootBranchLimit)) {
        activeRootMoves.resize(static_cast<std::size_t>(kRootBranchLimit));
    }

    // Default fallback is always the highest-priority legal move.
    result.bestMove = activeRootMoves.front().move;
    result.pv = {result.bestMove};

    // 5. Iterative Deepening Negamax + PVS with Aspiration Windows.
    const int maxDepth = std::clamp(limits.maxDepth, 1, 16);
    int prevScore = 0;

    for (int depth = 1; depth <= maxDepth; ++depth) {
        if (depth > 1 && std::chrono::steady_clock::now() >= softDeadline) {
            break;
        }

        int alpha = -kInfScore;
        int beta = kInfScore;
        if (depth >= 4 && std::abs(prevScore) < kMateThreshold) {
            alpha = prevScore - 40'000;
            beta = prevScore + 40'000;
        }

        auto searchRoot = [&](int a, int b, Move& iterBest, int& iterScore, std::vector<Move>& iterPv) {
            iterScore = -kInfScore;
            iterBest = activeRootMoves.front().move;
            iterPv.clear();
            std::vector<Move> childPv;
            childPv.reserve(static_cast<std::size_t>(depth));

            for (std::size_t i = 0; i < activeRootMoves.size(); ++i) {
                const Move m = activeRootMoves[i].move;
                board.place(m.x, m.y, sideToMove);

                int sc = 0;
                if (i == 0) {
                    sc = -negamax(board, depth - 1, 1, -b, -a, opp, childPv);
                } else {
                    sc = -negamax(board, depth - 1, 1, -a - 1, -a, opp, childPv);
                    if (!stopped_ && sc > a && sc < b) {
                        sc = -negamax(board, depth - 1, 1, -b, -a, opp, childPv);
                    }
                }
                board.undo();

                if (stopped_) {
                    return;
                }

                if (sc > iterScore) {
                    iterScore = sc;
                    iterBest = m;
                    iterPv.clear();
                    iterPv.push_back(m);
                    iterPv.insert(iterPv.end(), childPv.begin(), childPv.end());
                }
                if (sc > a) {
                    a = sc;
                }
                if (a >= b) {
                    break;
                }
            }
        };

        Move iterBest{};
        int iterScore = 0;
        std::vector<Move> iterPv;
        searchRoot(alpha, beta, iterBest, iterScore, iterPv);

        // Aspiration window fail-low / fail-high re-search with full window.
        if (!stopped_ && (iterScore <= alpha || iterScore >= beta) &&
            (alpha > -kInfScore || beta < kInfScore)) {
            searchRoot(-kInfScore, kInfScore, iterBest, iterScore, iterPv);
        }

        if (stopped_) {
            break;
        }

        result.bestMove = iterBest;
        result.score = iterScore;
        result.depth = depth;
        result.pv = std::move(iterPv);
        prevScore = iterScore;

        // Reorder best move to front for next iteration's PVS cutoffs.
        auto it = std::find_if(activeRootMoves.begin(), activeRootMoves.end(), [&](const OrderedMove& om) {
            return om.move == iterBest;
        });
        if (it != activeRootMoves.end() && it != activeRootMoves.begin()) {
            std::rotate(activeRootMoves.begin(), it, std::next(it));
        }

        // Forced win found: no need to waste extra time.
        if (iterScore >= kMateThreshold) {
            break;
        }
    }

    return finalize(result);
}

} // namespace gomoku

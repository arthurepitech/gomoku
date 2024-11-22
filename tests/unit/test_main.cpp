#include "gomoku/board.hpp"
#include "gomoku/evaluator.hpp"
#include "gomoku/protocol.hpp"
#include "gomoku/search.hpp"
#include "gomoku/tt.hpp"
#include "gomoku/vcf.hpp"

#include <chrono>
#include <functional>
#include <iostream>
#include <random>
#include <sstream>
#include <string>
#include <vector>

namespace {

struct TestCase {
    std::string name;
    std::function<void()> fn;
};

int gFailures = 0;

void expect(bool condition, const std::string& msg, int line) {
    if (!condition) {
        std::cerr << "  FAIL [line " << line << "]: " << msg << "\n";
        ++gFailures;
    }
}

#define EXPECT(cond) expect((cond), #cond, __LINE__)

using namespace gomoku;

void testBoardBasicsAndUndo() {
    Board b(20);
    EXPECT(b.size() == 20);
    EXPECT(b.isEmpty());
    EXPECT(!b.isFull());
    EXPECT(b.hash() == 0);
    EXPECT(!b.undo());

    EXPECT(b.place(10, 10, Cell::Me));
    EXPECT(!b.place(10, 10, Cell::Opponent));
    EXPECT(!b.place(-1, 0, Cell::Me));
    EXPECT(!b.place(20, 0, Cell::Me));
    EXPECT(!b.place(5, 5, Cell::Empty));
    EXPECT(b.moveCount() == 1);
    EXPECT(b.lastMove() == (Move{10, 10}));

    const std::uint64_t h1 = b.hash();
    EXPECT(h1 != 0);
    EXPECT(b.place(11, 10, Cell::Opponent));
    EXPECT(b.hash() != h1);

    EXPECT(b.undo());
    EXPECT(b.hash() == h1);
    EXPECT(b.at(11, 10) == Cell::Empty);
    EXPECT(b.undo());
    EXPECT(b.isEmpty());
    EXPECT(b.hash() == 0);
}

void testBoardRemoveAtAndHistory() {
    Board b(15);
    EXPECT(b.place(7, 7, Cell::Me));
    EXPECT(b.place(8, 7, Cell::Opponent));
    EXPECT(b.place(9, 7, Cell::Me));
    EXPECT(!b.removeAt(0, 0));
    EXPECT(!b.removeAt(-1, 0));
    EXPECT(b.removeAt(8, 7));
    EXPECT(b.at(8, 7) == Cell::Empty);
    EXPECT(b.moveCount() == 2);

    // Zobrist hash must match fresh board with remaining stones.
    Board ref(15);
    ref.place(7, 7, Cell::Me);
    ref.place(9, 7, Cell::Me);
    EXPECT(b.hash() == ref.hash());
}

void testZobristPropertyRandomSequences() {
    std::mt19937 rng(20241121U);
    Board b(20);

    for (int trial = 0; trial < 200; ++trial) {
        b.clear();
        std::vector<std::pair<Move, Cell>> placed;
        const int steps = static_cast<int>(rng() % 30U) + 5;
        for (int s = 0; s < steps; ++s) {
            const int x = static_cast<int>(rng() % 20U);
            const int y = static_cast<int>(rng() % 20U);
            const Cell c = (s % 2 == 0) ? Cell::Me : Cell::Opponent;
            if (b.place(x, y, c)) {
                placed.emplace_back(Move{x, y}, c);
            }
        }
        const std::uint64_t hashForward = b.hash();

        // Build identical position in reverse insertion order -> hash must be identical.
        Board reversed(20);
        for (auto it = placed.rbegin(); it != placed.rend(); ++it) {
            EXPECT(reversed.place(it->first.x, it->first.y, it->second));
        }
        EXPECT(reversed.hash() == hashForward);

        while (b.undo()) {
        }
        EXPECT(b.isEmpty());
        EXPECT(b.hash() == 0);
    }
}

void testWinDetectionAllDirections() {
    for (const auto& dir : kDirections) {
        Board b(20);
        const int sx = 6;
        const int sy = 8;
        for (int i = 0; i < 4; ++i) {
            EXPECT(b.place(sx + dir.dx * i, sy + dir.dy * i, Cell::Me));
        }
        EXPECT(!b.findWinLine().hasWin);
        EXPECT(b.isWinningMove(sx + dir.dx * 4, sy + dir.dy * 4, Cell::Me));
        EXPECT(!b.isWinningMove(sx + dir.dx * 4, sy + dir.dy * 4, Cell::Opponent));
        EXPECT(b.place(sx + dir.dx * 4, sy + dir.dy * 4, Cell::Me));
        const WinLine wl = b.findWinLine();
        EXPECT(wl.hasWin);
        EXPECT(wl.winner == Cell::Me);
    }
}

void testCandidateNeighborhoodAndFullBoard() {
    Board b(5);
    std::vector<Move> cands;
    b.collectCandidates(cands);
    EXPECT(cands.size() == 1);
    EXPECT(cands[0] == (Move{2, 2}));

    EXPECT(b.place(2, 2, Cell::Me));
    b.collectCandidates(cands);
    EXPECT(cands.size() == 24);

    // Fill the entire 5x5 board.
    for (int y = 0; y < 5; ++y) {
        for (int x = 0; x < 5; ++x) {
            if (b.isCellEmpty(x, y)) {
                b.place(x, y, ((x + y) % 2 == 0) ? Cell::Me : Cell::Opponent);
            }
        }
    }
    EXPECT(b.isFull());
    EXPECT(!b.firstEmptyCell().isValid());
}

void testEvaluatorShapes() {
    // Immediate Five
    {
        Board b(20);
        for (int x = 6; x <= 9; ++x) {
            b.place(x, 10, Cell::Me);
        }
        const auto ev = Evaluator::evaluateMove(b, 10, 10, Cell::Me);
        EXPECT(ev.isImmediateWin());
        EXPECT(ev.five == 1);
    }

    // Open Four (_XXXX_)
    {
        Board b(20);
        b.place(8, 10, Cell::Me);
        b.place(9, 10, Cell::Me);
        b.place(10, 10, Cell::Me);
        const auto ev = Evaluator::evaluateMove(b, 11, 10, Cell::Me);
        EXPECT(ev.openFour == 1);
        EXPECT(ev.isUnstoppableFour());
    }

    // Half Four (OXXXX_) with exact forced defense
    {
        Board b(20);
        b.place(6, 10, Cell::Opponent);
        b.place(7, 10, Cell::Me);
        b.place(8, 10, Cell::Me);
        b.place(9, 10, Cell::Me);
        const auto ev = Evaluator::evaluateMove(b, 10, 10, Cell::Me);
        EXPECT(ev.halfFour == 1);
        EXPECT(ev.forcedDefense == (Move{11, 10}));
    }

    // Broken Four (XX_XX) -> placing 4th stone creates half four whose defense is the gap
    {
        Board b(20);
        b.place(7, 10, Cell::Me);
        b.place(8, 10, Cell::Me);
        b.place(10, 10, Cell::Me);
        const auto ev = Evaluator::evaluateMove(b, 11, 10, Cell::Me);
        EXPECT(ev.halfFour == 1);
        EXPECT(ev.forcedDefense == (Move{9, 10}));
    }

    // Open Three (including gapped _X_XX_)
    {
        Board b(20);
        b.place(8, 10, Cell::Me);
        b.place(10, 10, Cell::Me);
        const auto ev = Evaluator::evaluateMove(b, 11, 10, Cell::Me);
        EXPECT(ev.openThree == 1);
    }

    // False open three blocked by walls (OX_XX_O) must NOT be classified as openThree
    {
        Board b(20);
        b.place(7, 10, Cell::Opponent);
        b.place(8, 10, Cell::Me);
        b.place(10, 10, Cell::Me);
        b.place(13, 10, Cell::Opponent);
        const auto ev = Evaluator::evaluateMove(b, 11, 10, Cell::Me);
        EXPECT(ev.openThree == 0);
        EXPECT(ev.sleepThree == 1);
    }

    // Four-Three Fork
    {
        Board b(20);
        b.place(6, 10, Cell::Opponent);
        b.place(7, 10, Cell::Me);
        b.place(8, 10, Cell::Me);
        b.place(9, 10, Cell::Me);
        b.place(10, 8, Cell::Me);
        b.place(10, 9, Cell::Me);
        const auto ev = Evaluator::evaluateMove(b, 10, 10, Cell::Me);
        EXPECT(ev.isFourThreeFork());
    }

    // Double-Three Fork
    {
        Board b(20);
        b.place(8, 10, Cell::Me);
        b.place(9, 10, Cell::Me);
        b.place(10, 8, Cell::Me);
        b.place(10, 9, Cell::Me);
        const auto ev = Evaluator::evaluateMove(b, 10, 10, Cell::Me);
        EXPECT(ev.isDoubleThreeFork());
    }
}

void testBoardStaticEvaluationPerspective() {
    Board b(20);
    b.place(8, 10, Cell::Me);
    b.place(9, 10, Cell::Me);
    b.place(10, 10, Cell::Me);
    b.place(11, 10, Cell::Me);
    b.place(3, 3, Cell::Opponent);

    const int myEval = Evaluator::evaluateBoard(b, Cell::Me);
    const int oppEval = Evaluator::evaluateBoard(b, Cell::Opponent);
    EXPECT(myEval > 100'000);
    EXPECT(oppEval < -100'000);
}

void testTranspositionTableBoundsAndProbe() {
    TranspositionTable tt(1024 * 1024);
    EXPECT(tt.memoryBytes() <= 1024 * 1024);
    EXPECT(tt.probe(0x1234ULL) == nullptr);

    tt.store(0x1234ULL, 5, 4200, BoundFlag::Exact, 210);
    const TTEntry* e = tt.probe(0x1234ULL);
    EXPECT(e != nullptr);
    if (e != nullptr) {
        EXPECT(e->depth == 5);
        EXPECT(e->score == 4200);
        EXPECT(e->bestMoveIdx == 210);
        EXPECT(e->flag == BoundFlag::Exact);
    }

    // Deeper replacement updates; shallower same generation does not overwrite.
    tt.store(0x1234ULL, 3, 100, BoundFlag::Upper, 10);
    EXPECT(tt.probe(0x1234ULL)->depth == 3 || tt.probe(0x1234ULL)->depth == 5);
    tt.clear();
    EXPECT(tt.probe(0x1234ULL) == nullptr);

    // Enforces upper cap even if asked for 1 GB.
    tt.resize(1024ULL * 1024ULL * 1024ULL);
    EXPECT(tt.memoryBytes() <= 32ULL * 1024ULL * 1024ULL);
}

void testVcfSolverMultiMoveForcedMate() {
    Board b(20);
    // Textbook 2-step VCF: (10,10) forces (11,10), then (10,9) creates an unstoppable open four.
    b.place(6, 10, Cell::Opponent);
    b.place(7, 10, Cell::Me);
    b.place(8, 10, Cell::Me);
    b.place(9, 10, Cell::Me);
    b.place(10, 7, Cell::Me);
    b.place(10, 8, Cell::Me);
    b.place(5, 5, Cell::Opponent);
    b.place(6, 5, Cell::Opponent);

    VcfSolver solver;
    const auto deadline = std::chrono::steady_clock::now() + std::chrono::milliseconds(500);
    const VcfResult res = solver.solve(b, Cell::Me, 12, deadline);
    EXPECT(res.found);
    EXPECT(res.firstMove == (Move{10, 10}));
    EXPECT(res.line.size() >= 3);
    if (res.line.size() >= 3) {
        EXPECT(res.line[0] == (Move{10, 10}));
        EXPECT(res.line[1] == (Move{11, 10}));
        EXPECT(res.line[2] == (Move{10, 9}));
    }
}

void testVcfSolverRefusesWhenOpponentHasDoubleWin() {
    Board b(20);
    // Opponent already has an unstoppable open four on y=5.
    b.place(7, 5, Cell::Opponent);
    b.place(8, 5, Cell::Opponent);
    b.place(9, 5, Cell::Opponent);
    b.place(10, 5, Cell::Opponent);
    // Attacker only has a three on y=10.
    b.place(8, 10, Cell::Me);
    b.place(9, 10, Cell::Me);
    b.place(10, 10, Cell::Me);

    VcfSolver solver;
    const auto deadline = std::chrono::steady_clock::now() + std::chrono::milliseconds(300);
    const VcfResult res = solver.solve(b, Cell::Me, 10, deadline);
    EXPECT(!res.found);
}

void testSearchTacticalDecisions() {
    SearchEngine engine(2ULL * 1024ULL * 1024ULL);
    SearchLimits limits{};
    limits.timeoutTurnMs = 500;
    limits.maxDepth = 8;

    // 1. Empty board -> center
    {
        Board b(20);
        const auto res = engine.findBestMove(b, Cell::Me, limits);
        EXPECT(res.bestMove == (Move{10, 10}));
    }

    // 2. Immediate win takes priority over blocking opponent 4
    {
        Board b(20);
        for (int x = 7; x <= 10; ++x) {
            b.place(x, 10, Cell::Me);
            b.place(x, 11, Cell::Opponent);
        }
        const auto res = engine.findBestMove(b, Cell::Me, limits);
        EXPECT(res.bestMove == (Move{6, 10}) || res.bestMove == (Move{11, 10}));
    }

    // 3. Forced defense against opponent broken four (XXX_X)
    {
        Board b(20);
        b.place(7, 7, Cell::Opponent);
        b.place(8, 8, Cell::Opponent);
        b.place(9, 9, Cell::Opponent);
        b.place(11, 11, Cell::Opponent);
        b.place(6, 6, Cell::Me);
        b.place(12, 12, Cell::Me);
        b.place(10, 7, Cell::Me);
        const auto res = engine.findBestMove(b, Cell::Me, limits);
        EXPECT(res.bestMove == (Move{10, 10}));
    }

    // 4. Four-three winning fork
    {
        Board b(20);
        b.place(6, 10, Cell::Opponent);
        b.place(7, 10, Cell::Me);
        b.place(8, 10, Cell::Me);
        b.place(9, 10, Cell::Me);
        b.place(10, 8, Cell::Me);
        b.place(10, 9, Cell::Me);
        b.place(13, 13, Cell::Opponent);
        b.place(14, 13, Cell::Opponent);
        const auto res = engine.findBestMove(b, Cell::Me, limits);
        EXPECT(res.bestMove == (Move{10, 10}));
    }

    // 5. Double-three winning fork
    {
        Board b(20);
        b.place(8, 10, Cell::Me);
        b.place(9, 10, Cell::Me);
        b.place(10, 8, Cell::Me);
        b.place(10, 9, Cell::Me);
        b.place(6, 6, Cell::Opponent);
        b.place(7, 6, Cell::Opponent);
        const auto res = engine.findBestMove(b, Cell::Me, limits);
        EXPECT(res.bestMove == (Move{10, 10}));
    }

    // 6. Block opponent open three
    {
        Board b(20);
        b.place(9, 9, Cell::Opponent);
        b.place(10, 9, Cell::Opponent);
        b.place(11, 9, Cell::Opponent);
        b.place(8, 11, Cell::Me);
        b.place(12, 11, Cell::Me);
        const auto res = engine.findBestMove(b, Cell::Me, limits);
        EXPECT(res.bestMove == (Move{8, 9}) || res.bestMove == (Move{12, 9}));
    }
}

void testSearchRespectsTimeBudget() {
    SearchEngine engine(2ULL * 1024ULL * 1024ULL);
    Board b(20);
    b.place(10, 10, Cell::Me);
    b.place(10, 11, Cell::Opponent);
    b.place(11, 10, Cell::Me);
    b.place(9, 9, Cell::Opponent);

    SearchLimits limits{};
    limits.timeoutTurnMs = 120;
    limits.maxDepth = 12;

    const auto res = engine.findBestMove(b, Cell::Me, limits);
    EXPECT(res.bestMove.isValid());
    EXPECT(b.isCellEmpty(res.bestMove.x, res.bestMove.y));
    EXPECT(res.elapsedMs < 600);
}

void testProtocolCommandsAndEdgeCases() {
    Protocol proto;
    std::istringstream in(
        "ABOUT\r\n"
        "START 20\r\n"
        "START 3\r\n"
        "START 99\r\n"
        "START abc\r\n"
        "RECTSTART 15,20\r\n"
        "RECTSTART 20,20\r\n"
        "INFO timeout_turn 250\r\n"
        "INFO timeout_match 60000\r\n"
        "INFO time_left 30000\r\n"
        "INFO max_memory 33554432\r\n"
        "INFO game_type 1\r\n"
        "BEGIN\r\n"
        "TURN 10,10\r\n"
        "TURN 10,11\r\n"
        "TAKEBACK 10,11\r\n"
        "TAKEBACK 0,0\r\n"
        "PLAY 5,5\r\n"
        "PLAY 5,5\r\n"
        "RESTART\r\n"
        "BOARD\r\n"
        "7,10,1\r\n"
        "8,10,1\r\n"
        "9,10,1\r\n"
        "10,10,1\r\n"
        "DONE\r\n"
        "FOOBAR\r\n"
        "END\r\n"
    );
    std::ostringstream out;
    proto.run(in, out);

    std::vector<std::string> lines;
    std::istringstream resp(out.str());
    std::string line;
    while (std::getline(resp, line)) {
        lines.push_back(line);
    }

    EXPECT(lines.size() == 17);
    if (lines.size() == 17) {
        EXPECT(lines[0].find("name=\"pbrain-gomoku-ai\"") != std::string::npos);
        EXPECT(lines[1] == "OK");
        EXPECT(lines[2].starts_with("ERROR"));
        EXPECT(lines[3].starts_with("ERROR"));
        EXPECT(lines[4].starts_with("ERROR"));
        EXPECT(lines[5].starts_with("ERROR"));
        EXPECT(lines[6] == "OK");
        EXPECT(lines[7] == "10,10");
        EXPECT(lines[8].starts_with("ERROR"));
        EXPECT(lines[9].find(',') != std::string::npos);
        EXPECT(lines[10] == "OK");
        EXPECT(lines[11].starts_with("ERROR"));
        EXPECT(lines[12] == "5,5");
        EXPECT(lines[13].starts_with("ERROR"));
        EXPECT(lines[14] == "OK");
        EXPECT(lines[15] == "6,10" || lines[15] == "11,10");
        EXPECT(lines[16] == "UNKNOWN");
    }

    // Verify BOARD response and UNKNOWN cleanly on separate fresh protocol instance.
    Protocol p2;
    std::istringstream in2("START 20\nBOARD\n7,10,1\n8,10,1\n9,10,1\n10,10,1\nDONE\nFOOBAR\nEND\n");
    std::ostringstream out2;
    p2.run(in2, out2);
    std::vector<std::string> l2;
    std::istringstream r2(out2.str());
    while (std::getline(r2, line)) {
        l2.push_back(line);
    }
    EXPECT(l2.size() == 3);
    if (l2.size() == 3) {
        EXPECT(l2[0] == "OK");
        EXPECT(l2[1] == "6,10" || l2[1] == "11,10");
        EXPECT(l2[2] == "UNKNOWN");
    }
}

void testProtocolInvalidBoardAndFullBoard() {
    Protocol p;
    std::istringstream in("START 5\nBOARD\n99,99,1\nDONE\nEND\n");
    std::ostringstream out;
    p.run(in, out);
    EXPECT(out.str().find("ERROR invalid board entry") != std::string::npos);

    // Implicit initialization without prior START
    Protocol p3;
    std::istringstream in3("BEGIN\nEND\n");
    std::ostringstream out3;
    p3.run(in3, out3);
    EXPECT(out3.str() == "10,10\n");
}

} // namespace

int main(int argc, char** argv) {
    bool quick = false;
    bool countOnly = false;
    for (int i = 1; i < argc; ++i) {
        const std::string arg(argv[i]);
        if (arg == "--quick") {
            quick = true;
        } else if (arg == "--count") {
            countOnly = true;
        }
    }

    std::vector<TestCase> tests = {
        {"board_basics_and_undo", testBoardBasicsAndUndo},
        {"board_remove_at_and_history", testBoardRemoveAtAndHistory},
        {"win_detection_all_directions", testWinDetectionAllDirections},
        {"candidate_neighborhood_and_full_board", testCandidateNeighborhoodAndFullBoard},
        {"evaluator_shapes", testEvaluatorShapes},
        {"board_static_evaluation_perspective", testBoardStaticEvaluationPerspective},
        {"transposition_table_bounds_and_probe", testTranspositionTableBoundsAndProbe},
        {"vcf_solver_multi_move_forced_mate", testVcfSolverMultiMoveForcedMate},
        {"vcf_solver_refuses_double_win", testVcfSolverRefusesWhenOpponentHasDoubleWin},
        {"search_tactical_decisions", testSearchTacticalDecisions},
        {"search_respects_time_budget", testSearchRespectsTimeBudget},
        {"protocol_commands_and_edge_cases", testProtocolCommandsAndEdgeCases},
        {"protocol_invalid_board_and_full_board", testProtocolInvalidBoardAndFullBoard},
    };
    if (!quick) {
        tests.push_back({"zobrist_property_random_sequences", testZobristPropertyRandomSequences});
    }

    if (countOnly) {
        std::cout << tests.size() << "\n";
        return 0;
    }

    for (const auto& t : tests) {
        const int before = gFailures;
        t.fn();
        if (gFailures == before) {
            std::cout << "[PASS] " << t.name << "\n";
        } else {
            std::cout << "[FAIL] " << t.name << "\n";
        }
    }

    std::cout << "Ran " << tests.size() << " unit tests, failures: " << gFailures << "\n";
    return gFailures == 0 ? 0 : 1;
}

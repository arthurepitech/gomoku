#include "gomoku/board.hpp"
#include "gomoku/protocol.hpp"
#include "gomoku/search.hpp"
#include "gomoku/types.hpp"

#include <sstream>
#include <string>

namespace {

gomoku::Board gBoard(gomoku::kDefaultBoardSize);
// Smaller 4 MB TT in WebAssembly for fast browser instantiation & low memory footprint.
gomoku::SearchEngine gEngine(4ULL * 1024ULL * 1024ULL);
gomoku::SearchResult gLastSearch{};
gomoku::WinLine gLastWin{};

gomoku::Protocol gProtocol;
std::string gProtocolReply;

gomoku::Cell toCell(int player) noexcept {
    if (player == 1) {
        return gomoku::Cell::Me;
    }
    if (player == 2) {
        return gomoku::Cell::Opponent;
    }
    return gomoku::Cell::Empty;
}

int fromCell(gomoku::Cell cell) noexcept {
    if (cell == gomoku::Cell::Me) {
        return 1;
    }
    if (cell == gomoku::Cell::Opponent) {
        return 2;
    }
    return 0;
}

} // namespace

extern "C" {

void gomoku_init(int size) {
    gBoard.reset(size);
    gEngine.clearState();
    gLastSearch = gomoku::SearchResult{};
    gLastWin = gomoku::WinLine{};
}

void gomoku_reset(void) {
    gBoard.clear();
    gEngine.clearState();
    gLastSearch = gomoku::SearchResult{};
    gLastWin = gomoku::WinLine{};
}

int gomoku_size(void) {
    return gBoard.size();
}

int gomoku_play(int x, int y, int player) {
    const gomoku::Cell c = toCell(player);
    if (c == gomoku::Cell::Empty) {
        return 0;
    }
    if (!gBoard.place(x, y, c)) {
        return 0;
    }
    gLastWin = gBoard.findWinLine();
    return 1;
}

int gomoku_undo(void) {
    if (!gBoard.undo()) {
        return 0;
    }
    gLastWin = gBoard.findWinLine();
    return 1;
}

int gomoku_cell(int x, int y) {
    if (!gBoard.inBounds(x, y)) {
        return 0;
    }
    return fromCell(gBoard.at(x, y));
}

int gomoku_move_count(void) {
    return gBoard.moveCount();
}

int gomoku_winner(void) {
    gLastWin = gBoard.findWinLine();
    return gLastWin.hasWin ? fromCell(gLastWin.winner) : 0;
}

int gomoku_win_x(int index) {
    if (!gLastWin.hasWin || index < 0 || index >= gomoku::kWinLength) {
        return -1;
    }
    return gLastWin.cells[static_cast<std::size_t>(index)].x;
}

int gomoku_win_y(int index) {
    if (!gLastWin.hasWin || index < 0 || index >= gomoku::kWinLength) {
        return -1;
    }
    return gLastWin.cells[static_cast<std::size_t>(index)].y;
}

int gomoku_think(int player, int timeoutMs, int maxDepth) {
    const gomoku::Cell side = toCell(player);
    if (side == gomoku::Cell::Empty || gBoard.isFull()) {
        gLastSearch = gomoku::SearchResult{};
        return 0;
    }
    gomoku::SearchLimits limits{};
    limits.timeoutTurnMs = timeoutMs > 0 ? timeoutMs : 1000;
    limits.maxDepth = maxDepth > 0 ? maxDepth : 10;
    limits.enableVcf = true;
    gLastSearch = gEngine.findBestMove(gBoard, side, limits);
    return gLastSearch.bestMove.isValid() ? 1 : 0;
}

int gomoku_best_x(void) { return gLastSearch.bestMove.x; }
int gomoku_best_y(void) { return gLastSearch.bestMove.y; }
int gomoku_score(void) { return gLastSearch.score; }
int gomoku_depth(void) { return gLastSearch.depth; }
int gomoku_nodes(void) {
    return gLastSearch.nodes > 2'000'000'000ULL ? 2'000'000'000 : static_cast<int>(gLastSearch.nodes);
}
int gomoku_tt_hits(void) {
    return gLastSearch.ttHits > 2'000'000'000ULL ? 2'000'000'000 : static_cast<int>(gLastSearch.ttHits);
}
int gomoku_elapsed_ms(void) { return gLastSearch.elapsedMs; }
int gomoku_is_vcf(void) { return gLastSearch.isVcf ? 1 : 0; }

int gomoku_pv_len(void) { return static_cast<int>(gLastSearch.pv.size()); }
int gomoku_pv_x(int index) {
    if (index < 0 || static_cast<std::size_t>(index) >= gLastSearch.pv.size()) {
        return -1;
    }
    return gLastSearch.pv[static_cast<std::size_t>(index)].x;
}
int gomoku_pv_y(int index) {
    if (index < 0 || static_cast<std::size_t>(index) >= gLastSearch.pv.size()) {
        return -1;
    }
    return gLastSearch.pv[static_cast<std::size_t>(index)].y;
}

int gomoku_heat_len(void) { return static_cast<int>(gLastSearch.candidates.size()); }
int gomoku_heat_x(int index) {
    if (index < 0 || static_cast<std::size_t>(index) >= gLastSearch.candidates.size()) {
        return -1;
    }
    return gLastSearch.candidates[static_cast<std::size_t>(index)].move.x;
}
int gomoku_heat_y(int index) {
    if (index < 0 || static_cast<std::size_t>(index) >= gLastSearch.candidates.size()) {
        return -1;
    }
    return gLastSearch.candidates[static_cast<std::size_t>(index)].move.y;
}
int gomoku_heat_score(int index) {
    if (index < 0 || static_cast<std::size_t>(index) >= gLastSearch.candidates.size()) {
        return 0;
    }
    return gLastSearch.candidates[static_cast<std::size_t>(index)].score;
}

const char* gomoku_protocol_cmd(const char* input) {
    gProtocolReply.clear();
    if (input == nullptr) {
        return gProtocolReply.c_str();
    }
    std::istringstream in(input);
    std::ostringstream out;
    gProtocol.run(in, out);
    gProtocolReply = out.str();
    return gProtocolReply.c_str();
}

} // extern "C"

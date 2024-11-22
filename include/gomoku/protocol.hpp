#pragma once

#include "gomoku/board.hpp"
#include "gomoku/search.hpp"
#include "gomoku/types.hpp"

#include <istream>
#include <ostream>
#include <string>
#include <string_view>

namespace gomoku {

class Protocol {
public:
    Protocol();

    /// Run interactive Piskvork loop until END or EOF.
    void run(std::istream& in, std::ostream& out);

    /// Process a single command line (and read BOARD body from `in` if `BOARD`).
    /// Returns false when END is received.
    bool handleLine(std::string_view rawLine, std::istream& in, std::ostream& out);

    [[nodiscard]] const Board& board() const noexcept { return board_; }
    [[nodiscard]] const SearchLimits& limits() const noexcept { return limits_; }
    [[nodiscard]] const SearchResult& lastResult() const noexcept { return lastResult_; }
    [[nodiscard]] bool isInitialized() const noexcept { return initialized_; }

private:
    void handleStart(std::string_view args, std::ostream& out);
    void handleRectStart(std::string_view args, std::ostream& out);
    void handleTurn(std::string_view args, std::ostream& out);
    void handleBegin(std::ostream& out);
    void handleBoard(std::istream& in, std::ostream& out);
    void handleInfo(std::string_view args);
    void handleRestart(std::ostream& out);
    void handleTakeback(std::string_view args, std::ostream& out);
    void handlePlay(std::string_view args, std::ostream& out);
    void handleAbout(std::ostream& out) const;

    void playAiTurn(std::ostream& out);

    Board board_;
    SearchEngine engine_;
    SearchLimits limits_{};
    SearchResult lastResult_{};
    bool initialized_ = false;
};

} // namespace gomoku

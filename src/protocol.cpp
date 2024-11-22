#include "gomoku/protocol.hpp"

#include <algorithm>
#include <cctype>
#include <charconv>
#include <iostream>
#include <optional>
#include <string>

namespace gomoku {

namespace {

std::string_view trim(std::string_view sv) noexcept {
    while (!sv.empty() && (sv.front() == ' ' || sv.front() == '\t' || sv.front() == '\r' || sv.front() == '\n')) {
        sv.remove_prefix(1);
    }
    while (!sv.empty() && (sv.back() == ' ' || sv.back() == '\t' || sv.back() == '\r' || sv.back() == '\n')) {
        sv.remove_suffix(1);
    }
    return sv;
}

std::string toUpper(std::string_view sv) {
    std::string out;
    out.reserve(sv.size());
    for (char ch : sv) {
        out.push_back(static_cast<char>(std::toupper(static_cast<unsigned char>(ch))));
    }
    return out;
}

std::string toLower(std::string_view sv) {
    std::string out;
    out.reserve(sv.size());
    for (char ch : sv) {
        out.push_back(static_cast<char>(std::tolower(static_cast<unsigned char>(ch))));
    }
    return out;
}

std::optional<int> parseInt(std::string_view sv) noexcept {
    sv = trim(sv);
    if (sv.empty()) {
        return std::nullopt;
    }
    int value = 0;
    const char* begin = sv.data();
    const char* end = sv.data() + sv.size();
    const auto [ptr, ec] = std::from_chars(begin, end, value);
    if (ec != std::errc{} || ptr != end) {
        return std::nullopt;
    }
    return value;
}

std::optional<std::size_t> parseSize(std::string_view sv) noexcept {
    sv = trim(sv);
    if (sv.empty()) {
        return std::nullopt;
    }
    std::size_t value = 0;
    const char* begin = sv.data();
    const char* end = sv.data() + sv.size();
    const auto [ptr, ec] = std::from_chars(begin, end, value);
    if (ec != std::errc{} || ptr != end) {
        return std::nullopt;
    }
    return value;
}

std::optional<Move> parsePair(std::string_view sv) noexcept {
    sv = trim(sv);
    const std::size_t comma = sv.find(',');
    if (comma == std::string_view::npos) {
        return std::nullopt;
    }
    const auto x = parseInt(sv.substr(0, comma));
    const auto y = parseInt(sv.substr(comma + 1));
    if (!x || !y) {
        return std::nullopt;
    }
    return Move{*x, *y};
}

} // namespace

Protocol::Protocol() : board_(kDefaultBoardSize) {}

void Protocol::run(std::istream& in, std::ostream& out) {
    std::string line;
    while (std::getline(in, line)) {
        if (!handleLine(line, in, out)) {
            break;
        }
    }
}

bool Protocol::handleLine(std::string_view rawLine, std::istream& in, std::ostream& out) {
    const std::string_view line = trim(rawLine);
    if (line.empty()) {
        return true;
    }

    const std::size_t sep = line.find_first_of(" \t");
    const std::string cmd = toUpper(sep == std::string_view::npos ? line : line.substr(0, sep));
    const std::string_view args = sep == std::string_view::npos ? std::string_view{} : trim(line.substr(sep + 1));

    if (cmd == "START") {
        handleStart(args, out);
    } else if (cmd == "RECTSTART") {
        handleRectStart(args, out);
    } else if (cmd == "TURN") {
        handleTurn(args, out);
    } else if (cmd == "BEGIN") {
        handleBegin(out);
    } else if (cmd == "BOARD") {
        handleBoard(in, out);
    } else if (cmd == "INFO") {
        handleInfo(args);
    } else if (cmd == "RESTART") {
        handleRestart(out);
    } else if (cmd == "TAKEBACK") {
        handleTakeback(args, out);
    } else if (cmd == "PLAY") {
        handlePlay(args, out);
    } else if (cmd == "ABOUT") {
        handleAbout(out);
    } else if (cmd == "END") {
        return false;
    } else {
        out << "UNKNOWN\n" << std::flush;
    }
    return true;
}

void Protocol::handleStart(std::string_view args, std::ostream& out) {
    const auto sizeOpt = parseInt(args);
    if (!sizeOpt || *sizeOpt < kMinBoardSize || *sizeOpt > kMaxBoardSize) {
        out << "ERROR unsupported size\n" << std::flush;
        return;
    }
    board_.reset(*sizeOpt);
    engine_.clearState();
    initialized_ = true;
    out << "OK\n" << std::flush;
}

void Protocol::handleRectStart(std::string_view args, std::ostream& out) {
    const auto dims = parsePair(args);
    if (!dims || dims->x != dims->y || dims->x < kMinBoardSize || dims->x > kMaxBoardSize) {
        out << "ERROR rectangular board is not supported\n" << std::flush;
        return;
    }
    board_.reset(dims->x);
    engine_.clearState();
    initialized_ = true;
    out << "OK\n" << std::flush;
}

void Protocol::handleTurn(std::string_view args, std::ostream& out) {
    if (!initialized_) {
        board_.reset(kDefaultBoardSize);
        initialized_ = true;
    }
    const auto moveOpt = parsePair(args);
    if (!moveOpt || !board_.isCellEmpty(moveOpt->x, moveOpt->y)) {
        out << "ERROR invalid move\n" << std::flush;
        return;
    }
    board_.place(moveOpt->x, moveOpt->y, Cell::Opponent);
    playAiTurn(out);
}

void Protocol::handleBegin(std::ostream& out) {
    if (!initialized_) {
        board_.reset(kDefaultBoardSize);
        initialized_ = true;
    }
    playAiTurn(out);
}

void Protocol::handleBoard(std::istream& in, std::ostream& out) {
    if (!initialized_) {
        board_.reset(kDefaultBoardSize);
        initialized_ = true;
    } else {
        board_.clear();
    }

    std::string line;
    bool ok = true;
    while (std::getline(in, line)) {
        const std::string_view trimmed = trim(line);
        if (trimmed.empty()) {
            continue;
        }
        if (toUpper(trimmed) == "DONE") {
            break;
        }
        const std::size_t c1 = trimmed.find(',');
        const std::size_t c2 = c1 == std::string_view::npos ? std::string_view::npos : trimmed.find(',', c1 + 1);
        if (c1 == std::string_view::npos || c2 == std::string_view::npos) {
            ok = false;
            continue;
        }
        const auto x = parseInt(trimmed.substr(0, c1));
        const auto y = parseInt(trimmed.substr(c1 + 1, c2 - c1 - 1));
        const auto field = parseInt(trimmed.substr(c2 + 1));
        if (!x || !y || !field || !board_.inBounds(*x, *y)) {
            ok = false;
            continue;
        }
        if (*field == 1) {
            board_.place(*x, *y, Cell::Me);
        } else if (*field == 2 || *field == 3) {
            board_.place(*x, *y, Cell::Opponent);
        } else {
            ok = false;
        }
    }

    if (!ok) {
        out << "ERROR invalid board entry\n" << std::flush;
        return;
    }
    playAiTurn(out);
}

void Protocol::handleInfo(std::string_view args) {
    const std::size_t sep = args.find_first_of(" \t");
    if (sep == std::string_view::npos) {
        return;
    }
    const std::string key = toLower(args.substr(0, sep));
    const std::string_view valStr = trim(args.substr(sep + 1));

    if (key == "timeout_turn") {
        if (const auto v = parseInt(valStr); v && *v >= 0) {
            limits_.timeoutTurnMs = *v == 0 ? 5000 : *v;
        }
    } else if (key == "timeout_match") {
        if (const auto v = parseInt(valStr); v && *v >= 0) {
            limits_.timeoutMatchMs = *v;
        }
    } else if (key == "time_left") {
        if (const auto v = parseInt(valStr); v && *v >= 0) {
            limits_.timeLeftMs = *v;
        }
    } else if (key == "max_memory") {
        if (const auto v = parseSize(valStr); v && *v > 0) {
            limits_.maxMemoryBytes = *v;
            engine_.setMemoryBudget(*v);
        }
    }
    // Other INFO keys (game_type, rule, evaluate, folder) are accepted silently per protocol spec.
}

void Protocol::handleRestart(std::ostream& out) {
    board_.clear();
    engine_.clearState();
    initialized_ = true;
    out << "OK\n" << std::flush;
}

void Protocol::handleTakeback(std::string_view args, std::ostream& out) {
    const auto moveOpt = parsePair(args);
    if (!moveOpt || !board_.removeAt(moveOpt->x, moveOpt->y)) {
        out << "ERROR invalid takeback\n" << std::flush;
        return;
    }
    out << "OK\n" << std::flush;
}

void Protocol::handlePlay(std::string_view args, std::ostream& out) {
    if (!initialized_) {
        board_.reset(kDefaultBoardSize);
        initialized_ = true;
    }
    const auto moveOpt = parsePair(args);
    if (!moveOpt || !board_.isCellEmpty(moveOpt->x, moveOpt->y)) {
        out << "ERROR invalid play\n" << std::flush;
        return;
    }
    board_.place(moveOpt->x, moveOpt->y, Cell::Me);
    out << moveOpt->x << ',' << moveOpt->y << '\n' << std::flush;
}

void Protocol::handleAbout(std::ostream& out) const {
    out << "name=\"pbrain-gomoku-ai\", version=\"2.0\", author=\"Arthur Dos Santos\", country=\"FRA\"\n"
        << std::flush;
}

void Protocol::playAiTurn(std::ostream& out) {
    if (board_.isFull()) {
        out << "ERROR board is full\n" << std::flush;
        return;
    }
    lastResult_ = engine_.findBestMove(board_, Cell::Me, limits_);
    const Move m = lastResult_.bestMove;
    if (!m.isValid() || !board_.place(m.x, m.y, Cell::Me)) {
        out << "ERROR no legal move\n" << std::flush;
        return;
    }
    out << m.x << ',' << m.y << '\n' << std::flush;
}

} // namespace gomoku

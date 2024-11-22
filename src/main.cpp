#include "gomoku/protocol.hpp"

#include <iostream>
#include <string_view>

namespace {

void printUsage(std::ostream& out) {
    out << "USAGE\n"
        << "    ./pbrain-gomoku-ai\n\n"
        << "DESCRIPTION\n"
        << "    Gomoku Narabe AI implementing the Piskvork / Gomoku Cup protocol (B-AIA-500).\n"
        << "    Reads protocol commands on standard input and writes responses on standard output.\n";
}

} // namespace

int main(int argc, char** argv) {
    if (argc == 2) {
        const std::string_view arg(argv[1]);
        if (arg == "-h" || arg == "--help") {
            printUsage(std::cout);
            return 0;
        }
        std::cerr << "pbrain-gomoku-ai: unknown option '" << arg << "'\n";
        return 84;
    }
    if (argc > 2) {
        std::cerr << "pbrain-gomoku-ai: expected no arguments (see --help)\n";
        return 84;
    }

    std::cin.tie(nullptr);

    gomoku::Protocol protocol;
    protocol.run(std::cin, std::cout);
    return 0;
}

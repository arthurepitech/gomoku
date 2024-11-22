##
## pbrain-gomoku-ai — B-AIA-500 Gomoku AI (C++20, standard library only)
## Compiles natively on Linux/macOS and cross-compiles to Windows (.exe).
##

NAME            = pbrain-gomoku-ai
NAME_WIN        = pbrain-gomoku-ai.exe

CXX             ?= g++
WIN_CXX         ?= x86_64-w64-mingw32-g++

STD_FLAGS       = -std=c++20 -Iinclude
WARN_FLAGS      = -Wall -Wextra -Wpedantic -Wshadow -Werror
CXXFLAGS        ?= -O3 -DNDEBUG $(STD_FLAGS) $(WARN_FLAGS)
WIN_CXXFLAGS    = -O3 -DNDEBUG $(STD_FLAGS) $(WARN_FLAGS) -static -static-libgcc -static-libstdc++

BUILD_DIR       = build
OBJ_DIR         = $(BUILD_DIR)/obj
UNIT_BIN        = $(BUILD_DIR)/unit_tests
SAN_BIN         = $(BUILD_DIR)/pbrain-gomoku-ai-san
SAN_UNIT_BIN    = $(BUILD_DIR)/unit_tests_san
COV_DIR         = $(BUILD_DIR)/cov
COV_BIN         = $(COV_DIR)/pbrain-gomoku-ai-cov
COV_UNIT_BIN    = $(COV_DIR)/unit_tests_cov

ENGINE_SRCS     = src/board.cpp \
                  src/evaluator.cpp \
                  src/tt.cpp \
                  src/vcf.cpp \
                  src/search.cpp \
                  src/protocol.cpp

MAIN_SRC        = src/main.cpp
UNIT_SRCS       = tests/unit/test_main.cpp

OBJS            = $(patsubst src/%.cpp,$(OBJ_DIR)/%.o,$(ENGINE_SRCS) $(MAIN_SRC))

all: $(NAME)

$(OBJ_DIR)/%.o: src/%.cpp
	@mkdir -p $(OBJ_DIR)
	$(CXX) $(CXXFLAGS) -c $< -o $@

$(NAME): $(OBJS)
	$(CXX) $(CXXFLAGS) $(OBJS) -o $(NAME)

windows: $(NAME_WIN)

$(NAME_WIN): $(ENGINE_SRCS) $(MAIN_SRC)
	$(WIN_CXX) $(WIN_CXXFLAGS) $(ENGINE_SRCS) $(MAIN_SRC) -o $(NAME_WIN)

unit: $(UNIT_BIN)
	./$(UNIT_BIN)

$(UNIT_BIN): $(ENGINE_SRCS) $(UNIT_SRCS)
	@mkdir -p $(BUILD_DIR)
	$(CXX) -O2 $(STD_FLAGS) $(WARN_FLAGS) $(ENGINE_SRCS) $(UNIT_SRCS) -o $(UNIT_BIN)

functional: $(NAME)
	uv run --project tests/functional pytest tests/functional -v

sanitize:
	@mkdir -p $(BUILD_DIR)
	$(CXX) -O1 -g $(STD_FLAGS) $(WARN_FLAGS) -fsanitize=address,undefined -fno-omit-frame-pointer \
		$(ENGINE_SRCS) $(UNIT_SRCS) -o $(SAN_UNIT_BIN)
	./$(SAN_UNIT_BIN)
	$(CXX) -O1 -g $(STD_FLAGS) $(WARN_FLAGS) -fsanitize=address,undefined -fno-omit-frame-pointer \
		$(ENGINE_SRCS) $(MAIN_SRC) -o $(SAN_BIN)
	GOMOKU_BIN=$(CURDIR)/$(SAN_BIN) uv run --project tests/functional pytest tests/functional/test_protocol.py -v

memcheck: $(NAME) $(UNIT_BIN)
	valgrind --error-exitcode=1 --leak-check=full --show-leak-kinds=all --errors-for-leak-kinds=all \
		./$(UNIT_BIN) --quick
	printf "ABOUT\nSTART 20\nINFO timeout_turn 200\nBEGIN\nTURN 10,11\nEND\n" | \
		valgrind --error-exitcode=1 --leak-check=full --show-leak-kinds=all --errors-for-leak-kinds=all \
		./$(NAME) > /dev/null

coverage:
	rm -rf $(COV_DIR)
	@mkdir -p $(COV_DIR)
	$(CXX) -O0 -g --coverage $(STD_FLAGS) $(WARN_FLAGS) $(ENGINE_SRCS) $(UNIT_SRCS) -o $(COV_UNIT_BIN)
	$(CXX) -O0 -g --coverage $(STD_FLAGS) $(WARN_FLAGS) $(ENGINE_SRCS) $(MAIN_SRC) -o $(COV_BIN)
	./$(COV_UNIT_BIN)
	GOMOKU_BIN=$(CURDIR)/$(COV_BIN) uv run --project tests/functional pytest tests/functional/test_protocol.py -q
	gcovr --root . --filter 'src/' --exclude 'src/main.cpp' --fail-under-line 80 --fail-under-branch 65 \
		--json-summary $(BUILD_DIR)/coverage.json --txt

lint:
	uv run --project tests/functional ruff check tests/functional ci
	uv run --project tests/functional mypy --strict tests/functional ci

check:
	uv run --project tests/functional python ci/check_subject.py --output rules.json

figures: $(NAME) $(UNIT_BIN)
	uv run --project tests/functional python ci/figures.py --output engine-figures.json

tests_run: unit functional sanitize memcheck lint check coverage figures

clean:
	rm -rf $(OBJ_DIR) $(COV_DIR)

fclean: clean
	rm -rf $(BUILD_DIR)
	rm -f $(NAME) $(NAME_WIN) rules.json engine-figures.json sbom.cdx.json

re: fclean all

.PHONY: all windows unit functional sanitize memcheck coverage lint check figures tests_run clean fclean re

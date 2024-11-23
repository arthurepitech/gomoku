##
## Web demo: compiles the C++20 Gomoku engine to WebAssembly via Emscripten in Docker,
## copies tactical puzzles, builds and tests the site.
##

EMSDK_IMAGE = emscripten/emsdk:7.0.1@sha256:73aece2e0ab748487945ad117b79fc4d277e9f656e54fc800a9b1a0a6562715b

SOURCES     = src/board.cpp src/evaluator.cpp src/tt.cpp src/vcf.cpp \
              src/search.cpp src/protocol.cpp web/platform/api.cpp

comma       := ,
empty       :=
space       := $(empty) $(empty)

FUNCTIONS   = malloc free \
              gomoku_init gomoku_reset gomoku_size gomoku_play gomoku_undo \
              gomoku_cell gomoku_move_count gomoku_winner gomoku_win_x gomoku_win_y \
              gomoku_think gomoku_best_x gomoku_best_y gomoku_score gomoku_depth \
              gomoku_nodes gomoku_tt_hits gomoku_elapsed_ms gomoku_is_vcf \
              gomoku_pv_len gomoku_pv_x gomoku_pv_y \
              gomoku_heat_len gomoku_heat_x gomoku_heat_y gomoku_heat_score \
              gomoku_protocol_cmd

EXPORTS     = $(subst $(space),$(comma),$(strip $(addprefix _,$(FUNCTIONS))))

WASM_FLAGS  = -O3 -DNDEBUG -std=c++20 -Iinclude \
              -Wall -Wextra -Wpedantic -Wshadow -Werror \
              --no-entry -sMODULARIZE=1 -sEXPORT_ES6=1 \
              -sENVIRONMENT=web,worker,node -sEXPORT_NAME=createGomoku \
              -sFILESYSTEM=0 -sALLOW_MEMORY_GROWTH=1 -sDYNAMIC_EXECUTION=0 \
              -sINITIAL_MEMORY=16777216 \
              -sEXPORTED_FUNCTIONS=$(EXPORTS) \
              -sEXPORTED_RUNTIME_METHODS=UTF8ToString,stringToUTF8,lengthBytesUTF8 \
              -sINCOMING_MODULE_JS_API=wasmBinary

all: build

wasm:
	mkdir -p src/wasm
	docker run --rm --tmpfs /tmp:rw,size=256m --user "$$(id -u):$$(id -g)" -v "$(CURDIR)/..":/src -w /src \
		$(EMSDK_IMAGE) em++ $(WASM_FLAGS) $(SOURCES) -o web/src/wasm/gomoku.mjs
	cp platform/gomoku.d.mts src/wasm/gomoku.d.mts

puzzles:
	mkdir -p src/generated
	cp ../tests/puzzles/tactics.json src/generated/tactics.json

node_modules: package.json
	npm install
	touch node_modules

build: wasm puzzles node_modules
	npm run build

test: wasm puzzles node_modules
	npm run typecheck
	npm test
	npm run build
	npm run test:e2e

.PHONY: all wasm puzzles build test

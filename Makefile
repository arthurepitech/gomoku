NAME = pbrain-gomoku-ai
NAME_EXE = pbrain-gomoku-ai.exe
VENV = venv
PYTHON = $(VENV)/bin/python3
PIP = $(VENV)/bin/pip
SRC_DIR = src
MODULES = game ai protocol

all: dev

$(VENV):
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip

init: $(VENV)
	@for dir in $(MODULES); do \
		mkdir -p $(SRC_DIR)/$$dir; \
		touch $(SRC_DIR)/$$dir/__init__.py; \
	done

dev: init
	chmod +x $(SRC_DIR)/main.py
	ln -sf $(SRC_DIR)/main.py $(NAME)

exe: init
	$(PIP) install pyinstaller
	$(VENV)/bin/pyinstaller --onefile --name $(NAME_EXE) $(SRC_DIR)/main.py
	mv dist/$(NAME_EXE) ./
	rm -rf build dist *.spec

run: dev
	./$(NAME)

clean:
	rm -f $(NAME)
	rm -f $(NAME_EXE)
	rm -rf build dist *.spec
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

fclean: clean
	rm -rf $(VENV)

re: fclean all

.PHONY: all init dev exe run clean fclean re
NAME = pbrain-gomoku-ai
NAME_EXE = pbrain-gomoku-ai.exe
VENV = venv
PYTHON = $(VENV)/bin/python3
PIP = $(VENV)/bin/pip

all: dev

dev: 
	chmod +x src/main.py
	ln -sf src/main.py $(NAME)

exe: $(VENV)
	$(VENV)/bin/pyinstaller \
		--onefile \
		--name $(NAME_EXE) \
		--console \
		--clean \
		--hidden-import numpy \
		--hidden-import protocol \
		src/main.py
	mv dist/$(NAME_EXE) ./
	rm -rf build dist *.spec

$(VENV):
	python3 -m venv $(VENV)
	$(PIP) install pyinstaller
	$(PIP) install numpy

run:
	python3 src/main.py

clean:
	rm -f $(NAME)
	rm -f $(NAME_EXE)
	rm -rf build dist *.spec __pycache__

fclean: clean
	rm -rf $(VENV)

re: fclean all

.PHONY: all dev exe clean fclean re run
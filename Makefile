NAME = pbrain-gomoku-ai
NAME_EXE= pbrain-gomoku-ai.exe
VENV = venv
PYTHON = $(VENV)/bin/python3
PIP = $(VENV)/bin/pip

all: dev

dev: 
	chmod +x src/main.py
	ln -sf src/main.py $(NAME)

exe: $(VENV)
	$(VENV)/bin/pyinstaller --onefile --name $(NAME_EXE) src/main.py
	cp dist/$(NAME_EXE) ./

exe-win:
	pyinstaller --onefile --name $(NAME_EXE) src/main.py
	cp dist/$(NAME_EXE) ./

$(VENV):
	python3 -m venv $(VENV)
	$(PIP) install pyinstaller

run:
	python3 src/main.py

clean:
	rm -f $(NAME)
	rm -f $(NAME_EXE)
	rm -f *.spec

fclean: clean
	rm -rf $(VENV)
	rm -rf build
	rm -rf dist

re: fclean all

.PHONY: all dev exe exe-win clean fclean re run
NAME = pbrain-gomoku-ai

all: $(NAME)

$(NAME):
	chmod +x src/main.py
	ln -sf src/main.py $(NAME)

clean:
	rm -f $(NAME)

fclean: clean

re: fclean all

test_win:
	python3 src/test_scenarios.py

test_game:
	python3 src/test_game.py

test: test_win test_game

.PHONY: all clean fclean re test test_win test_game
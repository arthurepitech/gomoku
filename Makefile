NAME = pbrain-gomoku-ai

all: $(NAME)

$(NAME):
	chmod +x src/main.py
	ln -sf src/main.py $(NAME)

clean:
	rm -f $(NAME)

fclean: clean

re: fclean all

.PHONY: all clean fclean re

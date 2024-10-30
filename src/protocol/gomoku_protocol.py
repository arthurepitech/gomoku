#!/usr/bin/env python3

from game.board import Board
from ai.minimax import MinimaxAI

class GomokuProtocol:
    def __init__(self):
        self.board = Board()
        self.ai = MinimaxAI(self.board)
    
    def handle_start(self, size):
        try:
            size = int(size)
            if size != 20:
                return "ERROR message - unsupported size"
            self.board = Board(size)
            self.ai = MinimaxAI(self.board)
            return "OK"
        except ValueError:
            return "ERROR message - invalid size"

    def handle_board(self):
        self.board.clear()
        while True:
            try:
                line = input().strip()
                if line == "DONE":
                    break
                x, y, player = map(int, line.split(','))
                self.board.place_stone(x, y, player)
            except EOFError:
                break
        return self.ai.calculate_move()

    def handle_turn(self, command):
        try:
            coords = command.split()[1]
            x, y = map(int, coords.split(','))
            if self.board.place_stone(x, y, 2):
                return self.ai.calculate_move()
            return "ERROR message - invalid coordinates"
        except (ValueError, IndexError):
            return "ERROR message - invalid input"
            
    def handle_about(self):
        return 'name="PythonGomoku", version="1.0", author="Student", country="France"'

    def handle_begin(self):
        move = "10,10"
        self.board.place_stone(10, 10, 1)
        return move

    def handle_info(self, params):
        return "OK"

    def handle_end(self):
        return "OK"
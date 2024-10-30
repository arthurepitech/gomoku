#!/usr/bin/env python3

from ai.evaluator import Evaluator

class MinimaxAI:
    def __init__(self, board):
        self.board = board
        self.evaluator = Evaluator()
    
    def calculate_move(self):
        if self.is_board_empty():
            return f"{self.board.size//2},{self.board.size//2}"
            
        winning_move = self.find_winning_move()
        if winning_move:
            return f"{winning_move[0]},{winning_move[1]}"
            
        blocking_move = self.find_blocking_move()
        if blocking_move:
            return f"{blocking_move[0]},{blocking_move[1]}"
            
        depth = 2
        best_score = float('-inf')
        best_move = None
        
        for y in range(self.board.size):
            for x in range(self.board.size):
                if self.board.get_stone(x, y) == 0 and self.has_neighbor(x, y):
                    self.board.place_stone(x, y, 1)
                    score = self.minimax(depth - 1, False, float('-inf'), float('inf'))
                    self.board.place_stone(x, y, 0)
                    
                    if score > best_score:
                        best_score = score
                        best_move = (x, y)
        
        if best_move:
            return f"{best_move[0]},{best_move[1]}"
        return "10,10"

    def find_blocking_move(self):
        for y in range(self.board.size):
            for x in range(self.board.size):
                if self.board.get_stone(x, y) == 0:
                    self.board.place_stone(x, y, 2)
                    if self.check_win(x, y):
                        self.board.place_stone(x, y, 0)
                        return (x, y)
                    self.board.place_stone(x, y, 0)
        return None

    def minimax(self, depth, is_maximizing, alpha=float('-inf'), beta=float('inf')):
        if depth == 0:
            return self.evaluator.evaluate_position(self.board)
            
        if is_maximizing:
            max_eval = float('-inf')
            for y in range(self.board.size):
                for x in range(self.board.size):
                    if self.board.get_stone(x, y) == 0 and self.has_neighbor(x, y):
                        self.board.place_stone(x, y, 1)
                        eval = self.minimax(depth - 1, False, alpha, beta)
                        self.board.place_stone(x, y, 0)
                        max_eval = max(max_eval, eval)
                        alpha = max(alpha, eval)
                        if beta <= alpha:
                            break
            return max_eval
        else:
            min_eval = float('inf')
            for y in range(self.board.size):
                for x in range(self.board.size):
                    if self.board.get_stone(x, y) == 0 and self.has_neighbor(x, y):
                        self.board.place_stone(x, y, 2)
                        eval = self.minimax(depth - 1, True, alpha, beta)
                        self.board.place_stone(x, y, 0)
                        min_eval = min(min_eval, eval)
                        beta = min(beta, eval)
                        if beta <= alpha:
                            break
            return min_eval

    def is_board_empty(self):
        for y in range(self.board.size):
            for x in range(self.board.size):
                if self.board.get_stone(x, y) != 0:
                    return False
        return True

    def has_neighbor(self, x, y, distance=2):
        for dy in range(-distance, distance + 1):
            for dx in range(-distance, distance + 1):
                if dx == 0 and dy == 0:
                    continue
                nx, ny = x + dx, y + dy
                if (0 <= nx < self.board.size and 
                    0 <= ny < self.board.size and 
                    self.board.get_stone(nx, ny) != 0):
                    return True
        return False

    def find_winning_move(self):
        for y in range(self.board.size):
            for x in range(self.board.size):
                if self.board.get_stone(x, y) == 0:
                    self.board.place_stone(x, y, 1)
                    if self.check_win(x, y):
                        self.board.place_stone(x, y, 0)
                        return (x, y)
                    self.board.place_stone(x, y, 0)
        return None

    def check_win(self, x, y):
        directions = [(0,1), (1,0), (1,1), (1,-1)]
        player = self.board.get_stone(x, y)
        
        for dx, dy in directions:
            count = 1
            for factor in [-1, 1]:
                nx, ny = x + dx * factor, y + dy * factor
                while (0 <= nx < self.board.size and 
                       0 <= ny < self.board.size and 
                       self.board.get_stone(nx, ny) == player):
                    count += 1
                    if count >= 5:
                        return True
                    nx += dx * factor
                    ny += dy * factor
        return False
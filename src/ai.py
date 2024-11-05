#!/usr/bin/env python3

import time
from typing import Tuple, Optional
from board import Board, Player
from evaluator import Evaluator

class AI:
    def __init__(self, board: Board):
        self.board = board
        self.max_depth = 5
        self.time_limit = 4.8
        self.start_time = 0
        self.pattern_weights = {
            "FIVE": 1000000,
            "OPEN_FOUR": 100000,
            "FOUR": 10000,
            "OPEN_THREE": 5000,
            "THREE": 1000,
            "OPEN_TWO": 100,
            "TWO": 10
        }
        
    def get_board_hash(self) -> str:
        return str(hash(tuple(tuple(row) for row in self.board.board)))
        
    def is_time_left(self) -> bool:
        return time.time() - self.start_time < self.time_limit
        
    def get_best_move(self) -> Tuple[int, int]:
        try:
            self.start_time = time.time()
            Evaluator.clear_cache()
            
            if not self.board.moves:
                return (self.board.size // 2, self.board.size // 2)
                
            possible_moves = self.board.get_neighbors(distance=2)
            if not possible_moves:
                return (self.board.size // 2, self.board.size // 2)
                
            for x, y in possible_moves:
                self.board.put_stone(x, y, Player.ME)
                if self.board.check_win(x, y):
                    self.board.remove_stone(x, y)
                    return (x, y)
                self.board.remove_stone(x, y)
                
            for x, y in possible_moves:
                self.board.put_stone(x, y, Player.OPPONENT)
                if self.board.check_win(x, y):
                    self.board.remove_stone(x, y)
                    return (x, y)
                self.board.remove_stone(x, y)
                
            moves_with_scores = []
            for x, y in possible_moves:
                score = self.evaluate_move(x, y)
                moves_with_scores.append((score, x, y))
                
            moves_with_scores.sort(reverse=True)
            moves_with_scores = moves_with_scores[:10]
            
            best_move = moves_with_scores[0][1:]
            best_score = float('-inf')
            
            min_think_time = 0.1
            while time.time() - self.start_time < min_think_time:
                time.sleep(0.01)
                
            current_depth = 2
            while self.is_time_left() and current_depth <= self.max_depth:
                alpha = float('-inf')
                beta = float('inf')
                improved = False
                
                for _, x, y in moves_with_scores:
                    if not self.is_time_left():
                        break
                        
                    self.board.put_stone(x, y, Player.ME)
                    score = self.minimax(current_depth - 1, alpha, beta, False)
                    self.board.remove_stone(x, y)
                    
                    if score > best_score:
                        best_score = score
                        best_move = (x, y)
                        improved = True
                        
                    alpha = max(alpha, score)
                    
                if not improved:
                    break
                    
                if current_depth >= 3:
                    time.sleep(0.05)
                    
                current_depth += 1
                
            return best_move
            
        except Exception as e:
            if possible_moves:
                return next(iter(possible_moves))
            return (self.board.size // 2, self.board.size // 2)
        
    def minimax(self, depth: int, alpha: float, beta: float, maximizing: bool) -> float:
        if depth == 0 or not self.is_time_left():
            return Evaluator.evaluate_board(self.board)
            
        possible_moves = self.board.get_neighbors(distance=2)
        
        if maximizing:
            max_eval = float('-inf')
            for x, y in possible_moves:
                self.board.put_stone(x, y, Player.ME)
                if self.board.check_win(x, y):
                    self.board.remove_stone(x, y)
                    return Evaluator.FIVE
                eval = self.minimax(depth - 1, alpha, beta, False)
                self.board.remove_stone(x, y)
                max_eval = max(max_eval, eval)
                alpha = max(alpha, eval)
                if beta <= alpha:
                    break
            return max_eval
        else:
            min_eval = float('inf')
            for x, y in possible_moves:
                self.board.put_stone(x, y, Player.OPPONENT)
                if self.board.check_win(x, y):
                    self.board.remove_stone(x, y)
                    return -Evaluator.FIVE
                eval = self.minimax(depth - 1, alpha, beta, True)
                self.board.remove_stone(x, y)
                min_eval = min(min_eval, eval)
                beta = min(beta, eval)
                if beta <= alpha:
                    break
            return min_eval

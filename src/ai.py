#! /usr/bin/env python3

import time
from typing import Tuple, Optional
from board import Board, Player
from evaluator import Evaluator

class AI:
    def __init__(self, board: Board):
        self.board = board
        self.max_depth = 4
        self.time_limit = 4.8
        self.start_time = 0
        
    def is_time_left(self) -> bool:
        return time.time() - self.start_time < self.time_limit
        
    def get_best_move(self) -> Tuple[int, int]:
        self.start_time = time.time()
        
        if not self.board.moves:
            return (self.board.size // 2, self.board.size // 2)
            
        possible_moves = self.board.get_neighbors(distance=2)
        if not possible_moves:
            return (self.board.size // 2, self.board.size // 2)
            
        best_move = None
        best_score = float('-inf')
        
        moves_with_scores = []
        for x, y in possible_moves:
            self.board.put_stone(x, y, Player.ME)
            score = Evaluator.evaluate_board(self.board)
            self.board.remove_stone(x, y)
            moves_with_scores.append((score, x, y))
            
        moves_with_scores.sort(reverse=True)
        
        for depth in range(1, self.max_depth + 1):
            if not self.is_time_left():
                break
                
            alpha = float('-inf')
            beta = float('inf')
            
            for _, x, y in moves_with_scores[:10]:
                if not self.is_time_left():
                    break
                    
                self.board.put_stone(x, y, Player.ME)
                
                if self.board.check_win(x, y):
                    self.board.remove_stone(x, y)
                    return (x, y)
                    
                score = self.minimax(depth - 1, alpha, beta, False)
                self.board.remove_stone(x, y)
                
                if score > best_score:
                    best_score = score
                    best_move = (x, y)
                    
                alpha = max(alpha, score)
                
        return best_move if best_move else moves_with_scores[0][1:]
        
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

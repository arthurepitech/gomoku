#!/usr/bin/env python3

import time
from typing import Tuple, Optional, Set
from board import Board, Player
from evaluator import Evaluator

class AI:
    def __init__(self, board: Board):
        self.board = board
        self.max_depth = 6
        self.time_limit = 4.8
        self.start_time = 0
        self.pattern_weights = {
            "FIVE": 1000000,
            "OPEN_FOUR": 500000,
            "FOUR": 100000,
            "OPEN_THREE": 50000,
            "THREE": 10000,
            "OPEN_TWO": 1000,
            "TWO": 100,
            "DEFENSIVE_MULTIPLIER": 2.5,
            "OFFENSIVE_MULTIPLIER": 1.8,
            "CENTER_WEIGHT": 1.5,
            "THREAT_CHAIN_BONUS": 2.0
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
            
            winning_move = self.check_winning_moves(possible_moves)
            if winning_move:
                return winning_move

            critical_defense = self.check_critical_threats(possible_moves)
            if critical_defense:
                return critical_defense

            moves_with_scores = []
            for x, y in possible_moves:
                score = self.evaluate_move_comprehensive(x, y)
                moves_with_scores.append((score, x, y))

            top_moves = sorted(moves_with_scores, reverse=True)[:5]
            best_move = None
            best_score = float('-inf')

            for _, x, y in top_moves:
                self.board.put_stone(x, y, Player.ME)
                score = self.minimax(3, float('-inf'), float('inf'), False)
                self.board.remove_stone(x, y)
                
                if score > best_score:
                    best_score = score
                    best_move = (x, y)

            return best_move if best_move else moves_with_scores[0][1:]

        except Exception as e:
            if possible_moves:
                return next(iter(possible_moves))
            return (self.board.size // 2, self.board.size // 2)

    def minimax(self, depth: int, alpha: float, beta: float, maximizing: bool) -> float:
        if depth == 0 or not self.is_time_left():
            return Evaluator.evaluate_board(self.board)

        possible_moves = self.board.get_neighbors(distance=2)
        
        if maximizing:
            for x, y in possible_moves:
                self.board.put_stone(x, y, Player.ME)
                if self.board.check_win(x, y):
                    self.board.remove_stone(x, y)
                    return Evaluator.FIVE * 2
                self.board.remove_stone(x, y)
        else:
            for x, y in possible_moves:
                self.board.put_stone(x, y, Player.OPPONENT)
                if self.board.check_win(x, y):
                    self.board.remove_stone(x, y)
                    return -Evaluator.FIVE * 2
                self.board.remove_stone(x, y)

        moves_with_scores = []
        for x, y in possible_moves:
            self.board.put_stone(x, y, Player.ME if maximizing else Player.OPPONENT)
            score = Evaluator.evaluate_position(self.board, x, y)
            self.board.remove_stone(x, y)
            moves_with_scores.append((score, x, y))
        
        moves_with_scores.sort(reverse=maximizing)
        
        if maximizing:
            max_eval = float('-inf')
            for _, x, y in moves_with_scores[:10]:
                self.board.put_stone(x, y, Player.ME)
                eval = self.minimax(depth - 1, alpha, beta, False)
                self.board.remove_stone(x, y)
                
                max_eval = max(max_eval, eval)
                alpha = max(alpha, eval)
                if beta <= alpha:
                    break
            return max_eval
        else:
            min_eval = float('inf')
            for _, x, y in moves_with_scores[:10]:
                self.board.put_stone(x, y, Player.OPPONENT)
                eval = self.minimax(depth - 1, alpha, beta, True)
                self.board.remove_stone(x, y)
                
                min_eval = min(min_eval, eval)
                beta = min(beta, eval)
                if beta <= alpha:
                    break
            return min_eval

    def check_winning_moves(self, possible_moves: Set[Tuple[int, int]]) -> Optional[Tuple[int, int]]:

        for x, y in possible_moves:
            self.board.put_stone(x, y, Player.ME)
            if self.board.check_win(x, y):
                self.board.remove_stone(x, y)
                return (x, y)
            self.board.remove_stone(x, y)
        return None

    def check_critical_threats(self, possible_moves: Set[Tuple[int, int]]) -> Optional[Tuple[int, int]]:

        for x, y in possible_moves:
            self.board.put_stone(x, y, Player.OPPONENT)
            if self.board.check_win(x, y):
                self.board.remove_stone(x, y)
                return (x, y)
            
            threat_score = Evaluator.evaluate_threats(self.board, x, y, Player.OPPONENT)
            if threat_score >= Evaluator.OPEN_FOUR * 2:
                self.board.remove_stone(x, y)
                return (x, y)
            
            self.board.remove_stone(x, y)
        return None

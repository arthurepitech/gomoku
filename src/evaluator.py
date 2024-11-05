#!/usr/bin/env python3

from typing import List, Tuple
from board import Board, Player

class Evaluator:
    FIVE = 10000000
    OPEN_FOUR = 1000000
    FOUR = 500000
    OPEN_THREE = 100000
    THREE = 50000
    OPEN_TWO = 10000
    TWO = 5000
    
    _pattern_cache = {}
    
    @staticmethod
    def clear_cache():
        Evaluator._pattern_cache.clear()
        
    @staticmethod
    def evaluate_direction(board: Board, x: int, y: int, dx: int, dy: int, player: Player) -> int:
        cache_key = (x, y, dx, dy, player, board.last_move)
        if cache_key in Evaluator._pattern_cache:
            return Evaluator._pattern_cache[cache_key]
            
        count = 0
        open_ends = 0
        blocks = 0
        
        for i in range(1, 6):
            nx, ny = x + dx*i, y + dy*i
            if not (0 <= nx < board.size and 0 <= ny < board.size):
                blocks += 1
                break
            if board.board[ny][nx] == player:
                count += 1
            elif board.board[ny][nx] == Player.EMPTY:
                open_ends += 1
                break
            else:
                blocks += 1
                break
                
        for i in range(1, 6):
            nx, ny = x - dx*i, y - dy*i
            if not (0 <= nx < board.size and 0 <= ny < board.size):
                blocks += 1
                break
            if board.board[ny][nx] == player:
                count += 1
            elif board.board[ny][nx] == Player.EMPTY:
                open_ends += 1
                break
            else:
                blocks += 1
                break
                
        distance_penalty = 0
        if count > 0:
            for i in range(1, 4):
                nx1, ny1 = x + dx*i, y + dy*i
                nx2, ny2 = x - dx*i, y - dy*i
                if (0 <= nx1 < board.size and 0 <= ny1 < board.size and 
                    board.board[ny1][nx1] == Player.EMPTY):
                    distance_penalty += 100
                if (0 <= nx2 < board.size and 0 <= ny2 < board.size and 
                    board.board[ny2][nx2] == Player.EMPTY):
                    distance_penalty += 100
                    
        center_x = board.size // 2
        center_y = board.size // 2
        distance_to_center = abs(x - center_x) + abs(y - center_y)
        center_bonus = max(0, (15 - distance_to_center) * 200)
                
        # Ajout d'un bonus pour les menaces immédiates
        threat_bonus = 0
        if count >= 3:
            if open_ends == 2:
                threat_bonus = Evaluator.OPEN_FOUR
            elif open_ends == 1:
                threat_bonus = Evaluator.FOUR
                
        # Bonus défensif plus agressif
        defensive_bonus = 0
        if player == Player.OPPONENT and count >= 3:
            defensive_bonus = Evaluator.OPEN_FOUR * 2
                
        if count >= 4:
            result = Evaluator.FIVE
        elif count == 3:
            if open_ends == 2:
                result = Evaluator.OPEN_FOUR + center_bonus - distance_penalty + threat_bonus + defensive_bonus
            elif open_ends == 1:
                result = Evaluator.FOUR + center_bonus - distance_penalty + threat_bonus + defensive_bonus
        elif count == 2:
            if open_ends == 2:
                result = Evaluator.OPEN_THREE + center_bonus - distance_penalty + threat_bonus + defensive_bonus
            elif open_ends == 1:
                result = Evaluator.THREE + center_bonus - distance_penalty + threat_bonus + defensive_bonus
        elif count == 1:
            if open_ends == 2:
                result = Evaluator.OPEN_TWO + center_bonus - distance_penalty + threat_bonus + defensive_bonus
            elif open_ends == 1:
                result = Evaluator.TWO + center_bonus - distance_penalty + threat_bonus + defensive_bonus
        else:
            result = center_bonus
        
        Evaluator._pattern_cache[cache_key] = result
        return result

    @staticmethod
    def evaluate_position(board: Board, x: int, y: int) -> int:
        if board.board[y][x] == Player.EMPTY:
            return 0
            
        directions = [(1,0), (0,1), (1,1), (1,-1)]
        player = board.board[y][x]
        score = 0
        
        for dx, dy in directions:
            score += Evaluator.evaluate_direction(board, x, y, dx, dy, player)
            
        return score if player == Player.ME else -score

    @staticmethod
    def evaluate_board(board: Board) -> int:
        score = 0
        for y in range(board.size):
            for x in range(board.size):
                score += Evaluator.evaluate_position(board, x, y)
        return score

    def evaluate_move(self, x: int, y: int) -> float:
        score = 0
        
        directions = [(0,1), (1,0), (1,1), (1,-1)]
        for dx, dy in directions:
            ally_count = self.count_stones(x, y, dx, dy, Player.ME)
            enemy_count = self.count_stones(x, y, dx, dy, Player.OPPONENT)
            
            if enemy_count >= 3:
                score += self.pattern_weights["FOUR"]

            if ally_count >= 3:
                score += self.pattern_weights["OPEN_FOUR"]
                
            center_dist = abs(x - self.board.size//2) + abs(y - self.board.size//2)
            score += (self.board.size - center_dist) * 10
            
            if self.has_neighbor(x, y, 2):
                score += 500

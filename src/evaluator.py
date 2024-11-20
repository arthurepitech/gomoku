#!/usr/bin/env python3

from typing import List, Tuple
from board import Board, Player

class Evaluator:
    FIVE = 20000000
    OPEN_FOUR = 5000000
    FOUR = 2000000
    OPEN_THREE = 1000000
    THREE = 200000
    OPEN_TWO = 50000
    TWO = 20000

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

        threat_bonus = 0
        if count >= 3:
            if open_ends == 2:
                threat_bonus = Evaluator.OPEN_FOUR
            elif open_ends == 1:
                threat_bonus = Evaluator.FOUR

        defensive_bonus = 0
        if player == Player.OPPONENT:
            if count >= 3:
                if open_ends == 2:
                    defensive_bonus = Evaluator.OPEN_FOUR * 3
                elif open_ends == 1:
                    defensive_bonus = Evaluator.FOUR * 2
            elif count == 2 and open_ends == 2:
                defensive_bonus = Evaluator.OPEN_THREE * 2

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
        
        if player == Player.ME:
            attack_score = Evaluator.evaluate_attack_sequence(board, x, y, player)
            score += attack_score * 1.5
            
            center_x, center_y = board.size // 2, board.size // 2
            distance_to_center = abs(x - center_x) + abs(y - center_y)
            if distance_to_center < 6:
                score += Evaluator.OPEN_TWO * (6 - distance_to_center)

            defensive_score = Evaluator.evaluate_defensive_threats(board, x, y)
            score += defensive_score * 1.2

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

    @staticmethod
    def evaluate_threats(board: Board, x: int, y: int, player: Player) -> int:
        threat_score = 0
        directions = [(1,0), (0,1), (1,1), (1,-1)]
        
        for dx, dy in directions:
            count = 1
            spaces = 0
            blocks = 0
            
            for direction in [1, -1]:
                consecutive = 0
                space_found = False
                
                for i in range(1, 5):
                    nx, ny = x + dx*i*direction, y + dy*i*direction
                    if not (0 <= nx < board.size and 0 <= ny < board.size):
                        blocks += 1
                        break
                        
                    if board.board[ny][nx] == player:
                        if space_found:
                            threat_score += Evaluator.THREE * 1.5
                        consecutive += 1
                        count += 1
                    elif board.board[ny][nx] == Player.EMPTY:
                        if not space_found and consecutive >= 2:
                            space_found = True
                            spaces += 1
                        else:
                            break
                    else:
                        blocks += 1
                        break
            
            # Évaluation des menaces
            if count >= 4:  # Quatre pierres alignées
                if blocks == 0:
                    threat_score += Evaluator.OPEN_FOUR * 3  # Menace critique
                elif blocks == 1:
                    threat_score += Evaluator.FOUR * 2
            elif count == 3:  # Trois pierres alignées
                if blocks == 0:
                    if spaces >= 2:
                        threat_score += Evaluator.OPEN_THREE * 2  # Menace double
                    else:
                        threat_score += Evaluator.OPEN_THREE
                elif blocks == 1 and spaces >= 1:
                    threat_score += Evaluator.THREE
            elif count == 2:  # Deux pierres alignées
                if blocks == 0 and spaces >= 2:
                    threat_score += Evaluator.OPEN_TWO * 1.5
                    
        return threat_score

    @staticmethod
    def evaluate_attack_sequence(board: Board, x: int, y: int, player: Player) -> int:
        attack_score = 0
        directions = [(1,0), (0,1), (1,1), (1,-1)]
        
        for dx, dy in directions:
            consecutive = 0
            gaps = 0
            sequence = []
            
            for direction in [1, -1]:
                for i in range(1, 5):
                    nx, ny = x + dx*i*direction, y + dy*i*direction
                    if not (0 <= nx < board.size and 0 <= ny < board.size):
                        break
                        
                    stone = board.board[ny][nx]
                    sequence.append(stone)
                    
                    if stone == player:
                        consecutive += 1
                    elif stone == Player.EMPTY:
                        gaps += 1
                        if gaps > 1:
                            break
                    else:
                        break
            
            if consecutive >= 3:
                if gaps == 0:
                    attack_score += Evaluator.OPEN_FOUR * 2
                elif gaps == 1:
                    attack_score += Evaluator.FOUR * 1.5
                    
            elif consecutive == 2 and gaps <= 1:
                attack_score += Evaluator.OPEN_THREE * 1.2

        return attack_score

    @staticmethod
    def evaluate_defensive_threats(board: Board, x: int, y: int) -> int:
        defensive_score = 0
        directions = [(1,0), (0,1), (1,1), (1,-1)]
        
        for dx, dy in directions:
            # Analyse dans les deux directions
            for direction in [1, -1]:
                # Analyse des séquences de l'adversaire
                opponent_sequence = []
                empty_count = 0
                
                for i in range(1, 6):
                    nx, ny = x + dx*i*direction, y + dy*i*direction
                    if not (0 <= nx < board.size and 0 <= ny < board.size):
                        break
                        
                    stone = board.board[ny][nx]
                    opponent_sequence.append(stone)
                    
                    if stone == Player.EMPTY:
                        empty_count += 1
                    elif stone != Player.OPPONENT:
                        break

                # Évaluation des menaces
                opponent_count = opponent_sequence.count(Player.OPPONENT)
                
                # Menaces critiques (priorité maximale)
                if opponent_count == 4:
                    defensive_score += Evaluator.FIVE * 3
                elif opponent_count == 3 and empty_count == 1:
                    defensive_score += Evaluator.OPEN_FOUR * 2
                # Menaces sérieuses
                elif opponent_count == 3 and empty_count >= 2:
                    defensive_score += Evaluator.OPEN_THREE * 1.5
                # Menaces potentielles
                elif opponent_count == 2 and empty_count >= 2:
                    defensive_score += Evaluator.OPEN_TWO

        return defensive_score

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
            "FIVE": 5000000,
            "OPEN_FOUR": 2000000,
            "FOUR": 500000,
            "OPEN_THREE": 250000,
            "THREE": 50000,
            "OPEN_TWO": 5000,
            "TWO": 1000,
            "DEFENSIVE_MULTIPLIER": 6.0,
            "OFFENSIVE_MULTIPLIER": 1.5,
            "CENTER_WEIGHT": 2.0,
            "THREAT_CHAIN_BONUS": 2.5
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
            
            critical_move = None
            max_critical_score = 0
            
            for x, y in possible_moves:
                critical_score = self.detect_critical_patterns(x, y)
                defensive_position_score = self.evaluate_defensive_position(x, y)
                total_critical_score = critical_score + defensive_position_score
                
                if total_critical_score > max_critical_score:
                    max_critical_score = total_critical_score
                    critical_move = (x, y)
                
            if max_critical_score >= self.pattern_weights["OPEN_THREE"]:
                return critical_move
            
            best_move = None
            best_score = float('-inf')
            
            for x, y in possible_moves:
                self.board.put_stone(x, y, Player.ME)
                
                defense_score = self.detect_critical_patterns(x, y) * 1.5
                position_score = Evaluator.evaluate_position(self.board, x, y)
                defensive_position_score = self.evaluate_defensive_position(x, y)
                
                total_score = (
                    defense_score * self.pattern_weights["DEFENSIVE_MULTIPLIER"] +
                    position_score +
                    defensive_position_score * 1.2
                )
                
                self.board.remove_stone(x, y)
                
                if total_score > best_score:
                    best_score = total_score
                    best_move = (x, y)
                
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
        best_defensive_move = None
        max_threat_score = 0
        
        for x, y in possible_moves:
            self.board.put_stone(x, y, Player.OPPONENT)
            if self.board.check_win(x, y):
                self.board.remove_stone(x, y)
                return (x, y)
            self.board.remove_stone(x, y)

        for x, y in possible_moves:
            alignments = Evaluator.detect_dangerous_alignments(self.board, x, y)
            for alignment in alignments:
                if alignment["opponent_count"] >= 3:
                    best_block = self.find_best_blocking_point(alignment, possible_moves)
                    if best_block:
                        return best_block

        for x, y in possible_moves:
            threat_score = self.evaluate_defensive_necessity(x, y)
            if threat_score > max_threat_score:
                max_threat_score = threat_score
                best_defensive_move = (x, y)

        return best_defensive_move if max_threat_score > Evaluator.OPEN_THREE else None

    def find_best_blocking_point(self, alignment: dict, possible_moves: Set[Tuple[int, int]]) -> Optional[Tuple[int, int]]:
        best_block = None
        best_score = -1
        
        for space in alignment["critical_spaces"]:
            x, y = space["position"]
            if (x, y) not in possible_moves:
                continue
            
            score = space["threat_level"]
            
            self.board.put_stone(x, y, Player.ME)
            
            for dx, dy in [(1,0), (0,1), (1,1), (1,-1)]:
                if (dx, dy) != alignment["direction"]:
                    if self.check_blocking_effectiveness(x, y, dx, dy):
                        score *= 1.5
            
            attack_potential = Evaluator.evaluate_attack_sequence(self.board, x, y, Player.ME)
            score += attack_potential * 0.3
            
            self.board.remove_stone(x, y)
            
            if score > best_score:
                best_score = score
                best_block = (x, y)
        
        return best_block

    def check_blocking_effectiveness(self, x: int, y: int, dx: int, dy: int) -> bool:
        opponent_count = 0
        max_consecutive = 0
        current_consecutive = 0
        
        for direction in [-1, 1]:
            for i in range(1, 5):
                nx, ny = x + dx*i*direction, y + dy*i*direction
                if not (0 <= nx < self.board.size and 0 <= ny < self.board.size):
                    break
                    
                stone = self.board.board[ny][nx]
                if stone == Player.OPPONENT:
                    current_consecutive += 1
                    opponent_count += 1
                else:
                    max_consecutive = max(max_consecutive, current_consecutive)
                    current_consecutive = 0
                    if stone != Player.EMPTY:
                        break
        
        max_consecutive = max(max_consecutive, current_consecutive)
        return opponent_count >= 2 and max_consecutive >= 2

    def evaluate_defensive_necessity(self, x: int, y: int) -> int:
        score = 0
        directions = [(1,0), (0,1), (1,1), (1,-1)]
        
        self.board.put_stone(x, y, Player.OPPONENT)
        
        for dx, dy in directions:
            consecutive = 1
            spaces = 0
            blocked = 0
            
            for direction in [-1, 1]:
                for i in range(1, 5):
                    nx, ny = x + dx*i*direction, y + dy*i*direction
                    if not (0 <= nx < self.board.size and 0 <= ny < self.board.size):
                        blocked += 1
                        break
                        
                    stone = self.board.board[ny][nx]
                    if stone == Player.OPPONENT:
                        consecutive += 1
                    elif stone == Player.EMPTY:
                        if spaces < 2:
                            spaces += 1
                        else:
                            break
                    else:
                        blocked += 1
                        break
            
            if consecutive >= 4:
                score += Evaluator.FIVE * 2
            elif consecutive == 3:
                if blocked == 0:
                    score += Evaluator.OPEN_FOUR * 1.5
                elif blocked == 1:
                    score += Evaluator.FOUR
            elif consecutive == 2:
                if blocked == 0 and spaces >= 2:
                    score += Evaluator.OPEN_THREE
        
        self.board.remove_stone(x, y)
        return score

    def analyze_game_state(self) -> dict:
        state = {
            "phase": "EARLY_GAME",
            "under_attack": False,
            "has_advantage": False,
            "threat_level": 0,
            "center_control": 0,
            "opponent_patterns": [],
            "our_patterns": [],
            "critical_zones": set()
        }
        
        moves_count = len(self.board.moves)
        if moves_count < 10:
            state["phase"] = "EARLY_GAME"
        elif moves_count < 25:
            state["phase"] = "MID_GAME"
        else:
            state["phase"] = "LATE_GAME"
        
        center = self.board.size // 2
        center_zone = [(x, y) for x in range(center-2, center+3) 
                       for y in range(center-2, center+3)]
        
        for x, y in center_zone:
            if self.board.board[y][x] == Player.ME:
                state["center_control"] += 1
            elif self.board.board[y][x] == Player.OPPONENT:
                state["center_control"] -= 1
        
        for x, y in self.board.get_neighbors(distance=2):
            self.board.put_stone(x, y, Player.OPPONENT)
            threat_score = Evaluator.evaluate_threats(self.board, x, y, Player.OPPONENT)
            self.board.remove_stone(x, y)
            
            if threat_score >= Evaluator.OPEN_THREE:
                state["under_attack"] = True
                state["threat_level"] += 1
                state["critical_zones"].add((x, y))
            
            self.board.put_stone(x, y, Player.ME)
            our_score = Evaluator.evaluate_threats(self.board, x, y, Player.ME)
            self.board.remove_stone(x, y)
            
            if our_score >= Evaluator.OPEN_THREE:
                state["has_advantage"] = True
        
        return state

    def get_early_game_move(self, possible_moves: Set[Tuple[int, int]]) -> Tuple[int, int]:
        best_move = None
        best_score = float('-inf')
        
        for x, y in possible_moves:
            score = 0
            center = self.board.size // 2
            distance_to_center = abs(x - center) + abs(y - center)
            score += (10 - distance_to_center) * 100
            
            self.board.put_stone(x, y, Player.ME)
            for dx, dy in [(1,0), (0,1), (1,1), (1,-1)]:
                score += Evaluator.evaluate_direction(self.board, x, y, dx, dy, Player.ME) * 0.5
            self.board.remove_stone(x, y)
            
            if score > best_score:
                best_score = score
                best_move = (x, y)
        
        return best_move

    def get_mid_game_move(self, possible_moves: Set[Tuple[int, int]], game_state: dict) -> Tuple[int, int]:
        scored_moves = []
        
        for x, y in possible_moves:
            self.board.put_stone(x, y, Player.ME)
            
            position_score = Evaluator.evaluate_position(self.board, x, y)
            attack_score = Evaluator.evaluate_attack_sequence(self.board, x, y, Player.ME)
            defensive_score = Evaluator.evaluate_defensive_threats(self.board, x, y)
            
            if game_state["under_attack"]:
                defensive_mult = 2.0
                attack_mult = 0.8
            elif game_state["has_advantage"]:
                defensive_mult = 0.8
                attack_mult = 2.0
            else:
                defensive_mult = 1.2
                attack_mult = 1.2
            
            total_score = (
                position_score * 1.0 +
                attack_score * attack_mult +
                defensive_score * defensive_mult
            )
            
            if self.creates_multiple_threats(x, y):
                total_score *= 1.5
            
            self.board.remove_stone(x, y)
            scored_moves.append((total_score, x, y))
        
        scored_moves.sort(reverse=True)
        return scored_moves[0][1:]

    def get_late_game_move(self, possible_moves: Set[Tuple[int, int]], game_state: dict) -> Tuple[int, int]:
        critical_move = self.check_critical_threats(possible_moves)
        if critical_move:
            return critical_move
        
        scored_moves = []
        for x, y in possible_moves:
            self.board.put_stone(x, y, Player.ME)
            
            attack_score = Evaluator.evaluate_attack_sequence(self.board, x, y, Player.ME) * 2
            threat_chain_score = Evaluator.evaluate_threat_chains(self.board, x, y, Player.ME) * 1.5
            winning_potential = self.evaluate_winning_potential(x, y) * 3
            
            total_score = attack_score + threat_chain_score + winning_potential
            
            if game_state["under_attack"]:
                defensive_score = Evaluator.evaluate_defensive_threats(self.board, x, y) * 2
                total_score += defensive_score
            
            self.board.remove_stone(x, y)
            scored_moves.append((total_score, x, y))
        
        scored_moves.sort(reverse=True)
        return scored_moves[0][1:]

    def evaluate_winning_potential(self, x: int, y: int) -> int:
        score = 0
        directions = [(1,0), (0,1), (1,1), (1,-1)]
        
        for dx, dy in directions:
            consecutive = 1
            spaces = 0
            for direction in [-1, 1]:
                for i in range(1, 4):
                    nx, ny = x + dx*i*direction, y + dy*i*direction
                    if not (0 <= nx < self.board.size and 0 <= ny < self.board.size):
                        break
                    stone = self.board.board[ny][nx]
                    if stone == Player.ME:
                        consecutive += 1
                    elif stone == Player.EMPTY:
                        spaces += 1
                        break
                    else:
                        break
                    
            if consecutive >= 3 and spaces >= 2:
                score += consecutive * 1000
            
        return score

    def creates_multiple_threats(self, x: int, y: int) -> bool:
        threat_count = 0
        self.board.put_stone(x, y, Player.ME)
        
        directions = [(1,0), (0,1), (1,1), (1,-1)]
        for dx, dy in directions:
            if Evaluator.evaluate_direction(self.board, x, y, dx, dy, Player.ME) >= Evaluator.THREE:
                threat_count += 1
                if threat_count >= 2:
                    self.board.remove_stone(x, y)
                    return True
                
        self.board.remove_stone(x, y)
        return False

    def evaluate_threat_chains(self, x: int, y: int) -> int:
        score = 0
        directions = [(1,0), (0,1), (1,1), (1,-1)]
        
        for dx, dy in directions:
            consecutive = 1
            spaces = 0
            blocked = 0
            threats = []
            
            for direction in [-1, 1]:
                for i in range(1, 5):
                    nx, ny = x + dx*i*direction, y + dy*i*direction
                    if not (0 <= nx < self.board.size and 0 <= ny < self.board.size):
                        blocked += 1
                        break
                        
                    stone = self.board.board[ny][nx]
                    if stone == Player.ME:
                        consecutive += 1
                    elif stone == Player.EMPTY:
                        if spaces < 2:
                            spaces += 1
                            threats.append((nx, ny))
                        else:
                            break
                    else:
                        blocked += 1
                        break
            
            if consecutive >= 4:
                score += self.pattern_weights["FIVE"] * 2
            elif consecutive == 3:
                if blocked == 0:
                    score += self.pattern_weights["OPEN_FOUR"] * 1.5
                elif blocked == 1:
                    score += self.pattern_weights["FOUR"]
            elif consecutive == 2:
                if blocked == 0 and spaces >= 2:
                    score += self.pattern_weights["OPEN_THREE"] * 1.2
                
            if len(threats) >= 2:
                score *= self.pattern_weights["THREAT_CHAIN_BONUS"]
            
        return score

    def detect_critical_patterns(self, x: int, y: int) -> float:
        score = 0
        directions = [(1,0), (0,1), (1,1), (1,-1)]
        
        self.board.put_stone(x, y, Player.OPPONENT)
        
        if self.board.check_win(x, y):
            self.board.remove_stone(x, y)
            return self.pattern_weights["FIVE"] * 4
        
        for dx, dy in directions:
            consecutive = 1
            open_ends = 0
            spaces_before = 0
            spaces_after = 0

            for direction in [-1, 1]:
                space_count = 0
                for i in range(1, 6):
                    nx, ny = x + dx*i*direction, y + dy*i*direction
                    if not (0 <= nx < self.board.size and 0 <= ny < self.board.size):
                        break
                        
                    stone = self.board.board[ny][nx]
                    if stone == Player.OPPONENT:
                        consecutive += 1
                    elif stone == Player.EMPTY:
                        if space_count < 2:
                            space_count += 1
                            if direction == -1:
                                spaces_before += 1
                            else:
                                spaces_after += 1
                            open_ends += 1
                        break
                    else:
                        break
            
            if consecutive >= 4:
                score += self.pattern_weights["FIVE"] * 3
            elif consecutive == 3:
                if open_ends == 2:
                    score += self.pattern_weights["OPEN_FOUR"] * 2.5
                elif open_ends == 1:
                    score += self.pattern_weights["FOUR"] * 2
                if spaces_before == 1 and spaces_after == 1:
                    score *= 1.5
            elif consecutive == 2:
                if open_ends == 2:
                    score += self.pattern_weights["OPEN_THREE"] * 2
                    if spaces_before >= 1 and spaces_after >= 1:
                        score *= 1.3
                    
        self.board.remove_stone(x, y)
        return score

    def evaluate_defensive_position(self, x: int, y: int) -> float:
        score = 0
        directions = [(1,0), (0,1), (1,1), (1,-1)]
        
        blocking_lines = 0
        for dx, dy in directions:
            opponent_stones = 0
            for direction in [-1, 1]:
                for i in range(1, 4):
                    nx, ny = x + dx*i*direction, y + dy*i*direction
                    if not (0 <= nx < self.board.size and 0 <= ny < self.board.size):
                        break
                    if self.board.board[ny][nx] == Player.OPPONENT:
                        opponent_stones += 1
                    elif self.board.board[ny][nx] == Player.ME:
                        break
                    
            if opponent_stones >= 2:
                blocking_lines += 1
                score += opponent_stones * 1000
                
        if blocking_lines >= 2:
            score *= 1.5
            
        center = self.board.size // 2
        distance_to_center = abs(x - center) + abs(y - center)
        if distance_to_center < 6:
            score *= (1.2 - distance_to_center * 0.05)
            
        return score

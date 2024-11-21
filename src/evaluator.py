#!/usr/bin/env python3

from typing import List, Tuple
from board import Board, Player

class Evaluator:
    FIVE = 50000000
    OPEN_FOUR = 10000000
    FOUR = 5000000
    OPEN_THREE = 2000000
    THREE = 400000
    OPEN_TWO = 100000
    TWO = 50000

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

            sequence = []
            for direction in [1, -1]:
                for i in range(1, 6):
                    nx, ny = x + dx*i*direction, y + dy*i*direction
                    if not (0 <= nx < board.size and 0 <= ny < board.size):
                        blocks += 1
                        break

                    stone = board.board[ny][nx]
                    sequence.append(stone)

                    if stone == player:
                        count += 1
                    elif stone == Player.EMPTY:
                        if len(sequence) <= 4:
                            spaces += 1
                        if spaces > 2:
                            break
                    else:
                        blocks += 1
                        break

            if count >= 4:
                if blocks == 0:
                    threat_score += Evaluator.OPEN_FOUR * 4
                elif blocks == 1:
                    threat_score += Evaluator.FOUR * 3
            elif count == 3:
                if blocks == 0:
                    if spaces >= 2:
                        threat_score += Evaluator.OPEN_THREE * 3
                    else:
                        threat_score += Evaluator.OPEN_THREE * 2
                elif blocks == 1 and spaces >= 1:
                    threat_score += Evaluator.THREE * 2
            elif count == 2 and blocks == 0:
                if spaces >= 2:
                    threat_score += Evaluator.OPEN_TWO * 2
                    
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
            for direction in [1, -1]:
                opponent_sequence = []
                empty_count = 0
                
                for i in range(1, 7):
                    nx, ny = x + dx*i*direction, y + dy*i*direction
                    if not (0 <= nx < board.size and 0 <= ny < board.size):
                        break
                        
                    stone = board.board[ny][nx]
                    opponent_sequence.append(stone)
                    
                    if stone == Player.EMPTY:
                        empty_count += 1
                    elif stone != Player.OPPONENT:
                        break

                opponent_count = opponent_sequence.count(Player.OPPONENT)
                
                if opponent_count == 4:
                    defensive_score += Evaluator.FIVE * 4
                elif opponent_count == 3 and empty_count == 1:
                    defensive_score += Evaluator.OPEN_FOUR * 3
                elif opponent_count == 3 and empty_count >= 2:
                    defensive_score += Evaluator.OPEN_THREE * 2
                elif opponent_count == 2 and empty_count >= 2:
                    defensive_score += Evaluator.OPEN_TWO * 1.5

        return defensive_score

    @staticmethod
    def evaluate_threat_chains(board: Board, x: int, y: int, player: Player) -> int:
        chain_score = 0
        directions = [(1,0), (0,1), (1,1), (1,-1)]
        
        for dx, dy in directions:
            consecutive = 0
            empty_spaces = []
            
            for direction in [1, -1]:
                for i in range(1, 6):
                    nx, ny = x + dx*i*direction, y + dy*i*direction
                    if not (0 <= nx < board.size and 0 <= ny < board.size):
                        break
                        
                    if board.board[ny][nx] == player:
                        consecutive += 1
                    elif board.board[ny][nx] == Player.EMPTY:
                        empty_spaces.append((nx, ny))
                    else:
                        break
                    
            if consecutive >= 2:
                for ex, ey in empty_spaces:
                    board.put_stone(ex, ey, player)
                    threat_score = Evaluator.evaluate_threats(board, ex, ey, player)
                    chain_score += threat_score * 0.5
                    board.remove_stone(ex, ey)
                    
        return chain_score

    @staticmethod
    def evaluate_defensive_value(board: Board, x: int, y: int) -> int:
        defensive_score = 0
        directions = [(1,0), (0,1), (1,1), (1,-1)]
        
        for dx, dy in directions:
            forward_threat = 0
            forward_space = 0
            forward_stones = []
            
            backward_threat = 0
            backward_space = 0
            backward_stones = []
            
            for i in range(1, 5):
                nx, ny = x + dx*i, y + dy*i
                if not (0 <= nx < board.size and 0 <= ny < board.size):
                    break
                stone = board.board[ny][nx]
                forward_stones.append(stone)
                if stone == Player.OPPONENT:
                    forward_threat += 1
                elif stone == Player.EMPTY:
                    forward_space += 1
                    if forward_space > 2:
                        break
                else:
                    break
                
            for i in range(1, 5):
                nx, ny = x - dx*i, y - dy*i
                if not (0 <= nx < board.size and 0 <= ny < board.size):
                    break
                stone = board.board[ny][nx]
                backward_stones.append(stone)
                if stone == Player.OPPONENT:
                    backward_threat += 1
                elif stone == Player.EMPTY:
                    backward_space += 1
                    if backward_space > 2:
                        break
                else:
                    break

            total_threat = forward_threat + backward_threat
            total_space = forward_space + backward_space
            
            if total_threat >= 3:
                if total_space >= 2:
                    defensive_score += Evaluator.OPEN_FOUR * 3
                else:
                    defensive_score += Evaluator.FOUR * 2
            elif total_threat == 2:
                if total_space >= 3:
                    defensive_score += Evaluator.OPEN_THREE * 2
                elif total_space >= 1:
                    defensive_score += Evaluator.THREE * 1.5
            
            if forward_threat > 0 and backward_threat > 0:
                defensive_score *= 1.5

        return defensive_score

    @staticmethod
    def analyze_sequence(board: Board, x: int, y: int, dx: int, dy: int, length: int = 6) -> dict:
        sequence = []
        spaces_before = []
        spaces_after = []
        
        for i in range(1, length):
            nx, ny = x + dx*i, y + dy*i
            if not (0 <= nx < board.size and 0 <= ny < board.size):
                break
            stone = board.board[ny][nx]
            if stone == Player.EMPTY:
                spaces_after.append((nx, ny))
            else:
                sequence.append(stone)
                if stone != Player.OPPONENT:
                    break
                
        for i in range(1, length):
            nx, ny = x - dx*i, y - dy*i
            if not (0 <= nx < board.size and 0 <= ny < board.size):
                break
            stone = board.board[ny][nx]
            if stone == Player.EMPTY:
                spaces_before.append((nx, ny))
            else:
                sequence.insert(0, stone)
                if stone != Player.OPPONENT:
                    break

        return {
            "sequence": sequence,
            "spaces_before": spaces_before,
            "spaces_after": spaces_after,
            "opponent_count": sequence.count(Player.OPPONENT),
            "total_length": len(sequence),
            "is_open": bool(spaces_before and spaces_after)
        }

    @staticmethod
    def evaluate_defensive_sequence(board: Board, x: int, y: int) -> int:
        max_threat = 0
        critical_points = []
        directions = [(1,0), (0,1), (1,1), (1,-1)]
        
        for dx, dy in directions:
            seq_data = Evaluator.analyze_sequence(board, x, y, dx, dy)
            
            if seq_data["opponent_count"] >= 3:
                if seq_data["is_open"]:
                    if seq_data["opponent_count"] == 4:
                        return Evaluator.FIVE * 2
                    elif seq_data["opponent_count"] == 3:
                        max_threat = max(max_threat, Evaluator.OPEN_FOUR * 1.5)
                        critical_points.extend(seq_data["spaces_before"])
                        critical_points.extend(seq_data["spaces_after"])
                else:
                    if seq_data["opponent_count"] == 4:
                        max_threat = max(max_threat, Evaluator.FOUR * 2)
                    elif seq_data["opponent_count"] == 3:
                        max_threat = max(max_threat, Evaluator.THREE * 1.5)

        return max_threat

    @staticmethod
    def detect_critical_patterns(board: Board, x: int, y: int) -> List[dict]:
        patterns = []
        directions = [(1,0), (0,1), (1,1), (1,-1)]
        
        for dx, dy in directions:
            forward_stones = []
            backward_stones = []
            
            for i in range(1, 5):
                nx, ny = x + dx*i, y + dy*i
                if not (0 <= nx < board.size and 0 <= ny < board.size):
                    break
                stone = board.board[ny][nx]
                forward_stones.append(stone)
                
            for i in range(1, 5):
                nx, ny = x - dx*i, y - dy*i
                if not (0 <= nx < board.size and 0 <= ny < board.size):
                    break
                stone = board.board[ny][nx]
                backward_stones.insert(0, stone)
                
            full_sequence = backward_stones + [board.board[y][x]] + forward_stones
            
            opponent_stones = full_sequence.count(Player.OPPONENT)
            empty_spaces = full_sequence.count(Player.EMPTY)
            
            if opponent_stones >= 3:
                patterns.append({
                    "direction": (dx, dy),
                    "sequence": full_sequence,
                    "opponent_count": opponent_stones,
                    "empty_count": empty_spaces,
                    "is_open": empty_spaces >= 2,
                    "threat_level": opponent_stones + (1 if empty_spaces >= 2 else 0)
                })
                
        return sorted(patterns, key=lambda x: x["threat_level"], reverse=True)

    @staticmethod
    def detect_dangerous_alignments(board: Board, x: int, y: int) -> List[dict]:
        alignments = []
        directions = [(1,0), (0,1), (1,1), (1,-1)]
        
        for dx, dy in directions:
            opponent_count = 0
            empty_positions = []
            blocked_ends = 0
            sequence = []
            
            for i in range(-4, 5):
                nx, ny = x + dx*i, y + dy*i
                if not (0 <= nx < board.size and 0 <= ny < board.size):
                    blocked_ends += 1
                    continue
                    
                stone = board.board[ny][nx]
                sequence.append((stone, (nx, ny)))
                
                if stone == Player.OPPONENT:
                    opponent_count += 1
                elif stone == Player.EMPTY:
                    empty_positions.append((nx, ny))
                else:
                    blocked_ends += 1

            if opponent_count >= 3:
                critical_spaces = []
                for i, (stone, pos) in enumerate(sequence):
                    if stone == Player.EMPTY:
                        threat_level = 0
                        virtual_sequence = [s for s, _ in sequence]
                        virtual_sequence[i] = Player.OPPONENT
                        
                        consecutive_left = 0
                        consecutive_right = 0
                        idx = i
                        
                        while idx > 0 and virtual_sequence[idx-1] == Player.OPPONENT:
                            consecutive_left += 1
                            idx -= 1
                            
                        idx = i
                        while idx < len(virtual_sequence)-1 and virtual_sequence[idx+1] == Player.OPPONENT:
                            consecutive_right += 1
                            idx += 1
                        
                        total_consecutive = consecutive_left + consecutive_right + 1
                        
                        if total_consecutive >= 4:
                            threat_level = 100
                        elif total_consecutive == 3:
                            if blocked_ends == 0:
                                threat_level = 80
                            else:
                                threat_level = 60
                        
                        if threat_level > 0:
                            critical_spaces.append({
                                "position": pos,
                                "threat_level": threat_level,
                                "consecutive_stones": total_consecutive,
                                "is_open": blocked_ends == 0
                            })
                
                if critical_spaces:
                    alignments.append({
                        "direction": (dx, dy),
                        "opponent_count": opponent_count,
                        "critical_spaces": critical_spaces,
                        "blocked_ends": blocked_ends,
                        "sequence": sequence
                    })
        
        return alignments

    @staticmethod
    def evaluate_defensive_priority(board: Board, x: int, y: int) -> Tuple[int, List[Tuple[int, int]]]:
        alignments = Evaluator.detect_dangerous_alignments(board, x, y)
        if not alignments:
            return (0, [])
            
        critical_positions = []
        max_priority = 0
        
        for alignment in alignments:
            for space in alignment["critical_spaces"]:
                pos = space["position"]
                priority = space["threat_level"]
                
                if space["consecutive_stones"] >= 4:
                    priority *= 2
                elif space["consecutive_stones"] == 3 and space["is_open"]:
                    priority *= 1.5

                other_threats = 0
                board.put_stone(pos[0], pos[1], Player.OPPONENT)
                for dx, dy in [(1,0), (0,1), (1,1), (1,-1)]:
                    if (dx, dy) != alignment["direction"]:
                        if Evaluator.check_direction_threat(board, pos[0], pos[1], dx, dy):
                            other_threats += 1
                board.remove_stone(pos[0], pos[1])
                
                priority *= (1 + 0.5 * other_threats)
                
                if priority > max_priority:
                    max_priority = priority
                    critical_positions = [pos]
                elif priority == max_priority:
                    critical_positions.append(pos)
        
        return (max_priority, critical_positions)

    @staticmethod
    def check_direction_threat(board: Board, x: int, y: int, dx: int, dy: int) -> bool:
        opponent_count = 0
        empty_count = 0

        for direction in [-1, 1]:
            for i in range(1, 5):
                nx, ny = x + dx*i*direction, y + dy*i*direction
                if not (0 <= nx < board.size and 0 <= ny < board.size):
                    break
                stone = board.board[ny][nx]
                if stone == Player.OPPONENT:
                    opponent_count += 1
                elif stone == Player.EMPTY:
                    empty_count += 1
                    if empty_count > 2:
                        break
                else:
                    break

        return opponent_count >= 2 and empty_count >= 1

#!/usr/bin/env python3

class Evaluator:
    @staticmethod
    def evaluate_position(board):
        score = 0
        directions = [(0,1), (1,0), (1,1), (1,-1)]
        
        for y in range(board.size):
            for x in range(board.size):
                if board.get_stone(x, y) == 0:
                    continue
                
                player = board.get_stone(x, y)
                multiplier = 1 if player == 1 else -1
                
                for dx, dy in directions:
                    count = 1
                    blocked = 0
                    spaces = 0
                    
                    for factor in [-1, 1]:
                        nx, ny = x + dx * factor, y + dy * factor
                        consecutive = True
                        
                        while 0 <= nx < board.size and 0 <= ny < board.size:
                            stone = board.get_stone(nx, ny)
                            if stone == player and consecutive:
                                count += 1
                            elif stone == 0:
                                spaces += 1
                                consecutive = False
                            else:
                                blocked += 1
                                break
                            nx += dx * factor
                            ny += dy * factor
                    
                    if count >= 5:
                        return 100000 * multiplier
                    elif count == 4:
                        if blocked == 0:
                            score += 10000 * multiplier
                        elif blocked == 1:
                            score += 1000 * multiplier
                    elif count == 3:
                        if blocked == 0 and spaces > 0:
                            score += 1000 * multiplier
                        elif blocked == 1:
                            score += 100 * multiplier
                    elif count == 2:
                        if blocked == 0:
                            score += 100 * multiplier
                        elif blocked == 1:
                            score += 10 * multiplier
        
        return score 
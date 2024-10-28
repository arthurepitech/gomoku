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
                    
                    for factor in [-1, 1]:
                        nx, ny = x + dx * factor, y + dy * factor
                        while (board.get_stone(nx, ny) == player):
                            count += 1
                            nx += dx * factor
                            ny += dy * factor
                        
                        if board.get_stone(nx, ny) not in [0, None]:
                            blocked += 1
                    
                    if count >= 5:
                        return 10000 * multiplier
                    elif count == 4:
                        score += (1000 if blocked < 2 else 100) * multiplier
                    elif count == 3:
                        score += (100 if blocked < 2 else 10) * multiplier
                    elif count == 2:
                        score += (10 if blocked < 2 else 1) * multiplier
        
        return score 
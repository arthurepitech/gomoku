#!/usr/bin/env python3

class Board:
    def __init__(self, size=20):
        self.size = size
        self.grid = [[0 for _ in range(size)] for _ in range(size)]
    
    def place_stone(self, x, y, player):
        if not self.is_valid_move(x, y):
            return False
        self.grid[y][x] = player
        return True
    
    def get_stone(self, x, y):
        return self.grid[y][x] if 0 <= x < self.size and 0 <= y < self.size else None
    
    def clear(self):
        self.grid = [[0 for _ in range(self.size)] for _ in range(self.size)]
        
    def is_valid_move(self, x, y):
        if not (0 <= x < self.size and 0 <= y < self.size):
            return False
        if self.grid[y][x] != 0:
            return False
            
        self.grid[y][x] = 1
        open_threes = self.count_open_threes(x, y)
        self.grid[y][x] = 0
        
        return open_threes < 2
    
    def count_open_threes(self, x, y):
        directions = [(0,1), (1,0), (1,1), (1,-1)]
        open_threes = 0
        
        for dx, dy in directions:
            if self.check_direction_three(x, y, dx, dy):
                open_threes += 1
        
        return open_threes
    
    def check_direction_three(self, x, y, dx, dy):
        player = self.grid[y][x]
        patterns = [
            [0, player, player, 0],
            [player, 0, player, 0],
            [player, player, 0, 0],
            [0, 0, player, player],
        ]
        
        sequence = []
        for i in range(-2, 2):
            nx = x + dx * i
            ny = y + dy * i
            if 0 <= nx < self.size and 0 <= ny < self.size:
                sequence.append(self.grid[ny][nx])
            else:
                return False
                
        for pattern in patterns:
            matches = True
            for i, val in enumerate(pattern):
                if val != 0 and sequence[i] != val:
                    matches = False
                    break
            if matches:
                nx1, ny1 = x + dx * -3, y + dy * -3
                nx2, ny2 = x + dx * 2, y + dy * 2
                if (0 <= nx1 < self.size and 0 <= ny1 < self.size and 
                    0 <= nx2 < self.size and 0 <= ny2 < self.size):
                    if self.grid[ny1][nx1] == 0 and self.grid[ny2][nx2] == 0:
                        return True
        return False
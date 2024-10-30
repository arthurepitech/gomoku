#! /usr/bin/env python3

from typing import List, Tuple, Set
from enum import Enum

class Player(Enum):
    EMPTY = 0
    ME = 1
    OPPONENT = 2

class Board:
    def __init__(self, size: int = 20):
        self.size = size
        self.board = [[Player.EMPTY for _ in range(size)] for _ in range(size)]
        self.moves = []
        self.last_move = None
        
    def put_stone(self, x: int, y: int, player: Player) -> bool:
        if not self.is_valid_move(x, y):
            return False
        self.board[y][x] = player
        self.last_move = (x, y)
        self.moves.append((x, y, player))
        return True
    
    def remove_stone(self, x: int, y: int) -> None:
        if self.board[y][x] != Player.EMPTY:
            self.board[y][x] = Player.EMPTY
            if self.moves and self.moves[-1][:2] == (x, y):
                self.moves.pop()
                self.last_move = self.moves[-1][:2] if self.moves else None
    
    def is_valid_move(self, x: int, y: int) -> bool:
        return (0 <= x < self.size and 
                0 <= y < self.size and 
                self.board[y][x] == Player.EMPTY)
    
    def check_win(self, x: int, y: int) -> bool:
        if self.board[y][x] == Player.EMPTY:
            return False
            
        directions = [(1,0), (0,1), (1,1), (1,-1)]
        player = self.board[y][x]
        
        for dx, dy in directions:
            count = 1
            for i in range(1, 5):
                nx, ny = x + dx*i, y + dy*i
                if not (0 <= nx < self.size and 0 <= ny < self.size):
                    break
                if self.board[ny][nx] != player:
                    break
                count += 1
            for i in range(1, 5):
                nx, ny = x - dx*i, y - dy*i
                if not (0 <= nx < self.size and 0 <= ny < self.size):
                    break
                if self.board[ny][nx] != player:
                    break
                count += 1
            if count >= 5:
                return True
        return False
    
    def get_neighbors(self, distance: int = 2) -> Set[Tuple[int, int]]:
        neighbors = set()
        if not self.moves:
            center = self.size // 2
            return {(center, center)}
            
        for x, y, _ in self.moves:
            for dy in range(-distance, distance + 1):
                for dx in range(-distance, distance + 1):
                    nx, ny = x + dx, y + dy
                    if (0 <= nx < self.size and 
                        0 <= ny < self.size and 
                        self.board[ny][nx] == Player.EMPTY):
                        neighbors.add((nx, ny))
        return neighbors

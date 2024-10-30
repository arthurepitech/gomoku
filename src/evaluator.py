#! /usr/bin/env python3

from typing import List, Tuple
from board import Board, Player

class Evaluator:
    FIVE = 1000000
    OPEN_FOUR = 50000
    FOUR = 10000
    OPEN_THREE = 5000
    THREE = 1000
    OPEN_TWO = 500
    TWO = 100

    @staticmethod
    def evaluate_direction(board: Board, x: int, y: int, dx: int, dy: int, player: Player) -> int:
        count = 0
        open_ends = 0
        
        for i in range(1, 5):
            nx, ny = x + dx*i, y + dy*i
            if not (0 <= nx < board.size and 0 <= ny < board.size):
                break
            if board.board[ny][nx] == player:
                count += 1
            elif board.board[ny][nx] == Player.EMPTY:
                open_ends += 1
                break
            else:
                break
                
        for i in range(1, 5):
            nx, ny = x - dx*i, y - dy*i
            if not (0 <= nx < board.size and 0 <= ny < board.size):
                break
            if board.board[ny][nx] == player:
                count += 1
            elif board.board[ny][nx] == Player.EMPTY:
                open_ends += 1
                break
            else:
                break
                
        if count >= 4:
            return Evaluator.FIVE
        elif count == 3:
            return Evaluator.OPEN_FOUR if open_ends == 2 else Evaluator.FOUR
        elif count == 2:
            return Evaluator.OPEN_THREE if open_ends == 2 else Evaluator.THREE
        elif count == 1:
            return Evaluator.OPEN_TWO if open_ends == 2 else Evaluator.TWO
        return 0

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

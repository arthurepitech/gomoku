#! /usr/bin/env python3

import sys
from typing import Tuple, Optional
from board import Board, Player
from ai import AI

class GomokuBrain:
    def __init__(self):
        self.board_size = 20
        self.board = None
        self.ai = None
        
    def init_board(self):
        self.board = Board(self.board_size)
        self.ai = AI(self.board)
    
    def handle_command(self, command: str) -> None:
        cmd_parts = command.strip().split()
        if not cmd_parts:
            return
            
        cmd = cmd_parts[0].upper()
        
        if cmd == "ABOUT":
            print('name="GomokuA", version="1.1", author="ADNDS", country="FRA"')
            sys.stdout.flush()
            
        elif cmd == "START":
            if len(cmd_parts) > 1 and cmd_parts[1].isdigit():
                size = int(cmd_parts[1])
                if size == 20:
                    self.board_size = size
                    self.init_board()
                    print("OK")
                    sys.stdout.flush()
                else:
                    print("ERROR - unsupported size")
                    sys.stdout.flush()
            
        elif cmd == "BEGIN":
            if not self.board:
                self.init_board()
            move = (10, 10)
            self.board.put_stone(move[0], move[1], Player.ME)
            print(f"{move[0]},{move[1]}")
            sys.stdout.flush()
            
        elif cmd == "BOARD":
            self.init_board()
            while True:
                line = input().strip()
                if line == "DONE":
                    break
                x, y, player = map(int, line.split(','))
                self.board.put_stone(x, y, Player.ME if player == 1 else Player.OPPONENT)
            
            move = self.ai.get_best_move()
            self.board.put_stone(move[0], move[1], Player.ME)
            print(f"{move[0]},{move[1]}")
            sys.stdout.flush()
            
        elif cmd == "TURN":
            if not self.board:
                self.init_board()
            if len(cmd_parts) == 2:
                x, y = map(int, cmd_parts[1].split(','))
                self.board.put_stone(x, y, Player.OPPONENT)
                move = self.ai.get_best_move()
                self.board.put_stone(move[0], move[1], Player.ME)
                print(f"{move[0]},{move[1]}")
                sys.stdout.flush()
                
        elif cmd == "END":
            sys.exit(0)
            
        elif cmd == "INFO":
            pass
            
        else:
            print("UNKNOWN")
            sys.stdout.flush()

def main():
    brain = GomokuBrain()
    while True:
        try:
            line = input().strip()
            brain.handle_command(line)
        except EOFError:
            break

if __name__ == "__main__":
    main()

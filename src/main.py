#!/usr/bin/env python3

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from protocol.gomoku_protocol import GomokuProtocol

def main():
    protocol = GomokuProtocol()
    
    while True:
        try:
            command = input().strip()
            
            if command.startswith("START"):
                response = protocol.handle_start(command.split()[1])
            elif command == "BOARD":
                response = protocol.handle_board()
            elif command.startswith("TURN"):
                response = protocol.handle_turn(command)
            elif command == "BEGIN":
                response = "10,10"
            elif command == "INFO":
                response = "OK"
            elif command == "END":
                response = "OK"
                break
            else:
                response = "ERROR message - unknown command"
            
            print(response)
            sys.stdout.flush()
            
        except EOFError:
            break
        except Exception as e:
            print(f"ERROR {str(e)}")
            sys.stdout.flush()

if __name__ == "__main__":
    main()
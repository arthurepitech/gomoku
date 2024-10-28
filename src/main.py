#!/usr/bin/env python3

from protocol import process_command
import sys

def main():
    while True:
        try:
            command = input().strip()
            response = process_command(command)
            print(response)
            sys.stdout.flush()
        except EOFError:
            break
        except Exception as e:
            print("ERROR", str(e))
            sys.stdout.flush()

if __name__ == "__main__":
    main()

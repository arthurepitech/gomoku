class GomokuProtocol:
    def __init__(self):
        self.board = [[0 for _ in range(20)] for _ in range(20)]
        self.board_size = 20
        self.current_player = 1

    def handle_start(self, size):
        try:
            size = int(size)
            if size != 20:
                return "ERROR message - unsupported size"
            self.board = [[0 for _ in range(size)] for _ in range(size)]
            self.board_size = size
            return "OK"
        except ValueError:
            return "ERROR message - invalid size"

    def handle_board(self):
        self.board = [[0 for _ in range(self.board_size)] for _ in range(self.board_size)]
        while True:
            try:
                line = input().strip()
                if line == "DONE":
                    break
                x, y, player = map(int, line.split(','))
                if 0 <= x < self.board_size and 0 <= y < self.board_size:
                    self.board[y][x] = player
            except EOFError:
                break
        return self.calculate_move()

    def handle_turn(self, command):
        try:
            coords = command.split()[1]
            x, y = map(int, coords.split(','))
            if 0 <= x < self.board_size and 0 <= y < self.board_size:
                self.board[y][x] = 2
                return self.calculate_move()
            return "ERROR message - invalid coordinates"
        except (ValueError, IndexError):
            return "ERROR message - invalid input"

    def calculate_move(self):
        if self.is_board_empty():
            return f"{self.board_size//2},{self.board_size//2}"
        
        winning_move = self.find_winning_move(1)
        if winning_move:
            return f"{winning_move[0]},{winning_move[1]}"
        
        blocking_move = self.find_winning_move(2)
        if blocking_move:
            return f"{blocking_move[0]},{blocking_move[1]}"
        
        last_move = self.find_last_opponent_move()
        if last_move:
            x, y = last_move
            for dx in [-1, 0, 1]:
                for dy in [-1, 0, 1]:
                    new_x, new_y = x + dx, y + dy
                    if (0 <= new_x < self.board_size and 
                        0 <= new_y < self.board_size and 
                        self.board[new_y][new_x] == 0):
                        return f"{new_x},{new_y}"
        
        for y in range(self.board_size):
            for x in range(self.board_size):
                if self.board[y][x] == 0:
                    return f"{x},{y}"
        
        return "ERROR message - no valid move"

    def find_winning_move(self, player):
        directions = [(0,1), (1,0), (1,1), (1,-1)]
        
        for y in range(self.board_size):
            for x in range(self.board_size):
                if self.board[y][x] != 0:
                    continue
                    
                for dx, dy in directions:
                    count = 1
                    for factor in [-1, 1]:
                        nx, ny = x + dx * factor, y + dy * factor
                        while (0 <= nx < self.board_size and 
                               0 <= ny < self.board_size and 
                               self.board[ny][nx] == player):
                            count += 1
                            nx += dx * factor
                            ny += dy * factor
                    
                    if count >= 4:
                        return (x, y)
        return None

    def find_last_opponent_move(self):
        for y in range(self.board_size):
            for x in range(self.board_size):
                if self.board[y][x] == 2:
                    return (x, y)
        return None

    def is_board_empty(self):
        return all(self.board[y][x] == 0 
                  for y in range(self.board_size) 
                  for x in range(self.board_size))
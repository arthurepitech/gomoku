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
        
        winning_move = self.find_winning_move()
        if winning_move:
            return f"{winning_move[0]},{winning_move[1]}"
        
        depth = 3
        best_score = float('-inf')
        best_move = None
        
        for y in range(self.board_size):
            for x in range(self.board_size):
                if self.board[y][x] == 0 and self.has_neighbor(x, y):
                    self.board[y][x] = 1
                    score = self.minimax(depth - 1, False)
                    self.board[y][x] = 0
                    
                    if score > best_score:
                        best_score = score
                        best_move = (x, y)
        
        if best_move:
            return f"{best_move[0]},{best_move[1]}"
        return "ERROR message - no valid move"

    def minimax(self, depth, is_maximizing):
        if depth == 0 or self.is_terminal():
            return self.evaluate_position()
        
        if is_maximizing:
            max_eval = float('-inf')
            for y in range(self.board_size):
                for x in range(self.board_size):
                    if self.board[y][x] == 0 and self.has_neighbor(x, y):
                        self.board[y][x] = 1
                        eval = self.minimax(depth - 1, False)
                        self.board[y][x] = 0
                        max_eval = max(max_eval, eval)
            return max_eval
        else:
            min_eval = float('inf')
            for y in range(self.board_size):
                for x in range(self.board_size):
                    if self.board[y][x] == 0 and self.has_neighbor(x, y):
                        self.board[y][x] = 2
                        eval = self.minimax(depth - 1, True)
                        self.board[y][x] = 0
                        min_eval = min(min_eval, eval)
            return min_eval

    def is_board_empty(self):
        return all(self.board[y][x] == 0 for y in range(self.board_size) for x in range(self.board_size))

    def has_neighbor(self, x, y, distance=2):
        for dy in range(-distance, distance + 1):
            for dx in range(-distance, distance + 1):
                if dx == 0 and dy == 0:
                    continue
                nx, ny = x + dx, y + dy
                if (0 <= nx < self.board_size and 
                    0 <= ny < self.board_size and 
                    self.board[ny][nx] != 0):
                    return True
        return False

    def find_winning_move(self):
        for y in range(self.board_size):
            for x in range(self.board_size):
                if self.board[y][x] != 0:
                    continue
                self.board[y][x] = 1
                if self.check_win(x, y):
                    self.board[y][x] = 0
                    return (x, y)
                self.board[y][x] = 0
        return None

    def check_win(self, x, y):
        directions = [(0,1), (1,0), (1,1), (1,-1)]
        player = self.board[y][x]
        
        for dx, dy in directions:
            count = 1
            for factor in [-1, 1]:
                nx, ny = x + dx * factor, y + dy * factor
                while (0 <= nx < self.board_size and 
                       0 <= ny < self.board_size and 
                       self.board[ny][nx] == player):
                    count += 1
                    if count >= 5:
                        return True
                    nx += dx * factor
                    ny += dy * factor
        return False

    def evaluate_position(self):
        score = 0
        directions = [(0,1), (1,0), (1,1), (1,-1)]
        
        for y in range(self.board_size):
            for x in range(self.board_size):
                if self.board[y][x] == 0:
                    continue
                
                player = self.board[y][x]
                multiplier = 1 if player == 1 else -1
                
                for dx, dy in directions:
                    count = 1
                    blocked = 0
                    
                    for factor in [-1, 1]:
                        nx, ny = x + dx * factor, y + dy * factor
                        while (0 <= nx < self.board_size and 
                               0 <= ny < self.board_size and 
                               self.board[ny][nx] == player):
                            count += 1
                            nx += dx * factor
                            ny += dy * factor
                        
                        if (0 <= nx < self.board_size and 
                            0 <= ny < self.board_size and 
                            self.board[ny][nx] != 0):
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

    def is_terminal(self):
        for y in range(self.board_size):
            for x in range(self.board_size):
                if self.board[y][x] != 0:
                    if self.check_win(x, y):
                        return True
        
        for y in range(self.board_size):
            for x in range(self.board_size):
                if self.board[y][x] == 0:
                    return False
        
        return True

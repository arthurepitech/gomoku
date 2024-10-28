def process_command(command):
    if command.startswith('START'):
        size = int(command.split()[1])
        return 'OK'
    elif command == 'BEGIN':
        return '10,10'
    elif command.startswith('TURN'):
        x, y = map(int, command.split()[1].split(','))
        return 'x,y'
    elif command == 'BOARD':
        return 'OK'
    elif command == 'INFO':
        return 'OK'
    elif command == 'END':
        return 'OK'

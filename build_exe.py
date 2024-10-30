import PyInstaller.__main__
import sys

# Nom de l'exe
exe_name = "pbrain-gomoku-ai"

# Ajustement du séparateur de chemin selon l'OS
separator = ';' if sys.platform.startswith('win') else ':'

PyInstaller.__main__.run([
    'src/main.py',
    'src/board.py',
    'src/ai.py',
    'src/evaluator.py',
    '--name=%s' % exe_name,
    '--onefile',
    '--console',
    '--clean',
    '--log-level=WARN',
    f'--add-data=src{separator}src',
    '--additional-hooks-dir=.',
])

"""
Colors and terminal formatting
"""
import sys

# Инициализация цветов для Windows
if sys.platform == 'win32':
    import os
    os.system('')

COLORS = {
    'user': '\033[94m',
    'assistant': '\033[38;5;183m',
    'stat': '\033[90m',
    'error': '\033[91m',
    'success': '\033[92m',
    'warning': '\033[93m',
    'reset': '\033[0m'
}

def colorize(text, color_name):
    """Wrap text with color"""
    color = COLORS.get(color_name, COLORS['reset'])
    return f"{color}{text}{COLORS['reset']}"

def print_colored(text, color_name, end='\n'):
    """Print colored text"""
    print(colorize(text, color_name), end=end)

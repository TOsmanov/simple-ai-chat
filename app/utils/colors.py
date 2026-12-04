"""
Colors and terminal formatting
"""
import sys

# Инициализация цветов для Windows
if sys.platform == 'win32':
    import os
    os.system('')

# Avoid UnicodeEncodeError when printing emoji to pipes/files
# or consoles with legacy encodings (cp1251, cp866, ...)
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(errors='replace')
    except (AttributeError, ValueError):
        pass

COLORS = {
    'user': '\033[94m',           # Синий для пользователя
    'assistant': '\033[38;5;183m', # Светло-фиолетовый для ассистента
    'stat': '\033[90m',           # Серый для статистики
    'error': '\033[91m',          # Красный для ошибок
    'success': '\033[92m',        # Зеленый для успеха
    'warning': '\033[93m',        # Желтый для предупреждений
    'info': '\033[96m',           # Голубой для информации
    'accent': '\033[95m',         # Пурпурный для заголовков
    'dim': '\033[2m',             # Приглушенный текст
    'reset': '\033[0m'
}

def colorize(text, color_name):
    """Wrap text with color"""
    color = COLORS.get(color_name, COLORS['reset'])
    return f"{color}{text}{COLORS['reset']}"

def print_colored(text, color_name, end='\n'):
    """Print colored text"""
    print(colorize(text, color_name), end=end)

def get_color(color_name):
    """Get color code by name"""
    return COLORS.get(color_name, COLORS['reset'])

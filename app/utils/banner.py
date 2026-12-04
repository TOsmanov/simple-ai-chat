"""
Terminal banner and panel drawing (pure ANSI, no dependencies)
"""
from utils.colors import COLORS

# Cyan -> purple gradient (256-color palette)
GRADIENT = [51, 45, 39, 69, 99, 135, 171]

BANNER = [
    "███████╗██╗███╗   ███╗██████╗ ██╗     ███████╗     █████╗ ██╗",
    "██╔════╝██║████╗ ████║██╔══██╗██║     ██╔════╝    ██╔══██╗██║",
    "███████╗██║██╔████╔██║██████╔╝██║     █████╗      ███████║██║",
    "╚════██║██║██║╚██╔╝██║██╔═══╝ ██║     ██╔══╝      ██╔══██║██║",
    "███████║██║██║ ╚═╝ ██║██║     ███████╗███████╗    ██║  ██║██║",
    "╚══════╝╚═╝╚═╝     ╚═╝╚═╝     ╚══════╝╚══════╝    ╚═╝  ╚═╝╚═╝",
]


def _gradient_color(index, total):
    """Pick a gradient color for line `index` out of `total`"""
    if total <= 1:
        return GRADIENT[0]
    pos = index * (len(GRADIENT) - 1) / (total - 1)
    return GRADIENT[int(round(pos))]


def print_banner():
    """Print the ASCII-art logo with a line-by-line gradient"""
    print()
    for i, line in enumerate(BANNER):
        color = _gradient_color(i, len(BANNER))
        print(f"\033[1m\033[38;5;{color}m{line}{COLORS['reset']}")
    print()


def print_panel(rows, title=None, color='info', min_width=44):
    """Draw a rounded box with (label, value) rows, optionally titled"""
    border = COLORS[color]
    reset = COLORS['reset']

    label_width = max((len(label) for label, _ in rows), default=0)
    content_width = max(
        (label_width + 2 + len(str(value)) for label, value in rows),
        default=0
    )
    if title:
        content_width = max(content_width, len(title) + 4)
    width = max(content_width, min_width)

    if title:
        top = f"╭─ {title} " + "─" * (width - len(title) - 1) + "╮"
    else:
        top = "╭" + "─" * (width + 2) + "╮"

    print(f"{border}{top}{reset}")
    for label, value in rows:
        padded_label = f"{label:<{label_width}}"
        print(f"{border}│{reset} {COLORS['stat']}{padded_label}{reset}  {value}"
              + " " * (width - label_width - 2 - len(str(value))) + f" {border}│{reset}")
    print(f"{border}╰" + "─" * (width + 2) + f"╯{reset}")

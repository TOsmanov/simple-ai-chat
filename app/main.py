#!/usr/bin/env python3
"""
Simple AI Chat with OpenVINO

Copyright (c) 2026 Simple AI Chat Contributors
Licensed under the MIT License (see LICENSE file for details)
"""

import sys
from datetime import datetime
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

__version__ = "1.0.0"

from utils.colors import print_colored, colorize
from utils.i18n import get_text, get_system_language
from utils.banner import print_banner, print_panel

# Core modules require openvino-genai; fail with a friendly hint if missing
try:
    from core.config_loader import ConfigLoader
    from core.model_manager import ModelManager
    from core.chat_session import ChatSession
    from core.presets import resolve_presets
    from utils.file_loader import load_document
except ImportError as e:
    print_colored(f"❌ {e}", 'error')
    print_colored(get_text('error_install', get_system_language()), 'stat')
    sys.exit(1)

# Import prompt toolkit
try:
    from prompt_toolkit import PromptSession, HTML
    from prompt_toolkit.key_binding import KeyBindings
    from prompt_toolkit.keys import Keys
    from prompt_toolkit.styles import Style
    PROMPT_TOOLKIT_AVAILABLE = True
except ImportError:
    PROMPT_TOOLKIT_AVAILABLE = False
    print_colored("⚠️ prompt-toolkit not available, using basic input", 'warning')

# (usage, i18n description key) — rendered as a table by /help
COMMANDS = [
    ('/help', 'cmd_help'),
    ('/clear', 'cmd_clear'),
    ('/context', 'cmd_context'),
    ('/stats', 'cmd_stats'),
    ('/retry', 'cmd_retry'),
    ('/system [text]', 'cmd_system'),
    ('/role [name]', 'cmd_role'),
    ('/read <file>', 'cmd_read'),
    ('/save [file]', 'cmd_save'),
    ('/load [file]', 'cmd_load'),
    ('/export [file]', 'cmd_export'),
    ('/exit', 'cmd_exit'),
]


def print_help(lang):
    """Print the command table"""
    print()
    print_colored(f"  {get_text('help_title', lang)}", 'accent')
    print_colored("  " + "─" * 46, 'stat')
    for usage, desc_key in COMMANDS:
        print(f"  {colorize(f'{usage:<16}', 'info')} {get_text(desc_key, lang)}")
    print()


def detect_role_name(chat, lang):
    """Return the preset name matching the current system prompt, or None"""
    for name, preset in resolve_presets(chat.config, lang).items():
        if preset['prompt'] == chat.system_prompt:
            return name
    return None


def print_session_panel(chat, model_info, lang):
    """Print the session summary panel after the model is loaded"""
    role = detect_role_name(chat, lang) or get_text('role_custom', lang)
    print_panel([
        (get_text('lbl_model', lang), model_info['model_id']),
        (get_text('lbl_device', lang), model_info['device']),
        (get_text('lbl_context', lang),
         f"{model_info['max_context']} {get_text('tokens_short', lang)}"),
        (get_text('lbl_role', lang), role),
    ], title=get_text('panel_title', lang))
    print_colored(f"  {get_text('help_hint', lang)}", 'stat')
    print()


def make_toolbar(chat, model_manager, lang):
    """Bottom toolbar: role │ model │ device │ context usage"""
    def toolbar():
        stats = chat.get_stats()
        role = detect_role_name(chat, lang) or get_text('role_custom', lang)
        model = (chat.config.get('model.id') or '?').split('/')[-1]
        device = getattr(model_manager, 'active_device', None) or model_manager.device
        return (f" 🎭 {role} │ 📦 {model} │ ⚙ {device} "
                f"│ 📊 ~{stats['context_tokens']}/{stats['max_context_tokens']}")
    return toolbar


def setup_prompt_session(lang, toolbar=None):
    """Create input function, with prompt-toolkit when available"""
    fallback = lambda: input(colorize(get_text('prompt', lang), 'info'))

    if not PROMPT_TOOLKIT_AVAILABLE:
        return fallback

    bindings = KeyBindings()
    style = Style.from_dict({
        'prompt': 'bold #5fd7ff',
        'bottom-toolbar': 'bg:#26263a #5fd7ff',
    })

    @bindings.add(Keys.Enter)
    def _(event):
        event.current_buffer.validate_and_handle()

    @bindings.add(Keys.ControlJ)
    def _(event):
        event.current_buffer.insert_text("\n")

    try:
        session = PromptSession(
            key_bindings=bindings,
            multiline=True,
            style=style,
            bottom_toolbar=toolbar,
        )
    except Exception:
        # No real console (embedded terminal, weird TTY) — use plain input
        return fallback

    prompt_html = HTML(f"<b>{get_text('prompt', lang)}</b>")
    return lambda: session.prompt(prompt_html)


def handle_read_command(chat, arg, lang):
    """Load a file into the chat context"""
    if not arg:
        print_colored(get_text('file_usage', lang), 'warning')
        return

    path = arg.strip().strip('"').strip("'")

    try:
        content = load_document(path)
    except Exception as e:
        print_colored(get_text('file_error', lang).format(e), 'error')
        return

    # Truncate the document so it fits the remaining context
    used = chat.text_utils.count_tokens_approx(chat._format_prompt())
    available = max(chat.max_prompt_tokens - used - 50, 100)
    content = chat.text_utils.truncate_by_tokens(content, available)

    chat.add_user_message(f"[File: {Path(path).name}]\n\n{content}")
    tokens = chat.text_utils.count_tokens_approx(content)
    print_colored(get_text('file_loaded', lang).format(path, tokens), 'success')


def handle_role_command(chat, arg, lang):
    """List role presets or switch the system prompt to a preset"""
    presets = resolve_presets(chat.config, lang)

    if not arg:
        print_colored(f"  {get_text('role_list_title', lang)}", 'accent')
        for name, preset in presets.items():
            current = preset['prompt'] == chat.system_prompt
            marker = f" {colorize(get_text('role_current', lang), 'success')}" if current else ''
            name_colored = colorize(f"{name:<12}", 'info' if not current else 'success')
            print(f"    {name_colored} {preset['title']}{marker}")
        return

    name = arg.split()[0].lower()
    if name in presets:
        chat.set_system_prompt(presets[name]['prompt'])
        print_colored(
            get_text('role_set', lang).format(f"{name} — {presets[name]['title']}"),
            'success'
        )
    else:
        print_colored(
            get_text('role_unknown', lang).format(name, ', '.join(presets)),
            'warning'
        )


def handle_command(cmd, arg, chat, lang):
    """Handle a slash command. Returns False when the app should exit."""
    if cmd == '/exit':
        return False
    elif cmd == '/clear':
        chat.clear_history()
    elif cmd == '/context':
        chat.show_context_info()
    elif cmd == '/stats':
        stats = chat.get_stats()
        print_colored(get_text('stats_line', lang).format(
            stats['message_count'],
            stats['user_messages'],
            stats['assistant_messages'],
            stats['context_tokens'],
            stats['max_context_tokens']
        ), 'info')
    elif cmd == '/retry':
        chat.retry_last()
    elif cmd == '/system':
        if arg:
            chat.set_system_prompt(arg)
            print_colored(get_text('system_prompt_set', lang), 'success')
        else:
            print_colored(get_text('system_prompt_current', lang).format(chat.system_prompt), 'info')
    elif cmd == '/role':
        handle_role_command(chat, arg, lang)
    elif cmd == '/read':
        handle_read_command(chat, arg, lang)
    elif cmd == '/save':
        chat.save_history(arg or None)
    elif cmd == '/load':
        chat.load_history(arg or None)
    elif cmd == '/export':
        default_name = f"chat_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        chat.export_markdown(arg or default_name)
    elif cmd == '/help':
        print_help(lang)
    else:
        print_colored(get_text('unknown_command', lang).format(cmd), 'warning')
    return True


def shutdown(chat):
    """Save history before leaving (when there is a dialogue to keep)"""
    if len(chat.messages) > 1:
        chat.save_history()


def get_base_dir():
    """Directory holding config.yml: next to the executable when frozen
    (PyInstaller), otherwise the app/ source directory"""
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).parent


def main():
    if '--version' in sys.argv or '-v' in sys.argv:
        print(f"Simple AI Chat {__version__}")
        return
    if '--help' in sys.argv or '-h' in sys.argv:
        print("Usage: simple_ai_chat [--version] [--help]")
        print("Interactive local LLM chat. Configuration: config.yml next to the executable")
        print("(auto-created with defaults on first run).")
        return

    # Load configuration (next to the script/executable, regardless of CWD)
    config = ConfigLoader(get_base_dir() / 'config.yml')
    lang = config.get_language()

    # Banner
    print_banner()

    # Initialize model manager
    print_colored("🔧 Initializing model manager...", 'stat')
    model_manager = ModelManager(config, lang)

    # Download model
    model_path = model_manager.download_model()

    # Load pipeline
    pipeline = model_manager.load_pipeline(model_path)

    # Apply optimizations
    pipeline = model_manager.optimize_pipeline(pipeline)

    # Initialize chat session
    chat = ChatSession(pipeline, config, lang)

    # Session summary
    print()
    print_session_panel(chat, model_manager.get_model_info(pipeline), lang)

    prompt_func = setup_prompt_session(lang, make_toolbar(chat, model_manager, lang))

    # Main loop
    while True:
        try:
            text = prompt_func()

            if not text or not text.strip():
                continue

            # Handle commands
            if text.startswith('/'):
                parts = text.split(maxsplit=1)
                cmd = parts[0].lower()
                arg = parts[1].strip() if len(parts) > 1 else ''

                if not handle_command(cmd, arg, chat, lang):
                    break
                continue

            # Process user message
            chat.add_user_message(text)
            chat.generate_response()

        except KeyboardInterrupt:
            print_colored(f"\n{get_text('goodbye', lang)}", 'stat')
            break
        except EOFError:
            print_colored(f"\n{get_text('goodbye', lang)}", 'stat')
            break
        except Exception as e:
            print_colored(f"\n{get_text('error', lang).format(e)}", 'error')
            if 'traceback' in str(e).lower():
                import traceback
                traceback.print_exc()

    # Normal exit via /exit also saves the dialogue
    shutdown(chat)


if __name__ == "__main__":
    main()

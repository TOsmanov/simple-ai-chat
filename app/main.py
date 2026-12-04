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

from utils.colors import print_colored
from utils.i18n import get_text, get_system_language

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
    from prompt_toolkit import PromptSession
    from prompt_toolkit.key_binding import KeyBindings
    from prompt_toolkit.keys import Keys
    from prompt_toolkit.styles import Style
    PROMPT_TOOLKIT_AVAILABLE = True
except ImportError:
    PROMPT_TOOLKIT_AVAILABLE = False
    print_colored("⚠️ prompt-toolkit not available, using basic input", 'warning')


def print_help(lang):
    """Print help message"""
    print_colored("=" * 50, 'stat')
    print_colored(get_text('help_title', lang), 'stat')
    print_colored(f"🌐 Language: {get_text('lang_name', lang)}", 'stat')
    print_colored(get_text('help_text', lang), 'stat')
    print_colored("=" * 50, 'stat')
    print()


def print_welcome(lang):
    """Short welcome banner shown at startup"""
    print_colored(get_text('help_title', lang), 'stat')
    print_colored(get_text('help_hint', lang), 'stat')
    print()


def setup_prompt_session(lang):
    """Create input function, with prompt-toolkit when available"""
    if not PROMPT_TOOLKIT_AVAILABLE:
        return lambda: input(get_text('prompt', lang))

    bindings = KeyBindings()
    style = Style.from_dict({'prompt': 'bold #ansicyan'})

    @bindings.add(Keys.Enter)
    def _(event):
        event.current_buffer.validate_and_handle()

    @bindings.add(Keys.ControlJ)
    def _(event):
        event.current_buffer.insert_text("\n")

    session = PromptSession(key_bindings=bindings, multiline=True, style=style)
    return lambda: session.prompt(get_text('prompt', lang))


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
        lines = [get_text('role_list_title', lang)]
        for name, preset in presets.items():
            marker = f" {get_text('role_current', lang)}" \
                if preset['prompt'] == chat.system_prompt else ''
            lines.append(f"  {name:<12} — {preset['title']}{marker}")
        print_colored('\n'.join(lines), 'info')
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


def main():
    # Load configuration (always next to this script, regardless of CWD)
    config = ConfigLoader(Path(__file__).parent / 'config.yml')
    lang = config.get_language()

    # Print welcome message
    print()
    print_welcome(lang)

    # Initialize model manager
    print_colored("🔧 Initializing model manager...", 'stat')
    model_manager = ModelManager(config, lang)

    # Download model
    model_path = model_manager.download_model()

    # Load pipeline
    pipeline = model_manager.load_pipeline(model_path)

    # Apply optimizations
    pipeline = model_manager.optimize_pipeline(pipeline)

    # Show model info
    model_info = model_manager.get_model_info(pipeline)
    print_colored(f"📊 Model info: {model_info['model_id']} on {model_info['device']}", 'info')
    print_colored(f"📊 Max context: {model_info['max_context']} tokens", 'info')
    print()

    # Initialize chat session
    chat = ChatSession(pipeline, config, lang)

    prompt_func = setup_prompt_session(lang)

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

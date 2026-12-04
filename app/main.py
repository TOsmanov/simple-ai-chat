#!/usr/bin/env python3
"""
Simple AI Chat with OpenVINO

Copyright (c) 2026 Simple AI Chat Contributors
Licensed under the MIT License (see LICENSE file for details)
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from core.config_loader import ConfigLoader
from core.model_manager import ModelManager
from core.chat_session import ChatSession
from utils.colors import print_colored, COLORS, colorize
from utils.i18n import get_text, TEXTS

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
    print_colored("="*50, 'stat')
    print_colored(get_text('help_title', lang), 'stat')
    print_colored(f"🌐 Language: {get_text('lang_name', lang)}", 'stat')
    print_colored(get_text('help_text', lang), 'stat')
    print_colored("="*50, 'stat')
    print()

def main():
    # Load configuration
    config = ConfigLoader()
    lang = config.get_language()

    # Print welcome message
    print()
    print_help(lang)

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

    # Setup input handler with custom style
    if PROMPT_TOOLKIT_AVAILABLE:
        bindings = KeyBindings()

        # Custom style for prompt
        style = Style.from_dict({
            'prompt': 'bold #ansicyan',
        })

        @bindings.add(Keys.Enter)
        def _(event):
            event.current_buffer.validate_and_handle()

        @bindings.add(Keys.ControlJ)
        def _(event):
            event.current_buffer.insert_text("\n")

        # Create colored prompt
        colored_prompt = get_text('prompt', lang)
        session = PromptSession(
            key_bindings=bindings,
            multiline=True,
            style=style
        )
        prompt_func = lambda: session.prompt(colored_prompt)
    else:
        prompt_func = lambda: input(get_text('prompt', lang))

    # Main loop
    while True:
        try:
            text = prompt_func()

            if not text or not text.strip():
                continue

            # Handle commands
            if text.startswith('/'):
                cmd = text.split()[0].lower()

                if cmd == '/exit':
                    print_colored(get_text('goodbye', lang), 'stat')
                    break
                elif cmd == '/clear':
                    chat.clear_history()
                elif cmd == '/context':
                    chat.show_context_info()
                elif cmd == '/stats':
                    stats = chat.get_stats()
                    print_colored(f"📊 Stats: {stats}", 'info')
                elif cmd == '/help':
                    print_help(lang)
                else:
                    print_colored(f"Unknown command: {cmd}. Available: /help, /clear, /context, /stats, /exit", 'warning')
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

if __name__ == "__main__":
    main()

"""
Chat session logic
"""
import json
import time
from datetime import datetime
from pathlib import Path

from utils.colors import print_colored, colorize
from utils.text_utils import TextUtils, StreamCleaner
from utils.spinner import Spinner
from utils.i18n import get_text
import openvino_genai as ov


class ChatSession:
    def __init__(self, pipeline, config, language='en'):
        self.pipeline = pipeline
        self.config = config
        self.lang = language

        # Context settings
        self.max_context_tokens = config.get('context.max_tokens', 4096)
        # Reserve ~30% of the context window for the response
        self.max_prompt_tokens = int(self.max_context_tokens * 0.7)

        # System prompt
        self.system_prompt = config.get_system_prompt()
        self.messages = [{"role": "system", "content": self.system_prompt}]

        # Generation config
        self.gen_config = self._create_gen_config()

        # Utilities
        self.text_utils = TextUtils()

    def _create_gen_config(self):
        """Create generation configuration"""
        gen_config = ov.GenerationConfig()
        gen_config.max_new_tokens = self.config.get('gen.max_new_tokens', 512)
        gen_config.temperature = self.config.get('gen.temperature', 0.7)
        gen_config.top_p = self.config.get('gen.top_p', 0.9)
        gen_config.do_sample = self.config.get('gen.do_sample', True)
        return gen_config

    def _format_prompt(self):
        """Format current messages into prompt"""
        return self.text_utils.format_messages_to_prompt(self.messages)

    def _truncate_context(self):
        """Truncate context to fit within max tokens"""
        if len(self.messages) <= 1:
            return

        full_prompt = self._format_prompt()
        current_tokens = self.text_utils.count_tokens_approx(full_prompt)

        if current_tokens <= self.max_prompt_tokens:
            return

        # Keep system prompt and trim history
        system_msg = self.messages[0]
        history = self.messages[1:]

        # Find optimal number of messages to keep
        left, right = 0, len(history)
        best_keep = 0

        while left <= right:
            mid = (left + right) // 2
            test_messages = [system_msg] + history[-mid:] if mid > 0 else [system_msg]
            test_prompt = self.text_utils.format_messages_to_prompt(test_messages)
            test_tokens = self.text_utils.count_tokens_approx(test_prompt)

            if test_tokens <= self.max_prompt_tokens:
                best_keep = mid
                left = mid + 1
            else:
                right = mid - 1

        if best_keep < len(history):
            old_len = len(self.messages)
            self.messages = [system_msg] + (history[-best_keep:] if best_keep > 0 else [])
            new_len = len(self.messages)

            print_colored(
                get_text('context_truncated', self.lang).format(old_len, new_len),
                'stat'
            )

    def add_user_message(self, text):
        """Add user message to history"""
        self.messages.append({"role": "user", "content": text})
        self._truncate_context()

    def generate_response(self):
        """Generate response from current context (streaming)"""
        prompt = self._format_prompt()

        # Check prompt size
        prompt_tokens = self.text_utils.count_tokens_approx(prompt)
        if prompt_tokens > self.max_prompt_tokens:
            print_colored(
                f"⚠️ Prompt too large: {prompt_tokens} > {self.max_prompt_tokens}",
                'error'
            )
            self._truncate_context()
            prompt = self._format_prompt()

        # Spinner runs until the first visible chunk arrives
        cleaner = StreamCleaner()
        spinner = Spinner(get_text('thinking', self.lang))
        start_time = time.time()
        response = ""
        prefix_printed = False

        def emit(text):
            nonlocal response, prefix_printed
            if not prefix_printed:
                spinner.stop()
                bot_prefix = colorize(get_text('bot_prefix', self.lang), 'assistant')
                print(f"\n{bot_prefix}", end='', flush=True)
                prefix_printed = True
            print(colorize(text, 'assistant'), end='', flush=True)
            response += text

        def streamer(chunk):
            text = chunk if isinstance(chunk, str) else getattr(chunk, 'text', str(chunk))
            visible = cleaner.feed(text)
            if visible:
                emit(visible)
            return False  # returning True would abort generation

        spinner.start()
        try:
            self.pipeline.generate(prompt, self.gen_config, streamer=streamer)
            tail = cleaner.flush()
            if tail:
                emit(tail)
        except KeyboardInterrupt:
            # Keep the partial response instead of losing it
            print_colored(f"\n{get_text('generation_stopped', self.lang)}", 'warning')
        except Exception as e:
            print_colored(f"\n{get_text('error', self.lang).format(e)}", 'error')
            return None
        finally:
            spinner.stop()

        # Print statistics with color
        elapsed = time.time() - start_time
        stats = get_text('stats', self.lang).format(
            len(response),
            elapsed,
            datetime.now().strftime('%H:%M:%S')
        )
        print_colored(f"\n{stats}", 'stat')

        # Save assistant response
        if response.strip():
            self.messages.append({"role": "assistant", "content": response.strip()})
            self._truncate_context()

        return response

    def retry_last(self):
        """Drop the last assistant reply (if present) and regenerate"""
        if len(self.messages) > 1 and self.messages[-1]['role'] == 'assistant':
            self.messages.pop()

        if len(self.messages) < 2 or self.messages[-1]['role'] != 'user':
            print_colored(get_text('nothing_to_retry', self.lang), 'warning')
            return None

        return self.generate_response()

    def set_system_prompt(self, prompt):
        """Replace the system prompt, keeping the rest of the history"""
        self.system_prompt = prompt
        if self.messages and self.messages[0]['role'] == 'system':
            self.messages[0]['content'] = prompt
        else:
            self.messages.insert(0, {"role": "system", "content": prompt})

    def save_history(self, path=None):
        """Save conversation history to a JSON file"""
        path = path or self.config.get('storage.history', './history.json')
        if not path:
            return False

        try:
            history_path = Path(path)
            history_path.parent.mkdir(parents=True, exist_ok=True)
            with open(history_path, 'w', encoding='utf-8') as f:
                json.dump(self.messages, f, ensure_ascii=False, indent=2)
            print_colored(get_text('history_saved', self.lang).format(history_path), 'stat')
            return True
        except OSError as e:
            print_colored(get_text('error', self.lang).format(e), 'error')
            return False

    def load_history(self, path=None):
        """Load conversation history from a JSON file (system prompt is kept)"""
        path = path or self.config.get('storage.history', './history.json')

        if not path or not Path(path).exists():
            print_colored(get_text('history_not_found', self.lang).format(path), 'warning')
            return False

        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            if not isinstance(data, list):
                raise ValueError("history file must contain a JSON list")

            # Restore only the dialogue; the configured system prompt wins
            dialogue = [
                {"role": m["role"], "content": m["content"]}
                for m in data
                if isinstance(m, dict)
                and m.get("role") in ("user", "assistant")
                and isinstance(m.get("content"), str)
            ]

            self.messages = [{"role": "system", "content": self.system_prompt}] + dialogue
            self._truncate_context()
            print_colored(get_text('history_loaded', self.lang).format(len(dialogue)), 'stat')
            return True
        except (OSError, ValueError) as e:
            print_colored(get_text('error', self.lang).format(e), 'error')
            return False

    def export_markdown(self, path):
        """Export the conversation (without the system prompt) to Markdown"""
        lines = [f"# {get_text('export_title', self.lang)}", ""]
        for msg in self.messages:
            if msg['role'] == 'system':
                continue
            speaker_key = 'export_user' if msg['role'] == 'user' else 'export_assistant'
            lines.append(f"## {get_text(speaker_key, self.lang)}")
            lines.append("")
            lines.append(msg['content'])
            lines.append("")

        try:
            export_path = Path(path)
            export_path.parent.mkdir(parents=True, exist_ok=True)
            export_path.write_text("\n".join(lines), encoding='utf-8')
            print_colored(get_text('export_done', self.lang).format(export_path), 'success')
            return True
        except OSError as e:
            print_colored(get_text('error', self.lang).format(e), 'error')
            return False

    def clear_history(self):
        """Clear conversation history"""
        self.messages = [{"role": "system", "content": self.system_prompt}]
        print_colored(get_text('history_cleared', self.lang), 'stat')

    def show_context_info(self):
        """Display context information"""
        prompt = self._format_prompt()
        tokens = self.text_utils.count_tokens_approx(prompt)
        info = get_text('context_info', self.lang).format(
            len(self.messages),
            tokens,
            self.max_prompt_tokens
        )
        print_colored(info, 'stat')

    def get_stats(self):
        """Get chat statistics"""
        return {
            'message_count': len(self.messages),
            'user_messages': sum(1 for m in self.messages if m['role'] == 'user'),
            'assistant_messages': sum(1 for m in self.messages if m['role'] == 'assistant'),
            'context_tokens': self.text_utils.count_tokens_approx(self._format_prompt()),
            'max_context_tokens': self.max_prompt_tokens
        }

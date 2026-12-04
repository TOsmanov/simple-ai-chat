"""
Chat session logic
"""
import time
from datetime import datetime
from utils.colors import print_colored, COLORS, colorize
from utils.text_utils import TextUtils
from utils.i18n import get_text
import openvino_genai as ov

class ChatSession:
    def __init__(self, pipeline, config, language='en'):
        self.pipeline = pipeline
        self.config = config
        self.lang = language

        # Context settings
        self.max_context_tokens = config.get('context.max_tokens', 4096)
        self.response_reserve = int(self.max_context_tokens * 0.3)
        self.max_prompt_tokens = self.max_context_tokens - self.response_reserve

        # System prompt
        self.system_prompt = config.get_system_prompt()
        self.messages = [{"role": "system", "content": self.system_prompt}]

        # Generation config
        self.gen_config = self._create_gen_config()

        # Utilities
        self.text_utils = TextUtils()

        # Flag for first chunk (to print prefix only once)
        self.first_chunk = True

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
        # Печатаем сообщение пользователя с цветом и префиксом
        # user_prefix = f"{get_text('prompt', self.lang)}"
        # user_message = text
        # print(f"\n{user_prefix}{user_message}")

        self.messages.append({"role": "user", "content": text})
        self._truncate_context()

    def generate_response(self):
        """Generate response from current context"""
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

        # Print bot prefix with color
        bot_prefix = colorize(get_text('bot_prefix', self.lang), 'assistant')
        print(f"\n{bot_prefix}", end='', flush=True)

        # Reset first chunk flag
        self.first_chunk = True

        start_time = time.time()
        response = ""

        try:
            for chunk in self.pipeline.generate(prompt, self.gen_config, stream=True):
                if hasattr(chunk, 'text'):
                    text = chunk.text
                else:
                    text = str(chunk)

                # Clean response (but keep spaces)
                cleaned_text = self.text_utils.clean_response(text)

                # Colorize the response text
                if cleaned_text:
                    colored_text = colorize(cleaned_text, 'assistant')
                    print(colored_text, end='', flush=True)
                    response += cleaned_text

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

        except Exception as e:
            print_colored(f"\n{get_text('error', self.lang).format(e)}", 'error')
            return None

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
            'context_tokens': self.text_utils.count_tokens_approx(self._format_prompt()),
            'max_context_tokens': self.max_prompt_tokens
        }

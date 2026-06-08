`core/chat_session.py`
```python
"""
Chat session logic
"""
import time
from datetime import datetime
from utils.colors import print_colored, COLORS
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

        # Generate response
        print_colored("", 'assistant', end='')

        start_time = time.time()
        response = ""

        try:
            for chunk in self.pipeline.generate(prompt, self.gen_config, stream=True):
                if hasattr(chunk, 'text'):
                    text = chunk.text
                else:
                    text = str(chunk)

                cleaned_text = self.text_utils.clean_response(text)

                if cleaned_text:
                    print(cleaned_text, end='', flush=True)
                    response += cleaned_text

            # Print statistics
            elapsed = time.time() - start_time
            stats = get_text('stats', self.lang).format(
                len(response),
                elapsed,
                datetime.now().strftime('%H:%M:%S')
            )
            print_colored(stats, 'stat')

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
```

`core/config_loader.py`
```python
"""
Configuration loader module
"""
import yaml
from pathlib import Path
from utils.i18n import get_system_language

class ConfigLoader:
    def __init__(self, config_path="config.yml"):
        self.config_path = Path(config_path)
        self.config = self._load()

    def _default(self):
        default_lang = get_system_language()

        return {
            'language': default_lang,
            'hf_token': '',
            'model': {
                'id': 'FluidInference/Qwen3-4B-fp16-ov',
                'path': './models/model',
                'use_openvino_format': True  # Новый флаг: модель уже в OpenVINO формате
            },
            'gen': {
                'max_new_tokens': 512,
                'temperature': 0.7,
                'top_p': 0.9,
                'do_sample': True
            },
            'context': {
                'max_tokens': 4096
            },
            'device': {
                'primary': 'CPU',
                'backup': 'CPU'
            },
            'system_prompt': {
                'ru': 'Ты полезный ассистент. Отвечай кратко и по существу на русском языке.',
                'en': 'You are a helpful assistant. Answer briefly and to the point in English.'
            },
            'storage': {
                'cache': './cache',
                'models': './models'
            }
        }

    def _load(self):
        if not self.config_path.exists():
            with open(self.config_path, 'w', encoding='utf-8') as f:
                yaml.dump(self._default(), f, allow_unicode=True)
            return self._default()

        with open(self.config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

            # Обновляем дефолтные значения если их нет
            default = self._default()
            for key in default:
                if key not in config:
                    config[key] = default[key]

        return config

    def get(self, key, default=None):
        keys = key.split('.')
        val = self.config
        for k in keys:
            if not isinstance(val, dict):
                return default
            val = val.get(k)
            if val is None:
                return default
        return val

    def get_token(self):
        token = self.config.get('hf_token', '')
        return token.strip() if token and token.strip() else None

    def get_language(self):
        lang = self.config.get('language', 'en')
        return lang if lang in ['ru', 'en'] else 'en'

    def get_system_prompt(self):
        lang = self.get_language()
        prompts = self.config.get('system_prompt', {})
        return prompts.get(lang, prompts.get('en', 'You are a helpful assistant.'))

    def get_gen_config(self):
        return {
            'max_new_tokens': self.get('gen.max_new_tokens', 512),
            'temperature': self.get('gen.temperature', 0.7),
            'top_p': self.get('gen.top_p', 0.9),
            'do_sample': self.get('gen.do_sample', True)
        }
```

`core/model_manager.py`
```python
"""
Model management: downloading, loading, and optimization
"""
import sys
import openvino_genai as ov
from pathlib import Path
from huggingface_hub import snapshot_download, login
from utils.colors import print_colored
from utils.i18n import get_text

class ModelManager:
    def __init__(self, config, language='en'):
        self.config = config
        self.lang = language
        self.model_id = config.get('model.id')
        self.model_path = config.get('model.path')
        self.device = config.get('device.primary', 'CPU')
        self.backup_device = config.get('device.backup', 'CPU')
        self.token = config.get_token()

    def download_model(self):
        """Download model from Hugging Face"""
        model_dir = Path(self.model_path)

        if model_dir.exists() and any(model_dir.iterdir()):
            print_colored(get_text('model_loaded', self.lang).format(self.model_path), 'success')
            return str(model_dir)

        # Authenticate if token provided
        if self.token:
            try:
                login(token=self.token)
                print_colored(get_text('authenticated', self.lang), 'success')
            except Exception as e:
                print_colored(f"Auth warning: {e}", 'warning')

        print_colored(get_text('downloading', self.lang).format(self.model_id), 'stat')

        try:
            snapshot_download(
                self.model_id,
                local_dir=self.model_path,
                ignore_patterns=["*.h5", "*.ot", "*.msgpack"],
                token=self.token
            )
            print_colored(get_text('downloaded', self.lang), 'success')
            return str(model_dir)
        except Exception as e:
            if "401" in str(e) or "GatedRepoError" in str(e):
                print_colored("❌ Model requires authentication! Add hf_token to config.yml", 'error')
                print_colored("🔑 Get token: https://huggingface.co/settings/tokens", 'stat')
            raise

    def load_pipeline(self, model_path):
        """Load OpenVINO pipeline with proper tokenizer settings"""
        print_colored(get_text('loading_device', self.lang).format(self.device), 'stat', end=' ')

        try:
            # Добавляем дополнительные опции для токенизатора
            config = ov.LLMPipelineConfig()
            config.tokenizer.add_special_tokens = True
            config.tokenizer.padding_side = "left"

            pipeline = ov.LLMPipeline(model_path, self.device, config=config)
            print_colored("✅", 'success')

            # Пробуем настроить токенизатор после загрузки
            try:
                # Для некоторых моделей нужно установить trust_remote_code
                if hasattr(pipeline, 'tokenizer'):
                    pipeline.tokenizer.trust_remote_code = True
            except:
                pass

            return pipeline
        except Exception as e:
            print_colored(f"❌ {str(e)[:50]}", 'error')

            # Try backup device
            if self.backup_device != self.device:
                print_colored(get_text('trying_backup', self.lang), 'warning')
                try:
                    pipeline = ov.LLMPipeline(model_path, self.backup_device)
                    print_colored(get_text('loaded_backup', self.lang).format(self.backup_device), 'success')
                    return pipeline
                except Exception as e2:
                    print_colored(f"Failed to load on backup device: {e2}", 'error')
                    raise
            else:
                raise

    def get_model_info(self, pipeline=None):
        """Get model information"""
        info = {
            'model_id': self.model_id,
            'model_path': self.model_path,
            'device': self.device,
            'max_context': self.config.get('context.max_tokens', 4096)
        }

        if pipeline:
            try:
                # Try to get model config if available
                info['model_type'] = str(type(pipeline))
            except:
                pass

        return info

    def optimize_pipeline(self, pipeline):
        """Apply optimization to pipeline (placeholder for future optimizations)"""
        # This method can be extended with various optimizations:
        # - Enable KV cache
        # - Set performance hints
        # - Configure thread counts
        # - Enable model compression if available

        # For now, just return the pipeline
        return pipeline
```

`main.py`
```python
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
from utils.colors import print_colored, COLORS
from utils.i18n import get_text, TEXTS

# Import prompt toolkit
try:
    from prompt_toolkit import PromptSession
    from prompt_toolkit.key_binding import KeyBindings
    from prompt_toolkit.keys import Keys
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
    print_colored(f"📊 Model info: {model_info['model_id']} on {model_info['device']}", 'stat')
    print_colored(f"📊 Max context: {model_info['max_context']} tokens", 'stat')
    print()

    # Initialize chat session
    chat = ChatSession(pipeline, config, lang)

    # Setup input handler
    if PROMPT_TOOLKIT_AVAILABLE:
        bindings = KeyBindings()

        @bindings.add(Keys.Enter)
        def _(event):
            event.current_buffer.validate_and_handle()

        @bindings.add(Keys.ControlJ)
        def _(event):
            event.current_buffer.insert_text("\n")

        session = PromptSession(key_bindings=bindings, multiline=True)
        prompt_func = lambda: session.prompt(f"\n{get_text('prompt', lang)}")
    else:
        prompt_func = lambda: input(f"\n{get_text('prompt', lang)}")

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
                    print_colored(f"📊 Stats: {stats}", 'stat')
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
```

`requirements.txt`
```text
openvino-genai>=2024.0.0
huggingface-hub>=0.20.0
pyyaml>=6.0
prompt-toolkit>=3.0.0
pypdf>=3.0.0
```

`utils/colors.py`
```python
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
```

`utils/i18n.py`
```python
"""
Internationalization support
"""
import locale
import sys

def get_system_language():
    """Detects the system language"""
    try:
        lang_code = locale.getdefaultlocale()[0]
        if lang_code and lang_code.startswith('ru'):
            return 'ru'
    except:
        pass
    
    if sys.platform == 'win32':
        try:
            import ctypes
            windll = ctypes.windll.kernel32
            lang_id = windll.GetUserDefaultUILanguage()
            if lang_id == 1049:
                return 'ru'
        except:
            pass
    
    return 'en'

TEXTS = {
    'ru': {
        'model_loaded': '✅ Модель: {}',
        'downloading': '📥 Скачивание {}...',
        'converting': '🔄 Конвертация модели в OpenVINO...',
        'downloaded': '✅ Готово',
        'authenticated': '🔐 Аутентификация выполнена',
        'loading_device': '🔌 Загрузка {}...',
        'trying_backup': 'Пробую резервное устройство...',
        'loaded_backup': '✅ Загружено на {}',
        'model_ready': '📊 Модель загружена',
        'history_cleared': '📝 История очищена',
        'context_truncated': '⚠️ Контекст обрезан ({} сообщений -> {} сообщений)',
        'goodbye': 'До свидания!',
        'commands': 'Команды: /clear, /exit',
        'error_install': 'Установите: pip install openvino-genai huggingface-hub',
        'error': 'Ошибка: {}',
        'stats': '📊 {} символов | ⏱️ {:.1f}с | {}',
        'prompt': 'Вы: ',
        'help_title': '🤖 Simple AI Chat | OpenVINO',
        'help_text': '💡 /help - команды | /clear - очистить',
        'lang_name': 'Русский',
        'context_info': '📊 Контекст: {} сообщений (~{} токенов) / {} токенов макс'
    },
    'en': {
        'model_loaded': '✅ Model: {}',
        'downloading': '📥 Downloading {}...',
        'converting': '🔄 Converting model to OpenVINO...',
        'downloaded': '✅ Ready',
        'authenticated': '🔐 Authenticated',
        'loading_device': '🔌 Loading {}...',
        'trying_backup': 'Trying backup device...',
        'loaded_backup': '✅ Loaded on {}',
        'model_ready': '📊 Model loaded',
        'history_cleared': '📝 History cleared',
        'context_truncated': '⚠️ Context truncated ({} messages -> {} messages)',
        'goodbye': 'Goodbye!',
        'commands': 'Commands: /clear, /exit',
        'error_install': 'Install: pip install openvino-genai huggingface-hub',
        'error': 'Error: {}',
        'stats': '📊 {} chars | ⏱️ {:.1f}s | {}',
        'prompt': 'You: ',
        'help_title': '🤖 Simple AI Chat | OpenVINO',
        'help_text': '💡 /help - commands | /clear - clear history',
        'lang_name': 'English',
        'context_info': '📊 Context: {} messages (~{} tokens) / {} max tokens'
    }
}

def get_text(key, lang='en'):
    """Get localized text by key"""
    return TEXTS.get(lang, TEXTS['en']).get(key, key)
```

`utils/text_utils.py`
```python
"""
Text utilities for token counting and formatting
"""
import re

class TextUtils:
    @staticmethod
    def count_tokens_approx(text):
        """Approximate token count based on character type"""
        # Russian/Chinese/Japanese chars (~1 token per char)
        non_latin = len(re.findall(r'[\u0400-\u04FF\u4e00-\u9fff\u3040-\u309f\u30a0-\u30ff]', text))
        # Latin chars and punctuation (~4 chars per token)
        latin = len(text) - non_latin

        return non_latin + (latin // 4)

    @staticmethod
    def truncate_by_tokens(text, max_tokens, token_counter=None):
        """Truncate text by token count"""
        if token_counter is None:
            token_counter = TextUtils.count_tokens_approx

        current_tokens = token_counter(text)
        if current_tokens <= max_tokens:
            return text

        # Binary search for optimal length
        left, right = 0, len(text)
        while left < right:
            mid = (left + right + 1) // 2
            if token_counter(text[:mid]) <= max_tokens:
                left = mid
            else:
                right = mid - 1

        return text[:left] + "..."

    @staticmethod
    def format_messages_to_prompt(messages):
        """Format messages list to chat prompt"""
        prompt = ""
        for msg in messages:
            role = msg['role']
            content = msg['content']

            if role == 'system':
                prompt += f"<|im_start|>system\n{content}<|im_end|>\n"
            elif role == 'user':
                prompt += f"<|im_start|>user\n{content}<|im_end|>\n"
            elif role == 'assistant':
                prompt += f"<|im_start|>assistant\n{content}<|im_end|>\n"

        prompt += "<|im_start|>assistant\n"
        return prompt

    @staticmethod
    def clean_response(text):
        """Clean response from special tags"""
        # Remove think tags
        if '<think>' in text:
            text = text.split('<think>')[0]
        if '</think>' in text:
            text = text.split('</think>')[-1]

        # Remove any leftover special tokens
        text = re.sub(r'<\|.*?\|>', '', text)

        return text.strip()
```


#!/usr/bin/env python3
"""
Simple AI Chat with OpenVINO

Copyright (c) 2026 Simple AI Chat Contributors
Licensed under the MIT License (see LICENSE file for details)

This software uses:
- OpenVINO (Apache 2.0) - https://github.com/openvinotoolkit/openvino
- Hugging Face Hub (Apache 2.0) - https://github.com/huggingface/huggingface_hub
- PyYAML (MIT) - https://github.com/yaml/pyyaml
- prompt-toolkit (BSD) - https://github.com/prompt-toolkit/python-prompt-toolkit
"""

import sys
import time
import os
import locale
from datetime import datetime
from pathlib import Path
import yaml

# Цвета
if sys.platform == 'win32':
    import os
    os.system('')
    
COLORS = {
    'user': '\033[94m',
    'assistant': '\033[38;5;183m',
    'stat': '\033[90m',
    'error': '\033[91m',
    'reset': '\033[0m'
}

def get_system_language():
    """Defines the language of the system"""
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

class ConfigLoader:
    def __init__(self, config_path="config.yml"):
        self.config_path = Path(config_path)
        self.config = self._load()
    
    def _default(self):
        default_lang = get_system_language()
        
        return {
            'language': default_lang,
            'model': {'id': '', 'path': './models/qwen7b'},
            'gen': {'max_new_tokens': 512, 'temperature': 0.7, 'top_p': 0.9},
            'context': {'max_tokens': 4096},  # Максимальный размер контекста
            'device': {'primary': 'CPU'},
            'system_prompt': {
                'ru': 'Ты полезный ассистент. Отвечай кратко и по существу на русском языке.',
                'en': 'You are a helpful assistant. Answer briefly and to the point in English.'
            },
            'storage': {'cache': './cache'}
        }
    
    def _load(self):
        if not self.config_path.exists():
            with open(self.config_path, 'w', encoding='utf-8') as f:
                yaml.dump(self._default(), f, allow_unicode=True)
            return self._default()
        with open(self.config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        if config.get('model', {}).get('id') == '':
            model_path = config.get('model', {}).get('path', './models/qwen7b')
            folder_name = os.path.basename(os.path.normpath(model_path))
            if not folder_name:
                folder_name = 'model'
            config['model']['id'] = folder_name
        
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
    
    def get_language(self):
        lang = self.config.get('language', 'en')
        return lang if lang in ['ru', 'en'] else 'en'
    
    def get_system_prompt(self):
        lang = self.get_language()
        prompts = self.config.get('system_prompt', {})
        return prompts.get(lang, prompts.get('en', 'You are a helpful assistant.'))

config = ConfigLoader()

LANG = config.get_language()

TEXTS = {
    'ru': {
        'model_loaded': '✅ Модель: {}',
        'downloading': '📥 Скачивание {}...',
        'downloaded': '✅ Готово',
        'loading_device': '🔌 Загрузка {}...',
        'trying_cpu': 'Пробую CPU...',
        'loaded_cpu': '✅ Загружено на CPU',
        'model_ready': '📊 Модель загружена',
        'history_cleared': '📝 История очищена',
        'context_truncated': '⚠️ Контекст обрезан ({} токенов -> {} токенов)',
        'goodbye': 'До свидания!',
        'commands': 'Команды: /clear, /exit',
        'error_install': 'Установите: pip install openvino-genai',
        'error': 'Ошибка: {}',
        'stats': '📊 {} символов | ⏱️ {:.1f}с | {}',
        'prompt': 'Вы: ',
        'help_title': '🤖 Simple AI Chat | OpenVINO',
        'help_text': '💡 /help - команды | /clear - очистить',
        'lang_name': 'Русский'
    },
    'en': {
        'model_loaded': '✅ Model: {}',
        'downloading': '📥 Downloading {}...',
        'downloaded': '✅ Ready',
        'loading_device': '🔌 Loading {}...',
        'trying_cpu': 'Trying CPU...',
        'loaded_cpu': '✅ Loaded on CPU',
        'model_ready': '📊 Model loaded',
        'history_cleared': '📝 History cleared',
        'context_truncated': '⚠️ Context truncated ({} tokens -> {} tokens)',
        'goodbye': 'Goodbye!',
        'commands': 'Commands: /clear, /exit',
        'error_install': 'Install: pip install openvino-genai',
        'error': 'Error: {}',
        'stats': '📊 {} chars | ⏱️ {:.1f}s | {}',
        'prompt': 'You: ',
        'help_title': '🤖 Simple AI Chat | OpenVINO',
        'help_text': '💡 /help - commands | /clear - clear history',
        'lang_name': 'English'
    }
}

T = TEXTS[LANG]

try:
    import openvino_genai as ov
except ImportError:
    print(f"{COLORS['error']}{T['error_install']}{COLORS['reset']}")
    sys.exit(1)

from huggingface_hub import snapshot_download


def download_model(model_id, path):
    if Path(path).exists():
        print(T['model_loaded'].format(path))
        return
    print(T['downloading'].format(model_id))
    snapshot_download(model_id, local_dir=path)
    print(T['downloaded'])


class SimpleChat:
    def __init__(self):
        self.model_path = config.get('model.path')
        self.device = config.get('device.primary', 'CPU')
        
        # Maximum size of the context (tokens)
        self.max_context_tokens = config.get('context.max_tokens', 4096)
        # Reserve for the response (30% of the context)
        self.response_reserve = int(self.max_context_tokens * 0.3)
        # Max prompt size
        self.max_prompt_tokens = self.max_context_tokens - self.response_reserve
        
        # System promt
        self.system_prompt = config.get_system_prompt()
        self.messages = [{"role": "system", "content": self.system_prompt}]
        
        # Load model
        download_model(config.get('model.id'), self.model_path)
        
        print(T['loading_device'].format(self.device), end=' ', flush=True)
        if self.device == "NPU":
            opts = {
                "CACHE_DIR": config.get('storage.cache', './cache'),
                "MAX_PROMPT_LEN": config.get('context.max_prompt_len', 1024),
                "MAX_ANSWER_LEN": config.get('context.max_answer_len', 1024),
                }
        else:
            opts = {
                "CACHE_DIR": config.get('storage.cache', './cache')
                }
        
        try:
            self.pipe = ov.LLMPipeline(self.model_path, self.device, **opts)
            print("✅")
        except Exception as e:
            print(f"❌ {str(e)[:50]}")
            print(T['trying_cpu'])
            self.pipe = ov.LLMPipeline(self.model_path, "CPU", **opts)
            print(T['loaded_cpu'])
        
        print(T['model_ready'])
        print(f"{COLORS['stat']}📊 Max context: {self.max_context_tokens} tokens | Max prompt: {self.max_prompt_tokens} tokens{COLORS['reset']}")
    
    def _count_tokens_approx(self, text):
        """Approximate token count (1 token ~ 4 characters)"""
        return len(text) // 4
    
    def _format_prompt(self):
        """Formats messages in prompt"""
        prompt = ""
        for msg in self.messages:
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
    
    def _truncate_context(self):
        """Truncates the context to the maximum size"""
        if len(self.messages) <= 1:
            return
        
        # Counting tokens
        full_prompt = self._format_prompt()
        current_tokens = self._count_tokens_approx(full_prompt)
        
        if current_tokens <= self.max_prompt_tokens:
            return
        
        # Trim the history, leaving the system prompt and the latest messages
        system_msg = self.messages[0]
        history = self.messages[1:]
        
        # Trying to leave the last N messages
        for keep in range(len(history), 0, -1):
            test_messages = [system_msg] + history[-keep:]
            test_prompt = self._format_prompt_from_messages(test_messages)
            test_tokens = self._count_tokens_approx(test_prompt)
            
            if test_tokens <= self.max_prompt_tokens:
                old_len = len(self.messages)
                self.messages = test_messages
                new_len = len(self.messages)
                
                print(f"{COLORS['stat']}{T['context_truncated'].format(old_len, new_len)}{COLORS['reset']}")
                break
    
    def _format_prompt_from_messages(self, messages):
        """Formats the prompt from the message list"""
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
    
    def add_user(self, text):
        self.messages.append({"role": "user", "content": text})
        # Crop the context after adding a new message
        self._truncate_context()
    
    def generate(self):
        """Generates a response"""
        prompt = self._format_prompt()
        
        # Checking the size of the prompt
        prompt_tokens = self._count_tokens_approx(prompt)
        if prompt_tokens > self.max_prompt_tokens:
            print(f"{COLORS['error']}⚠️ Prompt too large: {prompt_tokens} > {self.max_prompt_tokens}{COLORS['reset']}")
            self._truncate_context()
            prompt = self._format_prompt()
        
        # Creating a generation configuration
        gen_config = ov.GenerationConfig()
        gen_config.max_new_tokens = config.get('gen.max_new_tokens', 512)
        gen_config.temperature = config.get('gen.temperature', 0.7)
        gen_config.top_p = config.get('gen.top_p', 0.9)
        gen_config.do_sample = True
        
        print(f"{COLORS['assistant']}", end="", flush=True)
        
        start_time = time.time()
        response = ""
        
        try:
            for chunk in self.pipe.generate(prompt, gen_config, stream=True):
                if hasattr(chunk, 'text'):
                    text = chunk.text
                else:
                    text = str(chunk)
                
                # Фильтруем теги think если есть
                if '<think>' in text:
                    text = text.split('<think>')[0]
                if '</think>' in text:
                    text = text.split('</think>')[-1]
                
                if text:
                    sys.stdout.write(text)
                    sys.stdout.flush()
                    response += text
            
            elapsed = time.time() - start_time
            stats = T['stats'].format(len(response), elapsed, datetime.now().strftime('%H:%M:%S'))
            print(f"{COLORS['stat']}{stats}{COLORS['reset']}")
            
            if response.strip():
                self.messages.append({"role": "assistant", "content": response.strip()})
                # After adding the answer, crop the context.
                self._truncate_context()
            
            return response
            
        except Exception as e:
            print(f"{COLORS['error']}\n{T['error'].format(e)}{COLORS['reset']}")
            return None
    
    def clear(self):
        system = self.messages[0]
        self.messages = [system]
        print(T['history_cleared'])
    
    def show_context(self):
        """Показывает информацию о контексте"""
        prompt = self._format_prompt()
        tokens = self._count_tokens_approx(prompt)
        print(f"{COLORS['stat']}📊 Context: {tokens} / {self.max_prompt_tokens} tokens ({len(self.messages)} messages){COLORS['reset']}")


def main():
    print(f"\n{COLORS['stat']}{'='*50}")
    print(f"{T['help_title']}")
    print(f"🌐 Language: {T['lang_name']}")
    print(f"{T['help_text']}")
    print(f"{'='*50}{COLORS['reset']}\n")
    
    chat = SimpleChat()
    
    from prompt_toolkit import PromptSession
    from prompt_toolkit.key_binding import KeyBindings
    from prompt_toolkit.keys import Keys
    
    bindings = KeyBindings()
    
    @bindings.add(Keys.Enter)
    def _(event):
        event.current_buffer.validate_and_handle()
    
    @bindings.add(Keys.ControlJ)
    def _(event):
        event.current_buffer.insert_text("\n")
    
    session = PromptSession(key_bindings=bindings, multiline=True)
    
    while True:
        try:
            text = session.prompt(f"\n{T['prompt']}")
            
            if not text.strip():
                continue
            
            if text.startswith('/'):
                cmd = text.split()[0].lower()
                
                if cmd == '/exit':
                    print(T['goodbye'])
                    break
                elif cmd == '/clear':
                    chat.clear()
                elif cmd == '/context':
                    chat.show_context()
                elif cmd == '/help':
                    print(f"{COLORS['stat']}{T['commands']} /context{COLORS['reset']}")
                continue
            
            chat.add_user(text)
            chat.generate()
            
        except KeyboardInterrupt:
            print(f"\n{T['goodbye']}")
            break
        except Exception as e:
            print(f"{COLORS['error']}{T['error'].format(e)}{COLORS['reset']}")


if __name__ == "__main__":
    main()

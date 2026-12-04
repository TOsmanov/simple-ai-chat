"""
Configuration loader module
"""
import yaml
from pathlib import Path
from utils.i18n import get_system_language

class ConfigLoader:
    def __init__(self, config_path="app/config.yml"):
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
            'presets': {},
            'storage': {
                'cache': './cache',
                'models': './models',
                'history': './history.json'
            }
        }

    def _load(self):
        if not self.config_path.exists():
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_path, 'w', encoding='utf-8') as f:
                yaml.dump(self._default(), f, allow_unicode=True)
            return self._default()

        with open(self.config_path, 'r', encoding='utf-8') as f:
            # Empty or invalid-structured YAML yields None — fall back to {}
            config = yaml.safe_load(f) or {}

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

    def get_history_path(self):
        """Path to the conversation history file (None to disable persistence)"""
        return self.get('storage.history', './history.json')

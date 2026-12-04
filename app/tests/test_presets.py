"""Tests for role presets and the /role command"""
import pytest
from unittest.mock import Mock
from core.presets import PRESETS, resolve_presets
from core.chat_session import ChatSession


class MockConfig:
    """Mock configuration for testing"""
    def __init__(self, presets=None):
        self.presets = presets

    def get(self, key, default=None):
        configs = {
            'context.max_tokens': 4096,
            'gen.max_new_tokens': 512,
            'gen.temperature': 0.7,
            'gen.top_p': 0.9,
            'gen.do_sample': True,
            'presets': self.presets,
        }
        value = configs.get(key, default)
        return default if value is None else value

    def get_system_prompt(self):
        return "You are a helpful assistant."


def make_chat(config=None):
    pipeline = Mock()
    pipeline.generate = lambda prompt, config, streamer=None, **kw: None
    return ChatSession(pipeline, config or MockConfig(), language='en')


class TestResolvePresets:
    """Test suite for preset resolution"""

    def test_builtin_presets_english(self):
        presets = resolve_presets(MockConfig(), 'en')

        for name in ('assistant', 'corrector', 'translator', 'summarizer', 'coder', 'explain'):
            assert name in presets
            assert presets[name]['prompt']
            assert presets[name]['title']

    def test_builtin_presets_russian(self):
        presets = resolve_presets(MockConfig(), 'ru')

        assert 'корректор' in presets['corrector']['prompt'].lower()
        assert 'переводчик' in presets['translator']['prompt'].lower()

    def test_every_builtin_has_both_languages(self):
        for name, preset in PRESETS.items():
            assert set(preset['prompt']) == {'ru', 'en'}, name
            assert set(preset['title']) == {'ru', 'en'}, name

    def test_user_preset_string(self):
        config = MockConfig(presets={'pirate': 'Arr, answer like a pirate!'})
        presets = resolve_presets(config, 'en')

        assert presets['pirate']['prompt'] == 'Arr, answer like a pirate!'
        assert presets['pirate']['title'] == 'pirate'
        # Built-ins are still there
        assert 'assistant' in presets

    def test_user_preset_per_language(self):
        config = MockConfig(presets={'poet': {'ru': 'Ты поэт', 'en': 'You are a poet'}})

        assert resolve_presets(config, 'ru')['poet']['prompt'] == 'Ты поэт'
        assert resolve_presets(config, 'en')['poet']['prompt'] == 'You are a poet'

    def test_user_preset_overrides_builtin(self):
        config = MockConfig(presets={'corrector': 'Custom corrector prompt'})
        presets = resolve_presets(config, 'en')

        assert presets['corrector']['prompt'] == 'Custom corrector prompt'

    def test_invalid_presets_section_ignored(self):
        config = MockConfig(presets="not a dict")
        presets = resolve_presets(config, 'en')

        assert 'assistant' in presets


class TestRoleCommand:
    """Test the /role command through the real dispatcher"""

    def test_role_list(self, capsys):
        import main as app_main
        chat = make_chat()

        assert app_main.handle_command('/role', '', chat, 'en') is True
        out = capsys.readouterr().out
        assert 'corrector' in out
        assert 'translator' in out
        # The configured prompt matches no preset, so nothing is marked current
        assert '(current)' not in out

    def test_role_switch(self, capsys):
        import main as app_main
        chat = make_chat()

        assert app_main.handle_command('/role', 'corrector', chat, 'en') is True
        assert chat.system_prompt == resolve_presets(MockConfig(), 'en')['corrector']['prompt']
        assert chat.messages[0]['content'] == chat.system_prompt

        # Listing now marks the active role
        app_main.handle_command('/role', '', chat, 'en')
        assert '(current)' in capsys.readouterr().out

    def test_role_switch_keeps_history(self):
        import main as app_main
        chat = make_chat()
        chat.add_user_message("some text")

        app_main.handle_command('/role', 'translator', chat, 'en')

        assert len(chat.messages) == 2
        assert chat.messages[1]['content'] == 'some text'

    def test_role_unknown(self, capsys):
        import main as app_main
        chat = make_chat()
        original = chat.system_prompt

        assert app_main.handle_command('/role', 'nonexistent', chat, 'en') is True
        assert chat.system_prompt == original
        assert 'Unknown role' in capsys.readouterr().out

    def test_role_from_config(self):
        import main as app_main
        config = MockConfig(presets={'pirate': 'Arr!'})
        chat = make_chat(config)

        app_main.handle_command('/role', 'pirate', chat, 'en')
        assert chat.system_prompt == 'Arr!'

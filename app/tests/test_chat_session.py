"""Tests for chat session"""
import json
import pytest
from pathlib import Path
from unittest.mock import Mock
from tempfile import TemporaryDirectory
from core.chat_session import ChatSession
from core.config_loader import ConfigLoader
from utils.text_utils import TextUtils


class MockConfig:
    """Mock configuration for testing"""
    def __init__(self, history_path=None):
        self.history_path = history_path

    def get(self, key, default=None):
        configs = {
            'context.max_tokens': 4096,
            'gen.max_new_tokens': 512,
            'gen.temperature': 0.7,
            'gen.top_p': 0.9,
            'gen.do_sample': True,
            'storage.history': self.history_path
        }
        return configs.get(key, default)

    def get_system_prompt(self):
        return "You are a helpful assistant."


def make_streaming_pipeline(chunks):
    """Create a mock pipeline that streams the given text chunks via streamer"""
    pipeline = Mock()

    def mock_generate(prompt, config, streamer=None, **kwargs):
        for chunk in chunks:
            if streamer is not None:
                streamer(chunk)
        return Mock(texts=[''.join(chunks)])

    pipeline.generate = mock_generate
    return pipeline


class TestChatSession:
    """Test suite for ChatSession"""

    @pytest.fixture
    def mock_pipeline(self):
        """Create mock pipeline streaming a simple response"""
        return make_streaming_pipeline(["Hello ", "world", "!"])

    @pytest.fixture
    def chat_session(self, mock_pipeline):
        """Create chat session for testing"""
        config = MockConfig()
        return ChatSession(mock_pipeline, config, language='en')

    def test_initialization(self, chat_session):
        """Test chat session initialization"""
        assert chat_session.messages[0]['role'] == 'system'
        assert chat_session.max_context_tokens == 4096
        assert chat_session.max_prompt_tokens == 2867  # 4096 * 0.7

    def test_add_user_message(self, chat_session):
        """Test adding user message"""
        chat_session.add_user_message("Hello AI")

        assert len(chat_session.messages) == 2
        assert chat_session.messages[1]['role'] == 'user'
        assert chat_session.messages[1]['content'] == "Hello AI"

    def test_clear_history(self, chat_session):
        """Test clearing conversation history"""
        chat_session.add_user_message("Test message")
        assert len(chat_session.messages) == 2

        chat_session.clear_history()
        assert len(chat_session.messages) == 1
        assert chat_session.messages[0]['role'] == 'system'

    def test_generate_response(self, chat_session, mock_pipeline, capsys):
        """Test response generation"""
        chat_session.add_user_message("Hello")
        response = chat_session.generate_response()

        assert response == "Hello world!"

    def test_generate_response_cleans_think_tags(self, capsys):
        """Test that think blocks are stripped even when split across chunks"""
        pipeline = make_streaming_pipeline([
            "<th", "ink>secret", " reasoning</th", "ink>", "Real", " answer"
        ])
        chat = ChatSession(pipeline, MockConfig(), language='en')
        chat.add_user_message("Hi")
        response = chat.generate_response()

        assert response == "Real answer"
        assert chat.messages[-1]['content'] == "Real answer"

    def test_generate_response_cleans_special_tokens(self):
        """Test that special tokens are stripped from the streamed response"""
        pipeline = make_streaming_pipeline(["Hi<|im_", "end|> there"])
        chat = ChatSession(pipeline, MockConfig(), language='en')
        chat.add_user_message("Hello")
        response = chat.generate_response()

        assert response == "Hi there"

    def test_context_truncation(self, chat_session):
        """Test context truncation when exceeding limit"""
        # Add many messages to exceed context
        chat_session.max_prompt_tokens = 10  # Very small for testing

        for i in range(20):
            chat_session.add_user_message(f"Message {i}")

        # Should trigger truncation
        assert len(chat_session.messages) < 22  # 1 system + 20 user, should be less

    def test_retry_last(self, chat_session):
        """Test retry drops the last assistant reply and regenerates"""
        chat_session.add_user_message("Hello")
        chat_session.generate_response()
        assert chat_session.messages[-1]['role'] == 'assistant'

        response = chat_session.retry_last()

        assert response == "Hello world!"
        # Still one user + one assistant message
        roles = [m['role'] for m in chat_session.messages]
        assert roles == ['system', 'user', 'assistant']

    def test_retry_without_messages(self, chat_session):
        """Test retry with no user messages does nothing"""
        assert chat_session.retry_last() is None
        assert len(chat_session.messages) == 1

    def test_set_system_prompt(self, chat_session):
        """Test replacing the system prompt at runtime"""
        chat_session.add_user_message("Hi")
        chat_session.set_system_prompt("New prompt")

        assert chat_session.system_prompt == "New prompt"
        assert chat_session.messages[0] == {"role": "system", "content": "New prompt"}
        assert len(chat_session.messages) == 2

    def test_save_and_load_history(self):
        """Test saving history to JSON and loading it back"""
        with TemporaryDirectory() as tmpdir:
            history_path = str(Path(tmpdir) / "history.json")
            config = MockConfig(history_path=history_path)

            chat = ChatSession(make_streaming_pipeline(["Answer"]), config, language='en')
            chat.add_user_message("Question")
            chat.generate_response()
            assert chat.save_history() is True

            data = json.loads(Path(history_path).read_text(encoding='utf-8'))
            assert len(data) == 3

            # Load into a fresh session
            chat2 = ChatSession(make_streaming_pipeline(["x"]), config, language='en')
            assert chat2.load_history() is True
            assert len(chat2.messages) == 3
            assert chat2.messages[0]['role'] == 'system'
            assert chat2.messages[1]['content'] == "Question"
            assert chat2.messages[2]['content'] == "Answer"

    def test_load_history_missing_file(self, chat_session):
        """Test loading history from a missing file"""
        assert chat_session.load_history("/nonexistent/history.json") is False

    def test_load_history_keeps_configured_system_prompt(self):
        """Test that loading history does not override the configured system prompt"""
        with TemporaryDirectory() as tmpdir:
            history_path = Path(tmpdir) / "history.json"
            history_path.write_text(json.dumps([
                {"role": "system", "content": "Old prompt"},
                {"role": "user", "content": "Hi"},
                {"role": "assistant", "content": "Hello"}
            ]), encoding='utf-8')

            chat = ChatSession(make_streaming_pipeline(["x"]), MockConfig(), language='en')
            assert chat.load_history(str(history_path)) is True
            assert chat.messages[0]['content'] == "You are a helpful assistant."
            assert len(chat.messages) == 3

    def test_export_markdown(self, chat_session):
        """Test exporting the conversation to Markdown"""
        with TemporaryDirectory() as tmpdir:
            export_path = str(Path(tmpdir) / "chat.md")
            chat_session.add_user_message("Hello")
            chat_session.generate_response()

            assert chat_session.export_markdown(export_path) is True

            content = Path(export_path).read_text(encoding='utf-8')
            assert "Hello" in content
            assert "Hello world!" in content
            # System prompt is not exported
            assert "helpful assistant" not in content

    def test_get_stats(self, chat_session):
        """Test getting chat statistics"""
        chat_session.add_user_message("Test")
        stats = chat_session.get_stats()

        assert 'message_count' in stats
        assert 'context_tokens' in stats
        assert 'max_context_tokens' in stats
        assert stats['message_count'] == 2
        assert stats['user_messages'] == 1
        assert stats['assistant_messages'] == 0

    def test_show_context_info(self, chat_session, capsys):
        """Test displaying context information"""
        chat_session.show_context_info()
        captured = capsys.readouterr()

        assert "Context" in captured.out or "Контекст" in captured.out

    @pytest.mark.parametrize("user_input", [
        "Short message",
        "A" * 1000,  # Long message
        "Mixed language Привет мир",
        "Numbers 12345 and symbols !@#$%"
    ])
    def test_various_user_inputs(self, chat_session, user_input):
        """Test handling various user inputs"""
        chat_session.add_user_message(user_input)
        assert chat_session.messages[-1]['content'] == user_input

    def test_response_saving(self, chat_session, mock_pipeline):
        """Test that response is saved to history"""
        chat_session.add_user_message("Test")
        response = chat_session.generate_response()

        if response:
            assert len(chat_session.messages) == 3  # system, user, assistant
            assert chat_session.messages[-1]['role'] == 'assistant'
            assert chat_session.messages[-1]['content'] == response

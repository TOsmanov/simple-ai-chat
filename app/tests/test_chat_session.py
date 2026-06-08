"""Tests for chat session"""
import pytest
from unittest.mock import Mock, MagicMock
from core.chat_session import ChatSession
from core.config_loader import ConfigLoader
from utils.text_utils import TextUtils


class MockConfig:
    """Mock configuration for testing"""
    def get(self, key, default=None):
        configs = {
            'context.max_tokens': 4096,
            'gen.max_new_tokens': 512,
            'gen.temperature': 0.7,
            'gen.top_p': 0.9,
            'gen.do_sample': True
        }
        return configs.get(key, default)
    
    def get_system_prompt(self):
        return "You are a helpful assistant."


class TestChatSession:
    """Test suite for ChatSession"""
    
    @pytest.fixture
    def mock_pipeline(self):
        """Create mock pipeline"""
        pipeline = Mock()
        
        # Mock generate method
        def mock_generate(prompt, config, stream=True):
            chunks = [
                Mock(text="Hello "),
                Mock(text="world"),
                Mock(text="!")
            ]
            for chunk in chunks:
                yield chunk
        
        pipeline.generate = mock_generate
        return pipeline
    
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
        
        assert response is not None
        assert len(response) > 0
    
    def test_context_truncation(self, chat_session):
        """Test context truncation when exceeding limit"""
        # Add many messages to exceed context
        chat_session.max_prompt_tokens = 10  # Very small for testing
        
        for i in range(20):
            chat_session.add_user_message(f"Message {i}")
        
        # Should trigger truncation
        assert len(chat_session.messages) < 22  # 1 system + 20 user, should be less
    
    def test_get_stats(self, chat_session):
        """Test getting chat statistics"""
        chat_session.add_user_message("Test")
        stats = chat_session.get_stats()
        
        assert 'message_count' in stats
        assert 'context_tokens' in stats
        assert 'max_context_tokens' in stats
        assert stats['message_count'] == 2
    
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

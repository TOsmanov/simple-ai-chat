"""Integration tests for the chat application"""
import pytest
from pathlib import Path
from tempfile import TemporaryDirectory
import yaml

from core.config_loader import ConfigLoader
from core.model_manager import ModelManager
from core.chat_session import ChatSession
from utils.text_utils import TextUtils


class TestIntegration:
    """Integration test suite"""
    
    @pytest.fixture
    def temp_config(self):
        """Create temporary configuration"""
        with TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.yml"
            config = {
                'language': 'en',
                'hf_token': '',
                'model': {
                    'id': 'test/model',
                    'path': str(Path(tmpdir) / 'model'),
                    'use_openvino_format': True
                },
                'gen': {
                    'max_new_tokens': 128,
                    'temperature': 0.7,
                    'top_p': 0.9,
                    'do_sample': True
                },
                'context': {
                    'max_tokens': 2048
                },
                'device': {
                    'primary': 'CPU',
                    'backup': 'CPU'
                },
                'system_prompt': {
                    'ru': 'Test prompt RU',
                    'en': 'Test prompt EN'
                },
                'storage': {
                    'cache': str(Path(tmpdir) / 'cache'),
                    'models': str(Path(tmpdir) / 'models')
                }
            }
            
            with open(config_path, 'w') as f:
                yaml.dump(config, f)
            
            yield config_path, tmpdir
    
    def test_config_chat_integration(self, temp_config):
        """Test configuration loading with chat session"""
        config_path, tmpdir = temp_config
        config = ConfigLoader(str(config_path))
        
        assert config.get_language() == 'en'
        assert config.get_system_prompt() == 'Test prompt EN'
    
    def test_text_processing_pipeline(self):
        """Test complete text processing pipeline"""
        # Create messages
        messages = [
            {"role": "system", "content": "You are helpful"},
            {"role": "user", "content": "Hello, how are you?"}
        ]
        
        # Format prompt
        prompt = TextUtils.format_messages_to_prompt(messages)
        assert "<|im_start|>" in prompt
        
        # Count tokens
        tokens = TextUtils.count_tokens_approx(prompt)
        assert tokens > 0
        
        # Clean response
        response = "Here is my <think>thinking</think>response"
        cleaned = TextUtils.clean_response(response)
        assert "think" not in cleaned
    
    @pytest.mark.slow
    def test_full_workflow_mock(self, temp_config):
        """Test full workflow with mocked components"""
        from unittest.mock import Mock

        # Mock pipeline streaming via the streamer callback
        mock_pipeline = Mock()
        def mock_generate(prompt, config, streamer=None, **kwargs):
            if streamer is not None:
                streamer("Mock response")
        mock_pipeline.generate = mock_generate

        # Create config from the temp file (never touch the real config.yml)
        config_path, tmpdir = temp_config
        config = ConfigLoader(str(config_path))

        # Create chat session
        chat = ChatSession(mock_pipeline, config, language='en')

        # Add user message
        chat.add_user_message("Test message")
        assert len(chat.messages) == 2

        # Generate response
        response = chat.generate_response()

        # Verify
        assert response == "Mock response"

        # Clear history
        chat.clear_history()
        assert len(chat.messages) == 1

        # Get stats
        stats = chat.get_stats()
        assert stats['message_count'] == 1
    
    def test_config_updates(self, temp_config):
        """Test configuration updates propagate correctly"""
        config_path, tmpdir = temp_config
        
        # Load initial config
        config1 = ConfigLoader(str(config_path))
        assert config1.get('gen.max_new_tokens') == 128
        
        # Update config file
        with open(config_path, 'r') as f:
            config_data = yaml.safe_load(f)
        
        config_data['gen']['max_new_tokens'] = 256
        
        with open(config_path, 'w') as f:
            yaml.dump(config_data, f)
        
        # Load new config
        config2 = ConfigLoader(str(config_path))
        assert config2.get('gen.max_new_tokens') == 256
    
    def test_language_switching(self, temp_config):
        """Test language switching"""
        config_path, tmpdir = temp_config
        
        # Set Russian
        with open(config_path, 'r') as f:
            config_data = yaml.safe_load(f)
        
        config_data['language'] = 'ru'
        
        with open(config_path, 'w') as f:
            yaml.dump(config_data, f)
        
        config = ConfigLoader(str(config_path))
        assert config.get_language() == 'ru'
        assert config.get_system_prompt() == 'Test prompt RU'
        
        # Set English
        with open(config_path, 'r') as f:
            config_data = yaml.safe_load(f)
        
        config_data['language'] = 'en'
        
        with open(config_path, 'w') as f:
            yaml.dump(config_data, f)
        
        config = ConfigLoader(str(config_path))
        assert config.get_language() == 'en'
        assert config.get_system_prompt() == 'Test prompt EN'


@pytest.mark.slow
class TestPerformance:
    """Performance tests"""
    
    def test_token_counting_performance(self):
        """Test token counting performance"""
        import time
        
        text = "This is a test " * 1000
        
        start = time.time()
        for _ in range(1000):
            TextUtils.count_tokens_approx(text)
        elapsed = time.time() - start
        
        # Should handle 1000 iterations in < 1 second
        assert elapsed < 1.0
    
    def test_format_messages_performance(self):
        """Test message formatting performance"""
        import time
        
        messages = [{"role": "user", "content": f"Message {i}"} for i in range(100)]
        
        start = time.time()
        for _ in range(100):
            TextUtils.format_messages_to_prompt(messages)
        elapsed = time.time() - start
        
        # Should handle 100 iterations in < 0.5 seconds
        assert elapsed < 0.5

"""Tests for text utilities"""
import pytest
from utils.text_utils import TextUtils


class TestTextUtils:
    """Test suite for TextUtils class"""
    
    def test_count_tokens_approx_latin(self):
        """Test token counting for Latin text"""
        text = "Hello world this is a test"
        tokens = TextUtils.count_tokens_approx(text)
        # ~4 chars per token, 25 chars = ~6 tokens
        assert tokens == 6  # 25 // 4 = 6
    
    def test_count_tokens_approx_cyrillic(self):
        """Test token counting for Cyrillic text"""
        text = "Привет мир это тест"
        tokens = TextUtils.count_tokens_approx(text)
        # Cyrillic chars count as 1 token each
        assert tokens == len(text)  # 18 tokens
    
    def test_count_tokens_approx_mixed(self):
        """Test token counting for mixed text"""
        text = "Hello Привет world мир"
        tokens = TextUtils.count_tokens_approx(text)
        # Latin: 11 chars = 2 tokens, Cyrillic: 10 chars = 10 tokens, total 12
        assert tokens == 12
    
    def test_truncate_by_tokens_within_limit(self):
        """Test truncation when text is within limit"""
        text = "Short text"
        truncated = TextUtils.truncate_by_tokens(text, 100)
        assert truncated == text
    
    def test_truncate_by_tokens_exceed_limit(self):
        """Test truncation when text exceeds limit"""
        text = "This is a very long text that should be truncated"
        truncated = TextUtils.truncate_by_tokens(text, 5)
        assert len(truncated) < len(text)
        assert truncated.endswith("...")
    
    def test_format_messages_to_prompt(self):
        """Test formatting messages to chat prompt"""
        messages = [
            {"role": "system", "content": "You are helpful"},
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi there"}
        ]
        
        prompt = TextUtils.format_messages_to_prompt(messages)
        
        assert "<|im_start|>system\nYou are helpful<|im_end|>\n" in prompt
        assert "<|im_start|>user\nHello<|im_end|>\n" in prompt
        assert "<|im_start|>assistant\nHi there<|im_end|>\n" in prompt
        assert prompt.endswith("<|im_start|>assistant\n")
    
    def test_clean_response_think_tags(self):
        """Test cleaning think tags from response"""
        text = "<think>I should be helpful</think>Hello user!"
        cleaned = TextUtils.clean_response(text)
        assert "think" not in cleaned
        assert "Hello user!" in cleaned
    
    def test_clean_response_special_tokens(self):
        """Test cleaning special tokens"""
        text = "<|im_start|>assistant\nHello<|im_end|>"
        cleaned = TextUtils.clean_response(text)
        assert "<|im_start|>" not in cleaned
        assert "<|im_end|>" not in cleaned
        assert "Hello" in cleaned
    
    def test_clean_response_no_tags(self):
        """Test cleaning text without special tags"""
        text = "Regular text without any tags"
        cleaned = TextUtils.clean_response(text)
        assert cleaned == text
    
    @pytest.mark.parametrize("text,expected", [
        ("", 0),
        ("a", 0),  # 1 char = 0 tokens (//4)
        ("abcd", 1),  # 4 chars = 1 token
        ("Hello world", 2),  # 11 chars = 2 tokens
        ("Привет", 6),  # 6 Cyrillic chars = 6 tokens
    ])
    def test_count_tokens_various_lengths(self, text, expected):
        """Test token counting for various text lengths"""
        assert TextUtils.count_tokens_approx(text) == expected

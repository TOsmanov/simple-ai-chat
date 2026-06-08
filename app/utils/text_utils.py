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

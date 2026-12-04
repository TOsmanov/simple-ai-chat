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
        # Remove closed think blocks (keep text after the closing tag)
        if '</think>' in text:
            text = text.split('</think>')[-1]
        elif '<think>' in text:
            # Unclosed think block: everything after it is reasoning
            text = text.split('<think>')[0]

        # Remove any leftover special tokens
        text = re.sub(r'<\|.*?\|>', '', text)

        return text


class StreamCleaner:
    """Incrementally strip <think> blocks and <|...|> special tokens from a
    streamed response. Handles tags split across chunk boundaries."""

    THINK_OPEN = '<think>'
    THINK_CLOSE = '</think>'

    def __init__(self):
        self._buf = ''
        self._in_think = False

    def feed(self, text):
        """Add a chunk, return the part that is safe to display now"""
        self._buf += text
        return self._process(final=False)

    def flush(self):
        """End of stream: return any remaining displayable text"""
        return self._process(final=True)

    @staticmethod
    def _partial_tail(text, tag):
        """Longest suffix of text that is a proper prefix of tag ('' if none)"""
        for length in range(min(len(text), len(tag) - 1), 0, -1):
            if text.endswith(tag[:length]):
                return tag[:length]
        return ''

    def _process(self, final):
        out = []
        buf, self._buf = self._buf, ''
        i, n = 0, len(buf)

        while i < n:
            if self._in_think:
                j = buf.find(self.THINK_CLOSE, i)
                if j == -1:
                    # Drop reasoning; keep a possible partial '</think>' tail
                    if not final:
                        self._buf = self._partial_tail(buf[i:], self.THINK_CLOSE)
                    break
                i = j + len(self.THINK_CLOSE)
                self._in_think = False
                continue

            j = buf.find('<', i)
            if j == -1:
                out.append(buf[i:])
                break

            out.append(buf[i:j])
            rest = buf[j:]

            if rest.startswith(self.THINK_OPEN):
                self._in_think = True
                i = j + len(self.THINK_OPEN)
            elif rest.startswith(self.THINK_CLOSE):
                i = j + len(self.THINK_CLOSE)
            elif rest.startswith('<|'):
                k = buf.find('|>', j + 2)
                if k != -1:
                    i = k + 2
                elif final:
                    break  # unterminated special token: drop it
                else:
                    self._buf = rest
                    break
            else:
                # '<' may be the start of a tag split across chunks
                partial = self._partial_tail(rest, self.THINK_OPEN) or \
                          self._partial_tail(rest, self.THINK_CLOSE)
                if partial and not final:
                    out.append(rest[:len(rest) - len(partial)])
                    self._buf = partial
                    break
                out.append('<')
                i = j + 1

        return ''.join(out)

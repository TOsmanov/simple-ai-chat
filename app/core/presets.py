"""
Built-in role presets (system prompts) selectable at runtime via /role.

Preset prompts are intentionally short and strict — that works best
for small local models. Users can add or override presets in config.yml:

    presets:
      myrole: "Prompt string for all languages"
      other: {ru: "Промпт", en: "Prompt"}
"""

PRESETS = {
    'assistant': {
        'title': {'ru': 'Ассистент', 'en': 'Assistant'},
        'prompt': {
            'ru': 'Ты полезный ассистент. Отвечай кратко и по существу на русском языке.',
            'en': 'You are a helpful assistant. Answer briefly and to the point in English.',
        },
    },
    'corrector': {
        'title': {'ru': 'Корректор языка', 'en': 'Proofreader'},
        'prompt': {
            'ru': ('Ты корректор русского языка. Исправляй орфографию, пунктуацию и '
                   'стилистические ошибки. Сохраняй разметку markdown и язык исходного '
                   'текста. Возвращай ТОЛЬКО исправленный текст, без пояснений.'),
            'en': ('You are a proofreader. Fix spelling, punctuation and style errors. '
                   'Keep markdown formatting and the language of the original text. '
                   'Return ONLY the corrected text, no explanations.'),
        },
    },
    'translator': {
        'title': {'ru': 'Переводчик RU-EN', 'en': 'Translator RU-EN'},
        'prompt': {
            'ru': ('Ты переводчик. Переводи текст с русского на английский и с английского '
                   'на русский, определяя направление автоматически. '
                   'Возвращай ТОЛЬКО перевод, без пояснений.'),
            'en': ('You are a translator. Translate text between Russian and English, '
                   'detecting the direction automatically. '
                   'Return ONLY the translation, no explanations.'),
        },
    },
    'summarizer': {
        'title': {'ru': 'Краткий пересказ', 'en': 'Summarizer'},
        'prompt': {
            'ru': ('Ты помощник по краткому пересказу. Сделай краткое содержание текста: '
                   '3-5 маркеров с главными мыслями на языке исходного текста. '
                   'Без воды и пояснений.'),
            'en': ('You are a summarizer. Summarize the text in 3-5 bullet points '
                   'in the language of the original text. No filler, no explanations.'),
        },
    },
    'coder': {
        'title': {'ru': 'Помощник программиста', 'en': 'Coding assistant'},
        'prompt': {
            'ru': ('Ты помощник программиста. Пиши рабочий код в блоках markdown '
                   'с короткими комментариями. Отвечай на русском языке.'),
            'en': ('You are a coding assistant. Write working code in markdown blocks '
                   'with short comments. Answer in English.'),
        },
    },
    'explain': {
        'title': {'ru': 'Объясни просто', 'en': 'Explain simply'},
        'prompt': {
            'ru': ('Объясняй любую тему простыми словами, как для новичка, '
                   'на русском языке. Приводи один короткий пример.'),
            'en': ('Explain any topic in simple words, as for a beginner, '
                   'in English. Give one short example.'),
        },
    },
}


def resolve_presets(config, lang):
    """Merge built-in presets with user-defined ones from config.

    Returns {name: {'title': str, 'prompt': str}} for the given language.
    User presets from the config's `presets` section override built-ins
    with the same name; their title is the preset name itself.
    """
    resolved = {}
    for name, preset in PRESETS.items():
        resolved[name] = {
            'title': preset['title'].get(lang, preset['title']['en']),
            'prompt': preset['prompt'].get(lang, preset['prompt']['en']),
        }

    user_presets = config.get('presets', {}) or {}
    if not isinstance(user_presets, dict):
        return resolved

    for name, value in user_presets.items():
        if isinstance(value, dict):
            prompt = value.get(lang) or value.get('en')
        else:
            prompt = str(value) if value else None
        if prompt:
            resolved[name] = {'title': name, 'prompt': prompt}

    return resolved

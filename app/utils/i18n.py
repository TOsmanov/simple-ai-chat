"""
Internationalization support
"""
import locale
import sys

def get_system_language():
    """Detects the system language"""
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

TEXTS = {
    'ru': {
        'model_loaded': '✅ Модель: {}',
        'downloading': '📥 Скачивание {}...',
        'converting': '🔄 Конвертация модели в OpenVINO...',
        'downloaded': '✅ Готово',
        'authenticated': '🔐 Аутентификация выполнена',
        'loading_device': '🔌 Загрузка {}...',
        'trying_backup': 'Пробую резервное устройство...',
        'loaded_backup': '✅ Загружено на {}',
        'model_ready': '📊 Модель загружена',
        'history_cleared': '📝 История очищена',
        'context_truncated': '⚠️ Контекст обрезан ({} сообщений -> {} сообщений)',
        'goodbye': 'До свидания!',
        'commands': 'Команды: /clear, /exit',
        'error_install': 'Установите: pip install openvino-genai huggingface-hub',
        'error': 'Ошибка: {}',
        'stats': '📊 {} символов | ⏱️ {:.1f}с | {}',
        'prompt': '⌨️ Вы: ',
        'bot_prefix': '🤖 AI: ',  # Добавлен префикс для бота
        'help_title': '🤖 Simple AI Chat | OpenVINO',
        'help_text': '💡 /help - команды | /clear - очистить',
        'lang_name': 'Русский',
        'context_info': '📊 Контекст: {} сообщений (~{} токенов) / {} токенов макс',
        'thinking': '🤔 Думаю...',
        'response_time': '⏱️ Время ответа'
    },
    'en': {
        'model_loaded': '✅ Model: {}',
        'downloading': '📥 Downloading {}...',
        'converting': '🔄 Converting model to OpenVINO...',
        'downloaded': '✅ Ready',
        'authenticated': '🔐 Authenticated',
        'loading_device': '🔌 Loading {}...',
        'trying_backup': 'Trying backup device...',
        'loaded_backup': '✅ Loaded on {}',
        'model_ready': '📊 Model loaded',
        'history_cleared': '📝 History cleared',
        'context_truncated': '⚠️ Context truncated ({} messages -> {} messages)',
        'goodbye': 'Goodbye!',
        'commands': 'Commands: /clear, /exit',
        'error_install': 'Install: pip install openvino-genai huggingface-hub',
        'error': 'Error: {}',
        'stats': '📊 {} chars | ⏱️ {:.1f}s | {}',
        'prompt': 'You: ',
        'bot_prefix': '🤖 AI: ',  # Added bot prefix
        'help_title': '🤖 Simple AI Chat | OpenVINO',
        'help_text': '💡 /help - commands | /clear - clear history',
        'lang_name': 'English',
        'context_info': '📊 Context: {} messages (~{} tokens) / {} max tokens',
        'thinking': '🤔 Thinking...',
        'response_time': '⏱️ Response time'
    }
}

def get_text(key, lang='en'):
    """Get localized text by key"""
    return TEXTS.get(lang, TEXTS['en']).get(key, key)

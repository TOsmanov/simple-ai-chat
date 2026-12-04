"""
Internationalization support
"""
import locale
import sys

def get_system_language():
    """Detects the system language"""
    try:
        # locale.getlocale() is the non-deprecated successor of getdefaultlocale()
        lang_code = locale.getlocale()[0]
        if lang_code and lang_code.startswith('ru'):
            return 'ru'
    except Exception:
        pass

    if sys.platform == 'win32':
        try:
            import ctypes
            windll = ctypes.windll.kernel32
            lang_id = windll.GetUserDefaultUILanguage()
            if lang_id == 1049:
                return 'ru'
        except Exception:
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
        'history_saved': '💾 История сохранена: {}',
        'history_loaded': '📂 История загружена (сообщений: {})',
        'history_not_found': '⚠️ Файл истории не найден: {}',
        'context_truncated': '⚠️ Контекст обрезан ({} сообщений -> {} сообщений)',
        'generation_stopped': '⏹️ Генерация остановлена (Ctrl+C), частичный ответ сохранён',
        'nothing_to_retry': '⚠️ Нет сообщений для повторной генерации',
        'system_prompt_current': '🔧 Текущий системный промпт: {}',
        'system_prompt_set': '✅ Системный промпт обновлён',
        'file_loaded': '📎 Файл загружен в контекст: {} (~{} токенов)',
        'file_error': '❌ Не удалось прочитать файл: {}',
        'file_usage': 'Использование: /read <путь к файлу>',
        'export_title': 'Экспорт диалога',
        'export_user': '👤 Вы',
        'export_assistant': '🤖 Ассистент',
        'export_done': '📄 Диалог экспортирован: {}',
        'unknown_command': 'Неизвестная команда: {}. Введите /help для списка команд',
        'help_hint': '💡 /help — список команд, /role — выбор роли',
        'role_list_title': '🎭 Роли (переключить: /role <имя>):',
        'role_set': '✅ Роль изменена: {}',
        'role_unknown': '⚠️ Неизвестная роль: {}. Доступные: {}',
        'role_current': '(текущая)',
        'stats_line': '📊 Сообщений: {} (вы: {}, AI: {}) | Контекст: ~{} из {} токенов',
        'goodbye': 'До свидания!',
        'error_install': 'Установите: pip install openvino-genai huggingface-hub',
        'error': 'Ошибка: {}',
        'stats': '📊 {} символов │ ⏱️ {:.1f}с │ {}',
        'prompt': '❯ ',
        'bot_prefix': '🤖 AI: ',
        'help_title': '🤖 Simple AI Chat │ OpenVINO',
        'tagline': 'Локальный чат с LLM на OpenVINO',
        'panel_title': 'Сессия',
        'lbl_model': 'Модель',
        'lbl_device': 'Устройство',
        'lbl_context': 'Контекст',
        'lbl_role': 'Роль',
        'role_custom': 'своя',
        'tokens_short': 'токенов',
        'cmd_help': 'эта справка',
        'cmd_clear': 'очистить историю диалога',
        'cmd_context': 'информация о контексте',
        'cmd_stats': 'статистика сессии',
        'cmd_retry': 'перегенерировать последний ответ',
        'cmd_system': 'показать/задать системный промпт',
        'cmd_role': 'список ролей / выбрать роль',
        'cmd_read': 'загрузить файл (txt, md, pdf...) в контекст',
        'cmd_save': 'сохранить историю в JSON',
        'cmd_load': 'загрузить историю из JSON',
        'cmd_export': 'экспорт диалога в Markdown',
        'cmd_exit': 'выход',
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
        'history_saved': '💾 History saved: {}',
        'history_loaded': '📂 History loaded ({} messages)',
        'history_not_found': '⚠️ History file not found: {}',
        'context_truncated': '⚠️ Context truncated ({} messages -> {} messages)',
        'generation_stopped': '⏹️ Generation stopped (Ctrl+C), partial response kept',
        'nothing_to_retry': '⚠️ Nothing to retry',
        'system_prompt_current': '🔧 Current system prompt: {}',
        'system_prompt_set': '✅ System prompt updated',
        'file_loaded': '📎 File loaded into context: {} (~{} tokens)',
        'file_error': '❌ Failed to read file: {}',
        'file_usage': 'Usage: /read <file path>',
        'export_title': 'Chat export',
        'export_user': '👤 You',
        'export_assistant': '🤖 Assistant',
        'export_done': '📄 Chat exported: {}',
        'unknown_command': 'Unknown command: {}. Type /help for the command list',
        'help_hint': '💡 /help — commands, /role — pick a role',
        'role_list_title': '🎭 Roles (switch: /role <name>):',
        'role_set': '✅ Role switched: {}',
        'role_unknown': '⚠️ Unknown role: {}. Available: {}',
        'role_current': '(current)',
        'stats_line': '📊 Messages: {} (you: {}, AI: {}) | Context: ~{} of {} tokens',
        'goodbye': 'Goodbye!',
        'error_install': 'Install: pip install openvino-genai huggingface-hub',
        'error': 'Error: {}',
        'stats': '📊 {} chars │ ⏱️ {:.1f}s │ {}',
        'prompt': '❯ ',
        'bot_prefix': '🤖 AI: ',
        'help_title': '🤖 Simple AI Chat │ OpenVINO',
        'tagline': 'Local LLM chat powered by OpenVINO',
        'panel_title': 'Session',
        'lbl_model': 'Model',
        'lbl_device': 'Device',
        'lbl_context': 'Context',
        'lbl_role': 'Role',
        'role_custom': 'custom',
        'tokens_short': 'tokens',
        'cmd_help': 'this help',
        'cmd_clear': 'clear conversation history',
        'cmd_context': 'show context info',
        'cmd_stats': 'session statistics',
        'cmd_retry': 'regenerate the last answer',
        'cmd_system': 'show/set the system prompt',
        'cmd_role': 'list roles / switch role',
        'cmd_read': 'load a file (txt, md, pdf...) into context',
        'cmd_save': 'save history to JSON',
        'cmd_load': 'load history from JSON',
        'cmd_export': 'export conversation to Markdown',
        'cmd_exit': 'quit',
        'lang_name': 'English',
        'context_info': '📊 Context: {} messages (~{} tokens) / {} max tokens',
        'thinking': '🤔 Thinking...',
        'response_time': '⏱️ Response time'
    }
}

def get_text(key, lang='en'):
    """Get localized text by key"""
    return TEXTS.get(lang, TEXTS['en']).get(key, key)

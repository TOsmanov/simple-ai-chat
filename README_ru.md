# Простой AI Чат с OpenVINO

Легковесное кроссплатформенное AI-приложение для чата на базе OpenVINO и локальных LLM.
Поддерживает ускорение на NPU, автоматическую загрузку моделей и чистый терминальный интерфейс.

В проекте используется:
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![OpenVINO](https://img.shields.io/badge/OpenVINO-2024-green.svg)](https://github.com/openvinotoolkit/openvino)

## Возможности

- **Локальный запуск LLM** - Работает с моделями локально через OpenVINO;
- **Аппаратное ускорение** - Поддержка NPU, GPU или CPU (настраивается, с автоматическим откатом на резервное устройство);
- **Мультиязычность** - Автоматическое определение языка системы (Русский/Английский);
- **История разговоров** - Автосохранение истории при выходе, команды `/save` и `/load`;
- **Потоковая генерация** - Вывод ответа в реальном времени с фильтрацией рассуждений (`<think>`);
- **Стильный терминальный интерфейс** - Градиентный баннер, панель сессии, спиннер «думаю…» и статус-бар (роль, модель, устройство, контекст);
- **Файлы в контексте** - Загрузка текстовых файлов и PDF в диалог командой `/read`;
- **Роли-пресеты** - Переключение между встроенными ролями (корректор, переводчик, пересказ...) командой `/role`, свои роли — в конфиге;
- **Экспорт** - Сохранение диалога в Markdown командой `/export`;
- **Настраиваемость** - Температура, Top-P, размер контекста и другое;
- **Управление контекстом** - Автоматическое обрезание при превышении лимита.

## Требования

- Python 3.8+
- OpenVINO GenAI
- Hugging Face Hub
- prompt-toolkit
- PyYAML

## Установка

1. Клонируйте репозиторий:

```bash
git clone https://github.com/TOsmanov/simple-ai-chat.git
cd simple-ai-chat
pip install -r app/requirements.txt

# Отредактируйте app/config.yml
python app/main.py
```

## Конфигурация

Файл конфигурации — `app/config.yml` (создаётся автоматически с настройками по умолчанию при первом запуске):

```yaml
language: ru  # ru или en

model:
  id: OpenVINO/Phi-3-mini-4k-instruct-int4-ov
  path: ../models/phi3-mini-ov

gen:
  max_new_tokens: 1024
  temperature: 0.2
  top_p: 0.9
  do_sample: true

context:
  max_tokens: 8192

device:
  primary: GPU  # NPU, CPU, GPU
  backup: CPU

system_prompt:
  ru: "Ты полезный ассистент. Отвечай кратко и по существу."
  en: "You are a helpful assistant. Answer briefly and to the point."

# Опционально: свои роли для команды /role (дополняют или заменяют встроенные)
presets:
  pirate: "Арр, отвечай как пират!"
  poet: {ru: "Ты поэт, отвечай стихами.", en: "You are a poet, answer in verse."}

storage:
  cache: ./cache
  models: ./models
  history: ./history.json
```

## Использование

### Windows

Просто запустите `run.bat` или:
```bash
python app/main.py
```

### Linux/macOS

```bash
python app/main.py
```

## Сборка в один исполняемый файл

Соберите автономный `simple_ai_chat.exe` с помощью PyInstaller — для запуска не потребуется установленный Python:

```bash
# Windows: просто запустите
build.bat

# Любая ОС:
pip install pyinstaller
pyinstaller app/simple_ai_chat.spec --distpath dist --workpath build --noconfirm
```

Результат — `dist/simple_ai_chat.exe` (несколько сотен МБ — внутрь упакован весь OpenVINO runtime; первый запуск занимает несколько секунд из-за распаковки). При первом запуске `config.yml` создаётся **рядом с exe**; относительный `model.path` в нём отсчитывается от папки запуска, поэтому лучше указывать абсолютные пути.

### Команды в чате

- `/help` - Показать доступные команды;
- `/clear` - Очистить историю диалога;
- `/context` - Показать текущий размер контекста;
- `/stats` - Статистика сессии;
- `/retry` - Перегенерировать последний ответ;
- `/system [текст]` - Показать или задать системный промпт;
- `/role [имя]` - Список ролей или выбор роли (корректор, переводчик, пересказ, программист, ...);
- `/read <файл>` - Загрузить файл (txt, md, pdf, ...) в контекст;
- `/save [файл]` - Сохранить историю в JSON (автосохранение при выходе);
- `/load [файл]` - Загрузить историю из JSON;
- `/export [файл]` - Экспорт диалога в Markdown;
- `/exit` - Выйти из приложения.

Нажмите `Ctrl+C` во время генерации, чтобы остановить её и сохранить частичный ответ.

## Как это работает

1. **Загрузка модели**: Автоматически скачивает указанную модель с Hugging Face Hub.
2. **Выбор устройства**: Пытается использовать основное устройство (NPU/GPU) с запасным вариантом на CPU.
3. **Управление контекстом**: Поддерживает контекст диалога до лимита `max_tokens`.
4. **Оценка токенов**: Использует оценку на основе символов (1 токен ≈ 4 символа).
5. **Стриминг генерации**: Вывод в реальном времени по мере генерации токенов.

## Формат моделей

Приложение ожидает модели в формате OpenVINO IR (`.xml` + `.bin`), оптимизированные для GenAI. Поддерживаемые архитектуры:
- Phi-3 Mini
- Qwen2.5/3
- Другие LLM, конвертированные в OpenVINO

## Решение проблем

### NPU не работает
- Убедитесь, что установлен плагин OpenVINO NPU.
- Проверьте доступность устройств: `python -c "import openvino as ov; print(ov.Core().available_devices)"`.
- Установите `device.primary: CPU` в конфиге.

### Ошибка загрузки модели

- Проверьте интернет-соединение.
- Убедитесь в наличии токена Hugging Face при необходимости.
- Скачайте модель вручную в указанный путь.

### Не хватает памяти

- Уменьшите `context.max_tokens`.
- Понизьте `gen.max_new_tokens`.
- Используйте меньшую квантизацию (int4 вместо int8).

## Лицензия

MIT License

## Благодарности

- [OpenVINO](https://github.com/openvinotoolkit/openvino)
- [Hugging Face](https://huggingface.co/)
- [prompt-toolkit](https://github.com/prompt-toolkit/python-prompt-toolkit)

# Простой AI Чат с OpenVINO

Легковесное кроссплатформенное AI-приложение для чата на базе OpenVINO и локальных LLM.
Поддерживает ускорение на NPU, автоматическую загрузку моделей и чистый терминальный интерфейс.

В проекте используется:
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![OpenVINO](https://img.shields.io/badge/OpenVINO-2024-green.svg)](https://github.com/openvinotoolkit/openvino)

## Возможности

- **Локальный запуск LLM** - Работает с моделями локально через OpenVINO;
- **Аппаратное ускорение** - Поддержка NPU, GPU или CPU (настраивается);
- **Мультиязычность** - Автоматическое определение языка системы (Русский/Английский);
- **История разговоров** - Сохранение истории в файл;
- **Потоковая генерация** - Вывод ответа в реальном времени;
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
pip install -r requirements.txt

# Отредактируйте config.yml 
python simple_ai_chat.py
```

## Конфигурация

Создайте файл `config.yml` в корневой директории (создаётся автоматически при первом запуске):

```yaml
language: ru  # ru или en

model:
  id: phi-3-mini-4k-instruct-int4-cw-ov
  path: ../models/phi-3-mini-4k-instruct-int4-cw-ov

gen:
  max_tokens: 8192
  max_new_tokens: 2048
  temp: 0.2
  top_p: 0.9

context:
  max_tokens: 8192

device:
  primary: NPU  # NPU, CPU, GPU
  cpu_fallback: true
  npu_turbo: true

system: "Ты полезный ассистент. Отвечай кратко и по существу."

storage:
  cache: ./cache
  history: ./history.json
```

## Использование

### Windows

Просто запустите `run.bat` или:
```bash
python simple_ai_chat.py
```

### Linux/macOS

```bash
python simple_ai_chat.py
```

### Команды в чате

- `/clear` - Очистить историю диалога;
- `/context` - Показать текущий размер контекста;
- `/help` - Показать доступные команды;
- `/exit` - Выйти из приложения.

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

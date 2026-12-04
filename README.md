# Simple AI Chat with OpenVINO

A lightweight, cross-platform AI chat application powered by OpenVINO and local LLMs.
Features NPU acceleration, automatic model downloading, and a clean terminal interface.

[![Tests](https://github.com/TOsmanov/simple-ai-chat/actions/workflows/tests.yml/badge.svg)](https://github.com/TOsmanov/simple-ai-chat/actions/workflows/tests.yml)
[![Release](https://img.shields.io/github/v/release/TOsmanov/simple-ai-chat)](https://github.com/TOsmanov/simple-ai-chat/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![OpenVINO](https://img.shields.io/badge/OpenVINO-2024-green.svg)](https://github.com/openvinotoolkit/openvino)

## Quick Start

**Option A — prebuilt executable (no Python required)**

1. Download `simple_ai_chat-windows-x86_64.exe` (or Linux/macOS binary) from [Releases](https://github.com/TOsmanov/simple-ai-chat/releases).
2. Run it — `config.yml` is created next to the executable with defaults.
3. The first run downloads the model (several GB), then just chat.

**Option B — from source**

```bash
git clone https://github.com/TOsmanov/simple-ai-chat.git
cd simple-ai-chat
pip install -r app/requirements.txt
python app/main.py        # Windows: run.bat
```

On first run `app/config.yml` is created automatically — edit it to change the model, device (NPU/GPU/CPU) or language. In the chat, type `/help` for commands and `/role` to switch assistant roles.

## Features

- **Local LLM Inference** - Runs models locally using OpenVINO
- **Hardware Acceleration** - NPU, GPU, or CPU support (configurable with automatic fallback)
- **Multilingual** - Automatic system language detection (Russian/English)
- **Persistent History** - Auto-saves conversation history to file, `/save` and `/load` commands
- **Streaming Output** - Real-time response generation with reasoning (`<think>`) filtering
- **Stylish Terminal UI** - Gradient banner, session panel, "thinking" spinner, and a live status toolbar (role, model, device, context usage)
- **File Context** - Load text files and PDF documents into the conversation with `/read`
- **Role Presets** - Switch between built-in roles (proofreader, translator, summarizer...) with `/role`, or define your own in the config
- **Export** - Save the conversation to Markdown with `/export`
- **Configurable** - Temperature, Top-P, context size, and more
- **Context Management** - Automatic truncation when context limit exceeded

## Requirements

- Python 3.10+
- OpenVINO GenAI
- Hugging Face Hub
- prompt-toolkit
- PyYAML
- pypdf (for the `/read` command with PDF files)

## Configuration

The configuration file is `app/config.yml` (auto-generated with defaults on first run):

```yaml
language: ru  # ru or en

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

# Optional: custom roles for the /role command (extend or override built-ins)
presets:
  pirate: "Arr, answer like a pirate!"
  poet: {ru: "Ты поэт, отвечай стихами.", en: "You are a poet, answer in verse."}

storage:
  cache: ./cache
  models: ./models
  history: ./history.json
```

## Usage

### Windows
Simply run `run.bat` or:
```bash
python app/main.py
```

### Linux/macOS
```bash
python app/main.py
```

## Building a Single Executable

Build a standalone `simple_ai_chat.exe` with PyInstaller — no Python installation needed to run it:

```bash
# Windows: just run
build.bat

# Any OS:
pip install pyinstaller
pyinstaller app/simple_ai_chat.spec --distpath dist --workpath build --noconfirm
```

The result is `dist/simple_ai_chat.exe` (a few hundred MB — the whole OpenVINO runtime is bundled; first start takes a few seconds while it unpacks). On first run `config.yml` is created **next to the exe**; relative `model.path` in it resolves against the directory you launch the exe from, so prefer absolute paths there.

### In-app Commands
- `/help` - Display available commands
- `/clear` - Clear conversation history
- `/context` - Show current context size
- `/stats` - Show session statistics
- `/retry` - Regenerate the last answer
- `/system [text]` - Show or set the system prompt
- `/role [name]` - List role presets or switch to one (proofreader, translator, summarizer, coder, ...)
- `/read <file>` - Load a file (txt, md, pdf, ...) into the context
- `/save [file]` - Save history to JSON (auto-saved on exit)
- `/load [file]` - Load history from JSON
- `/export [file]` - Export conversation to Markdown
- `/exit` - Exit the application

Press `Ctrl+C` during generation to stop it and keep the partial answer.

## How It Works

1. **Model Loading**: Automatically downloads the specified model from Hugging Face Hub
2. **Device Selection**: Tries primary device (NPU/GPU) with CPU fallback
3. **Context Management**: Maintains conversation context up to `max_tokens` limit
4. **Token Approximation**: Uses character-based token estimation (1 token ≈ 4 chars)
5. **Streaming Generation**: Real-time output as tokens are generated

## Model Format

The application expects models in OpenVINO IR format (`.xml` + `.bin`) optimized for GenAI. Supported model architectures:
- Phi-3 Mini
- Qwen2.5/3
- Other OpenVINO-converted LLMs

## Troubleshooting

### NPU not working
- Ensure OpenVINO NPU plugin is installed
- Check device availability: `python -c "import openvino as ov; print(ov.Core().available_devices)"`
- Set `device.primary: CPU` in config

### Model download fails
- Check internet connection
- Verify Hugging Face token if required
- Manually download model to specified path

### Out of memory
- Reduce `context.max_tokens`
- Lower `gen.max_new_tokens`
- Use smaller quantization (int4 instead of int8)

## License

MIT License

## Credits

- [OpenVINO](https://github.com/openvinotoolkit/openvino)
- [Hugging Face](https://huggingface.co/)
- [prompt-toolkit](https://github.com/prompt-toolkit/python-prompt-toolkit)

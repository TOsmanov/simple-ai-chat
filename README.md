# Simple AI Chat with OpenVINO

A lightweight, cross-platform AI chat application powered by OpenVINO and local LLMs.
Features NPU acceleration, automatic model downloading, and a clean terminal interface.

This software uses:
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![OpenVINO](https://img.shields.io/badge/OpenVINO-2024-green.svg)](https://github.com/openvinotoolkit/openvino)

## Features

- **Local LLM Inference** - Runs models locally using OpenVINO
- **Hardware Acceleration** - NPU, GPU, or CPU support (configurable)
- **Multilingual** - Automatic system language detection (Russian/English)
- **Persistent History** - Saves conversation history to file
- **Streaming Output** - Real-time response generation
- **Configurable** - Temperature, Top-P, context size, and more
- **Context Management** - Automatic truncation when context limit exceeded

## Requirements

- Python 3.8+
- OpenVINO GenAI
- Hugging Face Hub
- prompt-toolkit
- PyYAML

## Instalation

### From GitHub

```bash
git clone https://github.com/TOsmanov/simple-ai-chat.git
cd simple-ai-chat
pip install -r requirements.txt

# Edit config.yml with your settings
python simple_ai_chat.py
```

## Configuration

Create a `config.yml` file in the root directory (auto-generated on first run):

```yaml
language: ru  # ru or en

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

system: "You're a useful assistant. Answer briefly and to the point."

storage:
  cache: ./cache
  history: ./history.json
```

## Usage

### Windows
Simply run `run.bat` or:
```bash
python simple_ai_chat.py
```

### Linux/macOS
```bash
python simple_ai_chat.py
```

### In-app Commands
- `/clear` - Clear conversation history
- `/context` - Show current context size
- `/help` - Display available commands
- `/exit` - Exit the application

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

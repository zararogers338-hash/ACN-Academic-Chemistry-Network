# Installation / 安装说明

## Requirements / 环境要求

- Python 3.10 - 3.12 recommended
- Windows, Linux, or macOS
- Browser for local Gradio UI

## Setup / 安装

```bash
git clone https://github.com/zararogers338-hash/ACN-Academic-Chemistry-Network.git
cd ACN-Academic-Chemistry-Network
python -m venv .venv
```

Windows:

```bat
.venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

Linux/macOS:

```bash
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

## Optional AI / 可选 AI

For Ollama:

```bash
ollama pull llama3.1
python run.py
```

For OpenAI-compatible APIs, create `.env` or `acn_config.json` from the examples.

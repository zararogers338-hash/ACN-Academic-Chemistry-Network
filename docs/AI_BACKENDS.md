# AI Backends / AI 后端

ACN supports optional AI explanation through local and API-based backends.

ACN 支持通过本地或 API 后端进行可选 AI 解释。

## Ollama

Run Ollama locally, pull a model, then start ACN.

```bash
ollama pull llama3.1
python run.py
```

## OpenAI-compatible API / APL

Set environment variables:

```bash
APL_BASE_URL=https://api.openai.com/v1
APL_API_KEY=your_api_key
APL_MODEL=gpt-4o-mini
```

Or create `acn_config.json` using `acn_config.example.json`.

## Privacy / 隐私

If you use a remote API, uploaded text or extracted content may be sent to that provider. Use local models for sensitive or private materials.

如果使用远程 API，上传文本或抽取内容可能会发送给服务提供方。敏感或私有材料建议使用本地模型。

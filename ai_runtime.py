"""
ACN v7.1 - AI Runtime Adapter (ai_runtime.py)
统一 AI 调用适配层：
- 保留原有 Ollama 路径完全不变
- 新增 OpenAI-compatible API (APL) 后端
- 自动降级：APL 不可用 → Ollama；两者皆不可用 → 清晰提示
- 不修改 global_ai.py / ollama_client.py 的任何实现
"""

import os
import json
import time
import logging
from typing import Dict, Optional, List
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

# ============================================================
# APL 配置
# ============================================================

@dataclass
class APLConfig:
    """OpenAI-compatible API 配置"""
    base_url: str = ""
    api_key: str = ""
    model: str = ""
    timeout: int = 120
    retries: int = 2
    stream: bool = False

    def is_configured(self) -> bool:
        return bool(self.base_url and self.api_key and self.model)

    @classmethod
    def from_env(cls) -> 'APLConfig':
        """从环境变量加载"""
        return cls(
            base_url=os.environ.get("APL_BASE_URL", ""),
            api_key=os.environ.get("APL_API_KEY", ""),
            model=os.environ.get("APL_MODEL", ""),
            timeout=int(os.environ.get("APL_TIMEOUT", "120")),
            retries=int(os.environ.get("APL_RETRIES", "2")),
            stream=os.environ.get("APL_STREAM", "").lower() == "true",
        )

    @classmethod
    def from_file(cls, path: str = "acn_config.json") -> 'APLConfig':
        """从配置文件加载"""
        try:
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                apl = data.get("apl", {})
                return cls(
                    base_url=apl.get("base_url", ""),
                    api_key=apl.get("api_key", ""),
                    model=apl.get("model", ""),
                    timeout=apl.get("timeout", 120),
                    retries=apl.get("retries", 2),
                    stream=apl.get("stream", False),
                )
        except Exception as e:
            logger.warning(f"APL config load failed: {e}")
        return cls()

    def save_to_file(self, path: str = "acn_config.json"):
        """保存到配置文件"""
        data = {}
        try:
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
        except Exception:
            pass
        data["apl"] = {
            "base_url": self.base_url,
            "api_key": self.api_key,
            "model": self.model,
            "timeout": self.timeout,
            "retries": self.retries,
            "stream": self.stream,
        }
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)


# ============================================================
# APL Client (OpenAI-compatible)
# ============================================================

class APLClient:
    """OpenAI-compatible API 客户端（不依赖 openai 库，用 requests）"""

    def __init__(self, config: APLConfig = None):
        self.config = config or APLConfig()
        self._available = None

    def update_config(self, base_url: str = "", api_key: str = "", model: str = ""):
        if base_url:
            self.config.base_url = base_url.rstrip("/")
        if api_key:
            self.config.api_key = api_key
        if model:
            self.config.model = model
        self._available = None  # 重置检测

    def is_available(self) -> bool:
        if not self.config.is_configured():
            return False
        if self._available is not None:
            return self._available
        try:
            import urllib.request
            url = f"{self.config.base_url}/models"
            req = urllib.request.Request(url, headers={
                "Authorization": f"Bearer {self.config.api_key}",
            })
            req.method = "GET"
            with urllib.request.urlopen(req, timeout=10) as resp:
                self._available = resp.status == 200
        except Exception:
            # 某些 API 不支持 /models，尝试简单调用
            self._available = self.config.is_configured()
        return self._available

    def generate(self, prompt: str, model: str = "",
                 temperature: float = 0.4, max_tokens: int = 2000) -> Dict:
        """调用 OpenAI-compatible chat/completions"""
        if not self.config.is_configured():
            return {"success": False, "error": "APL not configured"}

        use_model = model or self.config.model
        url = f"{self.config.base_url}/chat/completions"
        payload = json.dumps({
            "model": use_model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }).encode("utf-8")

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config.api_key}",
        }

        last_error = ""
        for attempt in range(max(1, self.config.retries)):
            try:
                import urllib.request
                req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
                with urllib.request.urlopen(req, timeout=self.config.timeout) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                    return {"success": True, "response": content, "model": use_model}
            except Exception as e:
                last_error = str(e)
                logger.warning(f"APL call attempt {attempt+1} failed: {e}")
                if attempt < self.config.retries - 1:
                    time.sleep(1)

        return {"success": False, "error": f"APL failed after {self.config.retries} retries: {last_error}"}


# ============================================================
# 统一 AI Runtime
# ============================================================

class AIRuntime:
    """
    统一 AI 调用运行时。
    优先级：APL > Ollama
    降级逻辑：APL 不可用时自动降级到 Ollama，两者皆不可用时返回错误。
    不修改 Ollama 原有实现。
    """

    def __init__(self, ollama_client=None):
        self._ollama = ollama_client
        self._apl = APLClient()
        self._preferred = "auto"  # auto / apl / ollama

        # 尝试从文件/环境变量加载 APL 配置
        env_config = APLConfig.from_env()
        if env_config.is_configured():
            self._apl = APLClient(env_config)
        else:
            file_config = APLConfig.from_file()
            if file_config.is_configured():
                self._apl = APLClient(file_config)

    @property
    def apl_client(self) -> APLClient:
        return self._apl

    @property
    def ollama_client(self):
        return self._ollama

    def set_preferred(self, backend: str):
        """设置首选后端: auto / apl / ollama"""
        if backend in ("auto", "apl", "ollama"):
            self._preferred = backend

    def configure_apl(self, base_url: str, api_key: str, model: str) -> str:
        """配置 APL 并保存"""
        self._apl.update_config(base_url, api_key, model)
        try:
            self._apl.config.save_to_file()
        except Exception as e:
            logger.warning(f"Save APL config failed: {e}")
        if self._apl.is_available():
            return "✅ APL configured & available"
        return "⚠️ APL configured but connection not verified"

    def get_status(self) -> Dict:
        """获取所有后端状态"""
        ollama_ok = False
        ollama_models = []
        try:
            if self._ollama and self._ollama.is_available():
                ollama_ok = True
                ollama_models = [m.name for m in self._ollama.list_models()]
        except Exception:
            pass

        apl_ok = self._apl.is_available() if self._apl.config.is_configured() else False

        return {
            "ollama_available": ollama_ok,
            "ollama_models": ollama_models,
            "apl_configured": self._apl.config.is_configured(),
            "apl_available": apl_ok,
            "apl_model": self._apl.config.model,
            "preferred": self._preferred,
        }

    def get_all_models(self) -> List[str]:
        """获取所有可用模型名列表"""
        models = []
        # APL model
        if self._apl.config.is_configured():
            models.append(f"[APL] {self._apl.config.model}")
        # Ollama models
        try:
            if self._ollama and self._ollama.is_available():
                for m in self._ollama.list_models():
                    models.append(m.name)
        except Exception:
            pass
        return models

    def generate(self, prompt: str, model: str = "",
                 temperature: float = 0.4, max_tokens: int = 2000) -> Dict:
        """
        统一生成接口。
        根据 model 前缀或 preferred 选择后端。
        """
        # 如果 model 以 [APL] 开头，强制走 APL
        if model.startswith("[APL]"):
            apl_model = model.replace("[APL] ", "").replace("[APL]", "").strip()
            result = self._apl.generate(prompt, model=apl_model,
                                        temperature=temperature, max_tokens=max_tokens)
            if result.get("success"):
                return result
            # APL 失败，降级到 Ollama
            logger.warning("APL failed, falling back to Ollama")
            return self._call_ollama(prompt, "", temperature, max_tokens)

        # auto / ollama 模式
        if self._preferred == "apl" and self._apl.config.is_configured():
            result = self._apl.generate(prompt, temperature=temperature, max_tokens=max_tokens)
            if result.get("success"):
                return result
            logger.warning("APL preferred but failed, falling back to Ollama")

        return self._call_ollama(prompt, model, temperature, max_tokens)

    def _call_ollama(self, prompt, model, temperature, max_tokens) -> Dict:
        """调用原有 Ollama（不修改其逻辑）"""
        if not self._ollama:
            return {"success": False, "error": "No AI backend available (Ollama not loaded, APL not configured)"}
        try:
            if not model:
                models = self._ollama.list_models()
                model = models[0].name if models else ""
            if not model:
                return {"success": False, "error": "No model available"}
            return self._ollama.generate(
                model=model, prompt=prompt,
                options={"temperature": temperature, "num_predict": max_tokens}
            )
        except Exception as e:
            return {"success": False, "error": str(e)}

"""
ACN v3.1 - Ollama Integration
Ollama 本地模型集成：自动发现模型 + 流式响应
修复：错误恢复、超时处理、连接重试
"""

import json
import logging
import time
from typing import List, Dict, Optional, Iterator
from dataclasses import dataclass

import httpx

logger = logging.getLogger(__name__)


@dataclass
class OllamaModel:
    """Ollama模型信息"""
    name: str
    modified_at: str = ""
    size: int = 0
    digest: str = ""
    details: Dict = None
    
    def __post_init__(self):
        if self.details is None:
            self.details = {}
    
    @property
    def display_name(self) -> str:
        return f"{self.name} ({self._format_size(self.size)})"
    
    def _format_size(self, size_bytes: int) -> str:
        if size_bytes == 0:
            return "未知"
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f}{unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f}TB"


class OllamaClient:
    """Ollama客户端（带重试和错误恢复）"""
    
    DEFAULT_HOST = "http://localhost:11434"
    MAX_RETRIES = 3
    RETRY_DELAY = 1
    
    def __init__(self, host: str = None, timeout: int = 300, connect_timeout: int = 10):
        self.host = host or self.DEFAULT_HOST
        self.timeout = timeout
        self.connect_timeout = connect_timeout
        self._client = None
        self._available = None
        self._available_check_time = 0
    
    @property
    def client(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(
                timeout=httpx.Timeout(
                    connect=self.connect_timeout,
                    read=self.timeout,
                    write=self.timeout,
                    pool=self.timeout
                )
            )
        return self._client
    
    def _reset_client(self):
        if self._client is not None:
            try:
                self._client.close()
            except:
                pass
            self._client = None
    
    def is_available(self, force_check: bool = False) -> bool:
        current_time = time.time()
        if not force_check and self._available is not None:
            if current_time - self._available_check_time < 5:
                return self._available
        
        self._available_check_time = current_time
        
        for attempt in range(self.MAX_RETRIES):
            try:
                response = self.client.get(f"{self.host}/api/tags", timeout=self.connect_timeout)
                self._available = response.status_code == 200
                return self._available
            except httpx.ConnectError:
                logger.debug(f"Ollama连接失败，尝试 {attempt + 1}/{self.MAX_RETRIES}")
                if attempt < self.MAX_RETRIES - 1:
                    time.sleep(self.RETRY_DELAY)
                    self._reset_client()
            except Exception as e:
                logger.warning(f"Ollama服务检查失败: {str(e)}")
                break
        
        self._available = False
        return False
    
    def list_models(self) -> List[OllamaModel]:
        if not self.is_available():
            return []
        
        try:
            response = self.client.get(f"{self.host}/api/tags")
            response.raise_for_status()
            data = response.json()
            models = []
            for model_data in data.get("models", []):
                models.append(OllamaModel(
                    name=model_data.get("name", ""),
                    modified_at=model_data.get("modified_at", ""),
                    size=model_data.get("size", 0),
                    digest=model_data.get("digest", ""),
                    details=model_data.get("details", {})
                ))
            logger.info(f"发现 {len(models)} 个Ollama模型")
            return models
        except Exception as e:
            logger.error(f"获取模型列表失败: {str(e)}")
            return []
    
    def generate(self, model: str, prompt: str, system: str = None, stream: bool = False, options: Dict = None) -> Dict:
        if not self.is_available():
            return {"success": False, "error": "Ollama服务不可用", "response": ""}
        
        try:
            payload = {"model": model, "prompt": prompt, "stream": stream}
            if system:
                payload["system"] = system
            if options:
                payload["options"] = options
            
            logger.info(f"调用Ollama模型: {model}")
            
            if stream:
                return self._generate_stream(payload)
            else:
                return self._generate_non_stream(payload)
        except httpx.TimeoutException:
            return {"success": False, "error": "请求超时，请稍后重试", "response": ""}
        except httpx.ConnectError:
            self._reset_client()
            return {"success": False, "error": "无法连接Ollama服务", "response": ""}
        except Exception as e:
            logger.error(f"Ollama生成失败: {str(e)}")
            return {"success": False, "error": str(e), "response": ""}
    
    def _generate_non_stream(self, payload: Dict) -> Dict:
        response = self.client.post(f"{self.host}/api/generate", json=payload)
        response.raise_for_status()
        data = response.json()
        return {
            "success": True,
            "response": data.get("response", ""),
            "model": payload["model"],
            "total_duration": data.get("total_duration", 0),
            "eval_count": data.get("eval_count", 0)
        }
    
    def _generate_stream(self, payload: Dict) -> Iterator[str]:
        with self.client.stream("POST", f"{self.host}/api/generate", json=payload) as response:
            response.raise_for_status()
            for line in response.iter_lines():
                if line:
                    try:
                        data = json.loads(line)
                        if "response" in data:
                            yield data["response"]
                    except json.JSONDecodeError:
                        continue
    
    def chat(self, model: str, messages: List[Dict[str, str]], stream: bool = False, options: Dict = None) -> Dict:
        if not self.is_available():
            return {"success": False, "error": "Ollama服务不可用", "response": ""}
        
        try:
            payload = {"model": model, "messages": messages, "stream": stream}
            if options:
                payload["options"] = options
            
            response = self.client.post(f"{self.host}/api/chat", json=payload)
            response.raise_for_status()
            data = response.json()
            return {
                "success": True,
                "response": data.get("message", {}).get("content", ""),
                "model": model
            }
        except Exception as e:
            logger.error(f"Ollama聊天失败: {str(e)}")
            return {"success": False, "error": str(e), "response": ""}
    
    def __del__(self):
        try:
            if self._client:
                self._client.close()
        except:
            pass


class OllamaAnalyzer:
    """使用Ollama进行文本分析"""
    
    def __init__(self, client: OllamaClient = None):
        self.client = client or OllamaClient()
    
    def analyze_concepts(self, text: str, model: str = "llama3.2", language: str = "zh") -> Dict:
        if language == "zh":
            prompt = f"""请分析以下化学文本，提取关键概念、官能团和化学反应：

文本：
{text[:2000]}

请以JSON格式返回：
{{
    "concepts": ["概念1", "概念2", ...],
    "functional_groups": ["官能团1", "官能团2", ...],
    "reactions": ["反应1", "反应2", ...],
    "summary": "简短摘要"
}}
"""
        else:
            prompt = f"""Analyze the following chemistry text and extract key concepts, functional groups, and reactions:

Text:
{text[:2000]}

Return in JSON format:
{{
    "concepts": ["concept1", "concept2", ...],
    "functional_groups": ["group1", "group2", ...],
    "reactions": ["reaction1", "reaction2", ...],
    "summary": "brief summary"
}}
"""
        
        result = self.client.generate(
            model=model,
            prompt=prompt,
            options={"temperature": 0.3, "num_predict": 1000}
        )
        
        if not result.get("success"):
            return {"error": result.get("error", "分析失败")}
        
        response_text = result.get("response", "")
        try:
            json_start = response_text.find('{')
            json_end = response_text.rfind('}') + 1
            if json_start >= 0 and json_end > json_start:
                json_text = response_text[json_start:json_end]
                parsed = json.loads(json_text)
                parsed["parsed"] = True
                return parsed
        except:
            pass
        
        return {"raw_response": response_text, "parsed": False}
    
    def summarize(self, text: str, model: str = "llama3.2", max_length: int = 200, language: str = "zh") -> str:
        if language == "zh":
            prompt = f"请用{max_length}字以内简要概括以下文本的核心内容：\n\n{text[:3000]}"
        else:
            prompt = f"Summarize the following text in under {max_length} words:\n\n{text[:3000]}"
        
        result = self.client.generate(
            model=model,
            prompt=prompt,
            options={"temperature": 0.5, "num_predict": max_length * 2}
        )
        
        if result.get("success"):
            return result.get("response", "")
        else:
            return f"摘要生成失败: {result.get('error', '未知错误')}"


if __name__ == "__main__":
    client = OllamaClient()
    
    if client.is_available():
        print("✓ Ollama服务可用")
        models = client.list_models()
        print(f"\n发现 {len(models)} 个模型:")
        for model in models:
            print(f"  - {model.display_name}")
    else:
        print("✗ Ollama服务不可用")
        print("请确保Ollama已安装并运行: ollama serve")

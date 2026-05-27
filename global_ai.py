"""
ACN v6.0 - Global AI System
统一全局AI调用体系：缓存、熔断、上下文采集、提示词模板
所有AI按钮调用同一入口，传不同context和prompt模板
"""

import json
import time
import hashlib
import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime
from collections import OrderedDict

from i18n import t, get_lang, bilingual

logger = logging.getLogger(__name__)

# ============================================================
# AI 缓存
# ============================================================

class AICache:
    """AI调用缓存（LRU）"""
    def __init__(self, max_size: int = 200):
        self._cache: OrderedDict[str, Dict] = OrderedDict()
        self._max_size = max_size
        self.hits = 0
        self.misses = 0

    def _make_key(self, prompt: str, model: str, context_hash: str) -> str:
        raw = f"{model}|{prompt[:500]}|{context_hash}"
        return hashlib.md5(raw.encode()).hexdigest()

    def get(self, prompt: str, model: str, context_hash: str = "") -> Optional[Dict]:
        key = self._make_key(prompt, model, context_hash)
        if key in self._cache:
            self.hits += 1
            self._cache.move_to_end(key)
            return self._cache[key]
        self.misses += 1
        return None

    def put(self, prompt: str, model: str, result: Dict, context_hash: str = ""):
        key = self._make_key(prompt, model, context_hash)
        self._cache[key] = result
        self._cache.move_to_end(key)
        if len(self._cache) > self._max_size:
            self._cache.popitem(last=False)

    def clear(self):
        self._cache.clear()
        self.hits = 0
        self.misses = 0


# ============================================================
# AI 上下文采集器
# ============================================================

@dataclass
class AIContext:
    """AI调用上下文"""
    page: str = ""                      # 当前页面
    action: str = "analyze"             # analyze/explain/suggest/debug
    selected_node: str = ""             # 当前选中节点
    selected_subgraph: List[str] = field(default_factory=list)
    current_metrics: Dict = field(default_factory=dict)
    processing_stage: str = ""          # parse/extract/build/analyze/visualize
    recent_error: str = ""              # 最近报错
    user_config: Dict = field(default_factory=dict)
    language: str = "zh"
    extra: Dict = field(default_factory=dict)  # 任意附加数据

    def to_json(self) -> str:
        return json.dumps({
            "page": self.page,
            "action": self.action,
            "selected_node": self.selected_node,
            "selected_subgraph": self.selected_subgraph[:10],
            "current_metrics": self.current_metrics,
            "processing_stage": self.processing_stage,
            "recent_error": self.recent_error[:500] if self.recent_error else "",
            "language": self.language,
            "extra": {k: str(v)[:200] for k, v in list(self.extra.items())[:10]},
        }, ensure_ascii=False, indent=2)

    def hash(self) -> str:
        return hashlib.md5(self.to_json().encode()).hexdigest()[:12]


# ============================================================
# 提示词模板库
# ============================================================

PROMPT_TEMPLATES: Dict[str, Dict[str, str]] = {
    # === 文件处理 ===
    "file_analyze": {
        "zh": """请分析以下文件内容：
1. 文件类型与学科领域
2. 识别到的关键词、化学实体、研究主题
3. 可能的问题（编码、格式、缺页、语言混杂）
4. 处理建议（清洗、分段、去噪、OCR建议）
5. 推荐的概念抽取策略（严格/平衡/激进）

文件元数据：{metadata}
内容前2000字：
{content}""",
        "en": """Analyze the following file content:
1. File type & academic domain
2. Identified keywords, chemical entities, research topics
3. Potential issues (encoding, format, missing pages, mixed languages)
4. Processing suggestions (cleaning, segmentation, denoising, OCR)
5. Recommended extraction strategy (strict/balanced/aggressive)

File metadata: {metadata}
First 2000 chars:
{content}"""
    },

    # === 概念提取 ===
    "concept_explain": {
        "zh": "请解释以下提取的学术概念及其在学科中的角色与关联：\n概念列表：{concepts}\n原文摘要：{summary}",
        "en": "Explain the following extracted academic concepts and their roles:\nConcepts: {concepts}\nText summary: {summary}"
    },

    # === 网络构建 ===
    "network_analyze": {
        "zh": """请分析以下学术概念网络：
网络指标：{metrics}
Top节点：{top_nodes}
请回答：
1. 为什么这些概念会连接？
2. 哪些连接可能是噪声？
3. 建议的阈值与过滤策略
4. 网络结构说明了什么研究趋势？""",
        "en": """Analyze this academic concept network:
Metrics: {metrics}
Top nodes: {top_nodes}
Answer:
1. Why are these concepts connected?
2. Which connections might be noise?
3. Suggested thresholds & filtering
4. What research trends does the structure reveal?"""
    },

    # === 量子化学分析（通用） ===
    "quantum_explain": {
        "zh": """请用中文解读以下量子化学分析模型的结果。
模型名称：{model_name}
分析数据：{data}
请说明：
1. 这个结果表达了什么？
2. 不确定性与易失效条件
3. 下一步实验/验证建议""",
        "en": """Interpret the following quantum chemistry analysis result.
Model: {model_name}
Data: {data}
Explain:
1. What does this result mean?
2. Uncertainty & failure conditions
3. Next steps / validation suggestions"""
    },

    # === 可视化 ===
    "viz_explain": {
        "zh": """请解释当前图表在表达什么：
图表类型：{chart_type}
数据摘要：{data_summary}
请识别：
1. 图表的核心信息
2. 是否存在"不可置信/过拟合/渲染失真"的风险
3. 如何调整参数让图更可读（不改核心算法）""",
        "en": """Explain what this chart is showing:
Chart type: {chart_type}
Data summary: {data_summary}
Identify:
1. Core message of the chart
2. Any risk of "unbelievable/overfitting/rendering distortion"
3. How to adjust parameters for better readability (without changing core algorithm)"""
    },

    # === 导出报告 ===
    "report_generate": {
        "zh": """基于以下分析数据，生成一份学术分析报告。
报告长度：{length}（短/中/长）
数据摘要：{summary}
请按以下结构输出：
- 标题
- 摘要
- 方法
- 结果
- 局限
- 结论""",
        "en": """Generate an academic analysis report based on the following data.
Report length: {length} (short/medium/long)
Data summary: {summary}
Structure:
- Title
- Abstract
- Methods
- Results
- Limitations
- Conclusion"""
    },

    # === 反应分析 ===
    "reaction_explain": {
        "zh": "请解释以下化学反应的结果与含义：\n反应类型：{reaction_type}\n强度：{intensity}\n详情：{details}",
        "en": "Explain the following chemical reaction result:\nReaction type: {reaction_type}\nIntensity: {intensity}\nDetails: {details}"
    },

    # === 错误排查 ===
    "debug_error": {
        "zh": "系统遇到以下错误，请分析原因并给出修复建议：\n错误信息：{error}\n发生阶段：{stage}\n上下文：{context}",
        "en": "The system encountered this error. Analyze the cause and suggest fixes:\nError: {error}\nStage: {stage}\nContext: {context}"
    },

    # === 反事实模拟 ===
    "counterfactual_explain": {
        "zh": "请解释以下反事实模拟结果的含义：\n移除目标：{target}\n影响分析：{result}",
        "en": "Explain the counterfactual simulation result:\nRemoved: {target}\nImpact: {result}"
    },
}


def get_prompt(template_key: str, lang: str = None, **kwargs) -> str:
    """获取填充后的提示词"""
    lang = lang or get_lang()
    tmpl = PROMPT_TEMPLATES.get(template_key, {})
    text = tmpl.get(lang, tmpl.get("en", ""))
    if not text:
        return f"[Missing template: {template_key}]"
    try:
        return text.format(**{k: str(v)[:3000] for k, v in kwargs.items()})
    except KeyError as e:
        return text  # 缺少变量时返回原模板


# ============================================================
# 统一AI调用入口
# ============================================================

@dataclass
class AIResult:
    """AI调用结果"""
    success: bool = False
    content: str = ""
    model: str = ""
    timestamp: str = ""
    duration_ms: int = 0
    cached: bool = False
    prompt_template: str = ""
    language: str = "zh"
    error: str = ""

    def to_display(self) -> str:
        """生成可展示的Markdown"""
        header = f"**{t('ai_result_prefix')}**"
        if self.cached:
            header += f" {t('ai_cache_hit')}"
        meta = f"*{t('ai_model_info')}: {self.model} | {t('ai_timestamp')}: {self.timestamp}*"
        if self.error:
            return f"{header}\n{meta}\n\n❌ {self.error}"
        return f"{header}\n{meta}\n\n{self.content}"


class GlobalAIEngine:
    """
    全局AI引擎：统一入口，缓存，熔断，超时
    所有AI按钮都调用此引擎
    """

    def __init__(self, ollama_client=None):
        self._client = ollama_client
        self.cache = AICache(max_size=200)
        self._fuse_open = False       # 熔断器状态
        self._fuse_failures = 0
        self._fuse_threshold = 3      # 连续失败3次触发熔断
        self._fuse_reset_time = 0
        self._fuse_cooldown = 60      # 熔断冷却60秒
        self.history: List[AIResult] = []  # 最近50条历史

    @property
    def client(self):
        return self._client

    @client.setter
    def client(self, c):
        self._client = c

    def is_available(self) -> bool:
        """检查AI是否可用（考虑熔断）"""
        if self._fuse_open:
            if time.time() - self._fuse_reset_time > self._fuse_cooldown:
                self._fuse_open = False
                self._fuse_failures = 0
                logger.info("AI熔断器已重置")
            else:
                return False
        if self._client is None:
            return False
        try:
            return self._client.is_available()
        except Exception:
            return False

    def call(self, prompt: str, context: AIContext = None,
             model: str = "", template_key: str = "",
             temperature: float = 0.4, max_tokens: int = 2000,
             timeout: int = 120) -> AIResult:
        """
        统一AI调用入口
        - 先查缓存
        - 检查熔断
        - 调用模型
        - 失败回退
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ctx_hash = context.hash() if context else ""
        lang = context.language if context else get_lang()

        # 查缓存
        cached = self.cache.get(prompt, model, ctx_hash)
        if cached:
            result = AIResult(
                success=True, content=cached["content"], model=cached["model"],
                timestamp=timestamp, cached=True, prompt_template=template_key,
                language=lang
            )
            self._add_history(result)
            return result

        # 检查可用性
        if not self.is_available():
            return AIResult(
                success=False, error=t("ai_unavailable", lang),
                timestamp=timestamp, language=lang
            )

        # 调用
        start = time.time()
        try:
            if not model and self._client:
                models = self._client.list_models()
                model = models[0].name if models else ""
            if not model:
                return AIResult(success=False, error="No model available",
                               timestamp=timestamp, language=lang)

            resp = self._client.generate(
                model=model, prompt=prompt,
                options={"temperature": temperature, "num_predict": max_tokens}
            )
            duration = int((time.time() - start) * 1000)

            if resp.get("success"):
                content = resp.get("response", "")
                self._fuse_failures = 0
                self.cache.put(prompt, model, {"content": content, "model": model}, ctx_hash)
                result = AIResult(
                    success=True, content=content, model=model,
                    timestamp=timestamp, duration_ms=duration,
                    prompt_template=template_key, language=lang
                )
            else:
                self._on_failure()
                result = AIResult(
                    success=False, error=resp.get("error", "Unknown error"),
                    model=model, timestamp=timestamp, duration_ms=duration, language=lang
                )
        except Exception as e:
            duration = int((time.time() - start) * 1000)
            self._on_failure()
            result = AIResult(
                success=False, error=str(e), model=model,
                timestamp=timestamp, duration_ms=duration, language=lang
            )

        self._add_history(result)
        return result

    def _on_failure(self):
        self._fuse_failures += 1
        if self._fuse_failures >= self._fuse_threshold:
            self._fuse_open = True
            self._fuse_reset_time = time.time()
            logger.warning(f"AI熔断器已触发（连续{self._fuse_failures}次失败）")

    def _add_history(self, result: AIResult):
        self.history.append(result)
        if len(self.history) > 50:
            self.history = self.history[-50:]

    def get_cache_stats(self) -> Dict:
        return {
            "hits": self.cache.hits, "misses": self.cache.misses,
            "size": len(self.cache._cache),
            "fuse_open": self._fuse_open,
            "fuse_failures": self._fuse_failures,
        }


# ============================================================
# 便捷调用函数（供app_core使用）
# ============================================================

def ai_analyze_file(engine: GlobalAIEngine, content: str, metadata: str,
                    model: str = "", lang: str = None) -> AIResult:
    """AI分析文件"""
    lang = lang or get_lang()
    prompt = get_prompt("file_analyze", lang, content=content[:2000], metadata=metadata)
    ctx = AIContext(page="file_processing", action="analyze",
                   processing_stage="parse", language=lang)
    return engine.call(prompt, ctx, model=model, template_key="file_analyze")


def ai_explain_concepts(engine: GlobalAIEngine, concepts: str, summary: str,
                        model: str = "", lang: str = None) -> AIResult:
    """AI解释概念"""
    lang = lang or get_lang()
    prompt = get_prompt("concept_explain", lang, concepts=concepts, summary=summary)
    ctx = AIContext(page="concept_extraction", action="explain",
                   processing_stage="extract", language=lang)
    return engine.call(prompt, ctx, model=model, template_key="concept_explain")


def ai_analyze_network(engine: GlobalAIEngine, metrics: str, top_nodes: str,
                       model: str = "", lang: str = None) -> AIResult:
    lang = lang or get_lang()
    prompt = get_prompt("network_analyze", lang, metrics=metrics, top_nodes=top_nodes)
    ctx = AIContext(page="network_building", action="analyze",
                   processing_stage="build", language=lang)
    return engine.call(prompt, ctx, model=model, template_key="network_analyze")


def ai_explain_quantum(engine: GlobalAIEngine, model_name: str, data: str,
                       ai_model: str = "", lang: str = None) -> AIResult:
    lang = lang or get_lang()
    prompt = get_prompt("quantum_explain", lang, model_name=model_name, data=data)
    ctx = AIContext(page="quantum_analysis", action="explain",
                   processing_stage="analyze", language=lang,
                   extra={"quantum_model": model_name})
    return engine.call(prompt, ctx, model=ai_model, template_key="quantum_explain")


def ai_explain_reaction(engine: GlobalAIEngine, reaction_type: str, intensity: str,
                        details: str, model: str = "", lang: str = None) -> AIResult:
    lang = lang or get_lang()
    prompt = get_prompt("reaction_explain", lang, reaction_type=reaction_type,
                        intensity=intensity, details=details)
    ctx = AIContext(page="chemical_reaction", action="explain", language=lang)
    return engine.call(prompt, ctx, model=model, template_key="reaction_explain")


def ai_debug_error(engine: GlobalAIEngine, error: str, stage: str,
                   context: str = "", model: str = "", lang: str = None) -> AIResult:
    lang = lang or get_lang()
    prompt = get_prompt("debug_error", lang, error=error, stage=stage, context=context)
    ctx = AIContext(page="system", action="debug", recent_error=error,
                   processing_stage=stage, language=lang)
    return engine.call(prompt, ctx, model=model, template_key="debug_error")


def ai_generate_report(engine: GlobalAIEngine, summary: str, length: str = "中",
                       model: str = "", lang: str = None) -> AIResult:
    lang = lang or get_lang()
    prompt = get_prompt("report_generate", lang, summary=summary, length=length)
    ctx = AIContext(page="export", action="analyze", language=lang)
    return engine.call(prompt, ctx, model=model, template_key="report_generate",
                       max_tokens=4000)

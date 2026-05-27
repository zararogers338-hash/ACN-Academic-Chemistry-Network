"""
ACN v7.0 - i18n 国际化模块
支持中英双语，可扩展第三语言
新增：概念化学属性体系 + 结构模式 + 增强Rutherford模型
"""

from typing import Dict, Optional

_current_lang = "zh"

TRANSLATIONS: Dict[str, Dict[str, str]] = {
    # ===== 全局 =====
    "app_title": {"zh": "⚛️ ACN v7.0 - 学术化学网络分析系统", "en": "⚛️ ACN v7.0 - Academic Chemical Network"},
    "app_subtitle": {"zh": "上传学术文档 → 提取概念 → 化学反应 → 构建网络 → 量子化学分析(13模型) → 全局AI解读",
                     "en": "Upload docs → Extract concepts → Reactions → Build network → Quantum analysis (13 models) → Global AI"},
    "lang_switch": {"zh": "🌐 English", "en": "🌐 中文"},
    "status": {"zh": "状态", "en": "Status"},
    "confirm": {"zh": "确认", "en": "Confirm"},
    "cancel": {"zh": "取消", "en": "Cancel"},
    "loading": {"zh": "加载中...", "en": "Loading..."},
    "error": {"zh": "错误", "en": "Error"},
    "success": {"zh": "成功", "en": "Success"},
    "no_data": {"zh": "暂无数据", "en": "No data"},
    "copy": {"zh": "复制", "en": "Copy"},
    "export": {"zh": "导出", "en": "Export"},

    # ===== AI 按钮 =====
    "ai_analyze": {"zh": "🤖 AI 分析", "en": "🤖 AI Analyze"},
    "ai_explain": {"zh": "💡 AI 解释", "en": "💡 AI Explain"},
    "ai_suggest": {"zh": "📋 AI 建议", "en": "📋 AI Suggest"},
    "ai_debug": {"zh": "🔧 AI 排错", "en": "🔧 AI Debug"},
    "ai_unavailable": {"zh": "⚠️ AI不可用（Ollama未连接）。系统可正常使用，AI按钮已禁用。",
                       "en": "⚠️ AI unavailable (Ollama not connected). System works normally, AI buttons disabled."},
    "ai_running": {"zh": "AI分析中，请稍候...", "en": "AI analyzing, please wait..."},
    "ai_timeout": {"zh": "AI调用超时，已回退到非AI输出", "en": "AI call timed out, fallback to non-AI output"},
    "ai_cache_hit": {"zh": "（缓存命中）", "en": "(cache hit)"},
    "ai_result_prefix": {"zh": "🤖 AI 输出", "en": "🤖 AI Output"},
    "ai_model_info": {"zh": "模型", "en": "Model"},
    "ai_timestamp": {"zh": "时间", "en": "Time"},

    # ===== Tab 1: 文件处理 =====
    "tab_files": {"zh": "📁 文件处理", "en": "📁 File Processing"},
    "upload_files": {"zh": "上传文件（PDF/DOCX/TXT/CSV/JSON/PPTX/XLSX）", "en": "Upload files (PDF/DOCX/TXT/CSV/JSON/PPTX/XLSX)"},
    "parse_btn": {"zh": "🔍 解析文件", "en": "🔍 Parse Files"},
    "parsed_content": {"zh": "解析内容（前5000字符）", "en": "Parsed content (first 5000 chars)"},
    "metadata": {"zh": "元数据", "en": "Metadata"},
    "file_ai_help": {"zh": "上传文件后，可用 AI 分析文件类型、关键词、问题与处理建议",
                     "en": "After upload, use AI to analyze file type, keywords, issues & suggestions"},

    # ===== Tab 2: 概念提取 =====
    "tab_concepts": {"zh": "🔬 概念提取", "en": "🔬 Concept Extraction"},
    "extract_count": {"zh": "提取概念数量", "en": "Concept count"},
    "min_term_len": {"zh": "最小术语长度", "en": "Min term length"},
    "include_fg": {"zh": "包含官能团识别", "en": "Include functional groups"},
    "extract_btn": {"zh": "🔬 提取概念", "en": "🔬 Extract Concepts"},
    "concept_stats": {"zh": "概念统计", "en": "Concept Statistics"},
    "concept_list": {"zh": "概念列表", "en": "Concept List"},
    "col_term": {"zh": "术语", "en": "Term"},
    "col_score": {"zh": "得分", "en": "Score"},
    "col_freq": {"zh": "频率", "en": "Frequency"},
    "col_type": {"zh": "类型", "en": "Type"},
    "col_risk": {"zh": "风险", "en": "Risk"},
    "col_innovation": {"zh": "创新", "en": "Innovation"},

    # ===== Tab 3: 化学反应 =====
    "tab_reactions": {"zh": "⚗️ 化学反应", "en": "⚗️ Chemical Reactions"},
    "reaction_type": {"zh": "反应类型", "en": "Reaction Type"},
    "reaction_intensity": {"zh": "反应强度", "en": "Reaction Intensity"},
    "reaction_btn": {"zh": "⚗️ 执行反应", "en": "⚗️ Run Reaction"},
    "reaction_status": {"zh": "反应状态", "en": "Reaction Status"},
    "reaction_details": {"zh": "反应详情", "en": "Reaction Details"},
    "reaction_desc": {"zh": "🌊 水解 | 🧼 皂化 | 💥 裂解 | 🔗 共轭加权",
                      "en": "🌊 Hydrolysis | 🧼 Saponification | 💥 Cracking | 🔗 Conjugation"},

    # ===== Tab 4: 网络构建 =====
    "tab_network": {"zh": "🌐 网络构建", "en": "🌐 Network Building"},
    "window_size": {"zh": "共现窗口大小", "en": "Co-occurrence window"},
    "min_weight": {"zh": "最小边权重", "en": "Min edge weight"},
    "build_btn": {"zh": "🌐 构建网络", "en": "🌐 Build Network"},
    "build_3d_btn": {"zh": "🌀 生成3D网络", "en": "🌀 Generate 3D"},
    "build_status": {"zh": "构建状态", "en": "Build Status"},
    "network_metrics": {"zh": "网络指标", "en": "Network Metrics"},
    "top_nodes": {"zh": "Top 10 中心节点", "en": "Top 10 Central Nodes"},

    # ===== Tab 5: 量子化学分析 =====
    "tab_quantum": {"zh": "⚛️ 量子化学分析", "en": "⚛️ Quantum Chemistry"},
    "quantum_btn": {"zh": "⚛️ 运行量子化学分析（全部13个模型）", "en": "⚛️ Run Quantum Analysis (all 13 models)"},
    "quantum_status": {"zh": "分析状态", "en": "Analysis Status"},
    "quantum_summary": {"zh": "分析摘要", "en": "Analysis Summary"},
    "quantum_models_core": {"zh": "#### 核心量子模型", "en": "#### Core Quantum Models"},
    "quantum_models_ext": {"zh": "#### v5.0 扩展分析", "en": "#### v5.0 Extended Analysis"},
    "acc_rutherford": {"zh": "🪐 卢瑟福原子模型（真实核-电子云体系）", "en": "🪐 Rutherford Atomic Model (True Nucleus-Electron Cloud)"},
    "acc_energy": {"zh": "📊 学术能级图", "en": "📊 Academic Energy Levels"},
    "acc_spectrum": {"zh": "🌈 光谱分析", "en": "🌈 Spectral Analysis"},
    "acc_pes": {"zh": "⛰️ 势能面", "en": "⛰️ Potential Energy Surface"},
    "acc_phase": {"zh": "🔄 相态分布", "en": "🔄 Phase Distribution"},
    "acc_thermo": {"zh": "🌡️ 热力学分析", "en": "🌡️ Thermodynamics"},
    "acc_catalysis": {"zh": "🧪 催化剂分析", "en": "🧪 Catalysis Analysis"},
    "acc_toxicity": {"zh": "☠️ 毒性分析", "en": "☠️ Toxicity Analysis"},
    "acc_decay": {"zh": "⚡ 衰变分析", "en": "⚡ Decay Analysis"},
    "acc_lifecycle": {"zh": "🔄 生命周期", "en": "🔄 Lifecycle"},
    "acc_kinetics": {"zh": "⏱️ 反应动力学", "en": "⏱️ Reaction Kinetics"},
    "acc_shift": {"zh": "🔴🔵 光谱偏移", "en": "🔴🔵 Spectral Shift"},
    "acc_defect": {"zh": "🔍 结构缺陷", "en": "🔍 Structural Defects"},

    # ===== Tab 6: 路径积分 =====
    "tab_path": {"zh": "🔀 路径积分", "en": "🔀 Path Integral"},
    "start_concept": {"zh": "起始概念", "en": "Start Concept"},
    "max_depth": {"zh": "最大深度", "en": "Max Depth"},
    "path_btn": {"zh": "🔀 计算路径积分", "en": "🔀 Compute Path Integral"},

    # ===== Tab 7: 反事实模拟 =====
    "tab_counterfactual": {"zh": "🧪 反事实模拟", "en": "🧪 Counterfactual"},
    "cf_target": {"zh": "要模拟移除的概念名称", "en": "Concept to simulate removal"},
    "cf_btn": {"zh": "🧪 运行反事实模拟", "en": "🧪 Run Counterfactual"},

    # ===== Tab 8: AI分析 =====
    "tab_ai": {"zh": "🤖 AI分析", "en": "🤖 AI Analysis"},
    "ollama_status": {"zh": "Ollama状态", "en": "Ollama Status"},
    "select_model": {"zh": "选择模型", "en": "Select Model"},
    "refresh_models": {"zh": "🔄 刷新模型列表", "en": "🔄 Refresh Models"},
    "custom_prompt": {"zh": "自定义提示词（可选）", "en": "Custom prompt (optional)"},
    "analysis_type": {"zh": "分析类型", "en": "Analysis Type"},
    "analysis_type_concept": {"zh": "概念分析", "en": "Concept Analysis"},
    "analysis_type_summary": {"zh": "摘要生成", "en": "Summary"},
    "analysis_type_quantum": {"zh": "量子化学解读", "en": "Quantum Interpretation"},
    "analyze_btn": {"zh": "🚀 开始分析", "en": "🚀 Start Analysis"},
    "ai_settings": {"zh": "AI 设置", "en": "AI Settings"},
    "temperature": {"zh": "温度", "en": "Temperature"},
    "max_tokens": {"zh": "最大Token数", "en": "Max Tokens"},

    # ===== Tab 9: 导出 =====
    "tab_export": {"zh": "💾 导出", "en": "💾 Export"},
    "export_format": {"zh": "导出格式", "en": "Export Format"},
    "export_btn": {"zh": "📥 导出", "en": "📥 Export"},
    "download_file": {"zh": "下载文件", "en": "Download File"},

    # ===== Tab 10: 系统自检 =====
    "tab_health": {"zh": "🩺 系统自检", "en": "🩺 System Health"},
    "health_btn": {"zh": "🔍 运行自检", "en": "🔍 Run Health Check"},
    "health_result": {"zh": "自检结果", "en": "Health Check Result"},

    # ===== Tab 11: 帮助 =====
    "tab_help": {"zh": "❓ 帮助", "en": "❓ Help"},

    # ===== v7.0 新增：概念化学属性 =====
    "col_resonance": {"zh": "共振稳定性", "en": "Resonance Stability"},
    "col_barrier": {"zh": "能垒高度", "en": "Energy Barrier"},
    "col_eneg_bias": {"zh": "电负性偏置", "en": "Electronegativity Bias"},
    "col_radical": {"zh": "自由基指数", "en": "Radical Index"},
    "struct_conjugated": {"zh": "共轭体系", "en": "Conjugated System"},
    "struct_heterocyclic": {"zh": "杂环结构", "en": "Heterocyclic Structure"},
    "struct_crosslinked": {"zh": "交联网络", "en": "Cross-linked Network"},
    "struct_metastable": {"zh": "亚稳态结构", "en": "Metastable Structure"},

    # ===== Viewer =====
    "viewer_fit": {"zh": "适应", "en": "Fit"},
    "viewer_original": {"zh": "原始", "en": "100%"},
    "viewer_free": {"zh": "自由", "en": "Free"},
    "viewer_fullscreen": {"zh": "全屏", "en": "⛶"},

    # ===== APL (OpenAI-compatible API) =====
    "apl_settings": {"zh": "⚙️ APL 设置（OpenAI兼容API）", "en": "⚙️ APL Settings (OpenAI-compatible API)"},
    "apl_base_url": {"zh": "API 地址 (base_url)", "en": "API Base URL"},
    "apl_api_key": {"zh": "API 密钥 (api_key)", "en": "API Key"},
    "apl_model": {"zh": "模型名称 (model)", "en": "Model Name"},
    "apl_save_btn": {"zh": "💾 保存APL配置", "en": "💾 Save APL Config"},
    "apl_test_btn": {"zh": "🔍 测试连接", "en": "🔍 Test Connection"},
    "apl_status": {"zh": "APL 状态", "en": "APL Status"},
    "apl_not_configured": {"zh": "未配置", "en": "Not configured"},
    "apl_ok": {"zh": "APL 已配置并可用", "en": "APL configured & available"},
    "apl_fail": {"zh": "APL 配置已保存但连接未验证", "en": "APL configured but connection not verified"},
    "ai_backend": {"zh": "AI 后端", "en": "AI Backend"},
    "ai_backend_auto": {"zh": "自动（APL优先）", "en": "Auto (APL first)"},

    # ===== ARE (Academic Reaction Engine) =====
    "tab_are": {"zh": "🧬 学术反应引擎", "en": "🧬 Reaction Engine"},
    "are_desc": {"zh": "结构干预与反事实实验 — ACN描述\"世界是什么样\"，ARE模拟\"如果改变后会发生什么\"",
                 "en": "Structural intervention & counterfactual experiments — ACN describes the world, ARE simulates what-if changes"},
    "are_ablation_title": {"zh": "1️⃣ 概念剥离反应", "en": "1️⃣ Concept Ablation"},
    "are_ablation_desc": {"zh": "模拟某概念从未存在，观察网络稳定性、共轭链、芳香结构变化", "en": "Simulate a concept never existed, observe stability, conjugation, aromaticity changes"},
    "are_ablation_target": {"zh": "要剥离的概念", "en": "Concept to ablate"},
    "are_ablation_btn": {"zh": "🔬 执行剥离", "en": "🔬 Run Ablation"},
    "are_catalysis_title": {"zh": "2️⃣ 概念催化反应", "en": "2️⃣ Concept Catalysis"},
    "are_catalysis_desc": {"zh": "引入假想催化概念，降低跨学科融合激活能（催化不进入结构）", "en": "Introduce hypothetical catalyst concept to lower fusion activation energy (catalyst does not enter structure)"},
    "are_catalyst_name": {"zh": "催化概念名称", "en": "Catalyst concept name"},
    "are_catalysis_btn": {"zh": "⚗️ 执行催化", "en": "⚗️ Run Catalysis"},
    "are_phase_title": {"zh": "3️⃣ 学术相变模拟", "en": "3️⃣ Phase Transition Simulation"},
    "are_phase_desc": {"zh": "调节参数观察固相→液相→气相的学术结构相变", "en": "Adjust parameters to observe solid→liquid→gas academic structural phase transitions"},
    "are_resource": {"zh": "资源输入强度", "en": "Resource Intensity"},
    "are_citation": {"zh": "引用密度", "en": "Citation Density"},
    "are_diversity": {"zh": "概念多样性", "en": "Concept Diversity"},
    "are_phase_btn": {"zh": "🔄 模拟相变", "en": "🔄 Simulate Phase Transition"},
    "are_toxicity_title": {"zh": "4️⃣ 结构毒性模拟", "en": "4️⃣ Structural Toxicity"},
    "are_toxicity_desc": {"zh": "识别高连接度/低贡献的毒性节点，模拟长期熵变、创新衰减和崩塌风险", "en": "Identify high-connectivity/low-contribution toxic nodes, simulate entropy, innovation decay and collapse risk"},
    "are_timesteps": {"zh": "模拟步数", "en": "Simulation Steps"},
    "are_toxicity_btn": {"zh": "☠️ 毒性模拟", "en": "☠️ Toxicity Simulation"},

    # ===== ACL (Advanced Chemistry Layer) =====
    "tab_acl": {"zh": "🔭 高等化学层", "en": "🔭 Advanced Chem Layer"},
    "acl_desc": {"zh": "高等化学概念标注与解释层（轨道/电子密度/配位/自旋/跃迁），默认关闭",
                 "en": "Advanced chemistry concept annotation layer (orbitals/electron density/coordination/spin/transitions), off by default"},
    "acl_enable": {"zh": "启用高等化学层", "en": "Enable Advanced Chemistry Layer"},
    "acl_run_btn": {"zh": "🔭 运行ACL分析", "en": "🔭 Run ACL Analysis"},
    "acl_status": {"zh": "ACL 状态", "en": "ACL Status"},
    "acl_result": {"zh": "ACL 分析结果", "en": "ACL Analysis Result"},

    # ===== Health / Cache (i18n fix for hardcoded strings) =====
    "cache_clear_btn": {"zh": "🗑️ 清空AI缓存", "en": "🗑️ Clear AI Cache"},
    "cache_stats": {"zh": "缓存统计", "en": "Cache Stats"},
    "cache_cleared": {"zh": "✅ 缓存已清空", "en": "✅ Cache cleared"},

    # ===== AI Tab i18n fixes =====
    "report_length": {"zh": "报告长度", "en": "Report Length"},
    "report_short": {"zh": "短", "en": "Short"},
    "report_medium": {"zh": "中", "en": "Medium"},
    "report_long": {"zh": "长", "en": "Long"},
    "report_btn": {"zh": "📝 生成报告", "en": "📝 Generate Report"},

    # ===== Help tab =====
    "help_content": {
        "zh": """## ACN v7.1 使用指南
### v7.1 新增功能
- **工程级可视化Viewer**：Fit/100%/Free缩放/全屏，彻底修复裁切问题
- **学术反应引擎(ARE)**：概念剥离/催化/相变/毒性四大实验
- **高等化学层(ACL)**：轨道/电子密度/配位/自旋/跃迁标注
- **APL支持**：OpenAI兼容API，与Ollama并行，自动降级
- **100%双语**：全界面中英文零残留

### 快速开始
1. 上传 → 2. 提取 → 3. 反应 → 4. 网络 → 5. 量子 → 6. 路径 → 7. 反事实 → 8. ARE → 9. ACL → 10. AI → 11. 导出

---
*ACN v7.1 | 学术化学网络分析系统*""",
        "en": """## ACN v7.1 User Guide
### v7.1 New Features
- **Engineering Viewer**: Fit/100%/Free zoom/Fullscreen, no more clipping
- **Academic Reaction Engine (ARE)**: Ablation/Catalysis/Phase/Toxicity experiments
- **Advanced Chemistry Layer (ACL)**: Orbital/e-density/coordination/spin/transition annotations
- **APL Support**: OpenAI-compatible API, parallel with Ollama, auto-fallback
- **100% Bilingual**: Full UI Chinese/English, zero residual

### Quick Start
1. Upload → 2. Extract → 3. React → 4. Network → 5. Quantum → 6. Path → 7. Counterfactual → 8. ARE → 9. ACL → 10. AI → 11. Export

---
*ACN v7.1 | Academic Chemical Network*"""
    },
}


def t(key: str, lang: str = None) -> str:
    """获取翻译文本。key不存在时返回key本身"""
    lang = lang or _current_lang
    entry = TRANSLATIONS.get(key)
    if entry is None:
        return key
    return entry.get(lang, entry.get("en", key))


def set_lang(lang: str):
    """设置当前语言"""
    global _current_lang
    if lang in ("zh", "en"):
        _current_lang = lang


def get_lang() -> str:
    return _current_lang


def add_translation(key: str, zh: str, en: str):
    """运行时添加翻译条目（用于插件/扩展）"""
    TRANSLATIONS[key] = {"zh": zh, "en": en}


def bilingual(zh: str, en: str, lang: str = None) -> str:
    """快捷双语选择"""
    lang = lang or _current_lang
    return zh if lang == "zh" else en

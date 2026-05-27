"""
ACN v7.1 - Main Application Core
主应用程序：整合量子化学引擎 + 4种反应 + 13大模型分析
v7.1: 增强卢瑟福模型 + 概念化学属性 + 可读性修复
"""

import os
import json
import logging
import zipfile
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
import tempfile

import gradio as gr
import networkx as nx

from file_handler import EnhancedFileHandler, ParseResult
from concept_extractor import EnhancedConceptExtractor, Concept, create_custom_dict
from network_builder import EnhancedNetworkBuilder
from visualizer import EnhancedVisualizer
from ollama_client import OllamaClient, OllamaAnalyzer
from i18n import t, get_lang, set_lang, bilingual
from global_ai import (GlobalAIEngine, AIContext, AIResult,
                        ai_analyze_file, ai_explain_concepts, ai_analyze_network,
                        ai_explain_quantum, ai_explain_reaction, ai_debug_error,
                        ai_generate_report, get_prompt)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class ACNApplication:
    """ACN v7.1 主应用程序"""

    def __init__(self):
        logger.info("初始化ACN v7.1应用...")
        self.temp_dir = Path(tempfile.gettempdir()) / "acn_v7"
        self.temp_dir.mkdir(exist_ok=True)

        self.file_handler = EnhancedFileHandler()
        self.concept_extractor = EnhancedConceptExtractor()
        self.network_builder = EnhancedNetworkBuilder()
        self.visualizer = EnhancedVisualizer(output_dir=str(self.temp_dir))

        self._ollama_client = None
        self._ollama_analyzer = None
        self._global_ai = None
        self.executor = ThreadPoolExecutor(max_workers=4)

        self.current_graph = None
        self.current_concepts = []
        self.current_concept_objects = []
        self.current_text = ""
        self.parse_results = {}
        self.reaction_history = []
        self.quantum_analysis_cache = None
        self._last_metrics_str = ""
        self._last_top_nodes_str = ""

        logger.info("应用初始化完成")

    @property
    def ollama_client(self):
        if self._ollama_client is None:
            self._ollama_client = OllamaClient()
        return self._ollama_client

    @property
    def ollama_analyzer(self):
        if self._ollama_analyzer is None:
            self._ollama_analyzer = OllamaAnalyzer(self.ollama_client)
        return self._ollama_analyzer

    @property
    def global_ai(self) -> GlobalAIEngine:
        if self._global_ai is None:
            self._global_ai = GlobalAIEngine(self.ollama_client)
        return self._global_ai

    # ==================== 语言切换 ====================

    def switch_language(self):
        """切换语言，返回新语言标识"""
        current = get_lang()
        new_lang = "en" if current == "zh" else "zh"
        set_lang(new_lang)
        return new_lang

    # ==================== 全局AI调用（各区域） ====================

    def ai_for_file(self, model_name: str = "") -> str:
        """文件处理AI分析"""
        if not self.current_text:
            return bilingual("❌ 请先上传并解析文件", "❌ Please upload and parse files first")
        meta_str = json.dumps({k: str(v)[:100] for k, v in
                               list(self.parse_results.items())[:3]}, ensure_ascii=False)
        result = ai_analyze_file(self.global_ai, self.current_text[:2000], meta_str, model=model_name)
        return result.to_display()

    def ai_for_concepts(self, model_name: str = "") -> str:
        """概念提取AI分析"""
        if not self.current_concepts:
            return bilingual("❌ 请先提取概念", "❌ Please extract concepts first")
        concepts_str = ", ".join(c.get("term", "") for c in self.current_concepts[:30])
        result = ai_explain_concepts(self.global_ai, concepts_str,
                                     self.current_text[:500], model=model_name)
        return result.to_display()

    def ai_for_network(self, model_name: str = "") -> str:
        """网络构建AI分析"""
        if not self.current_graph:
            return bilingual("❌ 请先构建网络", "❌ Please build network first")
        result = ai_analyze_network(self.global_ai, self._last_metrics_str,
                                     self._last_top_nodes_str, model=model_name)
        return result.to_display()

    def ai_for_quantum_model(self, model_key: str, model_name: str = "") -> str:
        """量子模型AI解释"""
        if not self.quantum_analysis_cache:
            return bilingual("❌ 请先运行量子分析", "❌ Please run quantum analysis first")
        data = self.quantum_analysis_cache.get(model_key, {})
        data_str = json.dumps(data, ensure_ascii=False, default=str)[:2000]
        result = ai_explain_quantum(self.global_ai, model_key, data_str, ai_model=model_name)
        return result.to_display()

    def ai_for_reaction(self, reaction_type: str, intensity: float,
                        details: str, model_name: str = "") -> str:
        """化学反应AI解释"""
        result = ai_explain_reaction(self.global_ai, reaction_type,
                                      str(intensity), details, model=model_name)
        return result.to_display()

    def ai_for_error(self, error: str, stage: str, model_name: str = "") -> str:
        """错误排查AI"""
        result = ai_debug_error(self.global_ai, error, stage, model=model_name)
        return result.to_display()

    def ai_generate_report_action(self, length: str = "中", model_name: str = "") -> str:
        """生成AI报告"""
        qa = self.quantum_analysis_cache or {}
        summary = json.dumps({
            "atom_count": qa.get("atom_count", 0),
            "bond_count": qa.get("bond_count", 0),
            "structure": qa.get("structure", {}),
            "catalysis": qa.get("catalysis", {}),
            "toxicity": qa.get("toxicity", {}),
        }, ensure_ascii=False, default=str)[:3000]
        result = ai_generate_report(self.global_ai, summary, length, model=model_name)
        return result.to_display()

    def run_health_check(self) -> str:
        """系统自检"""
        checks = []
        # 1. Ollama
        try:
            avail = self.ollama_client.is_available(force_check=True)
            models = self.ollama_client.list_models() if avail else []
            checks.append(f"{'✅' if avail else '❌'} Ollama: {'可用' if avail else '不可用'} "
                         f"({len(models)} 模型)")
        except Exception as e:
            checks.append(f"❌ Ollama: {e}")

        # 2. AI Engine
        ai_ok = self.global_ai.is_available()
        stats = self.global_ai.get_cache_stats()
        checks.append(f"{'✅' if ai_ok else '⚠️'} AI引擎: {'可用' if ai_ok else '不可用'} "
                      f"(缓存: {stats['size']}条, 命中: {stats['hits']}, 熔断: {'是' if stats['fuse_open'] else '否'})")

        # 3. 文件处理
        checks.append(f"✅ 文件处理器: 已加载")

        # 4. 概念提取
        checks.append(f"✅ 概念提取器: 已加载 (jieba分词)")

        # 5. 网络构建
        checks.append(f"✅ 网络构建器: 已加载 (NetworkX)")

        # 6. 量子引擎
        checks.append(f"✅ 量子化学引擎: 已加载 (13模型)")

        # 7. 可视化
        checks.append(f"✅ 可视化器: 已加载 (Plotly + PyVis)")

        # 8. 当前状态
        checks.append(f"\n📊 当前状态:")
        checks.append(f"  文本: {len(self.current_text)} 字符")
        checks.append(f"  概念: {len(self.current_concepts)} 个")
        checks.append(f"  网络: {'已构建' if self.current_graph else '未构建'}")
        checks.append(f"  量子分析: {'已缓存' if self.quantum_analysis_cache else '未运行'}")
        checks.append(f"  语言: {get_lang()}")

        return "\n".join(checks)

    def check_ollama_status(self) -> Tuple[str, List[str]]:
        try:
            if self.ollama_client.is_available():
                models = self.ollama_client.list_models()
                if models:
                    return f"✅ Ollama可用 | {len(models)} 个模型", [m.name for m in models]
                return "⚠️ Ollama可用但未安装模型", []
            return "❌ Ollama不可用 | 请启动服务", []
        except Exception as e:
            return f"❌ 错误: {str(e)}", []

    # ==================== 文件处理 ====================

    def process_files(self, file_paths, progress=gr.Progress()):
        if not file_paths:
            return "❌ 请上传文件", "", ""
        if not isinstance(file_paths, list):
            file_paths = [file_paths]

        try:
            all_texts, all_metadata = [], {}
            success_count, fail_count = 0, 0

            for i, fp in enumerate(file_paths):
                file_path = fp.name if hasattr(fp, 'name') else str(fp)
                file_name = Path(file_path).name
                progress((i / len(file_paths)), desc=f"解析 {file_name}...")

                result = self.file_handler.parse_file(file_path)
                if result.success:
                    self.parse_results[file_name] = result
                    all_texts.append(f"=== {file_name} ===\n{result.content}")
                    all_metadata[file_name] = {"字符数": len(result.content), "编码": result.encoding, **result.metadata}
                    success_count += 1
                else:
                    all_metadata[file_name] = {"错误": result.error}
                    fail_count += 1

            self.current_text = "\n\n".join(all_texts)
            progress(1.0, desc="完成!")

            status = f"✅ 成功: {success_count}"
            if fail_count > 0:
                status += f" | ❌ 失败: {fail_count}"

            meta_lines = []
            for fname, meta in all_metadata.items():
                meta_lines.append(f"【{fname}】")
                for k, v in meta.items():
                    meta_lines.append(f"  {k}: {v}")

            return status + f" | {len(self.current_text)} 字符", self.current_text[:5000], "\n".join(meta_lines)
        except Exception as e:
            logger.error(f"文件处理失败: {e}", exc_info=True)
            return f"❌ 处理失败: {e}", "", ""

    # ==================== 概念提取 ====================

    def extract_concepts(self, text: str, top_n: int = 50, min_length: int = 2,
                         include_fg: bool = True, progress=gr.Progress()):
        if not text.strip():
            return "❌ 请先加载文本", "", []

        progress(0, desc="提取概念...")
        concepts = self.concept_extractor.extract_concepts(
            text=text, top_n=top_n, min_length=min_length,
            include_functional_groups=include_fg
        )

        self.current_concepts = [c.to_dict() for c in concepts]
        self.current_concept_objects = concepts

        table_data = [[c.term, f"{c.score:.2f}", str(c.frequency), c.concept_type,
                       f"{c.risk_level:.2f}", f"{c.innovation_index:.2f}"] for c in concepts]

        fg_count = sum(1 for c in concepts if c.concept_type == 'functional_group')
        elem_count = sum(1 for c in concepts if c.concept_type == 'element')

        progress(1.0)
        return (f"✅ 提取 {len(concepts)} 个概念",
                f"概念: {len(concepts)} | 官能团: {fg_count} | 元素: {elem_count}",
                table_data)

    # ==================== 化学反应 ====================

    def perform_reaction(self, reaction_type: str, intensity: float = 0.5, progress=gr.Progress()):
        if not self.current_concept_objects:
            return "❌ 请先提取概念", "", []

        progress(0, desc=f"执行{reaction_type}反应...")

        try:
            reaction_fn = {
                "hydrolysis": self.concept_extractor.hydrolysis,
                "saponification": self.concept_extractor.saponification,
                "cracking": self.concept_extractor.cracking,
                "conjugation": lambda c, i: self.concept_extractor.conjugation_weighting(c, i),
            }.get(reaction_type)

            if not reaction_fn:
                return "❌ 不支持的反应类型", "", []

            result = reaction_fn(self.current_concept_objects, intensity)

            self.current_concepts = [c.to_dict() for c in result.result_concepts]
            self.current_concept_objects = result.result_concepts
            self.reaction_history.append(result.details)

            table_data = [[c.term, f"{c.score:.2f}", str(c.frequency), c.concept_type,
                           f"{c.risk_level:.2f}", f"{c.innovation_index:.2f}"]
                          for c in result.result_concepts]

            details = f"强度: {intensity:.0%}\n能量变化: {result.energy_change:.2f}\n详情: {json.dumps(result.details, ensure_ascii=False)}"
            progress(1.0)
            return result.message, details, table_data
        except Exception as e:
            return f"❌ 失败: {e}", "", []

    # ==================== 网络构建 ====================

    def build_network(self, window_size: int = 50, min_weight: float = 1.0,
                      progress=gr.Progress()) -> Tuple[str, str, List, str]:
        if not self.current_concepts:
            return "❌ 请先提取概念", "", [], ""

        progress(0, desc="构建网络...")
        graph = self.network_builder.build_network(
            concepts=self.current_concepts, text=self.current_text,
            window_size=window_size, min_weight=min_weight
        )
        self.current_graph = graph
        self.quantum_analysis_cache = None  # 清除缓存

        metrics = self.network_builder.calculate_metrics()
        viz_html = self.visualizer.create_interactive_network(graph)
        top_data = [[n, f"{v:.4f}"] for n, v in self.network_builder.get_top_nodes(10)]

        self._last_metrics_str = "\n".join([f"{k}: {v}" for k, v in metrics.to_dict().items()])
        self._last_top_nodes_str = ", ".join([n for n, _ in self.network_builder.get_top_nodes(10)])

        progress(1.0)
        return (f"✅ {graph.number_of_nodes()} 节点, {graph.number_of_edges()} 边",
                "\n".join([f"{k}: {v}" for k, v in metrics.to_dict().items()]),
                top_data, viz_html)

    def create_3d_visualization(self, progress=gr.Progress()) -> Tuple[str, str]:
        if not self.current_graph:
            return "❌ 请先构建网络", ""
        progress(0, desc="生成3D网络...")
        viz_html = self.visualizer.create_3d_network(self.current_graph)
        progress(1.0)
        return "✅ 3D网络已生成", viz_html

    # ==================== 量子化学分析 ====================

    def run_quantum_analysis(self, progress=gr.Progress()):
        """运行完整量子化学分析 v5.0"""
        if not self.current_graph:
            return ("❌ 请先构建网络",) + ("",) * 14

        progress(0.1, desc="量子化学分析中...")

        try:
            analysis = self.network_builder.get_quantum_analysis()
            if "error" in analysis:
                return (f"❌ {analysis['error']}",) + ("",) * 14

            self.quantum_analysis_cache = analysis

            progress(0.15, desc="生成卢瑟福模型...")
            rutherford_html = self.visualizer.create_rutherford_diagram(analysis.get("rutherford", {}))

            progress(0.2, desc="生成能级图...")
            energy_html = self.visualizer.create_energy_level_diagram(analysis.get("spectral", {}))

            progress(0.25, desc="生成光谱...")
            spectrum_html = self.visualizer.create_spectrum_chart(analysis.get("spectral", {}))

            progress(0.3, desc="生成势能面...")
            pes_html = self.visualizer.create_potential_energy_surface(analysis.get("potential_energy_surface", {}))

            progress(0.35, desc="生成相态分布...")
            phase_html = self.visualizer.create_phase_distribution(analysis.get("phase_transitions", {}))

            progress(0.4, desc="生成热力学图...")
            thermo_html = self.visualizer.create_thermodynamics_chart(analysis.get("thermodynamics", {}))

            # v5.0 新图表
            progress(0.5, desc="催化剂分析...")
            catalysis_html = self.visualizer.create_catalysis_chart(analysis.get("catalysis", {}))

            progress(0.55, desc="毒性分析...")
            toxicity_html = self.visualizer.create_toxicity_chart(analysis.get("toxicity", {}))

            progress(0.6, desc="衰变分析...")
            decay_html = self.visualizer.create_decay_chart(analysis.get("decay", {}))

            progress(0.65, desc="生命周期分析...")
            lifecycle_html = self.visualizer.create_lifecycle_chart(analysis.get("lifecycle", {}))

            progress(0.7, desc="动力学分析...")
            kinetics_html = self.visualizer.create_kinetics_chart(analysis.get("kinetics", {}))

            progress(0.75, desc="光谱偏移分析...")
            shift_html = self.visualizer.create_spectral_shift_chart(analysis.get("spectral_shift", {}))

            progress(0.8, desc="缺陷分析...")
            defect_html = self.visualizer.create_defect_chart(analysis.get("defects", {}))

            # 生成摘要
            summary_lines = self._build_quantum_summary(analysis)

            progress(1.0)
            summary_text = "\n".join(summary_lines)

            return (
                "✅ 量子化学分析完成 (v7.0)", summary_text,
                rutherford_html, energy_html, spectrum_html,
                pes_html, phase_html, thermo_html,
                catalysis_html, toxicity_html, decay_html,
                lifecycle_html, kinetics_html, shift_html, defect_html
            )

        except Exception as e:
            logger.error(f"量子分析失败: {e}", exc_info=True)
            return (f"❌ 分析失败: {e}",) + ("",) * 14

    def _build_quantum_summary(self, analysis: Dict) -> List[str]:
        """构建量子分析摘要"""
        lines = ["### 量子化学分析摘要 (v7.0)"]
        lines.append(f"- **原子数**: {analysis.get('atom_count', 0)}")
        lines.append(f"- **键数**: {analysis.get('bond_count', 0)}")

        ruth = analysis.get("rutherford", {})
        lines.append(f"- **核心数**: {ruth.get('nuclei_count', 0)}")
        lines.append(f"- **电子数**: {ruth.get('total_electrons', 0)}")

        spec = analysis.get("spectral", {})
        lines.append(f"- **能级**: {len(spec.get('energy_levels', {}))}")
        lines.append(f"- **跃迁线**: {spec.get('total_lines', 0)}")

        phase = analysis.get("phase_transitions", {})
        lines.append(f"- **相变数**: {phase.get('transitions_detected', 0)}")

        struct = analysis.get("structure", {})
        lines.append(f"- **结构类型**: {struct.get('type', '未知')}")

        # v5.0 新增摘要
        cat = analysis.get("catalysis", {})
        if cat:
            lines.append(f"\n#### 催化与毒性")
            lines.append(f"- **催化剂**: {cat.get('total_catalysts', 0)} 个")
        tox = analysis.get("toxicity", {})
        if tox:
            lines.append(f"- **领域健康度**: {tox.get('health_score', 1):.0%} ({tox.get('risk_level', '健康')})")
            lines.append(f"- **毒素数**: {tox.get('total_toxins', 0)}")

        dec = analysis.get("decay", {})
        if dec:
            lines.append(f"\n#### 衰变与生命周期")
            lines.append(f"- **不稳定概念**: {dec.get('unstable_count', 0)}")
            lines.append(f"- **平均稳定性**: {dec.get('avg_stability', 0):.3f}")

        lc = analysis.get("lifecycle", {})
        if lc:
            lines.append(f"- **平均活力**: {lc.get('avg_vitality', 0):.3f}")
            fossils = lc.get("fossils", [])
            if fossils:
                lines.append(f"- **化石概念**: {', '.join(fossils[:5])}")

        kin = analysis.get("kinetics", {})
        if kin:
            lines.append(f"\n#### 动力学")
            lines.append(f"- **潜在反应**: {kin.get('total_reactions', 0)}")
            lines.append(f"- **自催化**: {kin.get('autocatalytic_count', 0)}")

        shift = analysis.get("spectral_shift", {})
        if shift:
            lines.append(f"\n#### 光谱偏移")
            lines.append(f"- **领域趋势**: {shift.get('field_trend', '均衡')}")

        defects = analysis.get("defects", {})
        if defects:
            lines.append(f"\n#### 结构缺陷")
            lines.append(f"- **总缺陷**: {defects.get('total_defects', 0)}")

        emg = analysis.get("emergence", [])
        if emg:
            lines.append(f"\n#### 涌现")
            lines.append(f"- **涌现簇**: {len(emg)} 个")
            for e in emg[:3]:
                lines.append(f"  - {e.get('emergent_property', '')}: {e.get('size', 0)} 概念")

        return lines

    def run_path_integral(self, start_concept: str, max_depth: int = 5,
                          progress=gr.Progress()) -> Tuple[str, str]:
        """路径积分分析"""
        if not self.current_graph:
            return "❌ 请先构建网络", ""

        progress(0, desc="路径积分计算中...")
        try:
            result = self.network_builder.quantum_engine.run_path_integral(start_concept, max_depth)
            progress(1.0)

            if result.get("path_count", 0) == 0:
                return "⚠️ 未找到路径（请确认概念名称正确）", ""

            lines = []
            lines.append(f"### 路径积分结果")
            lines.append(f"- **总路径数**: {result['path_count']}")
            lines.append(f"- **总振幅**: {result['total_amplitude']}")
            lines.append(f"- **平均路径长度**: {result['avg_path_length']}")

            dominant = result.get("dominant_path")
            if dominant:
                lines.append(f"\n### 主导路径")
                lines.append(f"- **路径**: {' → '.join(dominant['path'][:10])}")
                lines.append(f"- **权重**: {dominant['weight']}")
                lines.append(f"- **总能量**: {dominant['total_energy']}")

            endpoints = result.get("endpoint_distribution", {})
            if endpoints:
                lines.append(f"\n### 终点概率分布")
                for name, prob in list(endpoints.items())[:10]:
                    lines.append(f"- {name}: {prob:.4f}")

            return "✅ 路径积分完成", "\n".join(lines)
        except Exception as e:
            return f"❌ 失败: {e}", ""

    # ==================== 反事实模拟 ====================

    def run_counterfactual(self, target_node: str, progress=gr.Progress()) -> Tuple[str, str]:
        """运行反事实模拟"""
        if not self.current_graph:
            return "❌ 请先构建网络", ""
        if not target_node.strip():
            return "❌ 请输入要移除的概念名称", ""

        progress(0, desc=f"模拟移除 {target_node}...")
        try:
            engine = self.network_builder.quantum_engine
            if not engine._built:
                self.network_builder.build_quantum_models()

            result = engine.run_counterfactual(target_node.strip())
            if "error" in result:
                return f"❌ {result['error']}", ""

            progress(0.5, desc="分析影响...")

            # 查找关键节点
            critical = engine.counterfactual.find_critical_nodes(self.current_graph, 10)

            lines = [f"### 反事实模拟: 移除「{target_node}」"]
            lines.append(f"- **影响程度**: {result['impact']:.1%}")
            lines.append(f"- **级联深度**: {result['cascade_depth']} 层")
            lines.append(f"- **恢复难度**: {result['recovery_difficulty']:.1%}")
            lines.append(f"- **直接影响**: {len(result['affected'])} 个概念")
            if result['affected']:
                lines.append(f"- **受影响概念**: {', '.join(result['affected'][:10])}")
            lines.append(f"\n**原始网络**: {result['original'].get('nodes', 0)} 节点, "
                        f"{result['original'].get('edges', 0)} 边, "
                        f"{result['original'].get('components', 0)} 连通分量")
            lines.append(f"**扰动后**: {result['perturbed'].get('nodes', 0)} 节点, "
                        f"{result['perturbed'].get('edges', 0)} 边, "
                        f"{result['perturbed'].get('components', 0)} 连通分量")

            if critical:
                lines.append(f"\n### 网络关键节点 TOP 10")
                for i, c in enumerate(critical):
                    lines.append(f"{i+1}. **{c['node']}** (关键度: {c['criticality']:.4f})")

            progress(1.0)
            return "✅ 反事实模拟完成", "\n".join(lines)
        except Exception as e:
            logger.error(f"反事实模拟失败: {e}", exc_info=True)
            return f"❌ 失败: {e}", ""

    # ==================== AI分析 ====================

    def analyze_with_ollama(self, model_name: str, analysis_type: str,
                            custom_prompt: str = "", progress=gr.Progress()) -> Tuple[str, str]:
        if not self.current_text:
            return "❌ 请先加载文本", ""
        if not model_name:
            return "❌ 请选择模型", ""

        progress(0, desc=f"调用 {model_name}...")

        try:
            if custom_prompt.strip():
                result = self.ollama_client.generate(
                    model=model_name, prompt=custom_prompt.strip(),
                    options={"temperature": 0.4, "num_predict": 3000}
                )
                if result.get("success"):
                    return "✅ 完成（自定义提示）", result.get("response", "")
                else:
                    return "❌ 调用失败", result.get("error", "未知错误")

            if analysis_type == "概念分析":
                result = self.ollama_analyzer.analyze_concepts(self.current_text, model_name)
                if "error" in result:
                    return f"❌ {result['error']}", ""
                if result.get("parsed"):
                    lines = []
                    if "concepts" in result:
                        lines.append("### 关键概念\n" + "\n".join(f"- {c}" for c in result["concepts"][:15]))
                    if "functional_groups" in result:
                        lines.append("\n### 官能团\n" + "\n".join(f"- {fg}" for fg in result["functional_groups"]))
                    if "reactions" in result:
                        lines.append("\n### 反应\n" + "\n".join(f"- {r}" for r in result["reactions"]))
                    if "summary" in result:
                        lines.append(f"\n### 摘要\n{result['summary']}")
                    output = "\n".join(lines)
                else:
                    output = result.get("raw_response", "")

            elif analysis_type == "量子化学解读":
                # 将量子分析结果发送给AI解读
                qa = self.quantum_analysis_cache or {}
                qa_summary = json.dumps({
                    "atom_count": qa.get("atom_count", 0),
                    "bond_count": qa.get("bond_count", 0),
                    "structure": qa.get("structure", {}),
                    "phase": qa.get("phase_transitions", {}),
                    "thermodynamics": qa.get("thermodynamics", {}),
                }, ensure_ascii=False, indent=2)

                prompt = f"""请用中文对以下学术概念网络的量子化学分析结果进行深度解读。
重点关注：
1. 网络结构类型说明了什么？
2. 哪些概念处于过渡态（高风险/高创新）？
3. 相变现象意味着什么学术趋势？
4. 自由能最小化路径揭示了什么研究方向？

分析数据：
{qa_summary}

原文前2000字：
{self.current_text[:2000]}"""

                result = self.ollama_client.generate(
                    model=model_name, prompt=prompt,
                    options={"temperature": 0.5, "num_predict": 2000}
                )
                if result.get("success"):
                    output = result.get("response", "")
                else:
                    return "❌ 调用失败", result.get("error", "")
            else:
                output = self.ollama_analyzer.summarize(self.current_text, model_name, 300)

            progress(1.0)
            return "✅ 完成", output
        except Exception as e:
            logger.error(f"Ollama分析失败: {e}", exc_info=True)
            return f"❌ 失败: {e}", ""

    # ==================== 导出 ====================

    def export_network(self, export_format: str, progress=gr.Progress()) -> Tuple[str, Optional[str]]:
        if self.current_graph is None:
            return "❌ 请先构建网络", None

        try:
            progress(0, desc=f"导出 {export_format}...")
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")

            if export_format == "GraphML":
                path = str(self.temp_dir / f"network_{ts}.graphml")
                self.visualizer.export_to_graphml(self.current_graph, path)
            elif export_format == "JSON":
                path = str(self.temp_dir / f"network_{ts}.json")
                self.visualizer.export_to_json(self.current_graph, path)
            elif export_format == "CSV (节点+边)":
                np_, ep = str(self.temp_dir / f"nodes_{ts}.csv"), str(self.temp_dir / f"edges_{ts}.csv")
                self.visualizer.export_to_csv(self.current_graph, np_, ep)
                path = str(self.temp_dir / f"csv_{ts}.zip")
                with zipfile.ZipFile(path, 'w') as zf:
                    zf.write(np_, os.path.basename(np_))
                    zf.write(ep, os.path.basename(ep))
                os.remove(np_); os.remove(ep)
            elif export_format == "PNG":
                path = str(self.temp_dir / f"network_{ts}.png")
                self.visualizer.create_static_plot(self.current_graph, path)
            elif export_format == "量子分析报告 (JSON)":
                path = str(self.temp_dir / f"quantum_report_{ts}.json")
                report = self.quantum_analysis_cache or self.network_builder.get_quantum_analysis()
                with open(path, 'w', encoding='utf-8') as f:
                    json.dump(report, f, ensure_ascii=False, indent=2, default=str)
            else:
                return f"❌ 不支持: {export_format}", None

            progress(1.0)
            size = Path(path).stat().st_size
            return f"✅ 导出成功 ({size/1024:.1f}KB)", path
        except Exception as e:
            return f"❌ 失败: {e}", None

    # ==================== AI Runtime (APL + Ollama) ====================

    @property
    def ai_rt(self):
        if not hasattr(self, '_ai_rt') or self._ai_rt is None:
            from ai_runtime import AIRuntime
            self._ai_rt = AIRuntime(self.ollama_client)
        return self._ai_rt

    def configure_apl(self, base_url: str, api_key: str, model: str) -> str:
        return self.ai_rt.configure_apl(base_url, api_key, model)

    def get_ai_status(self) -> Tuple[str, List[str]]:
        """获取统一AI状态（包含APL + Ollama）"""
        st = self.ai_rt.get_status()
        parts = []
        if st["ollama_available"]:
            parts.append(f"Ollama ✅ ({len(st['ollama_models'])})")
        else:
            parts.append("Ollama ❌")
        if st["apl_configured"]:
            parts.append(f"APL {'✅' if st['apl_available'] else '⚠️'} ({st['apl_model']})")
        else:
            parts.append("APL —")
        status_str = " | ".join(parts)
        models = self.ai_rt.get_all_models()
        return status_str, models

    # ==================== ARE (Academic Reaction Engine) ====================

    @property
    def are_engine(self):
        if not hasattr(self, '_are') or self._are is None:
            from are_engine import AcademicReactionEngine
            self._are = AcademicReactionEngine()
        return self._are

    def _bind_are(self):
        if self.current_graph and self.current_concepts:
            self.are_engine.bind_data(self.current_graph, self.current_concepts)
            return True
        return False

    def are_run_ablation(self, target, progress=gr.Progress()):
        if not self._bind_are(): return "❌ 请先构建网络", "", ""
        if not target.strip(): return "❌ 请输入概念名称", "", ""
        progress(0.2); r = self.are_engine.concept_ablation(target.strip())
        if r.ai_context.startswith("ERROR"): return f"❌ {r.ai_context}", "", ""
        lines = [f"### {bilingual('概念剥离','Ablation')}: {target}"]
        for k, v in r.metric_changes.items():
            lines.append(f"- **{k}**: {v['original']} → {v['ablated']} ({v['delta']:+.4f})")
        lines.append(f"- {bilingual('稳定性','Stability')}: {r.stability_change:+.4f}")
        lines.append(f"- {bilingual('共轭断裂','Conjugation broken')}: {'⚠️' if r.conjugation_broken else '✅'}")
        lines.append(f"- {bilingual('芳香坍塌','Aromatic collapse')}: {'⚠️' if r.aromatic_collapsed else '✅'}")
        if r.new_centers: lines.append(f"- {bilingual('新中心','New centers')}: {', '.join(r.new_centers[:5])}")
        progress(1.0); return "✅", "\n".join(lines), r.ai_context

    def are_run_catalysis(self, cat_name, progress=gr.Progress()):
        if not self._bind_are(): return "❌ 请先构建网络", "", ""
        if not cat_name.strip(): return "❌ 请输入催化概念", "", ""
        progress(0.2); r = self.are_engine.concept_catalysis(cat_name.strip())
        if r.ai_context.startswith("ERROR"): return f"❌ {r.ai_context}", "", ""
        lines = [f"### {bilingual('催化实验','Catalysis')}: {cat_name}"]
        lines.append(f"- {bilingual('融合速度变化','Fusion speed Δ')}: {r.fusion_speed_change:+.1%}")
        lines.append(f"- {bilingual('共轭概率变化','Conjugation prob Δ')}: {r.conjugation_probability_change:+.1%}")
        el = r.energy_landscape
        lines.append(f"- {bilingual('激活能降低','Ea reduction')}: {el.get('Ea_reduction',0):.1%}")
        if r.affected_pairs:
            lines.append(f"\n#### {bilingual('可催化对','Catalyzable pairs')}")
            for p in r.affected_pairs[:6]:
                lines.append(f"- {p['source']} ↔ {p['target']} (Ea={p['Ea']:.3f})")
        progress(1.0); return "✅", "\n".join(lines), r.ai_context

    def are_run_phase(self, res, cit, div, progress=gr.Progress()):
        if not self._bind_are(): return "❌ 请先构建网络", "", ""
        progress(0.2); r = self.are_engine.phase_transition(res, cit, div)
        if r.ai_context.startswith("ERROR"): return f"❌ {r.ai_context}", "", ""
        pre = r.pre_transition; post = r.post_transition
        lines = [f"### {bilingual('相变模拟','Phase Transition')}"]
        lines.append(f"- {bilingual('当前','Current')}: {pre.get('phase','?')}")
        lines.append(f"- {bilingual('模拟后','Simulated')}: {post.get('phase','?')}")
        lines.append(f"- {bilingual('相变','Transition')}: {'⚡' if r.transition_detected else '—'} {post.get('transition','')}")
        lines.append(f"- {bilingual('节点分布','Distribution')}: {r.phase_distribution}")
        progress(1.0); return "✅", "\n".join(lines), r.ai_context

    def are_run_toxicity(self, steps=20, progress=gr.Progress()):
        if not self._bind_are(): return "❌ 请先构建网络", "", ""
        progress(0.2); r = self.are_engine.structural_toxicity(int(steps))
        if r.ai_context.startswith("ERROR"): return f"❌ {r.ai_context}", "", ""
        lines = [f"### {bilingual('毒性模拟','Toxicity Simulation')}"]
        for tn in r.toxic_nodes[:6]:
            lines.append(f"- **{tn['name']}**: tox={tn['toxicity']:.4f}")
        if r.entropy_trajectory:
            lines.append(f"- {bilingual('熵','Entropy')}: {r.entropy_trajectory[0]:.4f} → {r.entropy_trajectory[-1]:.4f}")
        if r.innovation_trajectory:
            lines.append(f"- {bilingual('创新','Innovation')}: {r.innovation_trajectory[0]:.4f} → {r.innovation_trajectory[-1]:.4f}")
        risk_e = "🟢" if r.collapse_risk<0.3 else "🟡" if r.collapse_risk<0.7 else "🔴"
        lines.append(f"- {bilingual('崩塌风险','Collapse risk')}: {risk_e} {r.collapse_risk:.1%}")
        progress(1.0); return "✅", "\n".join(lines), r.ai_context

    def are_ai(self, ctx, model=""):
        if not ctx: return bilingual("❌ 无数据","❌ No data")
        prompt = (f"You are an academic network structure analyst. Analyze the following ARE experiment result.\n"
                  f"Only provide structural explanation, causal attribution, and risk description. "
                  f"Do NOT make value judgments.\n\nData:\n{ctx}")
        result = self.global_ai.call(prompt, model=model, max_tokens=2000)
        return result.to_display()

    # ==================== ACL (Advanced Chemistry Layer) ====================

    @property
    def acl_engine(self):
        if not hasattr(self, '_acl') or self._acl is None:
            from acl_engine import AdvancedChemistryLayer
            self._acl = AdvancedChemistryLayer()
        return self._acl

    def acl_set_enabled(self, val):
        self.acl_engine.set_enabled(val)
        if val and self.current_graph and self.current_concepts:
            self.acl_engine.bind_data(self.current_graph, self.current_concepts)

    def acl_run(self, progress=gr.Progress()):
        if not self.acl_engine.enabled:
            return bilingual("❌ ACL 未启用","❌ ACL not enabled"), ""
        if not self.current_graph:
            return bilingual("❌ 请先构建网络","❌ Build network first"), ""
        self.acl_engine.bind_data(self.current_graph, self.current_concepts)
        progress(0.3); analysis = self.acl_engine.run_full_analysis()
        if "error" in analysis:
            return f"❌ {analysis['error']}", ""
        progress(0.8); report = self.acl_engine.format_report(analysis)
        progress(1.0); return "✅", report

    def acl_ai(self, report, model=""):
        if not report: return bilingual("❌ 请先运行ACL","❌ Run ACL first")
        prompt = (f"Analyze this Advanced Chemistry Layer report. Explain the structural meaning "
                  f"of orbitals, electron density, coordination geometry, spin states, and transitions "
                  f"in the context of an academic concept network. Only explain, no value judgments.\n\n{report}")
        result = self.global_ai.call(prompt, model=model, max_tokens=2000)
        return result.to_display()

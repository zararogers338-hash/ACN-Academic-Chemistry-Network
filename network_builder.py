"""
ACN v4.0 - Enhanced Network Builder
增强网络构建器：
- 滑动窗口共现统计
- 键类型自动推断
- 量子化学引擎集成
- 反应后网络重建
"""

import re
import logging
from typing import Dict, List, Tuple, Optional
from collections import defaultdict, Counter
from dataclasses import dataclass, field

import networkx as nx
import numpy as np

from quantum_models import (
    QuantumChemistryEngine, AcademicAtom, ChemicalBond, BondType
)

logger = logging.getLogger(__name__)


@dataclass
class EdgeWeight:
    """边权重"""
    co_occurrence: int = 0
    proximity_score: float = 0.0
    semantic_score: float = 0.0
    total_weight: float = 0.0

    def calculate_total(self):
        self.total_weight = (
            self.co_occurrence * 0.5 +
            self.proximity_score * 0.3 +
            self.semantic_score * 0.2
        )
        return self.total_weight


@dataclass
class NetworkMetrics:
    """网络指标"""
    node_count: int = 0
    edge_count: int = 0
    density: float = 0.0
    avg_degree: float = 0.0
    clustering_coefficient: float = 0.0
    components: int = 0
    diameter: Optional[int] = None
    modularity: float = 0.0

    def to_dict(self) -> Dict:
        return {
            "节点数": self.node_count,
            "边数": self.edge_count,
            "网络密度": round(self.density, 4),
            "平均度": round(self.avg_degree, 2),
            "聚类系数": round(self.clustering_coefficient, 4),
            "连通分量": self.components,
            "网络直径": self.diameter if self.diameter else "N/A",
            "模块度": round(self.modularity, 4) if self.modularity else "N/A",
        }


class EnhancedNetworkBuilder:
    """增强网络构建器 v4"""

    def __init__(self):
        self.graph = nx.Graph()
        self.concept_positions = {}
        self.functional_groups = set()
        self._last_build_params = {}
        self.quantum_engine = QuantumChemistryEngine()
        self._edges_data = []  # 存储边数据用于量子引擎

    def build_network(self, concepts: List[Dict], text: str,
                      window_size: int = 50, min_weight: float = 1.0) -> nx.Graph:
        """构建概念网络"""
        self.graph = nx.Graph()
        self.concept_positions = {}
        self.functional_groups = set()
        self._edges_data = []

        if not concepts:
            logger.warning("概念列表为空")
            return self.graph

        logger.info(f"构建网络: {len(concepts)} 概念, 窗口={window_size}, 最小权重={min_weight}")
        self._last_build_params = {
            "window_size": window_size, "min_weight": min_weight,
            "concept_count": len(concepts)
        }

        self._add_nodes(concepts)
        self._find_concept_positions(concepts, text)
        edges = self._calculate_edge_weights(concepts, text, window_size)

        for (source, target), weight_obj in edges.items():
            weight_obj.calculate_total()
            if weight_obj.total_weight >= min_weight:
                self.graph.add_edge(
                    source, target,
                    weight=weight_obj.total_weight,
                    co_occurrence=weight_obj.co_occurrence,
                    proximity=weight_obj.proximity_score,
                    semantic=weight_obj.semantic_score
                )
                self._edges_data.append({
                    "source": source, "target": target,
                    "weight": weight_obj.total_weight
                })

        logger.info(f"网络完成: {self.graph.number_of_nodes()} 节点, {self.graph.number_of_edges()} 边")
        return self.graph

    def rebuild_from_reaction(self, concepts: List[Dict], text: str,
                               reaction_type: str = "hydrolysis") -> nx.Graph:
        """反应后重建网络"""
        params = self._last_build_params.copy()
        if reaction_type == "hydrolysis":
            params["window_size"] = int(params.get("window_size", 50) * 1.5)
            params["min_weight"] = params.get("min_weight", 1.0) * 0.7
        elif reaction_type == "saponification":
            params["window_size"] = int(params.get("window_size", 50) * 0.7)
            params["min_weight"] = params.get("min_weight", 1.0) * 1.3
        elif reaction_type == "cracking":
            params["window_size"] = int(params.get("window_size", 50) * 2.0)
            params["min_weight"] = params.get("min_weight", 1.0) * 0.5

        return self.build_network(
            concepts=concepts, text=text,
            window_size=params.get("window_size", 50),
            min_weight=params.get("min_weight", 1.0)
        )

    def _add_nodes(self, concepts: List[Dict]):
        for c in concepts:
            term = c.get("term", "")
            if not term:
                continue
            node_type = c.get("type", "general")
            if node_type == "functional_group":
                self.functional_groups.add(term)
            self.graph.add_node(
                term,
                score=c.get("score", 0.0),
                frequency=c.get("frequency", 0),
                node_type=node_type,
                is_functional_group=(node_type == "functional_group"),
                source_doc=c.get("source_doc", ""),
                risk_level=c.get("risk_level", 0.0),
                innovation_index=c.get("innovation_index", 0.0),
                element_mapping=c.get("element_mapping", ""),
                functional_group=c.get("functional_group", "")
            )

    def _find_concept_positions(self, concepts: List[Dict], text: str):
        self.concept_positions = defaultdict(list)
        for c in concepts:
            term = c.get("term", "")
            if not term:
                continue
            try:
                for match in re.finditer(re.escape(term), text, re.IGNORECASE):
                    self.concept_positions[term].append(match.start())
            except Exception as e:
                logger.warning(f"查找位置失败 '{term}': {e}")

    def _calculate_edge_weights(self, concepts, text, window_size):
        edges = defaultdict(EdgeWeight)
        positions = []
        for term, pos_list in self.concept_positions.items():
            for pos in pos_list:
                positions.append((term, pos))
        positions.sort(key=lambda x: x[1])

        if not positions:
            return edges

        for i, (term1, pos1) in enumerate(positions):
            window_end = pos1 + window_size
            j = i + 1
            while j < len(positions) and positions[j][1] <= window_end:
                term2, pos2 = positions[j]
                if term1 != term2:
                    edge_key = tuple(sorted([term1, term2]))
                    edges[edge_key].co_occurrence += 1
                    dist = abs(pos1 - pos2)
                    edges[edge_key].proximity_score += (1 / (dist + 1)) * 10
                    edges[edge_key].semantic_score += self._semantic_score(term1, term2)
                j += 1
        return edges

    def _semantic_score(self, term1: str, term2: str) -> float:
        if term1 not in self.graph.nodes or term2 not in self.graph.nodes:
            return 1.0
        t1 = self.graph.nodes[term1].get("node_type", "general")
        t2 = self.graph.nodes[term2].get("node_type", "general")
        similarity = {
            ("functional_group", "functional_group"): 3.0,
            ("element", "element"): 2.5,
            ("functional_group", "element"): 2.0,
            ("element", "functional_group"): 2.0,
            ("functional_group", "general"): 1.5,
            ("general", "functional_group"): 1.5,
            ("element", "general"): 1.5,
            ("general", "element"): 1.5,
            ("general", "general"): 1.0,
        }
        return similarity.get((t1, t2), 1.0)

    def calculate_metrics(self) -> NetworkMetrics:
        metrics = NetworkMetrics()
        if self.graph.number_of_nodes() == 0:
            return metrics
        metrics.node_count = self.graph.number_of_nodes()
        metrics.edge_count = self.graph.number_of_edges()
        metrics.density = nx.density(self.graph)
        degrees = [d for n, d in self.graph.degree()]
        metrics.avg_degree = np.mean(degrees) if degrees else 0
        try:
            metrics.clustering_coefficient = nx.average_clustering(self.graph)
        except:
            pass
        metrics.components = nx.number_connected_components(self.graph)
        if nx.is_connected(self.graph) and self.graph.number_of_nodes() > 1:
            try:
                metrics.diameter = nx.diameter(self.graph)
            except:
                pass
        # 模块度
        try:
            from networkx.algorithms.community import greedy_modularity_communities
            communities = greedy_modularity_communities(self.graph)
            metrics.modularity = nx.community.modularity(self.graph, communities)
        except:
            pass
        return metrics

    def get_top_nodes(self, n: int = 10, metric: str = "degree") -> List[Tuple[str, float]]:
        if self.graph.number_of_nodes() == 0:
            return []
        try:
            centrality_fn = {
                "degree": nx.degree_centrality,
                "betweenness": nx.betweenness_centrality,
                "closeness": nx.closeness_centrality,
            }.get(metric, nx.degree_centrality)
            centrality = centrality_fn(self.graph)
            return sorted(centrality.items(), key=lambda x: x[1], reverse=True)[:n]
        except Exception as e:
            logger.error(f"计算中心性失败: {e}")
            return []

    def build_quantum_models(self, concepts: List[Dict] = None):
        """手动触发量子化学模型构建（仅在量子分析Tab时调用）"""
        if concepts is None:
            # 从图节点重建concepts
            concepts = []
            for n, d in self.graph.nodes(data=True):
                concepts.append({
                    "term": n, "score": d.get("score", 0),
                    "frequency": d.get("frequency", 0),
                    "type": d.get("node_type", "general"),
                    "source_doc": d.get("source_doc", ""),
                })
        self.quantum_engine.build_from_concepts(concepts, self._edges_data, self.graph)

    def get_quantum_analysis(self) -> Dict:
        """获取量子化学分析结果（自动构建如未构建）"""
        try:
            if not self.quantum_engine._built:
                self.build_quantum_models()
            return self.quantum_engine.get_full_analysis()
        except Exception as e:
            logger.error(f"量子分析失败: {e}")
            return {"error": str(e)}

    def get_subgraph(self, nodes: List[str]) -> nx.Graph:
        return self.graph.subgraph(nodes).copy()

    def get_neighbors(self, node: str, depth: int = 1) -> List[str]:
        if node not in self.graph:
            return []
        neighbors = set()
        current_level = {node}
        for _ in range(depth):
            next_level = set()
            for n in current_level:
                next_level.update(self.graph.neighbors(n))
            neighbors.update(next_level)
            current_level = next_level
        neighbors.discard(node)
        return list(neighbors)

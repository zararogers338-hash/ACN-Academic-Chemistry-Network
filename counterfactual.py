"""
ACN v5.0 - Counterfactual Simulation Module
反事实模拟与结构扰动系统

节点删除实验：移除概念观察网络变化
结构扰动：修改键/权重观察稳定性
红移/蓝移：研究重心迁移方向
手性检测：镜像不等价的理论路径
缺陷分析：理论矛盾、未解问题、空位
"""

import math
import logging
import copy
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from collections import Counter, defaultdict
import numpy as np

logger = logging.getLogger(__name__)


# ============================================================
# 数据结构
# ============================================================

@dataclass
class PerturbationResult:
    """扰动结果"""
    perturbation_type: str          # node_removal / edge_removal / weight_change
    target: str                     # 被扰动的目标
    original_metrics: Dict = field(default_factory=dict)
    perturbed_metrics: Dict = field(default_factory=dict)
    impact_score: float = 0.0       # 影响程度 (0-1)
    affected_nodes: List[str] = field(default_factory=list)
    cascade_depth: int = 0          # 级联影响深度
    recovery_difficulty: float = 0.0  # 恢复难度 (0-1)
    description: str = ""


@dataclass
class SpectralShift:
    """光谱偏移（红移/蓝移）"""
    concept_name: str
    shift_type: str = "none"        # redshift / blueshift / none
    shift_magnitude: float = 0.0    # 偏移量
    original_wavelength: float = 500.0
    shifted_wavelength: float = 500.0
    cause: str = ""
    direction: str = ""             # 向应用/向理论

    @property
    def is_significant(self) -> bool:
        return abs(self.shift_magnitude) > 20


@dataclass
class ChiralPair:
    """手性对"""
    concept_a: str
    concept_b: str
    chirality_score: float = 0.0    # 手性度（不对称程度）
    shared_neighbors: List[str] = field(default_factory=list)
    unique_a: List[str] = field(default_factory=list)
    unique_b: List[str] = field(default_factory=list)
    description: str = ""

    @property
    def is_enantiomeric(self) -> bool:
        """是否为对映体（高度不对称）"""
        return self.chirality_score > 0.5


@dataclass
class StructuralDefect:
    """结构缺陷"""
    defect_type: str               # vacancy / dislocation / interstitial / grain_boundary
    location: str                  # 缺陷位置（概念名称）
    severity: float = 0.0         # 严重程度 (0-1)
    affected_region: List[str] = field(default_factory=list)
    description: str = ""
    remediation: str = ""         # 修复建议


DEFECT_TYPES = {
    "vacancy": {"cn": "空位缺陷", "desc": "理论体系中缺失的关键概念"},
    "dislocation": {"cn": "位错缺陷", "desc": "概念连接方向错误或矛盾"},
    "interstitial": {"cn": "间隙缺陷", "desc": "不属于当前体系的外来概念"},
    "grain_boundary": {"cn": "晶界缺陷", "desc": "不同理论子体系之间的不兼容边界"},
}


# ============================================================
# 反事实模拟引擎
# ============================================================

class CounterfactualEngine:
    """反事实模拟引擎"""

    def __init__(self):
        self.perturbation_results: List[PerturbationResult] = []

    def simulate_node_removal(self, graph, target_node: str) -> PerturbationResult:
        """模拟删除节点"""
        import networkx as nx
        if target_node not in graph:
            return PerturbationResult(
                perturbation_type="node_removal", target=target_node,
                description=f"节点 {target_node} 不存在于网络中"
            )

        # 原始指标
        orig = self._compute_metrics(graph)

        # 移除节点
        perturbed = graph.copy()
        neighbors = list(perturbed.neighbors(target_node))
        perturbed.remove_node(target_node)

        # 扰动后指标
        pert = self._compute_metrics(perturbed)

        # 计算影响
        impact = self._calculate_impact(orig, pert)

        # 级联分析
        cascade = self._analyze_cascade(graph, target_node, neighbors)

        result = PerturbationResult(
            perturbation_type="node_removal",
            target=target_node,
            original_metrics=orig,
            perturbed_metrics=pert,
            impact_score=round(impact, 3),
            affected_nodes=neighbors,
            cascade_depth=cascade["depth"],
            recovery_difficulty=round(min(1.0, impact * 1.5), 3),
            description=f"移除 {target_node}: 影响 {len(neighbors)} 个直接邻居, "
                        f"网络连通性变化 {cascade['component_change']}"
        )
        self.perturbation_results.append(result)
        return result

    def simulate_batch_removal(self, graph, targets: List[str]) -> List[PerturbationResult]:
        """批量节点移除实验"""
        results = []
        for target in targets:
            if target in graph:
                result = self.simulate_node_removal(graph, target)
                results.append(result)
        # 按影响排序
        results.sort(key=lambda r: r.impact_score, reverse=True)
        return results

    def find_critical_nodes(self, graph, top_n: int = 10) -> List[Dict]:
        """找到网络中最关键的节点（移除后影响最大）"""
        import networkx as nx
        if graph.number_of_nodes() == 0:
            return []

        # 使用多种中心性指标
        try:
            degree_c = nx.degree_centrality(graph)
            between_c = nx.betweenness_centrality(graph)
            close_c = nx.closeness_centrality(graph)
        except Exception:
            degree_c = {n: 0 for n in graph.nodes()}
            between_c = degree_c.copy()
            close_c = degree_c.copy()

        # 综合评分
        critical = []
        for node in graph.nodes():
            score = (degree_c.get(node, 0) * 0.3 +
                    between_c.get(node, 0) * 0.5 +
                    close_c.get(node, 0) * 0.2)
            critical.append({
                "node": node,
                "criticality": round(score, 4),
                "degree": degree_c.get(node, 0),
                "betweenness": round(between_c.get(node, 0), 4),
                "closeness": round(close_c.get(node, 0), 4),
            })

        critical.sort(key=lambda x: x["criticality"], reverse=True)
        return critical[:top_n]

    def _compute_metrics(self, graph) -> Dict:
        import networkx as nx
        n = graph.number_of_nodes()
        e = graph.number_of_edges()
        if n == 0:
            return {"nodes": 0, "edges": 0, "density": 0, "components": 0, "avg_degree": 0}
        return {
            "nodes": n, "edges": e,
            "density": round(nx.density(graph), 4),
            "components": nx.number_connected_components(graph),
            "avg_degree": round(sum(d for _, d in graph.degree()) / n, 2),
            "clustering": round(nx.average_clustering(graph), 4) if n > 1 else 0
        }

    def _calculate_impact(self, orig, pert) -> float:
        if orig["nodes"] == 0:
            return 0
        factors = []
        # 连通性变化
        if orig["components"] > 0:
            comp_change = (pert["components"] - orig["components"]) / orig["components"]
            factors.append(min(1, abs(comp_change)))
        # 密度变化
        if orig["density"] > 0:
            dens_change = abs(pert["density"] - orig["density"]) / orig["density"]
            factors.append(min(1, dens_change))
        # 聚类系数变化
        if orig.get("clustering", 0) > 0:
            clust_change = abs(pert.get("clustering", 0) - orig["clustering"]) / orig["clustering"]
            factors.append(min(1, clust_change))
        return np.mean(factors) if factors else 0

    def _analyze_cascade(self, graph, removed, neighbors) -> Dict:
        import networkx as nx
        orig_comp = nx.number_connected_components(graph)
        perturbed = graph.copy()
        perturbed.remove_node(removed)
        new_comp = nx.number_connected_components(perturbed)

        # BFS计算影响深度
        depth = 0
        visited = set(neighbors)
        current = set(neighbors)
        for _ in range(5):
            next_level = set()
            for n in current:
                if n in graph:
                    for nb in graph.neighbors(n):
                        if nb not in visited and nb != removed:
                            next_level.add(nb)
            if not next_level:
                break
            visited.update(next_level)
            current = next_level
            depth += 1

        return {"depth": depth, "component_change": new_comp - orig_comp,
                "affected_total": len(visited)}


# ============================================================
# 光谱偏移分析（红移/蓝移）
# ============================================================

class SpectralShiftAnalyzer:
    """光谱偏移分析器"""

    def __init__(self):
        self.shifts: List[SpectralShift] = []

    def analyze_shifts(self, atoms, bonds, spectral_data: Dict = None) -> List[SpectralShift]:
        """分析研究重心偏移"""
        self.shifts = []
        if not atoms:
            return []

        connectivity = Counter()
        neighbor_types = defaultdict(list)
        for bond in bonds:
            connectivity[bond.atom1] += 1
            connectivity[bond.atom2] += 1
            a2_type = next((a.concept_type for a in atoms if a.name == bond.atom2), "general")
            a1_type = next((a.concept_type for a in atoms if a.name == bond.atom1), "general")
            neighbor_types[bond.atom1].append(a2_type)
            neighbor_types[bond.atom2].append(a1_type)

        mean_score = np.mean([a.score for a in atoms]) if atoms else 0

        for atom in atoms:
            ntypes = neighbor_types.get(atom.name, [])
            # 计算偏移方向
            # 红移（→红外=应用/产业）：连接到多应用型概念
            # 蓝移（→紫外=理论/前沿）：连接到多理论型概念
            applied_count = sum(1 for t in ntypes if t in ("element", "functional_group"))
            theory_count = sum(1 for t in ntypes if t == "general")

            base_wavelength = 500.0  # 中性起点
            if atom.concept_type == "functional_group":
                base_wavelength = 600  # 偏应用
            elif atom.concept_type == "element":
                base_wavelength = 550

            shift = 0.0
            if applied_count > theory_count:
                shift = (applied_count - theory_count) * 20  # 红移
            elif theory_count > applied_count:
                shift = -(theory_count - applied_count) * 20  # 蓝移

            # 高分高频 = 蓝移（前沿热点）
            if atom.score > mean_score * 1.5:
                shift -= 30

            shifted = base_wavelength + shift
            shift_type = "redshift" if shift > 10 else ("blueshift" if shift < -10 else "none")

            self.shifts.append(SpectralShift(
                concept_name=atom.name,
                shift_type=shift_type,
                shift_magnitude=round(shift, 1),
                original_wavelength=round(base_wavelength, 1),
                shifted_wavelength=round(shifted, 1),
                cause="应用化趋势" if shift > 0 else "理论前沿化" if shift < 0 else "稳定",
                direction="→ 应用/产业" if shift > 0 else "→ 理论/前沿" if shift < 0 else "不变"
            ))

        self.shifts.sort(key=lambda s: abs(s.shift_magnitude), reverse=True)
        return self.shifts

    def get_summary(self) -> Dict:
        red = [s for s in self.shifts if s.shift_type == "redshift"]
        blue = [s for s in self.shifts if s.shift_type == "blueshift"]
        return {
            "total_analyzed": len(self.shifts),
            "redshift_count": len(red),
            "blueshift_count": len(blue),
            "neutral_count": len(self.shifts) - len(red) - len(blue),
            "avg_shift": round(np.mean([s.shift_magnitude for s in self.shifts]), 1) if self.shifts else 0,
            "field_trend": "应用化（整体红移）" if len(red) > len(blue) * 1.5
                          else "理论前沿化（整体蓝移）" if len(blue) > len(red) * 1.5
                          else "均衡发展",
            "most_shifted": [
                {"name": s.concept_name, "type": s.shift_type,
                 "magnitude": s.shift_magnitude, "direction": s.direction}
                for s in self.shifts[:8] if s.is_significant
            ]
        }


# ============================================================
# 手性检测分析
# ============================================================

class ChiralityAnalyzer:
    """手性结构检测器"""

    def __init__(self):
        self.chiral_pairs: List[ChiralPair] = []

    def detect_chirality(self, atoms, bonds) -> List[ChiralPair]:
        """检测手性对（结构相似但不可互换的概念对）"""
        self.chiral_pairs = []
        if len(atoms) < 2:
            return []

        adj = defaultdict(set)
        for bond in bonds:
            adj[bond.atom1].add(bond.atom2)
            adj[bond.atom2].add(bond.atom1)

        atom_map = {a.name: a for a in atoms}
        checked = set()

        for a in atoms:
            for b in atoms:
                if a.name >= b.name:
                    continue
                pair_key = (a.name, b.name)
                if pair_key in checked:
                    continue
                checked.add(pair_key)

                n_a = adj.get(a.name, set())
                n_b = adj.get(b.name, set())
                shared = n_a & n_b
                unique_a = n_a - n_b - {b.name}
                unique_b = n_b - n_a - {a.name}

                # 手性条件：共享邻居 + 各自独有邻居 + 能量相近
                if len(shared) >= 1 and len(unique_a) >= 1 and len(unique_b) >= 1:
                    energy_diff = abs(a.total_energy - b.total_energy)
                    max_energy = max(a.total_energy, b.total_energy)
                    if max_energy > 0 and energy_diff / max_energy < 0.3:
                        # 计算手性度
                        asymmetry = abs(len(unique_a) - len(unique_b)) / max(1, len(unique_a) + len(unique_b))
                        overlap = len(shared) / max(1, len(n_a | n_b))
                        chirality = (1 - overlap) * 0.5 + asymmetry * 0.5

                        if chirality > 0.2:
                            self.chiral_pairs.append(ChiralPair(
                                concept_a=a.name,
                                concept_b=b.name,
                                chirality_score=round(chirality, 3),
                                shared_neighbors=list(shared)[:10],
                                unique_a=list(unique_a)[:10],
                                unique_b=list(unique_b)[:10],
                                description=f"手性对: {a.name}与{b.name}结构相似但不可镜像映射"
                            ))

            if len(self.chiral_pairs) >= 20:
                break

        self.chiral_pairs.sort(key=lambda p: p.chirality_score, reverse=True)
        return self.chiral_pairs

    def get_summary(self) -> Dict:
        return {
            "total_pairs": len(self.chiral_pairs),
            "enantiomeric_pairs": sum(1 for p in self.chiral_pairs if p.is_enantiomeric),
            "top_pairs": [
                {"a": p.concept_a, "b": p.concept_b,
                 "chirality": p.chirality_score,
                 "shared": len(p.shared_neighbors),
                 "enantiomeric": p.is_enantiomeric}
                for p in self.chiral_pairs[:10]
            ]
        }


# ============================================================
# 缺陷分析引擎
# ============================================================

class DefectAnalyzer:
    """结构缺陷分析器"""

    def __init__(self):
        self.defects: List[StructuralDefect] = []

    def analyze_defects(self, atoms, bonds, graph=None) -> List[StructuralDefect]:
        """分析结构缺陷"""
        self.defects = []
        if not atoms:
            return []

        adj = defaultdict(set)
        for bond in bonds:
            adj[bond.atom1].add(bond.atom2)
            adj[bond.atom2].add(bond.atom1)

        connectivity = {a.name: len(adj.get(a.name, set())) for a in atoms}
        mean_conn = np.mean(list(connectivity.values())) if connectivity else 0
        scores = {a.name: a.score for a in atoms}
        types = {a.name: a.concept_type for a in atoms}

        # 1. 空位缺陷：高连接节点的邻居中存在"断裂"
        for atom in atoms:
            if connectivity.get(atom.name, 0) >= 3:
                neighbors = list(adj.get(atom.name, set()))
                # 检查邻居之间是否有该连而未连的
                for i in range(len(neighbors)):
                    for j in range(i + 1, len(neighbors)):
                        ni, nj = neighbors[i], neighbors[j]
                        if nj not in adj.get(ni, set()):
                            # 两个邻居之间无连接 = 可能缺少中间概念
                            if (scores.get(ni, 0) + scores.get(nj, 0)) / 2 > np.mean(list(scores.values())):
                                self.defects.append(StructuralDefect(
                                    defect_type="vacancy",
                                    location=f"{ni}↔{nj}（经由{atom.name}）",
                                    severity=round(0.3 + 0.1 * (scores.get(ni, 0) + scores.get(nj, 0)) / max(scores.values() or [1]), 2),
                                    affected_region=[atom.name, ni, nj],
                                    description=f"{ni}和{nj}均连接到{atom.name}但彼此未连接，可能缺少关键中间概念",
                                    remediation=f"建议补充连接{ni}和{nj}的桥接概念"
                                ))
                                if len(self.defects) > 30:
                                    break
                    if len(self.defects) > 30:
                        break

        # 2. 间隙缺陷：低连接但高分的孤立节点
        for atom in atoms:
            if connectivity.get(atom.name, 0) <= 1 and atom.score > np.mean(list(scores.values())) * 1.5:
                self.defects.append(StructuralDefect(
                    defect_type="interstitial",
                    location=atom.name,
                    severity=round(0.5 * (1 - connectivity.get(atom.name, 0) / max(1, mean_conn)), 2),
                    affected_region=[atom.name] + list(adj.get(atom.name, set())),
                    description=f"{atom.name}得分高但连接度极低，可能是外来/错位概念",
                    remediation=f"检查{atom.name}是否属于当前分析主题"
                ))

        # 3. 晶界缺陷：不同社区之间的弱连接
        if graph is not None:
            try:
                import networkx as nx
                from networkx.algorithms.community import greedy_modularity_communities
                communities = list(greedy_modularity_communities(graph))
                if len(communities) >= 2:
                    for i in range(min(3, len(communities))):
                        for j in range(i + 1, min(4, len(communities))):
                            boundary_edges = [
                                (u, v) for u, v in graph.edges()
                                if (u in communities[i] and v in communities[j]) or
                                   (v in communities[i] and u in communities[j])
                            ]
                            if 0 < len(boundary_edges) <= 2:
                                self.defects.append(StructuralDefect(
                                    defect_type="grain_boundary",
                                    location=f"社区{i+1}↔社区{j+1}",
                                    severity=round(0.6 / (len(boundary_edges) + 0.1), 2),
                                    affected_region=[e[0] for e in boundary_edges] + [e[1] for e in boundary_edges],
                                    description=f"社区{i+1}和社区{j+1}之间仅有{len(boundary_edges)}条连接，存在晶界缺陷",
                                    remediation="建议增加跨社区连接以增强理论体系完整性"
                                ))
            except Exception:
                pass

        self.defects.sort(key=lambda d: d.severity, reverse=True)
        return self.defects[:20]

    def get_summary(self) -> Dict:
        type_counts = Counter(d.defect_type for d in self.defects)
        return {
            "total_defects": len(self.defects),
            "type_distribution": {
                DEFECT_TYPES.get(k, {}).get("cn", k): v
                for k, v in type_counts.items()
            },
            "avg_severity": round(np.mean([d.severity for d in self.defects]), 3) if self.defects else 0,
            "critical_defects": [
                {"type": DEFECT_TYPES.get(d.defect_type, {}).get("cn", d.defect_type),
                 "location": d.location, "severity": d.severity,
                 "description": d.description, "remediation": d.remediation}
                for d in self.defects[:10] if d.severity > 0.4
            ]
        }

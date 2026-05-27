"""
ACN v7.1 - Advanced Chemistry Layer (ACL)
高等化学概念层 — 外挂式概念标注与解释模块

只做"概念标注与解释"，不改变底层网络算法与原指标。默认关闭。
在现有图上做轻量叠加（Overlay/Tooltip），不改原图配色体系。

6 大概念维度：
1. 轨道与杂化 (Orbital / Hybridization)
2. 电子密度与电负性 (Electron Density / Electronegativity)
3. 反应坐标与势垒 (Reaction Coordinate / Activation Energy)
4. 晶体场与配位化学 (Crystal Field / Coordination)
5. 自旋态与多重度 (Spin / Multiplicity)
6. 光谱与跃迁 (Spectroscopy / Transition)
"""

import math
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field

import numpy as np
import networkx as nx

logger = logging.getLogger(__name__)


# ============================================================
# Data Structures
# ============================================================

@dataclass
class OrbitalInfo:
    """轨道信息"""
    node: str
    orbital_type: str = "s"       # s / p / d / f
    hybridization: str = "sp3"    # sp / sp2 / sp3
    directional_tension: float = 0.0

@dataclass
class ElectronDensityInfo:
    """电子密度信息"""
    node: str
    electron_density: float = 0.0
    electronegativity: float = 0.0

@dataclass
class BondPolarityInfo:
    """键极性信息"""
    source: str
    target: str
    eneg_diff: float = 0.0
    bond_type: str = "nonpolar"  # nonpolar / polar / ionic

@dataclass
class CoordinationInfo:
    """配位信息"""
    center: str
    coordination_number: int = 0
    ligands: List[str] = field(default_factory=list)
    geometry: str = "unknown"     # tetrahedral / square_planar / octahedral / linear / trigonal

@dataclass
class SpinInfo:
    """自旋态信息"""
    node: str
    spin_state: str = "singlet"    # singlet / doublet / triplet
    multiplicity: int = 1
    instability_risk: float = 0.0

@dataclass
class TransitionEvent:
    """跃迁事件"""
    source_state: str
    target_state: str
    wavelength: float = 500.0     # nm
    color_hex: str = "#00FF00"
    trigger: str = ""
    intensity: float = 0.5


# ============================================================
# ACL Engine
# ============================================================

class AdvancedChemistryLayer:
    """
    高等化学概念层引擎。
    只读取网络数据，生成标注，不修改原始数据。
    """

    def __init__(self):
        self._enabled = False  # 默认关闭
        self._graph: Optional[nx.Graph] = None
        self._concepts: List[Dict] = []
        self._cache: Dict = {}

    @property
    def enabled(self) -> bool:
        return self._enabled

    def set_enabled(self, val: bool):
        self._enabled = val
        if not val:
            self._cache.clear()

    def bind_data(self, graph: nx.Graph, concepts: List[Dict]):
        self._graph = graph
        self._concepts = concepts
        self._cache.clear()

    def is_ready(self) -> bool:
        return (self._enabled and self._graph is not None and
                self._graph.number_of_nodes() > 0)

    # ================================================================
    # 1. Orbital & Hybridization
    # ================================================================

    def compute_orbitals(self) -> List[OrbitalInfo]:
        if not self.is_ready():
            return []
        if "orbitals" in self._cache:
            return self._cache["orbitals"]

        results = []
        G = self._graph
        for node in G.nodes():
            degree = G.degree(node)
            attrs = G.nodes[node]
            score = attrs.get("score", 0)

            # orbital type by degree (heuristic)
            if degree <= 1:
                orbital = "s"
            elif degree <= 3:
                orbital = "p"
            elif degree <= 6:
                orbital = "d"
            else:
                orbital = "f"

            # hybridization by local geometry
            if degree <= 2:
                hybrid = "sp"
            elif degree <= 3:
                hybrid = "sp2"
            else:
                hybrid = "sp3"

            # directional tension: high clustering + high degree = low tension
            clustering = nx.clustering(G, node)
            tension = max(0, 1.0 - clustering) * (degree / max(1, G.number_of_nodes()))

            results.append(OrbitalInfo(
                node=node, orbital_type=orbital,
                hybridization=hybrid,
                directional_tension=round(tension, 4)
            ))

        self._cache["orbitals"] = results
        return results

    def compute_cluster_hybridization(self) -> Dict[str, str]:
        """为概念团簇生成杂化状态"""
        if not self.is_ready():
            return {}
        try:
            from networkx.algorithms.community import greedy_modularity_communities
            communities = list(greedy_modularity_communities(self._graph))
        except Exception:
            communities = [set(c) for c in nx.connected_components(self._graph)]

        result = {}
        for i, comm in enumerate(communities):
            sub = self._graph.subgraph(comm)
            avg_degree = sum(d for _, d in sub.degree()) / max(len(comm), 1)
            density = nx.density(sub)
            if avg_degree <= 2 and density < 0.3:
                hybrid = "sp"
            elif avg_degree <= 3.5 or density < 0.5:
                hybrid = "sp2"
            else:
                hybrid = "sp3"
            label = f"Cluster-{i+1}"
            result[label] = hybrid
        return result

    # ================================================================
    # 2. Electron Density & Electronegativity
    # ================================================================

    def compute_electron_density(self) -> Tuple[List[ElectronDensityInfo], List[BondPolarityInfo]]:
        if not self.is_ready():
            return [], []
        if "edensity" in self._cache:
            return self._cache["edensity"]

        G = self._graph
        node_infos = []
        bond_infos = []

        # Electron density = weighted degree centrality (influence)
        degree_cent = nx.degree_centrality(G)
        betweenness = nx.betweenness_centrality(G)

        for node in G.nodes():
            # electron density = influence metric
            ed = (degree_cent.get(node, 0) * 0.6 + betweenness.get(node, 0) * 0.4)
            # electronegativity = cross-domain bias (nodes connecting different types)
            neighbors = list(G.neighbors(node))
            my_type = G.nodes[node].get("node_type", "general")
            diff_type_count = sum(1 for n in neighbors if G.nodes[n].get("node_type", "general") != my_type)
            eneg = diff_type_count / max(len(neighbors), 1)

            node_infos.append(ElectronDensityInfo(
                node=node,
                electron_density=round(ed, 4),
                electronegativity=round(eneg, 4)
            ))

        # Bond polarity
        node_eneg = {ni.node: ni.electronegativity for ni in node_infos}
        for u, v in G.edges():
            diff = abs(node_eneg.get(u, 0) - node_eneg.get(v, 0))
            if diff < 0.1:
                btype = "nonpolar"
            elif diff < 0.4:
                btype = "polar"
            else:
                btype = "ionic"
            bond_infos.append(BondPolarityInfo(
                source=u, target=v, eneg_diff=round(diff, 4), bond_type=btype
            ))

        self._cache["edensity"] = (node_infos, bond_infos)
        return node_infos, bond_infos

    # ================================================================
    # 3. Reaction Coordinate & Activation Energy
    # ================================================================

    def compute_activation_energies(self) -> List[Dict]:
        """为不相连的跨社区节点对计算活化能（融合难度）"""
        if not self.is_ready():
            return []
        if "activation" in self._cache:
            return self._cache["activation"]

        G = self._graph
        try:
            from networkx.algorithms.community import greedy_modularity_communities
            communities = list(greedy_modularity_communities(G))
        except Exception:
            communities = [set(c) for c in nx.connected_components(G)]

        node_to_comm = {}
        for i, c in enumerate(communities):
            for n in c:
                node_to_comm[n] = i

        results = []
        # Look at edges that cross communities
        for u, v, d in G.edges(data=True):
            cu = node_to_comm.get(u, -1)
            cv = node_to_comm.get(v, -1)
            if cu != cv:
                weight = d.get("weight", 1)
                # Activation energy inversely proportional to weight
                ea = max(0.1, 1.0 / (weight + 0.01))
                results.append({
                    "source": u, "target": v,
                    "activation_energy": round(ea, 4),
                    "weight": round(weight, 4),
                    "cross_community": True,
                    "communities": f"{cu}→{cv}",
                })

        results.sort(key=lambda x: x["activation_energy"], reverse=True)
        self._cache["activation"] = results[:30]
        return self._cache["activation"]

    # ================================================================
    # 4. Crystal Field & Coordination
    # ================================================================

    def compute_coordination(self, top_n: int = 15) -> List[CoordinationInfo]:
        if not self.is_ready():
            return []
        if "coordination" in self._cache:
            return self._cache["coordination"]

        G = self._graph
        degree_cent = nx.degree_centrality(G)
        top_nodes = sorted(degree_cent.items(), key=lambda x: x[1], reverse=True)[:top_n]

        results = []
        for node, cent in top_nodes:
            neighbors = list(G.neighbors(node))
            cn = len(neighbors)

            # Geometry by coordination number
            if cn <= 2:
                geo = "linear"
            elif cn == 3:
                geo = "trigonal_planar"
            elif cn == 4:
                # Check if planar or tetrahedral by clustering
                cc = nx.clustering(G, node)
                geo = "square_planar" if cc > 0.3 else "tetrahedral"
            elif cn <= 6:
                geo = "octahedral"
            else:
                geo = "complex_polyhedron"

            # Ligand types
            ligand_types = []
            for nb in neighbors[:8]:
                nt = G.nodes[nb].get("node_type", "general")
                ligand_types.append(f"{nb[:10]}({nt})")

            results.append(CoordinationInfo(
                center=node, coordination_number=cn,
                ligands=ligand_types, geometry=geo
            ))

        self._cache["coordination"] = results
        return results

    # ================================================================
    # 5. Spin & Multiplicity
    # ================================================================

    def compute_spin_states(self) -> List[SpinInfo]:
        if not self.is_ready():
            return []
        if "spin" in self._cache:
            return self._cache["spin"]

        G = self._graph
        results = []
        for node in G.nodes():
            degree = G.degree(node)
            cc = nx.clustering(G, node)
            risk = G.nodes[node].get("risk_level", 0)

            # Unpaired electrons ~ structural instability
            unpaired = max(0, degree - 2 * cc * degree)
            multiplicity = int(unpaired) + 1

            if multiplicity == 1:
                state = "singlet"
            elif multiplicity == 2:
                state = "doublet"
            elif multiplicity == 3:
                state = "triplet"
            else:
                state = f"multiplet({multiplicity})"

            instability = min(1.0, (multiplicity - 1) * 0.2 + risk * 0.5)

            results.append(SpinInfo(
                node=node, spin_state=state,
                multiplicity=multiplicity,
                instability_risk=round(instability, 4)
            ))

        results.sort(key=lambda x: x.multiplicity, reverse=True)
        self._cache["spin"] = results
        return results

    # ================================================================
    # 6. Spectroscopy & Transitions
    # ================================================================

    def detect_transitions(self) -> List[TransitionEvent]:
        """检测结构跃迁事件"""
        if not self.is_ready():
            return []
        if "transitions" in self._cache:
            return self._cache["transitions"]

        G = self._graph
        events = []

        # Bridge nodes (articulation points) = potential transition sites
        try:
            bridges = list(nx.bridges(G))
        except Exception:
            bridges = []

        for u, v in bridges[:15]:
            # wavelength from weight
            w = G[u][v].get("weight", 1)
            wl = max(380, min(780, 380 + w * 50))
            color = self._wavelength_to_hex(wl)
            intensity = min(1.0, w / 5)

            events.append(TransitionEvent(
                source_state=u, target_state=v,
                wavelength=round(wl, 1),
                color_hex=color,
                trigger=f"bridge_edge (w={w:.2f})",
                intensity=round(intensity, 4)
            ))

        # High-degree → low-degree transitions
        degrees = dict(G.degree())
        sorted_nodes = sorted(degrees.items(), key=lambda x: x[1], reverse=True)
        if len(sorted_nodes) >= 4:
            high = sorted_nodes[:2]
            low = sorted_nodes[-2:]
            for (hn, hd), (ln, ld) in zip(high, low):
                if G.has_edge(hn, ln):
                    wl = 500 + (hd - ld) * 10
                    events.append(TransitionEvent(
                        source_state=hn, target_state=ln,
                        wavelength=round(min(780, max(380, wl)), 1),
                        color_hex=self._wavelength_to_hex(wl),
                        trigger=f"degree_gradient ({hd}→{ld})",
                        intensity=round(min(1.0, (hd - ld) / max(hd, 1)), 4)
                    ))

        self._cache["transitions"] = events
        return events

    def _wavelength_to_hex(self, wl: float) -> str:
        if wl < 440:
            return "#7B1FA2"
        elif wl < 490:
            return "#2196F3"
        elif wl < 510:
            return "#00BCD4"
        elif wl < 580:
            return "#4CAF50"
        elif wl < 600:
            return "#FFEB3B"
        elif wl < 645:
            return "#FF9800"
        else:
            return "#F44336"

    # ================================================================
    # Full Analysis
    # ================================================================

    def run_full_analysis(self) -> Dict:
        """运行完整ACL分析并返回结构化结果"""
        if not self.is_ready():
            return {"error": "ACL not ready (disabled or no data)"}

        orbitals = self.compute_orbitals()
        cluster_hyb = self.compute_cluster_hybridization()
        node_ed, bond_pol = self.compute_electron_density()
        activation = self.compute_activation_energies()
        coordination = self.compute_coordination()
        spin = self.compute_spin_states()
        transitions = self.detect_transitions()

        return {
            "orbitals": [{"node": o.node, "type": o.orbital_type,
                          "hybridization": o.hybridization,
                          "tension": o.directional_tension} for o in orbitals[:50]],
            "cluster_hybridization": cluster_hyb,
            "electron_density": [{"node": e.node, "density": e.electron_density,
                                  "electronegativity": e.electronegativity} for e in node_ed[:50]],
            "bond_polarity": [{"source": b.source, "target": b.target,
                               "diff": b.eneg_diff, "type": b.bond_type} for b in bond_pol[:50]],
            "activation_energies": activation,
            "coordination": [{"center": c.center, "cn": c.coordination_number,
                              "geometry": c.geometry,
                              "ligands": c.ligands} for c in coordination],
            "spin_states": [{"node": s.node, "state": s.spin_state,
                             "multiplicity": s.multiplicity,
                             "risk": s.instability_risk} for s in spin[:30]],
            "transitions": [{"from": t.source_state, "to": t.target_state,
                             "wavelength": t.wavelength, "color": t.color_hex,
                             "trigger": t.trigger,
                             "intensity": t.intensity} for t in transitions],
        }

    def format_report(self, analysis: Dict = None) -> str:
        """格式化为 Markdown 报告"""
        if analysis is None:
            analysis = self.run_full_analysis()
        if "error" in analysis:
            return f"❌ {analysis['error']}"

        from i18n import get_lang
        zh = get_lang() == "zh"

        lines = []
        lines.append(f"### {'高等化学概念层分析报告' if zh else 'Advanced Chemistry Layer Report'}")

        # 1. Orbitals
        orbs = analysis.get("orbitals", [])
        if orbs:
            lines.append(f"\n#### {'1. 轨道与杂化' if zh else '1. Orbitals & Hybridization'}")
            type_dist = {}
            hyb_dist = {}
            for o in orbs:
                type_dist[o["type"]] = type_dist.get(o["type"], 0) + 1
                hyb_dist[o["hybridization"]] = hyb_dist.get(o["hybridization"], 0) + 1
            lines.append(f"- {'轨道分布' if zh else 'Orbital distribution'}: " +
                        ", ".join(f"{k}: {v}" for k, v in sorted(type_dist.items())))
            lines.append(f"- {'杂化分布' if zh else 'Hybridization distribution'}: " +
                        ", ".join(f"{k}: {v}" for k, v in sorted(hyb_dist.items())))

        # 2. Electron density
        ed = analysis.get("electron_density", [])
        if ed:
            lines.append(f"\n#### {'2. 电子密度与电负性' if zh else '2. Electron Density & Electronegativity'}")
            top_ed = sorted(ed, key=lambda x: x["density"], reverse=True)[:5]
            for e in top_ed:
                lines.append(f"- **{e['node']}**: {'密度' if zh else 'density'}={e['density']:.4f}, "
                            f"{'电负性' if zh else 'eneg'}={e['electronegativity']:.4f}")
        bp = analysis.get("bond_polarity", [])
        if bp:
            type_counts = {}
            for b in bp:
                type_counts[b["type"]] = type_counts.get(b["type"], 0) + 1
            lines.append(f"- {'键极性分布' if zh else 'Bond polarity'}: " +
                        ", ".join(f"{k}: {v}" for k, v in type_counts.items()))

        # 3. Activation
        act = analysis.get("activation_energies", [])
        if act:
            lines.append(f"\n#### {'3. 反应坐标与势垒' if zh else '3. Reaction Coordinates & Activation Energy'}")
            for a in act[:5]:
                lines.append(f"- {a['source']} ↔ {a['target']}: "
                            f"Ea={a['activation_energy']:.4f} ({'跨社区' if zh else 'cross-community'}: {a['communities']})")

        # 4. Coordination
        coord = analysis.get("coordination", [])
        if coord:
            lines.append(f"\n#### {'4. 晶体场与配位化学' if zh else '4. Crystal Field & Coordination'}")
            for c in coord[:8]:
                geo_zh = {"tetrahedral": "四面体", "square_planar": "平面四方",
                          "octahedral": "八面体", "linear": "线性",
                          "trigonal_planar": "三角平面", "complex_polyhedron": "复杂多面体"}
                geo_label = geo_zh.get(c["geometry"], c["geometry"]) if zh else c["geometry"]
                lines.append(f"- **{c['center']}**: CN={c['cn']}, "
                            f"{'几何' if zh else 'geometry'}={geo_label}")

        # 5. Spin
        spin = analysis.get("spin_states", [])
        if spin:
            lines.append(f"\n#### {'5. 自旋态与多重度' if zh else '5. Spin States & Multiplicity'}")
            high_spin = [s for s in spin if s["multiplicity"] > 2][:5]
            for s in high_spin:
                lines.append(f"- **{s['node']}**: {s['state']} (M={s['multiplicity']}), "
                            f"{'不稳定风险' if zh else 'risk'}={s['risk']:.1%}")

        # 6. Transitions
        trans = analysis.get("transitions", [])
        if trans:
            lines.append(f"\n#### {'6. 光谱与跃迁' if zh else '6. Spectroscopy & Transitions'}")
            for t in trans[:8]:
                lines.append(f"- {t['from']} → {t['to']}: λ={t['wavelength']}nm "
                            f"({'强度' if zh else 'I'}={t['intensity']:.2f}, "
                            f"{'触发' if zh else 'trigger'}={t['trigger']})")

        return "\n".join(lines)

"""
ACN v5.0 - Reaction Kinetics Module
学术反应动力学系统

反应速率：概念融合/分裂的速度
反应级数：对浓度依赖的阶次
速率常数：固有反应快慢
自催化反应：综述/教材/标准模型加速知识传播
温度：时代背景/技术条件对反应的影响
"""

import math
import logging
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from collections import Counter, defaultdict
import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class ReactionKinetics:
    """反应动力学参数"""
    reaction_name: str
    reactants: List[str] = field(default_factory=list)
    products: List[str] = field(default_factory=list)
    rate_constant: float = 1.0       # 速率常数 k
    reaction_order: int = 1          # 反应级数 (0,1,2)
    activation_energy: float = 10.0  # 活化能 Ea
    temperature: float = 1.0         # 温度（时代背景）
    rate: float = 0.0                # 反应速率 v
    equilibrium_constant: float = 1.0  # 平衡常数 K
    is_reversible: bool = True
    is_autocatalytic: bool = False
    catalyst_involved: str = ""
    transition_state: str = ""
    side_products: List[str] = field(default_factory=list)

    @property
    def gibbs_free_energy(self) -> float:
        """ΔG = -RT·ln(K)"""
        if self.equilibrium_constant <= 0:
            return float('inf')
        return -self.temperature * math.log(self.equilibrium_constant)

    @property
    def is_spontaneous(self) -> bool:
        return self.gibbs_free_energy < 0


@dataclass
class AutocatalyticReaction:
    """自催化反应"""
    name: str
    catalyst_concept: str
    substrate_concepts: List[str] = field(default_factory=list)
    amplification_factor: float = 1.0
    saturation_point: float = 100.0
    current_progress: float = 0.0
    description: str = ""

    @property
    def is_saturated(self) -> bool:
        return self.current_progress >= self.saturation_point


class ReactionKineticsEngine:
    """反应动力学分析引擎"""

    def __init__(self):
        self.reactions: List[ReactionKinetics] = []
        self.autocatalytic: List[AutocatalyticReaction] = []

    def analyze_reactions(self, atoms, bonds) -> List[ReactionKinetics]:
        """分析网络中的潜在反应"""
        self.reactions = []
        if not atoms or not bonds:
            return []

        # 构建邻接表
        adj = defaultdict(list)
        bond_map = {}
        for bond in bonds:
            adj[bond.atom1].append(bond.atom2)
            adj[bond.atom2].append(bond.atom1)
            bond_map[(bond.atom1, bond.atom2)] = bond
            bond_map[(bond.atom2, bond.atom1)] = bond

        atom_map = {a.name: a for a in atoms}
        scores = [a.score for a in atoms]
        mean_score = np.mean(scores) if scores else 0

        # 检测合成反应: A + B → C (两个低分节点共同连接到一个高分节点)
        for atom in atoms:
            if atom.score > mean_score * 1.5:
                neighbors = adj.get(atom.name, [])
                low_neighbors = [n for n in neighbors
                                if n in atom_map and atom_map[n].score < mean_score]
                if len(low_neighbors) >= 2:
                    for i in range(min(3, len(low_neighbors))):
                        for j in range(i + 1, min(4, len(low_neighbors))):
                            bond_ij = bond_map.get((low_neighbors[i], atom.name))
                            bond_jk = bond_map.get((low_neighbors[j], atom.name))
                            if bond_ij and bond_jk:
                                ea = abs(atom.score - (atom_map[low_neighbors[i]].score +
                                        atom_map[low_neighbors[j]].score) / 2)
                                k = math.exp(-ea * 0.05) if ea > 0 else 1.0
                                rxn = ReactionKinetics(
                                    reaction_name=f"合成: {low_neighbors[i]} + {low_neighbors[j]} → {atom.name}",
                                    reactants=[low_neighbors[i], low_neighbors[j]],
                                    products=[atom.name],
                                    rate_constant=round(k, 4),
                                    reaction_order=2,
                                    activation_energy=round(ea, 2),
                                    rate=round(k * atom_map[low_neighbors[i]].score *
                                              atom_map[low_neighbors[j]].score * 0.001, 4),
                                    equilibrium_constant=round(
                                        atom.score / max(1, atom_map[low_neighbors[i]].score *
                                                        atom_map[low_neighbors[j]].score * 0.01), 3
                                    ),
                                    transition_state=f"过渡态({atom.name}形成中)"
                                )
                                self.reactions.append(rxn)

        # 检测分解反应: C → A + B (高分节点可分裂为子节点)
        for atom in atoms:
            neighbors = adj.get(atom.name, [])
            if atom.score > mean_score and len(neighbors) >= 3:
                sub_groups = neighbors[:3]
                total_sub = sum(atom_map[n].score for n in sub_groups if n in atom_map)
                if total_sub > 0 and atom.score / total_sub < 0.5:
                    rxn = ReactionKinetics(
                        reaction_name=f"分解: {atom.name} → 子概念",
                        reactants=[atom.name],
                        products=sub_groups,
                        rate_constant=round(0.1 * (1 - atom.score / (mean_score * 3)), 4),
                        reaction_order=1,
                        activation_energy=round(atom.score * 0.3, 2),
                        is_reversible=False
                    )
                    self.reactions.append(rxn)

        # 计算所有反应速率
        for rxn in self.reactions:
            if rxn.rate == 0:
                concentration = sum(atom_map[r].score for r in rxn.reactants if r in atom_map)
                rxn.rate = round(rxn.rate_constant * (concentration ** rxn.reaction_order) * 0.001, 4)

        self.reactions.sort(key=lambda r: r.rate, reverse=True)
        return self.reactions

    def detect_autocatalytic(self, atoms, bonds, catalysts=None) -> List[AutocatalyticReaction]:
        """检测自催化反应模式"""
        self.autocatalytic = []
        if not atoms:
            return []

        atom_map = {a.name: a for a in atoms}
        connectivity = Counter()
        for bond in bonds:
            connectivity[bond.atom1] += 1
            connectivity[bond.atom2] += 1

        scores = [a.score for a in atoms]
        p90 = np.percentile(scores, 90) if scores else 0

        for atom in atoms:
            conn = connectivity.get(atom.name, 0)
            # 自催化条件：高分 + 高连接 + 高频（自身加速传播）
            if atom.score > p90 and conn >= 4 and atom.frequency >= 5:
                substrates = [b.atom2 if b.atom1 == atom.name else b.atom1
                             for b in bonds if atom.name in (b.atom1, b.atom2)]

                auto = AutocatalyticReaction(
                    name=f"自催化: {atom.name}",
                    catalyst_concept=atom.name,
                    substrate_concepts=substrates[:10],
                    amplification_factor=round(1 + conn * 0.1 + atom.score * 0.01, 2),
                    saturation_point=round(atom.score * 2, 1),
                    current_progress=round(atom.score, 1),
                    description=f"{atom.name}作为综述/标准模型，自催化地加速关联概念传播"
                )
                self.autocatalytic.append(auto)

        return self.autocatalytic

    def get_summary(self) -> Dict:
        """动力学分析摘要"""
        return {
            "total_reactions": len(self.reactions),
            "synthesis_reactions": sum(1 for r in self.reactions if "合成" in r.reaction_name),
            "decomposition_reactions": sum(1 for r in self.reactions if "分解" in r.reaction_name),
            "spontaneous_reactions": sum(1 for r in self.reactions if r.is_spontaneous),
            "autocatalytic_count": len(self.autocatalytic),
            "fastest_reactions": [
                {"name": r.reaction_name, "rate": r.rate, "Ea": r.activation_energy,
                 "spontaneous": r.is_spontaneous}
                for r in self.reactions[:8]
            ],
            "autocatalytic_details": [
                {"name": a.name, "amplification": a.amplification_factor,
                 "saturated": a.is_saturated, "substrates": len(a.substrate_concepts)}
                for a in self.autocatalytic[:5]
            ],
            "avg_activation_energy": round(
                np.mean([r.activation_energy for r in self.reactions]), 2
            ) if self.reactions else 0,
        }

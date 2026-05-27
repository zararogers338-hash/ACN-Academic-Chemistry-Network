"""
ACN v5.0 - Catalysis & Toxicity Module
学术催化与毒性系统

催化剂：大模型、关键综述、权威学者、基础工具
催化效率：加速知识生产的能力
毒性：水论文、指标污染、概念炒作
LD50：学术致死剂量（使领域崩溃的毒性阈值）
"""

import math
import logging
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from collections import Counter, defaultdict
import numpy as np

logger = logging.getLogger(__name__)


# ============================================================
# 数据结构
# ============================================================

class CatalystType:
    """催化剂类型"""
    REVIEW = "关键综述"
    AUTHORITY = "权威学者"
    TOOL = "基础工具"
    LLM = "大模型"
    TEXTBOOK = "教材/标准"
    METHODOLOGY = "通用方法论"


@dataclass
class AcademicCatalyst:
    """学术催化剂"""
    name: str
    catalyst_type: str = CatalystType.REVIEW
    efficiency: float = 1.0          # 催化效率 (0-∞, 1=无催化)
    selectivity: float = 0.5         # 选择性 (0=完全非选择, 1=高选择)
    activation_energy_reduction: float = 0.0  # 降低活化能的量
    affected_concepts: List[str] = field(default_factory=list)
    poisoned: bool = False           # 是否被毒化
    poison_source: str = ""          # 毒化来源
    turnover_number: int = 0         # 催化转化次数

    @property
    def effective_efficiency(self) -> float:
        """有效催化效率（考虑毒化）"""
        if self.poisoned:
            return max(0.1, self.efficiency * 0.2)
        return self.efficiency


@dataclass
class AcademicToxin:
    """学术毒素"""
    name: str
    toxin_type: str = "pollution"     # pollution/hype/fraud/obsolescence
    toxicity: float = 0.5            # 毒性强度 (0-1)
    ld50: float = 50.0               # 半致死剂量（需要多少此类论文使领域受损50%）
    exposure_count: int = 0          # 当前暴露量
    affected_concepts: List[str] = field(default_factory=list)
    chronic: bool = False            # 是否为慢性毒性
    bioaccumulation: float = 0.0     # 生物富集系数（毒性累积率）

    @property
    def current_damage(self) -> float:
        """当前损伤程度 (0-1)"""
        if self.ld50 <= 0:
            return 1.0
        # 使用Hill方程模型: damage = dose^n / (LD50^n + dose^n)
        n = 2.0  # Hill系数
        dose = self.exposure_count * self.toxicity
        return dose**n / (self.ld50**n + dose**n)

    @property
    def is_lethal(self) -> bool:
        """是否达到致死剂量"""
        return self.current_damage > 0.5


TOXIN_TYPES = {
    "water_paper": {"cn": "水论文", "base_toxicity": 0.3, "base_ld50": 100, "chronic": True,
                    "desc": "低质量灌水论文，慢性稀释领域质量"},
    "metric_pollution": {"cn": "指标污染", "base_toxicity": 0.5, "base_ld50": 60, "chronic": True,
                         "desc": "引用操纵、H指数注水等系统性指标造假"},
    "concept_hype": {"cn": "概念炒作", "base_toxicity": 0.6, "base_ld50": 40, "chronic": False,
                     "desc": "新概念过度包装，制造泡沫"},
    "data_fraud": {"cn": "数据造假", "base_toxicity": 0.9, "base_ld50": 15, "chronic": False,
                   "desc": "伪造实验数据或结果，急性致命毒性"},
    "p_hacking": {"cn": "P值操纵", "base_toxicity": 0.4, "base_ld50": 80, "chronic": True,
                  "desc": "统计方法滥用"},
    "obsolescence": {"cn": "知识过时", "base_toxicity": 0.2, "base_ld50": 200, "chronic": True,
                     "desc": "过时理论仍被大量引用"},
}


# ============================================================
# 催化分析引擎
# ============================================================

class CatalysisEngine:
    """学术催化分析引擎"""

    def __init__(self):
        self.catalysts: List[AcademicCatalyst] = []
        self.catalyst_map: Dict[str, AcademicCatalyst] = {}

    def identify_catalysts(self, atoms, bonds) -> List[AcademicCatalyst]:
        """从网络中识别催化剂节点"""
        self.catalysts = []
        if not atoms:
            return []

        # 计算连接度和桥接度
        connectivity = Counter()
        bridge_score = defaultdict(float)
        for bond in bonds:
            connectivity[bond.atom1] += 1
            connectivity[bond.atom2] += 1
            # 如果连接了不同类型的节点 → 桥接催化
            a1_type = next((a.concept_type for a in atoms if a.name == bond.atom1), "general")
            a2_type = next((a.concept_type for a in atoms if a.name == bond.atom2), "general")
            if a1_type != a2_type:
                bridge_score[bond.atom1] += bond.bond_energy
                bridge_score[bond.atom2] += bond.bond_energy

        scores = [a.score for a in atoms]
        p80 = np.percentile(scores, 80) if scores else 0
        p90 = np.percentile(scores, 90) if scores else 0
        median_conn = np.median(list(connectivity.values())) if connectivity else 0

        for atom in atoms:
            conn = connectivity.get(atom.name, 0)
            bridge = bridge_score.get(atom.name, 0)

            # 判断催化剂类型
            cat_type = None
            efficiency = 1.0

            if atom.score > p90 and conn > median_conn * 2:
                cat_type = CatalystType.AUTHORITY
                efficiency = 2.0 + conn * 0.1
            elif bridge > 0 and conn > median_conn:
                cat_type = CatalystType.METHODOLOGY
                efficiency = 1.5 + bridge * 0.05
            elif atom.concept_type == "functional_group" and conn >= 3:
                cat_type = CatalystType.TOOL
                efficiency = 1.3 + conn * 0.05
            elif atom.frequency > 10 and atom.score > p80:
                cat_type = CatalystType.REVIEW
                efficiency = 1.2 + atom.frequency * 0.02

            if cat_type:
                catalyst = AcademicCatalyst(
                    name=atom.name,
                    catalyst_type=cat_type,
                    efficiency=round(efficiency, 2),
                    selectivity=min(1.0, bridge / (conn + 1)),
                    activation_energy_reduction=round(efficiency * 0.3, 2),
                    affected_concepts=[b.atom2 if b.atom1 == atom.name else b.atom1
                                       for b in bonds
                                       if atom.name in (b.atom1, b.atom2)][:15],
                    turnover_number=conn
                )
                self.catalysts.append(catalyst)
                self.catalyst_map[atom.name] = catalyst

        self.catalysts.sort(key=lambda c: c.efficiency, reverse=True)
        return self.catalysts

    def calculate_catalytic_effect(self, reaction_concepts: List[str]) -> Dict:
        """计算催化效应对一组反应概念的影响"""
        total_boost = 1.0
        active_catalysts = []
        for concept in reaction_concepts:
            cat = self.catalyst_map.get(concept)
            if cat and not cat.poisoned:
                total_boost *= cat.effective_efficiency
                active_catalysts.append(cat.name)
        return {
            "total_boost": round(total_boost, 3),
            "active_catalysts": active_catalysts,
            "activation_reduction": round(sum(
                c.activation_energy_reduction for c in self.catalysts
                if c.name in active_catalysts
            ), 2)
        }

    def get_summary(self) -> Dict:
        """催化分析摘要"""
        type_counts = Counter(c.catalyst_type for c in self.catalysts)
        return {
            "total_catalysts": len(self.catalysts),
            "type_distribution": dict(type_counts),
            "top_catalysts": [
                {"name": c.name, "type": c.catalyst_type,
                 "efficiency": c.efficiency, "affected": len(c.affected_concepts)}
                for c in self.catalysts[:10]
            ],
            "avg_efficiency": round(np.mean([c.efficiency for c in self.catalysts]), 2) if self.catalysts else 0,
            "poisoned_count": sum(1 for c in self.catalysts if c.poisoned),
        }


# ============================================================
# 毒性分析引擎
# ============================================================

class ToxicityEngine:
    """学术毒性分析引擎"""

    def __init__(self):
        self.toxins: List[AcademicToxin] = []
        self.concept_toxicity: Dict[str, float] = {}  # 每个概念的累积毒性

    def analyze_toxicity(self, atoms, bonds) -> List[AcademicToxin]:
        """分析网络中的毒性因素"""
        self.toxins = []
        self.concept_toxicity = {}
        if not atoms:
            return []

        scores = [a.score for a in atoms]
        freqs = [a.frequency for a in atoms]
        mean_score = np.mean(scores) if scores else 0
        std_score = np.std(scores) if scores else 1

        connectivity = Counter()
        for bond in bonds:
            connectivity[bond.atom1] += 1
            connectivity[bond.atom2] += 1

        for atom in atoms:
            conn = connectivity.get(atom.name, 0)
            toxicity_score = 0.0
            toxin_type = None

            # 水论文检测：高频但低分
            if atom.frequency > 5 and atom.score < mean_score * 0.5:
                toxin_type = "water_paper"
                toxicity_score = 0.3 + (1 - atom.score / mean_score) * 0.4

            # 概念炒作：极高分但低连接（孤立高能节点）
            elif atom.score > mean_score + 2 * std_score and conn <= 1:
                toxin_type = "concept_hype"
                toxicity_score = 0.5 + (atom.score - mean_score) / (3 * std_score) * 0.3

            # 指标污染：高频高分但连接模式异常（只连同类型）
            elif atom.frequency > 8 and conn > 0:
                connected_types = set()
                for bond in bonds:
                    if bond.atom1 == atom.name:
                        ct = next((a.concept_type for a in atoms if a.name == bond.atom2), "general")
                        connected_types.add(ct)
                    elif bond.atom2 == atom.name:
                        ct = next((a.concept_type for a in atoms if a.name == bond.atom1), "general")
                        connected_types.add(ct)
                if len(connected_types) <= 1 and conn >= 3:
                    toxin_type = "metric_pollution"
                    toxicity_score = 0.4

            # 知识过时：低创新 + 高风险
            if hasattr(atom, 'is_excited') and not atom.is_excited:
                risk = getattr(atom, 'risk_level', 0) if hasattr(atom, 'risk_level') else 0
                if risk > 0.6 and atom.score < mean_score * 0.3:
                    toxin_type = "obsolescence"
                    toxicity_score = 0.2

            if toxin_type and toxicity_score > 0.15:
                info = TOXIN_TYPES.get(toxin_type, {})
                toxin = AcademicToxin(
                    name=atom.name,
                    toxin_type=toxin_type,
                    toxicity=round(min(1.0, toxicity_score), 3),
                    ld50=info.get("base_ld50", 50),
                    exposure_count=atom.frequency,
                    affected_concepts=[b.atom2 if b.atom1 == atom.name else b.atom1
                                       for b in bonds
                                       if atom.name in (b.atom1, b.atom2)][:10],
                    chronic=info.get("chronic", False),
                    bioaccumulation=round(toxicity_score * 0.3, 3)
                )
                self.toxins.append(toxin)
                self.concept_toxicity[atom.name] = toxicity_score

        self.toxins.sort(key=lambda t: t.toxicity, reverse=True)
        return self.toxins

    def calculate_field_health(self) -> Dict:
        """计算领域健康度"""
        if not self.toxins:
            return {"health_score": 1.0, "risk_level": "健康", "details": "未检测到毒性因素"}

        total_damage = sum(t.current_damage for t in self.toxins)
        avg_damage = total_damage / max(1, len(self.toxins))
        health = max(0, 1.0 - avg_damage)

        lethal_count = sum(1 for t in self.toxins if t.is_lethal)

        if health > 0.8:
            risk = "健康"
        elif health > 0.6:
            risk = "亚健康"
        elif health > 0.4:
            risk = "警告"
        elif health > 0.2:
            risk = "危险"
        else:
            risk = "临界崩溃"

        return {
            "health_score": round(health, 3),
            "risk_level": risk,
            "total_toxins": len(self.toxins),
            "lethal_toxins": lethal_count,
            "chronic_toxins": sum(1 for t in self.toxins if t.chronic),
            "avg_toxicity": round(np.mean([t.toxicity for t in self.toxins]), 3),
            "most_toxic": self.toxins[0].name if self.toxins else None,
        }

    def get_summary(self) -> Dict:
        """毒性分析摘要"""
        type_counts = Counter(t.toxin_type for t in self.toxins)
        health = self.calculate_field_health()
        return {
            **health,
            "type_distribution": {
                TOXIN_TYPES.get(k, {}).get("cn", k): v
                for k, v in type_counts.items()
            },
            "top_toxins": [
                {"name": t.name, "type": TOXIN_TYPES.get(t.toxin_type, {}).get("cn", t.toxin_type),
                 "toxicity": t.toxicity, "damage": round(t.current_damage, 3),
                 "ld50": t.ld50, "lethal": t.is_lethal}
                for t in self.toxins[:10]
            ]
        }

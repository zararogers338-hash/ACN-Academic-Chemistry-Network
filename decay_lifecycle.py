"""
ACN v5.0 - Decay & Lifecycle Module
学术衰变与生命周期系统

半衰期：理论/方法/工具的时间衰减
α衰变：核心理论释放大片段后变小（大理论拆分）
β衰变：理论类型改变但质量不变（方法论转型）
γ衰变：高能态释放能量降至基态（热门冷却）
生命周期：从诞生到衰亡的完整轨迹
"""

import math
import logging
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from collections import Counter, defaultdict
import numpy as np

logger = logging.getLogger(__name__)


# ============================================================
# 衰变类型
# ============================================================

class DecayType:
    ALPHA = "α衰变"     # 释放大片段
    BETA = "β衰变"      # 类型转换
    GAMMA = "γ衰变"     # 能量释放（冷却）
    FISSION = "裂变"    # 完全分裂
    STABLE = "稳定"     # 不衰变


class LifecyclePhase:
    EMBRYO = "萌芽期"
    GROWTH = "成长期"
    MATURITY = "成熟期"
    PLATEAU = "平台期"
    DECLINE = "衰退期"
    FOSSIL = "化石期"


@dataclass
class DecayEvent:
    """衰变事件"""
    concept_name: str
    decay_type: str = DecayType.STABLE
    half_life: float = float('inf')      # 半衰期（抽象时间单位）
    decay_rate: float = 0.0              # 衰变速率 λ = ln2/t½
    parent_energy: float = 0.0           # 衰变前能量
    daughter_energy: float = 0.0         # 衰变后能量
    released_energy: float = 0.0         # 释放能量
    daughter_products: List[str] = field(default_factory=list)  # 子产物
    stability_index: float = 1.0         # 稳定性指数 (0=极不稳定, 1=完全稳定)
    description: str = ""

    @property
    def remaining_fraction(self) -> float:
        """经过一个时间单位后的残余比例"""
        if self.half_life <= 0 or self.half_life == float('inf'):
            return 1.0
        return math.exp(-self.decay_rate)


@dataclass
class LifecycleProfile:
    """生命周期画像"""
    concept_name: str
    current_phase: str = LifecyclePhase.MATURITY
    birth_signal: float = 0.0       # 诞生信号强度
    growth_rate: float = 0.0        # 成长速率
    peak_energy: float = 0.0        # 峰值能量
    current_energy: float = 0.0     # 当前能量
    decline_rate: float = 0.0       # 衰退速率
    estimated_lifespan: float = 0.0 # 估计寿命
    age_index: float = 0.0          # 年龄指数 (0=新生, 1=古老)
    vitality: float = 1.0           # 活力 (0=死亡, 1=巅峰)

    @property
    def is_fossil(self) -> bool:
        return self.vitality < 0.1


# ============================================================
# 衰变分析引擎
# ============================================================

class DecayEngine:
    """学术衰变分析引擎"""

    def __init__(self):
        self.decay_events: List[DecayEvent] = []
        self.decay_map: Dict[str, DecayEvent] = {}

    def analyze_decay(self, atoms, bonds) -> List[DecayEvent]:
        """分析所有概念的衰变倾向"""
        self.decay_events = []
        self.decay_map = {}
        if not atoms:
            return []

        connectivity = Counter()
        bond_energy_total = defaultdict(float)
        for bond in bonds:
            connectivity[bond.atom1] += 1
            connectivity[bond.atom2] += 1
            bond_energy_total[bond.atom1] += bond.bond_energy
            bond_energy_total[bond.atom2] += bond.bond_energy

        scores = [a.score for a in atoms]
        freqs = [a.frequency for a in atoms]
        mean_score = np.mean(scores) if scores else 0
        mean_freq = np.mean(freqs) if freqs else 0

        for atom in atoms:
            conn = connectivity.get(atom.name, 0)
            be = bond_energy_total.get(atom.name, 0)

            # 计算稳定性指数
            stability = self._calculate_stability(atom, conn, be, mean_score, mean_freq)

            # 确定衰变类型
            decay_type, half_life, desc = self._classify_decay(
                atom, stability, conn, mean_score
            )

            decay_rate = math.log(2) / half_life if half_life > 0 and half_life != float('inf') else 0

            # 计算子产物（对α衰变和裂变）
            daughters = []
            released = 0.0
            if decay_type == DecayType.ALPHA:
                released = atom.total_energy * 0.3
                daughters = [b.atom2 if b.atom1 == atom.name else b.atom1
                            for b in bonds if atom.name in (b.atom1, b.atom2)][:3]
            elif decay_type == DecayType.GAMMA:
                released = atom.total_energy * 0.5
            elif decay_type == DecayType.FISSION:
                released = atom.total_energy * 0.7
                daughters = [b.atom2 if b.atom1 == atom.name else b.atom1
                            for b in bonds if atom.name in (b.atom1, b.atom2)][:5]

            event = DecayEvent(
                concept_name=atom.name,
                decay_type=decay_type,
                half_life=round(half_life, 2),
                decay_rate=round(decay_rate, 4),
                parent_energy=round(atom.total_energy, 2),
                daughter_energy=round(atom.total_energy - released, 2),
                released_energy=round(released, 2),
                daughter_products=daughters,
                stability_index=round(stability, 3),
                description=desc
            )
            self.decay_events.append(event)
            self.decay_map[atom.name] = event

        self.decay_events.sort(key=lambda d: d.stability_index)
        return self.decay_events

    def _calculate_stability(self, atom, connectivity, bond_energy, mean_score, mean_freq) -> float:
        """计算概念稳定性 (0-1)"""
        factors = []
        # 连接度贡献
        factors.append(min(1.0, connectivity / 10))
        # 键能贡献
        factors.append(min(1.0, bond_energy / 20))
        # 频率贡献（高频=被广泛使用=稳定）
        factors.append(min(1.0, atom.frequency / max(1, mean_freq * 2)))
        # 得分贡献
        factors.append(min(1.0, atom.score / max(1, mean_score * 1.5)))
        return np.mean(factors)

    def _classify_decay(self, atom, stability, connectivity, mean_score) -> Tuple[str, float, str]:
        """分类衰变类型，返回 (type, half_life, description)"""
        if stability > 0.7:
            return (DecayType.STABLE, float('inf'),
                    "高度稳定，类似铅-208同位素")

        if stability < 0.2 and connectivity <= 1:
            half_life = max(1, 5 * stability)
            return (DecayType.FISSION, half_life,
                    "极度不稳定，可能发生完全裂变")

        if atom.score > mean_score * 2 and stability < 0.5:
            half_life = max(2, 20 * stability)
            return (DecayType.GAMMA, half_life,
                    "高能态γ衰变：热度释放后回归基态")

        if connectivity >= 3 and stability < 0.4:
            half_life = max(3, 30 * stability)
            return (DecayType.ALPHA, half_life,
                    "α衰变：释放大片段子概念")

        if stability < 0.5:
            half_life = max(5, 50 * stability)
            return (DecayType.BETA, half_life,
                    "β衰变：概念类型渐变（方法论转型）")

        half_life = max(10, 100 * stability)
        return (DecayType.STABLE, half_life, "相对稳定，缓慢衰减")

    def get_summary(self) -> Dict:
        """衰变分析摘要"""
        type_counts = Counter(d.decay_type for d in self.decay_events)
        unstable = [d for d in self.decay_events if d.stability_index < 0.3]
        return {
            "total_analyzed": len(self.decay_events),
            "decay_type_distribution": dict(type_counts),
            "unstable_count": len(unstable),
            "avg_stability": round(np.mean([d.stability_index for d in self.decay_events]), 3) if self.decay_events else 0,
            "shortest_halflife": min(
                (d for d in self.decay_events if d.half_life != float('inf')),
                key=lambda d: d.half_life, default=None
            ),
            "most_unstable": [
                {"name": d.concept_name, "type": d.decay_type,
                 "half_life": d.half_life, "stability": d.stability_index}
                for d in self.decay_events[:10] if d.stability_index < 0.5
            ]
        }


# ============================================================
# 生命周期分析引擎
# ============================================================

class LifecycleEngine:
    """学术生命周期分析引擎"""

    def __init__(self):
        self.profiles: List[LifecycleProfile] = []
        self.profile_map: Dict[str, LifecycleProfile] = {}

    def analyze_lifecycle(self, atoms, bonds, decay_map: Dict = None) -> List[LifecycleProfile]:
        """分析所有概念的生命周期"""
        self.profiles = []
        self.profile_map = {}
        if not atoms:
            return []

        scores = [a.score for a in atoms]
        freqs = [a.frequency for a in atoms]
        max_score = max(scores) if scores else 1
        mean_freq = np.mean(freqs) if freqs else 1

        connectivity = Counter()
        for bond in bonds:
            connectivity[bond.atom1] += 1
            connectivity[bond.atom2] += 1

        for atom in atoms:
            conn = connectivity.get(atom.name, 0)
            decay = decay_map.get(atom.name) if decay_map else None

            # 计算活力
            norm_score = atom.score / max_score if max_score > 0 else 0
            norm_freq = atom.frequency / (mean_freq * 2) if mean_freq > 0 else 0
            vitality = min(1.0, (norm_score * 0.6 + min(1, norm_freq) * 0.4))

            # 年龄指数（高频低分 = 老旧；低频高分 = 新兴）
            if atom.frequency > 0 and atom.score > 0:
                age = 1 - (atom.score / max_score) * (1 / (1 + atom.frequency / mean_freq))
            else:
                age = 0.5
            age = max(0, min(1, age))

            # 确定生命周期阶段
            phase = self._classify_phase(vitality, age, conn, decay)

            # 成长/衰退速率
            stability = decay.stability_index if decay else 0.5
            growth_rate = vitality * (1 - age) * 0.1
            decline_rate = (1 - stability) * age * 0.1

            profile = LifecycleProfile(
                concept_name=atom.name,
                current_phase=phase,
                birth_signal=round(atom.score * (1 - age), 2),
                growth_rate=round(growth_rate, 4),
                peak_energy=round(atom.total_energy * 1.2, 2),
                current_energy=round(atom.total_energy, 2),
                decline_rate=round(decline_rate, 4),
                estimated_lifespan=round(1 / (decline_rate + 0.01), 1),
                age_index=round(age, 3),
                vitality=round(vitality, 3)
            )
            self.profiles.append(profile)
            self.profile_map[atom.name] = profile

        self.profiles.sort(key=lambda p: p.vitality, reverse=True)
        return self.profiles

    def _classify_phase(self, vitality, age, connectivity, decay) -> str:
        """分类生命周期阶段"""
        if age < 0.15 and vitality > 0.3:
            return LifecyclePhase.EMBRYO
        elif age < 0.35 and vitality > 0.5:
            return LifecyclePhase.GROWTH
        elif vitality > 0.6:
            return LifecyclePhase.MATURITY
        elif vitality > 0.3:
            return LifecyclePhase.PLATEAU
        elif vitality > 0.1:
            return LifecyclePhase.DECLINE
        else:
            return LifecyclePhase.FOSSIL

    def get_summary(self) -> Dict:
        """生命周期摘要"""
        phase_counts = Counter(p.current_phase for p in self.profiles)
        return {
            "total_profiled": len(self.profiles),
            "phase_distribution": dict(phase_counts),
            "avg_vitality": round(np.mean([p.vitality for p in self.profiles]), 3) if self.profiles else 0,
            "fossils": [p.concept_name for p in self.profiles if p.is_fossil],
            "embryos": [p.concept_name for p in self.profiles
                        if p.current_phase == LifecyclePhase.EMBRYO][:10],
            "top_vital": [
                {"name": p.concept_name, "phase": p.current_phase,
                 "vitality": p.vitality, "age": p.age_index}
                for p in self.profiles[:10]
            ]
        }

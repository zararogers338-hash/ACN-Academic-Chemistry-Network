"""
ACN v7.0 - Quantum Chemistry Models
量子化学核心模型体系：可计算的结构模型

v7.0新增概念化学属性：
- 共振稳定性 (resonance_stability)
- 能垒高度 (energy_barrier)
- 电负性偏置 (electronegativity_bias)
- 自由基指数 (radical_index)

新增结构模式识别：
- 共轭体系 / 杂环结构 / 交联网络 / 亚稳态结构
"""

import math
import logging
import random
from typing import List, Dict, Tuple, Optional, Set
from dataclasses import dataclass, field
from collections import defaultdict, Counter
from enum import Enum
import numpy as np

logger = logging.getLogger(__name__)


# ============================================================
# 基础数据结构
# ============================================================

class BondType(Enum):
    """键类型：弱关联/中等/强关联"""
    SINGLE = 1      # 单键 - 弱关联
    DOUBLE = 2      # 双键 - 中等关联
    TRIPLE = 3      # 三键 - 强关联
    AROMATIC = 1.5  # 芳香键 - 离域稳定
    HYDROGEN = 0.5  # 氢键 - 弱相互作用
    IONIC = 2.5     # 离子键 - 强电荷吸引

    @property
    def label(self):
        labels = {
            1: "单键(弱关联)", 2: "双键(中关联)", 3: "三键(强关联)",
            1.5: "芳香键(离域稳定)", 0.5: "氢键(弱作用)", 2.5: "离子键(强吸引)"
        }
        return labels.get(self.value, str(self.value))


class OrbitalType(Enum):
    """轨道类型"""
    S = "s"       # 球形 - 各向同性影响
    P = "p"       # 哑铃形 - 方向性影响
    D = "d"       # 花瓣形 - 复杂影响
    F = "f"       # 复杂 - 多维影响
    SP3 = "sp3"   # 正四面体混成
    SP2 = "sp2"   # 平面三角混成
    SP = "sp"     # 线性混成


class PhaseState(Enum):
    """相态"""
    SOLID = "固态"       # 稳定学科
    LIQUID = "液态"      # 活跃流动学科
    GAS = "气态"         # 高度分散、新兴领域
    PLASMA = "等离子态"  # 极端创新/颠覆
    SUPERCRITICAL = "超临界态"  # 跨学科融合


@dataclass
class AcademicAtom:
    """学术原子 - 论文/概念的原子化表示"""
    name: str                           # 概念名称
    atomic_number: int = 1              # 原子序数（重要性排序）
    mass: float = 1.0                   # 质量（影响力）
    charge: float = 0.0                 # 电荷（正=输出影响, 负=吸收影响）
    electronegativity: float = 2.5      # 电负性（吸引关注的能力）
    ionization_energy: float = 10.0     # 电离能（脱离原学科的难度）
    electron_affinity: float = 1.0      # 电子亲和能（吸纳新概念的能力）
    valence_electrons: int = 4          # 价电子数（可形成的连接数）
    energy_level: int = 1               # 能级
    orbital_type: str = "s"             # 轨道类型
    score: float = 0.0                  # 原始得分
    frequency: int = 0                  # 频率
    concept_type: str = "general"       # 概念类型
    source_doc: str = ""                # 来源文档
    is_excited: bool = False            # 是否处于激发态
    zero_point_energy: float = 0.5      # 零点能（最低存在强度）
    # v7.0 新增概念化学属性
    resonance_stability: float = 0.5    # 共振稳定性：多路径解释下保持结构一致的能力
    energy_barrier: float = 0.5         # 能垒高度：从边缘进入主流共识所需的最小外部能量
    electronegativity_bias: float = 0.0 # 电负性偏置：跨学科中吸引(+)或排斥(-)其他概念的倾向
    radical_index: float = 0.0          # 自由基指数：脱离原有体系引发链式反应的倾向

    @property
    def effective_nuclear_charge(self) -> float:
        """有效核电荷 = 核心影响力"""
        return self.mass * (1 + self.charge * 0.1)

    @property
    def total_energy(self) -> float:
        """总能量 = 得分 + 零点能"""
        return max(self.score, self.zero_point_energy)


@dataclass
class ChemicalBond:
    """化学键 - 概念间的关系"""
    atom1: str
    atom2: str
    bond_type: BondType = BondType.SINGLE
    bond_order: float = 1.0             # 键级
    bond_energy: float = 1.0            # 键能（关系强度）
    bond_length: float = 1.0            # 键长（概念距离，越短越紧密）
    is_conjugated: bool = False         # 是否共轭
    is_aromatic: bool = False           # 是否芳香
    polarity: float = 0.0              # 极性（-1到1，0为非极性）

    @property
    def stability(self) -> float:
        """键稳定性"""
        base = self.bond_energy * self.bond_order
        if self.is_aromatic:
            base *= 1.5  # 芳香额外稳定
        if self.is_conjugated:
            base *= 1.2  # 共轭增强
        return base


@dataclass
class ElectronCloud:
    """电子云 - 概率密度分布"""
    center: str                         # 中心概念
    probability_density: Dict[str, float] = field(default_factory=dict)  # {区域: 概率密度}
    wave_function_amplitude: float = 1.0  # 波函数振幅
    quantum_numbers: Tuple[int, int, int, float] = (1, 0, 0, 0.5)  # n,l,ml,ms
    spatial_extent: float = 1.0         # 空间范围

    def get_probability(self, region: str) -> float:
        """获取某区域的概率"""
        return self.probability_density.get(region, 0.0)

    def perturbation(self, removed_concept: str, strength: float = 0.1) -> Dict[str, float]:
        """波函数扰动 - 移除概念导致分布变化"""
        new_density = {}
        total_removed = self.probability_density.get(removed_concept, 0.0)
        remaining = {k: v for k, v in self.probability_density.items() if k != removed_concept}
        total_remaining = sum(remaining.values())
        if total_remaining > 0:
            for k, v in remaining.items():
                new_density[k] = v + (total_removed * v / total_remaining) * strength
        return new_density


@dataclass
class SpectralLine:
    """光谱线 - 学术跃迁"""
    source_level: int                   # 初始能级
    target_level: int                   # 目标能级
    wavelength: float = 0.0            # 波长（对应学科/研究尺度）
    intensity: float = 1.0             # 强度
    transition_type: str = "emission"   # emission/absorption
    concept_name: str = ""              # 对应概念

    @property
    def energy_change(self) -> float:
        """能量变化"""
        return abs(self.target_level - self.source_level)

    @property
    def frequency(self) -> float:
        """频率 (E=hv)"""
        if self.wavelength > 0:
            return 1.0 / self.wavelength
        return self.energy_change

    @property
    def color_category(self) -> str:
        """波长对应的学科颜色分类"""
        if self.wavelength < 400:
            return "紫外(前沿理论)"
        elif self.wavelength < 450:
            return "紫(数学/逻辑)"
        elif self.wavelength < 495:
            return "蓝(物理/工程)"
        elif self.wavelength < 570:
            return "绿(生物/环境)"
        elif self.wavelength < 590:
            return "黄(化学/材料)"
        elif self.wavelength < 620:
            return "橙(社会/经济)"
        elif self.wavelength < 750:
            return "红(人文/艺术)"
        else:
            return "红外(应用/产业)"


@dataclass
class PotentialEnergySurface:
    """势能面 - 学术发展地形"""
    landscape: Dict[str, float] = field(default_factory=dict)  # {状态: 能量}
    transition_states: List[Dict] = field(default_factory=list)
    minimum_energy_path: List[str] = field(default_factory=list)
    global_minimum: str = ""
    activation_barriers: Dict[str, float] = field(default_factory=dict)


@dataclass
class PhaseTransition:
    """相变 - 学科临界现象"""
    from_phase: PhaseState
    to_phase: PhaseState
    critical_temperature: float = 0.0   # 临界温度（活跃度阈值）
    latent_heat: float = 0.0            # 潜热（变革所需能量）
    order_parameter: float = 0.0        # 序参量
    affected_concepts: List[str] = field(default_factory=list)


# ============================================================
# 1. 卢瑟福行星模型
# ============================================================

class RutherfordModel:
    """
    卢瑟福行星模型
    - 核心论文/概念 = 原子核
    - 引用/衍生工作 = 围绕运行的电子
    - 核强度 = 论文核心影响力
    - 轨道半径 = 研究距离/相关度
    - 电离状态 = 论文脱离原学科
    - 轨道跃迁 = 研究方向改变
    """

    def __init__(self):
        self.nuclei: Dict[str, AcademicAtom] = {}     # 核心（高分概念）
        self.electrons: Dict[str, List[AcademicAtom]] = {}  # 围绕每个核心的电子
        self.orbital_radii: Dict[str, Dict[str, float]] = {}  # 轨道半径

    def build_atomic_structure(self, atoms: List[AcademicAtom], threshold_percentile: float = 0.8):
        """构建原子结构：高分概念为核，低分为电子"""
        if not atoms:
            return

        scores = [a.total_energy for a in atoms]
        threshold = np.percentile(scores, threshold_percentile * 100)

        self.nuclei = {}
        self.electrons = {}
        self.orbital_radii = {}

        nuclei_list = [a for a in atoms if a.total_energy >= threshold]
        electron_list = [a for a in atoms if a.total_energy < threshold]

        for nucleus in nuclei_list:
            self.nuclei[nucleus.name] = nucleus
            self.electrons[nucleus.name] = []
            self.orbital_radii[nucleus.name] = {}

        # 将电子分配到最近的核
        for electron in electron_list:
            best_nucleus = None
            best_distance = float('inf')
            for nuc_name, nuc in self.nuclei.items():
                dist = abs(nuc.total_energy - electron.total_energy)
                if dist < best_distance:
                    best_distance = dist
                    best_nucleus = nuc_name
            if best_nucleus:
                self.electrons[best_nucleus].append(electron)
                self.orbital_radii[best_nucleus][electron.name] = best_distance

    def get_nuclear_strength(self, nucleus_name: str) -> float:
        """核强度 = 核心影响力"""
        if nucleus_name not in self.nuclei:
            return 0.0
        nucleus = self.nuclei[nucleus_name]
        electron_count = len(self.electrons.get(nucleus_name, []))
        return nucleus.total_energy * (1 + electron_count * 0.1)

    def get_orbital_radius(self, nucleus: str, electron: str) -> float:
        """获取轨道半径"""
        return self.orbital_radii.get(nucleus, {}).get(electron, float('inf'))

    def check_ionization(self, nucleus: str, electron: str) -> Dict:
        """检查电离状态 - 是否脱离原学科"""
        radius = self.get_orbital_radius(nucleus, electron)
        nuc = self.nuclei.get(nucleus)
        if not nuc:
            return {"ionized": False}
        ionization_threshold = nuc.ionization_energy
        is_ionized = radius > ionization_threshold
        return {
            "ionized": is_ionized,
            "radius": radius,
            "threshold": ionization_threshold,
            "description": "已电离(跨领域吸收)" if is_ionized else "束缚态(学科内)"
        }

    def simulate_orbital_transition(self, nucleus: str, electron: str,
                                     target_level: int) -> Optional[SpectralLine]:
        """模拟轨道跃迁"""
        for e in self.electrons.get(nucleus, []):
            if e.name == electron:
                source_level = e.energy_level
                if target_level == source_level:
                    return None
                wavelength = 100.0 / abs(target_level - source_level)
                transition_type = "emission" if target_level < source_level else "absorption"
                e.energy_level = target_level
                return SpectralLine(
                    source_level=source_level,
                    target_level=target_level,
                    wavelength=wavelength,
                    intensity=abs(target_level - source_level),
                    transition_type=transition_type,
                    concept_name=electron
                )
        return None

    def get_structure_summary(self) -> Dict:
        """获取结构摘要"""
        summary = {
            "nuclei_count": len(self.nuclei),
            "total_electrons": sum(len(v) for v in self.electrons.values()),
            "nuclei": {}
        }
        for name, nuc in self.nuclei.items():
            electrons = self.electrons.get(name, [])
            summary["nuclei"][name] = {
                "strength": round(self.get_nuclear_strength(name), 2),
                "mass": round(nuc.mass, 2),
                "electron_count": len(electrons),
                "electrons": [e.name for e in electrons[:10]],
                "avg_orbital_radius": round(
                    np.mean(list(self.orbital_radii.get(name, {1: 1}).values())), 2
                ) if self.orbital_radii.get(name) else 0
            }
        return summary


# ============================================================
# 2. 薛定谔模型与电子云
# ============================================================

class SchrodingerModel:
    """
    薛定谔模型
    - 概率密度描述论文在知识空间中出现的可能性
    - 电子云 = 研究成果的概率分布
    - 波函数扰动 = 缺失论文导致整体分布变化
    """

    def __init__(self):
        self.clouds: Dict[str, ElectronCloud] = {}
        self.wave_functions: Dict[str, np.ndarray] = {}

    def build_probability_clouds(self, atoms: List[AcademicAtom],
                                  bonds: List[ChemicalBond]):
        """构建概率云"""
        self.clouds = {}
        # 每个原子创建电子云
        for atom in atoms:
            density = {}
            # 自身概率
            density[atom.name] = atom.total_energy / 100.0
            self.clouds[atom.name] = ElectronCloud(
                center=atom.name,
                probability_density=density,
                wave_function_amplitude=atom.total_energy / 50.0,
                spatial_extent=1.0 / (atom.electronegativity + 0.1)
            )

        # 根据键更新概率扩散
        for bond in bonds:
            if bond.atom1 in self.clouds and bond.atom2 in self.clouds:
                overlap = bond.bond_energy * 0.1
                self.clouds[bond.atom1].probability_density[bond.atom2] = overlap
                self.clouds[bond.atom2].probability_density[bond.atom1] = overlap

        # 归一化
        for name, cloud in self.clouds.items():
            total = sum(cloud.probability_density.values())
            if total > 0:
                cloud.probability_density = {
                    k: v / total for k, v in cloud.probability_density.items()
                }

    def get_uncertainty(self, concept: str) -> float:
        """获取概念的不确定性（海森堡类比）"""
        cloud = self.clouds.get(concept)
        if not cloud:
            return 1.0
        probs = list(cloud.probability_density.values())
        if not probs:
            return 1.0
        # 信息熵作为不确定性度量
        entropy = -sum(p * math.log(p + 1e-10) for p in probs)
        return entropy

    def simulate_perturbation(self, removed_concept: str) -> Dict[str, Dict[str, float]]:
        """模拟波函数扰动 - 移除一个概念后的分布变化"""
        changes = {}
        for name, cloud in self.clouds.items():
            if removed_concept in cloud.probability_density:
                new_density = cloud.perturbation(removed_concept)
                changes[name] = new_density
        return changes

    def get_superposition_state(self, concepts: List[str]) -> Dict[str, float]:
        """获取概念叠加态 - 多个概念的联合概率"""
        joint = defaultdict(float)
        for c in concepts:
            cloud = self.clouds.get(c)
            if cloud:
                for region, prob in cloud.probability_density.items():
                    joint[region] += prob
        total = sum(joint.values())
        if total > 0:
            joint = {k: v / total for k, v in joint.items()}
        return dict(joint)

    def get_cloud_summary(self) -> Dict:
        """电子云摘要"""
        return {
            "cloud_count": len(self.clouds),
            "avg_uncertainty": round(np.mean([
                self.get_uncertainty(c) for c in self.clouds
            ]), 3) if self.clouds else 0,
            "top_dense_regions": sorted(
                [(name, max(c.probability_density.values()) if c.probability_density else 0)
                 for name, c in self.clouds.items()],
                key=lambda x: x[1], reverse=True
            )[:10]
        }


# ============================================================
# 3. 光谱模型与跃迁
# ============================================================

class SpectralModel:
    """
    光谱模型
    - 学术能级
    - 跃迁 = 研究方向变化
    - 波长/频段 = 学科或研究尺度
    - 电离/激发态 = 高风险/高创新研究
    """

    def __init__(self):
        self.energy_levels: Dict[str, int] = {}
        self.spectral_lines: List[SpectralLine] = []
        self.absorption_spectrum: List[float] = []
        self.emission_spectrum: List[float] = []

    def assign_energy_levels(self, atoms: List[AcademicAtom]):
        """分配学术能级"""
        if not atoms:
            return
        sorted_atoms = sorted(atoms, key=lambda a: a.total_energy)
        max_levels = min(7, len(atoms))  # 最多7个能级（类似电子壳层）
        for i, atom in enumerate(sorted_atoms):
            level = min(int(i / len(sorted_atoms) * max_levels) + 1, max_levels)
            self.energy_levels[atom.name] = level
            atom.energy_level = level

    def detect_transitions(self, atoms: List[AcademicAtom],
                           bonds: List[ChemicalBond]) -> List[SpectralLine]:
        """检测跃迁 - 通过键连接的不同能级概念"""
        self.spectral_lines = []
        for bond in bonds:
            level1 = self.energy_levels.get(bond.atom1, 1)
            level2 = self.energy_levels.get(bond.atom2, 1)
            if level1 != level2:
                wavelength = 380 + (700 - 380) * (1 - bond.bond_energy / 10.0)
                wavelength = max(100, min(1000, wavelength))
                line = SpectralLine(
                    source_level=max(level1, level2),
                    target_level=min(level1, level2),
                    wavelength=wavelength,
                    intensity=bond.bond_energy,
                    transition_type="emission" if level1 > level2 else "absorption",
                    concept_name=f"{bond.atom1}→{bond.atom2}"
                )
                self.spectral_lines.append(line)
        return self.spectral_lines

    def get_excited_states(self, atoms: List[AcademicAtom]) -> List[str]:
        """获取激发态概念（高风险/高创新）"""
        if not atoms:
            return []
        max_level = max(self.energy_levels.values()) if self.energy_levels else 1
        threshold = max_level * 0.7
        return [name for name, level in self.energy_levels.items() if level >= threshold]

    def get_spectrum_data(self) -> Dict:
        """获取光谱数据用于可视化"""
        emission = []
        absorption = []
        for line in self.spectral_lines:
            entry = {
                "wavelength": round(line.wavelength, 1),
                "intensity": round(line.intensity, 2),
                "concept": line.concept_name,
                "energy_change": line.energy_change,
                "color": line.color_category
            }
            if line.transition_type == "emission":
                emission.append(entry)
            else:
                absorption.append(entry)
        return {
            "emission": sorted(emission, key=lambda x: x["wavelength"]),
            "absorption": sorted(absorption, key=lambda x: x["wavelength"]),
            "total_lines": len(self.spectral_lines),
            "energy_levels": dict(sorted(self.energy_levels.items(), key=lambda x: x[1]))
        }


# ============================================================
# 4. 势能面与过渡态
# ============================================================

class PotentialEnergySurfaceModel:
    """
    势能面模型
    - 学术发展是势能地形，非线性路径
    - 研究沿最低能路径演化
    - 过渡态 = 范式转移前的高不稳定状态
    - 零点能 = 即使引用为零，思想仍有最低存在强度
    """

    def __init__(self):
        self.surface = PotentialEnergySurface()
        self.reaction_coordinates: Dict[str, float] = {}

    def build_surface(self, atoms: List[AcademicAtom], bonds: List[ChemicalBond]):
        """构建势能面"""
        if not atoms:
            return

        # 每个概念的能量位置
        for atom in atoms:
            self.surface.landscape[atom.name] = atom.total_energy

        # 寻找过渡态（高能量、高连接度的节点）
        connectivity = Counter()
        for bond in bonds:
            connectivity[bond.atom1] += 1
            connectivity[bond.atom2] += 1

        energy_list = [a.total_energy for a in atoms]
        p70 = np.percentile(energy_list, 70)

        for atom in atoms:
            energy = atom.total_energy
            conn = connectivity.get(atom.name, 0)
            # 过渡态：高能量 + 高连接 + 非主流
            if energy > p70 and conn >= 3:
                self.surface.transition_states.append({
                    "name": atom.name,
                    "energy": energy,
                    "connectivity": conn,
                    "stability": "不稳定(过渡态)"
                })

        # 最低能路径（贪心近似）
        self._find_minimum_energy_path(atoms, bonds)

        # 全局最小值
        if self.surface.landscape:
            self.surface.global_minimum = min(
                self.surface.landscape, key=self.surface.landscape.get
            )

    def _find_minimum_energy_path(self, atoms: List[AcademicAtom],
                                   bonds: List[ChemicalBond]):
        """寻找最低能路径"""
        if not atoms or not bonds:
            return

        # 构建邻接表
        adj = defaultdict(list)
        for bond in bonds:
            adj[bond.atom1].append((bond.atom2, bond.bond_energy))
            adj[bond.atom2].append((bond.atom1, bond.bond_energy))

        # 从最高能开始贪心下降
        sorted_atoms = sorted(atoms, key=lambda a: a.total_energy, reverse=True)
        if not sorted_atoms:
            return

        path = [sorted_atoms[0].name]
        visited = {sorted_atoms[0].name}

        current = sorted_atoms[0].name
        for _ in range(min(20, len(atoms))):
            neighbors = [(n, e) for n, e in adj.get(current, []) if n not in visited]
            if not neighbors:
                break
            # 选择能量最低的邻居
            next_node = min(neighbors, key=lambda x: self.surface.landscape.get(x[0], 999))
            path.append(next_node[0])
            visited.add(next_node[0])
            current = next_node[0]

        self.surface.minimum_energy_path = path

    def get_activation_barrier(self, start: str, end: str) -> float:
        """计算活化能（两点间的能量差）"""
        e1 = self.surface.landscape.get(start, 0)
        e2 = self.surface.landscape.get(end, 0)
        return max(0, e2 - e1)

    def get_surface_summary(self) -> Dict:
        """势能面摘要"""
        return {
            "landscape_points": len(self.surface.landscape),
            "transition_states": len(self.surface.transition_states),
            "global_minimum": self.surface.global_minimum,
            "minimum_energy_path": self.surface.minimum_energy_path[:10],
            "transition_state_details": self.surface.transition_states[:5],
            "energy_range": {
                "min": round(min(self.surface.landscape.values()), 2) if self.surface.landscape else 0,
                "max": round(max(self.surface.landscape.values()), 2) if self.surface.landscape else 0
            }
        }


# ============================================================
# 5. 相变与涌现模型
# ============================================================

class PhaseTransitionModel:
    """
    相变与涌现
    - 学科爆发、崩塌、转向的临界现象
    - 涌现 = 学科与方向是统计意义上的整体涌现
    - 相变 = 活跃度超过临界点时的集体行为突变
    """

    def __init__(self):
        self.concept_phases: Dict[str, PhaseState] = {}
        self.transitions: List[PhaseTransition] = []
        self.order_parameter_history: List[float] = []

    def assign_phases(self, atoms: List[AcademicAtom], bonds: List[ChemicalBond]):
        """根据概念特征分配相态"""
        if not atoms:
            return

        connectivity = Counter()
        for bond in bonds:
            connectivity[bond.atom1] += 1
            connectivity[bond.atom2] += 1

        energy_list = [a.total_energy for a in atoms]
        score_list = [a.score for a in atoms]
        p80_energy = np.percentile(energy_list, 80)
        p60_score = np.percentile(score_list, 60)
        p50_energy = np.percentile(energy_list, 50)

        for atom in atoms:
            conn = connectivity.get(atom.name, 0)
            energy = atom.total_energy
            score = atom.score

            # 相态判定规则
            if conn >= 5 and energy > p80_energy:
                phase = PhaseState.PLASMA  # 高连接+高能量 = 颠覆性
            elif conn >= 3 and score > p60_score:
                phase = PhaseState.LIQUID  # 活跃流动
            elif conn >= 2:
                phase = PhaseState.SOLID   # 稳定
            elif energy > p50_energy:
                phase = PhaseState.GAS     # 分散、新兴
            else:
                phase = PhaseState.SOLID   # 默认稳定

            self.concept_phases[atom.name] = phase

    def detect_phase_transitions(self, atoms: List[AcademicAtom]) -> List[PhaseTransition]:
        """检测相变"""
        self.transitions = []
        scores = [a.score for a in atoms]
        if not scores:
            return []

        mean_score = np.mean(scores)
        std_score = np.std(scores)

        for atom in atoms:
            current_phase = self.concept_phases.get(atom.name, PhaseState.SOLID)
            # 检测异常高活跃（可能发生相变）
            if atom.score > mean_score + 2 * std_score:
                transition = PhaseTransition(
                    from_phase=PhaseState.SOLID,
                    to_phase=PhaseState.PLASMA,
                    critical_temperature=mean_score + 2 * std_score,
                    latent_heat=atom.score - mean_score,
                    order_parameter=atom.score / (max(scores) + 1e-6),
                    affected_concepts=[atom.name]
                )
                self.transitions.append(transition)

        return self.transitions

    def calculate_order_parameter(self, atoms: List[AcademicAtom]) -> float:
        """计算序参量 - 系统有序程度"""
        if not atoms:
            return 0.0
        phases = [self.concept_phases.get(a.name, PhaseState.SOLID) for a in atoms]
        phase_counts = Counter(phases)
        dominant = phase_counts.most_common(1)[0][1] if phase_counts else 0
        return dominant / len(atoms)

    def detect_emergence(self, atoms: List[AcademicAtom],
                         bonds: List[ChemicalBond]) -> List[Dict]:
        """检测涌现现象 - 统计意义上的集体行为"""
        if not atoms:
            return []
        emergent_clusters = []
        median_energy = np.median([a.total_energy for a in atoms])
        # 检测高度互联的概念簇
        adj = defaultdict(set)
        for bond in bonds:
            adj[bond.atom1].add(bond.atom2)
            adj[bond.atom2].add(bond.atom1)

        visited = set()
        for atom in atoms:
            if atom.name in visited:
                continue
            # BFS找连通分量
            cluster = set()
            queue = [atom.name]
            while queue:
                current = queue.pop(0)
                if current in visited:
                    continue
                visited.add(current)
                cluster.add(current)
                for neighbor in adj.get(current, set()):
                    if neighbor not in visited:
                        queue.append(neighbor)

            if len(cluster) >= 3:
                avg_energy = np.mean([
                    next((a.total_energy for a in atoms if a.name == c), 0)
                    for c in cluster
                ])
                emergent_clusters.append({
                    "concepts": list(cluster)[:15],
                    "size": len(cluster),
                    "avg_energy": round(avg_energy, 2),
                    "emergent_property": "高能涌现簇" if avg_energy > median_energy else "稳定结构簇"
                })

        return sorted(emergent_clusters, key=lambda x: x["size"], reverse=True)[:10]

    def get_phase_summary(self) -> Dict:
        """相态摘要"""
        phase_counts = Counter(self.concept_phases.values())
        return {
            "phase_distribution": {p.value: c for p, c in phase_counts.items()},
            "transitions_detected": len(self.transitions),
            "transition_details": [
                {
                    "from": t.from_phase.value,
                    "to": t.to_phase.value,
                    "concepts": t.affected_concepts[:5],
                    "latent_heat": round(t.latent_heat, 2)
                } for t in self.transitions[:5]
            ]
        }


# ============================================================
# 6. 化学势与自由能模型
# ============================================================

class ChemicalPotentialModel:
    """
    化学势与自由能
    - 化学势 = 思想传播的内在驱动力
    - 自由能最小化 = 学术发展遵循阻力最小
    - 非平衡态 = 学术系统长期处于非平衡状态
    - 耗散结构 = 学科依赖持续资源输入维持结构
    """

    def __init__(self):
        self.chemical_potentials: Dict[str, float] = {}
        self.free_energies: Dict[str, float] = {}
        self.entropy_values: Dict[str, float] = {}
        self.dissipation_rates: Dict[str, float] = {}

    def calculate_chemical_potential(self, atoms: List[AcademicAtom],
                                     bonds: List[ChemicalBond]):
        """计算化学势 μ = ∂G/∂n"""
        # 连接度
        connectivity = Counter()
        bond_energies = defaultdict(float)
        for bond in bonds:
            connectivity[bond.atom1] += 1
            connectivity[bond.atom2] += 1
            bond_energies[bond.atom1] += bond.bond_energy
            bond_energies[bond.atom2] += bond.bond_energy

        for atom in atoms:
            conn = connectivity.get(atom.name, 0)
            be = bond_energies.get(atom.name, 0)
            # 化学势 = 内在影响力 - 已消耗的连接能量
            mu = atom.total_energy - be * 0.1 + atom.electronegativity * conn * 0.05
            self.chemical_potentials[atom.name] = mu

    def calculate_free_energy(self, atoms: List[AcademicAtom],
                               bonds: List[ChemicalBond], temperature: float = 1.0):
        """计算自由能 G = H - TS"""
        self.calculate_chemical_potential(atoms, bonds)

        for atom in atoms:
            # 焓 H ≈ 总能量
            enthalpy = atom.total_energy
            # 熵 S ≈ 连接多样性
            connected = set()
            for bond in bonds:
                if bond.atom1 == atom.name:
                    connected.add(bond.atom2)
                elif bond.atom2 == atom.name:
                    connected.add(bond.atom1)
            if connected:
                types = Counter()
                for c in connected:
                    for a in atoms:
                        if a.name == c:
                            types[a.concept_type] += 1
                total = sum(types.values())
                entropy = -sum((v / total) * math.log(v / total + 1e-10) for v in types.values())
            else:
                entropy = 0

            self.entropy_values[atom.name] = entropy
            self.free_energies[atom.name] = enthalpy - temperature * entropy

    def get_minimum_free_energy_path(self) -> List[Tuple[str, float]]:
        """获取自由能最小化路径"""
        if not self.free_energies:
            return []
        return sorted(self.free_energies.items(), key=lambda x: x[1])[:15]

    def calculate_dissipation(self, atoms: List[AcademicAtom]) -> Dict[str, float]:
        """计算耗散率 - 学科维持结构所需的资源输入"""
        for atom in atoms:
            # 耗散率 ∝ 能量 × (1 - 稳定性)
            stability = min(1.0, atom.frequency / 10.0)
            self.dissipation_rates[atom.name] = atom.total_energy * (1 - stability) * 0.1
        return self.dissipation_rates

    def get_thermodynamics_summary(self) -> Dict:
        """热力学摘要"""
        return {
            "avg_chemical_potential": round(np.mean(list(self.chemical_potentials.values())), 3) if self.chemical_potentials else 0,
            "avg_free_energy": round(np.mean(list(self.free_energies.values())), 3) if self.free_energies else 0,
            "avg_entropy": round(np.mean(list(self.entropy_values.values())), 3) if self.entropy_values else 0,
            "min_free_energy_concepts": self.get_minimum_free_energy_path()[:5],
            "highest_potential": sorted(
                self.chemical_potentials.items(), key=lambda x: x[1], reverse=True
            )[:5] if self.chemical_potentials else [],
            "total_dissipation": round(sum(self.dissipation_rates.values()), 3) if self.dissipation_rates else 0
        }


# ============================================================
# 7. 路径积分模型
# ============================================================

class PathIntegralModel:
    """
    路径积分思想
    - 学术演化是多路径叠加的结果
    - 每条路径有权重（概率幅）
    - 最终结果是所有可能路径的加权求和
    """

    def __init__(self):
        self.paths: List[Dict] = []
        self.path_weights: List[float] = []

    def enumerate_paths(self, atoms: List[AcademicAtom], bonds: List[ChemicalBond],
                        start: str, max_depth: int = 5, max_paths: int = 50) -> List[Dict]:
        """枚举从起点出发的所有路径"""
        adj = defaultdict(list)
        for bond in bonds:
            adj[bond.atom1].append((bond.atom2, bond.bond_energy))
            adj[bond.atom2].append((bond.atom1, bond.bond_energy))

        self.paths = []
        self._dfs_paths(adj, start, [start], 0, max_depth, max_paths, set())
        return self.paths

    def _dfs_paths(self, adj, current, path, energy, max_depth, max_paths, visited):
        """DFS枚举路径"""
        if len(self.paths) >= max_paths:
            return
        if len(path) >= 2:
            weight = math.exp(-energy * 0.1)  # 玻尔兹曼权重
            self.paths.append({
                "path": list(path),
                "length": len(path),
                "total_energy": round(energy, 3),
                "weight": round(weight, 4)
            })
            self.path_weights.append(weight)

        if len(path) >= max_depth:
            return

        visited_local = visited | {current}
        for neighbor, bond_energy in adj.get(current, []):
            if neighbor not in visited_local:
                path.append(neighbor)
                self._dfs_paths(adj, neighbor, path, energy + bond_energy,
                               max_depth, max_paths, visited_local)
                path.pop()

    def get_dominant_path(self) -> Optional[Dict]:
        """获取主导路径（最高权重）"""
        if not self.paths:
            return None
        return max(self.paths, key=lambda p: p["weight"])

    def get_path_integral_result(self) -> Dict:
        """计算路径积分结果"""
        if not self.paths:
            return {"total_amplitude": 0, "dominant_path": None, "path_count": 0}

        total_weight = sum(self.path_weights)
        normalized_weights = [w / total_weight for w in self.path_weights] if total_weight > 0 else []

        # 目的地概率分布
        endpoint_probs = defaultdict(float)
        for path, weight in zip(self.paths, normalized_weights):
            endpoint = path["path"][-1]
            endpoint_probs[endpoint] += weight

        return {
            "total_amplitude": round(total_weight, 4),
            "path_count": len(self.paths),
            "dominant_path": self.get_dominant_path(),
            "endpoint_distribution": dict(sorted(
                endpoint_probs.items(), key=lambda x: x[1], reverse=True
            )[:10]),
            "avg_path_length": round(np.mean([p["length"] for p in self.paths]), 1)
        }


# ============================================================
# 化学结构分析器（键、芳香环、共轭、手性等）
# ============================================================

class StructuralAnalyzer:
    """
    化学结构分析
    - 芳香结构（苯环）: 核心关键词 + 辅助关键词形成稳定闭环
    - 共轭结构: 关键词之间形成信息增强链
    - 手性: 镜像不等价的研究方向
    - 金刚石/石墨/层流片状结构: 不同网络稳定形态
    """

    def __init__(self):
        self.aromatic_rings: List[List[str]] = []
        self.conjugated_chains: List[List[str]] = []
        self.chiral_pairs: List[Tuple[str, str]] = []
        self.structure_type: str = "amorphous"

    def detect_aromatic_rings(self, atoms: List[AcademicAtom],
                               bonds: List[ChemicalBond], min_ring_size: int = 3,
                               max_ring_size: int = 7) -> List[List[str]]:
        """检测芳香环结构（稳定闭环），仅搜索高连接节点"""
        adj = defaultdict(set)
        for bond in bonds:
            adj[bond.atom1].add(bond.atom2)
            adj[bond.atom2].add(bond.atom1)

        self.aromatic_rings = []
        visited_rings = set()

        # 只对连接度>=2的前30个节点搜索环（避免性能爆炸）
        candidates = sorted(atoms, key=lambda a: len(adj.get(a.name, set())), reverse=True)
        candidates = [a for a in candidates if len(adj.get(a.name, set())) >= 2][:30]

        for atom in candidates:
            if len(self.aromatic_rings) >= 20:
                break
            rings = self._find_rings(adj, atom.name, min_ring_size, max_ring_size)
            for ring in rings:
                ring_key = tuple(sorted(ring))
                if ring_key not in visited_rings:
                    visited_rings.add(ring_key)
                    self.aromatic_rings.append(ring)

        return self.aromatic_rings[:20]

    def _find_rings(self, adj, start, min_size, max_size) -> List[List[str]]:
        """查找包含start的环（带搜索量限制）"""
        rings = []
        search_count = 0
        max_search = 500  # 每个起点最多搜索500次

        def dfs(current, path, path_set, depth):
            nonlocal search_count
            if search_count >= max_search:
                return
            if depth > max_size:
                return
            for neighbor in adj.get(current, set()):
                search_count += 1
                if search_count >= max_search:
                    return
                if neighbor == start and len(path) >= min_size:
                    rings.append(list(path))
                    if len(rings) >= 5:
                        return
                elif neighbor not in path_set and depth < max_size:
                    path.append(neighbor)
                    path_set.add(neighbor)
                    dfs(neighbor, path, path_set, depth + 1)
                    path.pop()
                    path_set.discard(neighbor)
        dfs(start, [start], {start}, 1)
        return rings[:5]

    def detect_conjugated_chains(self, atoms: List[AcademicAtom],
                                  bonds: List[ChemicalBond]) -> List[List[str]]:
        """检测共轭链（信息增强链）"""
        # 找到交替键级的链
        adj = defaultdict(list)
        for bond in bonds:
            adj[bond.atom1].append((bond.atom2, bond.bond_order))
            adj[bond.atom2].append((bond.atom1, bond.bond_order))

        self.conjugated_chains = []
        visited = set()

        for atom in atoms:
            if atom.name in visited:
                continue
            chain = [atom.name]
            current = atom.name
            prev_order = None
            visited.add(current)

            for _ in range(20):
                found_next = False
                for neighbor, order in adj.get(current, []):
                    if neighbor not in visited:
                        if prev_order is None or abs(order - prev_order) > 0.3:
                            chain.append(neighbor)
                            visited.add(neighbor)
                            current = neighbor
                            prev_order = order
                            found_next = True
                            break
                if not found_next:
                    break

            if len(chain) >= 3:
                self.conjugated_chains.append(chain)

        return self.conjugated_chains[:15]

    def classify_network_structure(self, atoms: List[AcademicAtom],
                                    bonds: List[ChemicalBond]) -> Dict:
        """分类网络结构形态 v7.0：增加共轭/杂环/交联/亚稳态"""
        n_atoms = len(atoms)
        n_bonds = len(bonds)
        if n_atoms == 0:
            return {"type": "空", "description": "无节点"}

        density = 2 * n_bonds / (n_atoms * (n_atoms - 1)) if n_atoms > 1 else 0
        ring_count = len(self.aromatic_rings)
        chain_count = len(self.conjugated_chains)

        # v7.0 新结构度量
        conjugation_degree = self._calc_conjugation_degree(atoms, bonds)
        heterocyclic_score = self._calc_heterocyclic_score(atoms, bonds)
        crosslink_density = self._calc_crosslink_density(atoms, bonds)
        metastable_index = self._calc_metastable_index(atoms, bonds)

        # 分类逻辑（增强版）
        if crosslink_density > 0.6 and density > 0.2:
            self.structure_type = "交联网络"
            desc = "成熟学科中多路径不可逆耦合结构，高度稳定但难以变革"
        elif density > 0.3 and ring_count > 3:
            self.structure_type = "金刚石结构"
            desc = "高度互联、三维网状，类似金刚石的高硬度结构"
        elif heterocyclic_score > 0.5:
            self.structure_type = "杂环结构"
            desc = "跨学科但存在异质核心的理论体系，多种概念类型交织"
        elif conjugation_degree > 0.5 and chain_count > 3:
            self.structure_type = "共轭体系"
            desc = "跨领域但高度连续的概念流动，信息在链上增强传递"
        elif metastable_index > 0.6:
            self.structure_type = "亚稳态结构"
            desc = "看似稳定但随时可能崩解的理论集群，外部扰动即可引发重构"
        elif density > 0.1 and ring_count > 1:
            self.structure_type = "石墨结构"
            desc = "层状结构，层内紧密、层间松散"
        elif chain_count > 5:
            self.structure_type = "聚合物链"
            desc = "线性链状结构，概念依次连接"
        elif density < 0.05:
            self.structure_type = "气态分散"
            desc = "概念高度分散，关联性弱"
        else:
            self.structure_type = "非晶态"
            desc = "无明显规则结构"

        return {
            "type": self.structure_type,
            "description": desc,
            "density": round(density, 4),
            "ring_count": ring_count,
            "chain_count": chain_count,
            "rings": [r[:6] for r in self.aromatic_rings[:5]],
            "chains": [c[:6] for c in self.conjugated_chains[:5]],
            # v7.0 新结构度量
            "conjugation_degree": round(conjugation_degree, 3),
            "heterocyclic_score": round(heterocyclic_score, 3),
            "crosslink_density": round(crosslink_density, 3),
            "metastable_index": round(metastable_index, 3),
        }

    def _calc_conjugation_degree(self, atoms, bonds) -> float:
        """共轭度：交替键级模式的比例"""
        if len(bonds) < 2:
            return 0.0
        conjugated = sum(1 for b in bonds if b.is_conjugated)
        return conjugated / len(bonds)

    def _calc_heterocyclic_score(self, atoms, bonds) -> float:
        """杂环性：环中包含不同类型概念的程度"""
        if not self.aromatic_rings:
            return 0.0
        atom_types = {a.name: a.concept_type for a in atoms}
        hetero_scores = []
        for ring in self.aromatic_rings:
            types_in_ring = set(atom_types.get(n, "general") for n in ring)
            hetero_scores.append(min(1.0, (len(types_in_ring) - 1) / 2.0))
        return sum(hetero_scores) / len(hetero_scores) if hetero_scores else 0.0

    def _calc_crosslink_density(self, atoms, bonds) -> float:
        """交联度：高度连接节点（度>=3）的比例"""
        if not atoms:
            return 0.0
        adj_count = defaultdict(int)
        for b in bonds:
            adj_count[b.atom1] += 1
            adj_count[b.atom2] += 1
        high_connect = sum(1 for v in adj_count.values() if v >= 3)
        return high_connect / len(atoms)

    def _calc_metastable_index(self, atoms, bonds) -> float:
        """亚稳态指数：高风险+表面稳定的比例"""
        if not atoms:
            return 0.0
        metastable_count = 0
        for a in atoms:
            # 看似稳定（有键连接）但内在不稳定（高radical_index）
            has_bonds = any(b.atom1 == a.name or b.atom2 == a.name for b in bonds)
            if has_bonds and getattr(a, 'radical_index', 0) > 0.4:
                metastable_count += 1
        return metastable_count / len(atoms)


# ============================================================
# 统一量子化学引擎
# ============================================================

class QuantumChemistryEngine:
    """
    统一量子化学引擎 v5.0
    整合所有模型 + 催化/毒性/衰变/动力学/反事实
    """

    def __init__(self):
        self.rutherford = RutherfordModel()
        self.schrodinger = SchrodingerModel()
        self.spectral = SpectralModel()
        self.pes = PotentialEnergySurfaceModel()
        self.phase = PhaseTransitionModel()
        self.chemical_potential = ChemicalPotentialModel()
        self.path_integral = PathIntegralModel()
        self.structural = StructuralAnalyzer()

        # v5.0 新模块（延迟导入）
        self._catalysis = None
        self._toxicity = None
        self._decay = None
        self._lifecycle = None
        self._kinetics = None
        self._counterfactual = None
        self._spectral_shift = None
        self._chirality = None
        self._defect = None

        self.atoms: List[AcademicAtom] = []
        self.bonds: List[ChemicalBond] = []
        self._graph = None  # networkx graph ref
        self._built = False

    def _init_v5_modules(self):
        """延迟初始化v5模块"""
        from catalysis_toxicity import CatalysisEngine, ToxicityEngine
        from decay_lifecycle import DecayEngine, LifecycleEngine
        from reaction_kinetics import ReactionKineticsEngine
        from counterfactual import (CounterfactualEngine, SpectralShiftAnalyzer,
                                     ChiralityAnalyzer, DefectAnalyzer)
        self._catalysis = CatalysisEngine()
        self._toxicity = ToxicityEngine()
        self._decay = DecayEngine()
        self._lifecycle = LifecycleEngine()
        self._kinetics = ReactionKineticsEngine()
        self._counterfactual = CounterfactualEngine()
        self._spectral_shift = SpectralShiftAnalyzer()
        self._chirality = ChiralityAnalyzer()
        self._defect = DefectAnalyzer()

    @property
    def catalysis(self):
        if self._catalysis is None:
            self._init_v5_modules()
        return self._catalysis

    @property
    def toxicity(self):
        if self._toxicity is None:
            self._init_v5_modules()
        return self._toxicity

    @property
    def decay(self):
        if self._decay is None:
            self._init_v5_modules()
        return self._decay

    @property
    def lifecycle(self):
        if self._lifecycle is None:
            self._init_v5_modules()
        return self._lifecycle

    @property
    def kinetics(self):
        if self._kinetics is None:
            self._init_v5_modules()
        return self._kinetics

    @property
    def counterfactual(self):
        if self._counterfactual is None:
            self._init_v5_modules()
        return self._counterfactual

    @property
    def spectral_shift(self):
        if self._spectral_shift is None:
            self._init_v5_modules()
        return self._spectral_shift

    @property
    def chirality(self):
        if self._chirality is None:
            self._init_v5_modules()
        return self._chirality

    @property
    def defect(self):
        if self._defect is None:
            self._init_v5_modules()
        return self._defect

    def build_from_concepts(self, concepts: List[Dict], edges: List[Dict] = None,
                            graph=None):
        """从概念和边数据构建全部模型"""
        logger.info(f"构建量子化学模型: {len(concepts)} 个概念")
        self._graph = graph

        # 1. 创建原子
        self.atoms = []
        for i, c in enumerate(concepts):
            score = c.get("score", 0)
            freq = c.get("frequency", 0)
            atom = AcademicAtom(
                name=c.get("term", f"concept_{i}"),
                atomic_number=i + 1,
                mass=score * 0.1 + 1.0,
                charge=(score - 50) * 0.02,
                electronegativity=min(4.0, 1.0 + score * 0.03),
                ionization_energy=max(1, score * 0.5),
                electron_affinity=freq * 0.3,
                valence_electrons=min(8, max(1, int(freq / 2))),
                score=score,
                frequency=freq,
                concept_type=c.get("type", "general"),
                source_doc=c.get("source_doc", ""),
                zero_point_energy=max(0.5, score * 0.05),
                # v7.0 新属性计算
                resonance_stability=self._calc_resonance(score, freq, c.get("type", "general")),
                energy_barrier=self._calc_barrier(score, freq),
                electronegativity_bias=self._calc_eneg_bias(score, freq, c.get("type", "general")),
                radical_index=self._calc_radical(c.get("risk_level", 0), c.get("innovation_index", 0), score),
            )
            self.atoms.append(atom)

        # 2. 创建键
        self.bonds = []
        if edges:
            for e in edges:
                weight = e.get("weight", 1.0)
                bond_type = BondType.SINGLE
                if weight > 5:
                    bond_type = BondType.TRIPLE
                elif weight > 2:
                    bond_type = BondType.DOUBLE
                bond = ChemicalBond(
                    atom1=e.get("source", ""),
                    atom2=e.get("target", ""),
                    bond_type=bond_type,
                    bond_order=bond_type.value,
                    bond_energy=weight,
                    bond_length=max(0.1, 1.0 / (weight + 0.1)),
                    is_conjugated=weight > 3,
                    is_aromatic=weight > 4
                )
                self.bonds.append(bond)

        # 3. 运行核心模型
        self.rutherford.build_atomic_structure(self.atoms)
        self.schrodinger.build_probability_clouds(self.atoms, self.bonds)
        self.spectral.assign_energy_levels(self.atoms)
        self.spectral.detect_transitions(self.atoms, self.bonds)
        self.pes.build_surface(self.atoms, self.bonds)
        self.phase.assign_phases(self.atoms, self.bonds)
        self.phase.detect_phase_transitions(self.atoms)
        self.chemical_potential.calculate_free_energy(self.atoms, self.bonds)
        self.chemical_potential.calculate_dissipation(self.atoms)
        self.structural.detect_aromatic_rings(self.atoms, self.bonds)
        self.structural.detect_conjugated_chains(self.atoms, self.bonds)

        # 4. 运行v5扩展模型
        try:
            self.catalysis.identify_catalysts(self.atoms, self.bonds)
            self.toxicity.analyze_toxicity(self.atoms, self.bonds)
            self.decay.analyze_decay(self.atoms, self.bonds)
            self.lifecycle.analyze_lifecycle(self.atoms, self.bonds, self.decay.decay_map)
            self.kinetics.analyze_reactions(self.atoms, self.bonds)
            self.kinetics.detect_autocatalytic(self.atoms, self.bonds)
            self.spectral_shift.analyze_shifts(self.atoms, self.bonds)
            self.chirality.detect_chirality(self.atoms, self.bonds)
            self.defect.analyze_defects(self.atoms, self.bonds, graph)
        except Exception as e:
            logger.warning(f"v5扩展模块构建部分失败: {e}")

        self._built = True
        logger.info("量子化学模型 v7.0 构建完成")

    # ============ v7.0 概念化学属性计算 ============

    def _calc_resonance(self, score: float, freq: int, ctype: str) -> float:
        """共振稳定性：多路径解释下保持结构一致的能力
        高分+高频 = 被多领域引用但核心含义稳定 → 高共振稳定性
        官能团/元素天然有结构一致性"""
        base = min(1.0, (score / 100) * 0.4 + (min(freq, 50) / 50) * 0.4)
        if ctype == "functional_group":
            base = min(1.0, base + 0.2)
        elif ctype == "element":
            base = min(1.0, base + 0.15)
        return round(base, 3)

    def _calc_barrier(self, score: float, freq: int) -> float:
        """能垒高度：从边缘进入主流共识所需的最小外部能量
        低分低频 = 未被广泛接受 = 高能垒
        高分高频 = 已是主流 = 低能垒（已经越过了）"""
        # 反向关系：越不主流，能垒越高
        popularity = min(1.0, (score / 100) * 0.5 + (min(freq, 30) / 30) * 0.5)
        barrier = max(0.0, 1.0 - popularity)
        return round(barrier, 3)

    def _calc_eneg_bias(self, score: float, freq: int, ctype: str) -> float:
        """电负性偏置：跨学科中吸引(+)或排斥(-)其他概念的倾向
        正值 = 强吸引（学科虹吸效应）
        负值 = 被动依附
        官能团和高分概念倾向于吸引"""
        base = (score - 50) * 0.015
        if ctype == "functional_group":
            base += 0.2  # 官能团天然有结构吸引力
        elif ctype == "element":
            base += 0.1
        # 高频增强吸引力
        base += min(0.2, freq * 0.005)
        return round(max(-1.0, min(1.0, base)), 3)

    def _calc_radical(self, risk: float, innovation: float, score: float) -> float:
        """自由基指数：脱离原有体系引发链式反应的倾向
        高风险+高创新+低分 = 典型自由基（激进但未主流化）
        低风险+低创新 = 稳定分子"""
        radical = risk * 0.4 + innovation * 0.4 + max(0, (50 - score) / 100) * 0.2
        return round(min(1.0, max(0.0, radical)), 3)

    def run_path_integral(self, start_concept: str, max_depth: int = 5) -> Dict:
        """运行路径积分分析"""
        self.path_integral.enumerate_paths(self.atoms, self.bonds, start_concept, max_depth)
        return self.path_integral.get_path_integral_result()

    def run_counterfactual(self, target_node: str) -> Dict:
        """运行反事实模拟"""
        if self._graph is None:
            return {"error": "需要先构建网络"}
        result = self.counterfactual.simulate_node_removal(self._graph, target_node)
        return {
            "target": result.target,
            "impact": result.impact_score,
            "affected": result.affected_nodes,
            "cascade_depth": result.cascade_depth,
            "recovery_difficulty": result.recovery_difficulty,
            "description": result.description,
            "original": result.original_metrics,
            "perturbed": result.perturbed_metrics,
        }

    def get_full_analysis(self) -> Dict:
        """获取完整分析结果（v5.0增强版）"""
        if not self._built:
            return {"error": "模型未构建，请先调用 build_from_concepts()"}

        result = {
            "atom_count": len(self.atoms),
            "bond_count": len(self.bonds),
            "rutherford": self.rutherford.get_structure_summary(),
            "schrodinger": self.schrodinger.get_cloud_summary(),
            "spectral": self.spectral.get_spectrum_data(),
            "potential_energy_surface": self.pes.get_surface_summary(),
            "phase_transitions": self.phase.get_phase_summary(),
            "thermodynamics": self.chemical_potential.get_thermodynamics_summary(),
            "structure": self.structural.classify_network_structure(self.atoms, self.bonds),
            "emergence": self.phase.detect_emergence(self.atoms, self.bonds),
        }

        # v5.0 扩展数据
        try:
            result["catalysis"] = self.catalysis.get_summary()
            result["toxicity"] = self.toxicity.get_summary()
            result["decay"] = self.decay.get_summary()
            result["lifecycle"] = self.lifecycle.get_summary()
            result["kinetics"] = self.kinetics.get_summary()
            result["spectral_shift"] = self.spectral_shift.get_summary()
            result["chirality"] = self.chirality.get_summary()
            result["defects"] = self.defect.get_summary()
        except Exception as e:
            logger.warning(f"获取v5扩展分析时部分失败: {e}")

        return result

    def get_atom_by_name(self, name: str) -> Optional[AcademicAtom]:
        """按名称获取原子"""
        for a in self.atoms:
            if a.name == name:
                return a
        return None

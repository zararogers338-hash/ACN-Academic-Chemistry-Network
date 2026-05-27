"""
ACN v7.0 - Enhanced Visualizer
核心升级：
- 卢瑟福模型重构为真实原子核—电子云体系
- 所有文本区域强制高对比度可读性
- 新增结构模式可视化（共轭/杂环/交联/亚稳态）
"""

import os
import json
import logging
import colorsys
import tempfile
from pathlib import Path
from typing import Tuple, Optional, Dict, List

import networkx as nx
from pyvis.network import Network
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np

logger = logging.getLogger(__name__)


def _acn_viewer_wrap(inner_html: str, height: int = 640, viewer_id: str = None) -> str:
    """
    工程级 Viewer 组件 — 通用封装，所有可视化均复用。
    功能：Fit / 100% / Free(滚轮缩放+拖拽平移) / 全屏
    不改图生成逻辑，不改配色。只在展示层做封装。
    """
    import time as _t
    vid = viewer_id or f"acnv{int(_t.time()*1000)%999999}"
    return f'''<div id="{vid}_wrap" style="position:relative;width:100%;border-radius:8px;overflow:hidden;background:white;border:1px solid #e0e0e0;">
  <div style="display:flex;align-items:center;gap:4px;padding:3px 8px;background:#f5f5f5;border-bottom:1px solid #e0e0e0;flex-wrap:wrap;">
    <span style="font-size:11px;color:#666;margin-right:4px;">View:</span>
    <button onclick="document.getElementById('{vid}_ifr').style.transform='scale(1)';document.getElementById('{vid}_ifr').style.transformOrigin='top left';document.getElementById('{vid}_sc').style.overflow='hidden';document.getElementById('{vid}_ifr').style.height='{height}px';document.getElementById('{vid}_ifr').style.width='100%'" style="cursor:pointer;border:1px solid #bbb;border-radius:3px;padding:1px 8px;font-size:11px;background:white;color:#333;" title="Fit to view">Fit</button>
    <button onclick="document.getElementById('{vid}_ifr').style.transform='scale(1)';document.getElementById('{vid}_ifr').style.height='{int(height*1.5)}px';document.getElementById('{vid}_ifr').style.width='150%';document.getElementById('{vid}_sc').style.overflow='auto'" style="cursor:pointer;border:1px solid #bbb;border-radius:3px;padding:1px 8px;font-size:11px;background:white;color:#333;" title="Original size">100%</button>
    <button onclick="(function(){{var s=document.getElementById('{vid}_sc');s.style.overflow='auto';var f=document.getElementById('{vid}_ifr');f.style.width='200%';f.style.height='{int(height*2)}px';f.style.transform='scale(1)';s.onwheel=function(e){{e.preventDefault();var cs=parseFloat(f.style.transform.replace('scale(','').replace(')',''))||1;cs+=e.deltaY>0?-0.1:0.1;cs=Math.max(0.3,Math.min(3,cs));f.style.transform='scale('+cs+')';f.style.transformOrigin='top left'}}}})()" style="cursor:pointer;border:1px solid #bbb;border-radius:3px;padding:1px 8px;font-size:11px;background:white;color:#333;" title="Free zoom & scroll">Free</button>
    <button onclick="(function(){{var w=document.getElementById('{vid}_wrap');if(w.requestFullscreen)w.requestFullscreen();else if(w.webkitRequestFullscreen)w.webkitRequestFullscreen()}})()" style="cursor:pointer;border:1px solid #bbb;border-radius:3px;padding:1px 8px;font-size:11px;background:white;color:#333;" title="Fullscreen">⛶</button>
  </div>
  <div id="{vid}_sc" style="overflow:auto;max-height:{int(height*1.8)}px;position:relative;">
    {inner_html}
  </div>
</div>'''


def _plotly_to_iframe(fig, height=None):
    """将Plotly图表包装为工程级Viewer（Fit/100%/Free/全屏），解决裁切问题"""
    import html as html_module
    if height is None:
        h = getattr(fig.layout, 'height', None)
        height = (h + 40) if h else 640
    full_html = fig.to_html(include_plotlyjs='cdn', full_html=True)
    escaped = html_module.escape(full_html)
    import time as _t
    vid = f"pv{int(_t.time()*1000)%999999}"
    iframe = f'<iframe id="{vid}_ifr" srcdoc="{escaped}" width="100%" height="{height}px" frameborder="0" style="border:none;background:white;display:block;"></iframe>'
    return _acn_viewer_wrap(iframe, height, vid)


class ColorPalette:
    FUNCTIONAL_GROUP_COLORS = {
        "苯环": "#F06292", "芳香烃": "#F06292", "羟基": "#FFA726", "羧基": "#66BB6A",
        "醛基": "#42A5F5", "酮基": "#7E57C2", "酯基": "#26A69A", "醚基": "#FFCA28",
        "氨基": "#AB47BC", "硝基": "#EF5350", "腈基": "#5C6BC0", "卤素": "#78909C",
        "巯基": "#8D6E63", "磺酸基": "#FF7043", "酰胺": "#9575CD",
        "烷烃": "#90A4AE", "烯烃": "#4DB6AC", "炔烃": "#4DD0E1",
    }
    NODE_TYPE_COLORS = {
        "functional_group": "#FF6B6B", "element": "#4ECDC4",
        "compound": "#FFE66D", "general": "#95E1D3",
    }
    PHASE_COLORS = {
        "固态": "#607D8B", "液态": "#2196F3", "气态": "#FF9800",
        "等离子态": "#E91E63", "超临界态": "#9C27B0"
    }

    @classmethod
    def get_color(cls, node_name: str, node_type: str) -> str:
        for fg_name, color in cls.FUNCTIONAL_GROUP_COLORS.items():
            if fg_name in node_name:
                return color
        return cls.NODE_TYPE_COLORS.get(node_type, "#95E1D3")

    @classmethod
    def get_gradient_color(cls, value: float, min_val: float = 0, max_val: float = 1) -> str:
        if max_val <= min_val:
            normalized = 0.5
        else:
            normalized = (value - min_val) / (max_val - min_val)
        h = 0.6 - normalized * 0.6
        r, g, b = colorsys.hsv_to_rgb(h, 0.7, 0.9)
        return f"#{int(r*255):02x}{int(g*255):02x}{int(b*255):02x}"


class EnhancedVisualizer:
    """增强可视化器 v7"""

    def __init__(self, output_dir: str = None):
        self.color_palette = ColorPalette()
        self.output_dir = output_dir or tempfile.gettempdir()
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)

    # ==================== 网络可视化 ====================

    def create_interactive_network(self, graph: nx.Graph,
                                    highlight_functional_groups: bool = True,
                                    title: str = "概念网络") -> str:
        if graph.number_of_nodes() == 0:
            return "<p style='color:#333;text-align:center;padding:100px;background:#f5f5f5;'>图为空</p>"

        net = Network(height="800px", width="100%", bgcolor="#ffffff",
                      font_color="#333333", directed=False)
        net.set_options("""{
            "nodes": {"font": {"size": 18, "face": "Microsoft YaHei, Arial"}, "borderWidth": 2, "shadow": true},
            "edges": {"color": {"inherit": true}, "smooth": {"type": "continuous"}},
            "physics": {"forceAtlas2Based": {"gravitationalConstant": -50, "centralGravity": 0.01, "springLength": 120, "springConstant": 0.08}, "maxVelocity": 50, "solver": "forceAtlas2Based", "timestep": 0.35, "stabilization": {"iterations": 200}},
            "interaction": {"hover": true, "tooltipDelay": 100, "navigationButtons": true, "keyboard": true}
        }""")

        scores = [d.get("score", 0) for n, d in graph.nodes(data=True)]
        min_s, max_s = (min(scores), max(scores)) if scores else (0, 1)
        weights = [d.get("weight", 1) for u, v, d in graph.edges(data=True)]
        max_w = max(weights) if weights else 1

        for node, attrs in graph.nodes(data=True):
            node_type = attrs.get("node_type", "general")
            score = attrs.get("score", 0)
            color = self.color_palette.get_color(node, node_type)
            size = 25 + (score - min_s) / (max_s - min_s + 1e-6) * 80 if max_s > min_s else 40
            risk = attrs.get("risk_level", 0)
            innov = attrs.get("innovation_index", 0)
            tip = f"<b>{node}</b><br>类型: {node_type}<br>得分: {score:.2f}<br>频率: {attrs.get('frequency', 0)}<br>风险: {risk:.2f}<br>创新: {innov:.2f}"
            net.add_node(node, label=node, color=color, size=size, title=tip)

        for u, v, d in graph.edges(data=True):
            weight = d.get("weight", 1)
            width = max(1, weight / max_w * 8)
            net.add_edge(u, v, width=width, title=f"权重: {weight:.3f}")

        try:
            html = net.generate_html()
        except Exception:
            try:
                html = net.html
            except Exception:
                import tempfile as _tf
                tmp = os.path.join(_tf.gettempdir(), "acn_temp_net.html")
                net.save_graph(tmp)
                with open(tmp, 'r', encoding='utf-8') as f:
                    html = f.read()

        if not html:
            return "<p style='color:#333;text-align:center;background:#f5f5f5;'>网络生成失败</p>"

        import html as html_module
        escaped = html_module.escape(html)
        import time as _t
        vid = f"nv{int(_t.time()*1000)%999999}"
        iframe = f'<iframe id="{vid}_ifr" srcdoc="{escaped}" width="100%" height="820px" frameborder="0" style="border:none;display:block;"></iframe>'
        return _acn_viewer_wrap(iframe, 820, vid)

    def create_3d_network(self, graph: nx.Graph, title: str = "3D 概念网络") -> str:
        if graph.number_of_nodes() == 0:
            return "<p style='color:#333;text-align:center;padding:100px;background:#f5f5f5;'>图为空</p>"

        pos = nx.spring_layout(graph, dim=3, seed=42, k=2, iterations=80)

        edge_x, edge_y, edge_z = [], [], []
        for u, v in graph.edges():
            x0, y0, z0 = pos[u]; x1, y1, z1 = pos[v]
            edge_x += [x0, x1, None]; edge_y += [y0, y1, None]; edge_z += [z0, z1, None]

        edge_trace = go.Scatter3d(x=edge_x, y=edge_y, z=edge_z, mode='lines',
                                   line=dict(color='gray', width=2), hoverinfo='none')

        node_x, node_y, node_z, node_text, node_color, node_size = [], [], [], [], [], []
        for node, (x, y, z) in pos.items():
            node_x.append(x); node_y.append(y); node_z.append(z)
            attrs = graph.nodes[node]
            score = attrs.get("score", 0)
            node_text.append(f"{node}<br>得分: {score:.2f}<br>类型: {attrs.get('node_type', 'general')}")
            node_color.append(self.color_palette.get_color(node, attrs.get("node_type", "general")))
            node_size.append(10 + score * 4)

        node_trace = go.Scatter3d(
            x=node_x, y=node_y, z=node_z, mode='markers+text',
            text=[n for n in graph.nodes()], textposition="middle center",
            textfont=dict(size=10), marker=dict(size=node_size, color=node_color, opacity=0.9),
            hovertext=node_text, hoverinfo='text'
        )

        fig = go.Figure(data=[edge_trace, node_trace])
        fig.update_layout(
            title=dict(text=title, x=0.5), showlegend=False,
            scene=dict(
                xaxis=dict(showbackground=False, showticklabels=False, title=''),
                yaxis=dict(showbackground=False, showticklabels=False, title=''),
                zaxis=dict(showbackground=False, showticklabels=False, title=''),
            ),
            paper_bgcolor='white', margin=dict(l=0, r=0, t=50, b=0), height=800
        )
        return _plotly_to_iframe(fig)

    # ==================== 量子模型可视化 ====================

    def create_energy_level_diagram(self, spectral_data: Dict) -> str:
        """能级图可视化"""
        energy_levels = spectral_data.get("energy_levels", {})
        if not energy_levels:
            return "<p style='color:#666;text-align:center;background:#f5f5f5;padding:40px;'>无能级数据</p>"

        fig = go.Figure()
        level_groups = {}
        for concept, level in energy_levels.items():
            if level not in level_groups:
                level_groups[level] = []
            level_groups[level].append(concept)

        colors = ['#2196F3', '#4CAF50', '#FF9800', '#E91E63', '#9C27B0', '#00BCD4', '#F44336']
        for level, concepts in sorted(level_groups.items()):
            color = colors[level % len(colors)]
            y = level
            fig.add_shape(type="line", x0=-0.5, x1=len(concepts)-0.5, y0=y, y1=y,
                         line=dict(color=color, width=3))
            for i, c in enumerate(concepts[:10]):
                fig.add_trace(go.Scatter(
                    x=[i], y=[y], mode='markers+text', text=[c[:8]],
                    textposition='top center', textfont=dict(size=10),
                    marker=dict(size=12, color=color),
                    name=f"n={level}", showlegend=(i == 0),
                    hovertext=f"{c} (能级 {level})"
                ))

        emissions = spectral_data.get("emission", [])
        for em in emissions[:10]:
            fig.add_annotation(
                x=0, y=em.get("wavelength", 0) / 100,
                text=f"→ {em.get('concept', '')[:6]}",
                showarrow=True, arrowhead=2, arrowcolor="red", font=dict(size=8)
            )

        fig.update_layout(
            title="学术能级图", xaxis_title="概念", yaxis_title="能级 n",
            height=600, paper_bgcolor='white', plot_bgcolor='#f8f9fa', showlegend=True
        )
        return _plotly_to_iframe(fig)

    def create_spectrum_chart(self, spectral_data: Dict) -> str:
        """光谱图可视化"""
        emissions = spectral_data.get("emission", [])
        absorptions = spectral_data.get("absorption", [])
        if not emissions and not absorptions:
            return "<p style='color:#666;text-align:center;background:#f5f5f5;padding:40px;'>无光谱数据</p>"

        fig = make_subplots(rows=2, cols=1, subplot_titles=["发射光谱", "吸收光谱"],
                           vertical_spacing=0.15)
        if emissions:
            wavelengths = [e["wavelength"] for e in emissions]
            intensities = [e["intensity"] for e in emissions]
            colors = [self._wavelength_to_hex(w) for w in wavelengths]
            fig.add_trace(go.Bar(
                x=wavelengths, y=intensities, marker_color=colors,
                name="发射", text=[e.get("concept", "")[:10] for e in emissions],
                hovertemplate="波长: %{x}nm<br>强度: %{y:.2f}<br>概念: %{text}"
            ), row=1, col=1)
        if absorptions:
            wavelengths = [a["wavelength"] for a in absorptions]
            intensities = [-a["intensity"] for a in absorptions]
            colors = [self._wavelength_to_hex(w) for w in wavelengths]
            fig.add_trace(go.Bar(
                x=wavelengths, y=intensities, marker_color=colors,
                name="吸收", text=[a.get("concept", "")[:10] for a in absorptions],
            ), row=2, col=1)

        fig.update_layout(height=700, paper_bgcolor='white', showlegend=True, title_text="学术光谱分析")
        fig.update_xaxes(title_text="波长 (学科尺度)", row=2, col=1)
        fig.update_yaxes(title_text="强度", row=1, col=1)
        return _plotly_to_iframe(fig)

    def create_potential_energy_surface(self, pes_data: Dict) -> str:
        """势能面可视化"""
        landscape = pes_data.get("landscape_points", 0)
        if landscape == 0:
            return "<p style='color:#666;text-align:center;background:#f5f5f5;padding:40px;'>无势能面数据</p>"

        path = pes_data.get("minimum_energy_path", [])
        ts = pes_data.get("transition_state_details", [])

        fig = go.Figure()
        if path:
            fig.add_trace(go.Scatter(
                x=list(range(len(path))), y=list(range(len(path))),
                mode='lines+markers+text', text=path,
                textposition='top center', textfont=dict(size=9),
                marker=dict(size=10, color='#2196F3'),
                line=dict(color='#2196F3', width=3), name="最低能路径"
            ))
        if ts:
            ts_names = [t.get("name", "") for t in ts]
            ts_energies = [t.get("energy", 0) for t in ts]
            fig.add_trace(go.Scatter(
                x=list(range(len(ts_names))), y=ts_energies,
                mode='markers+text', text=ts_names, textposition='top center',
                marker=dict(size=15, color='#E91E63', symbol='diamond'), name="过渡态"
            ))

        fig.update_layout(title="势能面 - 学术发展地形", xaxis_title="反应坐标", yaxis_title="能量",
                         height=500, paper_bgcolor='white', plot_bgcolor='#f8f9fa')
        return _plotly_to_iframe(fig)

    def create_phase_distribution(self, phase_data: Dict) -> str:
        """相态分布可视化"""
        dist = phase_data.get("phase_distribution", {})
        if not dist:
            return "<p style='color:#666;text-align:center;background:#f5f5f5;padding:40px;'>无相态数据</p>"

        labels = list(dist.keys())
        values = list(dist.values())
        colors = [self.color_palette.PHASE_COLORS.get(l, "#999") for l in labels]

        fig = go.Figure(data=[go.Pie(
            labels=labels, values=values, marker_colors=colors,
            textinfo='label+percent+value', textfont=dict(size=14), hole=0.3
        )])
        transitions = phase_data.get("transition_details", [])
        fig.update_layout(
            title="相态分布" + (f"<br><sub>检测到 {len(transitions)} 个相变</sub>" if transitions else ""),
            height=500, paper_bgcolor='white',
            annotations=[dict(text="相态", x=0.5, y=0.5, font_size=16, showarrow=False)]
        )
        return _plotly_to_iframe(fig)

    def create_thermodynamics_chart(self, thermo_data: Dict) -> str:
        """热力学图表"""
        min_fe = thermo_data.get("min_free_energy_concepts", [])
        highest_mu = thermo_data.get("highest_potential", [])
        if not min_fe and not highest_mu:
            return "<p style='color:#666;text-align:center;background:#f5f5f5;padding:40px;'>无热力学数据</p>"

        fig = make_subplots(rows=1, cols=2, subplot_titles=["自由能最小化路径", "最高化学势概念"])
        if min_fe:
            names = [x[0][:10] for x in min_fe]
            values = [x[1] for x in min_fe]
            fig.add_trace(go.Bar(x=names, y=values, marker_color='#2196F3', name="自由能 G"), row=1, col=1)
        if highest_mu:
            names = [x[0][:10] for x in highest_mu]
            values = [x[1] for x in highest_mu]
            fig.add_trace(go.Bar(x=names, y=values, marker_color='#E91E63', name="化学势 μ"), row=1, col=2)

        fig.update_layout(title="热力学分析", height=450, paper_bgcolor='white', showlegend=True)
        return _plotly_to_iframe(fig)

    # ==================== v7.0 核心：真实原子核—电子云体系 ====================

    def create_rutherford_diagram(self, rutherford_data: Dict) -> str:
        """
        v7.0 重构卢瑟福模型：
        - 中心核：高度致密、不可穿透、质量与电荷集中
        - 电子：概率轨道/电子云壳层形式，半径分层、能级区分、概率密度衰减
        - 强中心约束 + 外围概率分布的物理直觉
        """
        nuclei = rutherford_data.get("nuclei", {})
        if not nuclei:
            return "<p style='color:#666;text-align:center;background:#f5f5f5;padding:40px;'>无原子结构数据</p>"

        fig = go.Figure()

        # 取最强核心作为主展示（真实原子模型聚焦单核或少数核）
        sorted_nuclei = sorted(nuclei.items(), key=lambda x: x[1].get("strength", 0), reverse=True)
        max_nuclei = min(4, len(sorted_nuclei))

        for nuc_idx, (nuc_name, nuc_info) in enumerate(sorted_nuclei[:max_nuclei]):
            strength = nuc_info.get("strength", 1)
            mass = nuc_info.get("mass", 1)
            electron_count = nuc_info.get("electron_count", 0)
            electrons = nuc_info.get("electrons", [])
            avg_radius = max(nuc_info.get("avg_orbital_radius", 2.0), 0.5)

            # 布局：多核时错开
            if max_nuclei == 1:
                cx, cy = 0, 0
            else:
                angle_offset = nuc_idx * (2 * np.pi / max_nuclei)
                spread = 8 + max_nuclei * 2
                cx = np.cos(angle_offset) * spread
                cy = np.sin(angle_offset) * spread

            # ===== 1. 原子核：致密核心 =====
            # 核心用多层同心圆表示致密性 + 辉光效果
            nuc_size = min(50, 15 + strength * 3)
            # 外层辉光（低透明度大圆）
            for glow_layer in [3.0, 2.2, 1.6]:
                fig.add_trace(go.Scatter(
                    x=[cx], y=[cy], mode='markers',
                    marker=dict(
                        size=nuc_size * glow_layer,
                        color=f'rgba(183, 28, 28, {0.04 * (4 - glow_layer)})',
                        line=dict(width=0)
                    ),
                    showlegend=False, hoverinfo='skip'
                ))
            # 核心主体（深红，强边界）
            fig.add_trace(go.Scatter(
                x=[cx], y=[cy], mode='markers+text',
                text=[f"<b>{nuc_name[:6]}</b>"],
                textposition='middle center',
                textfont=dict(size=max(8, min(12, nuc_size // 4)), color='white'),
                marker=dict(
                    size=nuc_size,
                    color='#B71C1C',
                    line=dict(width=3, color='#D32F2F'),
                    opacity=0.95,
                    gradient=dict(type='radial', color='#FF5252')
                ),
                name=f"核: {nuc_name[:10]}",
                hovertext=(f"<b>原子核: {nuc_name}</b><br>"
                          f"核强度: {strength:.2f}<br>"
                          f"核质量: {mass:.2f}<br>"
                          f"束缚电子: {electron_count}<br>"
                          f"有效核电荷: {strength * (1 + electron_count * 0.05):.2f}")
            ))

            # ===== 2. 电子云壳层（概率轨道） =====
            if not electrons:
                continue

            # 将电子按能级分壳层
            n_electrons = len(electrons)
            # 壳层容量: 1s=2, 2s2p=8, 3s3p=18, 4s4p3d=32
            shell_capacities = [2, 8, 18, 32]
            shells = []
            remaining = n_electrons
            for cap in shell_capacities:
                if remaining <= 0:
                    break
                n_in_shell = min(remaining, cap)
                shells.append(n_in_shell)
                remaining -= n_in_shell
            if remaining > 0:
                shells.append(remaining)

            # 为每个壳层绘制电子云
            shell_colors = ['#1565C0', '#0097A7', '#2E7D32', '#F57F17', '#6A1B9A', '#BF360C']
            shell_labels = ['K(1s)', 'L(2s2p)', 'M(3s3p3d)', 'N(4s4p3d4d)', 'O', 'P']
            orbital_shapes = ['s', 'sp', 'spd', 'spdf', 'spdf', 'spdf']

            e_idx = 0
            for shell_n, n_in_shell in enumerate(shells):
                shell_radius = avg_radius * (1.2 + shell_n * 1.5)
                shell_color = shell_colors[shell_n % len(shell_colors)]
                shell_label = shell_labels[shell_n] if shell_n < len(shell_labels) else f"Shell-{shell_n+1}"

                # 绘制轨道云层（模糊的概率密度环）
                # 用多个半透明椭圆/圆表示概率分布
                n_cloud_points = 120
                cloud_theta = np.linspace(0, 2 * np.pi, n_cloud_points)

                # 概率密度衰减：内侧密度高，外侧低
                for density_layer in range(3):
                    r_variation = shell_radius * (0.85 + density_layer * 0.15)
                    # 加入波动表示概率不确定性
                    noise = np.random.RandomState(42 + shell_n * 10 + density_layer).normal(0, 0.15, n_cloud_points)
                    r_actual = r_variation + noise * shell_radius * 0.1
                    cloud_x = cx + r_actual * np.cos(cloud_theta)
                    cloud_y = cy + r_actual * np.sin(cloud_theta)
                    opacity = max(0.03, 0.15 - density_layer * 0.04 - shell_n * 0.02)

                    fig.add_trace(go.Scatter(
                        x=cloud_x.tolist(), y=cloud_y.tolist(),
                        mode='lines', fill='toself',
                        fillcolor=f'rgba({int(shell_color[1:3], 16)},{int(shell_color[3:5], 16)},{int(shell_color[5:7], 16)},{opacity})',
                        line=dict(color='rgba(0,0,0,0)', width=0),
                        showlegend=False, hoverinfo='skip'
                    ))

                # 轨道虚线圆（表示最可能半径 = 玻尔半径类比）
                orbit_theta = np.linspace(0, 2 * np.pi, 200)
                orbit_x = cx + shell_radius * np.cos(orbit_theta)
                orbit_y = cy + shell_radius * np.sin(orbit_theta)
                fig.add_trace(go.Scatter(
                    x=orbit_x.tolist(), y=orbit_y.tolist(),
                    mode='lines',
                    line=dict(color=shell_color, width=1, dash='dot'),
                    showlegend=(nuc_idx == 0),
                    name=f"{shell_label} 壳层" if nuc_idx == 0 else None,
                    hovertext=f"壳层 {shell_label}: {n_in_shell}个电子, 半径≈{shell_radius:.1f}",
                    hoverinfo='text'
                ))

                # 在壳层上放置具体电子（有标签的点）
                for j in range(n_in_shell):
                    if e_idx >= len(electrons):
                        break
                    e_name = electrons[e_idx]
                    e_idx += 1

                    # 电子位置：均匀分布 + 小随机偏移（量子不确定性）
                    e_angle = j * (2 * np.pi / max(1, n_in_shell)) + np.random.RandomState(42 + e_idx).normal(0, 0.1)
                    # 径向概率分布：高斯分布于壳层半径
                    r_e = shell_radius + np.random.RandomState(42 + e_idx + 100).normal(0, shell_radius * 0.12)
                    ex = cx + r_e * np.cos(e_angle)
                    ey = cy + r_e * np.sin(e_angle)

                    fig.add_trace(go.Scatter(
                        x=[ex], y=[ey], mode='markers+text',
                        text=[e_name[:5] if len(electrons) <= 20 else ""],
                        textposition='top center',
                        textfont=dict(size=7, color='#333'),
                        marker=dict(
                            size=6 + max(0, 3 - shell_n),
                            color=shell_color,
                            line=dict(width=1, color='white'),
                            opacity=0.85
                        ),
                        showlegend=False,
                        hovertext=f"电子: {e_name}<br>壳层: {shell_label}<br>轨道半径: {r_e:.2f}"
                    ))

            # ===== 3. 核-电子引力线（选择性显示少量） =====
            # 只显示最内层的连线，避免视觉混乱
            shown_lines = min(shells[0] if shells else 2, 4)
            e_idx_line = 0
            for j in range(shown_lines):
                if e_idx_line >= len(electrons):
                    break
                e_angle = j * (2 * np.pi / max(1, shown_lines))
                inner_r = avg_radius * 1.2
                r_e = inner_r + np.random.RandomState(42 + j + 200).normal(0, inner_r * 0.1)
                ex = cx + r_e * np.cos(e_angle)
                ey = cy + r_e * np.sin(e_angle)
                e_idx_line += 1

                fig.add_annotation(
                    x=ex, y=ey, ax=cx, ay=cy,
                    xref="x", yref="y", axref="x", ayref="y",
                    showarrow=True, arrowhead=0, arrowwidth=0.5,
                    arrowcolor='rgba(150,150,150,0.3)'
                )

        # ===== 布局 =====
        fig.update_layout(
            title=dict(
                text="卢瑟福原子模型 — 真实核-电子云体系<br>"
                     "<sub style='color:#666;'>致密核心 + 概率轨道壳层 + 量子化能级分布</sub>",
                x=0.5, font=dict(size=16)
            ),
            showlegend=True,
            legend=dict(x=1.02, y=1, font=dict(size=10)),
            xaxis=dict(showgrid=False, showticklabels=False, zeroline=False, title=''),
            yaxis=dict(showgrid=False, showticklabels=False, zeroline=False, scaleanchor="x", title=''),
            height=700, paper_bgcolor='#FAFAFA', plot_bgcolor='#FAFAFA',
            margin=dict(l=20, r=120, t=80, b=20)
        )
        return _plotly_to_iframe(fig)

    # ==================== v7.0 结构模式可视化 ====================

    def create_structure_chart(self, structure_data: Dict) -> str:
        """增强结构类型可视化，包含v7新结构模式"""
        stype = structure_data.get("type", "未知")
        desc = structure_data.get("description", "")
        density = structure_data.get("density", 0)
        rings = structure_data.get("ring_count", 0)
        chains = structure_data.get("chain_count", 0)
        # v7.0 新属性
        conjugation = structure_data.get("conjugation_degree", 0)
        heterocyclic = structure_data.get("heterocyclic_score", 0)
        crosslink = structure_data.get("crosslink_density", 0)
        metastable = structure_data.get("metastable_index", 0)

        fig = go.Figure()
        categories = ['密度', '环数', '链数', '共轭度', '杂环性', '交联度', '亚稳态']
        values = [
            density * 100, min(rings * 10, 100), min(chains * 10, 100),
            conjugation * 100, heterocyclic * 100, crosslink * 100, metastable * 100
        ]

        fig.add_trace(go.Scatterpolar(
            r=values + [values[0]], theta=categories + [categories[0]],
            fill='toself', fillcolor='rgba(33, 150, 243, 0.2)',
            line=dict(color='#2196F3', width=2), name=stype
        ))

        # 标记突出属性
        highlight_idx = [i for i, v in enumerate(values) if v > 60]
        if highlight_idx:
            fig.add_trace(go.Scatterpolar(
                r=[values[i] for i in highlight_idx],
                theta=[categories[i] for i in highlight_idx],
                mode='markers+text',
                text=[f"{values[i]:.0f}" for i in highlight_idx],
                textposition='top center',
                marker=dict(size=10, color='#E91E63'),
                showlegend=False
            ))

        fig.update_layout(
            title=f"网络结构: {stype}<br><sub>{desc}</sub>",
            polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
            height=500, paper_bgcolor='white', showlegend=True
        )
        return _plotly_to_iframe(fig)

    # ==================== v5.0 可视化（保留） ====================

    def create_catalysis_chart(self, catalysis_data: Dict) -> str:
        cats = catalysis_data.get("top_catalysts", [])
        if not cats:
            return "<p style='color:#666;text-align:center;background:#f5f5f5;padding:40px;'>无催化剂数据</p>"
        fig = go.Figure()
        names = [c["name"][:10] for c in cats[:12]]
        efficiencies = [c["efficiency"] for c in cats[:12]]
        types = [c["type"] for c in cats[:12]]
        colors = {"关键综述": "#4CAF50", "权威学者": "#2196F3", "基础工具": "#FF9800",
                  "大模型": "#9C27B0", "通用方法论": "#F44336", "教材/标准": "#607D8B"}
        bar_colors = [colors.get(t, "#78909C") for t in types]
        fig.add_trace(go.Bar(x=names, y=efficiencies, marker_color=bar_colors,
                             text=types, textposition='outside',
                             hovertext=[f"{n}<br>类型: {t}<br>效率: {e:.2f}"
                                       for n, t, e in zip(names, types, efficiencies)]))
        fig.update_layout(title="学术催化剂效率排名", xaxis_title="催化剂",
                         yaxis_title="催化效率", height=500, paper_bgcolor='white', plot_bgcolor='#f8f9fa')
        return _plotly_to_iframe(fig)

    def create_toxicity_chart(self, toxicity_data: Dict) -> str:
        toxins = toxicity_data.get("top_toxins", [])
        health = toxicity_data.get("health_score", 1.0)
        risk = toxicity_data.get("risk_level", "健康")
        if not toxins:
            return f"<p style='color:#2E7D32;text-align:center;background:#E8F5E9;padding:20px;border-radius:8px;'>领域健康度: {health:.0%} ({risk})</p>"
        fig = make_subplots(rows=1, cols=2, specs=[[{"type": "indicator"}, {"type": "bar"}]], column_widths=[0.3, 0.7])
        fig.add_trace(go.Indicator(mode="gauge+number+delta",
            value=health * 100, title={"text": f"领域健康度<br><sub>{risk}</sub>"},
            gauge={"axis": {"range": [0, 100]},
                   "bar": {"color": "#4CAF50" if health > 0.6 else "#FF9800" if health > 0.3 else "#F44336"},
                   "steps": [{"range": [0, 30], "color": "#FFCDD2"},
                             {"range": [30, 60], "color": "#FFF9C4"},
                             {"range": [60, 100], "color": "#C8E6C9"}]}
        ), row=1, col=1)
        names = [t["name"][:10] for t in toxins[:10]]
        toxicities = [t["toxicity"] for t in toxins[:10]]
        types_cn = [t["type"] for t in toxins[:10]]
        fig.add_trace(go.Bar(x=names, y=toxicities,
                             marker_color=["#F44336" if t > 0.6 else "#FF9800" if t > 0.3 else "#FFC107" for t in toxicities],
                             text=types_cn, textposition='outside', name="毒性"), row=1, col=2)
        fig.update_layout(height=450, paper_bgcolor='white', showlegend=False, title="学术毒性分析")
        return _plotly_to_iframe(fig)

    def create_decay_chart(self, decay_data: Dict) -> str:
        unstable = decay_data.get("most_unstable", [])
        dist = decay_data.get("decay_type_distribution", {})
        if not dist:
            return "<p style='color:#666;text-align:center;background:#f5f5f5;padding:40px;'>无衰变数据</p>"
        fig = make_subplots(rows=1, cols=2, specs=[[{"type": "pie"}, {"type": "bar"}]],
                            subplot_titles=["衰变类型分布", "最不稳定概念"])
        labels = list(dist.keys()); values = list(dist.values())
        colors_map = {"稳定": "#4CAF50", "α衰变": "#FF9800", "β衰变": "#2196F3", "γ衰变": "#9C27B0", "裂变": "#F44336"}
        fig.add_trace(go.Pie(labels=labels, values=values, marker_colors=[colors_map.get(l, "#78909C") for l in labels]), row=1, col=1)
        if unstable:
            names = [u["name"][:10] for u in unstable[:10]]
            stabilities = [u["stability"] for u in unstable[:10]]
            fig.add_trace(go.Bar(x=names, y=stabilities,
                                 marker_color=["#F44336" if s < 0.2 else "#FF9800" for s in stabilities],
                                 name="稳定性"), row=1, col=2)
        fig.update_layout(height=450, paper_bgcolor='white', title="学术衰变分析")
        return _plotly_to_iframe(fig)

    def create_lifecycle_chart(self, lifecycle_data: Dict) -> str:
        dist = lifecycle_data.get("phase_distribution", {})
        top = lifecycle_data.get("top_vital", [])
        if not dist:
            return "<p style='color:#666;text-align:center;background:#f5f5f5;padding:40px;'>无生命周期数据</p>"
        fig = make_subplots(rows=1, cols=2, specs=[[{"type": "pie"}, {"type": "scatter"}]],
                            subplot_titles=["生命阶段分布", "活力-年龄散点图"])
        labels = list(dist.keys()); values = list(dist.values())
        phase_colors = {"萌芽期": "#81C784", "成长期": "#4CAF50", "成熟期": "#2196F3",
                        "平台期": "#FF9800", "衰退期": "#F44336", "化石期": "#9E9E9E"}
        fig.add_trace(go.Pie(labels=labels, values=values,
                             marker_colors=[phase_colors.get(l, "#78909C") for l in labels]), row=1, col=1)
        if top:
            fig.add_trace(go.Scatter(
                x=[t["age"] for t in top], y=[t["vitality"] for t in top],
                mode='markers+text', text=[t["name"][:8] for t in top],
                textposition='top center', textfont=dict(size=9),
                marker=dict(size=12, color=[t["vitality"] for t in top],
                           colorscale='RdYlGn', showscale=True, colorbar=dict(title="活力")),
            ), row=1, col=2)
            fig.update_xaxes(title_text="年龄指数", row=1, col=2)
            fig.update_yaxes(title_text="活力", row=1, col=2)
        fig.update_layout(height=450, paper_bgcolor='white', title="学术概念生命周期")
        return _plotly_to_iframe(fig)

    def create_kinetics_chart(self, kinetics_data: Dict) -> str:
        fastest = kinetics_data.get("fastest_reactions", [])
        if not fastest:
            return "<p style='color:#666;text-align:center;background:#f5f5f5;padding:40px;'>无动力学数据</p>"
        fig = go.Figure()
        names = [r["name"][:20] for r in fastest[:8]]
        rates = [r["rate"] for r in fastest[:8]]
        eas = [r["Ea"] for r in fastest[:8]]
        colors = ["#4CAF50" if r.get("spontaneous") else "#FF9800" for r in fastest[:8]]
        fig.add_trace(go.Bar(name="反应速率", x=names, y=rates, marker_color=colors, yaxis='y'))
        fig.add_trace(go.Scatter(name="活化能", x=names, y=eas, mode='lines+markers',
                                 marker=dict(size=10, color='#F44336'), line=dict(dash='dot'), yaxis='y2'))
        fig.update_layout(title="反应动力学（速率 vs 活化能）",
                         yaxis=dict(title="反应速率"), yaxis2=dict(title="活化能", overlaying='y', side='right'),
                         height=500, paper_bgcolor='white', plot_bgcolor='#f8f9fa', legend=dict(x=0.01, y=0.99))
        return _plotly_to_iframe(fig)

    def create_spectral_shift_chart(self, shift_data: Dict) -> str:
        most_shifted = shift_data.get("most_shifted", [])
        trend = shift_data.get("field_trend", "均衡")
        if not most_shifted:
            return f"<p style='text-align:center;color:#333;background:#f5f5f5;padding:20px;'>领域趋势: {trend} | 无显著偏移</p>"
        fig = go.Figure()
        names = [s["name"][:10] for s in most_shifted]
        magnitudes = [s["magnitude"] for s in most_shifted]
        colors = ["#F44336" if m > 0 else "#2196F3" for m in magnitudes]
        fig.add_trace(go.Bar(x=names, y=magnitudes, marker_color=colors,
                             text=[s["direction"] for s in most_shifted], textposition='outside'))
        fig.add_hline(y=0, line_dash="dash", line_color="gray")
        fig.add_annotation(text=f"领域趋势: {trend}", xref="paper", yref="paper",
                          x=0.5, y=1.08, showarrow=False, font=dict(size=14))
        fig.update_layout(title="学术光谱偏移（红移↑ / 蓝移↓）", yaxis_title="偏移量 (nm)",
                         height=450, paper_bgcolor='white', plot_bgcolor='#f8f9fa')
        return _plotly_to_iframe(fig)

    def create_defect_chart(self, defect_data: Dict) -> str:
        dist = defect_data.get("type_distribution", {})
        critical = defect_data.get("critical_defects", [])
        if not dist and not critical:
            return "<p style='color:#2E7D32;text-align:center;background:#E8F5E9;padding:20px;border-radius:8px;'>未检测到显著结构缺陷</p>"
        fig = make_subplots(rows=1, cols=2, specs=[[{"type": "pie"}, {"type": "table"}]],
                            subplot_titles=["缺陷类型分布", "关键缺陷详情"])
        if dist:
            fig.add_trace(go.Pie(labels=list(dist.keys()), values=list(dist.values()),
                                 marker_colors=["#FF9800", "#F44336", "#9C27B0", "#607D8B"]), row=1, col=1)
        if critical:
            fig.add_trace(go.Table(
                header=dict(values=["类型", "位置", "严重度", "建议"], fill_color='#E3F2FD', align='left'),
                cells=dict(values=[
                    [c["type"] for c in critical[:6]],
                    [c["location"][:15] for c in critical[:6]],
                    [f"{c['severity']:.2f}" for c in critical[:6]],
                    [c["remediation"][:20] for c in critical[:6]],
                ], fill_color='white', align='left')
            ), row=1, col=2)
        fig.update_layout(height=450, paper_bgcolor='white', title="结构缺陷分析")
        return _plotly_to_iframe(fig)

    # ==================== 辅助方法 ====================

    def _wavelength_to_hex(self, wavelength: float) -> str:
        if wavelength < 380: return '#7B1FA2'
        elif wavelength < 440: return '#9C27B0'
        elif wavelength < 490: return '#2196F3'
        elif wavelength < 510: return '#00BCD4'
        elif wavelength < 580: return '#4CAF50'
        elif wavelength < 600: return '#FFEB3B'
        elif wavelength < 645: return '#FF9800'
        elif wavelength < 780: return '#F44336'
        else: return '#B71C1C'

    # ==================== 导出 ====================

    def create_static_plot(self, graph: nx.Graph, output_path: str, title: str = "静态概念网络") -> str:
        try:
            plt.figure(figsize=(18, 14))
            pos = nx.spring_layout(graph, seed=42, k=0.15, iterations=60)
            node_colors = [self.color_palette.get_color(n, graph.nodes[n].get("node_type", "general")) for n in graph.nodes()]
            node_sizes = [graph.nodes[n].get("score", 1) * 60 + 400 for n in graph.nodes()]
            nx.draw_networkx_nodes(graph, pos, node_color=node_colors, node_size=node_sizes, alpha=0.95)
            weights = [d.get("weight", 1) for u, v, d in graph.edges(data=True)]
            max_w = max(weights) if weights else 1
            edge_widths = [d.get("weight", 1) / max_w * 8 + 0.5 for u, v, d in graph.edges(data=True)]
            nx.draw_networkx_edges(graph, pos, width=edge_widths, alpha=0.7, edge_color="gray")
            nx.draw_networkx_labels(graph, pos, font_size=11, font_family="Microsoft YaHei", font_weight="bold")
            plt.title(title, fontsize=20, pad=20)
            plt.axis('off'); plt.tight_layout()
            plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
            plt.close()
            return output_path
        except Exception as e:
            logger.error(f"静态图失败: {e}")
            return ""

    def export_to_graphml(self, graph, path):
        nx.write_graphml(graph, path); return path

    def export_to_json(self, graph, path):
        data = nx.node_link_data(graph)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return path

    def export_to_csv(self, graph, node_path, edge_path):
        import pandas as pd
        nodes = [{"id": n, "label": n, "score": d.get("score", 0), "frequency": d.get("frequency", 0),
                  "type": d.get("node_type", ""), "risk": d.get("risk_level", 0),
                  "innovation": d.get("innovation_index", 0)}
                 for n, d in graph.nodes(data=True)]
        pd.DataFrame(nodes).to_csv(node_path, index=False, encoding='utf-8-sig')
        edges = [{"source": u, "target": v, "weight": d.get("weight", 1)}
                 for u, v, d in graph.edges(data=True)]
        pd.DataFrame(edges).to_csv(edge_path, index=False, encoding='utf-8-sig')
        return node_path, edge_path

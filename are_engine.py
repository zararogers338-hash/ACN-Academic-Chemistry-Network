"""
ACN v7.1 - Academic Reaction Engine (ARE)
学术反应引擎 — 外挂式结构干预与反事实实验模块
四类反应机制：概念剥离 / 概念催化 / 学术相变 / 结构毒性
"""
import math, copy, logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
import numpy as np
import networkx as nx

logger = logging.getLogger(__name__)

@dataclass
class AblationResult:
    target_node: str; original_stats: Dict = field(default_factory=dict)
    ablated_stats: Dict = field(default_factory=dict); stability_change: float = 0.0
    conjugation_broken: bool = False; aromatic_collapsed: bool = False
    new_centers: List[str] = field(default_factory=list)
    affected_nodes: List[str] = field(default_factory=list)
    metric_changes: Dict = field(default_factory=dict); ai_context: str = ""

@dataclass
class CatalysisResult:
    catalyst_name: str; catalyst_type: str = "catalyst"
    fusion_speed_change: float = 0.0; conjugation_probability_change: float = 0.0
    chirality_change: float = 0.0; affected_pairs: List[Dict] = field(default_factory=list)
    energy_landscape: Dict = field(default_factory=dict); ai_context: str = ""

@dataclass
class PhaseTransitionResult:
    phase_distribution: Dict = field(default_factory=dict); transition_detected: bool = False
    critical_threshold: Dict = field(default_factory=dict)
    pre_transition: Dict = field(default_factory=dict)
    post_transition: Dict = field(default_factory=dict); ai_context: str = ""

@dataclass
class ToxicitySimResult:
    toxic_nodes: List[Dict] = field(default_factory=list)
    entropy_trajectory: List[float] = field(default_factory=list)
    innovation_trajectory: List[float] = field(default_factory=list)
    collapse_risk: float = 0.0; collapse_timeline: int = 0
    fission_points: List[str] = field(default_factory=list); ai_context: str = ""


class AcademicReactionEngine:
    def __init__(self):
        self._enabled = True; self._graph = None; self._concepts = []

    @property
    def enabled(self): return self._enabled
    def set_enabled(self, v): self._enabled = v
    def bind_data(self, g, c): self._graph = g; self._concepts = c
    def is_ready(self): return self._graph is not None and self._graph.number_of_nodes() > 0

    def _net_stats(self, G):
        if G.number_of_nodes() == 0:
            return {"nodes":0,"edges":0,"density":0,"components":0,"clustering":0,"avg_degree":0}
        s = {"nodes":G.number_of_nodes(),"edges":G.number_of_edges(),"density":nx.density(G),
             "components":nx.number_connected_components(G),"clustering":nx.average_clustering(G),
             "avg_degree":sum(d for _,d in G.degree())/G.number_of_nodes()}
        try:
            if nx.is_connected(G): s["avg_path"]=nx.average_shortest_path_length(G)
            else:
                lcc=max(nx.connected_components(G),key=len); s["avg_path"]=nx.average_shortest_path_length(G.subgraph(lcc))
        except: s["avg_path"]=0
        return s

    # 1. Concept Ablation
    def concept_ablation(self, target):
        r = AblationResult(target_node=target)
        if not self.is_ready(): r.ai_context="ERROR: no data"; return r
        G = self._graph
        if target not in G: r.ai_context=f"ERROR: '{target}' not found"; return r
        r.original_stats = self._net_stats(G)
        r.affected_nodes = list(G.neighbors(target))
        Ga = G.copy(); Ga.remove_node(target)
        r.ablated_stats = self._net_stats(Ga)
        r.stability_change = r.ablated_stats.get("clustering",0) - r.original_stats.get("clustering",0)
        # conjugation break check
        nbs = r.affected_nodes
        r.conjugation_broken = False
        if len(nbs) >= 2:
            for i in range(min(len(nbs),5)):
                for j in range(i+1,min(len(nbs),5)):
                    if nbs[i] in Ga and nbs[j] in Ga and not nx.has_path(Ga,nbs[i],nbs[j]):
                        r.conjugation_broken = True; break
        # aromatic collapse
        try:
            for cy in nx.cycle_basis(G):
                if target in cy: r.aromatic_collapsed = True; break
        except: pass
        # new centers
        try:
            oc = nx.degree_centrality(G); ac = nx.degree_centrality(Ga)
            gains = sorted(((n, ac[n]-oc.get(n,0)) for n in ac), key=lambda x:x[1], reverse=True)
            r.new_centers = [n for n,g in gains[:5] if g>0]
        except: pass
        for k in r.original_stats:
            ov=r.original_stats[k]; av=r.ablated_stats.get(k,0)
            if isinstance(ov,(int,float)) and isinstance(av,(int,float)):
                r.metric_changes[k]={"original":round(ov,4),"ablated":round(av,4),"delta":round(av-ov,4)}
        r.ai_context = (f"Ablation: removed '{target}'. Orig {r.original_stats.get('nodes',0)} nodes → "
                        f"{r.ablated_stats.get('nodes',0)} nodes. Stability Δ={r.stability_change:+.4f}. "
                        f"Conjugation broken: {r.conjugation_broken}. Aromatic collapsed: {r.aromatic_collapsed}. "
                        f"Affected: {','.join(r.affected_nodes[:10])}. New centers: {','.join(r.new_centers[:5])}.")
        return r

    # 2. Concept Catalysis
    def concept_catalysis(self, catalyst_name):
        r = CatalysisResult(catalyst_name=catalyst_name, catalyst_type="catalyst")
        if not self.is_ready(): r.ai_context="ERROR: no data"; return r
        G = self._graph
        try:
            from networkx.algorithms.community import greedy_modularity_communities
            comms = [set(c) for c in greedy_modularity_communities(G)]
        except: comms = [set(c) for c in nx.connected_components(G)]
        n2c = {}
        for i,c in enumerate(comms):
            for n in c: n2c[n]=i
        cross_before = sum(1 for u,v in G.edges() if n2c.get(u,-1)!=n2c.get(v,-2))
        # relevance
        nodes=list(G.nodes()); max_sim=0
        for nd in nodes:
            ov=len(set(catalyst_name.lower())&set(nd.lower())); ml=max(len(catalyst_name),len(nd),1)
            max_sim=max(max_sim, ov/ml)
        rel = min(1.0, max_sim*0.6+min(1.0,len(nodes)/50)*0.4)
        r.fusion_speed_change = rel*0.35
        r.conjugation_probability_change = rel*nx.average_clustering(G)*0.5
        sizes=sorted([len(c) for c in comms],reverse=True)
        r.chirality_change = rel*(sizes[0]-sizes[-1])/max(sizes[0],1)*0.3 if len(sizes)>=2 else 0
        # affected pairs
        pairs=[]
        sc = sorted(((n,G.nodes[n].get("score",0)) for n in nodes),key=lambda x:x[1],reverse=True)[:20]
        for i,(n1,s1) in enumerate(sc):
            for j,(n2,s2) in enumerate(sc):
                if i>=j: continue
                if n2c.get(n1)!=n2c.get(n2) and not G.has_edge(n1,n2):
                    pairs.append({"source":n1,"target":n2,"Ea":round(1-rel*0.4,3),"P":round(rel*(s1+s2)/20,3)})
                    if len(pairs)>=10: break
            if len(pairs)>=10: break
        r.affected_pairs = pairs
        r.energy_landscape = {"Ea_reduction":round(rel*0.4,4),"eq_shift":round(rel*0.2,4),
                              "selectivity":round(min(1,rel*1.5),4),"cross_before":cross_before,
                              "cross_after_est":cross_before+int(rel*len(comms)*2)}
        r.ai_context = (f"Catalysis: '{catalyst_name}', rel={rel:.3f}. "
                        f"Fusion Δ={r.fusion_speed_change:+.1%}, Conj Δ={r.conjugation_probability_change:+.1%}. "
                        f"Pairs={len(pairs)}, Ea_red={r.energy_landscape['Ea_reduction']:.1%}.")
        return r

    # 3. Phase Transition
    def phase_transition(self, resource=0.5, citation=0.5, diversity=0.5):
        r = PhaseTransitionResult()
        if not self.is_ready(): r.ai_context="ERROR: no data"; return r
        G = self._graph
        d=nx.density(G); cc=nx.average_clustering(G)
        nc=nx.number_connected_components(G); nn=G.number_of_nodes(); frag=nc/max(nn,1)
        def phase(d,c,f):
            if d>0.15 and c>0.3 and f<0.1: return "固相" if True else "Solid"
            elif d>0.05 and c>0.1 and f<0.3: return "液相" if True else "Liquid"
            else: return "气相" if True else "Gas"
        cur = phase(d,cc,frag)
        sd=d*(0.5+resource); sc=cc*(0.3+citation); sf=frag*(1.5-diversity)
        sim = phase(sd,sc,max(0,sf))
        r.transition_detected = cur!=sim
        # node phase dist
        pc={"固相":0,"液相":0,"气相":0}
        for n in G.nodes():
            deg=G.degree(n); lcc=nx.clustering(G,n)
            if deg>=5 and lcc>0.3: pc["固相"]+=1
            elif deg>=2 and lcc>0.1: pc["液相"]+=1
            else: pc["气相"]+=1
        r.phase_distribution = pc
        r.pre_transition={"phase":cur,"density":round(d,4),"clustering":round(cc,4),"frag":round(frag,4),"components":nc}
        r.post_transition={"phase":sim,"density":round(sd,4),"clustering":round(sc,4),
                           "frag":round(max(0,sf),4),"transition":f"{cur}→{sim}" if r.transition_detected else "none"}
        r.critical_threshold={"solid→liquid":{"density<":0.15,"clustering<":0.3},
                              "liquid→gas":{"frag>":0.3,"clustering<":0.1},
                              "current":{"density":round(d,4),"clustering":round(cc,4),"frag":round(frag,4)}}
        r.ai_context = (f"Phase sim: resource={resource:.1%}, citation={citation:.1%}, diversity={diversity:.1%}. "
                        f"Current={cur}, Simulated={sim}. Transition={'YES' if r.transition_detected else 'NO'}. "
                        f"Density={d:.4f}, Clustering={cc:.4f}, Frag={frag:.4f}.")
        return r

    # 4. Structural Toxicity
    def structural_toxicity(self, steps=20):
        r = ToxicitySimResult()
        if not self.is_ready(): r.ai_context="ERROR: no data"; return r
        G = self._graph
        dc=nx.degree_centrality(G); bc=nx.betweenness_centrality(G); cl=nx.clustering(G)
        toxic=[]
        for n in G.nodes():
            dv=dc.get(n,0); bv=bc.get(n,0); cv=cl.get(n,0)
            sc=(bv*0.5+cv*0.5); tx=dv-sc
            if tx>0: toxic.append({"name":n,"deg":round(dv,4),"bet":round(bv,4),"clust":round(cv,4),
                                   "toxicity":round(min(1,tx),4),"contribution":round(sc,4)})
        toxic.sort(key=lambda x:x["toxicity"],reverse=True)
        r.toxic_nodes = toxic[:10]
        # simulate
        Gs = G.copy(); ent=[]; inn=[]
        for step in range(steps):
            for tn in r.toxic_nodes:
                nm=tn["name"]
                if nm not in Gs: continue
                tox=tn["toxicity"]
                for nb in list(Gs.neighbors(nm)):
                    if nb in Gs.nodes:
                        oi=Gs.nodes[nb].get("innovation_index",0.5)
                        Gs.nodes[nb]["innovation_index"]=max(0,oi-tox*0.02)
                        if Gs.has_edge(nm,nb): Gs[nm][nb]["weight"]=Gs[nm][nb].get("weight",1)*(1+tox*0.05)
            degs=[d for _,d in Gs.degree()]; total=sum(degs)
            if total>0:
                ps=[d/total for d in degs if d>0]; entropy=-sum(p*math.log2(p) for p in ps if p>0)
            else: entropy=0
            ent.append(round(entropy,4))
            invs=[Gs.nodes[n].get("innovation_index",0.5) for n in Gs.nodes()]
            inn.append(round(sum(invs)/max(len(invs),1),4))
        r.entropy_trajectory=ent; r.innovation_trajectory=inn
        if len(ent)>=2:
            et=ent[-1]-ent[0]; it=inn[-1]-inn[0]; r.collapse_risk=min(1,max(0,et*2-it*3))
        r.collapse_timeline=max(1,int(steps*(1-r.collapse_risk))) if r.collapse_risk>0.7 else (steps*2 if r.collapse_risk>0.3 else 0)
        try: r.fission_points=sorted(list(nx.articulation_points(G)),key=lambda n:G.degree(n),reverse=True)[:5]
        except: pass
        r.ai_context = (f"Toxicity sim: {len(r.toxic_nodes)} toxic nodes, {steps} steps. "
                        f"Entropy: {ent[0]:.4f}→{ent[-1]:.4f}. Innovation: {inn[0]:.4f}→{inn[-1]:.4f}. "
                        f"Collapse risk: {r.collapse_risk:.1%}. Fission pts: {','.join(r.fission_points[:3])}.")
        return r
    def get_status(self):
        return {"enabled":self._enabled,"ready":self.is_ready(),
                "nodes":self._graph.number_of_nodes() if self._graph else 0}

# ACN v7.1 Manual Text Extract

```text
ACN v7.1 User Manual (Academic Chemical
Network)
Version: v7.1 Generated: 2026-02-20 Mode: Local (Gradio UI)

Contents
1. Overview
2. Install and Launch
3. Quick Start (15 minutes)
4. Architecture and Data Flow
5. Feature Overview
6. Formula List
7. Mechanism Diagram
8. Operating Guide
9. FAQ and Troubleshooting
10. Appendix

1. Overview
ACN v7.1 is a local academic analysis and visualization device. It parses uploaded documents into text,
extracts concepts, builds a concept network, and provides multiple analogy-based analyses (reaction
kinetics, quantum-like models, toxicity/catalysis, decay/lifecycle, counterfactuals, ARE structural
experiments, and ACL advanced annotations) via an interactive UI with export support.

2. Install and Launch
2.1 Requirements
Python: the project does not pin a version; 3.10-3.12 is a practical baseline (depends on your
environment). OS: Windows/macOS/Linux (bat/sh scripts included).

2.2 Install dependencies
pip install -r requirements.txt

2.3 Launch
python app.py
# Windows
start_acn.bat
# Linux/macOS
bash start_acn.sh

3. Quick Start (15 minutes)
1) Launch ACN (see 2.3)
2) Upload a small .txt file first (avoid PDF complexity)
3) Parse/load and confirm success counts + text preview
4) Set top_n=30, min_length=2, extract concepts (columns: term/score/frequency/type/risk/innovation)
5) Build the network and view 2D/3D
6) Run one analysis module (ARE or Quantum) to validate outputs
7) If export is available, export and record the output path

4. Architecture and Data Flow
4.1 Core objects
current_text: merged text from parsed files. current_concept_objects: concept object list. current_graph:
networkx Graph (concept network).

4.2 Main pipeline
Files -> Parse -> Text -> Concept Extraction -> Concept Objects -> Build Graph -> Visualize/Analyze ->
Export/Report

5. Feature Overview
- Parsing: PDF/DOCX/XLSX/PPTX/text (as implemented in file_handler)
- Concept extraction: terms, frequency, scores, types, risk, innovation
- “Concept reactions”: hydrolysis/saponification/cracking/conjugation weighting (if exposed in UI)
- Graph building: nodes/edges, weights, attribute injection
- Visualization: 2D network (pyvis/vis-network), 3D network (plotly + spring_layout)
- Analysis modules: kinetics, quantum, toxicity/catalysis, decay/lifecycle, counterfactual, ARE, ACL
- Optional AI: APL (OpenAI-compatible) and Ollama for reports/explanations/Q&A; (if exposed in UI)

6. Formula List
Scope: formulas that are explicit or materially affect outputs; library-implemented math is represented in
standard form where relevant.
ID

Formula

Notes

F-001

ΔG = -T·ln(K)

Gibbs free energy (guard K<=0)

F-002

Ea = | s_target - (s_i + s_j)/2 |

Activation energy estimate (synthesis)

F-003

k = exp(-0.05·Ea)

Rate constant (branch: Ea<=0 => k=1)

F-004

v = 0.001·k·s_i·s_j

Reaction rate (synthesis)

F-005

K = s_target / max(1, 0.01·s_i·s_j)

Equilibrium constant (denominator guard)

F-007

μ=(1/n)Σ s_i; σ = sqrt((1/n)Σ (s_i-μ)^2)

Toxicity stats (empty-set fallback)

F-008

tox = 0.3 + 0.4·(1 - s/μ)

Potential div-by-zero if µ=0 (needs eps)

F-009

tox = 0.5 + 0.3·(s-μ)/(3σ)

σ fallback prevents div-by-zero

F-010

sc=0.5·bet+0.5·clust; tx=deg_centrality-sc

ARE toxicity contribution

F-013

H=-Σ p_i log2 p_i; p_i=deg_i/Σ deg

Structural entropy (total=0 => 0)

F-014

risk=clip(2·ΔH - 3·ΔI,0,1)

Collapse risk

F-015

spring_layout (force-directed)

seed=42 improves reproducibility

F-016

size = 10 + 4·score

Node size mapping (recommend clipping)

F-018

U=-Σ p ln(p+1e-10)

Uncertainty/entropy (log(0) guard)

F-019

w=exp(-0.1·E)

Boltzmann weight

F-020

H_type=-Σ (v/Σ v) ln(v/Σ v+1e-10)

Type distribution entropy

7. Mechanism Diagram
Mermaid (copyable text; render in Markdown/Pandoc):
` ` `mermaid
flowchart LR
U[Upload Files] --> A[app.py: Gradio]
A --> B[app_core.ACNApplication]
B --> FH[file_handler.parse_file] --> T[current_text]
T --> CE[concept_extractor.extract_concepts] --> COBJ[current_concepts/objects]
COBJ --> NB[network_builder] --> G[current_graph]
G --> V2D[visualizer: 2D HTML]
G --> V3D[visualizer: 3D plotly]
G --> ARE[are_engine]
G --> ACL[acl_engine]
COBJ --> RK[reaction_kinetics]
COBJ --> CT[catalysis_toxicity]
G --> QM[quantum_models]
G --> CF[counterfactual]
COBJ --> DC[decay_lifecycle]
B --> AI[global_ai/ai_runtime/ollama_client (optional)]
V2D --> OUT[UI/Export]
V3D --> OUT

ARE --> OUT
ACL --> OUT
RK --> OUT
CT --> OUT
QM --> OUT
CF --> OUT
DC --> OUT
AI --> OUT
` ` `

8. Operating Guide
8.1 File parsing
Upload files -> Parse. Check: success/fail counts, preview text, error messages.

8.2 Concept extraction
Set top_n, min_length, include functional groups -> Extract -> Inspect the concept table.

8.3 Build and visualize the network
Build graph -> View 2D network (zoom/pan) -> Generate 3D network (rotate/zoom).

8.4 Analysis modules
Run modules via UI buttons: ARE/ACL/Quantum/Kinetics/Toxicity/Lifecycle/Counterfactual. If a module
fails, check UI errors and logs first.

8.5 AI (optional)
APL: set APL_BASE_URL/APL_API_KEY/APL_MODEL or acn_config.json. Ollama: ensure local
service is running and a model is available.

9. FAQ and Troubleshooting
Q1 Missing dependency: pip install -r requirements.txt
Q2 PDF parse failure: validate pipeline with .txt first; convert the PDF if needed
Q3 Zero concepts: ensure text is non-empty; lower min_length; raise top_n
Q4 Blank/cropped graph: reduce node count; switch to 3D; check browser restrictions
Q5 AI not working: configure APL or start Ollama; check status output
Q6 Potential ZeroDivisionError in toxicity branch: use richer input; add eps guarding in code

10. Appendix
10.1 Dependencies (requirements.txt)

gradio>=4.0, networkx, numpy, plotly, pyvis, jieba, matplotlib, httpx, pandas, python-docx, PyPDF2,
openpyxl, python-pptx

10.2 APL configuration
# Environment variables
APL_BASE_URL=...
APL_API_KEY=...
APL_MODEL=...
# or acn_config.json
{"apl":{"base_url":"...","api_key":"...","model":"..."}}

10.3 PDF build commands
pandoc ACN_v7.1_Manual_EN.md -o ACN_v7.1_Manual_EN.pdf
pandoc ACN_v7.1_Manual_EN.md -o ACN_v7.1_Manual_EN.pdf --pdf-engine=xelatex
```

# Architecture / 架构说明

ACN v7.1 is organized as a local Gradio application with several analysis layers.

ACN v7.1 是一个本地 Gradio 应用，由多个分析层组成。

## Pipeline / 流程

```text
Files
  ↓
EnhancedFileHandler
  ↓
Merged text + metadata
  ↓
EnhancedConceptExtractor
  ↓
Concept objects
  ↓
EnhancedNetworkBuilder
  ↓
NetworkX graph
  ↓
EnhancedVisualizer + analysis engines
  ↓
2D/3D visualization, AI explanation, export
```

## Main modules / 主要模块

- `app.py`: Gradio UI.
- `app_core.py`: state management and workflow orchestration.
- `file_handler.py`: PDF, DOCX, spreadsheet, slide, and text parsing.
- `concept_extractor.py`: keyword and concept extraction.
- `network_builder.py`: concept graph construction.
- `visualizer.py`: network rendering and export.
- `reaction_kinetics.py`: reaction-style metaphor calculations.
- `quantum_models.py`: quantum-like and thermodynamic analogy models.
- `are_engine.py`: Academic Reaction Engine structural experiments.
- `acl_engine.py`: Advanced Chemistry Layer annotations.
- `global_ai.py`, `ai_runtime.py`, `ollama_client.py`: AI explanations and backend integration.

## Design note / 设计说明

The project treats academic concepts as analyzable objects inside a network. Chemistry and physics metaphors provide a way to describe field structure, not a replacement for real experiments.

本项目把学术概念当作网络中的可分析对象。化学与物理隐喻用于描述领域结构，而不是替代真实实验。

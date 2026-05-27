#!/usr/bin/env python3
"""Lightweight repository self-check for ACN."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
required = [
    "README.md", "LICENSE", "requirements.txt", "app.py", "run.py",
    "app_core.py", "concept_extractor.py", "network_builder.py", "visualizer.py",
    "docs/ARCHITECTURE.md", "examples/sample_academic_chemistry_text.txt",
]
missing = [p for p in required if not (ROOT / p).exists()]
if missing:
    print("Missing required files:", missing)
    sys.exit(1)

bad = []
for p in ROOT.rglob("*"):
    if "__pycache__" in p.parts or p.suffix in {".pyc", ".pyo"}:
        bad.append(str(p.relative_to(ROOT)))
if bad:
    print("Cache files should not be committed:", bad[:20])
    sys.exit(1)

print("ACN selfcheck passed.")

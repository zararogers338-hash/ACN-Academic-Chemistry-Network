#!/usr/bin/env python3
"""Smoke test that avoids launching the UI or requiring external AI backends."""
from pathlib import Path
import ast

ROOT = Path(__file__).resolve().parent
py_files = [p for p in ROOT.glob("*.py") if p.name not in {"smoke_test.py"}]
for p in py_files:
    ast.parse(p.read_text(encoding="utf-8", errors="ignore"), filename=str(p))

sample = ROOT / "examples" / "sample_academic_chemistry_text.txt"
text = sample.read_text(encoding="utf-8")
assert "concept" in text.lower() or "概念" in text
assert "network" in text.lower() or "网络" in text
print("ACN smoke test passed.")

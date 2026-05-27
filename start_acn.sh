#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
echo "==================================="
echo "  ACN v7.1 - Academic Chemistry Network"
echo "==================================="
echo ""
echo "Installing dependencies..."
python3 -m pip install -r requirements.txt
echo ""
echo "Starting ACN v7.1..."
python3 run.py

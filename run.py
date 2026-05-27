#!/usr/bin/env python3
"""
ACN v7.1 launcher.

This launcher avoids editing installed third-party package files. The Gradio runtime
compatibility shim is applied in-memory by app.py when needed.
"""
from app import create_interface, find_free_port


def main() -> None:
    port = find_free_port(7860)
    print("=" * 64)
    print("  ⚛️  ACN v7.1 - Academic Chemistry Network")
    print("  Academic document parsing, concept-network construction, and")
    print("  chemistry-inspired analysis for research exploration.")
    print("=" * 64)
    print(f"Starting ACN v7.1: http://127.0.0.1:{port}")
    interface = create_interface()
    interface.launch(server_name="0.0.0.0", server_port=port, share=False, show_error=True, inbrowser=True)


if __name__ == "__main__":
    main()

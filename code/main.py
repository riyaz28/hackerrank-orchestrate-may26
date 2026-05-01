#!/usr/bin/env python3
"""
Terminal entry point for the local-only support triage agent.

Run from the repository root:
    python code/main.py
"""

from __future__ import annotations

import argparse
from pathlib import Path

from agent import SupportTriageAgent
from config import DEFAULT_INPUT, DEFAULT_OUTPUT, REPO_ROOT
from io_utils import run_csv


def main() -> int:
    parser = argparse.ArgumentParser(description="Local support triage agent")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    agent = SupportTriageAgent(REPO_ROOT)
    counts = run_csv(agent, args.input, args.output)

    print(f"Wrote {counts['total']} rows to {args.output}")
    print(
        f"Corpus documents: {len(agent.retriever.documents)} | "
        f"replied={counts['replied']} escalated={counts['escalated']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

from agent import SupportTriageAgent
from models import OUT_FIELDS


def run_csv(agent: SupportTriageAgent, input_path: Path, output_path: Path) -> Counter[str]:
    with input_path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    counts: Counter[str] = Counter()
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUT_FIELDS)
        writer.writeheader()
        for row in rows:
            result = agent.triage(row)
            counts[result.status] += 1
            writer.writerow(result.as_dict())

    counts["total"] = len(rows)
    return counts

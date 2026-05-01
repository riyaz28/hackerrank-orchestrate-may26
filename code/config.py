from __future__ import annotations

import os
import random
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_ROOT = REPO_ROOT / "data"
DEFAULT_INPUT = REPO_ROOT / "support_tickets" / "support_tickets.csv"
DEFAULT_OUTPUT = REPO_ROOT / "support_tickets" / "output.csv"

# The implementation is deterministic. There is no sampling today, but keeping a
# seed in one place makes future scoring/model changes reproducible by default.
RANDOM_SEED = int(os.getenv("SUPPORT_AGENT_SEED", "0"))
random.seed(RANDOM_SEED)

# This agent intentionally has no API provider. If a future version adds one,
# read secrets from environment variables only and keep this default offline.
OFFLINE_ONLY = os.getenv("SUPPORT_AGENT_OFFLINE_ONLY", "1") != "0"

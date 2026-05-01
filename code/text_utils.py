from __future__ import annotations

import re


STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "can", "for", "from",
    "have", "help", "how", "i", "in", "is", "it", "me", "my", "of", "on", "or",
    "our", "please", "the", "this", "to", "we", "what", "when", "where", "with",
    "you", "your",
}


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def tokenize(text: str) -> list[str]:
    return [
        token
        for token in re.findall(r"[a-z0-9][a-z0-9_+.-]*", text.lower())
        if len(token) > 1 and token not in STOPWORDS
    ]


def first_heading(text: str, fallback: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("title:"):
            return stripped.split(":", 1)[1].strip().strip('"')
        if stripped.startswith("# "):
            return stripped[2:].strip()
    return fallback

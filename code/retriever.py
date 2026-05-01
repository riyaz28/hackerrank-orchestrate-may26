from __future__ import annotations

import math
from collections import Counter, defaultdict
from pathlib import Path

from models import Document
from text_utils import first_heading, normalize, tokenize


class LexicalRetriever:
    """Small deterministic RAG layer over the shipped markdown support corpus."""

    def __init__(self, data_root: Path):
        self.data_root = data_root
        self.documents = self._load_documents()
        self.idf = self._build_idf()

    def search(self, query: str, company: str) -> Document | None:
        query_tokens = Counter(tokenize(query))
        if not query_tokens:
            return None

        requested_company = company.lower() if company and company.lower() != "none" else ""
        scored: list[tuple[float, Document]] = []
        for doc in self.documents:
            overlap = set(query_tokens) & set(doc.tokens)
            if not overlap:
                continue

            score = sum(
                (1 + math.log(query_tokens[token] + 1))
                * (1 + math.log(doc.tokens[token] + 1))
                * self.idf.get(token, 1.0)
                for token in overlap
            )
            if requested_company in {"hackerrank", "claude", "visa"}:
                score *= 1.4 if doc.company == requested_company else 0.4
            scored.append((score, doc))

        return max(scored, default=(0, None), key=lambda item: item[0])[1]

    def _load_documents(self) -> list[Document]:
        docs: list[Document] = []
        for path in self.data_root.rglob("*.md"):
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if len(normalize(text)) < 40:
                continue

            company = path.relative_to(self.data_root).parts[0].lower()
            title = first_heading(text, path.stem.replace("-", " "))
            docs.append(
                Document(
                    path=path,
                    company=company,
                    area=self._area_from_path(path),
                    title=title,
                    text=text,
                    tokens=Counter(tokenize(text + " " + title + " " + str(path))),
                )
            )
        return docs

    def _build_idf(self) -> dict[str, float]:
        doc_freq: defaultdict[str, int] = defaultdict(int)
        for doc in self.documents:
            for token in doc.tokens:
                doc_freq[token] += 1
        total = max(len(self.documents), 1)
        return {token: math.log((total + 1) / (count + 1)) + 1 for token, count in doc_freq.items()}

    def _area_from_path(self, path: Path) -> str:
        rel = path.relative_to(self.data_root)
        if rel.parts[0] == "hackerrank":
            return rel.parts[1] if len(rel.parts) > 2 else "general_help"
        if rel.parts[0] == "claude":
            return rel.parts[1].replace("-", "_") if len(rel.parts) > 2 else "claude"
        if rel.parts[0] == "visa":
            rel_text = str(rel).lower()
            if "travel" in rel_text:
                return "travel_support"
            if "fraud" in rel_text:
                return "fraud_protection"
            if "dispute" in rel_text:
                return "dispute_resolution"
            return "general_support"
        return "general_support"

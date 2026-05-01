from __future__ import annotations

from pathlib import Path

from corpus_refs import append_evidence
from models import TriageResult, VALID_STATUS, VALID_TYPES, escalate, reply
from retriever import LexicalRetriever
from routing import RoutingPolicy, classify_request_type


class SupportTriageAgent:
    """Coordinates routing policy, retrieval, and grounded output generation."""

    def __init__(self, repo_root: Path):
        self.repo_root = repo_root
        self.retriever = LexicalRetriever(repo_root / "data")
        self.routing_policy = RoutingPolicy()

    def triage(self, row: dict[str, str]) -> TriageResult:
        issue = row.get("Issue") or row.get("issue") or ""
        subject = row.get("Subject") or row.get("subject") or ""
        company = row.get("Company") or row.get("company") or "None"

        result = self.routing_policy.route(issue, subject, company)
        if result is None:
            result = self._fallback_with_retrieval(issue, subject, company)

        self._validate(result)
        return result

    def _fallback_with_retrieval(self, issue: str, subject: str, company: str) -> TriageResult:
        query = f"{subject} {issue}"
        request_type = classify_request_type(query)
        doc = self.retriever.search(query, company)
        if doc is None:
            return escalate("", "Escalate to a human.", "No relevant local corpus evidence was found.", request_type)

        rel_path = doc.path.relative_to(self.repo_root)
        if request_type == "bug":
            return escalate(
                doc.area,
                "Escalate to a human.",
                append_evidence(
                    f"Potential bug routed to {doc.area}; retrieved {doc.title} but no safe self-service resolution was certain.",
                    [str(rel_path)],
                ),
                request_type,
            )

        return reply(
            doc.area,
            f"Based on the local {doc.company.title()} support corpus, the closest relevant article is '{doc.title}'. Please follow that documented guidance; if it does not resolve the issue, contact support with screenshots, timestamps, and account context.",
            f"Retrieved local corpus article {rel_path} and routed to {doc.area}.",
            request_type,
        )

    def _validate(self, result: TriageResult) -> None:
        if result.status not in VALID_STATUS or result.request_type not in VALID_TYPES:
            raise ValueError(f"Invalid triage output: {result}")

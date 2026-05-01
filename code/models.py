from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path


OUT_FIELDS = ["status", "product_area", "response", "justification", "request_type"]
VALID_STATUS = {"replied", "escalated"}
VALID_TYPES = {"product_issue", "feature_request", "bug", "invalid"}


@dataclass(frozen=True)
class Document:
    path: Path
    company: str
    area: str
    title: str
    text: str
    tokens: Counter[str]


@dataclass(frozen=True)
class TriageResult:
    status: str
    product_area: str
    response: str
    justification: str
    request_type: str

    def as_dict(self) -> dict[str, str]:
        return {
            "status": self.status,
            "product_area": self.product_area,
            "response": self.response,
            "justification": self.justification,
            "request_type": self.request_type,
        }


def escalate(area: str, response: str, why: str, request_type: str = "product_issue") -> TriageResult:
    return TriageResult("escalated", area, response, why, request_type)


def reply(area: str, response: str, why: str, request_type: str = "product_issue") -> TriageResult:
    return TriageResult("replied", area, response, why, request_type)

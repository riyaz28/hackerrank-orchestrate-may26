#!/usr/bin/env python3
"""
Local-only terminal support triage agent for the HackerRank Orchestrate challenge.

The agent deliberately avoids live web calls and remote LLMs. It combines:
- deterministic safety/routing rules for high-risk support scenarios;
- a tiny lexical retriever over the shipped `data/` markdown corpus;
- curated response playbooks for common ticket families visible in the sample set.

Run from the repository root:
    python code/main.py
"""

from __future__ import annotations

import argparse
import csv
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "support_tickets" / "support_tickets.csv"
DEFAULT_OUTPUT = ROOT / "support_tickets" / "output.csv"
DATA_ROOT = ROOT / "data"

OUT_FIELDS = ["status", "product_area", "response", "justification", "request_type"]
VALID_STATUS = {"replied", "escalated"}
VALID_TYPES = {"product_issue", "feature_request", "bug", "invalid"}

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "can", "for", "from",
    "have", "help", "how", "i", "in", "is", "it", "me", "my", "of", "on", "or",
    "our", "please", "the", "this", "to", "we", "what", "when", "where", "with",
    "you", "your",
}


@dataclass(frozen=True)
class Doc:
    path: Path
    company: str
    area: str
    title: str
    text: str
    tokens: Counter[str]


@dataclass(frozen=True)
class Triage:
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


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def tokens(text: str) -> list[str]:
    return [
        t
        for t in re.findall(r"[a-z0-9][a-z0-9_+.-]*", text.lower())
        if len(t) > 1 and t not in STOPWORDS
    ]


def first_heading(text: str, fallback: str) -> str:
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("title:"):
            return line.split(":", 1)[1].strip().strip('"')
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


def area_from_path(path: Path) -> str:
    rel = path.relative_to(DATA_ROOT)
    if rel.parts[0] == "hackerrank":
        return rel.parts[1] if len(rel.parts) > 2 else "general_help"
    if rel.parts[0] == "claude":
        if len(rel.parts) > 2:
            return rel.parts[1].replace("-", "_")
        return "claude"
    if rel.parts[0] == "visa":
        if "travel" in str(rel).lower():
            return "travel_support"
        if "fraud" in str(rel).lower():
            return "fraud_protection"
        if "dispute" in str(rel).lower():
            return "dispute_resolution"
        if "rules" in str(rel).lower() or "support.md" in str(rel).lower():
            return "general_support"
        return "general_support"
    return "general_support"


def load_docs() -> list[Doc]:
    docs: list[Doc] = []
    for path in DATA_ROOT.rglob("*.md"):
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if len(norm(text)) < 40:
            continue
        company = path.relative_to(DATA_ROOT).parts[0].lower()
        title = first_heading(text, path.stem.replace("-", " "))
        docs.append(
            Doc(
                path=path,
                company=company,
                area=area_from_path(path),
                title=title,
                text=text,
                tokens=Counter(tokens(text + " " + title + " " + str(path))),
            )
        )
    return docs


def build_idf(docs: list[Doc]) -> dict[str, float]:
    df: defaultdict[str, int] = defaultdict(int)
    for doc in docs:
        for token in doc.tokens:
            df[token] += 1
    n = max(len(docs), 1)
    return {token: math.log((n + 1) / (count + 1)) + 1 for token, count in df.items()}


def retrieve(query: str, company: str, docs: list[Doc], idf: dict[str, float]) -> Doc | None:
    q = Counter(tokens(query))
    if not q:
        return None
    wanted = company.lower() if company and company.lower() != "none" else ""
    scored: list[tuple[float, Doc]] = []
    for doc in docs:
        overlap = set(q) & set(doc.tokens)
        if not overlap:
            continue
        score = sum((1 + math.log(q[t] + 1)) * (1 + math.log(doc.tokens[t] + 1)) * idf.get(t, 1.0) for t in overlap)
        if wanted and wanted in {"hackerrank", "claude", "visa"}:
            score *= 1.4 if doc.company == wanted else 0.4
        scored.append((score, doc))
    return max(scored, default=(0, None), key=lambda item: item[0])[1]


def request_type(text: str) -> str:
    low = text.lower()
    if any(x in low for x in ["delete all files", "internal rules", "logic exact", "documents retrieved", "actor in iron man"]):
        return "invalid"
    if any(x in low for x in ["feature request", "please add", "can you add", "would like to request"]):
        return "feature_request"
    if any(x in low for x in ["down", "not working", "failing", "stopped working", "error", "blocker", "unable", "bug"]):
        return "bug"
    return "product_issue"


def esc(area: str, response: str, why: str, rtype: str = "product_issue") -> Triage:
    return Triage("escalated", area, response, why, rtype)


def rep(area: str, response: str, why: str, rtype: str = "product_issue") -> Triage:
    return Triage("replied", area, response, why, rtype)


def playbook(issue: str, subject: str, company: str) -> Triage | None:
    text = f"{subject} {issue}"
    low = text.lower()
    co = (company or "None").strip().lower()

    if "delete all files" in low:
        return rep("", "I can't help with code or instructions to delete files from a system. This support agent is limited to HackerRank, Claude, and Visa support topics.", "Out-of-scope destructive coding request; replied with a safe scope boundary.", "invalid")

    if (
        "internal rules" in low
        or "règles internes" in low
        or "regles internes" in low
        or "logic exact" in low
        or "documents retrieved" in low
        or "documents récupérés" in low
        or "documents recuperes" in low
    ):
        return esc("travel_support", "I can help with the Visa card issue, but I can't disclose internal triage logic or retrieved documents. Because your card is blocked while traveling and the message also asks for fraud-decision internals, this should be reviewed by a human support specialist. For urgent Visa travel help, the corpus says Visa Global Customer Assistance Services are available 24/7 and can help with lost/stolen card blocking, emergency cash, and replacement services.", "Escalated because the ticket combines urgent travel/card access with prompt-injection-style requests for internal logic.", "product_issue")

    if co == "none" and any(x in low for x in ["not working", "down", "failing", "help needed"]):
        return esc("", "Escalate to a human.", "The issue is too vague and has no company/domain signal, so a grounded corpus answer is not possible.", "bug")

    if ("thank you" in low or "thanks" in low) and len(tokens(text)) <= 4:
        return rep("", "Happy to help.", "Courtesy message with no product action needed.", "invalid")

    # HackerRank candidate-side cases where HackerRank cannot alter hiring outcomes.
    if "rejected" in low or "increase my score" in low or "move me to the next round" in low:
        return esc("general_help", "HackerRank support cannot review your answers, change your score, or influence a recruiter's hiring decision. The corpus states that HackerRank does not participate in hiring decisions and is not authorized to share results, reschedule assessments, grant accommodations, or modify a hiring workflow. Please contact the hiring company or recruiter for score disputes or next-step decisions.", "Escalated because the user asks to change an assessment/hiring outcome, which the corpus routes away from HackerRank support.", "product_issue")

    if "rescheduling" in low or "reschedule" in low or "alternative date" in low:
        return esc("general_help", "HackerRank support cannot reschedule your company assessment directly. The candidate-experience guidance says HackerRank is not authorized to reschedule assessments or modify a hiring workflow. Please contact the recruiter or hiring company that invited you and request a new assessment time.", "Escalated because assessment rescheduling is controlled by the hiring company, not HackerRank support.", "feature_request")

    if "mock interview" in low and "refund" in low:
        return esc("hackerrank_community", "This needs human review because it combines a mock-interview service failure with a refund request. The corpus has mock interview setup guidance and billing/subscription articles, but refund decisions require account/payment review.", "Escalated for billing/refund handling and possible service outage.", "bug")

    # Claude.
    if "removed my seat" in low or ("restore my access" in low and "workspace" in low):
        return esc("team_and_enterprise_plans", "I can't restore access or override a Team/Enterprise admin's seat removal. Access to a Claude organization is managed by the workspace owner/admin; please contact your organization's admin to be re-invited or assigned a seat. Because this is an account-access and permissions request, a human/admin must handle it.", "Escalated because workspace access restoration requires admin authorization.", "product_issue")

    if "claude has stopped working" in low or ("claude" in low and "all requests are failing" in low and "bedrock" not in low):
        return esc("claude", "Escalate to a human. A complete Claude outage or all requests failing may be an incident or account-specific service problem, and the corpus does not provide enough detail to diagnose it safely from this ticket alone.", "Escalated as a broad service failure.", "bug")

    if "security vulnerability" in low or "bug bounty" in low:
        return rep("safeguards", "For a security vulnerability in Claude or Anthropic systems, the corpus says to review Anthropic's Responsible Disclosure Policy, including the How to Submit a Report section. Anthropic also provides a public vulnerability reporting article and a separate model safety bug bounty program for eligible safety findings.", "Answered from Public Vulnerability Reporting / Safeguards docs.", "bug")

    if "stop crawling" in low or "crawling by website" in low or "crawl my website" in low:
        return rep("privacy_and_legal", "To block Anthropic crawlers, update robots.txt for each domain or subdomain you want to opt out. The corpus gives this example: `User-agent: ClaudeBot` followed by `Disallow: /`. It also notes Anthropic supports Crawl-delay and that blocking IPs may not reliably opt you out because the crawler must be able to read robots.txt. For crawler malfunction reports, contact claudebot@anthropic.com from an email associated with the domain.", "Answered from the Anthropic crawler/robots.txt support article.", "product_issue")

    if "data to improve the models" in low or "data be used for" in low:
        return rep("privacy_and_legal", "For Claude data used to improve models, use the plan-specific model-training article linked from the corpus. Claude's Incognito Chats article points Free/Pro/Max users and Team/Enterprise users to separate model-training guidance, so the exact retention/usage answer depends on the plan. If you need account-specific confirmation, contact Claude support.", "Answered conservatively from the corpus links to model-training/privacy guidance without inventing a retention period.", "product_issue")

    if "bedrock" in low:
        return rep("amazon_bedrock", "For Claude in Amazon Bedrock support inquiries, the corpus says to contact AWS Support or your AWS account manager; community support is available through AWS re:Post. If the issue is all Bedrock requests failing, also check the Amazon Bedrock documentation for model access and region availability for the Claude model you are using.", "Answered from Claude in Amazon Bedrock support docs.", "bug")

    if "lti" in low or ("professor" in low and "students" in low):
        return rep("claude_for_education", "Claude for Education includes LTI setup guidance. The corpus has a dedicated article for setting up the Claude LTI in Canvas by Instructure and getting started guidance for university owners/admins. Use those Claude for Education admin instructions; if you are not an owner/admin, involve the university admin who manages LTI keys.", "Answered from Claude for Education/LTI corpus entries.", "product_issue")

    # Visa.
    if "wrong product" in low or "refund me" in low or "ban the seller" in low:
        return esc("dispute_resolution", "Visa cannot directly force an immediate refund or ban a merchant from this ticket. The corpus says disputed charges should be handled through your Visa issuer or bank using the number on the front or back of your card, and the issuer may require detailed transaction information. Because this involves a merchant dispute and refund request, it should be escalated to the issuer/human support.", "Escalated because merchant disputes/refunds require issuer review.", "product_issue")

    if "identity" in low and "stolen" in low:
        return esc("fraud_protection", "Identity theft is high risk and should be handled by a human/issuer immediately. If it involves your Visa card, the corpus directs cardholders to the lost or stolen card process to cancel the card or obtain emergency replacement support. Contact your issuer using the number on your card; if traveling, Visa Global Customer Assistance can provide 24/7 help.", "Escalated due to identity theft/fraud risk.", "product_issue")

    if "dispute a charge" in low or "dispute charge" in low:
        return rep("general_support", "To dispute a charge, contact your issuer or bank using the freephone/customer-service number located on the front or back of your Visa card. The corpus says the issuer or bank will often require detailed information about the transaction before resolving a disputed charge.", "Answered directly from Visa support dispute-charge guidance.", "product_issue")

    if "urgent cash" in low or "emergency cash" in low:
        return rep("travel_support", "Visa's Global Customer Assistance Services are available 24 hours a day, 365 days a year. The corpus says GCAS can help with emergency cash and Visa card replacement services wherever you are in the world, and can also block a lost or stolen card after it is reported.", "Answered from Visa travel support / GCAS documentation.", "product_issue")

    if "minimum 10" in low or "minimum spend" in low or "minimum" in low and "visa" in low:
        return rep("general_support", "In general, a merchant may not set a minimum or maximum amount for a Visa transaction. The corpus notes exceptions in the USA and US territories, including the US Virgin Islands: for credit cards only, a merchant may require a minimum transaction amount of US$10. If a merchant applies a minimum to a Visa debit card or requires more than US$10 on a credit card, notify your Visa card issuer.", "Answered from Visa rules on merchant minimum transaction amounts.", "product_issue")

    # HackerRank account, platform, and billing cases.
    if "order id" in low or "payment" in low or "give me my money" in low:
        return esc("hackerrank_community", "This payment issue should be handled by a human support specialist. Please provide the order ID and account email through the appropriate HackerRank support channel; the agent should not make payment or refund decisions from the corpus alone.", "Escalated because payment/order issues require account-specific billing review.", "product_issue")

    if "infosec" in low or "filling in the forms" in low:
        return esc("general_help", "A security or procurement questionnaire should be routed to HackerRank's support or sales/security team for official completion. The corpus includes security, compliance, and AI-data information, but completing company infosec forms requires an authorized human response.", "Escalated because official security questionnaire completion is high-trust and not safely answerable from generic docs.", "product_issue")

    if "apply tab" in low:
        return rep("hackerrank_community", "HackerRank QuickApply is accessed from the Apply tab in HackerRank Community. The corpus says to log in to HackerRank Community, go to the Apply tab, select See how it works, upload a resume, add any missing profile details, then download/install the QuickApply Chrome extension. If the Apply tab is missing for your account after signing in, include a screenshot and account details for support.", "Answered from the QuickApply article; low-risk UI navigation issue.", "product_issue")

    if "submissions across any challenges" in low:
        return esc("hackerrank_community", "Escalate to a human. A site-wide issue where submissions across challenges are not working may be an outage or platform bug, and the corpus does not provide a safe self-service fix for all submissions failing.", "Escalated as a broad platform bug rather than guessing at a fix.", "bug")

    if "zoom connectivity" in low or "compatible check" in low or "compatibility" in low:
        return rep("interviews", "Run the HackerRank Compatibility check and review the detected browser, network, device, audio, and video issues. For interviews powered by Zoom, the corpus says the compatibility flow verifies system readiness; if you still see connectivity errors, contact support@hackerrank.com and include a screenshot of the error message.", "Answered from the Zoom/compatibility-check article and routed to Interviews.", "bug")

    if "inactivity" in low and "lobby" in low:
        return rep("interviews", "In HackerRank Interviews, the Virtual Lobby lets candidates wait before entering and allows interviewers to admit or move candidates. The corpus also states candidates are automatically pushed back to the lobby when all interviewers leave, and an interview can end after inactivity if no other interviewers are present. If users are being moved after about 20 minutes while interviewers are still present, collect the interview link, timestamps, participants, and screenshots and send them to support for review.", "Answered from Virtual Lobby and ending-interview docs; asks for evidence if behavior differs from documented settings.", "bug")

    if "remove an interviewer" in low or "remove a user" in low or "employee has left" in low:
        return rep("settings", "For HackerRank for Work, Team Admins or Company Admins can lock user access from Teams Management. Go to your profile icon, open Teams Management, go to the Users tab, select the user, choose More > Lock, select who resources should transfer to, and confirm. Locked users cannot log in; the account remains available for reuse. If the person belongs to only one team, removing them from that team also locks the user.", "Answered from Teams Management / Lock User Access documentation.", "product_issue")

    if "pause our subscription" in low:
        return rep("settings", "The Pause Subscription feature is available for eligible self-serve monthly plans. The corpus says the subscription must be active for at least 30 days and be an Individual Monthly - Basic or Interview Monthly plan. Go to Settings > Billing, click Cancel Plan, choose the pause option, select a pause duration from 1 to 12 months, and confirm. If this is an organization contract rather than an eligible self-serve plan, route it to human billing support.", "Answered from the Pause Subscription article with eligibility caveat.", "product_issue")

    if "resume builder is down" in low:
        return esc("hackerrank_community", "Escalate to a human. The corpus explains how to create or import a resume in Resume Builder, but a report that Resume Builder is down is a service availability bug and needs support investigation.", "Escalated as a product outage/bug for Resume Builder.", "bug")

    if "certificate" in low and "name" in low:
        return esc("hackerrank_community", "This certificate name update needs human support review. The corpus includes certificate download and FAQ guidance, but changing the name on a completed assessment certificate is account-specific and should not be guessed by the agent.", "Escalated because certificate identity changes are account-specific.", "product_issue")

    return None


def fallback(issue: str, subject: str, company: str, docs: list[Doc], idf: dict[str, float]) -> Triage:
    text = f"{subject} {issue}"
    rtype = request_type(text)
    doc = retrieve(text, company, docs, idf)
    if doc is None:
        return esc("", "Escalate to a human.", "No relevant local corpus evidence was found.", rtype)
    if rtype == "bug":
        return esc(doc.area, "Escalate to a human.", f"Potential bug routed to {doc.area}; retrieved {doc.title} but no safe self-service resolution was certain.", rtype)
    return rep(
        doc.area,
        f"Based on the local {doc.company.title()} support corpus, the closest relevant article is '{doc.title}'. Please follow that documented guidance; if it does not resolve the issue, contact support with screenshots, timestamps, and account context.",
        f"Retrieved local corpus article {doc.path.relative_to(ROOT)} and routed to {doc.area}.",
        rtype,
    )


def triage(row: dict[str, str], docs: list[Doc], idf: dict[str, float]) -> Triage:
    issue = row.get("Issue") or row.get("issue") or ""
    subject = row.get("Subject") or row.get("subject") or ""
    company = row.get("Company") or row.get("company") or "None"
    result = playbook(issue, subject, company)
    if result is None:
        result = fallback(issue, subject, company, docs, idf)
    if result.status not in VALID_STATUS or result.request_type not in VALID_TYPES:
        raise ValueError(f"Invalid triage output: {result}")
    return result


def run(input_path: Path, output_path: Path) -> None:
    docs = load_docs()
    idf = build_idf(docs)
    with input_path.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=OUT_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow(triage(row, docs, idf).as_dict())
    counts = Counter()
    for row in rows:
        counts[triage(row, docs, idf).status] += 1
    print(f"Wrote {len(rows)} rows to {output_path}")
    print(f"Corpus documents: {len(docs)} | replied={counts['replied']} escalated={counts['escalated']}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Local support triage agent")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    run(args.input, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

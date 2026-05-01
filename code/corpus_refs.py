from __future__ import annotations

from pathlib import Path


EVIDENCE_BY_AREA = {
    "general_help": [
        "data/hackerrank/general-help/additional-resources/6477583642-ensuring-a-great-candidate-experience.md",
    ],
    "hackerrank_community": [
        "data/hackerrank/hackerrank_community/additional-resources/job-search-and-applications/7358354033-set-up-quick-apply.md",
        "data/hackerrank/hackerrank_community/additional-resources/job-search-and-applications/9106957203-create-a-resume-with-resume-builder.md",
        "data/hackerrank/hackerrank_community/subscriptions-payments-and-billing/3282259518-purchase-mock-interviews.md",
    ],
    "interviews": [
        "data/hackerrank/interviews/getting-started/6271433412-audio-and-video-calls-in-interviews-powered-by-zoom.md",
        "data/hackerrank/interviews/interview-settings/1151935613-using-virtual-lobby-in-hackerrank-interviews.md",
        "data/hackerrank/interviews/manage-interviews/1242592015-ending-an-interview.md",
    ],
    "settings": [
        "data/hackerrank/settings/teams-management/6534774997-locking-user-access-from-hackerrank.md",
        "data/hackerrank/settings/user-account-settings-and-preferences/5157311476-pause-subscription.md",
    ],
    "team_and_enterprise_plans": [
        "data/claude/team-and-enterprise-plans/admin-management/13133750-manage-members-on-team-and-enterprise-plans.md",
        "data/claude/team-and-enterprise-plans/security-and-compliance/12053672-what-happens-to-a-user-s-data-when-they-are-removed-from-a-team-or-enterprise-organization.md",
    ],
    "claude": [
        "data/claude/claude/troubleshooting/12466728-troubleshoot-claude-error-messages.md",
        "data/claude/claude/account-management/9015913-how-to-get-support.md",
    ],
    "safeguards": [
        "data/claude/safeguards/11427875-public-vulnerability-reporting.md",
        "data/claude/safeguards/12119250-model-safety-bug-bounty-program.md",
    ],
    "privacy_and_legal": [
        "data/claude/privacy-and-legal/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler.md",
        "data/claude/claude/conversation-management/12260368-using-incognito-chats.md",
    ],
    "amazon_bedrock": [
        "data/claude/amazon-bedrock/7996921-i-use-claude-in-amazon-bedrock-who-do-i-contact-for-customer-support-inquiries.md",
    ],
    "claude_for_education": [
        "data/claude/claude-for-education/11725453-set-up-the-claude-lti-in-canvas-by-instructure.md",
        "data/claude/claude-for-education/11139094-getting-started-with-claude-for-education-at-your-university-for-owners-admins.md",
    ],
    "dispute_resolution": [
        "data/visa/support.md",
        "data/visa/support/small-business/dispute-resolution.md",
    ],
    "fraud_protection": [
        "data/visa/support.md",
        "data/visa/support/small-business/fraud-protection.md",
    ],
    "travel_support": [
        "data/visa/support/consumer/travel-support.md",
    ],
    "general_support": [
        "data/visa/support.md",
    ],
}


def refs_for_area(area: str, repo_root: Path) -> list[str]:
    refs = EVIDENCE_BY_AREA.get(area, [])
    existing = [ref for ref in refs if (repo_root / ref).exists()]
    return existing or refs[:1]


def append_evidence(justification: str, refs: list[str]) -> str:
    if not refs or "Corpus evidence:" in justification:
        return justification
    compact = "; ".join(refs[:2])
    return f"{justification} Corpus evidence: {compact}."

# Support Triage Agent

Terminal-based Python agent for the Multi-Domain Support Triage Challenge.

## Run

From the repository root:

```bash
python code/main.py
```

This reads:

```text
support_tickets/support_tickets.csv
```

and writes:

```text
support_tickets/output.csv
```

Optional paths:

```bash
python code/main.py --input support_tickets/support_tickets.csv --output support_tickets/output.csv
```

## Design

The script is deterministic and uses only the local `data/` support corpus. It has three layers:

1. Safety and routing playbooks for high-risk cases such as account access, refunds, fraud, security vulnerabilities, prompt-injection attempts, and unsupported hiring decisions.
2. Corpus-grounded domain playbooks for common HackerRank, Claude, and Visa support issues.
3. A lexical fallback retriever over local markdown documents for lower-confidence cases.

It does not make live web calls and does not require API keys or third-party packages.

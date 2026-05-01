# Support Triage Agent

Terminal-based Python agent for the Multi-Domain Support Triage Challenge.

## Run

Install dependencies:

```bash
python -m pip install -r code/requirements.txt
```

The requirements file intentionally contains no third-party packages; the agent runs on the Python standard library only.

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

## Architecture Decision

This submission uses a deterministic local RAG-style architecture rather than a remote LLM or live web search. The reason is simple: the task rewards grounded, reproducible answers from the shipped corpus, and many tickets are high-risk enough that guessing is worse than escalating.

The code is split by responsibility:

- `main.py`: terminal CLI only. Parses paths, constructs the agent, and prints run stats.
- `io_utils.py`: CSV input/output and required schema writing.
- `agent.py`: orchestration layer. It coordinates routing, retrieval fallback, validation, and final structured output.
- `routing.py`: deterministic reasoning and safety policy. It classifies request type and handles high-risk playbooks such as refunds, fraud, account access, hiring decisions, security reports, prompt-injection attempts, and unsupported cases.
- `retriever.py`: local lexical RAG layer over `data/`. It loads markdown docs, infers product area from corpus paths, builds IDF weights, and retrieves the most relevant local document.
- `models.py`: shared structured output and document dataclasses.
- `text_utils.py`: normalization and tokenization.

The routing policy runs before retrieval because some tickets should not be answered even if a related article exists. Examples include account restoration, refunds, identity theft, site-wide outages, and attempts to reveal internal decision logic. If no explicit playbook matches, the agent falls back to corpus retrieval and either replies with the closest grounded article or escalates when the request looks like a bug or lacks reliable evidence.

No network calls, API keys, vector database, or third-party packages are required.

## Rubric Alignment

### Use of the provided corpus

All answers are grounded in local files under `data/`. The retriever loads only markdown from `data/`, and rule-based playbooks attach `Corpus evidence:` references in the output justification. The agent never calls the HackerRank, Claude, Visa, OpenAI, Anthropic, or any other live service for ground-truth answers.

### Escalation logic

High-risk cases are handled explicitly in `routing.py` before retrieval. The policy escalates or refuses unsupported requests involving account restoration, payment/refund decisions, identity theft, merchant disputes, broad outages, security questionnaires, hiring-result changes, assessment rescheduling, prompt-injection attempts, and vague cross-domain bugs. This prevents the retriever from turning a related article into an unsafe answer.

### Determinism and reproducibility

The run is deterministic: no stochastic model calls, no network calls, no vector database, and no unpinned package behavior. `config.py` seeds Python's random module from `SUPPORT_AGENT_SEED`, defaulting to `0`, so future changes that introduce sampling remain reproducible. The generated CSV can be recreated with:

```bash
SUPPORT_AGENT_SEED=0 python code/main.py
```

On Windows PowerShell:

```powershell
$env:SUPPORT_AGENT_SEED="0"; python code\main.py
```

### Engineering hygiene

The code is organized into small modules with one main responsibility each. There are no hardcoded API keys or embedded secrets. The current implementation does not need secrets at all; if future providers are added, they should be read from environment variables only. `config.py` keeps the agent offline by default through `SUPPORT_AGENT_OFFLINE_ONLY=1`.

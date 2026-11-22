# ProductSense

Turn feedback into evidence-linked opportunities and editable PRDs, with scope approval and version history.

Product decisions need a visible connection between a reported problem, the proposed scope and the requirements that follow. ProductSense carries feedback identifiers through grouping and prioritization, pauses for human approval, then creates a PRD that can be reviewed, revised and exported.

Before approval, a selected-opportunity ledger exposes the supporting evidence. Requirement and acceptance links, review flags and version comparisons help reviewers inspect the resulting document. The saved offline demo provides a credential-free way to explore the workflow.

[Run the offline demo](#run-locally) · [Workflow and architecture](#architecture-and-methodology) · [Technical report](docs/TECHNICAL_REPORT.md) · [Verification](docs/VERIFICATION.md)

## Contents

[Problem and scope](#problem-and-scope) · [Implemented workflow](#implemented-workflow) · [Architecture and methodology](#architecture-and-methodology) · [Run locally](#run-locally) · [Evidence and limitations](#evidence-and-limitations) · [Attribution](#attribution) · [From a feedback sample to an approved requirement](#from-a-feedback-sample-to-an-approved-requirement)

## Problem and scope


Feedback analysis often loses the connection between source reports and proposed requirements. This application retains feedback IDs through grouping, prioritization, and drafting. Its scores help navigate the supplied sample; they do not estimate market demand, revenue, or implementation effort.


The reviewed application is distributed in [ProductSense-reviewed-app-source.zip](ProductSense-reviewed-app-source.zip). Extract it before running commands. The archive contains the application, dependency lockfile, sample feedback, MIT license, and third-party notices. No verified public deployment is available.


## Implemented workflow


- Load the saved historical Excalidraw example or upload CSV feedback.
- Group evidence locally in demo mode or through optional Gemini generation.
- Compare opportunities, edit context, and approve scope before drafting.
- Review and edit a PRD, approve scoped revisions, inspect versions, and export documents.
- Keep application records and LangGraph checkpoints in local SQLite databases.


Saved templates are examples, not newly generated AI outputs. Historical issues do not demonstrate current missing features. The code validates evidence IDs, but generated requirements still need human review.


## Current application update — 10 November 2026

The current reviewed source archive adds a selected-opportunity evidence ledger visible before approval; opening it does not approve or mutate scope. Requirements can be inspected with evidence and acceptance-criteria links, review flags, and version comparison. Research/dataset inspection is optional local mode only; public demo mode blocks those routes. Automated structural checks support human review but cannot prove that a cited source semantically supports a claim.

The archive excludes raw research cases and issue text, private runtime databases and ledgers, author drafts, and credentials. The saved offline demo remains available without Gemini. ProductSense is a local application; no ProductSense public deployment is claimed. See `docs/VERIFICATION.md` for this update’s checks and limits.

## Architecture and methodology


FastAPI serves a browser interface written in JavaScript/CSS. `app/workflow.py` implements a checkpointed LangGraph workflow with an approval interrupt; `app/changes.py` handles scoped revisions. `app/store.py` persists sessions and versions. `app/provider.py` bounds optional Gemini calls. Lexical grouping and prioritization provide the credential-free path. Visitor cookies restrict workspace access; export important work and retain your browser cookies.


## Run locally


Use Python 3.11 or 3.12. Clone, extract, and open PowerShell in the extracted folder:


```powershell
git clone https://github.com/adityahaa/productsense.git
cd productsense
Expand-Archive ProductSense-reviewed-app-source.zip -DestinationPath application
cd application
py -3.11 launch.py setup
py -3.11 launch.py check
py -3.11 launch.py start
```


Open http://127.0.0.1:8001. The saved demo requires no API key. Optional Gemini settings are documented in the archive's `.env.example`; copy it privately to `.env`. Do not submit confidential or customer-identifying feedback. Provider availability and quota are external prerequisites.


## Evidence and limitations


The archived-demo API smoke test passed without provider calls: evidence grouping, approval, PRD generation, history, and Markdown/Word exports. See the [technical report](docs/TECHNICAL_REPORT.md) and [verification log](docs/VERIFICATION.md). The sample is a small, attributed set of paraphrased public reports, not a representative evaluation dataset. No controlled comparison, measured PRD-quality score, publication, or business impact is claimed. PostgreSQL integration and cloud deployment are not established by this source release. The launcher's `review` command references an author-evaluation module absent from the public archive; use `start` for the public application.

## Attribution

Maintained in Aditya Hambire's repository. Preserve the archive's MIT `LICENSE`, `NOTICE.md`, and feedback source URLs. Third-party reports and dependencies retain their authors' rights. Git history remains the record of repository contributions.

## From a feedback sample to an approved requirement

The central task is preserving the reasoning between a reported problem and a proposed change. A feedback row enters with an identifier and text. Grouping associates those identifiers with an opportunity, prioritization makes the sample support visible, and the approval step gives the reviewer a chance to correct scope before a document is written. The resulting PRD remains editable and exportable throughout review.

```mermaid
flowchart LR
  A[CSV or saved feedback] --> B[Group evidence]
  B --> C[Prioritize opportunities]
  C --> D[Human scope approval]
  D --> E[Draft PRD]
  E --> F[Review and bounded revision]
  F --> G[Version history and exports]
  H[(SQLite sessions and checkpoints)] --- C
  H --- F
```

### Evidence and prioritization mechanics

`app/workflow.py::local_groups` uses supplied topics when present and otherwise checks keywords for export, text editing, sharing, and reliability. `app/analysis.py::prioritize_groups` computes `round(70 × sample_share + 30 × goal_keyword_overlap)`. The first term counts supporting rows within the uploaded sample. The second compares goal keywords with the supporting text. The score therefore changes with sample composition and the wording of the stated goal.

`duplicates` identifies candidates through normalized string similarity or word-set overlap. It leaves every row available for review. Opportunity details retain source URLs, excerpts, dates and status where supplied, and expose conflicts and clarification questions. The model-generated path additionally checks that groups account for the original evidence IDs exactly once.

### Approval, recovery and outputs

The LangGraph checkpoint records progress at workflow boundaries. An approval interrupt holds execution until the user selects an existing opportunity. The main graph runs analysis, prioritization, approval, writing, review and completion, with a bounded automatic revision branch for Gemini mode. Separate scoped revision routes support later changes. Session storage records document versions alongside events, so exported text can be related to its saved origin.

The credential-free smoke test exercises this path through the actual distributed ZIP and verifies evidence coverage, approval gating, saved history and both export formats. That is the demonstrated outcome of the public application path. PRD usefulness still depends on current source evidence and reviewer judgment.

### Source map

```text
ProductSense-reviewed-app-source.zip
  app/main.py          HTTP routes, request limits and exports
  app/workflow.py      LangGraph stages and approval interrupt
  app/analysis.py      similarity, support and scope aids
  app/store.py         SQLite sessions, events and versions
  app/changes.py       scoped revision approval and editing
  app/provider.py      optional Gemini requests
  static/              browser client
  data/                attributed samples and saved examples
tests/test_public_demo.py  repository-level archive smoke test
```

Further work can evaluate evidence-to-requirement support with a labeled review set, compare local and Gemini grouping on the same sample, and exercise interrupted-session recovery through the browser.

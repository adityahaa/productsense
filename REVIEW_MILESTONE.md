# Local review milestone · 28 November 2026

## Using the update

On Opportunities, expand **Compare PM estimates and related reports**. Enter estimates for the same 90-day window to compare RICE scores. Empty estimates show as unknown. Scope categories and rationales are recorded separately from the original sample-based ranking. An analysis edit requires fresh estimates. Related-report suggestions do not change group membership.

On Traceability, expand **Inspect source fit**, then **Compare clauses across citations**. The checker evaluates the saved requirement against each cited report. It abstains for missing evidence, excessive input, close scores and some unresolved conjunctions or conditions. Opposed source predictions are surfaced. A mixed set of supported and insufficient clauses yields a partial-support suggestion. The score-gap rule is uncalibrated. The result remains advisory.

Use **Save review** to record a disposition, rationale and proposed correction. SQLite retains the claim, cited IDs, PRD version, analysis revision and decision history. Competing or stale writes are rejected. Apply any accepted wording change in the editor. Version comparison identifies explicitly linked acceptance criteria to revisit, including criterion-only text changes. Feedback Explorer can reopen workspaces owned by the same browser.

## Measurements

All new tooling and aggregate results live in benchmarks/review_v2. Corpus embeddings are cached by content and model revision outside the repository. The original studies, final products and earlier measurements were preserved.

- Grouping compared complete and average linkage, lexical and relative-neighbour scoring, thresholds and a second BGE-small encoder. Selection used Garmin. On the previously examined Huawei product the selected MiniLM setting raised feature-request pair recall from .180 to .200 and lowered precision from .429 to .417. For problem reports recall rose from .143 to .171 at precision .500. BGE failed the development selection criteria, including a second higher-threshold sweep. Production retains the original automatic partitions and surfaces additional links from the selected MiniLM configuration as PM suggestions. The supplied integer labels represent same-table themes. They cannot establish duplicate customers or semantically identical requests.
- The supplied RE workbook yielded 124 deduplicated, explicitly listed conflict pairs. MobileBERT predicted contradiction on 73, DistilBERT on 67. The guarded clause pipeline with MobileBERT flagged 44, abstained on 58 and suggested support on two. This positive-only transfer set cannot estimate contradiction precision. Requirements conflicts can also require contextual reasoning beyond sentence contradiction.
- Of 32 constructed compound requirements with an unsupported duration added to a workbook requirement, MobileBERT's guarded review returned partial support on 13, abstention on 15 and contradiction on four. On 18 curated source links and 18 alternatives, the model suggested support on 14 and four respectively. An alternative source can genuinely support a need. Independent semantic labels remain pending.
- Two compact four-bit CPU generators produced four drafts on synthetic invoice and offline-draft briefs. SmolLM2-360M completed in about 11 seconds per brief. Qwen2.5-0.5B took 24–33 seconds. None supplied the requested bracketed evidence IDs or exact AC-to-requirement link format. SmolLM used all requested level-two headings; Qwen used different heading levels. Neither was enabled as a production writer. The first CLI capture suppressed both model text and diagnostics; those empty captures are retained apart from the corrected runs. Timing includes loading each model.
- Desktop Chrome and a 390-pixel mobile viewport covered the uploaded CSV flow, approval with corrections, editing/saving, local inference, clause checks, saving a review, and Word and Markdown downloads. The private model and screenshot cache is outside the source distribution.

## Historical test investigation and next work

The reference frontend test explicitly expects the local research dataset route to have no frontend caller. The local research panel now calls that route. Its expectation is obsolete. The reference launcher failure came from testing a different checkout without its own environment. In the installed app, launch.py check succeeded and start --port 80 rejected the unsupported port. The historical tests and records remain intact.

Two private, separately shuffled, blank 36-item packets and reviewer instructions are available. No reviewers were contacted or scored. Next, collect independent judgements and evaluate partial support and incorrect citations against adjudicated labels. Automatic grouping recall, compound-sentence handling, independently tested semantic dependencies, and offline PRD generation remain open. No additional evaluation corpus was needed.

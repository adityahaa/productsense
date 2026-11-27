# Local intelligence milestone

## Use it on this laptop

Open the Windows launcher, upload a CSV, approve an opportunity, then open Traceability and expand **Inspect source fit**. For a cited report, **Find reports related to** retrieves up to three other records. A ranker compares text pairs within a shortlist of five. This search leaves opportunity membership unchanged. **Draft a proposal from** uses the source you select to produce one proposed requirement and acceptance criterion. The application assigns the source ID after validating the generated JSON. Read the excerpt and check scope before applying any wording in the editor. Existing manual edits are preserved.

For an explicit dependency, end a numbered requirement with the field `; Depends on: R1, R2`. After a saved change, version comparison follows declared links transitively and lists linked acceptance criteria to revisit. **Find related requirements** also ranks up to two other requirements using the installed sentence encoder. These suggestions do not propagate through the dependency graph. A textual restatement in clause review still needs product and historical context.

## Why grouping recall remains low

Analysis used cached Garmin development batches, the existing theme labels, and the prior .55 automatic merge rule. Of 35 same-theme feature-request pairs, 30 fell below the pairwise threshold. None of the other five was lost by complete linkage. Of 88 same-theme problem-report pairs, 69 fell below threshold and seven more were separated by linkage. Changing clustering alone cannot recover the majority. Earlier threshold experiments also measured a precision cost. Theme labels are broader than identical requests, and share neither an independently reviewed paraphrase judgement nor an identity for each customer.

The new shortlist diagnostic excludes queries with no same-theme peer in the batch. Counts below are queries with at least one such peer in the top three. They measure search success, not automatic merge accuracy.

| Garmin queries | MiniLM | MiniLM + wording | Hybrid shortlist + MS MARCO cross-encoder |
| --- | ---: | ---: | ---: |
| Feature requests (35) | 20 | 21 | 21 |
| Problem reports (63) | 44 | 45 | 49 |

The development pass took about 11 seconds on this laptop. The ranker was trained for query/passage relevance. Its cross-product generalization for feedback similarity is unmeasured. Prior MiniLM/BGE and linkage comparisons remain in benchmarks/review_v2. The ranker is an optional reviewer action.

## Conflict and partial-support errors

The existing 124 workbook pairs are all listed conflicts. MobileBERT missed 51 (47 neutral, four entailment). The quantized DeBERTa-xsmall NLI alternative found 82 conflicts and returned neutral on 40 and entailment on two. It labeled all 32 identical-statement controls entailment, but called four of 32 artificial unrelated-duration controls contradictions. These constructed controls do not supply a real-world false-positive rate. Several workbook relations concern incompatible frequencies or input/output dependencies, which can require reasoning beyond direct sentence negation. Three of nine frequency conflicts were detected by the original MobileBERT. In contrast it detected four of four examples labeled Negation. The authors' conflict labels describe a different task from evidential support, and no ambiguous label was silently changed.

Of the original 58 clause-level abstentions, 48 encountered unresolved coordination, nine encountered close scores or invalid model input, and two triggered shared-condition scope handling. Reasons can overlap within a case. We kept the abstention policy for unparsed conditions. A narrow exception preserves a complete, literally restated source before checking a separate independently worded clause. On the same 32 constructed unsupported additions, partial identifications rose from 13 to 21, abstentions fell from 15 to seven, and four erroneous contradiction judgements persisted. This is a post-hoc development repair. Neither model choice nor fine-tuning was promoted from a positive-only transfer test. Independent review packets and final products remain untouched.

## Local generation and change impact

Each compact GGUF generator received four single-source tasks drawn from the earlier invoice and local-draft briefs. The engine enforced a JSON schema for two bounded strings. The application assigned the caller-selected source. The initial capture incorrectly treated the runtime's trailing end marker as JSON; the corrected parser accepts that exact trailer. All eight corrected samples returned the expected structure and source binding. Output inspection exposed two one-word SmolLM acceptance answers and a Qwen automatic-upload proposal that violated explicit scope. The app now rejects short criteria and a narrow class of explicitly prohibited automatic actions. Other scope violations, unsupported details and vague outcomes can still pass. The scoped writer remains opt-in. It does not generate a validated whole PRD.

The dependency regression covers a direct link, a transitive link, a cycle, an unrelated mention, and the downstream criterion. In a separate four-scenario constructed diagnostic the encoder ranked the intended implicit dependency first twice and second twice against one topical distractor. Ranking both alternatives is weak evidence of utility. There are no measured real-world change-impact precision or PM time savings.

## Data and reproduction

The authors describe SEOSS 33 as linked issues and version-control history across open-source projects. Those trace links could support future historical retrieval work, but they do not label whether a proposed PM edit requires another requirement to change. PURE provides 79 public requirements documents that can be further annotated. Neither supplies the missing independent feedback-claim labels, so no extra corpus was downloaded. [SEOSS authors' paper](https://doi.org/10.1016/j.dib.2019.104005) · [PURE dataset](https://zenodo.org/records/7118517)

Run from the local project root. The previous milestone's private QA directory contains the existing caches. The new model downloader pins public revisions and checks both ONNX weight digests.

- Run `python benchmarks/intelligence/models.py ../productsense-v2-qa/quality-models` for research models.
- Run `.venv/Scripts/python.exe benchmarks/intelligence/diagnose.py ../productsense-v2-qa` for grouping and model diagnostics. Existing result files act as checkpoints.
- Run `.venv/Scripts/python.exe benchmarks/intelligence/controls.py ../productsense-v2-qa` for the constructed controls.
- Run `.venv/Scripts/python.exe benchmarks/intelligence/bound_trial.py ../productsense-v2-qa/candidates` to create a separate reproduction output. Earlier CLI/model installation is documented by the pinned fetch script under benchmarks/review_v2.
- On another installation set PRODUCTSENSE_LOCAL_WRITER_DIR to the trusted local folder containing qwen.gguf and cpu/llama-completion.exe. Set PRODUCTSENSE_LOCAL_RERANKER_DIR to the rerank subdirectory from the model downloader, then restart. Both are already configured in the upgraded local checkout. Model files and local settings are excluded from the ZIP.

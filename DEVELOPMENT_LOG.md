# Development checkpoint · 27 November 2026

## Starting point

The executable branch began at Git revision 5a7752c. The original app, private databases and frozen research remain in their original locations. The clean reviewed application checkout is the working implementation for this milestone.

The baseline app passed 20 Python tests and three frontend suites when tests were scoped to tests/. Repository-wide discovery had also collected stale extracted tests under runtime/. pytest.ini now limits discovery to the intended tests directory. Chrome visited all five screens on desktop and mobile, approved the saved sample and recovered the same workspace after a simulated 503. Screenshots are in the adjacent work/productsense-v2-qa/baseline folder in the development workspace.

## Implementation and verification

- Replaced fixed custom-upload topic buckets with local clustering, retaining demo topic assignments and the existing approval interrupt. Removed the unused older prioritization method. Made the generic template usable for an upload unrelated to diagrams.
- Added source-fit inspection, literal quotation offsets and optional CPU inference. Model configuration is lazy. Public-demo mode excludes the NLI endpoint. The local reviewer can inspect alternatives before making a manual PRD edit.
- Installed the core lockfile in a fresh Windows virtual environment, installed the optional inference packages under the same constraints and verified the dependency graph with pip check. Both deployed model folders reside in the ignored models-local directory. Models, raw issue text, private annotation packets and credentials are outside the release archive.
- Compared two pretrained verification models and a wording comparator on the same 18 constructed examples. Measured clustering on 400 review records and ran a separate 18-query development retrieval check. Reproduce the measurements using EVALUATION.md. No live Gemini calls were made.
- The new Chrome journey imported a synthetic finance CSV, grouped both invoice reports together, kept the password request separate, approved a correction, edited and saved a deliberately misplaced citation, inspected an alternative source and obtained a real local contradiction prediction. Markdown and Word downloads succeeded. All five screens fit the 390-pixel viewport. Browser logs recorded zero page errors. Desktop width was 1440 pixels. See tests/browser/local_intelligence.cjs.
- The separate historical reference suite reported 217 passed, two failed and one skipped. Its old frontend audit expects a previously unused route to be reported unused. Its launcher test expects a virtual environment inside that separate extraction. The PDF build test skipped because pdflatex was unavailable. These failures remain recorded in the reference suite.

## Resume here

The next milestone is claim-level review. Start with the private blank development packet under work/productsense-v2-qa/development-annotation.csv and the frozen development source references. Retain each reviewer's original response and adjudicate disagreements. Implement saved, version-bound dispositions and explicit partial-support handling. Evaluate against annotated claims before changing thresholds. Do not rerun these benchmarks just to obtain different numbers. Product prioritization scenarios, dependency impact and PM effort instrumentation follow this milestone.

The final packaged CSV was exercised in Chrome 158.0.8127.88 on the new environment. All five desktop/mobile screens loaded, Markdown and Word downloaded, and browser.json recorded the actual contradiction suggestion and zero cloud calls. A further regression check covers Unicode lowercase expansion in source offsets. The historical checksum verifier matched 717 records with zero problems. A Windows pyreadline3 console-cleanup warning appeared after one single-test process had finished; its test assertion passed.
Release verification passed all 27 active Python tests, including the archived approval/export smoke test, and all three frontend suites. The rebuilt allowlist ZIP verified 82 entries. The original study_v2 checksum check matched 717 records.

28 November: see REVIEW_MILESTONE.md for version-bound reviews, clause evaluation, prioritization, local generation trials, historical test diagnoses and the next work.

[Local intelligence update: report reranking, source-bound proposal writing, clause review and dependency impact](docs/INTELLIGENCE.md)

# Evidence and evaluation · 27 November 2026

## Requirement-to-source inference

All three conditions received the same 18 constructed source/claim pairs. Six related sets yield six examples per label. Macro F1 gives each label equal weight. The lexical comparator used a wording-similarity threshold and a negation cue. The ONNX models used the highest-scoring class and two CPU inference threads.

| Condition | Macro F1 | Contradictions found | Incorrect contradiction predictions | Median pair time |
| --- | ---: | ---: | ---: | ---: |
| Wording comparator | 0.388 | 2/6 | 2 | 0.04 ms |
| Quantized MobileBERT | 0.767 | 6/6 | 3 | 16.46 ms |
| Quantized DistilBERT | 0.716 | 5/6 | 3 | 13.87 ms |

MobileBERT had the best macro F1 in this development diagnostic and uses a 27 MB weight file. That justifies exposing it as an optional second opinion. The case count and label provenance cannot support an estimate of real-world semantic accuracy. The partial-support label remains a human judgement. Timings are single-run CPU observations after model initialization on a Core i5-1240P laptop with 7.7 GiB RAM. Predictions, setup times, per-class scores and confusion matrices are in benchmarks/decision_v2/pilot_results.json.

## Feedback grouping

Each row below covers 100 English reviews from one product and one task. We deduplicated normalized text within each table, sorted by a content hash, and compared all pairs inside consecutive batches of at most 30, matching the application's upload size. The denominator is 1,350 pairs per row. A positive pair shares the dataset's cluster label. These pairs reuse reviews and cannot be treated as independent trials. The original comparator reproduces the upload keyword buckets in commit 5a7752c. The MiniLM condition uses the installed encoder with the application's wording fallback.

| Product and task | Original pair F1 | Wording pair F1 | MiniLM pair F1 | MiniLM precision | MiniLM recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| Garmin feature requests | .058 | .056 | .189 | .278 | .143 |
| Garmin problem reports | .134 | .000 | .190 | .316 | .136 |
| Huawei feature requests | .078 | .077 | .254 | .429 | .180 |
| Huawei problem reports | .103 | .000 | .222 | .500 | .143 |

Garmin was the development product. The same threshold and batching rules were applied to Huawei. The encoder improved pair F1 in all four tables, but missed most same-topic pairs. The wording fallback produced especially few merges. PMs should inspect adjacent opportunities for missed themes. This measures topic clustering, not unique-customer counts or duplicate-request accuracy.

## Retrieval and review

The candidate pool comprised 11 issue excerpts from six existing development cases. Each of 18 curator-authored need descriptions was used as a query. The referenced source ranked first for 15 queries with the app's sentence-level wording search and 17 with experimental document-level embedding retrieval. Mean reciprocal rank was .917 and .963 respectively. The methods also differ in retrieval unit. Finding the curator's source cannot establish support for the entire claim. The encoder retrieval result is a benchmark; the app's source-fit panel runs wording search.

A local 36-item review packet pairs each need with its referenced source and a plausible alternative, in shuffled order. A reviewer records fully supported, partially supported, contradicted or insufficient evidence, the supporting text, unsupported clause, provenance and rationale. Reviewers should work independently and retain both original ratings before adjudication. There are no independent ratings, productivity measurements or held-out semantic scores from this milestone.

## Reproduction

Run the commands from the project root in a separate Python 3.11 benchmark environment with requirements-nli.txt, scikit-learn==1.7.2 and openpyxl installed. BENCH below stands for benchmarks/decision_v2. Model revisions and hashes are pinned in fetch_models.py and the runtime modules.

- Run python BENCH/fetch_models.py models-local --models mobilebert distilbert minilm.
- Run python BENCH/evaluate.py models-local for the constructed diagnostic.
- Run python BENCH/evaluate_groups.py "PATH/TO/Bilingual App Reviews Mining.zip" models-local --product "Huawei Health". Use "Garmin Connect" for development.
- Run python BENCH/retrieve_dev.py "PATH/TO/study_v3/dataset" models-local for the retrieval comparison. Add --new-private-packet followed by a new private CSV path to create a blank review packet.
- Run python BENCH/audit_data.py "PATH/TO/DOWNLOADS" audit.json for a read-only input inventory.

No Gemini calls, model training, human quality ratings or PM time-savings measurements were used in these results.

## Related systems

Productboard documents evidence-backed opportunity findings. Dovetail provides customer-knowledge exploration. ReqLens addresses evidence-grounded document-to-requirements generation, while TraceLLM evaluates trace-link recovery across several artifact datasets. These systems address overlapping tasks. This milestone assessed local grouping, source lookup and the risk of incorrect support suggestions. No comparative product trial or novelty claim follows from those measurements. The identity of the intended RITA system remains unresolved. [Productboard](https://support.productboard.com/hc/en-us/articles/52646631989267-Spark-Findings-and-opportunities) · [Dovetail](https://dovetail.com/blog/introducing-explore-a-new-way-to-dive-into-customer-knowledge/) · [ReqLens](https://aclanthology.org/2026.aacl-demo.10/) · [TraceLLM](https://doi.org/10.1007/s00766-026-00460-1)

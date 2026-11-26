# Local architecture

FastAPI serves five browser screens from static/. SQLite stores workspaces and PRD versions. LangGraph persists its workflow checkpoints separately. Approval still precedes drafting. The app can generate a draft from a local template. Its optional Gemini path has a separate provider configuration.

## Local inference

For uploaded reports, app/workflow.py uses the installed MiniLM encoder when available. It mean-pools masked token embeddings, normalizes each vector, and uses complete-link clustering. Every pair in a suggested cluster must have cosine similarity of at least 0.55. Groups retain their source IDs. With no encoder or an overlength batch, normalized English terms and IDF-weighted similarity provide a fallback. The method appears in the opportunity rationale. The saved demonstration retains its curated topics.

On the Traceability screen, expanding **Inspect source fit** reads the current saved requirement from its owner's workspace. A wording-based search ranks supplied sentences, returns character offsets and proposes an alternative citation when it outranks every cited source. Negation cues and unmatched quantity-unit pairs flag questions for review. Quotation matching uses the reference archive's span validator and distinguishes exact, whitespace-normalized, Markdown-normalized and missing quotations.

**Check with local model** compares one cited source with the saved requirement. It uses the pinned MobileBERT ONNX weights on CPU, checks file hashes and returns an advisory three-way inference. Overlength inputs yield no verdict. It loads on demand, allows one inference at a time and does not store customer text in a model cache. The optional route is absent from the public-demo application. Expanding a row, searching sources and running inference leave the saved PRD unchanged.

Runtime and model files are local. Installation downloads dependencies and weights. Reusing installed models requires no internet. The word “local” describes those explicit processing paths. Selecting cloud generation separately sends the configured public data to the provider.

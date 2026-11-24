# Research Claim Finder QA checklist

**NOT APPROVED.** See [current measured results and release findings](RISK-REVIEW.md), [unit test coverage](qa/coverage.json), and [regression and scale metrics](qa/results.json). The independent accuracy gate failed and human review remains open.

## A–D checklist

| Area | Check | Status | Evidence, finding or fix |
|---|---|---|---|
| A1 | Zero-byte and blank file | PASS | test_file_errors, test_metadata, test_normalization, test_duplicates_and_rollback. limit + 1 bounded read. |
| A1 | Missing file and invalid path | PASS | test_file_errors, test_metadata, test_normalization, test_duplicates_and_rollback. limit + 1 bounded read. |
| A1 | Unsupported extension | PASS | test_file_errors, test_metadata, test_normalization, test_duplicates_and_rollback. limit + 1 bounded read. |
| A1 | BOM, UTF-8 and invalid/mixed encoding | PASS | test_file_errors, test_metadata, test_normalization, test_duplicates_and_rollback. limit + 1 bounded read. |
| A1 | Very large and tiny files | PASS | test_file_errors, test_metadata, test_normalization, test_duplicates_and_rollback. limit + 1 bounded read. |
| A1 | Unicode, emoji and RTL | PASS | test_file_errors, test_metadata, test_normalization, test_duplicates_and_rollback. limit + 1 bounded read. |
| A1 | Duplicate and conflicting records | PASS | test_file_errors, test_metadata, test_normalization, test_duplicates_and_rollback. limit + 1 bounded read. |
| A1 | Missing or invalid source/date/title | PASS | test_file_errors, test_metadata, test_normalization, test_duplicates_and_rollback. limit + 1 bounded read. |
| A1 | PDF/DOCX corruption or passwords | NOT APPLICABLE | Curated JSON abstract observations only. Page layout extraction is outside the input contract. |
| A1 | Scanned PDF/OCR | NOT APPLICABLE | Curated JSON abstract observations only. Page layout extraction is outside the input contract. |
| A1 | Layout headers, footers, tables, page numbers | NOT APPLICABLE | Curated JSON abstract observations only. Page layout extraction is outside the input contract. |
| A1 | Page metadata | NOT APPLICABLE | Curated JSON abstract observations only. Page layout extraction is outside the input contract. |
| A2 | Numbers, units and negation | PASS | test_bounds, test_strict_bound, test_negative_queries, test_normalization. Internal quote text preserved. |
| A2 | Whitespace and newlines | PASS | test_bounds, test_strict_bound, test_negative_queries, test_normalization. Internal quote text preserved. |
| A2 | Unicode NFC and idempotence | PASS | test_bounds, test_strict_bound, test_negative_queries, test_normalization. Internal quote text preserved. |
| A2 | Removing markup, markdown or hyphenated line breaks | NOT APPLICABLE | Quote text is carried through; no markup-stripping contract. |
| A3 | Size zero/negative/oversized and overlap | NOT APPLICABLE | Each supplied quoted observation is an atomic passage; there is no splitter, overlap or encoder. |
| A3 | Sentence, word, code or table split | NOT APPLICABLE | Each supplied quoted observation is an atomic passage; there is no splitter, overlap or encoder. |
| A3 | Off-by-one, loss, reconstruction, overlap duplicates | NOT APPLICABLE | Each supplied quoted observation is an atomic passage; there is no splitter, overlap or encoder. |
| A3 | Token/character limits and encoder truncation | NOT APPLICABLE | Each supplied quoted observation is an atomic passage; there is no splitter, overlap or encoder. |
| A3 | Blank passage and source mapping | PASS | validate; test_metadata, test_evidence. |
| A4 | Empty/long/special/non-English embeddings | NOT APPLICABLE | SQLite FTS5 lexical retrieval; no embedding model. |
| A4 | Vector dimensions, NaN/Inf, dtype and zero norm | NOT APPLICABLE | SQLite FTS5 lexical retrieval; no embedding model. |
| A4 | Determinism, batch consistency | NOT APPLICABLE | SQLite FTS5 lexical retrieval; no embedding model. |
| A4 | Query/document model and prefixes | NOT APPLICABLE | SQLite FTS5 lexical retrieval; no embedding model. |
| A4 | Embedding service failures, timeouts, rate limits and partial batches | NOT APPLICABLE | SQLite FTS5 lexical retrieval; no embedding model. |
| A5 | Duplicate, update, delete and reindex | PASS | test_duplicates_and_rollback, test_persistence_updates, test_real_cli, test_input_change_during_build. |
| A5 | Persistent restart | PASS | test_duplicates_and_rollback, test_persistence_updates, test_real_cli, test_input_change_during_build. |
| A5 | Empty index | PASS | test_duplicates_and_rollback, test_persistence_updates, test_real_cli, test_input_change_during_build. |
| A5 | Source/index freshness | PASS | test_duplicates_and_rollback, test_persistence_updates, test_real_cli, test_input_change_during_build. |
| A5 | Independent index-record tampering | PASS | test_risk.py covers eight fail-closed modifications. See RISK-REVIEW.md.
| A5 | Dense dimension mismatch | NOT APPLICABLE | Inverted lexical index with BM25. |
| A5 | Cosine/L2 normalization | NOT APPLICABLE | Inverted lexical index with BM25. |
| A5 | Approximate-vs-exact recall | NOT APPLICABLE | Inverted lexical index with BM25. |
| A6 | Zero/negative/oversized k | PASS | test_validation, test_order, test_evidence, test_session_and_ties; lexical ordering by BM25 then persistent ID. |
| A6 | Empty, whitespace and long queries | PASS | test_validation, test_order, test_evidence, test_session_and_ties; lexical ordering by BM25 then persistent ID. |
| A6 | Score ordering and deterministic ties | PASS | test_validation, test_order, test_evidence, test_session_and_ties; lexical ordering by BM25 then persistent ID. |
| A6 | Evidence scope and threshold | PASS | test_validation, test_order, test_evidence, test_session_and_ties; lexical ordering by BM25 then persistent ID. |
| A6 | Duplicate results | PASS | test_validation, test_order, test_evidence, test_session_and_ties; lexical ordering by BM25 then persistent ID. |
| A6 | Hybrid weights and MMR | NOT APPLICABLE | Single BM25 retriever. Scope verification is a separate step. |
| A6/C | Typos and cross-language input | FAIL | One typo regression now passes. Mixed-language and paraphrase misses are listed above. Extend typo/scope normalization and verify fresh negatives. |
| A7 | Reranker length/order and score handling | NOT APPLICABLE | No learned or independent reranker. |
| A7 | Reranker truncation and comparative quality | NOT APPLICABLE | No learned or independent reranker. |
| A8 | Prompt overflow or silent truncation | NOT APPLICABLE | No LLM template or session history; deterministic explanation plus stored quote. |
| A8 | Template order, placeholders, braces | NOT APPLICABLE | No LLM template or session history; deterministic explanation plus stored quote. |
| A8 | LLM instruction/grounding | NOT APPLICABLE | No LLM template or session history; deterministic explanation plus stored quote. |
| A8 | Growing chat history | NOT APPLICABLE | No LLM template or session history; deterministic explanation plus stored quote. |
| A8 | Document/user injection and empty context | PASS | test_private_and_injection, test_negative_queries, test_persistence_updates. |
| A9 | Generation API timeout/429/500/credential/network | NOT APPLICABLE | Local rule-based generator. Real CLI serialization and abstention checked separately. |
| A9 | Retries, backoff and termination | NOT APPLICABLE | Local rule-based generator. Real CLI serialization and abstention checked separately. |
| A9 | Sampling temperature and seed | NOT APPLICABLE | Local rule-based generator. Real CLI serialization and abstention checked separately. |
| A9 | Empty/truncated/refused/wrong-language model response | NOT APPLICABLE | Local rule-based generator. Real CLI serialization and abstention checked separately. |
| A9 | Malformed model JSON and streaming | NOT APPLICABLE | Local rule-based generator. Real CLI serialization and abstention checked separately. |
| A10 | Citation format, existence and text accuracy | PASS | test_evidence, test_large_unicode_quote, test_private_and_injection, test_real_cli, evaluate.evaluate. |
| A10 | Unsupported verdict or hallucination | PASS | test_evidence, test_large_unicode_quote, test_private_and_injection, test_real_cli, evaluate.evaluate. |
| A10 | Path/secret leakage fixtures | PASS | test_evidence, test_large_unicode_quote, test_private_and_injection, test_real_cli, evaluate.evaluate. |
| A10 | Final Unicode output | PASS | test_evidence, test_large_unicode_quote, test_private_and_injection, test_real_cli, evaluate.evaluate. |
| A10 | System prompt disclosure | NOT APPLICABLE | No system prompt. |
| A11 | Path defaults and validation | PASS | main, test_real_cli, test_store_recovery, test_duplicates_and_rollback. CLI errors on stderr with nonzero exit. |
| A11 | Hardcoded secrets | PASS | main, test_real_cli, test_store_recovery, test_duplicates_and_rollback. CLI errors on stderr with nonzero exit. |
| A11 | Logging and swallowed exceptions | PASS | main, test_real_cli, test_store_recovery, test_duplicates_and_rollback. CLI errors on stderr with nonzero exit. |
| A11 | Missing env vars or RNG seed | NOT APPLICABLE | No runtime environment configuration or sampling. |
| B | Known source through ingestion/retrieval | PASS | test_evidence, test_persistence_updates, test_real_cli, test_concurrency, test_store_recovery, qa/fresh.log and qa/python313.log. |
| B | Preserved IDs and metadata | PASS | test_evidence, test_persistence_updates, test_real_cli, test_concurrency, test_store_recovery, qa/fresh.log and qa/python313.log. |
| B | Retriever-to-generator contract | PASS | test_evidence, test_persistence_updates, test_real_cli, test_concurrency, test_store_recovery, qa/fresh.log and qa/python313.log. |
| B | Generation/serialization contract | PASS | test_evidence, test_persistence_updates, test_real_cli, test_concurrency, test_store_recovery, qa/fresh.log and qa/python313.log. |
| B | Restart reload | PASS | test_evidence, test_persistence_updates, test_real_cli, test_concurrency, test_store_recovery, qa/fresh.log and qa/python313.log. |
| B | Add/delete/change/stale data | PASS | test_evidence, test_persistence_updates, test_real_cli, test_concurrency, test_store_recovery, qa/fresh.log and qa/python313.log. |
| B | Concurrent readers and writers | PASS | test_evidence, test_persistence_updates, test_real_cli, test_concurrency, test_store_recovery, qa/fresh.log and qa/python313.log. |
| B | Stage errors and recovery | PASS | test_evidence, test_persistence_updates, test_real_cli, test_concurrency, test_store_recovery, qa/fresh.log and qa/python313.log. |
| B | Incompatible index signature | PASS | test_evidence, test_persistence_updates, test_real_cli, test_concurrency, test_store_recovery, qa/fresh.log and qa/python313.log. |
| B | Fresh environment | PASS | test_evidence, test_persistence_updates, test_real_cli, test_concurrency, test_store_recovery, qa/fresh.log and qa/python313.log. |
| B | Index/query embedding identity | NOT APPLICABLE | Embedded FTS5; build and read validate the local schema/model signature. |
| B | Reranker and prompt interface | NOT APPLICABLE | Embedded FTS5; build and read validate the local schema/model signature. |
| B | LLM context budget | NOT APPLICABLE | Embedded FTS5; build and read validate the local schema/model signature. |
| B | LLM output schema | NOT APPLICABLE | Embedded FTS5; build and read validate the local schema/model signature. |
| B | Remote embedding/LLM/vector DB connection recovery | NOT APPLICABLE | Embedded FTS5; build and read validate the local schema/model signature. |
| B | Client/server library mismatch | NOT APPLICABLE | Embedded FTS5; build and read validate the local schema/model signature. |
| C | 30–50 golden Q&A with source labels | PASS | 50 labeled claims, qa/gold-cases.json, qa/results.json, qa/baseline.json; test_conflict_below_k checks opposite sources beyond displayed top-k. |
| C | Numeric comparison and strict inequalities | PASS | 50 labeled claims, qa/gold-cases.json, qa/results.json, qa/baseline.json; test_conflict_below_k checks opposite sources beyond displayed top-k. |
| C | Yes/no stance and exact quotes | PASS | 50 labeled claims, qa/gold-cases.json, qa/results.json, qa/baseline.json; test_conflict_below_k checks opposite sources beyond displayed top-k. |
| C | Factual lookup | PASS | 50 labeled claims, qa/gold-cases.json, qa/results.json, qa/baseline.json; test_conflict_below_k checks opposite sources beyond displayed top-k. |
| C | Ambiguity, contradictions and absence | PASS | 50 labeled claims, qa/gold-cases.json, qa/results.json, qa/baseline.json; test_conflict_below_k checks opposite sources beyond displayed top-k. |
| C | Adversarial claims | PASS | 50 labeled claims, qa/gold-cases.json, qa/results.json, qa/baseline.json; test_conflict_below_k checks opposite sources beyond displayed top-k. |
| C | Retrieval/generation metrics and baseline | PASS | 50 labeled claims, qa/gold-cases.json, qa/results.json, qa/baseline.json; test_conflict_below_k checks opposite sources beyond displayed top-k. |
| C | Multi-hop explanation, lists, open-ended summary | NOT APPLICABLE | Output contract is stance plus evidence for an atomic claim; conflicting sources are shown together. |
| C | Human spot-check of ten | UNVERIFIED | High. Complete HUMAN-REVIEW.md. Review the ten selected examples and record human verdicts. |
| C | Independent blind generalization | FAIL | 21/60 correct, 39 missed answerable claims. Improve paraphrase coverage without increasing false supports.
| C | Repeated queries, minimal or very long input | PASS | test_session_and_ties, test_validation, test_private_and_injection, test_order, scale-cases.json. PII checks are pattern-based, not general anonymization. |
| C | PII screening and adversarial records | PASS | test_session_and_ties, test_validation, test_private_and_injection, test_order, scale-cases.json. PII checks are pattern-based, not general anonymization. |
| C | Shuffled corpus and position bias | PASS | test_session_and_ties, test_validation, test_private_and_injection, test_order, scale-cases.json. PII checks are pattern-based, not general anonymization. |
| C | Scale >10× | PASS | test_session_and_ties, test_validation, test_private_and_injection, test_order, scale-cases.json. PII checks are pattern-based, not general anonymization. |
| C | Reproducibility | PASS | test_session_and_ties, test_validation, test_private_and_injection, test_order, scale-cases.json. PII checks are pattern-based, not general anonymization. |
| C | Colloquial phrasing and multilingual robustness | FAIL | See failed cases; add synonym and multilingual coverage, then rerun on unseen claims. |
| C | Per-stage and total p50/p95 | PASS | evaluate.run, MODEL, test_file_errors, test_metadata, test_real_cli, test_large_unicode_quote, test_session_and_ties. Local trusted operator selects file paths; CLI subprocess timeout 12 s. |
| C | Cost, tokens and CPU/RSS | PASS | evaluate.run, MODEL, test_file_errors, test_metadata, test_real_cli, test_large_unicode_quote, test_session_and_ties. Local trusted operator selects file paths; CLI subprocess timeout 12 s. |
| C | 50 concurrent users | PASS | evaluate.run, MODEL, test_file_errors, test_metadata, test_real_cli, test_large_unicode_quote, test_session_and_ties. Local trusted operator selects file paths; CLI subprocess timeout 12 s. |
| C | Trace to chunks, model and source | PASS | evaluate.run, MODEL, test_file_errors, test_metadata, test_real_cli, test_large_unicode_quote, test_session_and_ties. Local trusted operator selects file paths; CLI subprocess timeout 12 s. |
| C | Index failure or stale data | PASS | evaluate.run, MODEL, test_file_errors, test_metadata, test_real_cli, test_large_unicode_quote, test_session_and_ties. Local trusted operator selects file paths; CLI subprocess timeout 12 s. |
| C | Secrets, validation, upload boundary and path traversal | PASS | evaluate.run, MODEL, test_file_errors, test_metadata, test_real_cli, test_large_unicode_quote, test_session_and_ties. Local trusted operator selects file paths; CLI subprocess timeout 12 s. |
| C | CLI errors, sessions, large output | PASS | evaluate.run, MODEL, test_file_errors, test_metadata, test_real_cli, test_large_unicode_quote, test_session_and_ties. Local trusted operator selects file paths; CLI subprocess timeout 12 s. |
| C | GPU utilization, prompt tracing or LLM budgets | NOT APPLICABLE | Offline CPU CLI; no GPU, server or LLM. |
| C | Web UI, upload and API behavior | NOT APPLICABLE | Offline CPU CLI; no GPU, server or LLM. |
| D | All areas reviewed with evidence and actions | PASS | This table, tests/, evaluate.py, mutations.py and qa/. Unverified gates remain open. |
| D | Test code and runnable E2E evaluator | PASS | This table, tests/, evaluate.py, mutations.py and qa/. Unverified gates remain open. |
| D | Coverage and quality metrics reported | PASS | This table, tests/, evaluate.py, mutations.py and qa/. Unverified gates remain open. |
| D | Honest release gate | PASS | This table, tests/, evaluate.py, mutations.py and qa/. Unverified gates remain open. |

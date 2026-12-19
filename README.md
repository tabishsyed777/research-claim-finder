# Research Claim Finder

Check what a research abstract actually establishes. A verifier compares the claim’s model, benchmark, metric, unit and numerical boundary to a curated passage. It returns a stance, an explanation, and a link to the versioned paper.

| Claim about BERT on MultiNLI | Verdict | Reason |
|---|---|---|
| Accuracy was at least 86.7% | Supports | The observation is equal to the inclusive boundary. |
| Accuracy was above 86.7% | Contradicts | The observation does not exceed the strict boundary. |
| That accuracy holds across all settings | Qualifies when the original benchmark is named | The passage covers a specific benchmark. |

**Independent result: 21/60 correct.** The frozen checker produced zero false supports and zero false contradictions, but missed 39 answerable claims. All 18 insufficient-evidence cases abstained. The 85% accuracy gate failed. Treat this as a reproducible selective-verification experiment, with release approval pending.

[Predicted vs. true labels](RISK-REVIEW.md) · [independent cases and predictions](qa/independent/cases.json) · [tamper tests](tests/test_risk.py) · [human review worksheet](HUMAN-REVIEW.md).

A local, extractive RAG command-line application that checks whether selected paper abstracts support a narrowly stated research claim. It returns a verdict, an explanation, exact evidence text, its paper and a version-pinned arXiv link. It runs offline after download.

## Run on your Mac

Open a terminal in the extracted project directory. Use Python 3.12+ with SQLite FTS5 support.

```bash
python3 finder.py build data/papers.json --db claims.sqlite
python3 finder.py check "BERT MultiNLI accuracy was at least 86.7%" --db claims.sqlite
python3 finder.py check "BERT MultiNLI accuracy was above 86.7%" --db claims.sqlite
python3 finder.py check "BERT always achieved 86.7% accuracy on MultiNLI across all settings" --db claims.sqlite
python3 finder.py check "Transformer uses recurrence in the original design" --db claims.sqlite
```

The first three claims should return **supports**, **contradicts**, and **qualifies**, respectively. Strict “above” excludes the reported boundary value. The generalization receives the same source passage with an explanation that the benchmark limits the conclusion. The final example checks an architectural statement using annotated polarity.

## Evidence and interpretation

The included corpus contains 12 curated observations from five papers: Deep Residual Learning for Image Recognition, Attention Is All You Need, BERT, EfficientNet and Swin Transformer. Each row contains a short authentic abstract excerpt and a human-readable annotation for subject, metric, scope, value and unit. See data/papers.json for source URLs and dates. Metadata and annotations were prepared by the project author. Claims are evaluated against these observations. No PDF parsing, automatic scientific synthesis or arbitrary-paper fact-checking is implemented.

**Pipeline.** Build validates the JSON, annotational schema and numeric quotations, normalizes Unicode and atomically replaces an SQLite full-text index. Check retrieves candidates with BM25 and then checks entity, metric, benchmark, units, comparison and explicit scope. Decimal comparisons preserve strict boundaries. A small polarity grammar handles included/excluded components. Missing evidence or unsupported qualifiers lead to abstention. If matching records disagree, the answer includes opposing citations even at top-k 1. Top-k otherwise controls displayed retrieval results. An answer can cite a record outside the displayed top-k because verification examines all lexical candidates.

**Limitations.** The verifier handles declared benchmark facts and simple architecture statements with explicit scope. Synonyms, complex negation, multi-paper synthesis and multilingual claims are limited. An incorrect annotation can yield an incorrect verdict. An abstract establishes what its authors reported. It cannot independently establish scientific truth. The tool does not fetch live documents or use an external model.

## Add evidence

Copy the bundled JSON and add a unique record per observation. For numeric observations, provide an exact number visible in the source quote and a unit such as `%` or `points`. For an architectural observation use `polarity` with `present` or `absent`. Keep numbers, units, metric and experiment aligned. Use a stable URL, ISO date and a public non-sensitive excerpt. New records currently use the citation section label “Abstract”; use abstract evidence only. Rebuild after changing the corpus. Keep the index separate from the source file.

## Reproduce QA

```bash
python3 -m unittest discover -s tests -v
python3 coverage_run.py
python3 mutations.py
python3 evaluate.py
```

The frozen evaluation verifies source hashes, measures the live CLI, records every verdict and checks quality against the stored baseline. All 50 golden cases are controlled templates; 24 more vary phrasing and scope. The latter informed repairs and are now regression cases. The scale test adds 2,000 explicitly synthetic observations. Read QA.md before release and HUMAN-REVIEW.md for the ten pending human decisions.

## Shared Hindi–English glossary

Both Support Ticket Matcher and Research Claim Finder use the same small, inspectable [phrase glossary](data/glossary.json) and [translation module](rag_language.py). The CLI ships with a local copy so each project runs offline. The glossary preserves unfamiliar terms and translates explicit negation. It covers selected phrases and does not provide general Hindi translation.

## Index trust boundary

On macOS or Linux, build writes a bounded SQLite image and a SHA-256 sidecar under a local file lock. Check verifies the exact bytes before opening a private in-memory snapshot. Keep the digest under trusted local control. Rebuild after moving the corpus. The integrity test suite also checks original quoted UTF-8 bytes, including line endings. See [security and evaluation notes](RISK-REVIEW.md).

---

## Architecture & Repository Map

```mermaid
flowchart TD
    root["research-claim-finder"]
    root --> n0["qa/ (29 files): Project file"]
    root --> n1["data/ (3 files): Datasets"]
    root --> n2["tests/ (3 files): Automated tests"]
    root --> n3["coverage_run.py: Python source module"]
    root --> n4["evaluate.py: Python source module"]
    root --> n5["finder.py: Python source module"]
```

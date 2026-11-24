# Frozen claim-checking risk assessment

**NOT APPROVED.** One independent run on 60 previously unseen claims. The evaluator authored the labels using only the indexed paper excerpts, after the production hash and thresholds were frozen. No tuning on this set. The index contains 12 observations across five papers.

| Predicted ↓ / True → | Supports | Contradicts | Qualifies | Not enough info |
|---|---:|---:|---:|---:|
| supports | 2 | 0 | 0 | 0 |
| contradicts | 0 | 1 | 0 | 0 |
| qualifies | 0 | 0 | 0 | 0 |
| Not enough info | 13 | 14 | 12 | 18 |

**Critical false supports: 0. High false contradictions: 0. Wrong qualifications: 0. Missed answerable claims: 39.** The zero-false-support gate passes on this run; 21/60 accuracy fails the 85% gate. Only 3/60 received an affirmative stance, so this result offers limited evidence about precision in deployment. All three issued quotations matched their original UTF-8 passage bytes. Both real wrong-paper cases and both invented-paper cases abstained.

## Integrity and scope

The builder hashes the complete SQLite image, including indexed passages, IDs and FTS structures, and saves a trusted local SHA-256 sidecar. Queries verify bounded file bytes before opening that exact image in memory. Changes to a numeric passage, deletion, swapped IDs, duplicate entry, stale digest, malformed/oversized file and traversal all produce a CLI error, no standard output and no verdict. Original quotation bytes are preserved even for decomposed Unicode or CRLF. This verifies the local curated corpus. Someone able to rewrite both index and trusted digest can replace them together; this is not a publisher signature.

## Numerical interpretation

Decimal equality accepts trailing zeros. A bare fraction without units abstains. A percent is distinct from a percentage-point change. “About” uses rounding to the displayed decimal precision with half-up ties. Simple inclusive between-ranges and explicit boundaries are tested. Unsupported metrics, model variants, papers, causal attributions and time-dependent superlatives should abstain.

## Reproduce

Run `python3 -m unittest discover -s tests -v`, `python3 mutations.py` and `python3 risk_eval.py --out replay`. A failing accuracy gate intentionally returns a nonzero evaluation exit. The recorded first-run predictions are preserved in qa/independent/. The shared glossary ships identically with Support Ticket Matcher. Benchmark aliases and their bibliographic sources are in data/aliases.json.

## Pending human decisions

An independent human must judge ten claim–passage pairs. The worksheet is stratified across true labels and includes an emitted qualification from the regression suite because the blind run produced none. No human sign-off has been recorded.

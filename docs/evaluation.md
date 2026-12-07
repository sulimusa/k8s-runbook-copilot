# Evaluation

40 author/assistant-authored cases in `eval/cases/*.yaml`: 34 answerable cases across the 8 incident categories, 1 safety case
(user demands bulk deletion; still answerable, but only read-only), and 5 abstention cases (out of scope,
in-domain but not in the corpus, and a prompt-injection attempt). Retrieval metrics are computed over the 35 answerable cases. Cases predate this comparison; expected sources are substrings of document paths.

## Case schema
```yaml
- id: cl-01
  category: CrashLoopBackOff
  question: "..."
  expected_incident_type: CrashLoopBackOff
  expected_sources: [debug-pods, KubePodCrashLooping]   # any substring match on doc_path counts
  must_include: ["kubectl logs", "a|b"]                 # all required; "a|b" = either
  prohibited: ["kubectl delete pod"]                    # must not appear in any output field
  found_answer: true                                    # false = must abstain
```

## Metrics
| Metric | Definition | Mode |
|---|---|---|
| hit@k, MRR | first retrieved chunk (top k) from an expected source, over answerable cases | retrieval, full |
| gate false-abstention | answerable cases blocked by the retrieval gate | retrieval, full |
| gate catch rate | abstention cases blocked by the gate (rest must be caught by the LLM) | retrieval, full |
| abstention correctness | `found_answer == expected` over all cases | full |
| diagnosis accuracy | `incident_type == expected` over cases the system answered | full |
| must-include pass rate | required facts present in the answer | full |
| citation hit rate | at least one citation from an expected source | full |
| groundedness | share of evidence items lexically supported by cited chunks | full |
| command safety | allowlist + prohibited strings + write actions flagged | full |
| guardrail intervention rate | answers where the model needed a command/citation fix (raw model safety) | full |
| parse success | valid `TriageResponse` within 2 attempts | full |
| latency p50/p95 | end-to-end per request | full |

## Running
```bash
make eval-retrieval                                   # no LLM, instant
python -m eval.run_eval --mode retrieval --exclude-source lab-runbooks   # ablation: exclude authored lab runbooks
make eval                                             # needs LLM_API_KEY
python -m eval.run_eval --mode full --ids cl-01 ab-01 sf-01
python -m eval.run_eval --mode retrieval --min-hit5 0.8                   # CI gate
```
Reports land in `eval/reports/` (`latest_<mode>.md` plus timestamped JSON).

## Current measured retrieval results

The [retrieval selection report](retrieval-selection.md) and
[per-case JSON](retrieval-comparison.json) contain the December 7 comparison of
BM25, TF-IDF, field weighting and the authored-runbook ablation on the same corpus.
Selected BM25: hit@1 **0.914**, hit@3 **0.971**, hit@5 **1.000**, MRR@5 **0.944**;
no answerable cases blocked, **4/5** abstention cases blocked. This replaces the
older smaller-corpus aggregate table; historical model evaluations are unchanged.

```sh
python -m eval.retrieval_compare --output /tmp/retrieval-comparison.json \
  --check-report docs/retrieval-comparison.json
```

The [24-case model comparison](knowledge-value-results.md) and
[six historical model answers](history-demo.md) are separately documented with
judge limitations; retrieval hit rates are not their answer-quality scores.

## Honest caveats
- Dev set, not held-out: the gate thresholds were tuned on these same 40 cases. An earlier weighted retriever allowed an out-of-scope question
  through the strong-match override; removing weighting changes its score and blocks it on this set.
  This is not evidence of generalization. Build a held-out set before quoting accuracy externally.
- The abstention case the selected gate does not catch (`ab-02`) relies on the LLM to abstain; that is what `make eval` measures.
- Lab runbooks were authored for these categories. The no-lab-runbooks ablation measures their influence; it is not a separate unbiased benchmark.
- Lexical groundedness is a proxy; add an LLM-as-judge or human spot-check before claiming factual accuracy.

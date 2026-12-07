# Retrieval selection and reproducible evidence

Measured December 7, 2026. [README results](../README.md#why-we-use-bm25-retrieval)
are generated from the current 699-chunk, 134-document corpus. The complete
[JSON report](retrieval-comparison.json) includes source counts, SHA-256 hashes
of corpus/cases/ranking code, per-case top-five chunk IDs and expected-source ranks.
This supersedes the older aggregate retrieval table in `evaluation.md`.

## What we compared

- BM25 Okapi, `k1=1.4`, `b=0.75`, with title/heading/body once: selected.
- The previous BM25 implementation: title and heading twice, body once.
- TF-IDF cosine with both text variants. TF is `1+ln(count)`, IDF is
  `ln((1+N)/(1+df))+1`; document and query vectors are L2 normalized.
- Selected BM25 with `lab-runbooks` excluded: a sensitivity check for authored
  troubleshooting content, not an algorithm comparison or a public-only corpus.
  Fictional service contracts and incident summaries remain in this ablation.

All methods use the same tokenizer, questions, chunks, candidate limit of 30,
top-k of 6 and maximum three chunks per document. Expected-source labels are
consulted only after ranking. TF-IDF returns positive cosine matches; BM25 returns
matching postings. There is no model call, embedding index, parameter sweep or
new question generation. Candidate methods were inspected on this development set.

The decision prioritizes hit@5, then MRR@5. The selected BM25 variant retrieves an
expected source for 35/35 answerable questions in the top five, 34/35 in the top
three and 32/35 at rank one. Two DNS cases improve versus repeated headings:
`dn-03` moves from rank 3 to 2; `dn-05` from rank 5 to 3. No other first-hit rank
changes between those BM25 variants. The MRR difference is small (0.009), not a
statistically established general advantage.

TF-IDF with either field variant retrieves an expected source for 34/35 questions
in the top five. The JSON shows the individual miss. Its top-three rate equals
selected BM25. We retain BM25 for the chosen hit@5/MRR criteria and its existing
raw-score gate, not because lexical search universally beats semantic search.

## Metrics and gate

The 40 existing cases consist of 34 incident questions, one answerable safety
question and five abstention questions. The first 35 contribute to retrieval metrics.
A hit means any retrieved chunk's `doc_path` contains an expected-source substring.
It does not require an exact answer-bearing chunk or all relevant sources.

- Hit@k: fraction with at least one expected source in the first k chunks.
- MRR@5: mean reciprocal rank of the first expected source, zero if absent at five.
- No recall over all relevant documents, semantic correctness or diagnosis score
  is inferred from these measures.

With unchanged gate thresholds (BM25 4.0, coverage 0.4, strong-match override 20.0),
selected BM25 allows all 35 answerable cases and blocks four of five abstention
cases. `ab-02` remains allowed: model-level abstention is still needed. Before this
change the gate blocked three of five. These are observations on the same development
cases used to tune the gate, not a robust safety guarantee. TF-IDF scores are not
passed through BM25 thresholds; a deployment change to TF-IDF would need calibration.

## How this relates to historical chat

The public triage pipeline retrieves up to six chunks; historical chat requests
two chunks with one per document and ignores zero-score hits. We also reran the
same 35 fixed questions at that tighter limit: BM25 hit@2 is 0.943; TF-IDF is 0.971.
That tradeoff is preserved in the report. This check does not model agent-written
queries, scope decisions, truncated document text or final explanations.

The historical demo filters fictional contracts by its explicit service/version
metadata. The separate 24-case service-knowledge study checks applicability by
service, environment, version and effective date. General live document scoping
is not implied. See [the knowledge-value study](knowledge-value-results.md) and
[recorded historical investigations](history-demo.md).

Saved answers and judge reviews have not been overwritten or relabeled as results
of the new retriever. Their earlier model findings still demonstrate useful service
context; they do not validate new generations after this change. The latest
[incident-integration live checks](incident-integration-validation.md) remain pending.

## Reproduce and inspect

```sh
uv sync --locked --all-extras
uv run make ingest
uv run python -m eval.retrieval_compare --output /tmp/retrieval-comparison.json \
  --check-report docs/retrieval-comparison.json
uv run pytest tests/test_retrieval_comparison.py tests/test_search.py
```

Ingestion needs internet access to fetch pinned upstream repositories. The comparison
itself is offline. It explicitly constructs lexical retrievers, regardless of any
configured `EMBED_MODEL`. It writes no API credentials or absolute local paths.
The check fails if corpus, labels, ranking code or measured outputs differ from the
saved evidence; inspect differences before intentionally refreshing the report.

## What we have not established

These cases were used during development and are not a new held-out benchmark.
Expected-source labels are author/assistant-authored and have not received independent
human relevance review. Source-level matching can reward a broadly relevant document
whose specific retrieved chunk is unhelpful. Lab runbooks were written for these
incident categories, making the ablation important. We have not compared dense
embeddings, hybrid retrieval, a reranker, latency at scale or multilingual queries.
BM25 is the selected default among the tested alternatives under the stated criteria;
it is not claimed to be the best available search technology.

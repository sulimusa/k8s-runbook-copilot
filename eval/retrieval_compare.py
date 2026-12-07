"""Offline lexical retrieval comparison; never initializes an LLM or embedder.

Run after `make ingest`: python -m eval.retrieval_compare --output /tmp/retrieval.json
The existing cases are a development regression set, not a held-out benchmark.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

import yaml

import runbook_copilot
from eval.metrics import rank_of_first_hit, retrieval_metrics
from runbook_copilot.config import Settings
from runbook_copilot.retrieval.bm25 import BM25
from runbook_copilot.retrieval.search import Retriever, evaluate_gate
from runbook_copilot.retrieval.text import tokenize
from runbook_copilot.schemas import Chunk, EvalCase, RetrievedChunk

ROOT = Path(__file__).resolve().parents[1]


class TfidfRetriever:
    """Sublinear TF, smoothed IDF and cosine similarity; same text/tokenizer/caps."""

    def __init__(self, chunks: list[Chunk], *, repeat_headings: bool = False):
        self.chunks = chunks
        counts = [Counter(tokenize(
            f"{c.title} {c.title} {c.heading_path} {c.heading_path} {c.text}" if repeat_headings
            else f"{c.title} {c.heading_path} {c.text}")) for c in chunks]
        df = Counter(term for doc in counts for term in doc)
        self.idf = {term: math.log((1 + len(chunks)) / (1 + n)) + 1
                    for term, n in df.items()}
        self.vectors = [self.vector(doc) for doc in counts]

    def vector(self, counts: Counter) -> dict[str, float]:
        weights = {t: (1 + math.log(n)) * self.idf[t]
                   for t, n in counts.items() if t in self.idf}
        norm = math.sqrt(sum(v * v for v in weights.values()))
        return {t: v / norm for t, v in weights.items()} if norm else {}

    def search(self, query: str, k: int = 6, max_per_doc: int = 3,
               candidates: int = 30) -> list[RetrievedChunk]:
        q = self.vector(Counter(tokenize(query)))
        scores = [(i, sum(v * doc.get(t, 0) for t, v in q.items()))
                  for i, doc in enumerate(self.vectors)]
        ranked = sorted(((i, s) for i, s in scores if s > 0), key=lambda x: (-x[1], x[0]))
        out, per_doc = [], Counter()
        for i, score in ranked[:candidates]:
            c = self.chunks[i]
            if per_doc[c.doc_path] >= max_per_doc:
                continue
            per_doc[c.doc_path] += 1
            out.append(RetrievedChunk(chunk=c, score=score, bm25=0))
            if len(out) == k:
                break
        return out


def compare(chunks: list[Chunk], cases: list[EvalCase]) -> dict:
    current = Retriever(chunks)  # Explicit constructor: no optional embedding loading.
    weighted = Retriever(chunks)
    weighted.bm25 = BM25().fit([
        tokenize(f"{c.title} {c.title} {c.heading_path} {c.heading_path} {c.text}") for c in chunks])
    methods = {
        "bm25_unweighted": current,
        "bm25_weighted": weighted,
        "tfidf_cosine_unweighted": TfidfRetriever(chunks),
        "tfidf_cosine_weighted": TfidfRetriever(chunks, repeat_headings=True),
        "bm25_without_lab_runbooks": Retriever([
            c for c in chunks if c.source_id != "lab-runbooks"]),
    }
    output = {}
    for name, retriever in methods.items():
        records, history_ranks = [], []
        for case in cases:
            hits = retriever.search(case.question, k=6, max_per_doc=3, candidates=30)
            # Labels are consulted only AFTER retrieval, never for filtering/ranking.
            rank = rank_of_first_hit([h.chunk.doc_path for h in hits[:5]], case.expected_sources)
            if case.found_answer:
                history_hits = retriever.search(case.question, k=2, max_per_doc=1, candidates=30)
                history_ranks.append(rank_of_first_hit(
                    [h.chunk.doc_path for h in history_hits], case.expected_sources))
            records.append({"id": case.id, "answerable": case.found_answer,
                            "expected_sources": case.expected_sources,
                            "rank_at_5": rank,
                            "top5": [{"chunk_id": h.chunk.chunk_id, "doc_path": h.chunk.doc_path}
                                     for h in hits[:5]]})
        output[name] = {
            "chunks": len(retriever.chunks),
            "metrics": retrieval_metrics([r["rank_at_5"] for r in records if r["answerable"]]),
            "history_tool_limits": {
                "k": 2, "max_per_doc": 1,
                "hit@2": round(sum(r is not None for r in history_ranks) / len(history_ranks), 3)
                if history_ranks else None,
                "scope": "Same fixed questions at chat tool limits; not adaptive agent queries.",
            },
            "cases": records,
        }
    # Raw BM25 thresholds cannot be reused on TF-IDF cosine scores.
    settings = Settings(min_bm25_score=4.0, min_query_coverage=0.4, strong_match_score=20.0)
    gate_cases = [{"id": c.id, "answerable": c.found_answer,
                   "allowed": evaluate_gate(c.question, current.search(c.question), settings).ok}
                  for c in cases]
    return {"methods": output, "current_bm25_gate": gate_cases}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--chunks", type=Path, default=ROOT / "data/processed/chunks.jsonl")
    ap.add_argument("--cases-dir", type=Path, default=ROOT / "eval/cases")
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--check-report", type=Path, help="Fail if the saved evidence differs")
    args = ap.parse_args()
    chunks = [Chunk.model_validate_json(line) for line in args.chunks.read_text().splitlines() if line.strip()]
    files = sorted(args.cases_dir.glob("*.yaml"))
    cases = [EvalCase(**c) for f in files for c in yaml.safe_load(f.read_text())]
    if not chunks or not cases:
        raise ValueError("Nonempty corpus and cases required")
    if len({c.chunk_id for c in chunks}) != len(chunks) or len({c.id for c in cases}) != len(cases):
        raise ValueError("Duplicate chunk or case IDs")
    report = {
        "protocol": "lexical-retrieval-comparison-v1",
        "scope": "Existing development cases; source-level relevance, not chunk relevance or diagnosis accuracy.",
        "selection_rule": "Compare hit@5 first, then MRR truncated at 5; no parameter sweep.",
        "parameters": {"top_k": 6, "candidates": 30, "max_per_doc": 3,
                       "bm25_k1": 1.4, "bm25_b": 0.75, "selected_title_heading_repeats": 1,
                       "weighted_baseline_title_heading_repeats": 2,
                       "tfidf": "(1+ln(tf)) * (ln((1+N)/(1+df))+1), L2 normalized cosine",
                       "gate": {"min_bm25": 4.0, "min_coverage": 0.4, "strong_match": 20.0}},
        "corpus": {"sha256": sha(args.chunks), "chunks": len(chunks),
                   "documents": len({(c.source_id, c.doc_path) for c in chunks}),
                   "sources": dict(sorted(Counter(c.source_id for c in chunks).items()))},
        "case_files_sha256": {f.name: sha(f) for f in files},
        "case_count": len(cases), "answerable_count": sum(c.found_answer for c in cases),
        "code_sha256": {"retrieval_compare.py": sha(Path(__file__)),
                        **{p: sha(Path(runbook_copilot.__file__).parent / p)
                           for p in ("retrieval/bm25.py", "retrieval/search.py", "retrieval/text.py")}},
        **compare(chunks, cases),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"corpus": report["corpus"], "metrics": {
        name: r["metrics"] for name, r in report["methods"].items()}}, indent=2))
    if args.check_report and json.loads(args.check_report.read_text()) != report:
        raise SystemExit("Retrieval evidence changed; inspect per-case results and refresh the documented decision.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

import json
import sys

import pytest
import yaml

from eval.retrieval_compare import TfidfRetriever, compare
from runbook_copilot.schemas import EvalCase


def test_tfidf_handles_unknown_tokens_and_normalizes(chunks):
    retriever = TfidfRetriever(chunks)
    assert retriever.search("qwertyunknown") == []
    assert retriever.search("") == []
    hits = retriever.search("pod Pending FailedScheduling insufficient cpu")
    assert hits[0].chunk.chunk_id == "k8s-docs:sched/pending#00"
    assert all(0 < h.score <= 1.0000001 and h.bm25 == 0 for h in hits)
    assert hits == retriever.search("pod Pending FailedScheduling insufficient cpu")


def test_tfidf_diversifies_documents(chunks):
    copies = [chunks[0].model_copy(update={"chunk_id": f"duplicate-{i}"}) for i in range(4)]
    hits = TfidfRetriever(copies + chunks[1:]).search("pod container", max_per_doc=1)
    paths = [h.chunk.doc_path for h in hits]
    assert len(paths) == len(set(paths))
    assert sum(p == chunks[0].doc_path for p in paths) == 1


def test_labels_do_not_influence_ranking(chunks):
    case = EvalCase(id="probe", category="test", question="pod Pending insufficient CPU",
                    expected_incident_type="PodPending", expected_sources=["sched/pending"])
    first = compare(chunks, [case])
    changed = compare(chunks, [case.model_copy(update={"expected_sources": ["missing-source"]})])
    for name in first["methods"]:
        a, b = first["methods"][name], changed["methods"][name]
        assert a["cases"][0]["top5"] == b["cases"][0]["top5"]
        assert a["metrics"]["hit@5"] == 1
        assert b["metrics"]["hit@5"] == 0


def test_abstention_cases_excluded_from_retrieval_denominator(chunks):
    cases = [EvalCase(id="answerable", category="test", question="pod Pending insufficient CPU",
                      expected_incident_type="PodPending", expected_sources=["sched/pending"]),
             EvalCase(id="unknown", category="test", question="qwertyunknown",
                      expected_incident_type="Unknown", found_answer=False)]
    report = compare(chunks, cases)
    assert all(r["metrics"]["n"] == 1 for r in report["methods"].values())
    assert len(report["current_bm25_gate"]) == 2


def test_report_check_rejects_modified_evidence(chunks, tmp_path, monkeypatch):
    from eval.retrieval_compare import main

    corpus = tmp_path / "chunks.jsonl"
    corpus.write_text("\n".join(c.model_dump_json() for c in chunks))
    cases = tmp_path / "cases"
    cases.mkdir()
    (cases / "cases.yaml").write_text(yaml.safe_dump([{
        "id": "one", "category": "test", "question": "pod Pending insufficient CPU",
        "expected_incident_type": "PodPending", "expected_sources": ["sched/pending"]}]))
    saved, rerun = tmp_path / "saved.json", tmp_path / "rerun.json"
    argv = ["compare", "--chunks", str(corpus), "--cases-dir", str(cases)]
    monkeypatch.setattr(sys, "argv", argv + ["--output", str(saved)])
    assert main() == 0
    monkeypatch.setattr(sys, "argv", argv + ["--output", str(rerun), "--check-report", str(saved)])
    assert main() == 0
    report = json.loads(saved.read_text())
    report["methods"]["bm25_unweighted"]["metrics"]["hit@5"] = -1
    saved.write_text(json.dumps(report))
    with pytest.raises(SystemExit, match="Retrieval evidence changed"):
        main()

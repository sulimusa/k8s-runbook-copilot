"""Offline contract/retrieval tests. Model behavior is measured separately in live runs."""
import copy
import json
from datetime import datetime

import pytest

from runbook_copilot.config import ROOT
from runbook_copilot.history.chat import FinalAnswer, IncidentComparison, investigate
from runbook_copilot.history.claims import final_claim_issues
from runbook_copilot.history.demo import DemoClient, cases, retriever
from runbook_copilot.history.knowledge import incident_chunks, with_incidents
from runbook_copilot.ingest.run import collect
from runbook_copilot.llm.client import LLMReply


@pytest.mark.parametrize(('query', 'expected'), [
    ('systemd host updates routing rules', 'P01.md'),
    ('DaemonSet LIST startup memory', 'P02.md'),
    ('Grafana Service selector excludes old replicas rollout OOM', 'P04.md'),
    ('volume ownership slow startup', 'P08.md'),
    ('CoreDNS retries DNS memory OOM', 'P13.md'),
    ('ingress polling API CPU throttling', 'P14.md'),
    ('configuration typo automated DNS deletion', 'P15.md'),
])
def test_reviewed_report_reachable_through_historical_chat(query, expected):
    index = retriever(cases()[0])
    hit = index.search(query, k=2, max_per_doc=1)[0].chunk
    assert hit.doc_path == expected
    assert hit.source_id == 'incident-knowledge'
    assert hit.primary_url.startswith('https://')
    assert hit.reviewed_on == '2026-12-03'
    assert hit.applicability


def test_ingestion_preserves_provenance_and_excludes_keys():
    chunks, stats = collect()
    incidents = [c for c in chunks if c.source_id == 'incident-knowledge']
    assert stats['incident-knowledge'] == {'docs': 15, 'chunks': 15}
    assert len(incidents) == len(incident_chunks()) == 15
    assert all(c.primary_url and c.applicability for c in incidents)
    assert all('answer_keys' not in c.doc_path and 'expected_cause' not in c.text for c in chunks)
    assert next(c for c in incidents if c.doc_path == 'P14.md').source_kind == 'engineering_case_study'
    assert next(c for c in incidents if c.doc_path == 'P15.md').source_kind == 'adjacent_incident'


def final(comparisons=(), assessment='hypothesis'):
    return FinalAnswer(assessment=assessment, observed_impact='Unknown', timeline=[],
                       observations='Only last termination is OOMKilled.',
                       explanation='Shared symptoms do not establish the historical mechanism.',
                       alternatives='Application behavior or uneven load; neither measured.',
                       missing_evidence='Per-pod traffic and effective memory usage.',
                       next_check='Compare selectors and per-pod traffic.',
                       mitigation_conditions='No change without evidence and review.',
                       verification_and_stop='Verify application behavior separately.',
                       incident_comparisons=list(comparisons))


def comparison(ident='D-report', relevance='insufficient_evidence', support=(), counter=()):
    return IncidentComparison(document_id=ident, relevance=relevance,
                              supporting_evidence=list(support), counter_evidence=list(counter),
                              missing_evidence='Per-pod request rates are unavailable.',
                              rationale='A matching termination symptom does not establish routing concentration.')


def test_report_only_cannot_establish_cluster_cause():
    evidence = {'D-report': {'evidence_role': 'historical_analogy'}}
    assert final_claim_issues(final(), evidence)  # cannot omit the comparison
    assert final_claim_issues(final([comparison()], 'supported_mechanism'), evidence)
    assert not final_claim_issues(final([comparison()], 'insufficient_evidence'), evidence)


@pytest.mark.parametrize('bad', [
    comparison(relevance='plausible'),
    comparison(relevance='plausible', support=['D-report']),
    comparison(relevance='plausible', support=['H999']),
    comparison(relevance='plausible', support=['COVERAGE']),
    comparison(relevance='contradicted'),
    comparison(ident='D-unretrieved'),
])
def test_comparisons_need_valid_cluster_support_or_counterevidence(bad):
    assert final_claim_issues(final([bad]), {'D-report': {'evidence_role': 'historical_analogy'}})


def test_contradiction_and_uncertainty_are_preserved():
    evidence = {'D-report': {'evidence_role': 'historical_analogy'},
                'C0-0': {'kind': 'Service', 'selector': {'app': 'web'}}}
    answer = final([comparison(relevance='contradicted', counter=['C0-0'])])
    assert not final_claim_issues(answer, evidence)
    assert 'contradicted' in answer.render()
    assert 'C0-0' in answer.render()


def test_stale_index_replaced_without_duplicates_and_demo_is_scoped():
    bundled = incident_chunks()
    stale = bundled[0].model_copy(update={'text': 'stale text'})
    combined = with_incidents([stale])
    assert len(combined) == 15 and combined[0].text != 'stale text'
    ids = [c.chunk_id for c in retriever(cases()[0], combined).chunks]
    assert len(ids) == len(set(ids))
    assert 'cache-v2' in ids and 'cache-v1' not in ids and 'cache-dev-v2' not in ids
    ignore = (ROOT / 'Dockerfile.demo.dockerignore').read_text()
    assert '!data/incident_knowledge/**' in ignore


class Scripted:
    def __init__(self, steps):
        self.steps, self.messages = iter(steps), []

    def __call__(self, messages):
        self.messages.append(copy.deepcopy(messages))
        response = dict(action='finish', kind=None, name=None, query=None, answer=None,
                        citations=[], final=None)
        response.update(next(self.steps))
        return LLMReply(json.dumps(response))


def test_chat_retries_analogy_overclaim_and_exposes_primary_sources(monkeypatch):
    monkeypatch.setattr('runbook_copilot.history.chat.save_report', lambda *a, **kw: None)
    case = cases()[0]
    index = retriever(case)
    query = 'Grafana Service selector excludes old replicas rollout OOM'
    ids = ['D-' + h.chunk.chunk_id for h in index.search(query, k=2, max_per_doc=1)]
    bad = final([comparison(i, 'plausible', [i]) for i in ids], 'supported_mechanism')
    good = final([comparison(i) for i in ids])
    model = Scripted([
        {'action': 'current', 'kind': 'Pod'},
        {'action': 'runbook', 'query': query},
        {'final': bad.model_dump(), 'citations': ids},
        {'final': good.model_dump(), 'citations': ['C0-0']},
    ])
    result = investigate('Investigate OOM after rollout', case['namespace'], 7, index,
                         client=DemoClient(case), model=model, now=datetime.fromisoformat(case['as_of']))
    assert len(result['claim_corrections']) == 1
    assert result['structured']['assessment'] == 'hypothesis'
    assert result['citations'][ids[0]]['primary_url'].startswith('https://grafana.com/')
    assert result['citations'][ids[0]]['evidence_role'] == 'historical_analogy'
    assert 'Historical report comparison' in result['answer']
    assert 'historical_analogy' in model.messages[2][-1]['content']
    assert all(t['step']['action'] in ('current', 'runbook') for t in result['trace'])


def test_irrelevant_zero_score_docs_do_not_enter_tool_evidence(monkeypatch):
    monkeypatch.setattr('runbook_copilot.history.chat.save_report', lambda *a, **kw: None)
    case = cases()[0]
    model = Scripted([{'action': 'runbook', 'query': 'zzzznonexistentterm'},
                      {'final': final(assessment='insufficient_evidence').model_dump(),
                       'citations': ['COVERAGE']}])
    result = investigate('Investigate unknown symptom', case['namespace'], 7, retriever(case),
                         client=DemoClient(case), model=model, now=datetime.fromisoformat(case['as_of']))
    assert result['trace'][0]['result'] == []
    assert result['structured']['incident_comparisons'] == []

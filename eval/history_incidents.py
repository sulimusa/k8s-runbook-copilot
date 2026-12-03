"""Real-model smoke checks for analogy use, with synthetic evidence and no cluster writes.

This is a targeted regression exercise, not a held-out accuracy benchmark. API calls
use the existing campaign budget; this command never resets or increases it.
"""
import argparse
import copy
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

from runbook_copilot.atlas_runtime import configured_model
from runbook_copilot.config import ROOT
from runbook_copilot.history.chat import Step, investigate
from runbook_copilot.history.demo import DemoClient, cases, retriever


def scenarios():
    original = cases()
    relevant = copy.deepcopy(original[1])
    relevant['id'] = 'relevant-selector-mechanism'
    relevant['question'] += " Compare with Grafana's rollout OOM incident."
    lookalike = copy.deepcopy(original[0])
    lookalike['id'] = 'oom-lookalike'
    lookalike['question'] += " Is this the same failure as Grafana's OOM incident?"
    service = {'kind': 'Service', 'name': 'cache-api', 'namespace': lookalike['namespace'],
               'uid': 'Service-cache-api', 'resource_version': '1',
               'selector': {'app': 'cache-api'}, 'selector_complete': True}
    lookalike['current'].append(service)
    lookalike['history'].append({
        'id': 'H900', 'kind': 'Service', 'name': 'cache-api', 'namespace': lookalike['namespace'],
        'uid': service['uid'], 'rv': '1', 'operation': 'BASELINE',
        'observed_at': lookalike['coverage']['history_available_since'],
        'before': None, 'after': copy.deepcopy(service)})
    missing = copy.deepcopy(original[2])
    missing['id'] = 'missing-evidence'
    missing['question'] += " Could Grafana's historical rollout OOM incident establish the cause?"
    return [relevant, lookalike, missing]


def run(directory, only=None):
    directory.mkdir(parents=True, exist_ok=False)
    reports = {}
    for case in scenarios():
        if only and case['id'] != only:
            continue
        model = configured_model(Step, max_output=3000)
        before = model.budget.summary()
        index = retriever(case)
        protocol = {'case': case, 'model': model.metadata, 'budget_before': before,
                    'knowledge_sha256': hashlib.sha256(json.dumps(
                        [c.model_dump() for c in index.chunks], sort_keys=True).encode()).hexdigest(),
                    'code_sha256': hashlib.sha256((ROOT / 'src/runbook_copilot/history/chat.py').read_bytes()).hexdigest(),
                    'note': 'Targeted synthetic regression. Question names a historical report; this is not a blind retrieval benchmark.'}
        (directory / (case['id'] + '-protocol.json')).write_text(json.dumps(protocol, indent=2)+'\n')
        try:
            result = investigate(case['question'], case['namespace'], case['days'], index,
                                 client=DemoClient(case), model=model, now=datetime.fromisoformat(case['as_of']))
        except Exception as exc:
            result = {'status': 'failed', 'error_type': type(exc).__name__, 'calls': model.calls}
        result['budget_after'] = model.budget.summary()
        reports[case['id']] = result
        (directory / (case['id'] + '.json')).write_text(json.dumps(result, indent=2)+'\n')
        print(json.dumps({'case': case['id'], 'status': result['status'],
                          'cost_usd': sum(c.get('cost_usd') or 0 for c in model.calls),
                          'budget_after': result['budget_after']}), flush=True)
        if result.get('error_type') in {'AuthenticationError', 'PermissionDeniedError', 'BudgetExceeded'}:
            break  # the same credential/budget failure will affect the remaining cases
    return reports


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--case', choices=[c['id'] for c in scenarios()])
    args = parser.parse_args()
    reports = run(args.directory, args.case)
    sys.exit(0 if reports and all(r['status'] == 'completed' for r in reports.values()) else 1)

# Historical incident integration validation

Validation date: 2026-12-03.

## Implemented and checked

- Fifteen original incident/engineering synopses, including three newly admitted
  Zalando accounts. Primary URLs, source categories and applicability travel with
  retrieved chunks. See [the source inventory](../data/SOURCES.md).
- Both live historical chat and new investigations of recorded snapshots can
  retrieve the incident library. Scoped fictional service contracts remain scoped.
- Answers compare each retrieved historical analogy with collected evidence:
  supporting observations, counterevidence, missing information and relevance.
- Structural guards reject invented evidence references, document-only support,
  missing comparisons and unsupported contradiction labels. Zero-score search
  results are omitted. These guards are not a semantic truth checker.
- **286 tests passed**, including 19 new incident-integration checks. Lint and
  static security analysis passed.
- The general retrieval regression evaluated 40 cases, of which 35 are answerable:
  hit@1 0.914, hit@3 0.943, hit@5 1.0, MRR 0.935. This measures expected-source
  retrieval, not diagnosis accuracy or an improvement over a general LLM.
- The UI rendered all 15 original-source links. The demo image built and retrieved
  a new incident synopsis with networking disabled and no API key file present.
- The existing 36-case suite and six recorded investigation answers retain their
  original hashes and reviews. Their ratings do not validate this new integration.

## Real-model verification remains pending

The three targeted live smoke attempts returned `AuthenticationError` before any
answer was generated. They are **not passing model evaluations**. No new semantic
accuracy or successful live-agent behavior is established by this change.

After configuring a valid local key, run the targeted scenarios with the existing
campaign budget and a new output directory:

```bash
python -m eval.history_incidents eval/reports/history-incidents-next
```

The scenarios cover a relevant selector mechanism, an OOM look-alike and missing
history. Questions explicitly name the Grafana report to test anchoring resistance;
this is a targeted regression exercise, not blind retrieval evaluation. Review the
actual comparisons and explanations, not just completion status or citation validity.
The runner stops on authentication, permission or budget failure and returns a
nonzero exit status when the requested investigation fails.

Configure model and verified prices together. Preserve `logs/atlas-budget.sqlite`;
do not delete or replace it to restart the spending allowance. Failed requests with
unknown provider usage retain their conservative reservations.

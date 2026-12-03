# Knowledge base and source list

This is the user-facing source inventory. Source articles retain their own copyrights;
our incident files are short original synopses, not redistributed articles.

## Where the knowledge lives

All paths below are relative to the repository root.

| Location | Contents |
|---|---|
| `data/sources.yaml` | Enabled sources, licenses, paths and pinned upstream commits |
| `data/raw/k8s-docs/`, `data/raw/k8s-runbooks/` | Downloaded public upstream documentation; generated, excluded from Git |
| `data/incident_knowledge/` | 15 committed original incident/engineering summaries with primary URLs and applicability metadata |
| `data/service_knowledge/` | 8 fictional Atlas operational documents, clearly labeled |
| `data/history_demo/documents.json` | Version/namespace/time-scoped fictional contracts used by recorded historical chat |
| `data/lab_runbooks/`, `data/lab_evidence/` | Project-authored runbooks and optional captured lab evidence |
| `data/processed/chunks.jsonl` | Generated searchable corpus; excluded from Git |
| `data/index/` | Optional embedding artifacts; excluded from Git |
| `data/sources.lock.json` | Generated resolved source revisions and fetch metadata |

The latest local ingestion (2026-12-03) produced **134 documents / 699 chunks**:
44 Kubernetes documents (567 chunks), 58 Prometheus Operator runbooks (91),
15 incident summaries (15), 8 fictional service documents (8), and 9 lab runbooks (18).
Captured lab evidence is currently empty. Counts depend on the source manifest and local files.
The scoped historical-demo contracts are loaded separately and are not part of that count.

The default search is BM25. Embeddings are optional; this project does not require a
hosted vector database. Historical chat currently builds a BM25 index over its eligible
knowledge. Live collected Kubernetes history is separate SQLite evidence, not this
knowledge corpus; see [history collection](../docs/cluster-history.md).

## Upstream documentation

| Source | Original | Pinned revision | License | Included |
|---|---|---|---|---|
| Kubernetes documentation | [kubernetes/website](https://github.com/kubernetes/website) | `1c7aa9955e884879397ed15de88605f05eb61d1f` | CC BY 4.0 | Yes: selected concepts and troubleshooting pages |
| Prometheus Operator runbooks | [prometheus-operator/runbooks](https://github.com/prometheus-operator/runbooks) | `a685d14cf5128bb30e2bf935c3983decd772d885` | Apache-2.0 | Yes: Kubernetes and node runbooks |
| Chaos Mesh | [chaos-mesh/website](https://github.com/chaos-mesh/website) | `e1da01441bf5cc337afd6b262c001aef052a1684` | Needs verification | No: disabled |

## Incident and engineering accounts

“Rechecked” denotes review of the published account, not independent incident reproduction.
A blank current review date means the source belongs to the earlier incident-suite review;
it was not rechecked in the December source audit. Do not call architecture accounts outage RCAs.

| Summary | Original source | Category | Rechecked |
|---|---|---|---|
| [P01.md](incident_knowledge/P01.md) | [Datadog historical Kubernetes incident pattern](https://www.datadoghq.com/blog/engineering/2023-03-08-deep-dive-into-platform-level-impact/) | historical incident | 2026-12-03 |
| [P02.md](incident_knowledge/P02.md) | [Reddit historical Kubernetes incident pattern](https://www.reddit.com/r/RedditEng/comments/1id01im/unseen_catalyst_a_simple_rollout_caused_a/) | historical incident | 2026-12-03 |
| [P03.md](incident_knowledge/P03.md) | [Skyscanner historical Kubernetes incident pattern](https://medium.com/@SkyscannerEng/how-a-couple-of-characters-brought-down-our-site-356ccaf1fbc3) | historical incident | Earlier suite review |
| [P04.md](incident_knowledge/P04.md) | [Grafana Labs historical Kubernetes incident pattern](https://grafana.com/blog/how-adding-kubernetes-label-selectors-caused-an-outage-in-grafana-cloud-logs-and-how-we-resolved-it/) | historical incident | 2026-12-03 |
| [P05.md](incident_knowledge/P05.md) | [Stytch historical Kubernetes incident pattern](https://stytch.com/blog/stytch-postmortem-2023-02-23/) | historical incident | Earlier suite review |
| [P06.md](incident_knowledge/P06.md) | [GitLab historical Kubernetes incident pattern](https://gitlab.com/gitlab-com/gl-infra/production/-/issues/21208) | historical incident | Earlier suite review |
| [P07.md](incident_knowledge/P07.md) | [Shopify historical Kubernetes incident pattern](https://shopify.engineering/that-old-certificate-expired-and-started-an-outage-this-is-what-happened-next) | historical incident | Earlier suite review |
| [P08.md](incident_knowledge/P08.md) | [Cloudflare historical Kubernetes incident pattern](https://blog.cloudflare.com/one-line-kubernetes-fix-saved-600-hours-a-year/) | engineering case study | 2026-12-03 |
| [P09.md](incident_knowledge/P09.md) | [Pinterest historical Kubernetes incident pattern](https://medium.com/pinterest-engineering/debugging-the-one-in-a-million-failure-migrating-pinterests-search-infrastructure-to-kubernetes-bef9af9dabf4) | engineering case study | Earlier suite review |
| [P10.md](incident_knowledge/P10.md) | [Preply historical Kubernetes incident pattern](https://medium.com/preply-engineering/dns-postmortem-e169efd45afd) | historical incident | Earlier suite review |
| [P11.md](incident_knowledge/P11.md) | [Applied Computing Research Labs historical Kubernetes incident pattern](https://appliedcomputing.io/posts/2025-12-08-postmortem-ci-runner/) | historical incident | Earlier suite review |
| [P12.md](incident_knowledge/P12.md) | [FREE NOW historical Kubernetes incident pattern](https://github.com/freenowtech/postmortems/blob/master/2019-09-19%20-%20New%20K8s%20workers%20unable%20to%20join%20cluster.pdf) | historical incident | Earlier suite review |
| [P13.md](incident_knowledge/P13.md) | [Zalando CoreDNS OOM and retry amplification](https://github.com/zalando-incubator/kubernetes-on-aws/blob/dev/docs/postmortems/jan-2019-dns-outage.md) | historical incident | 2026-12-03 |
| [P14.md](incident_knowledge/P14.md) | [Zalando ingress polling and Kubernetes API CPU throttling](https://engineering.zalando.com/posts/2025/02/scaling-beyond-limits-harnessing-route-server-for-a-stable-cluster.html) | engineering case study | 2026-12-03 |
| [P15.md](incident_knowledge/P15.md) | [Zalando configuration typo and automated DNS deletion](https://engineering.zalando.com/posts/2024/01/tale-of-metadpata-the-revenge-of-the-supertools.html) | adjacent incident | 2026-12-03 |

## Historical-chat use and limits

- Live historical chat uses the indexed documents plus the current bundled incident
  synopses. Recorded historical chat uses the same incident synopses plus only the
  fictional contracts eligible for the selected service, namespace, version and time.
- Retrieval returns primary URL, summary URL, source category and applicability along
  with the text. Every retrieved historical analogy must be compared against collected
  evidence, including contradictions and missing observations. Zero lexical-score hits
  are omitted. Retrieval relevance is not a probability of the diagnosis.
- Citation checks reject invented evidence IDs and document-only comparison support.
  These checks cannot prove the model's semantic reasoning is correct. Test relevant
  mechanisms, look-alikes and missing evidence; review actual answers.
- The original 36-case incident suite still uses its frozen 12 source patterns and
  separate answer keys. Added library reports do not silently alter that suite or its
  old judge results. Saved chat demonstrations also retain their original provenance.
- K8sVisual is a discovery/teaching resource, **not ingested**. The reviewed page's
  uncited company stories are not treated as verified historical evidence.

## Rebuild and check

From the repository root, with the project environment active:

```bash
make ingest
# With sources already downloaded, rebuild without network access:
python -m runbook_copilot.ingest.run --skip-fetch
pytest -q tests/test_history_incidents.py
make eval-retrieval
```

Updating documents changes retrieval behavior. Rebuild the index and restart the UI
(or clear its cached resources), then rerun affected evaluations before claiming an
improvement. Do not reset the API campaign budget to run new experiments.

See [source audit](../docs/production-incident-sources.md) for reviewed mechanisms and
admission rules, and [NOTICE](../NOTICE.md) for attribution and licensing distinctions.

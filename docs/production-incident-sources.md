# Production incident sources

Reviewed on 2026-12-03. This is a source audit and expansion shortlist, not an
assertion that every linked report is indexed or that its mitigation fits a current cluster.
“Reviewed” means the original published account was read; it does not mean we independently
reproduced the company's incident.

## Tutorial review

[K8sVisual's Pods tutorial](https://k8svisual.com/learn/pods) is useful for visual
introductions and symptom discovery. The reviewed page's Spotify pod-density,
Airbnb sidecar, and Reddit zombie-pod stories did not provide incident dates or
links substantiating their company-specific claims. We did not corroborate those
specific stories in this review. Treat them as unverified, not as established RCAs;
absence of corroboration does not establish that a claim is false.

The tutorial also needs technical context before use as operational guidance:

- A Pod's `Running` phase does not establish application health or readiness.
  Check container states and readiness conditions separately. See the
  [official Pod lifecycle definition](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#pod-phase).
- Raising memory requests alone is not a general OOM remedy. Requests and limits
  serve different purposes; diagnose memory consumption, limits and node pressure.
  See [resource management](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/).

Use the tutorial as a discovery aid. Do not ingest its unverified company stories
as historical evidence or copy its full text into the public repository.

## Reviewed primary accounts

The diagnostic checks below are our proposed investigation steps, not quotations
or claims that the original authors performed those exact checks.

### Datadog — host maintenance removed pod routing rules

- Source: [2023-03-08 platform incident deep dive](https://www.datadoghq.com/blog/engineering/2023-03-08-deep-dive-into-platform-level-impact/).
- Classification: company-authored incident analysis; existing pattern **P01**.
- Reported mechanism: unattended security updates restarted systemd-networkd,
  whose behavior on affected Ubuntu hosts removed routing policy rules.
- Agent use: compare host maintenance history, routing state and affected versus
  unaffected node versions before attributing cross-node failures to NetworkPolicy.
- Applicability: the report distinguishes Ubuntu/systemd versions. Do not turn a
  version-specific historical failure into advice to disable updates generally.

### Grafana Labs — rollout routing caused OOMs

- Source: [Label-selector outage analysis](https://grafana.com/blog/how-adding-kubernetes-label-selectors-caused-an-outage-in-grafana-cloud-logs-and-how-we-resolved-it/), published 2022-09-01.
- Classification: company-authored incident analysis; existing pattern **P04**.
- Reported mechanism: an added Service selector excluded old replicas, concentrating
  writes on new replicas, which ran out of memory and stalled the rollout.
- Agent use: inspect manifest changes, endpoint membership, per-pod request rates
  and aggregate demand before diagnosing a memory leak or recommending bigger limits.
- Applicability: healthy-looking old pods do not establish that traffic reaches them.
  The historical recovery is not authorization to scale or roll back another service.

### Reddit — synchronized DaemonSet startup overwhelmed the control plane

- Source: [Unseen Catalyst](https://www.reddit.com/r/RedditEng/comments/1id01im/unseen_catalyst_a_simple_rollout_caused_a/), incident 2024-11-20, by Jess Yuen and Sotiris Nanopoulos.
- Classification: first-person engineering incident analysis; existing pattern **P02**.
- Reported mechanism: image reuse removed startup staggering, allowing concurrent
  expensive LIST requests to exhaust control-plane VM memory. Co-located route
  reflectors connected the control-plane failure to data-plane disruption.
- Agent use: correlate DaemonSet history, startup distribution, API request load,
  host memory and routing topology. Distinguish this from slow storage or a generic
  application-pod OOM.
- Applicability: the topology dependency matters. Control-plane unavailability alone
  does not establish that already-running applications must lose connectivity.

### Cloudflare — volume ownership processing delayed startup

- Source: [A one-line Kubernetes fix that saved 600 hours a year](https://blog.cloudflare.com/one-line-kubernetes-fix-saved-600-hours-a-year/), published 2026-03-26.
- Classification: company-authored operational debugging account; existing pattern **P08**.
- Reported mechanism: ownership processing over a large persistent volume delayed
  Atlantis startup; changing the ownership-check policy reduced the delay.
- Agent use: compare scheduling, volume mount, ownership processing and init-container
  timestamps before assuming an image download or application initialization failure.
- Applicability: confirm the volume, CSI behavior and permission requirements before
  recommending `fsGroupChangePolicy`. This is a recurring operational problem report,
  not a claim of a company-wide outage.

### Zalando — retries amplified DNS demand into a cluster-wide failure

- Source: [January 2019 DNS postmortem](https://github.com/zalando-incubator/kubernetes-on-aws/blob/dev/docs/postmortems/jan-2019-dns-outage.md), incident 2019-01-07.
- Classification: company-published postmortem; **included as P13**.
- Reported mechanism: application retries increased DNS traffic until CoreDNS repeatedly
  ran out of memory. Resolver behavior, connection churn and limited DNS capacity
  contributed; monitoring also depended on the failing DNS infrastructure.
- Agent use: correlate retries, DNS query volume, CoreDNS memory/termination history
  and resolver configuration. Look for external monitoring when local telemetry disappears.
- Source caveat: the report says its graphs are from a later period, not the incident.
  Its discussion of conntrack problems does not establish a conntrack defect as this
  incident's cause. Historical resource settings are not universal sizing recommendations.

### Zalando — ingress polling threatened control-plane stability

- Source: [Route Server engineering account](https://engineering.zalando.com/posts/2025/02/scaling-beyond-limits-harnessing-route-server-for-a-stable-cluster.html), published 2025-02-17.
- Classification: company-authored reliability/architecture account; **included as P14**.
- Reported mechanism: ingress control-plane traffic caused API CPU throttling and
  pod-management problems; a caching proxy reduced the polling/processing burden.
- Agent use: identify API request producers and throttling before blaming etcd or
  adding worker capacity. Check whether route data is fresh as well as available.
- Source caveat: classify this as an engineering case study, not a dated outage RCA.
  Their last-known-route fallback is a documented availability/freshness tradeoff.

### Zalando — a configuration typo triggered DNS deletion

- Source: [Tale of metadpata](https://engineering.zalando.com/posts/2024/01/tale-of-metadpata-the-revenge-of-the-supertools.html).
- Classification: company-authored incident analysis; **included as P15**.
- Reported mechanism: a malformed configuration field interacted with infrastructure
  lifecycle automation, resulting in DNS deletion and loss of access to recovery tools.
- Agent use: inspect configuration and external DNS change history when many services
  fail together despite apparently healthy pods.
- Applicability: this is infrastructure automation/DNS context, not a Kubernetes pod
  defect. It belongs in an investigation only when the affected dependency is relevant.

## Admission rules for future sources

1. Prefer the affected company's postmortem, named engineer's first-person account,
   or an upstream issue with reproduction and maintainer resolution. Conference talks
   need a verified recording/transcript and timestamps for the supported claims.
2. Use directories and forums to discover originals. A community theory, tutorial,
   architecture article and confirmed incident analysis must have different labels.
3. Store the canonical URL, author/publisher, publication and incident dates when
   available, review date, source category, supported mechanism, uncertainty and
   applicable versions/topology. Unknown fields remain unknown.
4. Write a short original synopsis. Separate reported facts from our proposed checks
   and fictional examples. Record licensing/redistribution constraints before importing
   full source text; public access alone is not redistribution permission.
5. Retrieve a diagnostic unit: symptom, mechanism, necessary conditions, evidence to
   collect, counterevidence, recovery caveats and citation. Preserve attribution in
   every returned chunk; a company name must not increase diagnostic confidence by itself.
6. Match reports against current cluster evidence. If key evidence is missing, return
   competing explanations and discriminating read-only checks instead of declaring an RCA.
   Keep production read-only and enforce existing approval controls for development fixes.
7. Before promoting new material, check retrieval with both relevant and misleading
   look-alikes. Keep answer keys outside retrieval and disclose any evaluation family
   whose source knowledge is in the corpus. Re-run affected comparisons after changes.

## What is available now

The library contains 15 original source-linked synopses in `data/incident_knowledge/`.
This audit rechecked four existing sources and admitted three Zalando accounts (P13–P15).
It is not a fresh audit of every older source. [The source inventory](../data/SOURCES.md)
lists the source, category, location and review status for each summary.

Both live historical chat and new recorded-snapshot investigations can retrieve these
synopses. Tool results distinguish historical analogies from operational guidance, preserve
primary URLs and applicability, and require explicit supporting/counterevidence comparisons.
The recorded demo retains its scoped fictional contracts. Its old saved answers and judge
results remain unchanged; they do not validate the newly expanded retrieval path.

The separate 36-case incident suite retains its original 12 patterns and frozen reviews.
Answer keys remain outside retrieval. New source admission does not establish model-quality
improvement; consult the targeted regression results and actual answers before making that claim.

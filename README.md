# César Zubillaga Beraza — Platform & DevOps Engineer

Pamplona / Iruña, Spain · working fully remote · willing to travel · open to EU / US
[LinkedIn](https://www.linkedin.com/in/cesar-zubillaga-beraza) ·
[zubillagaberazacesar.com](https://zubillagaberazacesar.com)

**Platform and DevOps engineer.** Seven years on the side that keeps software running:
Kubernetes on EKS, GitOps, Terraform and observability, with the pipeline as the control
rather than the convention. The most recent year of that has gone into putting LLM agents
to work under real guard rails — agents that draft and review infrastructure changes, a
router that only delegates to approved models, a guard that stops a destructive command
before it runs, and an audit trail of all of it. I came out of six years writing production
code and never put it down, which is why I can read the service and the cluster underneath
it with the same hands.

**What I am looking for:** a platform, DevOps, SRE or platform-tooling role — fully remote,
EU or US — where the cluster, the delivery pipeline and the tooling around them are the
job. I still write code every day, and that is what makes me useful on this side of the
line; an application-development position is not what I am after.

**The CV is at [zubillagaberazacesar.com](https://zubillagaberazacesar.com)** in English,
and at [/es/](https://zubillagaberazacesar.com/es/) in Spanish. Print either page for the
formatted copy; [`cv.pdf`](cv.pdf) and [`es/cv.pdf`](es/cv.pdf) are the linear text for
ATS uploads.

## Building the site

Both pages come from one source, [`content/cv.json`](content/cv.json). Nothing is edited
by hand in `index.html` or `es/index.html` — a build overwrites them.

```bash
make build    # content/cv.json -> index.html, es/index.html
make pdf      # also re-prints cv.pdf and es/cv.pdf with headless Chrome
make serve    # http://localhost:8000
```

[`build.py`](build.py) is Python 3 with no dependencies. Content strings are inserted as
HTML, so `<code>`, `<strong>` and entities work inside them; internal paths are written
relative to the repository root and the build rewrites them per page, which is what keeps
`file://` — and therefore the PDF — working. Adding a language means one more entry in
`languages` and one more block under `pages`.

## Incident write-ups

Three failures from the Kubernetes cluster I run for a personal trading platform,
written up the way I would write them up for a team — including what I thought was
broken before I found what actually was. Each one is also in Spanish, under
[`postmortems/es/`](postmortems/es).

| | |
|---|---|
| [422 restarts from a single character](postmortems/k3s-eviction-loop.md) | A `=` where the kubelet wanted a `<` put k3s in a restart loop for six hours, while the workloads kept serving traffic. |
| [The API that its own liveness probe killed](postmortems/api-killed-by-its-own-liveness-probe.md) | Thousands of "no free DB connection" lines, every one of them a symptom. The trigger was a burst from the frontend against a synchronous handler. |
| [An SSO login page served as a container image](postmortems/cloudflare-access-vs-oci-registry.md) | Cloudflare Access answering `/v2/` with a redirect broke Flux and Trivy at once. |

## Current stack

| | |
|---|---|
| AWS | EKS, IAM, S3, ECR, ALB, Secrets Manager |
| Orchestration | Kubernetes, Karpenter, k3s, Helm, Helmfile, Docker, Traefik |
| Infrastructure as code | Terraform, Ansible, Kustomize |
| GitOps & CI/CD | ArgoCD, Flux, GitLab CI, Jenkins, Bitbucket Pipelines, GitHub Actions, Gitea Actions, Renovate |
| Observability | Prometheus, Grafana, Alertmanager, Datadog, OpenTelemetry, EFK/Kibana, Jaeger |
| Security | Trivy, Kyverno, Sealed Secrets, AWS Secrets Manager, Cloudflare Tunnel + Access |
| Languages | Python, TypeScript, PHP, SQL, Bash |
| Data | PostgreSQL, MySQL, MongoDB, Redis, Elasticsearch |
| AI in production | Agent SDK and the Anthropic API, approved-model allowlists, quota ledgers and audit trails, guards against destructive commands, local models through Ollama |

# 07 — Deployment Architecture

> Container-first, cloud-native, with environment parity from laptop → production.

## 🏷️ Environments

| Env       | Purpose                          | URL                              |
| --------- | -------------------------------- | -------------------------------- |
| **local** | Developer laptop (docker-compose)| http://localhost:3000            |
| **dev**   | Shared dev cluster               | https://dev.smarthire.ai         |
| **staging** | Pre-prod (prod-parity data)    | https://staging.smarthire.ai     |
| **prod**  | Production                       | https://app.smarthire.ai         |

## 🧱 High-Level Production Topology (AWS)

```
                             ┌───────────────────┐
                  Users      │   CloudFront CDN  │  (Static SPA, signed URLs)
                    │        └────────┬──────────┘
                    │                 │
                    ▼                 ▼
            ┌───────────────────────────────────┐
            │           AWS WAF + Shield        │
            └────────────────┬──────────────────┘
                             │
                  ┌──────────▼──────────┐
                  │  Application LB     │   TLS termination
                  └──────────┬──────────┘
                             │
                ┌────────────┼────────────────┐
                │            │                │
                ▼            ▼                ▼
        ┌────────────┐ ┌────────────┐ ┌────────────┐
        │ EKS Pod    │ │ EKS Pod    │ │ EKS Pod    │
        │ backend-1  │ │ backend-2  │ │ backend-N  │   (Gunicorn 4 workers each)
        └────┬───────┘ └────┬───────┘ └────┬───────┘
             │              │              │
             └───────┬──────┴──────┬───────┘
                     │             │
        ┌────────────▼──┐   ┌──────▼──────────┐    ┌──────────────────┐
        │ Celery Worker │   │ Celery AI Worker│    │ Celery Beat      │
        │ (default Q)   │   │ (ai_queue, GPU?)│    │ (periodic tasks) │
        └────────┬──────┘   └──────────┬──────┘    └──────────────────┘
                 │                     │
                 │                     │
       ┌─────────▼─────────┐  ┌────────▼────────┐
       │  RDS PostgreSQL   │  │ ElastiCache     │
       │  Multi-AZ, KMS    │  │ Redis (cluster) │
       │  + pgvector       │  └─────────────────┘
       └───────────────────┘
                 │
       ┌─────────▼──────────┐
       │ S3  – resumes      │
       │ S3  – static       │
       │ S3  – backups      │
       └────────────────────┘
                 │
       ┌─────────▼──────────┐
       │ Gemini API (Vertex)│  ← egress through NAT GW
       └────────────────────┘
```

## 🐳 Containers

| Image                | Base                          | Size target |
| -------------------- | ----------------------------- | ----------- |
| `smarthire/backend`  | `python:3.11-slim`            | < 350 MB    |
| `smarthire/ai`       | `python:3.11-slim` + ST model | < 1.2 GB    |
| `smarthire/frontend` | `nginx:1.27-alpine`           | < 50 MB     |
| `smarthire/worker`   | reuse backend image           | —           |

All built via **multi-stage** Dockerfiles, scanned by **Trivy** in CI, signed with **cosign**.

## ⚖️ Local Development (docker-compose)

```yaml
services:
  postgres:    pgvector/pgvector:pg15
  redis:       redis:7-alpine
  minio:       minio/minio          (S3-compatible local store)
  mailhog:     mailhog/mailhog      (SMTP catch-all)
  backend:     ./backend            (Django + autoreload)
  worker:      ./backend            (celery -A config worker)
  beat:        ./backend            (celery beat)
  frontend:    ./frontend           (vite dev server)
```

`make up` → entire stack ready in < 90 s.

## ☸️ Kubernetes (Production)

### Namespaces
```
smarthire-prod
├── ingress      (Nginx Ingress controller, cert-manager)
├── app          (backend, frontend, workers)
├── data         (postgres operator – or external RDS)
├── monitoring   (prometheus, grafana, loki, tempo)
└── cicd         (argo-cd, argo-workflows)
```

### Key Manifests (under `infrastructure/kubernetes/`)
```
kubernetes/
├── namespaces/
├── backend/
│   ├── deployment.yaml          # 3 replicas, HPA 3-10
│   ├── service.yaml
│   ├── configmap.yaml
│   ├── secret.yaml              # references AWS Secrets Manager via ESO
│   ├── hpa.yaml
│   └── pdb.yaml
├── frontend/
│   ├── deployment.yaml
│   ├── service.yaml
│   └── hpa.yaml
├── ai/
│   ├── worker-deployment.yaml   # nodeSelector: ai-pool
│   └── hpa.yaml                 # scales on queue length (KEDA)
├── celery/
│   ├── worker-deployment.yaml
│   └── beat-deployment.yaml     # singleton
├── ingress/
│   ├── ingress.yaml
│   └── certificate.yaml
└── monitoring/
    ├── servicemonitor.yaml
    └── alerts.yaml
```

### Backend Deployment (excerpt)
```yaml
apiVersion: apps/v1
kind: Deployment
metadata: { name: backend, namespace: app }
spec:
  replicas: 3
  strategy: { type: RollingUpdate, rollingUpdate: { maxUnavailable: 0, maxSurge: 1 } }
  template:
    spec:
      serviceAccountName: backend          # IRSA → Secrets Manager + S3
      containers:
        - name: backend
          image: ghcr.io/smarthire/backend:1.0.0
          ports: [{ containerPort: 8000 }]
          envFrom:
            - configMapRef: { name: backend-config }
            - secretRef:    { name: backend-secrets }
          readinessProbe:
            httpGet: { path: /ready/, port: 8000 }
            initialDelaySeconds: 5
          livenessProbe:
            httpGet: { path: /health/, port: 8000 }
            periodSeconds: 30
          resources:
            requests: { cpu: 250m, memory: 512Mi }
            limits:   { cpu: 1000m, memory: 1Gi }
          securityContext:
            runAsNonRoot: true
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: true
            capabilities: { drop: [ALL] }
```

### Autoscaling
- **HPA** on CPU + custom metric `http_inflight_requests`
- **KEDA** scales Celery workers on Redis queue length
- **Cluster Autoscaler** scales nodes (and `ai-pool` for AI workloads)

## 🔁 CI / CD Pipeline

```
┌───────────┐  push   ┌───────────────────────────────────────────┐
│ Developer │────────▶│ GitHub Actions (matrix: backend/front/ai) │
└───────────┘         │                                             │
                      │  • lint   (ruff/black/eslint)               │
                      │  • test   (pytest/jest)                     │
                      │  • SAST   (bandit, eslint-security)         │
                      │  • SCA    (pip-audit, npm audit, trivy)     │
                      │  • build  (docker buildx multi-arch)        │
                      │  • sign   (cosign)                          │
                      │  • push   (GHCR / ECR)                      │
                      └─────────────┬───────────────────────────────┘
                                    │  image:tag
                                    ▼
                      ┌─────────────────────────────────┐
                      │  Argo CD (GitOps)               │
                      │  watches `infrastructure/k8s/`  │
                      │  syncs each env automatically   │
                      └────┬──────────────┬─────────────┘
                           │              │
                       dev/auto      prod/manual approval
                           │              │
                           ▼              ▼
                     EKS-dev          EKS-prod
```

### Deployment Strategy
- **dev** — auto-deploy on every merge to `main`
- **staging** — auto-deploy on every tag `v*.*.*-rc*`
- **prod** — manual promotion (Argo CD Sync after approval gate) on tag `v*.*.*`
- **Strategy** — Rolling update (zero downtime); canary via Argo Rollouts for high-risk changes

## 🧪 Database Migrations in CD

```
1. Build & push image
2. Run `manage.py migrate --plan` in a Job pod
3. Pause for human review (only on prod)
4. Run `manage.py migrate`
5. Roll forward Deployment
```
Failures auto-trigger rollback (`kubectl rollout undo`).

## 📊 Observability Stack

| Concern   | Tool                          |
| --------- | ----------------------------- |
| Metrics   | Prometheus + Grafana          |
| Logs      | Loki + Promtail (JSON logs)   |
| Traces    | Tempo + OpenTelemetry SDK     |
| Errors    | Sentry                        |
| Uptime    | UptimeRobot / Pingdom         |
| Dashboards| Grafana (provisioned via IaC) |
| Alerts    | Alertmanager → PagerDuty      |

### Golden-Signal Alerts
- API p95 latency > 1s for 5 min
- Error rate > 1% for 5 min
- Celery queue length > 500 for 10 min
- DB connections > 80% of pool
- Gemini call failure rate > 5%
- Disk usage > 80%

## 🗄️ Backup & Disaster Recovery

| Asset        | Backup                         | RPO   | RTO   |
| ------------ | ------------------------------ | ----- | ----- |
| PostgreSQL   | RDS automated + cross-region   | 5 min | 30 min|
| S3 (resumes) | Versioning + CRR               | 0     | 15 min|
| K8s state    | Velero daily snapshot          | 24 h  | 1 h   |
| Secrets      | Secrets Manager replicated     | 0     | 5 min |

DR drills run **quarterly**.

## 🌍 Networking

- **VPC** with public + private subnets across 3 AZs
- **Egress** through NAT gateway (single egress IP for allow-listing Gemini)
- **Private endpoints** for S3, ECR, Secrets Manager (no internet hop)
- **Pod Security Standards:** `restricted` profile in `app` namespace

## 💸 Cost Optimisation

- Spot instances for Celery `default` queue workers (graceful drain)
- On-demand for backend + AI workers
- Reserved instances for RDS once stable
- Lifecycle rule: resume files older than 2 years → Glacier
- Right-size monthly via Karpenter consolidation

## ✅ Production Readiness Checklist

- [ ] All secrets in Secrets Manager (no .env in prod)
- [ ] TLS A+ on SSL Labs
- [ ] All images < CVE-high
- [ ] Backup restore tested in last 90 days
- [ ] Runbooks for top-10 alerts in `docs/runbooks/`
- [ ] On-call rotation defined in PagerDuty
- [ ] Load test: 500 RPS sustained, p95 < 500ms
- [ ] Chaos test: kill 1 pod, kill 1 AZ — no user impact
- [ ] GDPR data export + deletion paths verified

---

🎉 **You've reached the end of the architecture docs.**

For implementation, head to [`backend/`](../backend), [`frontend/`](../frontend), and [`infrastructure/`](../infrastructure).

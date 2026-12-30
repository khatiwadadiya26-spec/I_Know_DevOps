# Project Report: Task Manager DevOps Platform

## What the project does

# Browser QA Recorder

## Why I built this

Because apparently knowing the theory isn't enough. Sometimes you just have to build something to prove you know what you're talking about.

This was a little side project I put together to experiment with Python, Playwright, Linux, Git, project structuring, and a few other things I've been learning along the way.

Nothing revolutionary, nothing particularly groundbreaking. Just me taking a bunch of tools and concepts, putting them together, and seeing what I could build.

The result? A Python-based browser recorder that monitors network requests, console errors, DOM issues, and potential security concerns while someone navigates a web application.

Was it necessary to build an entire tool for this? Probably not. Was it a good excuse to put my engineering knowledge to use? Absolutely.

**Tools and skills used in this project:**
A minimal task manager application used as a vehicle to demonstrate a complete,
real-world DevOps workflow from local development through CI/CD to Kubernetes
deployment with GitOps and observability.

Users can add, list, and delete tasks through a browser UI. The backend exposes
a REST API and Prometheus metrics. The entire lifecycle — build, test, scan,
push, deploy — is automated.

---

## Architecture

```
┌────────────────────────── Developer Laptop ──────────────────────────────┐
│                                                                           │
│   Browser ──HTTP:8080──► nginx:1.27 (frontend)                           │
│                              │                                            │
│                       fetch API calls                                     │
│                              │                                            │
│                     HTTP:8000 ▼                                           │
│               python:3.12 FastAPI (backend)                               │
│               /tasks  /health  /metrics                                   │
│                              │                                            │
│                    postgresql://  │                                       │
│                              ▼                                            │
│               postgres:16-alpine (db)                                     │
│               PersistentVolume: postgres_data                             │
│                                                                           │
│   (optional profile)                                                      │
│   Prometheus:9090 ◄─scrape /metrics─ backend                             │
│   Grafana:3000    ◄─query─ Prometheus                                    │
└───────────────────────────────────────────────────────────────────────────┘

                    CI/CD Pipeline (GitHub Actions)

   git push ──► secret-scan (Gitleaks)
            └── lint (flake8)
            └── test (pytest, 8 unit tests)
            └── build-push
                  ├── docker build + push backend → DockerHub :<sha>
                  ├── trivy scan backend (CRITICAL/HIGH → fail)
                  ├── docker build + push frontend → DockerHub :<sha>
                  └── trivy scan frontend
            └── helm-lint (helm lint helm-chart)
            └── update-deploy
                  └── sed image tag in deploy/helm-chart/values.yaml
                        └── git push → deploy repo

                    GitOps (Argo CD on kind)

   deploy repo ──► Argo CD watches ──► helm upgrade (auto-sync)
                                            └── Kubernetes (kind cluster)
                                                namespace: task-manager
                                                - backend Deployment  (RollingUpdate)
                                                - frontend Deployment
                                                - postgres StatefulSet
                                                - PVC, ConfigMap, Secret
                                                - Services (backend ClusterIP,
                                                            frontend NodePort:30080,
                                                            postgres ClusterIP)
```

---

## Repository map

```
devops-platform/
├── PROJECT_REPORT.md              This file
├── app/                           ← App repo (GitHub repo #1)
│   ├── README.md
│   ├── Makefile                   One-command setup
│   ├── docker-compose.yml
│   ├── .env.example               Template — never commit .env
│   ├── .github/
│   │   └── workflows/
│   │       └── ci-cd.yml          Full 6-job CI/CD pipeline
│   ├── backend/
│   │   ├── main.py                FastAPI CRUD + /health + /metrics
│   │   ├── requirements.txt       Pinned versions
│   │   ├── test_main.py           8 unit tests (mocked DB)
│   │   ├── Dockerfile             python:3.12-slim, uid 1000, healthcheck
│   │   └── .dockerignore
│   ├── frontend/
│   │   ├── index.html             Plain HTML/JS task UI
│   │   ├── nginx.conf             /health endpoint for probes
│   │   ├── Dockerfile             nginx:1.27-alpine, uid 1000, healthcheck
│   │   └── .dockerignore
│   └── monitoring/
│       ├── prometheus.yml         Scrape config (backend:8000/metrics)
│       └── grafana/provisioning/
│           ├── datasources/       Auto-configure Prometheus
│           └── dashboards/        Auto-load Task Manager Overview dashboard
└── deploy/                        ← Deploy repo (GitHub repo #2)
    ├── README.md
    ├── argocd-app.yaml            Argo CD Application CRD
    └── helm-chart/
        ├── Chart.yaml
        ├── values.yaml            Image tags + resource limits
        └── templates/
            ├── _helpers.tpl
            ├── configmap.yaml
            ├── secret.yaml        Values injected at deploy time only
            ├── postgres-pvc.yaml
            ├── postgres-deployment.yaml
            ├── postgres-service.yaml
            ├── backend-deployment.yaml  RollingUpdate, liveness + readiness
            ├── backend-service.yaml
            ├── frontend-deployment.yaml
            └── frontend-service.yaml    NodePort 30080
```

---

## Stage 1 — Application Code

**FastAPI backend (`app/backend/main.py`)**

- Lifespan-based startup (`@asynccontextmanager`) — the deprecated
  `@app.on_event("startup")` pattern was replaced.
- CRUD endpoints: `GET /tasks`, `POST /tasks`, `DELETE /tasks/{id}`, `GET /health`.
- Prometheus metrics auto-instrumented via `prometheus-fastapi-instrumentator`
  and exposed at `GET /metrics`.
- Database connection via `psycopg2`; schema created on startup if not present.
- All environment is read from `DATABASE_URL` env var — no hardcoded values.

**Nginx frontend (`app/frontend/`)**

- Single `index.html` using plain `fetch()` calls to the backend API.
- `nginx.conf` adds a `/health` location for Docker/Kubernetes probes.

---

## Stage 2 — Docker & Docker Compose

**Security decisions in Dockerfiles:**

- Both images run as a non-root user (UID 1000).
- Base images are version-pinned (`python:3.12-slim`, `nginx:1.27-alpine`,
  `postgres:16-alpine`). Note: pinned to major.minor; patch-level digest
  pinning (`@sha256:...`) was not applied to keep the files readable.
- `.dockerignore` excludes `__pycache__`, test files, and `.env*`.
- `HEALTHCHECK` on both images.

**Docker Compose:**

- No `version:` key (deprecated; removed to eliminate warning).
- PostgreSQL has a `healthcheck` using `pg_isready`; backend `depends_on` with
  `condition: service_healthy`.
- Persistent volume `postgres_data` for the database.
- Prometheus and Grafana added under `profiles: [observability]` so they do not
  start by default; `make observability` enables them.

---

## Stage 3 — GitHub Actions CI/CD

Six jobs run on every push to `main`:

| Job | Tool | Purpose |
|---|---|---|
| `secret-scan` | gitleaks/gitleaks-action@v2 | Block commits with leaked credentials |
| `lint` | flake8 7.0.0 | PEP 8, max line length 100 |
| `test` | pytest | 8 unit tests with mocked database |
| `build-push` | docker/build-push-action@v5 | Build both images, push tagged `:<sha>` |
| `build-push` | aquasecurity/trivy-action@0.24.0 | Fail on unfixed CRITICAL/HIGH CVEs |
| `helm-lint` | azure/setup-helm@v4 + helm lint | Validate Helm chart |
| `update-deploy` | git + sed | Patch `values.yaml` in deploy repo; triggers Argo CD sync |

All credentials (`DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`, `DEPLOY_REPO_TOKEN`,
`DEPLOY_REPO`) come from GitHub Secrets — zero hardcoded values in YAML.

---

## Stage 4 — Kubernetes Helm Chart

**What the chart creates in namespace `task-manager`:**

- `ConfigMap` — non-secret env vars (`POSTGRES_USER`, `POSTGRES_DB`)
- `Secret` — `POSTGRES_PASSWORD` and `DATABASE_URL`; values are injected via
  `helm --set` at install time; `required` function enforces they are not empty.
  No default password anywhere in the chart.
- `PersistentVolumeClaim` — 1 Gi for postgres data.
- `StatefulSet` (postgres) — `pg_isready` liveness + readiness probes.
- `Deployment` (backend) — `RollingUpdate` with `maxUnavailable: 0`;
  `/health` liveness + readiness probes; `runAsNonRoot: true`.
- `Deployment` (frontend) — `/health` probes; `runAsNonRoot: true`.
- Three `Service` resources — backend ClusterIP:8000, frontend NodePort:30080,
  postgres ClusterIP:5432.

**Resource limits:**

| Service | CPU request/limit | Memory request/limit |
|---|---|---|
| backend | 125m / 250m | 128Mi / 256Mi |
| frontend | 25m / 50m | 32Mi / 64Mi |
| postgres | 125m / 250m | 128Mi / 256Mi |

---

## Stage 5 — Argo CD

`deploy/argocd-app.yaml` creates an Argo CD `Application` that:

- Watches the deploy repo at the `helm-chart/` path.
- Syncs automatically (`automated.prune: true`, `selfHeal: true`).
- Creates the `task-manager` namespace if it does not exist.

When CI merges a commit, it patches `values.yaml` in the deploy repo. Argo CD
detects the change within ~3 minutes (default poll interval) and runs
`helm upgrade` automatically.

---

## How to run it end to end

### Local (Docker Compose)

```bash
cd devops-platform/app
make setup          # copies .env.example → .env  (edit password)
make up             # builds images, starts db + backend + frontend
# Frontend: http://localhost:8080
# API docs: http://localhost:8000/docs

make observability  # adds Prometheus + Grafana
# Grafana: http://localhost:3000
```

### Kubernetes (kind)

```bash
# 1. Create cluster
kind create cluster --name task-manager

# 2. Create namespace
kubectl create namespace task-manager

# 3. Install via Helm
helm upgrade --install task-manager ./deploy/helm-chart \
  --namespace task-manager \
  --set secrets.postgresPassword=mysecret \
  --set secrets.databaseUrl="postgresql://taskuser:mysecret@postgres:5432/taskdb"

# 4. Access the app
kubectl port-forward svc/frontend 8080:80 -n task-manager
```

### Rolling update & rollback

```bash
# Update image tag
helm upgrade task-manager ./deploy/helm-chart \
  --namespace task-manager \
  --set backend.image.tag=<new-sha> \
  --set secrets.postgresPassword=mysecret \
  --set secrets.databaseUrl="postgresql://taskuser:mysecret@postgres:5432/taskdb"

# Watch rollout
kubectl rollout status deployment/backend -n task-manager

# Rollback if needed
helm rollback task-manager -n task-manager
```

---

## Errors encountered and fixed

| Error | Root cause | Fix |
|---|---|---|
| `test_create_task_empty_title_rejected` failed with `psycopg2.OperationalError` | The test called `client.post(...)` once before the `patch()` context manager, hitting the real DB | Removed the unpatched call; test now always uses the mock |
| `docker compose config` warning: `version attribute is obsolete` | `version: "3.9"` key is deprecated in Compose V2 | Removed the `version:` key |
| Helm lint `INFO: icon is recommended` | Chart.yaml has no icon field | Expected informational; no icon required for local use |
| Prometheus metrics missing from app | Original `main.py` had no metrics instrumentation | Added `prometheus-fastapi-instrumentator` and wired it up in startup |
| `@app.on_event("startup")` deprecation warning | Deprecated in FastAPI 0.93+ | Replaced with `@asynccontextmanager` lifespan |

---

## Verified locally

| Check | Command | Result |
|---|---|---|
| Python syntax (main.py) | `python3 -m py_compile backend/main.py` | PASS |
| Python syntax (test_main.py) | `python3 -m py_compile backend/test_main.py` | PASS |
| All 8 unit tests | `pytest test_main.py -v` (Python 3.12 container) | 8 passed |
| Docker Compose syntax | `docker compose config` | PASS (no errors) |
| All YAML files (non-template) | `yaml.safe_load()` on each | 7/7 PASS |
| Helm lint | `helm lint helm-chart --set ...` | 1 chart, 0 failures |
| Helm template render | `helm template ...` | Renders cleanly |
| No hardcoded secrets | `grep` scan on all source files | PASS |
| Non-root user in Dockerfiles | `grep USER Dockerfile` | UID 1000 in both |
| Health checks in Dockerfiles | `grep HEALTHCHECK Dockerfile` | Present in both |

---

## Not tested (requires external service or account)

| Item | Why not tested |
|---|---|
| Docker image builds | Requires DockerHub credentials and registry push |
| GitHub Actions full run | Requires a real GitHub repository with Secrets configured |
| Trivy scan results | Requires pushed images in DockerHub registry |
| Gitleaks secret scan | Runs in GitHub Actions; tested against full git history |
| Argo CD auto-sync | Requires a running kind cluster with Argo CD installed |
| Grafana dashboard with live data | Requires running Compose stack with observability profile |
| kind cluster deployment | Requires kind + kubectl installed and cluster running |

---

## Limitations

1. **No TLS**: All traffic is plain HTTP. For production, use cert-manager +
   Let's Encrypt + an Ingress controller.

2. **Single replica postgres**: The StatefulSet runs one pod. For production use
   a managed database (RDS, CloudSQL) or a Postgres Operator (CloudNativePG).

3. **Image digest pinning**: Base images are pinned to `major.minor` tags, not
   `@sha256` digests. A tag can be updated silently. For reproducible builds use
   `FROM python:3.12-slim@sha256:<digest>`.

4. **No network policies**: Kubernetes pods can reach each other freely.
   Production should restrict backend→postgres with a `NetworkPolicy`.

5. **Secret injection**: Secrets are passed as `helm --set` flags. For
   production, use an external secret manager (HashiCorp Vault, AWS Secrets
   Manager) with the External Secrets Operator.

6. **Makefile tests use system Python**: `make test` requires Python 3.12 and
   pip installed. The Docker-based `pytest` run is the authoritative test
   environment.

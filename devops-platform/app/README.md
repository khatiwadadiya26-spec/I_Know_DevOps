# Task Manager

The app itself is simple — add tasks, delete tasks, done. The point is everything
built around it: a production-style DevOps platform running entirely on your laptop.
Docker, Kubernetes, a full CI/CD pipeline, GitOps with Argo CD, and live metrics in
Grafana. All the pieces talk to each other, and all of it starts with `make up`.

---

## How it's wired up

```
Browser
  │  HTTP :8080
  ▼
┌─────────────┐
│  frontend   │  nginx:1.27-alpine  (static HTML/JS)
│  :80        │
└──────┬──────┘
       │  HTTP :8000  (fetch API calls)
       ▼
┌─────────────┐
│  backend    │  python:3.12-slim / FastAPI + uvicorn
│  :8000      │  /tasks  /health  /metrics
└──────┬──────┘
       │  postgresql://
       ▼
┌─────────────┐
│  db         │  postgres:16-alpine
│  :5432      │  persistent volume: postgres_data
└─────────────┘

optional (--profile observability):
  Prometheus :9090  ←scrapes→  backend /metrics
  Grafana    :3000  ←queries→  Prometheus
```

---

## CI/CD pipeline

Every push to `main` runs through this automatically — no manual deployments,
no "it worked on my machine."

```
git push → GitHub Actions
  ├── secret-scan  (Gitleaks)       ← catches leaked credentials before they ship
  ├── lint         (flake8)         ← keeps the code clean
  ├── test         (pytest)         ← 8 unit tests, all green
  └── build-push
        ├── docker build + push backend  → DockerHub :<sha>
        ├── trivy scan backend image     ← CVE scan, not optional
        ├── docker build + push frontend → DockerHub :<sha>
        ├── trivy scan frontend image
        └── update-deploy → patches values.yaml in the deploy repo
                                    └── Argo CD picks it up and syncs
```

---

## Tech stack

| Layer | Technology |
|---|---|
| Backend | FastAPI 0.111, Python 3.12, psycopg2 |
| Frontend | Nginx 1.27, plain HTML/JS |
| Database | PostgreSQL 16 |
| Containers | Docker, Docker Compose |
| CI/CD | GitHub Actions |
| Registry | DockerHub |
| Kubernetes | kind (local), Helm 3 |
| GitOps | Argo CD |
| Observability | Prometheus, Grafana |
| Secret scan | Gitleaks |
| Vuln scan | Trivy |

---

## Running it

```bash
cd devops-platform/app

# 1. create your .env from the example and set a real password
make setup

# 2. start the whole stack
make up
# app     → http://localhost:8080
# API docs → http://localhost:8000/docs  (Swagger, auto-generated)

# 3. want live metrics too? one more command:
make observability
# Grafana → http://localhost:3000  (admin / admin on first login)
```

---

## Other make targets

```
make help          list everything available
make test          run the unit tests (no Docker needed)
make lint          run flake8
make logs          tail all container logs
make down          stop everything
make clean         remove containers, volumes, and local images
```

---

## What's in here

```
app/
├── Makefile                    entry point for all common tasks
├── docker-compose.yml          all services + optional observability profile
├── .env.example                copy to .env — never commit the real one
├── .github/
│   └── workflows/
│       └── ci-cd.yml           the full pipeline definition
├── backend/
│   ├── main.py                 FastAPI app — CRUD + /health + /metrics
│   ├── requirements.txt        pinned versions
│   ├── test_main.py            unit tests with a mocked DB
│   ├── Dockerfile              non-root user, HEALTHCHECK
│   └── .dockerignore
├── frontend/
│   ├── index.html              single-page UI, no framework
│   ├── nginx.conf              server block + /health endpoint
│   ├── Dockerfile              nginx:1.27-alpine, non-root
│   └── .dockerignore
└── monitoring/
    ├── prometheus.yml          scrape config
    └── grafana/
        └── provisioning/
            ├── datasources/    auto-wires Prometheus on startup
            └── dashboards/     auto-loads the Task Manager dashboard
```

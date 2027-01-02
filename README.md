# I_KNOW_DEVOPS

This whole project is a “show off” project to prove I know DevOps. I’ve used most of the DevOps tools a beginner should learn on.

A small task manager (add, list and delete tasks) used to practise the path from code to containers, CI/CD, Kubernetes, GitOps and monitoring.

## Status

| Part | State |
|---|---|
| Backend unit tests (8, database mocked) | Passing |
| Docker Compose and Helm chart | Configuration validated |
| Image builds and running the stack | Not yet verified |
| GitHub Actions, Trivy, Gitleaks | Written, not yet verified |
| Kubernetes, Argo CD, Prometheus, Grafana | Written, not yet verified |

## Stack

| Area | Tools |
|---|---|
| App | FastAPI, PostgreSQL 16, HTML/JavaScript, Nginx |
| Containers | Docker, Docker Compose |
| CI/CD | GitHub Actions, flake8, pytest, Trivy, Gitleaks |
| Kubernetes | Helm, kind, Argo CD |
| Monitoring | Prometheus, Grafana |

## Architecture

```mermaid
flowchart LR
  B[Browser] --> F[Nginx frontend]
  B --> A[FastAPI backend]
  A --> D[(PostgreSQL)]
  P[Prometheus] --> A
  G[Grafana] --> P
```

## Pipeline design

```mermaid
flowchart LR
  Push[Push to main] --> C[Secret scan, lint, tests]
  C --> I[Build, push and scan images]
  I --> U[Update tags in deploy repo]
  U --> Argo[Argo CD syncs]
```

Helm lint runs as a separate job.

## Run with Docker Compose

Needs Docker with Compose.

```bash
cd devops-platform/app
cp .env.example .env      # change the password in both places
docker compose up --build -d
```

- App: http://localhost:8080
- API docs: http://localhost:8000/docs

Add monitoring:

```bash
docker compose --profile observability up --build -d
```

Grafana is on http://localhost:3000 and Prometheus on http://localhost:9090.

## Run on Kubernetes (kind)

Needs kind, kubectl and Helm. Run from `devops-platform`.

```bash
kind create cluster --name task-manager
docker build -t task-manager-backend:local app/backend
docker build -t task-manager-frontend:local app/frontend
kind load docker-image task-manager-backend:local task-manager-frontend:local --name task-manager

kubectl create namespace task-manager
helm upgrade --install task-manager deploy/helm-chart -n task-manager \
  --set backend.image.repository=task-manager-backend,backend.image.tag=local \
  --set frontend.image.repository=task-manager-frontend,frontend.image.tag=local \
  --set secrets.postgresPassword=<password> \
  --set secrets.databaseUrl=postgresql://taskuser:<password>@postgres:5432/taskdb
```

The browser calls the API on `localhost:8000`, so forward both services, each in its own terminal:

```bash
kubectl port-forward svc/frontend 8080:80 -n task-manager
kubectl port-forward svc/backend 8000:8000 -n task-manager
```

## Tests

```bash
cd devops-platform/app
make test
```

## Layout

```text
devops-platform/
├── app/          source code, Dockerfiles, Compose, workflow, monitoring
├── deploy/       Helm chart and Argo CD application
├── docs/         runbook and screenshot list
└── PROJECT_REPORT.md
```

## Known limitations

- GitHub only runs workflows from `.github/workflows` at the repository root. Here it sits under `devops-platform/app`, so that folder needs to be its own repository.
- The CI pipeline needs these GitHub Secrets: `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`, `DEPLOY_REPO`, `DEPLOY_REPO_TOKEN`.
- The repository URL in `argocd-app.yaml` and the image names in `values.yaml` are placeholders.
- The chart requires the database password at install time, which Argo CD does not yet supply, so its sync will fail until secrets are handled separately.
- No TLS or network policies, and PostgreSQL runs as a single replica.

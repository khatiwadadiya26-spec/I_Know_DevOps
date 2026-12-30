# Screenshots to Capture

Take these screenshots after completing each stage and save them in this folder.

---

## 1. App running locally (Docker Compose)

**File:** `01-app-running.png`

Steps:
```bash
cd devops-platform/app
make up
# wait ~30 seconds for all services to become healthy
open http://localhost:8080
```

Capture: browser showing the Task Manager UI with at least two tasks added.

---

## 2. CI pipeline passing (GitHub Actions)

**File:** `02-ci-pipeline-passing.png`

Steps:
1. Push a commit to main on the app repo.
2. Navigate to the repo → Actions tab → most recent workflow run.
3. Wait for all jobs (secret-scan, lint, test, build-push, helm-lint, update-deploy) to show green.

Capture: the workflow run page with all jobs showing a green checkmark.

---

## 3. Trivy vulnerability scan result

**File:** `03-trivy-scan.png`

Capture: the "Scan backend image" step expanded in GitHub Actions, showing the scan table (ideally "No CRITICAL/HIGH found" or the list of findings).

---

## 4. Argo CD synced

**File:** `04-argocd-synced.png`

Steps:
```bash
# Install Argo CD on kind cluster (see deploy/README.md)
kubectl port-forward svc/argocd-server -n argocd 8080:443
open https://localhost:8080
```

Capture: Argo CD UI showing the `task-manager` Application with status **Synced / Healthy**, green trees for all resources.

---

## 5. Grafana dashboard

**File:** `05-grafana-dashboard.png`

Steps:
```bash
make observability
open http://localhost:3000
# Login: admin / <GRAFANA_PASSWORD from .env>
# Navigate to Dashboards → Task Manager → Task Manager Overview
```

Capture: the "Task Manager Overview" dashboard showing request rate and latency panels with live data (send a few requests first: `curl http://localhost:8000/tasks`).

---

## 6. Rolling update in progress

**File:** `06-rolling-update.png`

Steps:
```bash
kubectl set image deployment/backend backend=<image>:<new-sha> -n task-manager
kubectl get pods -n task-manager -w
```

Capture: the terminal showing old pod Terminating and new pod Running simultaneously.

---

## 7. Successful rollback

**File:** `07-rollback.png`

Steps:
```bash
kubectl rollout undo deployment/backend -n task-manager
kubectl rollout status deployment/backend -n task-manager
kubectl get pods -n task-manager
```

Capture: terminal output showing `deployment "backend" successfully rolled out`.

# Runbook: Failed Deployment & Rollback

## Symptoms

- Argo CD shows Application status **Degraded** or **OutOfSync**
- Backend pods stuck in `CrashLoopBackOff` or `ImagePullBackOff`
- Readiness probe failures (pod restarts, traffic not reaching new pods)

---

## 1. Identify the problem

```bash
# Check pod status
kubectl get pods -n task-manager

# Describe a crashing pod
kubectl describe pod -n task-manager <pod-name>

# Tail logs of a crashing pod
kubectl logs -n task-manager <pod-name> --previous
```

**Common causes:**

| Symptom | Likely cause |
|---|---|
| `ImagePullBackOff` | Wrong image tag or DockerHub credentials expired |
| `CrashLoopBackOff` + DB connection refused | Secret `DATABASE_URL` wrong or postgres not ready |
| Readiness probe failing | App started but `/health` returns non-200 (migration issue, env var missing) |

---

## 2. Halt the rollout (if still in progress)

```bash
kubectl rollout pause deployment/backend -n task-manager
```

---

## 3. Roll back to the previous working version

**Option A — kubectl rollback (immediate)**

```bash
# See rollout history
kubectl rollout history deployment/backend -n task-manager

# Roll back to the previous revision
kubectl rollout undo deployment/backend -n task-manager

# Verify pods come up healthy
kubectl rollout status deployment/backend -n task-manager
```

**Option B — Helm rollback**

```bash
helm history task-manager -n task-manager
helm rollback task-manager <REVISION_NUMBER> -n task-manager
```

**Option C — Revert image tag in values.yaml and push (triggers Argo CD re-sync)**

```bash
# In the deploy repo:
git revert HEAD
git push
# Argo CD picks up the change and syncs back to the previous tag automatically.
```

---

## 4. Verify recovery

```bash
kubectl get pods -n task-manager          # all Running
kubectl rollout status deployment/backend -n task-manager
curl http://localhost:30080               # frontend responds
curl http://<node-ip>:8000/health         # {"status":"ok"}
```

---

## 5. Post-mortem

1. Find the bad commit SHA: `git log --oneline -5` on the app repo.
2. Check CI for the Trivy scan result — did a vulnerability block the push or slip through?
3. Update the Helm chart or image, re-run CI, and confirm the new tag deploys cleanly.
4. Document root cause and add a test to prevent recurrence.

---

## Rolling update strategy (reference)

The backend Deployment uses:

```yaml
strategy:
  type: RollingUpdate
  rollingUpdate:
    maxSurge: 1
    maxUnavailable: 0
```

This means: bring up one new pod before removing the old one — zero downtime as long as the new pod passes readiness.

To simulate a rolling update:

```bash
# Update the image tag
kubectl set image deployment/backend backend=yourdockerhubuser/task-manager-backend:<new-sha> -n task-manager
kubectl rollout status deployment/backend -n task-manager
```

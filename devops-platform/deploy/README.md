# Task Manager — Deploy

Helm chart and Argo CD Application for deploying the Task Manager on a local kind cluster.

---

## Prerequisites

```bash
# Install kind
curl -Lo ./kind https://kind.sigs.k8s.io/dl/v0.23.0/kind-linux-amd64
chmod +x ./kind && sudo mv ./kind /usr/local/bin/kind

# Install kubectl
curl -LO "https://dl.k8s.io/release/$(curl -sL https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
chmod +x kubectl && sudo mv kubectl /usr/local/bin/

# Install Helm
curl https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash

# Install Argo CD CLI (optional)
curl -sSL -o argocd https://github.com/argoproj/argo-cd/releases/latest/download/argocd-linux-amd64
chmod +x argocd && sudo mv argocd /usr/local/bin/
```

---

## 1. Create a kind cluster

```bash
kind create cluster --name task-manager
kubectl cluster-info --context kind-task-manager
```

---

## 2. Create namespace

```bash
kubectl create namespace task-manager
```

---

## 3. Deploy with Helm (manual / no Argo CD)

Secrets are never stored in values.yaml. Pass them at install time:

```bash
helm upgrade --install task-manager ./helm-chart \
  --namespace task-manager \
  --set secrets.postgresPassword=mysecretpassword \
  --set secrets.databaseUrl="postgresql://taskuser:mysecretpassword@postgres:5432/taskdb"
```

Verify:
```bash
kubectl get pods -n task-manager
kubectl rollout status deployment/backend -n task-manager
```

Access the app:
```bash
# kind does not expose NodePorts directly — use port-forward or the instructions below
kubectl port-forward svc/frontend 8080:80 -n task-manager
# Open http://localhost:8080
```

---

## 4. Rolling update

```bash
helm upgrade task-manager ./helm-chart \
  --namespace task-manager \
  --set backend.image.tag=<new-sha> \
  --set secrets.postgresPassword=mysecretpassword \
  --set secrets.databaseUrl="postgresql://taskuser:mysecretpassword@postgres:5432/taskdb"

kubectl rollout status deployment/backend -n task-manager
```

---

## 5. Rollback

```bash
helm rollback task-manager -n task-manager
# or to a specific revision:
helm rollback task-manager 1 -n task-manager
```

---

## 6. Install Argo CD

```bash
kubectl create namespace argocd
kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml

# Wait for Argo CD to be ready
kubectl rollout status deployment/argocd-server -n argocd

# Get the initial admin password
kubectl get secret argocd-initial-admin-secret -n argocd \
  -o jsonpath="{.data.password}" | base64 -d && echo

# Port-forward the UI
kubectl port-forward svc/argocd-server -n argocd 8081:443
# Open https://localhost:8081  (accept the self-signed cert)
# Login: admin / <password from above>
```

---

## 7. Apply the Argo CD Application

First edit `argocd-app.yaml` and replace `YOUR_ORG` with your GitHub organisation/username, then:

```bash
kubectl apply -f argocd-app.yaml
```

Argo CD will clone the deploy repo and sync the Helm chart automatically. Because `syncPolicy.automated` is enabled with `selfHeal: true`, any manual change to the cluster will be reverted within seconds.

To watch sync status:
```bash
argocd app get task-manager
argocd app sync task-manager   # force immediate sync
```

---

## Repository map

```
deploy/
├── argocd-app.yaml             Argo CD Application CRD
└── helm-chart/
    ├── Chart.yaml
    ├── values.yaml             Image tags (updated by CI), resource limits
    └── templates/
        ├── _helpers.tpl
        ├── configmap.yaml      Non-secret env vars
        ├── secret.yaml         Secrets — values injected at deploy time
        ├── postgres-pvc.yaml
        ├── postgres-deployment.yaml  (StatefulSet)
        ├── postgres-service.yaml
        ├── backend-deployment.yaml   (RollingUpdate, liveness + readiness)
        ├── backend-service.yaml
        ├── frontend-deployment.yaml
        └── frontend-service.yaml     (NodePort 30080)
```

# AI Email Generator

AI-powered Email Generator using Streamlit and pluggable LLM backends (OpenAI, Cohere, Hugging Face).

**Key features**
- Streamlit UI for quick email drafts
- Pluggable LLM providers (`openai`, `cohere`, `hf`)
- Docker-ready, with CI and tests scaffolded
- Placeholder env variables and deployment notes for AWS

**Quickstart (local)**

1. Copy env example and set keys:

```powershell
copy .env.example .env
# edit .env and set your API keys
```

2. Create virtualenv and install:

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1; pip install -r requirements.txt
```

3. Run Streamlit:

```powershell
streamlit run streamlit_app.py
```

**Docker**

Build and run:

```powershell
docker build -t ai-email-generator .
# run with environment variables set
docker run -p 8501:8501 -e OPENAI_API_KEY="your_key" ai-email-generator
```

Or use `docker-compose`:

```powershell
docker-compose up --build
```

**AWS Deployment (options & placeholders)**
- ECR + ECS (Fargate): Build the Docker image, push to ECR, and create an ECS task/service. Use environment variables (secrets) for API keys in task definition.
- AWS Elastic Beanstalk: Deploy the Docker image with a `Dockerrun.aws.json` file that points to the ECR image.

This repo intentionally includes placeholders and secure-by-design recommendations:
- Store secrets in AWS Secrets Manager or Parameter Store and mount as env variables in ECS.
- Use least-privilege IAM roles for ECS tasks.

**CI**
A sample GitHub Actions workflow runs linting and tests (see `.github/workflows/ci.yml`).

**Extending providers**
Add new provider code in `app/llm.py` and expose model options in `streamlit_app.py`.

**License & security**
This scaffold is provided as-is. Do not commit keys to VCS. Rotate API keys regularly.

**Metrics**
The app can expose Prometheus metrics to monitor cache hit/miss, retry counts, request rates, and latency. Set `METRICS_ENABLED=true` and `METRICS_PORT=8000` (or another port) to enable the metrics HTTP server. Metrics are optional and the app will run without `prometheus_client` installed.

**Monitoring example**
You can run Prometheus locally to scrape the app metrics. The repository includes example files under `monitoring/`:

- `monitoring/prometheus.yml`: Prometheus scrape configuration that targets the `email-generator` service.
- `monitoring/alert_rules.yml`: Example alert rules (high retry rate, high latency).
- `.github/workflows/metrics-integration.yml`: A GitHub Actions job that builds the app image, starts Prometheus, queries a metric, and uploads the result as an artifact (useful for CI verification).

Quick local test using Docker (example):

```powershell
# Build the app image
docker build -t ai-email-generator .

# Create a network and run the app (exposes metrics on port 8000 inside network)
docker network create metrics-net || true
docker run -d --name email-generator --network metrics-net -e METRICS_ENABLED=true -e METRICS_PORT=8000 ai-email-generator:latest

# Run Prometheus with the repo config mounted
docker run -d --name prometheus --network metrics-net -p 9090:9090 -v %CD%/monitoring/prometheus.yml:/etc/prometheus/prometheus.yml prom/prometheus:latest

# Visit http://localhost:9090 and run a query such as `llm_requests_total` or `llm_retries_total`

# Tear down
docker rm -f prometheus email-generator || true
docker network rm metrics-net || true
```

For production: attach Prometheus to your orchestration (Kubernetes serviceMonitor, or scrape via service discovery). Use Alertmanager + Grafana to visualize and notify on `HighLLMRetryRate` or `HighLLMRequestLatency`.

Kubernetes manifests
--------------------
This repo includes example Kubernetes manifests under the `k8s/` directory to deploy the app and expose metrics for Prometheus Operator:

- `k8s/namespace.yaml` — creates the `email-generator` namespace
- `k8s/deployment.yaml` — `Deployment` manifest (replace the `image` placeholder with your registry/image:tag)
- `k8s/service.yaml` — `Service` exposing app HTTP and metrics ports
- `k8s/servicemonitor.yaml` — `ServiceMonitor` for Prometheus Operator to scrape `/metrics` on the `metrics` port

Apply the manifests (example):

```bash
# Create namespace and deploy
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml

# Ensure Prometheus Operator is installed in your cluster, then apply the ServiceMonitor
kubectl apply -f k8s/servicemonitor.yaml
```

Notes:
- The `ServiceMonitor` is meant for clusters running the Prometheus Operator. If you use a different Prometheus setup, adapt `prometheus.yml`'s discovery accordingly.
- Replace `ghcr.io/<OWNER>/ai-email-generator:latest` in `k8s/deployment.yaml` with the image location you build/push from CI.

Secrets and configuration in Kubernetes
-------------------------------------
For security, API keys and other sensitive values should be stored in a Kubernetes `Secret`. Non-sensitive defaults can live in a `ConfigMap`.

Example commands to create the resources (replace placeholders):

```bash
# Create namespace
kubectl apply -f k8s/namespace.yaml

# Create Secret (replace values or use --from-file)
kubectl create secret generic email-generator-secrets \
	--from-literal=OPENAI_API_KEY="$OPENAI_API_KEY" \
	--from-literal=COHERE_API_KEY="$COHERE_API_KEY" \
	--from-literal=HF_API_KEY="$HF_API_KEY" \
	--namespace email-generator

# Create ConfigMap (or apply the provided manifest)
kubectl apply -f k8s/configmap.yaml

# Deploy the app and service
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml

# Then apply ServiceMonitor (requires Prometheus Operator)
kubectl apply -f k8s/servicemonitor.yaml
```

Do NOT commit real keys to Git; use CI/CD secrets or a vault (AWS Secrets Manager, HashiCorp Vault) to inject credentials during deployment.


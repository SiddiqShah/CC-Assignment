# Task Manager — End-to-End DevOps Deployment on Microsoft Azure

A simple **Task Management System** built with **Python + Flask**, used to demonstrate a complete DevOps
workflow: Git/GitHub collaboration → Docker → two independent CI/CD pipelines (**Jenkins** and
**GitHub Actions**) → **Azure App Service** → monitoring.

| Item | Link |
|---|---|
| Live app (Azure) | `https://<your-webapp-name>.azurewebsites.net` |
| Docker Hub image | `https://hub.docker.com/r/<dockerhub-user>/taskmanager` |
| Health endpoint | `https://<your-webapp-name>.azurewebsites.net/health` |

## Features (functional modules)

1. **Dashboard** – totals by status, completion %, open high‑priority tasks, recent tasks.
2. **Tasks** – create, edit, delete, change status (To do / In progress / Done), priority, due date, filter by status and category.
3. **Categories** – create/delete colour‑coded categories; deleting a category keeps its tasks.
4. **Health check** – `GET /health` returns JSON (`status`, `database`, `version`, `environment`), used by the pipelines and Azure.

The running version (image tag) is shown in the page footer, so you can see which pipeline deployed it.

## Technologies

| Category | Technology |
|---|---|
| Language / framework | Python 3.12, Flask 3, Jinja2 templates |
| Database | SQLite (Python built‑in `sqlite3`) |
| Production server | Gunicorn |
| Testing / linting | pytest, flake8 |
| Version control | Git, GitHub (Issues, PRs, Projects) |
| Containers | Docker, Docker Hub |
| CI/CD 1 | Jenkins (`Jenkinsfile`) |
| CI/CD 2 | GitHub Actions (`.github/workflows/ci.yml`, `cd.yml`) |
| Cloud | Microsoft Azure App Service (Linux, Web App for Containers) |
| Monitoring | Azure Monitor, App Service logs, health check, availability test |

## Project structure

```
app/                  Flask application (one file per module)
  __init__.py         app factory, config from environment variables
  db.py               SQLite schema and helpers
  dashboard.py        Dashboard module
  tasks.py            Tasks module
  categories.py       Categories module
  health.py           /health endpoint
  templates/, static/ HTML and CSS
tests/test_app.py     automated tests (15)
Dockerfile            container image definition
docker-compose.yml    run the app locally in Docker
Jenkinsfile           Jenkins CI/CD pipeline (8 stages)
jenkins/              Dockerfile + compose file to run Jenkins locally
.github/workflows/    GitHub Actions CI and CD workflows
scripts/azure-setup.sh  one-time Azure infrastructure setup
docs/                 setup guide, diagrams, report, contributions
```

## Run locally (without Docker)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate     Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
python run.py                 # http://localhost:5000
pytest -v                     # run the tests
flake8 app tests              # lint
```

## Run with Docker

```bash
docker build -t taskmanager:local --build-arg APP_VERSION=local .
docker run -d --name taskmanager -p 8000:8000 -e SECRET_KEY=change-me taskmanager:local
# open http://localhost:8000
docker logs -f taskmanager
docker stop taskmanager && docker rm taskmanager
```

or simply `docker compose up --build`.

## Configuration (environment variables)

| Variable | Default | Purpose |
|---|---|---|
| `PORT` | `8000` (container) | port Gunicorn listens on |
| `SECRET_KEY` | dev value | Flask session signing key — set a real one in Azure |
| `APP_ENV` | `development` / `production` | shown in footer and `/health` |
| `APP_VERSION` | set at build time | image tag, shown in footer and `/health` |
| `DATABASE_PATH` | `/app/data/tasks.db` | SQLite file (Azure uses `/home/data/tasks.db`, persistent) |

## CI/CD pipelines

Both pipelines deploy the **same image** to the **same Azure App Service**.

**Jenkins** (`Jenkinsfile`): Checkout → Install Dependencies → Build/Validate → Test → Docker Build →
Publish Image → Deploy to Azure → Verify. Triggered by GitHub webhook (or SCM polling).
Run with parameter `ROLLBACK_TAG` to redeploy a known-good image.

**GitHub Actions**: `ci.yml` (on every push / PR: lint, test, Docker build + smoke test) →
`cd.yml` (after CI passes on `main`: build & push image, OIDC login to Azure, deploy, verify).
Run `cd.yml` manually with `rollback_tag` to redeploy a known-good image.

Secrets are **never** stored in this repository — they live in Jenkins Credentials and GitHub Secrets.
See [docs/SETUP_GUIDE.md](docs/SETUP_GUIDE.md) for the full step-by-step setup and
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for diagrams.

## Team

See [docs/CONTRIBUTIONS.md](docs/CONTRIBUTIONS.md).

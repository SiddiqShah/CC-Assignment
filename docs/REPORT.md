# Technical Project Report
## End-to-End Web Application Deployment Using DevOps and Microsoft Azure

**Course:** Cloud Computing  **Group:** ____  **Members:** ____, ____, ____, ____

| Deliverable | Value |
|---|---|
| GitHub repository | https://github.com/<gh-user>/taskmanager |
| Docker Hub image | https://hub.docker.com/r/<dh-user>/taskmanager |
| Public Azure URL | https://<webapp>.azurewebsites.net |

---

## 1. Introduction
The goal of this project is to take a web application from a developer's laptop to a public cloud
using automated DevOps practices. We built a small Task Management System and deployed it to
Microsoft Azure App Service through two independent CI/CD pipelines — Jenkins and GitHub Actions —
both producing a Docker image on Docker Hub and deploying it to the same Azure Web App.

## 2. The application
**Task Manager** is a Python 3.12 / Flask 3 web application with a SQLite database and server-rendered
HTML pages. It has four modules:

| Module | Functionality |
|---|---|
| Dashboard | totals per status, completion percentage, open high-priority tasks, five most recent tasks |
| Tasks | create, edit, delete, change status, priority, due date, filter by status / category, input validation |
| Categories | create / delete colour-coded categories; deleting a category un-assigns its tasks |
| Health | `GET /health` JSON endpoint reporting database status and deployed version |

All configuration (secret key, database path, port, version) is read from environment variables, following
the Twelve-Factor App principle, so the same image runs locally, in CI and on Azure. In production the
app is served by Gunicorn. 15 automated pytest tests cover all modules.

## 3. System architecture
*(Insert diagram 1 from docs/ARCHITECTURE.md)*

Developers push code to GitHub. A push to `main` triggers both Jenkins (via webhook) and GitHub Actions.
Each pipeline tests the code, builds a Docker image, pushes it to Docker Hub with a unique tag
(`jenkins-<build>-<sha>` or `gha-<run>-<sha>`), then instructs Azure App Service to run that tag.
App Service pulls the image from Docker Hub and runs it on a Linux App Service Plan. The SQLite file is
stored on App Service's persistent `/home` storage. Azure Monitor collects logs and metrics.

## 4. Version control and collaboration
- Git branching model: `main` is always deployable; work happens on `feature/*` branches.
- Every change goes through a Pull Request reviewed by another member; the `CI` workflow runs on each PR.
- Issues were created for each task and tracked on a GitHub Projects board.
- A merge conflict was simulated (two branches editing the brand name in `base.html`) and resolved manually.

*(Screenshots: commit graph, PR with review, Issues, Project board, conflict resolution)*

## 5. Containerisation with Docker
**Docker architecture:** the Docker *client* (CLI) sends commands to the Docker *daemon* (engine), which
builds images from a Dockerfile, stores them locally, runs them as containers and pushes/pulls them to a
*registry* (Docker Hub).

**VMs vs containers:** a VM runs a full guest OS on a hypervisor; a container shares the host's kernel
and isolates only the process, so it is much smaller and starts in seconds.

**Our Dockerfile:** `python:3.12-slim` base → install `requirements.txt` first (layer caching) → copy
the `app` package → create a non-root user → expose port 8000 → `HEALTHCHECK` on `/health` →
start Gunicorn. The version is injected with `--build-arg APP_VERSION`. A `.dockerignore` keeps tests,
docs and `.git` out of the image.

## 6. Jenkins CI/CD pipeline
*(Insert diagram 2)*

Jenkins runs as a Docker container (`jenkins/Dockerfile`) that includes Python, the Docker CLI and the
Azure CLI; the host's Docker socket is mounted so Jenkins can build images. The job is a **Pipeline**
project reading `Jenkinsfile` from Git (pipeline-as-code), unlike a **Freestyle** project which is
configured through the UI. The controller schedules and runs the builds; agents could be added on port 50000.

| Stage | What happens |
|---|---|
| 1 Checkout | clone the commit, compute image tag |
| 2 Install Dependencies | create virtualenv, `pip install -r requirements-dev.txt` |
| 3 Build / Validate | flake8, `compileall`, start the app factory |
| 4 Test | pytest with JUnit report published in Jenkins |
| 5 Docker Build | build image tagged `jenkins-N-sha` and `latest` |
| 6 Publish | `docker login` with credentials, push both tags |
| 7 Deploy | `az login` as service principal, `az webapp config container set`, restart |
| 8 Verify | poll `/health` until it reports the new version |

Credentials (`dockerhub-creds`, `azure-sp`, tenant and subscription IDs) are stored in Jenkins Credentials
and injected with `withCredentials`, so they are masked in logs and never appear in Git. A GitHub webhook
triggers the job on push (`githubPush()`), with `pollSCM` as a fallback. The `ROLLBACK_TAG` parameter
skips build/test and redeploys an existing image.

## 7. GitHub Actions CI/CD pipeline
*(Insert diagram 3)*

GitHub Actions workflows are YAML files in `.github/workflows`. A *workflow* is triggered by *events*
and contains *jobs*; each job runs on a *runner* (we use GitHub-hosted `ubuntu-latest`) and consists of
*steps* that run shell commands or reusable *actions*.

- **`ci.yml`** — triggered on every push and every PR to `main`. Job `test`: checkout, set up Python,
  install deps, flake8, pytest. Job `docker-build` (needs `test`): build the image, run it, curl `/health`.
- **`cd.yml`** — triggered by `workflow_run` when CI succeeds on `main` (and manually for rollbacks).
  Job `build-and-push`: login to Docker Hub with a token secret, build & push `gha-N-sha`. Job `deploy`
  (environment `production`): `azure/login` using **OpenID Connect** — GitHub issues a short-lived token
  that Azure trusts through a federated credential, so no Azure secret is stored — then update the Web App
  image, restart and verify `/health`.

## 8. Azure infrastructure
Created with `scripts/azure-setup.sh` in Azure Cloud Shell:

| Resource | Purpose |
|---|---|
| Resource group `rg-taskmanager` | container for all project resources |
| App Service Plan (Linux, B1) | compute that hosts the web app |
| Web App for Containers | runs our Docker image, public HTTPS URL |
| App settings | `WEBSITES_PORT=8000`, `SECRET_KEY`, `APP_ENV`, `DATABASE_PATH` (env variables) |
| Service principal (Contributor on RG) | Jenkins authentication |
| App registration + federated credential | GitHub Actions OIDC authentication |

**Hosting options considered:** Azure VM (full control, but we manage OS, Docker, patching, networking),
App Service (PaaS, managed HTTPS, scaling, logs, deployment slots), Azure Container Apps / AKS (more suited
to microservices). We chose **App Service** because it runs a single container with minimal operations work.
**Networking:** the app is publicly reachable on `https://<webapp>.azurewebsites.net` (HTTPS-only enabled);
App Service handles TLS termination and forwards traffic to container port 8000.

## 9. Deployment testing and troubleshooting
| Scenario | What we did | Result |
|---|---|---|
| A. Successful deployment | changed dashboard heading, pushed | both pipelines green, change visible on Azure |
| B. Failed build | changed expected status in `test_health` to 201 | Test stage failed, nothing deployed; fixed and re-ran |
| C. New release | added feature ____ via PR | merged → auto-deployed → visible on Azure |
| D. Recovery | deployed a broken image / identified failure via Verify stage and Log stream | redeployed previous tag with `ROLLBACK_TAG` / `rollback_tag`; `/health` OK |

*(Screenshots for each)*

## 10. Monitoring and maintenance
- **Log stream / `az webapp log tail`** — Gunicorn access and error logs from the container.
- **Deployment logs** — Deployment Center logs and container start-up logs ("Diagnose and solve problems").
- **Metrics (Azure Monitor)** — requests, response time, HTTP 5xx, CPU/memory.
- **Health check** — App Service pings `/health` and replaces unhealthy instances.
- **Availability test** — Application Insights standard test calling `/health` every 5 minutes; alert on failure.
- Common errors: wrong port, missing image tag, private image without credentials, app crash on start,
  expired service principal secret, OIDC subject mismatch.

## 11. Jenkins vs GitHub Actions
| Aspect | Jenkins | GitHub Actions |
|---|---|---|
| Hosting | self-hosted (we run and maintain the server) | SaaS, GitHub-hosted runners |
| Config | Groovy `Jenkinsfile` | YAML workflows |
| Trigger | webhook (needs public URL) / polling | native GitHub events (push, PR, manual) |
| Plugins / reuse | 1,800+ plugins | Marketplace actions |
| Secrets | Jenkins Credentials store | GitHub Secrets + OIDC |
| Azure auth | service principal + secret | OIDC federated credential (no secret) |
| Cost | own infrastructure | free minutes for public repos |
| Best for | on-prem, complex/legacy, any SCM | projects already on GitHub |

## 12. Security practices
No credentials in Git (`.gitignore` for `.env`); Jenkins Credentials and GitHub Secrets; OIDC for Actions;
service principals scoped to one resource group; Docker Hub access token instead of password; non-root
container user; HTTPS-only.

## 13. Conclusion
____ (what you learned, challenges faced, e.g. exposing Jenkins for webhooks, OIDC subject configuration)

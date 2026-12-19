# Step-by-Step Setup Guide

Follow this in order. Each section matches a step in the assignment PDF.
📸 = take a screenshot for the submission.

**Accounts you need:** GitHub, Docker Hub, Azure (Azure for Students works).
**Software to install on your PC:** Git (installed), Python 3.12 (installed),
[Docker Desktop](https://www.docker.com/products/docker-desktop/), optionally
[GitHub CLI](https://cli.github.com/) and [ngrok](https://ngrok.com/) (for the Jenkins webhook).

Throughout this guide replace:
`<gh-user>` = GitHub username · `<dh-user>` = Docker Hub username · `<webapp>` = Azure Web App name.

---

## Step 1 — Run and test the app locally

```powershell
cd "D:\CC Assignment"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
pytest -v
python run.py
```
Open http://localhost:5000, add a few tasks and categories. 📸 app + test output.

---

## Step 2 — Create the GitHub repository

1. On GitHub: **New repository** → name `taskmanager` → Public → **do not** add a README (we have one).
2. **Settings → Collaborators** → add every team member.
3. **Settings → General → Features** → make sure Issues and Projects are on.

## Step 3 — Git version control (demonstrate all 12 commands)

**Person A** (repository owner):
```bash
git init                                  # 1. create local repo
git status                                # 11. see untracked files
git add .                                 # 3. stage
git commit -m "Initial commit: Flask Task Manager app"   # 4. commit
git branch -M main                        # 8. rename branch to main
git remote add origin https://github.com/<gh-user>/taskmanager.git
git push -u origin main                   # 5. push
git log --oneline                         # 12. history
```

**Persons B, C, D** (team members):
```bash
git clone https://github.com/<gh-user>/taskmanager.git   # 2. clone
cd taskmanager
git switch -c feature/<something>         # 9. new branch (or: git checkout -b ...)
# ...edit code...
git add . && git commit -m "Add <something>"
git push -u origin feature/<something>
```
Then open a **Pull Request** on GitHub, ask a teammate to **review → Approve**, then **Merge**.

Keep your local main up to date:
```bash
git switch main
git fetch origin                          # 7. download without merging
git pull                                  # 6. fetch + merge
git merge feature/xyz                     # 10. merge a branch locally
```

### Simulated merge conflict (required)
```bash
git switch main && git pull
git switch -c conflict-a
# edit app/templates/base.html: change the brand text to "Task Manager Pro"
git commit -am "Rename brand to Task Manager Pro"
git switch main
git switch -c conflict-b
# edit the SAME line: change it to "Team Task Board"
git commit -am "Rename brand to Team Task Board"
git switch main
git merge conflict-a                      # works
git merge conflict-b                      # CONFLICT!
git status                                # shows both modified
# open base.html, keep one version, delete the <<<<<<< ======= >>>>>>> markers
git add app/templates/base.html
git commit -m "Resolve merge conflict in brand name"
git push
```
📸 the conflict markers, `git status`, and the resolved commit in `git log --graph --oneline`.

Suggested feature ideas for teammates' branches/PRs (each one = an Issue + branch + PR):
- "Search tasks by title" (add a `q` filter in `tasks.py`)
- "Show overdue tasks in red on the dashboard"
- "Add task count per category on dashboard"
- "Add favicon / improve styling"

---

## Step 4 — GitHub collaboration

1. **Issues → New issue** for each piece of work (e.g. "Write Dockerfile", "Set up Jenkins",
   "Create GitHub Actions workflow", "Azure setup", "Search feature"). Assign each to a member.
2. **Projects → New project → Board**. Add all the issues; columns *Todo / In Progress / Done*.
3. Each member works on a `feature/...` branch, opens a PR containing `Closes #<issue>`,
   another member **reviews** (leave at least one comment) and approves, then merge.
4. Optional: **Settings → Branches → Add rule** for `main`: require a PR + 1 approval + the `CI` checks.
📸 Issues list, Project board, a reviewed PR.

---

## Step 5 — Docker

Install Docker Desktop, then:
```bash
docker version                                         # client + server (engine) = architecture
docker build -t <dh-user>/taskmanager:v1 --build-arg APP_VERSION=v1 .
docker images
docker run -d --name tm -p 8000:8000 -e SECRET_KEY=abc -e APP_ENV=docker <dh-user>/taskmanager:v1
# open http://localhost:8000  (footer shows "v1 · docker")
docker ps
docker logs tm                                         # inspect logs
docker stop tm && docker rm tm                         # stop & remove
docker login
docker push <dh-user>/taskmanager:v1                   # push to Docker Hub
```
On another machine (a teammate's PC, or https://labs.play-with-docker.com):
```bash
docker pull <dh-user>/taskmanager:v1
docker run -d -p 8000:8000 <dh-user>/taskmanager:v1
```
Create a Docker Hub **access token** (Account settings → Personal access tokens, Read & Write) —
the pipelines use this, not your password. 📸 build, running container, Docker Hub page.

**VM vs container (for the report):** a VM virtualises hardware and runs a full guest OS (GBs, minutes to boot);
a container shares the host kernel and packages only the app + its libraries (MBs, starts in seconds).

---

## Step 9 — Azure infrastructure (do this before Steps 6–8)

1. Log into https://portal.azure.com → open **Cloud Shell** (`>_` icon) → choose **Bash**.
2. Upload `scripts/azure-setup.sh` (Manage files → Upload).
3. Edit the variables at the top (`nano azure-setup.sh`): `WEBAPP` must be globally unique,
   `GITHUB_REPO` = `<gh-user>/taskmanager`.
4. Run `bash azure-setup.sh`. Copy the printed values somewhere safe (NOT into Git).

The script creates: Resource Group → Linux App Service Plan (B1) → Web App for Containers →
app settings (`WEBSITES_PORT=8000`, `SECRET_KEY`, `APP_ENV`, `DATABASE_PATH`) → HTTPS‑only, health
check `/health` → container logging → a service principal for Jenkins → an OIDC app registration
for GitHub Actions. 📸 the resource group in the portal.

> If your student subscription doesn't allow creating app registrations, ask your instructor,
> or use the Jenkins service principal for GitHub too (see the note at the end of Step 8).

**Secure access to the image:** the image is public on Docker Hub, so App Service pulls it
anonymously. To make it private: set the Docker Hub repo to Private, then
`az webapp config container set ... --container-registry-user <dh-user> --container-registry-password <token>`.

---

## Step 6 — Install and configure Jenkins

```powershell
cd "D:\CC Assignment\jenkins"
docker compose up -d --build              # first build takes ~5 minutes
docker exec jenkins cat /var/jenkins_home/secrets/initialAdminPassword
```
1. Open http://localhost:8080, paste the password, **Install suggested plugins**, create admin user.
2. Plugins we need are pre-installed by `jenkins/Dockerfile` (Git, GitHub, Pipeline, Credentials Binding,
   Docker Pipeline, Stage View, JUnit, Timestamper). Check under **Manage Jenkins → Plugins → Installed**.
3. **Manage Jenkins → Credentials → System → Global → Add Credentials**:

| ID | Kind | Value |
|---|---|---|
| `dockerhub-creds` | Username with password | Docker Hub username + access token |
| `azure-sp` | Username with password | `appId` + `password` printed by the Azure script |
| `azure-tenant-id` | Secret text | tenant id |
| `azure-subscription-id` | Secret text | subscription id |

4. Edit `AZURE_WEBAPP_NAME` at the top of `Jenkinsfile` to your Web App name, commit and push.
5. **New Item → `taskmanager-pipeline` → Pipeline** →
   - *Build Triggers*: tick **GitHub hook trigger for GITScm polling**
   - *Pipeline*: **Pipeline script from SCM** → Git → `https://github.com/<gh-user>/taskmanager.git` →
     branch `*/main` → Script path `Jenkinsfile` → Save.
6. Click **Build Now** once (this registers the triggers). 📸 dashboard, stage view.

### Webhook (auto trigger)
GitHub must reach Jenkins. Jenkins runs on your PC, so expose it with ngrok:
```powershell
ngrok http 8080
```
GitHub repo → **Settings → Webhooks → Add webhook** → Payload URL `https://<ngrok-id>.ngrok-free.app/github-webhook/`
→ content type `application/json` → *Just the push event* → Add.
If you can't use ngrok, the `pollSCM('H/5 * * * *')` trigger in the Jenkinsfile checks GitHub every 5 minutes.

**Freestyle vs Pipeline (for the report):** Freestyle jobs are configured by clicking in the UI and are
hard to version; Pipeline jobs are defined as code (`Jenkinsfile`) stored in Git, support stages, parallelism,
and survive restarts.

**Controller vs agent:** the controller schedules jobs, stores config and serves the UI; agents are worker
machines that run build steps. In this project the controller also runs the builds (built-in node);
in production you'd add agents (port 50000 is exposed for that).

---

## Step 7 / 10A — Run the Jenkins pipeline

Push any commit to `main` → Jenkins starts automatically → watch the 8 stages.
Open `https://<webapp>.azurewebsites.net` — footer shows `jenkins-<N>-<sha>`. 📸 stage view, console log, app.

---

## Step 8 / 10B — GitHub Actions

1. Repo → **Settings → Environments → New environment** → `production`.
2. **Settings → Secrets and variables → Actions**:
   - *Secrets*: `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`, `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`
   - *Variables*: `AZURE_WEBAPP_NAME`, `AZURE_RG` (= `rg-taskmanager`)
3. Push to `main` → **Actions** tab: `CI` runs, then `CD` runs automatically.
4. Open the app — footer shows `gha-<N>-<sha>`. 📸 both workflow runs and the app.

Open a PR → only `CI` runs (tests act as a PR check, nothing is deployed).

> **No OIDC allowed?** Create a secret `AZURE_CREDENTIALS` containing
> `{"clientId":"...","clientSecret":"...","tenantId":"...","subscriptionId":"..."}` (the Jenkins SP),
> and in `cd.yml` replace the three `client-id/tenant-id/subscription-id` lines with
> `creds: ${{ secrets.AZURE_CREDENTIALS }}`.

---

## Step 11 — Deployment scenarios

**A. Successful deployment** — change the dashboard heading in `app/templates/dashboard.html`,
commit, push to main. Both pipelines run; refresh the Azure URL and see the change. 📸

**B. Failed build** — in `tests/test_app.py` change `assert resp.status_code == 200` in `test_health` to `== 201`.
Push. Jenkins fails at **4. Test** (red stage), GitHub `CI` fails at *Run automated tests*, and `CD` does **not**
run — the live app is untouched. Open the logs and find the `AssertionError`. Revert the change, push, both go green. 📸 failed + fixed.

**C. New release** — e.g. teammate implements "Search tasks by title" on a feature branch → PR → review →
merge into main → pipelines deploy → show the search box on Azure. 📸

**D. Deployment recovery (rollback)** — find a failed deployment (red *Verify* stage, `/health` not returning
the new version, or errors in Log stream). Then redeploy a known-good tag (see tags on Docker Hub):
- Jenkins: **Build with Parameters** → `ROLLBACK_TAG = jenkins-12-abc1234` → Build.
- GitHub: **Actions → CD → Run workflow** → `rollback_tag = gha-7-def5678`.
- Manual (Cloud Shell): `az webapp config container set -n <webapp> -g rg-taskmanager --container-image-name docker.io/<dh-user>/taskmanager:<good-tag>`
Check `/health` shows the old good version. 📸

---

## Step 12 — Monitoring

| What | Where |
|---|---|
| Live application logs | Portal → Web App → **Log stream**, or `az webapp log tail -n <webapp> -g rg-taskmanager` |
| Deployment / container start logs | Web App → **Deployment Center → Logs**; **Diagnose and solve problems → Container issues** |
| Metrics (requests, response time, HTTP 5xx, CPU, memory) | Web App → **Metrics** (Azure Monitor) |
| Health | Web App → **Health check** (pings `/health`, already enabled) |
| Availability check | Create **Application Insights** (Web App → Application Insights → Turn on) → **Availability → Add Standard test** → URL `https://<webapp>.azurewebsites.net/health`, every 5 min |
| Alerts | Azure Monitor → **Alerts → Create** → e.g. "Http 5xx > 5 in 5 min" → email yourself |

Common deployment errors to mention: wrong `WEBSITES_PORT` (container "didn't respond to HTTP pings on port"),
image tag doesn't exist / typo, private image without registry credentials, app crashes at start (check Log stream),
expired service principal secret, OIDC subject mismatch (environment name must be `production`).

---

## Cost / cleanup
B1 plan costs a little per hour. When the course is finished:
`az group delete --name rg-taskmanager --yes` and stop Jenkins with `docker compose down`.

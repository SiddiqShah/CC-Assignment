# Architecture and Pipeline Diagrams

These diagrams are written in Mermaid and render automatically on GitHub.
To export as images for the report, paste each block into https://mermaid.live and download PNG/SVG.

## 1. System architecture

```mermaid
flowchart LR
    Dev[Developers<br/>team members] -->|git push / PR| GH[(GitHub repository<br/>Issues, PRs, Projects)]

    GH -->|webhook| J[Jenkins<br/>Docker container]
    GH -->|push / PR event| GA[GitHub Actions<br/>hosted runners]

    J -->|docker push| DH[(Docker Hub<br/>taskmanager image)]
    GA -->|docker push| DH

    J -->|az CLI<br/>service principal| AZ
    GA -->|az CLI<br/>OIDC federated credential| AZ

    subgraph AZ[Microsoft Azure - Resource group rg-taskmanager]
        PLAN[App Service Plan<br/>Linux B1] --> WEB[Web App for Containers<br/>taskmanager container<br/>Gunicorn + Flask]
        WEB --> STORE[(/home persistent storage<br/>SQLite tasks.db)]
        MON[Azure Monitor<br/>Log stream, Metrics,<br/>Health check, Availability test] -.-> WEB
    end

    DH -->|image pull| WEB
    User[End users<br/>browser] -->|HTTPS| WEB
```

## 2. Jenkins CI/CD pipeline

```mermaid
flowchart LR
    T([git push to main]) -->|GitHub webhook| S1
    S1[1. Checkout<br/>git clone, compute tag] --> S2[2. Install deps<br/>venv + pip]
    S2 --> S3[3. Build / Validate<br/>flake8, compileall,<br/>app factory]
    S3 --> S4[4. Test<br/>pytest + JUnit report]
    S4 --> S5[5. Docker Build<br/>tag jenkins-N-sha]
    S5 --> S6[6. Publish<br/>push to Docker Hub]
    S6 --> S7[7. Deploy<br/>az login SP,<br/>az webapp config container set]
    S7 --> S8[8. Verify<br/>curl /health until<br/>version = new tag]
    S8 --> OK([Live on Azure])

    S4 -. test fails .-> F([Pipeline FAILED<br/>nothing deployed])
    S8 -. not healthy .-> R([Re-run with ROLLBACK_TAG<br/>= last good tag])
```

## 3. GitHub Actions CI/CD pipeline

```mermaid
flowchart LR
    P([push to any branch<br/>or Pull Request]) --> CI

    subgraph CI[ci.yml - CI]
        C1[Checkout] --> C2[Setup Python 3.12] --> C3[pip install] --> C4[flake8] --> C5[pytest]
        C5 --> C6[docker build] --> C7[run container<br/>smoke test /health]
    end

    CI -->|success on main| CD

    subgraph CD[cd.yml - CD]
        D1[Build & push image<br/>gha-N-sha to Docker Hub] --> D2[azure/login<br/>OIDC, no secret]
        D2 --> D3[az webapp config<br/>container set + restart]
        D3 --> D4[Verify /health<br/>version = new tag]
    end

    CD --> OK([Live on Azure])
    MAN([Manual run with<br/>rollback_tag]) --> D2
```

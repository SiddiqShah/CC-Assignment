#!/usr/bin/env bash
# =====================================================================
#  One-time Azure infrastructure setup for the Task Manager project.
#  Run it in Azure Cloud Shell (Bash): https://shell.azure.com
#    1. Upload this file (or paste it), edit the variables below
#    2. bash azure-setup.sh
#  It prints the values you must store as Jenkins credentials and
#  GitHub secrets. Do NOT commit those values to Git.
# =====================================================================
set -euo pipefail

# ---------- EDIT THESE ----------
RG="rg-taskmanager"
LOCATION="centralindia"                       # any region close to you
PLAN="plan-taskmanager"
WEBAPP="taskmanager-devops-demo"              # must be globally unique -> becomes <name>.azurewebsites.net
GITHUB_REPO="your-github-user/taskmanager"    # owner/repo, used for the OIDC trust
SKU="B1"                                      # B1 is cheap; F1 (free) does not support "Always On"
# --------------------------------

SUB_ID=$(az account show --query id -o tsv)
TENANT_ID=$(az account show --query tenantId -o tsv)
SCOPE="/subscriptions/$SUB_ID/resourceGroups/$RG"

echo ">> 1. Resource group"
az group create --name "$RG" --location "$LOCATION" --output none

echo ">> 2. Linux App Service plan"
az appservice plan create --name "$PLAN" --resource-group "$RG" --is-linux --sku "$SKU" --output none

echo ">> 3. Web App for Containers (placeholder image; the pipelines replace it)"
az webapp create --name "$WEBAPP" --resource-group "$RG" --plan "$PLAN" \
  --container-image-name "mcr.microsoft.com/appsvc/staticsite:latest" --output none

echo ">> 4. Application settings / environment variables"
az webapp config appsettings set --name "$WEBAPP" --resource-group "$RG" --output none --settings \
  WEBSITES_PORT=8000 \
  APP_ENV=production \
  SECRET_KEY="$(openssl rand -hex 32)" \
  DATABASE_PATH=/home/data/tasks.db \
  WEBSITES_ENABLE_APP_SERVICE_STORAGE=true
# /home is persistent App Service storage, so tasks survive restarts and redeployments.

echo ">> 5. HTTPS only, Always On, health check path"
az webapp update --name "$WEBAPP" --resource-group "$RG" --https-only true --output none
az webapp config set --name "$WEBAPP" --resource-group "$RG" --always-on true \
  --generic-configurations '{"healthCheckPath": "/health"}' --output none

echo ">> 6. Container logging (for 'az webapp log tail' and Log stream)"
az webapp log config --name "$WEBAPP" --resource-group "$RG" --docker-container-logging filesystem --output none

echo ">> 7. Service principal for JENKINS (client secret, Contributor on this resource group only)"
JENKINS_SP=$(az ad sp create-for-rbac --name "sp-taskmanager-jenkins" --role Contributor --scopes "$SCOPE" -o json)

echo ">> 8. App registration for GITHUB ACTIONS (OIDC federated credential, no secret)"
GH_APP_ID=$(az ad app create --display-name "gh-taskmanager-oidc" --query appId -o tsv)
az ad sp create --id "$GH_APP_ID" --output none || true
sleep 20   # give Entra ID a moment to replicate the new service principal
az role assignment create --assignee "$GH_APP_ID" --role Contributor --scope "$SCOPE" --output none
az ad app federated-credential create --id "$GH_APP_ID" --parameters "{
  \"name\": \"github-production-env\",
  \"issuer\": \"https://token.actions.githubusercontent.com\",
  \"subject\": \"repo:${GITHUB_REPO}:environment:production\",
  \"audiences\": [\"api://AzureADTokenExchange\"]
}" --output none

cat <<EOF

=====================================================================
 DONE. App URL: https://${WEBAPP}.azurewebsites.net
=====================================================================
 JENKINS credentials (Manage Jenkins > Credentials > Global):
   azure-sp               (Username with password)
        username = $(echo "$JENKINS_SP" | python3 -c 'import sys,json;print(json.load(sys.stdin)["appId"])')
        password = $(echo "$JENKINS_SP" | python3 -c 'import sys,json;print(json.load(sys.stdin)["password"])')
   azure-tenant-id        (Secret text) = ${TENANT_ID}
   azure-subscription-id  (Secret text) = ${SUB_ID}

 GITHUB repo > Settings > Secrets and variables > Actions
   Secrets:   AZURE_CLIENT_ID       = ${GH_APP_ID}
              AZURE_TENANT_ID       = ${TENANT_ID}
              AZURE_SUBSCRIPTION_ID = ${SUB_ID}
   Variables: AZURE_WEBAPP_NAME     = ${WEBAPP}
              AZURE_RG              = ${RG}
 Also create a GitHub Environment named "production" (Settings > Environments).
=====================================================================
EOF

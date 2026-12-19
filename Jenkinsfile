// =====================================================================
//  Jenkins CI/CD pipeline - Task Manager -> Docker Hub -> Azure App Service
// =====================================================================
//  Jenkins credentials required (Manage Jenkins > Credentials), never in Git:
//    dockerhub-creds        Username + Password  (Docker Hub user + access token)
//    azure-sp               Username + Password  (service principal appId + client secret)
//    azure-tenant-id        Secret text
//    azure-subscription-id  Secret text
// =====================================================================
pipeline {
    agent any

    parameters {
        string(name: 'ROLLBACK_TAG', defaultValue: '',
               description: 'Deployment recovery: enter a known-good image tag to redeploy it (skips build & test).')
    }

    environment {
        IMAGE_NAME        = 'taskmanager'
        AZURE_RG          = 'rg-taskmanager'
        AZURE_WEBAPP_NAME = 'taskmanager-devops-demo'          // <-- change to your App Service name
        APP_URL           = "https://${AZURE_WEBAPP_NAME}.azurewebsites.net"
    }

    triggers {
        githubPush()             // fired by the GitHub webhook (http://<jenkins-url>/github-webhook/)
        pollSCM('H/5 * * * *')   // fallback when GitHub cannot reach Jenkins (e.g. Jenkins on a laptop)
    }

    options {
        timestamps()
        timeout(time: 30, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '20'))
        disableConcurrentBuilds()
    }

    stages {
        stage('1. Checkout') {
            steps {
                checkout scm
                script {
                    env.SHORT_SHA = sh(script: 'git rev-parse --short HEAD', returnStdout: true).trim()
                    env.IMAGE_TAG = params.ROLLBACK_TAG?.trim() ? params.ROLLBACK_TAG.trim() : "jenkins-${BUILD_NUMBER}-${SHORT_SHA}"
                }
                echo "Commit ${env.SHORT_SHA} -> image tag ${env.IMAGE_TAG}"
            }
        }

        stage('2. Install Dependencies') {
            when { expression { !params.ROLLBACK_TAG?.trim() } }
            steps {
                sh '''
                    python3 -m venv .venv
                    . .venv/bin/activate
                    pip install --upgrade pip
                    pip install -r requirements-dev.txt
                '''
            }
        }

        stage('3. Build / Validate') {
            when { expression { !params.ROLLBACK_TAG?.trim() } }
            steps {
                sh '''
                    . .venv/bin/activate
                    flake8 app tests                                   # code style / static checks
                    python -m compileall -q app                        # syntax check
                    python -c "from app import create_app; create_app()"   # app factory starts
                '''
            }
        }

        stage('4. Test') {
            when { expression { !params.ROLLBACK_TAG?.trim() } }
            steps {
                sh '''
                    . .venv/bin/activate
                    mkdir -p test-results
                    pytest -v --junitxml=test-results/junit.xml
                '''
            }
            post {
                always { junit allowEmptyResults: true, testResults: 'test-results/junit.xml' }
            }
        }

        stage('5. Docker Build') {
            when { expression { !params.ROLLBACK_TAG?.trim() } }
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub-creds',
                                                  usernameVariable: 'DOCKER_USER', passwordVariable: 'DOCKER_PASS')]) {
                    sh '''
                        docker build --build-arg APP_VERSION=$IMAGE_TAG \
                          -t $DOCKER_USER/$IMAGE_NAME:$IMAGE_TAG \
                          -t $DOCKER_USER/$IMAGE_NAME:latest .
                    '''
                }
            }
        }

        stage('6. Publish Image') {
            when { expression { !params.ROLLBACK_TAG?.trim() } }
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub-creds',
                                                  usernameVariable: 'DOCKER_USER', passwordVariable: 'DOCKER_PASS')]) {
                    sh '''
                        echo "$DOCKER_PASS" | docker login -u "$DOCKER_USER" --password-stdin
                        docker push $DOCKER_USER/$IMAGE_NAME:$IMAGE_TAG
                        docker push $DOCKER_USER/$IMAGE_NAME:latest
                        docker logout
                    '''
                }
            }
        }

        stage('7. Deploy to Azure') {
            steps {
                withCredentials([
                    usernamePassword(credentialsId: 'azure-sp', usernameVariable: 'AZ_CLIENT_ID', passwordVariable: 'AZ_CLIENT_SECRET'),
                    string(credentialsId: 'azure-tenant-id', variable: 'AZ_TENANT_ID'),
                    string(credentialsId: 'azure-subscription-id', variable: 'AZ_SUBSCRIPTION_ID'),
                    usernamePassword(credentialsId: 'dockerhub-creds', usernameVariable: 'DOCKER_USER', passwordVariable: 'DOCKER_PASS')
                ]) {
                    sh '''
                        az login --service-principal -u "$AZ_CLIENT_ID" -p "$AZ_CLIENT_SECRET" --tenant "$AZ_TENANT_ID" --output none
                        az account set --subscription "$AZ_SUBSCRIPTION_ID"

                        az webapp config container set \
                          --name "$AZURE_WEBAPP_NAME" --resource-group "$AZURE_RG" \
                          --container-image-name "docker.io/$DOCKER_USER/$IMAGE_NAME:$IMAGE_TAG" \
                          --container-registry-url "https://index.docker.io" --output none

                        az webapp restart --name "$AZURE_WEBAPP_NAME" --resource-group "$AZURE_RG"
                        az logout
                    '''
                }
            }
        }

        stage('8. Verify Deployment') {
            steps {
                sh '''
                    echo "Waiting for $APP_URL/health to report version $IMAGE_TAG ..."
                    for i in $(seq 1 30); do
                        BODY=$(curl -fsS --max-time 10 "$APP_URL/health" || true)
                        echo "Attempt $i: $BODY"
                        if echo "$BODY" | grep -Eq "\\"version\\": ?\\"$IMAGE_TAG\\""; then
                            echo "Deployment verified: $APP_URL is serving $IMAGE_TAG"
                            exit 0
                        fi
                        sleep 10
                    done
                    echo "ERROR: the new version did not become healthy in time"
                    exit 1
                '''
            }
        }
    }

    post {
        success { echo "SUCCESS: ${env.IMAGE_TAG} is live at ${env.APP_URL}" }
        failure { echo "FAILED: check the stage logs above. To recover, re-run with ROLLBACK_TAG set to the last good tag." }
        always  { sh 'docker image prune -f || true' }
    }
}

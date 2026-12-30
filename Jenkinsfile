pipeline {
  agent any
  triggers { pollSCM('H/2 * * * *') }
  environment {
    IMAGE = "my1f/my-task-app:jenkins-${BUILD_NUMBER}"
    APP = "my1f-task-app"
  }
  stages {
    stage('Checkout') { steps { checkout scm } }
    stage('Install') { steps { sh 'python3 -m venv .venv && .venv/bin/pip install -r requirements.txt' } }
    stage('Build') { steps { sh '.venv/bin/python -m py_compile app.py' } }
    stage('Test') { steps { sh '.venv/bin/python -m pytest test_app.py' } }
    stage('Docker Build') { steps { sh 'docker build -t $IMAGE .' } }
    stage('Push') {
      steps {
        withCredentials([usernamePassword(credentialsId: 'dockerhub', usernameVariable: 'DU', passwordVariable: 'DP')]) {
          sh 'echo "$DP" | docker login -u "$DU" --password-stdin && docker push $IMAGE'
        }
      }
    }
    stage('Deploy') {
      steps {
        withCredentials([
          usernamePassword(credentialsId: 'azure-sp', usernameVariable: 'AZ_ID', passwordVariable: 'AZ_SECRET'),
          string(credentialsId: 'azure-tenant', variable: 'AZ_TENANT'),
          string(credentialsId: 'azure-subscription', variable: 'AZ_SUB')
        ]) {
          sh '''
            az login --service-principal -u "$AZ_ID" -p "$AZ_SECRET" --tenant "$AZ_TENANT" -o none
            az account set --subscription "$AZ_SUB"
            RG=$(az webapp list --query "[?name=='$APP'].resourceGroup" -o tsv)
            az webapp config container set -n $APP -g "$RG" --container-image-name $IMAGE -o none
            az webapp restart -n $APP -g "$RG"
          '''
        }
      }
    }
    stage('Verify') {
      steps { sh 'curl --fail --retry 10 --retry-delay 15 --retry-all-errors https://$(az webapp list --query "[?name==\'$APP\'].defaultHostName" -o tsv)' }
    }
  }
}

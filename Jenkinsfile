pipeline {
  agent any

  options {
    timestamps()
    disableConcurrentBuilds()
  }

  environment {
    AWS_REGION = 'us-east-1'
    STACK = 'vulkanstore-demo'
    REGISTRY = '922140362944.dkr.ecr.us-east-1.amazonaws.com'
    ALB = 'http://vulkanstore-alb-653542176.us-east-1.elb.amazonaws.com'
  }

  stages {
    stage('Validar IaC') {
      steps {
        dir('/home/admin/app') {
          sh 'aws cloudformation validate-template --template-body file://iac/main.yaml >/dev/null'
        }
      }
    }

    stage('Construir imagenes') {
      steps {
        dir('/home/admin/app') {
          sh 'docker build -t vulkanstore-backend:latest app'
          sh 'docker build -t vulkanstore-frontend:latest frontend'
        }
      }
    }

    stage('Publicar en ECR') {
      steps {
        dir('/home/admin/app') {
          sh 'aws ecr get-login-password --region "$AWS_REGION" | docker login --username AWS --password-stdin "$REGISTRY"'
          sh 'docker tag vulkanstore-backend:latest "$REGISTRY/vulkanstore-backend:latest"'
          sh 'docker tag vulkanstore-frontend:latest "$REGISTRY/vulkanstore-frontend:latest"'
          sh 'docker push "$REGISTRY/vulkanstore-backend:latest"'
          sh 'docker push "$REGISTRY/vulkanstore-frontend:latest"'
        }
      }
    }

    stage('Desplegar en ECS') {
      steps {
        sh 'aws ecs update-service --cluster "$STACK" --service vulkanstore-backend --force-new-deployment >/dev/null'
        sh 'aws ecs update-service --cluster "$STACK" --service vulkanstore-frontend --force-new-deployment >/dev/null'
        sh 'aws ecs wait services-stable --cluster "$STACK" --services vulkanstore-backend vulkanstore-frontend'
      }
    }

    stage('Smoke test') {
      steps {
        sh 'curl -fsS "$ALB/health"'
        sh 'curl -fsS "$ALB/api/v1/productos" >/dev/null'
      }
    }
  }

  post {
    success { echo 'Despliegue OK: frontend y API responden por el ALB.' }
    failure { echo 'Pipeline falló: revisar la etapa y los logs.' }
  }
}

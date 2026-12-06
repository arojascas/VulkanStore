# IaC - VulkanStore

## Qué crea `main.yaml`

- VPC `10.0.0.0/16` con dos subredes públicas y dos privadas para RDS.
- Internet Gateway y tablas de ruta.
- Security Groups para ALB, ECS y RDS.
- RDS PostgreSQL `db.t3.micro`, 10 GB, Single-AZ y cifrado.
- Secreto de Secrets Manager con la URL de conexión.
- Bucket S3 privado para el frontend.
- Repositorios ECR para backend y frontend.
- Cluster ECS, task definitions y dos servicios Fargate.
- ALB HTTP con rutas `/*` al frontend y `/api/*` al backend.
- Log group de CloudWatch con retención de 7 días.

## Limitaciones de AWS Academy

- No se pueden crear roles IAM. Se usa el `LabRole` existente.
- CloudFront está bloqueado por la política del lab. El bucket S3 queda creado, pero el frontend se sirve desde ECS para que la demo funcione.
- El laboratorio debe borrarse al terminar para no consumir presupuesto.

## Desplegar

```bash
PASSWORD=$(openssl rand -hex 16)

aws cloudformation deploy \
  --stack-name vulkanstore-demo \
  --template-file iac/main.yaml \
  --parameter-overrides \
    NombreEquipo=vulkanstore \
    Ambiente=demo \
    ContrasenaBD="$PASSWORD" \
    RolEjecucion=LabRole \
    Deseadas=0 \
  --capabilities CAPABILITY_NAMED_IAM \
  --tags Curso=GTN-2026-2 Equipo=VulkanStore Proyecto=VulkanStore Ambiente=demo
```

Las tareas se crean con `Deseadas=0` hasta que las imágenes estén en ECR.

## Construir y subir imágenes

```bash
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
REGION=$(aws configure get region)
REGISTRY="$ACCOUNT.dkr.ecr.$REGION.amazonaws.com"

aws ecr get-login-password --region "$REGION" | docker login --username AWS --password-stdin "$REGISTRY"

docker build -t vulkanstore-backend:latest app
docker build -t vulkanstore-frontend:latest frontend
docker tag vulkanstore-backend:latest "$REGISTRY/vulkanstore-backend:latest"
docker tag vulkanstore-frontend:latest "$REGISTRY/vulkanstore-frontend:latest"
docker push "$REGISTRY/vulkanstore-backend:latest"
docker push "$REGISTRY/vulkanstore-frontend:latest"
```

## Activar los servicios

```bash
aws cloudformation deploy \
  --stack-name vulkanstore-demo \
  --template-file iac/main.yaml \
  --parameter-overrides NombreEquipo=vulkanstore Ambiente=demo RolEjecucion=LabRole Deseadas=1 \
  --capabilities CAPABILITY_NAMED_IAM
```

Si no se pasan de nuevo todos los parámetros, conservar el mismo valor de `ContrasenaBD` de la creación; si se cambia, RDS se reemplaza.

## Borrar

```bash
aws cloudformation delete-stack --stack-name vulkanstore-demo
aws cloudformation wait stack-delete-complete --stack-name vulkanstore-demo
```

El bucket S3 puede conservar objetos; vaciarlo antes de borrar si se quiere eliminar todo.

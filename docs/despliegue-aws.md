# Despliegue AWS - VulkanStore

## Estado

Stack `vulkanstore-demo` desplegado en `us-east-1` el 2026-12-06.

## Salidas del stack

- ALB: `http://vulkanstore-alb-653542176.us-east-1.elb.amazonaws.com`
- VPC: `vpc-09315589ca61d2ea7` (`10.0.0.0/16`)
- RDS: `vulkanstore-postgres.c3vb44bfmxbi.us-east-1.rds.amazonaws.com`
- Bucket S3: `vulkanstore-922140362944-us-east-1`
- ECR backend: `922140362944.dkr.ecr.us-east-1.amazonaws.com/vulkanstore-backend`
- ECR frontend: `922140362944.dkr.ecr.us-east-1.amazonaws.com/vulkanstore-frontend`
- ECS: `vulkanstore-demo`, servicios `vulkanstore-backend` y `vulkanstore-frontend`.
- Jenkins: `http://54.211.164.58/login` (HTTP puerto 80, Nginx -> Jenkins 8080).
- EC2 Lab 02/03: `54.164.157.34` (SSH y 8080 restringidos a la IP del estudiante).

## Pipeline

El job `vulkanstore-pipeline` ejecuta:

1. Validación de la plantilla CloudFormation.
2. Construcción de las imágenes de backend y frontend.
3. Push a ECR.
4. Actualización de los dos servicios ECS.
5. Smoke test contra `/health` y `/api/v1/productos` del ALB.

## Limitaciones de AWS Academy

- **CloudFront bloqueado.** El bucket S3 existe y contiene los assets, pero el frontend se sirve desde ECS para que la demo funcione. El paso 18 queda cerrado con la excepción documentada.
- **Roles IAM personalizados bloqueados.** Se usa `LabRole` como execution role y `LabInstanceProfile` para las EC2.
- El stack y las instancias deben borrarse al terminar para no consumir presupuesto.

## Borrar

```bash
aws cloudformation delete-stack --stack-name vulkanstore-demo
aws cloudformation wait stack-delete-complete --stack-name vulkanstore-demo
```

Vaciar el bucket S3 antes de borrar y terminar las dos EC2 de laboratorio.

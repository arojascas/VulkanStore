# Despliegue AWS - VulkanStore

## Estado

Stack `vulkanstore-demo` desplegado en `us-east-1`, cuenta `922140362944`. La demo está disponible mientras el stack exista.

- ALB: http://vulkanstore-alb-653542176.us-east-1.elb.amazonaws.com
- VPC: `vpc-09315589ca61d2ea7` (`10.0.0.0/16`).
- RDS: `vulkanstore-postgres.c3vb44bfmxbi.us-east-1.rds.amazonaws.com`, PostgreSQL 18.3, `db.t3.micro`, 10 GB, cifrado y privado.
- Bucket S3: `vulkanstore-922140362944-us-east-1`.
- ECR backend: `922140362944.dkr.ecr.us-east-1.amazonaws.com/vulkanstore-backend`.
- ECR frontend: `922140362944.dkr.ecr.us-east-1.amazonaws.com/vulkanstore-frontend`.
- ECS: clúster `vulkanstore-demo`, servicios `vulkanstore-backend` y `vulkanstore-frontend`.

Las direcciones IP de las EC2 de laboratorio y de Jenkins cambian cuando se apagan y se vuelven a encender. No se fijan en este documento.

## Pipeline

El job `vulkanstore-pipeline` ejecuta:

1. Validación de la plantilla CloudFormation.
2. Construcción de las imágenes de backend y frontend.
3. Push a ECR.
4. Actualización de los dos servicios ECS.
5. Smoke test contra `/health` y `/api/v1/productos` del ALB.

## Limitaciones de AWS Academy

- **CloudFront bloqueado.** El bucket S3 existe y contiene los assets, pero el frontend se sirve desde ECS. Falta la política OAC para cuando se habilite CloudFront. El paso 18 queda cerrado con la excepción documentada.
- **Roles IAM personalizados bloqueados.** Se usa `LabRole` como execution role y `LabInstanceProfile` para las EC2.
- **Cost Explorer y facturas restringidos.** La página de facturas responde `Necesita permisos`; el costo real se toma del widget de la consola y del presupuesto de Academy.
- El stack y las instancias deben borrarse al terminar para no consumir presupuesto.

## Borrar

```bash
aws s3 rm s3://vulkanstore-922140362944-us-east-1 --recursive
aws cloudformation delete-stack --stack-name vulkanstore-demo
aws cloudformation wait stack-delete-complete --stack-name vulkanstore-demo
```

Después del video, borrar el snapshot de RDS y apagar las EC2 de laboratorio.

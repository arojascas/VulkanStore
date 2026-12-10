# Evidencias Hito 3 - AWS

Estado: infraestructura desplegada el 2026-12-06.

- [x] 01-stack-create-complete.png: stack `vulkanstore-demo` desplegado.
- [x] 02-vpc-subredes.png: VPC `10.0.0.0/16`.
- [x] 03-rds-cifrado.png: RDS con cifrado habilitado.
- [x] 04-rds-sin-acceso-publico.png: RDS sin acceso público.
- [x] 05-rds-security-group.png: SG de RDS solo desde ECS.
- [x] 06-ecs-service-healthy.png: dos servicios ECS activos, 1/1 tareas.
- [x] 08-url-catalogo.png: frontend por el ALB.
- [x] 09-url-api.png: API por el ALB.
- [x] 10-s3-bucket.png: frontend sincronizado al bucket privado.
- [x] 11-cloudfront-bloqueado.png: error `AccessDenied` de CloudFront.
- [x] CloudFront: cerrado con excepción documentada; AWS Academy bloquea `cloudfront:*` y el frontend se sirve desde ECS. El bucket S3 contiene los assets; falta la política OAC para cuando se habilite CloudFront.

El frontend se sirve desde ECS para que la demo funcione mientras CloudFront no esté disponible. El bucket S3 contiene los assets; falta la política OAC para cuando se habilite CloudFront.

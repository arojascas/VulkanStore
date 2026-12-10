# Lab 06: auditoría de seguridad

## Alcance

Auditoría del stack `vulkanstore-demo` en la cuenta `922140362944`, región `us-east-1`, realizada el 2026-12-10. Se revisaron la plantilla `iac/main.yaml`, la configuración de Nginx, el historial de Git y los recursos desplegados.

La revisión cubre IAM, puertos y Security Groups, cifrado, manejo de credenciales y registro de eventos. No incluye pruebas de penetración ni explotación de vulnerabilidades.

## Resultado

| Métrica | Valor |
|---|---:|
| Controles revisados | 23 |
| Controles que cumplen | 13 |
| Controles corregidos | 2 |
| Excepciones aceptadas | 7 |
| Fuera de alcance | 1 |

No se encontraron hallazgos críticos abiertos. Los dos controles corregidos se aplicaron en este PR: cabeceras de seguridad en el frontend y política TLS obligatoria en el bucket S3.

## IAM y credenciales

| Control | Hallazgo | Severidad | Estado |
|---|---|---|---|
| Roles IAM personalizados | AWS Academy bloquea `iam:CreateRole`. ECS usa `LabRole`. | Alta | Excepción aceptada |
| Claves de acceso en el repositorio | No hay claves, tokens ni llaves privadas versionadas. | Crítica | Cumple |
| Archivos `.env` en el historial | No aparecen en ningún commit. `.gitignore` cubre `.env` y `.env.*`. | Alta | Cumple |
| Rotación de secretos | Secrets Manager no tiene rotación automática; requeriría una función Lambda y un rol que Academy no permite. | Media | Excepción aceptada |
| MFA y cuenta root | Las gestiona AWS Academy; no son configurables desde el laboratorio. | Media | Fuera de alcance |

## Red y puertos

| Control | Hallazgo | Severidad | Estado |
|---|---|---|---|
| ALB expuesto en HTTP | El ALB escucha en el puerto 80 y no tiene certificado TLS. La demo no tiene dominio propio. | Alta | Excepción aceptada |
| Security Group de ECS | Solo acepta los puertos 80 y 8000 desde el Security Group del ALB. | Alta | Cumple |
| Security Group de RDS | Solo acepta el puerto 5432 desde el Security Group de ECS. | Crítica | Cumple |
| RDS con IP pública | `PubliclyAccessible: false`; está en las subredes privadas. | Crítica | Cumple |
| SSH de la EC2 de laboratorio | El puerto 22 está restringido a la IP del estudiante, no a `0.0.0.0/0`. | Alta | Cumple |

## Cifrado

| Control | Hallazgo | Severidad | Estado |
|---|---|---|---|
| Cifrado de RDS en reposo | `StorageEncrypted: true`, cifrado administrado por RDS. | Crítica | Cumple |
| Cifrado de RDS en tránsito | No se fuerza `rds.force_ssl`; la conexión va por la VPC privada y el Security Group de ECS. | Media | Excepción aceptada |
| Bloqueo de acceso público a S3 | Las cuatro opciones de `PublicAccessBlock` están activas. | Alta | Cumple |
| Cifrado de S3 | SSE-S3 con AES256. | Alta | Cumple |
| S3 solo por HTTPS | No existía política que rechazara HTTP. Se agregó `DenyInsecureTransport`. | Media | Corregido |
| Credenciales de base de datos | `DATABASE_URL` se inyecta desde Secrets Manager, no desde variables en texto plano. | Crítica | Cumple |
| Cifrado de CloudWatch Logs | El grupo tiene retención de 7 días, pero no una llave KMS propia. | Baja | Excepción aceptada |

## Aplicación y monitoreo

| Control | Hallazgo | Severidad | Estado |
|---|---|---|---|
| Cabeceras de seguridad | El frontend solo enviaba `X-Content-Type-Options`. Se agregaron `X-Frame-Options`, `Referrer-Policy` y `Permissions-Policy`. | Media | Corregido |
| Cuentas de demostración | El stack crea `admin/admin` y `bodega/bodega` para la demo. Son credenciales débiles y no deben usarse en producción. | Alta | Excepción aceptada |
| Escaneo de imágenes ECR | `ScanOnPush: true` en los dos repositorios. | Media | Cumple |
| Versionado de S3 | Habilitado en el bucket del frontend. | Baja | Cumple |
| CloudTrail, VPC Flow Logs y WAF | No hay trail propio, flow logs ni WAF. AWS Academy no permite crear el rol necesario para Flow Logs y el costo de WAF no está en el presupuesto. | Media | Excepción aceptada |
| Retención de logs | `RetentionInDays: 7` en `/ecs/vulkanstore-demo`. | Baja | Cumple |

## Correcciones aplicadas

1. `frontend/nginx.conf`: se agregaron `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer` y `Permissions-Policy: geolocation=(), microphone=(), camera=()`.
2. `iac/main.yaml`: se agregó `FrontendBucketPolicy` con la regla `DenyInsecureTransport`, que rechaza cualquier petición S3 sin TLS.

Las dos correcciones son de bajo riesgo y no cambian el contrato de la aplicación. La política de S3 se aplica en el siguiente `update-stack`; las cabeceras se publican en el siguiente build del frontend.

PR: [#24](https://github.com/arojascas/VulkanStore/pull/24).

## Evidencia

- `raw-security-audit.txt`: resumen legible de identidad, RDS, Security Groups, S3, Secrets Manager, CloudWatch, Flow Logs, CloudTrail, IAM y costos.
- `raw-security-audit-full.txt`: salida completa de AWS CLI generada en CloudShell.
- `raw-http-headers.txt`: cabeceras observadas antes de la corrección.
- `raw-repo-secrets-scan.txt`: búsqueda de credenciales en el historial y en el árbol actual.
- `01-rds-cifrado.png`: RDS con cifrado habilitado y llave `aws/rds`.
- `02-s3-bloqueo-publico.png`: bucket con bloqueo total de acceso público.
- `03-s3-cifrado.png`: cifrado SSE-S3 y etiquetas del proyecto.
- `04-security-groups.png`: Security Groups del proyecto.
- `06-iam-labrole.png`: políticas asociadas a `LabRole`.
- `07-secrets-manager.png`: secreto con la URL de conexión de RDS.
- `../lab02-ec2/02-security-group.png`: SSH y 8080 restringidos.
- `../rds-backup-restore/06-stack-saludable.png`: stack saludable después del restore.

## Conclusión

El stack de la demo cumple los controles principales de seguridad: RDS privado y cifrado, S3 privado y cifrado, secretos fuera del repositorio y puertos restringidos por Security Group. Las excepciones restantes vienen de las restricciones de AWS Academy o de decisiones conscientes para la demo. Antes de producción se debe agregar TLS en el ALB, rotación de secretos, Flow Logs, CloudTrail y alarmas, y reemplazar las cuentas demo.

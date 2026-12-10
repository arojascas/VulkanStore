# Informe final de VulkanStore

**Curso:** Gestión de Tecnologías en la Nube, GTN 2026-2, grupo 04<br>
**Integrantes:** Alejandro Rojas Casas y Juan Sebastian Rios Chalarca<br>
**Fecha:** 10 de diciembre de 2026

## 1. Resumen

VulkanStore es una tienda virtual para productos institucionales de la facultad. El proyecto implementa catálogo, carrito, checkout, pedidos idempotentes, consulta de estado y administración por roles. La aplicación se despliega en AWS con frontend y backend separados en ECS Fargate, base de datos PostgreSQL cifrada en RDS, bucket S3 privado, Secrets Manager y un Application Load Balancer.

La demo está disponible en http://vulkanstore-alb-653542176.us-east-1.elb.amazonaws.com mientras el stack `vulkanstore-demo` exista. El costo parcial al 10 de diciembre fue de USD 9.14, con una previsión de USD 13.04 para fin de mes. La estimación de la demo con 200 horas es USD 18.99, por debajo del presupuesto de USD 20. El escenario con el ALB encendido todo el mes sube a USD 32.11, por eso el stack se borra después de cada sesión.

## 2. Alcance

El proyecto cubre los siguientes entregables:

- Catálogo con fotos, precios y disponibilidad.
- Carrito y creación de pedidos para recoger en la facultad.
- Administración de productos y pedidos.
- Preparación de despachos por parte de bodega.
- Persistencia de pedidos ante fallos, con idempotencia.
- Infraestructura reproducible con CloudFormation.
- Pipeline de Jenkins para construir y desplegar.
- Evidencias de los laboratorios 01 a 06, con el Lab 05 pendiente de ejecución.
- Backup y restauración de RDS.
- Auditoría de seguridad y análisis de costos.

## 3. Arquitectura

```text
Usuarios
   |
   v
ALB público (HTTP, puerto 80)
   |-----------------------|
   v                       v
Frontend Nginx         Backend Flask
ECS Fargate            ECS Fargate
   |                       |
   |                       v
   |                 RDS PostgreSQL
   |                 privado y cifrado
   |
   v
S3 privado (assets, versionado y SSE-S3)
```

La demo usa una sola zona de disponibilidad. El diseño objetivo con dos zonas, dos tareas por servicio y RDS Multi-AZ está documentado en `docs/arquitectura.md` y en `docs/arquitectura.png`.

### Servicios de AWS

| Servicio | Uso |
|---|---|
| VPC | Red `10.0.0.0/16` con subredes públicas y privadas |
| Application Load Balancer | Entrada HTTP y health checks |
| ECS Fargate | Frontend y backend en contenedores |
| ECR | Imágenes con escaneo al publicar |
| RDS PostgreSQL | Datos de productos, pedidos y usuarios |
| Secrets Manager | `DATABASE_URL` de RDS |
| S3 | Assets del frontend, bloqueo público, SSE-S3 y versionado |
| CloudWatch Logs | Logs de ECS con retención de siete días |
| CloudFormation | Infraestructura completa y reproducible |
| Jenkins | Pipeline de build, push y despliegue |

## 4. Seguridad

La auditoría completa está en `evidencias/lab06-seguridad/README.md`. Se revisaron 23 controles: 13 cumplen, 2 se corrigieron, 7 se aceptaron como excepciones de la demo y 1 queda fuera de alcance.

Controles que cumplen:

- RDS privado, cifrado y con Security Group que solo acepta ECS.
- S3 con bloqueo de acceso público, SSE-S3 y versionado.
- Credenciales de base de datos en Secrets Manager.
- Sin claves ni archivos `.env` en el historial de Git.
- ECS solo recibe tráfico del ALB.
- SSH de la EC2 de laboratorio restringido a la IP del estudiante.
- Escaneo de imágenes ECR al publicar.

Correcciones en código:

- Cabeceras de seguridad en Nginx: `X-Frame-Options`, `Referrer-Policy` y `Permissions-Policy`.
- Política S3 que rechaza peticiones sin TLS.

Las dos correcciones están en el repositorio y se publican en el siguiente build del frontend y en el siguiente `update-stack`.

Excepciones aceptadas:

- `LabRole` por restricción de AWS Academy.
- HTTP sin TLS, porque no hay dominio ni certificado.
- Cuentas demo `admin/admin` y `bodega/bodega`.
- Sin rotación automática de secretos.
- Sin CloudTrail propio, Flow Logs ni WAF.
- RDS no fuerza SSL en tránsito; la conexión va por la VPC privada.

## 5. Costos

| Concepto | USD/mes |
|---|---:|
| Estimación con 200 h y 10 GB | 18.99 |
| Estimación con 200 h y 20 GB | 20.14 |
| Calculator con ALB 24/7 | 32.11 |
| Costo parcial al 2026-12-10 | 9.14 |
| Previsión de fin de mes | 13.04 |

La estimación de 18.99 incluye RDS, ALB, dos tareas Fargate, S3, CloudWatch y dos EC2 de laboratorio durante 200 horas. La previsión es de toda la cuenta e incluye otros proyectos; la estimación es solo de la demo. La previsión es menor porque el stack se desplegó el 6 de diciembre y no ha consumido el mes completo. El presupuesto del laboratorio muestra USD 21 de 50 consumidos.

La conclusión operativa es que el ALB no se puede pausar. Para cumplir el presupuesto, el stack debe borrarse al terminar cada sesión. El snapshot de RDS se conserva hasta la sustentación y luego se borra.

## 6. Pruebas y confiabilidad

- **170 pruebas aprobadas y 2 omitidas** en SQLite.
- Las dos pruebas de concurrencia real se ejecutan en PostgreSQL con `TEST_DATABASE_URL`; no se adjunta salida de PostgreSQL en este cierre.
- Creación de pedidos en una transacción con descuento condicional de stock.
- Idempotencia con `solicitud_id`: el reintento devuelve el mismo pedido y no descuenta stock dos veces.
- Bloqueo de administración sin sesión y separación de roles.
- Backup y restore de RDS:
  - Snapshot: 4 minutos 45 segundos.
  - Restore: 7 minutos 13 segundos.
  - Verificación: 3 pedidos y 8.300.000 centavos recuperados.
- RPO de 0 para los datos incluidos en el snapshot.

## 7. Laboratorios

| Laboratorio | Estado |
|---|---|
| Lab 01: costos estimados | Completo, con 12 capturas y enlace público |
| Lab 02: EC2, SSH y puerto 8080 | Completo |
| Lab 03: Docker en EC2 | Completo |
| Lab 04: Jenkins y primer despliegue | Completo |
| Lab 05: CloudFormation create/destroy | Documentado; ejecución pendiente |
| Lab 06: auditoría de seguridad | Completo |

## 8. Evidencias

| Tema | Carpeta |
|---|---|
| Costos estimados | `evidencias/lab01-costos/` |
| EC2 y SSH | `evidencias/lab02-ec2/` |
| Docker | `evidencias/lab03-docker/` |
| Jenkins | `evidencias/lab04-jenkins/` |
| CloudFormation | `evidencias/lab05-cloudformation/` |
| Seguridad | `evidencias/lab06-seguridad/` |
| Infraestructura AWS | `evidencias/hito3-aws/` |
| Backup y restore | `evidencias/rds-backup-restore/` |
| Pruebas | `evidencias/pruebas/` |
| Costos reales | `evidencias/finops-costos/` |

## 9. Limitaciones

- CloudFront está bloqueado por AWS Academy; el frontend se sirve desde ECS.
- La demo es Single-AZ y no tolera la caída de una zona.
- Hay una sola tarea por servicio.
- Las cuentas demo son débiles.
- El laboratorio no permite crear roles IAM propios.
- Cost Explorer no ofrece el desglose por servicio; el costo parcial se toma del widget de la consola.
- El Lab 05 queda pendiente de ejecución.

## 10. Conclusiones

VulkanStore cumple el flujo de compra, la administración, la persistencia y la infraestructura reproducible. La demo funciona en AWS con RDS cifrado, S3 privado, Secrets Manager y un ALB con health checks. La seguridad de la demo está documentada con hallazgos reales, correcciones en código y excepciones explícitas. El costo parcial al 10 de diciembre se mantiene por debajo de USD 20, siempre que el stack se borre al terminar las sesiones.

El trabajo futuro incluye habilitar CloudFront, agregar TLS en el ALB, configurar rotación de secretos, activar Flow Logs y CloudTrail, y ejecutar la prueba formal de create/destroy del Lab 05.

## 11. Referencias

- Repositorio: https://github.com/arojascas/VulkanStore
- Documentación de arquitectura: `docs/arquitectura.md`.
- Contrato de API: `docs/api.md`.
- Costos: `docs/costos.md`.
- Seguridad: `evidencias/lab06-seguridad/README.md`.
- Evidencias: `evidencias/README.md`.

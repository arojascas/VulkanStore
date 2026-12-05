# Decisiones de arquitectura

## Decisiones principales

| # | Decisión | Alternativas evaluadas | Elegida | Justificación | Pilar asociado |
|---|---|---|---|---|---|
| 1 | **Plataforma de contenedores** | EC2 self-managed, ECS EC2, ECS Fargate, EKS | **ECS Fargate** | No requiere gestión de servidores, escalado automático, pago por uso. EKS es excesivo para el alcance. | Excelencia operativa, Costos |
| 2 | **Base de datos** | DynamoDB, Aurora, RDS PostgreSQL, RDS MySQL | **RDS PostgreSQL Single-AZ** | Relacional (transacciones ACID), cifrado nativo, backups automáticos. Multi-AZ excede presupuesto. | Fiabilidad, Seguridad |
| 3 | **Alta disponibilidad** | Single-AZ, Multi-AZ (2 zonas), Multi-AZ (3 zonas), Multi-Region | **Multi-AZ (2 zonas) - propuesto** | Balance costo/resiliencia. Demo usará Single-AZ por presupuesto. | Fiabilidad |
| 4 | **Frontend hosting** | EC2 con Nginx, S3 + CloudFront, Amplify Hosting, Vercel | **S3 + CloudFront** | Estático, escalable, bajo costo ($0.97/mes), caché global. Amplify cuesta ~$12/mes. | Rendimiento, Costos |
| 5 | **Distribución de tráfico** | NLB, ALB, API Gateway, CloudFront solo | **ALB** | Layer 7, health checks, SSL termination, path routing. NLB es Layer 4 (menos flexible). | Fiabilidad, Seguridad |
| 6 | **Gestión de secretos** | Variables de entorno, archivos .env, Parameter Store, Secrets Manager | **Secrets Manager** | Rotación automática, cifrado, auditoría. Parameter Store no rota automáticamente. | Seguridad |
| 7 | **IaC (Infrastructure as Code)** | Manual, Terraform, CDK, CloudFormation | **CloudFormation** | Nativo AWS, sin estado externo, templates YAML legibles, requisito del curso. | Excelencia operativa |
| 8 | **Logs y métricas** | Self-hosted (ELK), CloudWatch, Datadog, New Relic | **CloudWatch** | Integración nativa, costo incluido en Free Tier parcialmente, suficiente para el alcance. | Excelencia operativa |
| 9 | **Cifrado RDS** | Sin cifrado, cifrado nativo RDS, TDE (Transparent Data Encryption) | **Cifrado nativo RDS con KMS** | Cumple requisito del enunciado, sin costo adicional, administrado por AWS. | Seguridad |
| 10 | **Estrategia de despliegue** | Manual, Jenkins, GitHub Actions, CodePipeline | **Jenkins** | Requisito del curso (Lab 04), self-hosted permite customización, pipeline declarativo. | Excelencia operativa |
| 11 | **Networking** | VPC por defecto, VPC custom con subnets públicas solo, VPC con subnets públicas y privadas | **VPC custom con subnets privadas** | RDS nunca debe tener IP pública, backend en subnet privada con NAT Gateway (o sin internet saliente). | Seguridad, Fiabilidad |
| 12 | **Escalado backend** | Manual, Auto Scaling basado en CPU, Auto Scaling basado en custom metrics | **Auto Scaling basado en CPU (>70%)** | Suficiente para tienda pequeña, sin costo adicional. Custom metrics requiere más config. | Rendimiento, Costos |

---

## Comparación de alternativas clave

### Decisión 1: ECS Fargate vs Alternativas

| Característica | EC2 self-managed | ECS EC2 | **ECS Fargate** | EKS |
|---|---|---|---|---|
| Gestión de servidores | Manual | Semi-manual | **Ninguna** | Manual |
| Costo base mensual | ~$8 (t2.micro) | ~$8 + ECS gratis | **~$2.50** | ~$73 (control plane) |
| Escalado | Manual | Automático | **Automático** | Automático |
| Complejidad | Alta | Media | **Baja** | Muy alta |
| Tiempo de setup | ~2 días | ~1 día | **~2 horas** | ~3 días |

**Veredicto:** Fargate es óptimo para el alcance y presupuesto.

---

### Decisión 2: RDS PostgreSQL vs Alternativas

| Característica | DynamoDB | Aurora | **RDS PostgreSQL** | RDS MySQL |
|---|---|---|---|---|
| Modelo de datos | NoSQL (key-value) | Relacional | **Relacional** | Relacional |
| Transacciones ACID | Sí (TransactWriteItems) | Sí | **Sí** | Sí |
| Costo mensual (Single-AZ) | ~$2 (1M requests) | ~$45 (mínimo) | **~$8.64 (16h/día)** | ~$8.64 |
| Backups | Point-in-time recovery | Automáticos | **Automáticos** | Automáticos |
| Cifrado | Sí | Sí | **Sí (propuesto)** | Sí |

**Veredicto:** PostgreSQL balance perfecto entre features y costo. DynamoDB inadecuado para transacciones complejas, Aurora excede presupuesto.

---

### Decisión 4: S3 + CloudFront vs Alternativas

| Característica | EC2 + Nginx | **S3 + CloudFront** | Amplify | Vercel |
|---|---|---|---|---|
| Costo mensual | ~$8 | **~$0.97** | ~$12 | ~$20 |
| Escalabilidad | Manual | **Automática** | Automática | Automática |
| Caché global | Manual | **Incluida** | Incluida | Incluida |
| SSL/HTTPS | Configurar | **Incluido** | Incluido | Incluido |
| CI/CD | Configurar | Configurar | **Incluido** | Incluido |

**Veredicto:** S3 + CloudFront más barato y suficiente. Amplify/Vercel tienen CI/CD pero exceden presupuesto.

---

## Revisión 6 pilares Well-Architected

| Pilar | ¿Cómo lo cumple nuestro diseño? | Riesgo detectado |
|---|---|---|
| **Excelencia operativa** | CloudFormation (IaC reproducible), CloudWatch logs centralizados, health checks automáticos, backups automáticos RDS | ⚠️ Sin alertas configuradas, sin runbook de incidentes, métricas de negocio no monitoreadas |
| **Seguridad** | RDS cifrado con KMS, Secrets Manager para credenciales, IAM roles de menor privilegio, RDS en subnets privadas, SSL/TLS en ALB | ⚠️ SSH abierto a internet en desarrollo, sin WAF en CloudFront, logs sin cifrar, sin rotación automática de secretos |
| **Fiabilidad** | Backups diarios RDS, ALB con health checks, Auto Scaling | ⚠️ Single-AZ en demo (sin failover automático), RPO 24h, una sola región |
| **Eficiencia rendimiento** | CloudFront CDN global, Fargate escalado automático, conexiones persistentes backend-RDS, db.t3.micro suficiente para carga esperada | ⚠️ Sin caché de queries (Redis/ElastiCache), imágenes sin optimizar, DB en instancia burstable (IOPS limitados) |
| **Optimización de costos** | Fargate pago por uso, operación 16h/día, instancias t3 burstable, Auto Scaling, S3 Standard | ⚠️ ALB cuesta 54% del presupuesto, sin apagado automático nocturno |
| **Sostenibilidad** | Fargate eficiente (sin servidores ociosos), Auto Scaling reduce recursos en baja demanda, CloudFront reduce transferencias redundantes | ⚠️ Instancias 24/7 en desarrollo, sin lifecycle S3, logs indefinidos crecen |

---

## Trade-offs aceptados

| Decisión | Trade-off | Justificación |
|---|---|---|
| Una sola región | Sin DR geográfico | Costo de Multi-Region excede 10x el presupuesto, riesgo aceptable para proyecto académico |
| db.t3.micro | IOPS limitados, sin Read Replicas | Carga esperada <500 pedidos/día, suficiente para demostración |
| Sin ElastiCache | Latencia puede llegar a 100-200ms | Aceptable para tienda pequeña, agregar si latencia >200ms |
| ALB en desarrollo | Costo alto (43% presupuesto) | Necesario para Multi-AZ y health checks, evaluar alternativas post-entrega |
| Backups diarios (RPO 24h) | Pérdida de hasta 24h de datos | Aceptable para tienda no-crítica, mejorar a backups cada 6h si crece |

---

## Decisiones de seguridad

### Implementado

1. **Autenticación:** Sesiones en BD con cookie HttpOnly + CSRF token (8 horas expiración)
2. **Autorización:** Roles `administrador` y `bodega` en BD; clientes sin cuenta (anónimos)
3. **Secretos:** Variable de entorno `DATABASE_URL` (propuesta: migrar a Secrets Manager)
4. **Network:** RDS en subnet privada, Security Groups restrictivos

### Propuesto (no implementado)

5. **Cifrado en tránsito:** SSL/TLS obligatorio en ALB (HTTPS)
6. **Cifrado en reposo:** RDS con KMS, S3 con SSE-S3
7. **Auditoría:** CloudTrail, logs 90 días

---

## Métricas de éxito de las decisiones

| Decisión | Métrica | Objetivo | Resultado |
|---|---|---|---|
| ECS Fargate | Tiempo de despliegue | <15 min | Pendiente (requiere paso 17-19) |
| RDS Single-AZ | Backup/restore | <5 min | Probado (Lab RDS) |
| S3 + CloudFront | Latencia global | <500ms | Pendiente (requiere infraestructura) |
| Presupuesto | Costo mensual total | ≤USD 20 | USD 19.72 (estimado) |
| Auto Scaling | Tiempo de respuesta | <300ms p95 | Pendiente |

---

**Conclusión:** Las decisiones priorizan **bajo costo** y **simplicidad operativa** sin sacrificar los requisitos funcionales y no funcionales del enunciado. Los trade-offs son apropiados para un proyecto académico de 2 meses con presupuesto limitado.

---

**Fecha:** 2026-12-04  
**Revisión:** v1.0  
**Autores:** Rojas, Rios

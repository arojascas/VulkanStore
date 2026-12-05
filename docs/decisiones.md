# Decisiones de arquitectura

## Decisiones principales

| # | Decisión | Alternativas evaluadas | Elegida | Justificación | Pilar asociado |
|---|---|---|---|---|---|
| 1 | **Plataforma de contenedores** | EC2 self-managed, ECS EC2, ECS Fargate, EKS | **ECS Fargate** | No requiere gestión de servidores, escalado automático, pago por uso. EKS es excesivo para el alcance. | Excelencia operativa, Costos |
| 2 | **Base de datos** | DynamoDB, Aurora, RDS PostgreSQL, RDS MySQL | **RDS PostgreSQL** | Relacional (pedidos con transacciones), cifrado nativo, backups automáticos. Aurora es 5x más caro. | Fiabilidad, Seguridad |
| 3 | **Alta disponibilidad** | Single-AZ, Multi-AZ (2 zonas), Multi-AZ (3 zonas), Multi-Region | **Multi-AZ (2 zonas)** | Balance costo/resiliencia. 3 AZs aumenta costo 50% con ganancia marginal. Multi-Region excede presupuesto. | Fiabilidad |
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
| Modelo de datos | NoSQL (documentos) | Relacional | **Relacional** | Relacional |
| Transacciones ACID | Limitadas | Sí | **Sí** | Sí |
| Costo mensual | ~$2 (1M requests) | ~$45 (mínimo) | **~$9.42** | ~$9.42 |
| Backups | Manual (export) | Automáticos | **Automáticos** | Automáticos |
| Cifrado | Sí | Sí | **Sí** | Sí |
| Multi-AZ | Global tables (+$) | Sí (+$) | **Sí (incluido)** | Sí (incluido) |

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
| **Fiabilidad** | Multi-AZ en RDS (failover automático), 2+ tasks ECS en diferentes zonas, ALB con health checks, backups diarios RDS, Auto Scaling | ⚠️ Una sola región (sin DR cross-region), RPO 24h (backups diarios), failover no probado |
| **Eficiencia rendimiento** | CloudFront CDN global, Fargate escalado automático, conexiones persistentes backend-RDS, db.t3.micro suficiente para carga esperada | ⚠️ Sin caché de queries (Redis/ElastiCache), imágenes sin optimizar, DB en instancia burstable (IOPS limitados) |
| **Optimización de costos** | Fargate pago por uso, RDS Reserved Instance 1 año (-28%), instancias t3 burstable, Auto Scaling evita sobre-aprovisionamiento, S3 Standard para volumen bajo | ⚠️ ALB cuesta 43% del presupuesto, sin retención de logs definida, sin shutdown en desarrollo, CloudFront sin límite |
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

## Decisiones de seguridad específicas

1. **Autenticación:** JWT tokens con expiración 24h
2. **Autorización:** Roles (cliente, tienda, bodega) en base de datos
3. **Secretos:** Nunca en código, siempre en Secrets Manager
4. **Cifrado en tránsito:** SSL/TLS obligatorio (ALB listener HTTPS)
5. **Cifrado en reposo:** RDS con KMS, S3 con SSE-S3
6. **Network:** RDS sin IP pública, Security Groups restrictivos
7. **Auditoría:** CloudTrail habilitado, logs retenidos 90 días

---

## Métricas de éxito de las decisiones

| Decisión | Métrica | Objetivo | Resultado |
|---|---|---|---|
| ECS Fargate | Tiempo de despliegue | <15 min | Pendiente |
| RDS Multi-AZ | RTO (failover) | <2 min | Pendiente (probar) |
| S3 + CloudFront | Latencia global | <500ms | Pendiente |
| Presupuesto | Costo mensual total | ≤USD 20 | USD 19.40 (estimado) |
| Auto Scaling | Tiempo de respuesta | <300ms p95 | Pendiente |

---

**Conclusión:** Las decisiones priorizan **bajo costo** y **simplicidad operativa** sin sacrificar los requisitos funcionales y no funcionales del enunciado. Los trade-offs son apropiados para un proyecto académico de 2 meses con presupuesto limitado.

---

**Fecha:** 2026-12-04  
**Revisión:** v1.0  
**Autores:** Rojas, Rios

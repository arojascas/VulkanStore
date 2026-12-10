# Decisiones de arquitectura

## Escenarios usados

Todas las decisiones distinguen estos escenarios:

- **Demo temporal:** Single-AZ, una task por servicio y stack activo 200 horas al mes.
- **Diseño objetivo:** dos AZ, dos o más tasks y RDS Multi-AZ.

El escenario base inicial cuesta $13.20 al mes. En la ejecución del 2026-12-06 se agregó el frontend como segundo servicio ECS porque AWS Academy bloquea CloudFront; el costo ajustado es $18.99. El diseño objetivo supera el presupuesto de $20.

## Decisiones principales

| # | Decisión | Alternativas | Elección y motivo |
|---|---|---|---|
| 1 | Contenedores | EC2, ECS EC2, ECS Fargate, EKS | ECS Fargate evita administrar servidores |
| 2 | Base de datos | DynamoDB, Aurora, RDS PostgreSQL, MySQL | RDS PostgreSQL soporta el modelo relacional y transacciones |
| 3 | Disponibilidad | Single-AZ, Multi-AZ, Multi-Region | Single-AZ en demo; Multi-AZ queda como objetivo |
| 4 | Frontend | EC2, S3/CloudFront, Amplify | S3 privado y CloudFront con OAC (objetivo); la demo corre en ECS |
| 5 | Entrada al API | ALB, NLB, API Gateway | ALB por health checks y rutas HTTP; existe solo con el stack demo |
| 6 | Secretos | Variables, Parameter Store, Secrets Manager | Secrets Manager con `DATABASE_URL` en la demo y en el objetivo |
| 7 | IaC | Manual, Terraform, CDK, CloudFormation | CloudFormation por requisito del curso |
| 8 | Observabilidad | ELK, CloudWatch, servicios externos | CloudWatch con retención de siete días |
| 9 | Cifrado RDS | Sin cifrado, KMS administrada, KMS propia | Cifrado nativo RDS; una llave KMS propia agrega costo mensual |
| 10 | Despliegue | Manual, Jenkins, GitHub Actions | Jenkins por requisito del Lab 04 |
| 11 | Red | Pública, privada con NAT, privada con endpoints | Demo sin NAT; objetivo con subredes privadas y NAT o endpoints |
| 12 | Escalado | Manual, CPU, métrica propia | Una task por servicio en demo; objetivo escala por CPU sobre 70% |

## Alternativas clave

### RDS PostgreSQL

DynamoDB soporta transacciones ACID con `TransactWriteItems`. RDS PostgreSQL se elige porque el dominio usa relaciones entre pedidos, productos e inventario. No se usa una cifra comparativa de Aurora sin fuente.

### ALB

El ALB no se puede apagar. En la demo se crea y borra con CloudFormation. Con 200 horas cuesta $4.52, el 23.8% del total ajustado de $18.99. No es necesario por ser Single-AZ; se mantiene para health checks y para acercar la demo al diseño objetivo.

### Red

El diseño objetivo pone las tasks en subredes privadas. La demo usa una task por servicio con IP pública y entrada limitada al Security Group del ALB. Esta excepción evita NAT Gateway y mantiene el presupuesto.

## Seguridad

### Implementado en la aplicación

1. Sesiones en base de datos.
2. Cookie HttpOnly.
3. Token CSRF.
4. Expiración de sesión de ocho horas.
5. Roles `administrador` y `bodega`.
6. Clientes sin cuenta.

### Implementado en AWS

1. RDS privado y cifrado.
2. S3 privado, con bloqueo de acceso público, SSE-S3 y versionado.
3. Secrets Manager para `DATABASE_URL`.
4. Security Groups: ECS solo desde el ALB y RDS solo desde ECS.
5. Logs con retención de siete días.
6. Escaneo de imágenes ECR al publicar.

### Pendiente o aceptado para la demo

1. HTTPS en el ALB: no hay dominio propio ni certificado; la demo usa HTTP.
2. CloudFront: bloqueado por AWS Academy.
3. CloudTrail, Flow Logs, WAF y alarmas: fuera del alcance y del presupuesto.
4. Rotación automática de secretos: requiere Lambda y un rol que Academy no permite.

## Trade-offs aceptados

| Decisión | Costo o riesgo | Motivo |
|---|---|---|
| Single-AZ en demo | Sin failover automático | Multi-AZ supera el presupuesto |
| Una task | Reinicio visible durante fallos | Suficiente para la demostración |
| Task con IP pública | Mayor superficie de red | Entrada limitada al ALB; evita NAT |
| Stack temporal | No está disponible 24/7 | Lab 05 exige crear y borrar recursos |
| Backup diario | RPO de hasta 24 horas | Proyecto académico no crítico |

## Métricas

| Decisión | Meta | Estado |
|---|---|---|
| Presupuesto demo | Menor o igual a $20 | $18.99 estimado con EC2; $13.04 previstos en diciembre |
| Tests SQLite | 172 recolectados | 170 pasados, 2 omitidos |
| ECS | Despliegue menor a 15 minutos | Cumplido con el pipeline de Jenkins |
| RDS | Restauración documentada | Snapshot 4 min 45 s; restore 7 min 13 s |
| Frontend | Latencia p95 menor a 500 ms | No medida |

## Fuente única

- Los seis pilares y la red están en `docs/arquitectura.md`.
- La aritmética está en `docs/costos.md`.
- Este archivo contiene las decisiones y sus trade-offs.

**Revisión:** v2.0
**Autores:** Rojas, Rios

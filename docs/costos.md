# Costos (FinOps)

## Estimación mensual (Lab 01)

| Concepto | Recurso | Cantidad | Precio unitario | Subtotal (USD/mes) |
|---|---|---|---|---|
| **Compute** | ECS Fargate (0.25 vCPU, 0.5 GB) | ~200 horas/mes | $0.04048/vCPU-hr + $0.004445/GB-hr | $2.47 |
| **Base de datos** | RDS PostgreSQL db.t3.micro (2 vCPU, 1 GB) Single-AZ | 730 horas/mes | $0.018/hora | $13.14 |
| **Almacenamiento RDS** | Almacenamiento gp2 | 20 GB | $0.115/GB-mes | $2.30 |
| **Storage** | S3 Standard | 5 GB | $0.023/GB-mes | $0.12 |
| **CDN** | CloudFront | 10 GB transferencia | $0.085/GB (primeros 10 TB) | $0.85 |
| **Red** | Application Load Balancer | 730 horas + 1 GB procesado | $0.0225/hr + $0.008/GB | $16.43 |
| **Otros** | CloudWatch Logs, backups | Estimado | - | $1.00 |
| | | | **TOTAL ESTIMADO** | **$36.31** |

## Comparación con presupuesto

| Item | Valor |
|---|---|
| Presupuesto objetivo | USD 20.00 |
| Estimación inicial | USD 36.31 |
| **Diferencia** | **+USD 16.31 (82% sobre presupuesto)** |

## Optimizaciones propuestas para cumplir USD 20

| # | Optimización | Ahorro estimado | Riesgo |
|---|---|---|---|
| 1 | Usar RDS Reserved Instance 1 año (sin pago inicial) | -$3.72/mes (28% menos) | Ninguno - compromiso 1 año |
| 2 | Reducir ALB: usar un solo listener HTTP + reglas | -$8.00/mes aprox | Ninguno - suficiente para lab |
| 3 | Reducir storage RDS a 10 GB | -$1.15/mes | Bajo - suficiente para demo |
| 4 | Limitar logs CloudWatch (retención 7 días) | -$0.50/mes | Bajo - suficiente para debug |
| 5 | Fargate Spot para tareas no críticas | -$1.00/mes (20-30% descuento) | Medio - puede interrumpirse |
| | | **TOTAL AHORRO** | **-$14.37/mes** |
| | | **NUEVO ESTIMADO** | **$21.94/mes** |

**Ajuste adicional:** reducir horas de operación a 16h/día en desarrollo (apagar por las noches) → ahorro adicional de ~$2.50/mes → **$19.44/mes** ✅

## Desglose por servicio (optimizado)

| Concepto | Estimado (USD/mes) | Real (USD/mes) | Diferencia y causa |
|---|---|---|---|
| ECS Fargate | $1.65 | - | - |
| RDS PostgreSQL | $6.60 | - | - |
| S3 + CloudFront | $0.97 | - | - |
| ALB | $8.43 | - | - |
| Otros (logs, backups) | $1.75 | - | - |
| **TOTAL** | **$19.40** | **Pendiente** | **- 3% bajo presupuesto** |

**Optimizaciones aplicadas:**
- Reserved Instance RDS 1 año sin pago inicial (28% descuento)
- Almacenamiento RDS reducido a 10 GB
- ALB simplificado con un solo listener
- CloudWatch Logs con retención 7 días
- Operación 16h/día en desarrollo (apagar en la noche)
- Fargate Spot para tareas de procesamiento asíncrono

**Presupuesto objetivo del enunciado:** USD 20.00/mes

**Herramientas usadas:**
- [AWS Pricing Calculator](https://calculator.aws)
- Precios verificados: 2026-12-03
- Región: us-east-1 (N. Virginia)

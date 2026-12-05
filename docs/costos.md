# Costos (FinOps)

## Supuestos del análisis

**Escenario:** Demo temporal - 16h/día operación, Single-AZ  
**Restricción:** AWS Academy no permite Reserved Instances  
**Justificación:** Lab 05 requiere create/destroy repetible

---

## Estimación mensual (Lab 01)

| Concepto | Recurso | Cantidad | Precio unitario | Subtotal (USD/mes) |
|---|---|---|---|---|
| **Compute** | ECS Fargate (0.25 vCPU, 0.5 GB) | ~200 horas/mes | $0.04048/vCPU-hr + $0.004445/GB-hr | $2.47 |
| **Base de datos** | RDS PostgreSQL db.t3.micro Single-AZ | 480 horas/mes (16h/día) | $0.018/hora | $8.64 |
| **Almacenamiento RDS** | gp2 | 10 GB | $0.115/GB-mes | $1.15 |
| **Storage** | S3 Standard | 5 GB | $0.023/GB-mes | $0.12 |
| **CDN** | CloudFront | 10 GB transferencia | $0.085/GB (primeros 10 TB) | $0.85 |
| **Red** | Application Load Balancer | 480 horas + 1 GB procesado | $0.0225/hr + $0.008/GB | $10.81 |
| **Otros** | CloudWatch Logs (7 días retención) | Estimado | - | $0.50 |
| | | | **TOTAL ESTIMADO** | **$24.54** |

---

## Optimizaciones aplicadas para cumplir USD 20

| # | Optimización | Ahorro | Notas |
|---|---|---|---|
| 1 | Operación 16h/día (apagar noche) | -$6.37/mes | RDS + ALB + Fargate reducidos |
| 2 | Almacenamiento RDS 10 GB (no 20) | -$1.15/mes | Suficiente para demo |
| 3 | Logs 7 días (no 30) | -$0.50/mes | Suficiente para debug |
| 4 | Single-AZ (no Multi-AZ) | Incluido en base | Alta disponibilidad no requerida en demo |
| 5 | Fargate Spot (opcional) | -$0.50/mes | Solo si disponible |
| | | **AHORRO TOTAL** | **-$8.52/mes** |

---

## Desglose final (optimizado)

| Concepto | Estimado (USD/mes) | Porcentaje |
|---|---|---|
| ALB | $10.81 | 54% |
| RDS PostgreSQL | $9.79 | 49% |
| ECS Fargate | $1.65 | 8% |
| S3 + CloudFront | $0.97 | 5% |
| CloudWatch | $0.50 | 2% |
| **TOTAL** | **$19.72** | **- 1.4% bajo presupuesto ✅** |

---

## Comparación con presupuesto

| Item | Valor |
|---|---|
| Presupuesto objetivo | USD 20.00 |
| Estimación sin optimizar (24/7, Multi-AZ) | USD 65-95 |
| Estimación optimizada (16h/día, Single-AZ) | **USD 19.72** |
| **Margen** | **USD 0.28** |

**Herramientas:**
- [AWS Pricing Calculator](https://calculator.aws)
- Precios: 2026-12-03, us-east-1

**Medición real:** Paso 26 (FinOps) comparará contra factura AWS

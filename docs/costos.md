# Costos (FinOps)

## Escenario presupuestado

La estimación corresponde a una **demo temporal**, no a un servicio estable.

- Región: `us-east-1`.
- Stack activo: 200 horas al mes.
- Una task Fargate: 0.25 vCPU y 0.5 GB.
- RDS PostgreSQL `db.t3.micro` Single-AZ.
- ALB creado y borrado junto con el stack.
- Sin NAT Gateway: la task usa IP pública y solo acepta tráfico del Security Group del ALB.
- S3, CloudFront y almacenamiento RDS permanecen durante el mes.
- AWS Academy no permite Reserved Instances.

El ALB no se puede pausar. Las 200 horas exigen borrar el stack cuando termina cada sesión, como pide el Lab 05.

## Estimación mensual de la demo

| Recurso | Cálculo | USD/mes |
|---|---:|---:|
| ECS Fargate | 200 h × (0.25 × $0.04048 + 0.5 × $0.004445) | $2.47 |
| RDS `db.t3.micro` Single-AZ | 200 h × $0.018 | $3.60 |
| RDS gp2 | 10 GB × $0.115 | $1.15 |
| Application Load Balancer | 200 h × $0.0225 + 1 GB × $0.008 | $4.51 |
| S3 Standard | 5 GB × $0.023 | $0.12 |
| CloudFront | 10 GB × $0.085 | $0.85 |
| CloudWatch Logs | Estimado, retención de 7 días | $0.50 |
| NAT Gateway | No usado en la demo | $0.00 |
| **Total** |  | **$13.20** |

## Peso por grupo

| Grupo | USD/mes | Porcentaje |
|---|---:|---:|
| RDS, incluido almacenamiento | $4.75 | 36.0% |
| ALB | $4.51 | 34.2% |
| ECS Fargate | $2.47 | 18.7% |
| S3 y CloudFront | $0.97 | 7.3% |
| CloudWatch | $0.50 | 3.8% |
| **Total** | **$13.20** | **100.0%** |

## Comparación con el presupuesto

| Concepto | Valor |
|---|---:|
| Presupuesto | $20.00 |
| Demo temporal | $13.20 |
| Margen | $6.80 |

## Diseño objetivo fuera del presupuesto

El diseño objetivo usa dos AZ, dos tasks, RDS Multi-AZ y salida privada mediante NAT o VPC endpoints. Ese diseño supera el presupuesto académico y no forma parte de la estimación de $13.20.

## Control de costo

1. Crear el stack solo para pruebas y demostraciones.
2. Borrar ALB, ECS y RDS al terminar.
3. Conservar solo evidencias y recursos estáticos necesarios.
4. Mantener logs durante siete días.
5. Comparar esta estimación con AWS Cost Explorer en el paso 26.

## Ajuste por la demo desplegada

La demo real usa dos servicios ECS Fargate (frontend y backend) y dos EC2 `t3.micro` (Lab 02/03 y Jenkins). CloudFront no se usa porque está bloqueado.

| Recurso | USD/mes estimado |
|---|---:|
| RDS, incluido almacenamiento | $4.75 |
| ALB | $4.51 |
| 2 tasks Fargate | $4.94 |
| S3 | $0.12 |
| CloudWatch | $0.50 |
| 2 EC2 t3.micro, 200 h | $4.16 |
| **Total** | **$18.98** |

Margen estimado: **$1.02** si ambos EC2 y el stack se mantienen 200 horas. Para el laboratorio se borran al terminar.

**Fuente de precio:** AWS Pricing Calculator, `us-east-1`, consulta del 2026-12-03.

## Verificación con el Pricing Calculator

Estimación pública del 2026-12-09: [enlace](https://calculator.aws/#/estimate?id=d6edffbd4fdef53bb190f3f7024d5ceaa347d0ab). Evidencia en `evidencias/lab01-costos/`.

| Escenario | USD/mes |
|---|---:|
| Calculator, ALB de 730 h y 20 GB de RDS | 32.11 |
| Con ALB de 200 h y 20 GB de RDS | 20.14 |
| Con ALB de 200 h y 10 GB de RDS (stack real) | 18.99 |

El Calculator no permite configurar horas para el ALB y exige 20 GB de RDS. El presupuesto de USD 20 solo se cumple si el ALB existe unas 200 h al mes. Con el ALB encendido todo el mes el total es USD 32.11.

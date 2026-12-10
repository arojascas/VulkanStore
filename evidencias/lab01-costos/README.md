# Lab 01 - Costos estimados

## Estado

| Parte | Estado |
|---|---|
| Cálculo manual por servicio | Hecho en `docs/costos.md` |
| Estimación en AWS Pricing Calculator | Hecha el 2026-12-09, `us-east-1` |
| Capturas del Pricing Calculator | Resumen, tabla de servicios y enlace |
| Enlace público de la estimación | `enlace-estimacion.txt` (vence en 1 año) |
| Capturas de la configuración de cada servicio | Hechas (04 a 12) |

## Resultado del Calculator

Enlace: [estimación pública](https://calculator.aws/#/estimate?id=d6edffbd4fdef53bb190f3f7024d5ceaa347d0ab)

| Servicio | Datos cargados | USD/mes |
|---|---|---:|
| RDS for PostgreSQL | `db.t3.micro`, 1 nodo, Single-AZ, On-Demand, 200 h, 20 GB gp2, sin Proxy ni Database Insights | 5.90 |
| Elastic Load Balancing | 1 ALB (mínimo permitido), 0.01 GB por hora | 16.49 |
| AWS Fargate | 2 tareas al mes, 200 h cada una, 0.25 vCPU, 0.5 GB, Linux x86 | 4.94 |
| S3 Standard | 5 GB | 0.12 |
| CloudWatch | 1 GB de logs estándar | 0.50 |
| EC2 | 2 × `t3.micro`, Linux, On-Demand, 200 h | 4.16 |
| **Total Calculator** | | **32.11** |

Total de 12 meses: USD 385.32.

## Por qué el Calculator da más que `docs/costos.md`

1. **El ALB no admite horas.** El Calculator exige al menos 1 ALB y lo cobra 730 h al mes. Cuesta USD 16.49. Con 200 h cuesta cerca de USD 4.52 (200 h × USD 0.0225 más unos USD 0.02 de LCU).
2. **El almacenamiento de RDS tiene un mínimo de 20 GB en el Calculator.** El cálculo manual usaba 10 GB, igual que `iac/main.yaml` (`AllocatedStorage: 10`). Eso suma USD 1.15.

Conciliación:

| Concepto | USD/mes |
|---|---:|
| Total Calculator | 32.11 |
| Menos ALB de 730 h | -16.49 |
| Más ALB de 200 h | +4.52 |
| **Total con ALB de 200 h** | **20.14** |
| Menos 10 GB de RDS (el stack real) | -1.15 |
| **Total con ALB de 200 h y 10 GB** | **18.99** |

El valor de `docs/costos.md` (USD 18.99) coincide con la última fila.

## Qué significa para el presupuesto

- Con el ALB creado solo durante 200 h al mes, la demo queda en USD 18.99 y cumple USD 20.
- Con el ALB encendido todo el mes, el total es USD 32.11 y supera el presupuesto.
- Con 20 GB de RDS y ALB de 200 h, el total es USD 20.14 y supera USD 20 por 14 centavos.
- Los dos EC2 no incluyen volúmenes EBS ni transferencia de datos.

## Capturas

- `01-resumen-estimacion.png`: total mensual y total de 12 meses.
- `02-servicios-tabla.png`: los seis servicios con su costo.
- `03-enlace-compartir.png`: enlace público guardado.
- `enlace-estimacion.txt`: enlace en texto.
- `04-rds-instancia.png`: `db.t3.micro`, 200 Hours/Month, Single-AZ.
- `05-rds-almacenamiento.png`: sin RDS Proxy, gp2 de 20 GB.
- `06-alb.png`: 1 ALB, USD 16.49.
- `07-fargate.png`: 2 tareas al mes, 200 horas, USD 4.94.
- `08-s3.png`: 5 GB al mes, USD 0.12.
- `09-cloudwatch.png`: 1 GB de logs estándar, USD 0.50.
- `10-ec2.png`: Linux, instancias compartidas, 2 instancias, USD 4.16.
- `11-ec2-instancia.png`: instancia elegida `t3.micro`, 2 vCPU, 1 GiB.
- `12-ec2-uso.png`: On-Demand, 200 Hours / Month.

## Notas sobre las capturas

- CloudWatch asume 1 mes de retención de logs. `docs/costos.md` supone 7 días. El costo mostrado es USD 0.50 en ambos casos.
- EC2 no incluye volúmenes EBS ni transferencia de datos.

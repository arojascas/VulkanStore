# Lab 01 - Costos estimados

## Estado

| Parte | Estado |
|---|---|
| Cálculo manual por servicio | Hecho en `docs/costos.md` |
| Estimación en AWS Pricing Calculator | Pendiente |
| Capturas del Pricing Calculator | Pendientes |
| Enlace público de la estimación | Pendiente |

No hay capturas del Pricing Calculator en esta carpeta. El cálculo manual no reemplaza esa evidencia.

## Escenario

- Región: US East (N. Virginia), `us-east-1`.
- Stack activo: 200 horas al mes.
- Presupuesto: USD 20 al mes.
- Total manual de la demo desplegada: **USD 18.98**.
- Fuente: `docs/costos.md`, sección "Ajuste por la demo desplegada".

## Datos para cargar en el Pricing Calculator

Crear una estimación en [AWS Pricing Calculator](https://calculator.aws/#/createCalculator) y agregar estos servicios.

| # | Servicio | Datos a escribir | Manual (USD/mes) |
|---|---|---|---:|
| 1 | Amazon RDS for PostgreSQL | `db.t3.micro`, Single-AZ, On-Demand, 200 h, 10 GB gp2 | 4.75 |
| 2 | Application Load Balancer | 1 ALB, 200 h, tráfico bajo (1 GB al mes) | 4.51 |
| 3 | AWS Fargate | 2 tasks, 0.25 vCPU y 0.5 GB cada una, 200 h, Linux x86 | 4.94 |
| 4 | Amazon S3 Standard | 5 GB almacenados | 0.12 |
| 5 | Amazon CloudWatch | Logs con retención de 7 días, uso bajo | 0.50 |
| 6 | Amazon EC2 | 2 instancias `t3.micro`, Linux, On-Demand, 200 h | 4.16 |
| | **Total manual** | | **18.98** |

CloudFront no se agrega porque está bloqueado en la demo (`docs/costos.md`).

El Pricing Calculator puede dar un ALB algo mayor. Cobra horas más unidades de capacidad (LCU). Si el total del Calculator cambia, ese valor manda y se actualiza `docs/costos.md`.

## Capturas que faltan

Guardar cada PNG en esta carpeta.

- [ ] `01-resumen-estimacion.png`: total mensual de la estimación.
- [ ] `02-rds.png`: configuración de RDS.
- [ ] `03-alb.png`: configuración del ALB.
- [ ] `04-fargate.png`: configuración de Fargate.
- [ ] `05-ec2.png`: configuración de las dos EC2.
- [ ] `06-s3-cloudwatch.png`: S3 y CloudWatch.
- [ ] `enlace-estimacion.txt`: enlace público de "Share" de la estimación.

## Cierre del lab

1. Comparar el total del Calculator con USD 20.
2. Si difiere del manual, actualizar `docs/costos.md`.
3. Marcar este lab como completado solo con las capturas en la carpeta.

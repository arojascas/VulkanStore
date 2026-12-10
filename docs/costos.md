# Costos (FinOps)

## Escenario presupuestado

La estimación corresponde a una **demo temporal**, no a un servicio estable.

- Región: `us-east-1`.
- Stack activo: 200 horas al mes.
- Escenario base: una task Fargate de 0.25 vCPU y 0.5 GB.
- RDS PostgreSQL `db.t3.micro` Single-AZ.
- ALB creado y borrado junto con el stack.
- Sin NAT Gateway: la task usa IP pública y solo acepta tráfico del Security Group del ALB.
- Escenario base: S3, CloudFront y almacenamiento RDS permanecen durante el mes.
- Demo final: dos tasks Fargate, sin CloudFront y con dos EC2 de laboratorio.
- AWS Academy no permite Reserved Instances.

El ALB no se puede pausar. Las 200 horas exigen borrar el stack cuando termina cada sesión, como pide el Lab 05.

## Escenario base inicial (una task y CloudFront)

Esta tabla es la estimación inicial. No es la demo final: al bloquearse CloudFront se agregó un segundo servicio ECS y el total ajustado pasó a USD 18.99.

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
| Escenario base inicial | $13.20 |
| Margen | $6.80 |

## Diseño objetivo fuera del presupuesto

El diseño objetivo usa dos AZ, dos tasks, RDS Multi-AZ y salida privada mediante NAT o VPC endpoints. Ese diseño supera el presupuesto académico y no forma parte del escenario base.

## Control de costo

1. Crear el stack solo para pruebas y demostraciones.
2. Borrar ALB, ECS y RDS al terminar.
3. Conservar solo evidencias y recursos estáticos necesarios.
4. Mantener logs durante siete días.
5. Comparar esta estimación con el costo parcial en la sección de costos de diciembre.

## Ajuste por la demo desplegada

La demo real usa dos servicios ECS Fargate (frontend y backend) y dos EC2 `t3.micro` (Lab 02/03 y Jenkins). CloudFront no se usa porque está bloqueado.

| Recurso | USD/mes estimado |
|---|---:|
| RDS, incluido almacenamiento | $4.75 |
| ALB | $4.52 |
| 2 tasks Fargate | $4.94 |
| S3 | $0.12 |
| CloudWatch | $0.50 |
| 2 EC2 t3.micro, 200 h | $4.16 |
| **Total** | **$18.99** |

Margen estimado: **$1.01** si ambos EC2 y el stack se mantienen 200 horas. Para el laboratorio se borran al terminar.

El ALB se muestra con $4.52 para que la suma de centavos coincida con el total redondeado. La fórmula exacta da $4.508.

**Fuente de precio:** AWS Pricing Calculator, `us-east-1`, consulta del 2026-12-09; cálculo manual base del 2026-12-03.

## Verificación con el Pricing Calculator

Estimación pública del 2026-12-09: [enlace](https://calculator.aws/#/estimate?id=d6edffbd4fdef53bb190f3f7024d5ceaa347d0ab). Evidencia en `evidencias/lab01-costos/`.

| Escenario | USD/mes |
|---|---:|
| Calculator, ALB de 730 h y 20 GB de RDS | 32.11 |
| Con ALB de 200 h y 20 GB de RDS | 20.14 |
| Con ALB de 200 h y 10 GB de RDS (stack real) | 18.99 |

El Calculator no permite configurar horas para el ALB y exige 20 GB de RDS. Con el ALB durante 200 h y 10 GB, el total es USD 18.99 y cumple el presupuesto. Con 20 GB sube a USD 20.14 y lo supera por 14 centavos. Con el ALB encendido todo el mes el total es USD 32.11.

## Costos de diciembre de 2026 (corte al 10)

AWS Academy no expone facturas ni el desglose por servicio: la página `Facturas` responde `Necesita permisos` y `ce:ListCostAllocationTags` devuelve `AccessDenied`. El dato disponible es el widget `Costo y uso` de la consola.

| Concepto | Valor |
|---|---:|
| Costo del mes en curso al 2026-12-10 | USD 9.14 |
| Previsión de fin de mes | USD 13.04 |
| Presupuesto del laboratorio | USD 21 de 50 |
| Estimación de la demo, 200 h y 10 GB | USD 18.99 |
| Diferencia de referencia, cuenta completa vs demo | -USD 5.95 |

El costo parcial es de toda la cuenta e incluye las EC2 de los laboratorios y otros recursos del entorno, como dos instancias de otros proyectos. La estimación es solo de la demo. Por eso la diferencia de -USD 5.95 es una referencia y no una desviación homogénea: la previsión también es menor porque el stack se desplegó el 6 de diciembre y no ha consumido las 200 horas completas. Si el ALB se dejara 730 horas, el escenario del Calculator sube a USD 32.11 y supera el presupuesto.

Cost Explorer de la cuenta miembro devuelve importes cercanos a cero y una previsión de USD 3.90. La consola muestra USD 13.04. La diferencia viene de la consolidación de facturación de Academy. Se usa el widget de la consola como dato visible, no como desglose por servicio.

Evidencia: `evidencias/finops-costos/README.md`, `evidencias/finops-costos/01-consola-costos.png` y `evidencias/finops-costos/02-presupuesto-academy.png`.

## Optimizaciones de cierre

1. Borrar el stack `vulkanstore-demo` después del video y la regresión.
2. Borrar el snapshot `vulkanstore-postgres-backup-20261209-2137` al terminar la sustentación.
3. Apagar las EC2 `vulkanstore-lab` y `vulkanstore-jenkins` cuando no se usen.
4. Vaciar el bucket S3 antes de borrar el stack.
5. Mantener la retención de logs en siete días.

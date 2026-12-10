# Arquitectura VulkanStore

## Alcance

El proyecto separa dos escenarios:

| Escenario | Uso | Disponibilidad | Costo estimado |
|---|---|---|---:|
| Demo temporal | Entrega y laboratorios | Single-AZ, una task por servicio | $18.99 con dos EC2 de labs |
| Diseño objetivo | Referencia de producción | Dos AZ, dos o más tasks, RDS Multi-AZ | Fuera del presupuesto |

La demo es el despliegue presupuestado. El diseño objetivo cumple el paso 14 y aparece en `docs/arquitectura.png`.

## Diseño objetivo: dos zonas

```text
Usuarios
  ├── CloudFront ──OAC──> S3 privado
  └── Internet Gateway ──> ALB en subredes públicas A/B
                               ├──> ECS A, subred privada
                               └──> ECS B, subred privada
                                      │
                         RDS PostgreSQL Multi-AZ
                         Primary A <──sync──> Standby B

ECS ──> NAT Gateway o VPC endpoints ──> ECR, CloudWatch, Secrets Manager
```

El standby de RDS permite failover. No es una réplica de lectura.

## Despliegue de demo

```text
Usuarios ──HTTP──> ALB público ──> dos tasks ECS: frontend y backend
                                          │
                                RDS Single-AZ privado

S3 privado ──assets──> frontend ECS (CloudFront bloqueado)
```

Las tasks usan IP pública para descargar imágenes y enviar logs. Sus Security Groups solo permiten entrada desde el ALB. Esta excepción evita el costo del NAT Gateway.

El stack completo existe unas 200 horas al mes. CloudFormation lo borra al terminar cada sesión.

### Desviación temporal: CloudFront bloqueado

La política de AWS Academy no permite `cloudfront:*` en este laboratorio. Para no dejar la demo sin frontend, se desplegaron dos servicios ECS Fargate detrás del ALB: `/*` va al frontend Nginx y `/api/*` va al backend. El bucket S3 privado ya contiene los assets. Para habilitar CloudFront falta agregar la política OAC. Esta desviación se documenta en `docs/despliegue-aws.md` y en las evidencias.

## Componentes

| Componente | Demo temporal | Diseño objetivo |
|---|---|---|
| Frontend | S3 privado con assets; servido por ECS mientras CloudFront está bloqueado | S3 privado y CloudFront con OAC |
| Backend | Una task Fargate | Dos o más tasks en dos AZ |
| Balanceo | ALB mientras exista el stack | ALB permanente en dos subredes públicas |
| Base de datos | RDS PostgreSQL Single-AZ | RDS PostgreSQL Multi-AZ |
| Salida a AWS | IP pública controlada por SG | NAT Gateway o VPC endpoints |
| Logs | CloudWatch, siete días | CloudWatch con alarmas |
| Secretos | Secrets Manager con `DATABASE_URL` | Secrets Manager |

## Red

- VPC: `10.0.0.0/16`.
- ALB: subred pública con ruta al Internet Gateway.
- Demo: una task por servicio en subred pública, sin entrada directa desde Internet.
- Diseño objetivo: tasks en subredes privadas A y B.
- RDS: subred privada sin IP pública.
- S3: bucket privado. En el diseño objetivo se accede desde CloudFront con OAC; en la demo el frontend se sirve desde ECS.

## Well-Architected

| Pilar | Diseño | Riesgo y medida |
|---|---|---|
| Excelencia operativa | CloudFormation, health checks y logs | Faltan alarmas y runbook |
| Seguridad | RDS privado, Security Groups, OAC e IAM | La IP pública de la task demo es una excepción temporal |
| Fiabilidad | Backups diarios; Multi-AZ en el objetivo | La demo Single-AZ no tolera fallos de AZ |
| Rendimiento | CloudFront y escalado Fargate | Falta medir latencia p95 |
| Costos | Stack temporal de 200 h, sin NAT | El diseño objetivo supera $20 |
| Sostenibilidad | Recursos borrados fuera de uso | Falta lifecycle de S3 |

## Recuperación

| Escenario | RPO | RTO |
|---|---:|---:|
| Demo Single-AZ | 24 h, backup diario | Depende de restaurar RDS y recrear el stack |
| Objetivo Multi-AZ | Menor al intervalo de backup; failover síncrono | Se debe medir en una prueba real |

No se afirma un RTO sin una medición.

## Riesgos aceptados para la demo

- Una sola AZ.
- Dos tasks Fargate: frontend y backend.
- IP pública en la task, limitada por Security Group.
- Sin NAT Gateway.
- Stack no disponible fuera de las sesiones programadas.

Estas excepciones mantienen el costo estimado en $18.99 con las dos EC2 de laboratorio.

## Entregables

- Diagrama PNG: `docs/arquitectura.png`.
- Fuente textual: `docs/arquitectura-draw.txt`.
- Costos: `docs/costos.md`.
- Decisiones: `docs/decisiones.md`.

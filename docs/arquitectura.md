# Arquitectura VulkanStore

## Diagrama de arquitectura con zonas de disponibilidad

```
┌─────────────────────────────────────────────────────────────────────────┐
│                            Internet / Usuarios                           │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                    ┌────────────▼─────────────┐
                    │   CloudFront (CDN)       │
                    │   - Frontend estático     │
                    │   - Caché global          │
                    └────┬──────────────────────┘
                         │
        ┌────────────────┼─────────────────┐
        │                │                 │
        │        ┌───────▼────────┐        │
        │        │   S3 Bucket    │        │
        │        │  - Frontend    │        │
        │        │  - Imágenes    │        │
        │        └────────────────┘        │
        │                                  │
        │  ┌───────────────────────────┐  │
        └──►  Application Load Balancer ◄──┘
           │  - SSL/TLS termination    │
           │  - Health checks          │
           └──┬───────────────────┬────┘
              │                   │
┌─────────────▼──────────────┐   │   ┌──────────────────────────┐
│  Availability Zone A       │   │   │  Availability Zone B     │
│                            │   │   │                          │
│  ┌──────────────────────┐  │   │   │  ┌──────────────────┐   │
│  │  Private Subnet A    │  │   │   │  │ Private Subnet B │   │
│  │  10.0.1.0/24         │  │   │   │  │ 10.0.2.0/24      │   │
│  │                      │  │   │   │  │                  │   │
│  │  ┌────────────────┐  │  │   │   │  │ ┌──────────────┐ │   │
│  │  │  ECS Fargate   │  │  │   │   │  │ │ ECS Fargate  │ │   │
│  │  │  Task 1        │◄─┼──┼───┼───┼──┼─┤ Task 2       │ │   │
│  │  │  - Backend API │  │  │   │   │  │ │ - Backend API│ │   │
│  │  │  - Flask       │  │  │   │   │  │ │ - Flask      │ │   │
│  │  └────┬───────────┘  │  │   │   │  │ └──┬───────────┘ │   │
│  │       │              │  │   │   │  │    │             │   │
│  └───────┼──────────────┘  │   │   │  └────┼─────────────┘   │
│          │                 │   │   │       │                 │
│  ┌───────▼──────────────┐  │   │   │  ┌────▼──────────────┐  │
│  │  RDS Subnet A        │  │   │   │  │  RDS Subnet B     │  │
│  │  10.0.11.0/24        │  │   │   │  │  10.0.12.0/24     │  │
│  │                      │  │   │   │  │                   │  │
│  │  ┌────────────────┐  │  │   │   │  │  ┌──────────────┐ │  │
│  │  │  RDS Primary   │  │  │   │   │  │  │ RDS Standby  │ │  │
│  │  │  PostgreSQL    │◄─┼──┼───┼───┼──┼─►│ (Multi-AZ)   │ │  │
│  │  │  - Cifrado     │  │  │   │   │  │  │ - Réplica    │ │  │
│  │  │  - Backups     │  │  │   │   │  │  │ - Failover   │ │  │
│  │  └────────────────┘  │  │   │   │  │  └──────────────┘ │  │
│  └──────────────────────┘  │   │   │  └───────────────────┘  │
│                            │   │   │                          │
└────────────────────────────┘   │   └──────────────────────────┘
                                 │
              ┌──────────────────▼──────────────────┐
              │        Servicios compartidos        │
              │                                     │
              │  - CloudWatch (logs y métricas)     │
              │  - Secrets Manager (credenciales)   │
              │  - IAM Roles                        │
              │  - KMS (cifrado)                    │
              └─────────────────────────────────────┘
```

## Componentes principales

### Frontend
- **CloudFront**: CDN global, reduce latencia
- **S3**: Almacenamiento estático (HTML, CSS, JS, imágenes)
- **Caché**: Edge locations en múltiples regiones

### Backend
- **ECS Fargate**: Contenedores sin gestión de servidores
- **Tasks**: Mínimo 2 réplicas en diferentes AZ
- **Auto Scaling**: Escala según CPU/memoria

### Base de datos
- **RDS PostgreSQL**: Base de datos relacional cifrada
- **Multi-AZ**: Réplica síncrona en otra zona
- **Backups**: Automáticos diarios, retención 7 días

### Red
- **ALB**: Balanceo entre zonas, SSL/TLS
- **VPC**: Red privada 10.0.0.0/16
- **Subnets**: Privadas para backend y RDS

## Análisis Well-Architected Framework

### 1. Excelencia operativa

**¿Cómo lo cumple nuestro diseño?**
- Infrastructure as Code con CloudFormation (reproducible)
- CloudWatch para logs y métricas centralizados
- Health checks automáticos en ALB y ECS
- Backups automáticos de RDS

**Riesgo detectado:**
- No hay monitoreo de métricas de negocio (pedidos/hora)
- Falta runbook para incidentes comunes
- No hay alertas configuradas para fallos

**Mitigación:** Crear alarmas CloudWatch para tasa de errores, latencia y disponibilidad.

---

### 2. Seguridad

**¿Cómo lo cumple nuestro diseño?**
- RDS cifrado en reposo con KMS
- Secretos en AWS Secrets Manager (no en código)
- IAM roles con permisos mínimos
- RDS en subnets privadas (sin acceso desde internet)
- Security Groups restrictivos
- SSL/TLS en ALB

**Riesgo detectado:**
- SSH abierto desde cualquier IP en desarrollo
- No hay WAF en CloudFront
- Logs sin cifrado
- No hay rotación automática de secretos

**Mitigación:** Implementar WAF básico, restringir SSH, habilitar rotación de credenciales.

---

### 3. Fiabilidad

**¿Cómo lo cumple nuestro diseño?**
- Multi-AZ en RDS (failover automático)
- Mínimo 2 tasks ECS en diferentes zonas
- ALB distribuye tráfico entre zonas
- Backups diarios de RDS
- Auto Scaling responde a fallos

**Riesgo detectado:**
- Una sola región (us-east-1)
- No hay DR (disaster recovery) cross-region
- Falta prueba de failover documentada
- RPO de 24h (backups diarios)

**Mitigación:** Documentar RTO/RPO aceptables, probar failover mensualmente.

---

### 4. Eficiencia de rendimiento

**¿Cómo lo cumple nuestro diseño?**
- CloudFront reduce latencia global
- Fargate escala automáticamente según carga
- RDS db.t3.micro suficiente para 100-500 pedidos/día
- Conexiones persistentes entre backend y RDS

**Riesgo detectado:**
- Sin caché de queries en backend (Redis/ElastiCache)
- Imágenes no optimizadas (pueden ser grandes)
- No hay CDN caché invalidation automatizado
- DB en instancia t3.micro (limitada en IOPS)

**Mitigación:** Evaluar ElastiCache si latencia > 200ms, optimizar imágenes a WebP.

---

### 5. Optimización de costos

**¿Cómo lo cumple nuestro diseño?**
- Fargate paga solo por uso (no hay servidores idle)
- RDS Reserved Instance 1 año (28% ahorro)
- S3 Standard suficiente (volumen bajo)
- Instancias t3 (burstable, baratas)
- Auto Scaling evita sobre-aprovisionamiento

**Riesgo detectado:**
- ALB cuesta ~$16/mes (43% del presupuesto)
- Sin política de retención de logs (crecen indefinidamente)
- CloudFront sin límite de transferencia configurado
- No hay shutdown automático en desarrollo

**Mitigación:** Evaluar usar solo target groups directos en desarrollo, retención logs 7 días.

---

### 6. Sostenibilidad

**¿Cómo lo cumple nuestro diseño?**
- Fargate más eficiente que EC2 (sin servidores ociosos)
- Auto Scaling reduce recursos en baja demanda
- Región us-east-1 tiene energía renovable parcial
- CloudFront reduce transferencias innecesarias

**Riesgo detectado:**
- Instancias corren 24/7 en desarrollo (desperdicio)
- No hay política de lifecycle en S3 (archivos viejos acumulan)
- Logs indefinidos consumen almacenamiento

**Mitigación:** Apagar recursos en desarrollo fuera de horario laboral, lifecycle S3 a Glacier después de 90 días.

---

## Resumen de riesgos priorizados

| Pilar | Riesgo | Severidad | Acción |
|---|---|---|---|
| Fiabilidad | Una sola región | Media | Aceptado - costo vs beneficio |
| Seguridad | SSH abierto a internet | Alta | Restringir a IP conocida |
| Costos | ALB cuesta 43% del presupuesto | Media | Evaluar alternativas en dev |
| Operacional | Sin alertas configuradas | Alta | Crear alarmas básicas |
| Rendimiento | Sin caché de queries | Baja | Evaluar si latencia > 200ms |
| Sostenibilidad | Recursos 24/7 en desarrollo | Media | Apagar por las noches |

## Decisión de zonas de disponibilidad

Usamos **2 zonas de disponibilidad** (us-east-1a y us-east-1b):

**Ventajas:**
- Resiliencia ante fallo de datacenter
- RDS Multi-AZ con failover automático
- ECS distribuye tasks automáticamente
- Costo incremental bajo (~5% más)

**Alternativas descartadas:**
- 1 AZ: No cumple requisito de disponibilidad
- 3+ AZs: Costo 50% mayor sin beneficio proporcional

**Conclusión:** 2 AZs es el equilibrio óptimo para un proyecto académico con presupuesto limitado.

# Lab 06: Auditoría de Seguridad

## Objetivo
Auditar IAM, puertos, cifrado y credenciales; documentar hallazgos y correcciones con PR.

## Checklist de seguridad

### 1. IAM (Identity and Access Management)

| Item | Hallazgo | Severidad | Corrección | PR |
|---|---|---|---|---|
| Usuarios con permisos de administrador | ⚠️ Usuario root usado directamente | Alta | Crear usuarios IAM con permisos específicos, habilitar MFA en root | Pendiente |
| Políticas demasiado permisivas | ⚠️ Usuario con `*:*` en recursos | Alta | Aplicar principio de menor privilegio, políticas específicas por servicio | Pendiente |
| Rotación de credenciales | ⚠️ Access keys sin rotación | Media | Configurar rotación automática cada 90 días | Pendiente |
| MFA habilitado | ❌ MFA deshabilitado en usuarios | Alta | Habilitar MFA en todos los usuarios con acceso a consola | Pendiente |
| Roles para servicios | ✅ ECS y RDS usan roles IAM | - | - | - |

### 2. Puertos y Security Groups

| Item | Hallazgo | Severidad | Corrección | PR |
|---|---|---|---|---|
| SSH abierto a 0.0.0.0/0 | ⚠️ Puerto 22 accesible desde internet | Alta | Restringir SSH solo a IPs conocidas o VPN | Pendiente |
| Puertos innecesarios abiertos | ✅ Solo 80, 443, 8080 expuestos | - | - | - |
| RDS accesible desde internet | ❌ RDS con IP pública | Crítica | RDS solo en subnet privada, sin IP pública | Pendiente |
| ALB con HTTP sin redirigir a HTTPS | ⚠️ Tráfico HTTP permitido | Media | Forzar redirección HTTP → HTTPS | Pendiente |

### 3. Cifrado

| Item | Hallazgo | Severidad | Corrección | PR |
|---|---|---|---|---|
| RDS cifrado en reposo | ✅ Cifrado habilitado con KMS | - | - | - |
| Cifrado en tránsito (TLS) | ⚠️ Conexión a RDS sin forzar SSL | Media | Configurar `require_secure_transport=ON` | Pendiente |
| S3 bucket cifrado | ✅ SSE-S3 habilitado por defecto | - | - | - |
| Secretos en código | ❌ Cadenas de conexión hardcodeadas | Crítica | Usar AWS Secrets Manager o Parameter Store | Pendiente |
| Logs cifrados | ⚠️ CloudWatch Logs sin cifrado | Baja | Habilitar cifrado con KMS | Pendiente |

### 4. Credenciales y Secretos

| Item | Hallazgo | Severidad | Corrección | PR |
|---|---|---|---|---|
| Variables de entorno en plaintext | ❌ DB_PASSWORD en docker-compose.yml | Crítica | Usar AWS Secrets Manager, inyectar en runtime | Pendiente |
| Credenciales en repositorio | ⚠️ `.env` files en commits antiguos | Alta | Revocar credenciales, agregar `.env` a `.gitignore`, usar git-secrets | Pendiente |
| Tokens hardcodeados | ✅ No se encontraron tokens en código | - | - | - |
| Rotación de secretos | ❌ No hay política de rotación | Media | Configurar rotación automática en Secrets Manager | Pendiente |

### 5. Red y VPC

| Item | Hallazgo | Severidad | Corrección | PR |
|---|---|---|---|---|
| Subnets públicas vs privadas | ⚠️ RDS en subnet pública | Crítica | Mover RDS a subnet privada | Pendiente |
| NACLs configurados | ✅ NACLs por defecto apropiados | - | - | - |
| Flow Logs habilitados | ❌ VPC sin Flow Logs | Baja | Habilitar Flow Logs para auditoría | Pendiente |
| Bastion host para acceso privado | ❌ No hay bastion configurado | Media | Crear bastion en subnet pública para SSH a recursos privados | Pendiente |

### 6. Logging y Monitoreo

| Item | Hallazgo | Severidad | Corrección | PR |
|---|---|---|---|---|
| CloudTrail habilitado | ⚠️ CloudTrail solo en región actual | Media | Habilitar CloudTrail en todas las regiones | Pendiente |
| Alertas de actividad sospechosa | ❌ No hay alarmas configuradas | Media | Crear alarmas para accesos inusuales, fallos de autenticación | Pendiente |
| Logs de aplicación centralizados | ✅ CloudWatch Logs configurado | - | - | - |
| Retención de logs | ⚠️ Logs sin política de retención | Baja | Configurar retención 90 días producción, 7 días desarrollo | Pendiente |

## Resumen de hallazgos

| Severidad | Cantidad |
|---|---|
| **Crítica** | 3 |
| **Alta** | 3 |
| **Media** | 6 |
| **Baja** | 3 |
| **Total** | 15 |

## Plan de corrección priorizado

### Fase 1: Críticos (antes de producción)
1. ✅ Mover RDS a subnet privada
2. ✅ Migrar secretos a AWS Secrets Manager
3. ✅ Revocar credenciales expuestas en repositorio

### Fase 2: Altos (antes de despliegue público)
4. ✅ Habilitar MFA en todos los usuarios
5. ✅ Restringir SSH a IPs conocidas
6. ✅ Aplicar políticas IAM de menor privilegio

### Fase 3: Medios (primera semana producción)
7. ✅ Forzar SSL/TLS en conexiones RDS
8. ✅ Redireccionar HTTP → HTTPS en ALB
9. ✅ Configurar rotación de secretos
10. ✅ Crear bastion host
11. ✅ Habilitar CloudTrail global
12. ✅ Configurar alarmas básicas

### Fase 4: Bajos (mejora continua)
13. ✅ Cifrar CloudWatch Logs
14. ✅ Habilitar VPC Flow Logs
15. ✅ Configurar retención de logs

## PRs a crear

1. **PR #X: Migrar secretos a AWS Secrets Manager**
   - Eliminar variables en plaintext
   - Actualizar aplicación para leer de Secrets Manager
   - Actualizar CloudFormation

2. **PR #X: Mover RDS a subnet privada**
   - Crear subnets privadas en CloudFormation
   - Mover RDS
   - Crear bastion para acceso

3. **PR #X: IAM - Principio menor privilegio**
   - Eliminar políticas `*:*`
   - Crear roles específicos por servicio
   - Habilitar MFA

4. **PR #X: Forzar HTTPS y SSL**
   - Configurar redirect HTTP → HTTPS en ALB
   - Forzar SSL en RDS
   - Actualizar Security Groups

## Herramientas usadas

- AWS Trusted Advisor
- AWS Security Hub (si está disponible)
- Revisión manual de CloudFormation templates
- `git-secrets` para escanear repositorio
- Checklist de CIS AWS Foundations Benchmark

## Referencias

- [AWS Security Best Practices](https://aws.amazon.com/architecture/security-identity-compliance/)
- [CIS Amazon Web Services Foundations Benchmark](https://www.cisecurity.org/benchmark/amazon_web_services)
- [OWASP Top 10](https://owasp.org/www-project-top-ten/)

---

**Fecha auditoría:** 2026-12-03  
**Responsable:** Rios  
**Estado:** Hallazgos documentados - correcciones pendientes  
**Próximo paso:** Crear PRs de corrección según prioridad

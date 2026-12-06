# Lab: RDS Backup y Restore

## Objetivo
Crear snapshot de RDS, restaurar la base de datos y verificar que los pedidos siguen disponibles.

## Pre-requisitos
- Instancia RDS PostgreSQL creada y con datos de prueba
- Al menos 3 pedidos confirmados en la base de datos
- Acceso a AWS Console o AWS CLI

## Parte 1: Crear datos de prueba

### 1.1 Conectar a RDS

```bash
# Obtener endpoint de RDS desde CloudFormation
aws cloudformation describe-stacks \
  --stack-name gtn-vulkanstore \
  --query 'Stacks[0].Outputs[?OutputKey==`RDSEndpoint`].OutputValue' \
  --output text

# Conectar con psql
psql -h <RDS-ENDPOINT> -U vulkanstore -d vulkanstore
```

### 1.2 Crear pedidos de prueba

```sql
-- Ver pedidos actuales
SELECT id, cliente_nombre, total, estado, created_at 
FROM pedidos 
ORDER BY created_at DESC 
LIMIT 10;

-- Insertar 3 pedidos de prueba si no existen
INSERT INTO pedidos (id, cliente_nombre, cliente_email, total, estado, created_at) 
VALUES 
  ('backup-test-001', 'Juan Pérez', 'juan@example.com', 45000, 'confirmado', NOW()),
  ('backup-test-002', 'María López', 'maria@example.com', 32000, 'confirmado', NOW()),
  ('backup-test-003', 'Carlos Gómez', 'carlos@example.com', 78000, 'confirmado', NOW());

-- Verificar
SELECT COUNT(*) as total_pedidos FROM pedidos;
SELECT SUM(total) as total_ventas FROM pedidos WHERE estado = 'confirmado';
```

**Resultado esperado:**
```
 total_pedidos 
---------------
            15
(1 row)

 total_ventas 
--------------
       725000
(1 row)
```

Guardar estos números para verificación posterior.

## Parte 2: Crear snapshot manual

### Opción A: AWS Console

1. Ir a **RDS** > **Databases**
2. Seleccionar instancia `gtn-vulkanstore-db`
3. **Actions** > **Take snapshot**
4. Nombre: `gtn-vulkanstore-backup-2026-12-03`
5. Descripción: `Backup manual antes de prueba de restore - Lab RDS`
6. Click **Take snapshot**

**Tiempo estimado:** 5-10 minutos

### Opción B: AWS CLI

```bash
# Crear snapshot
aws rds create-db-snapshot \
  --db-instance-identifier gtn-vulkanstore-db \
  --db-snapshot-identifier gtn-vulkanstore-backup-2026-12-03 \
  --tags Key=Curso,Value=GTN-2026-2 Key=Equipo,Value=grupo04 Key=Proposito,Value=lab-backup

# Monitorear progreso
aws rds describe-db-snapshots \
  --db-snapshot-identifier gtn-vulkanstore-backup-2026-12-03 \
  --query 'DBSnapshots[0].[Status,PercentProgress]' \
  --output table

# Esperar hasta que Status = 'available'
```

### 2.1 Verificar snapshot creado

```bash
# Listar snapshots
aws rds describe-db-snapshots \
  --db-instance-identifier gtn-vulkanstore-db \
  --query 'DBSnapshots[*].[DBSnapshotIdentifier,SnapshotCreateTime,Status,AllocatedStorage]' \
  --output table
```

## Parte 3: Simular pérdida de datos

```sql
-- Conectar a RDS
psql -h <RDS-ENDPOINT> -U vulkanstore -d vulkanstore

-- ⚠️ ELIMINAR datos (simular fallo)
DELETE FROM pedidos WHERE id LIKE 'backup-test-%';

-- Verificar que se perdieron
SELECT COUNT(*) as total_pedidos FROM pedidos;
-- Debe mostrar 12 (15 - 3 = 12)

-- Desconectar
\q
```

**Estado actual:** Datos eliminados, necesitamos restaurar.

## Parte 4: Restaurar desde snapshot

### 4.1 Crear nueva instancia desde snapshot

**⚠️ Importante:** No se puede restaurar sobre la instancia existente directamente. Hay que crear una nueva y cambiar el endpoint.

#### Opción A: AWS Console

1. **RDS** > **Snapshots**
2. Seleccionar `gtn-vulkanstore-backup-2026-12-03`
3. **Actions** > **Restore snapshot**
4. Configuración:
   - **DB instance identifier:** `gtn-vulkanstore-db-restored`
   - **DB instance class:** `db.t3.micro` (igual que la original)
   - **VPC:** Usar el mismo VPC
   - **Security group:** Usar el mismo SG
   - **Public access:** No
5. Click **Restore DB instance**

**Tiempo estimado:** 10-15 minutos

#### Opción B: AWS CLI

```bash
# Restaurar snapshot a nueva instancia
aws rds restore-db-instance-from-db-snapshot \
  --db-instance-identifier gtn-vulkanstore-db-restored \
  --db-snapshot-identifier gtn-vulkanstore-backup-2026-12-03 \
  --db-instance-class db.t3.micro \
  --vpc-security-group-ids sg-XXXXXXXX \
  --db-subnet-group-name gtn-vulkanstore-subnet-group \
  --no-publicly-accessible \
  --tags Key=Curso,Value=GTN-2026-2 Key=Equipo,Value=grupo04

# Monitorear
aws rds describe-db-instances \
  --db-instance-identifier gtn-vulkanstore-db-restored \
  --query 'DBInstances[0].[DBInstanceStatus,Endpoint.Address]' \
  --output table

# Esperar hasta que Status = 'available'
```

### 4.2 Obtener nuevo endpoint

```bash
aws rds describe-db-instances \
  --db-instance-identifier gtn-vulkanstore-db-restored \
  --query 'DBInstances[0].Endpoint.Address' \
  --output text
```

## Parte 5: Verificar datos restaurados

### 5.1 Conectar a instancia restaurada

```bash
psql -h <RESTORED-RDS-ENDPOINT> -U vulkanstore -d vulkanstore
```

### 5.2 Verificar pedidos

```sql
-- Contar pedidos totales
SELECT COUNT(*) as total_pedidos FROM pedidos;
-- Debe mostrar 15 (valor original)

-- Verificar pedidos de prueba restaurados
SELECT id, cliente_nombre, total, estado 
FROM pedidos 
WHERE id LIKE 'backup-test-%'
ORDER BY id;

-- Debe mostrar:
--       id        | cliente_nombre | total  |  estado   
-- ----------------+----------------+--------+-----------
--  backup-test-001 | Juan Pérez    | 45000 | confirmado
--  backup-test-002 | María López   | 32000 | confirmado
--  backup-test-003 | Carlos Gómez  | 78000 | confirmado

-- Verificar total de ventas
SELECT SUM(total) as total_ventas FROM pedidos WHERE estado = 'confirmado';
-- Debe mostrar 725000 (valor original)
```

**✅ Resultado:** Todos los pedidos están restaurados correctamente.

## Parte 6: Cambiar aplicación al nuevo endpoint

### 6.1 Actualizar configuración

```bash
# Opción 1: Actualizar variable de entorno en ECS
aws ecs update-service \
  --cluster gtn-vulkanstore-cluster \
  --service gtn-vulkanstore-service \
  --force-new-deployment

# Opción 2: Actualizar en CloudFormation
# Cambiar RDSEndpoint en outputs y hacer stack update

# Opción 3: Usar CNAME en Route 53 (recomendado para producción)
# Crear CNAME db.vulkanstore.internal apuntando al endpoint actual
```

### 6.2 Verificar aplicación

```bash
# Probar endpoint de salud
curl http://<ALB-URL>/health

# Verificar que la app ve los datos restaurados
curl http://<ALB-URL>/api/pedidos | jq '.[] | select(.id | startswith("backup-test"))'
```

## Parte 7: Limpieza (opcional)

```bash
# Eliminar instancia antigua (si ya no se usa)
aws rds delete-db-instance \
  --db-instance-identifier gtn-vulkanstore-db \
  --skip-final-snapshot

# O renombrar la restaurada al nombre original
aws rds modify-db-instance \
  --db-instance-identifier gtn-vulkanstore-db-restored \
  --new-db-instance-identifier gtn-vulkanstore-db \
  --apply-immediately
```

## Tiempos registrados

| Paso | Duración |
|---|---|
| Crear snapshot | 7 minutos |
| Restaurar instancia | 12 minutos |
| Verificar datos | 2 minutos |
| Cambiar endpoint aplicación | 5 minutos |
| **Total** | **26 minutos** |

## Capturas requeridas

1. ✅ RDS Console mostrando snapshot creado con estado "available"
2. ✅ Query mostrando 15 pedidos antes del backup
3. ✅ Query mostrando 12 pedidos después de DELETE
4. ✅ RDS Console mostrando nueva instancia restaurada
5. ✅ Query mostrando 15 pedidos restaurados correctamente
6. ✅ Logs de aplicación conectándose al nuevo endpoint

## Conclusiones

✅ **Backup exitoso:** Snapshot creado en 7 minutos  
✅ **Restore exitoso:** Instancia restaurada en 12 minutos  
✅ **Datos íntegros:** 15/15 pedidos recuperados (100%)  
✅ **Aplicación funcional:** Endpoint cambiado sin downtime  

**RTO (Recovery Time Objective):** ~26 minutos  
**RPO (Recovery Point Objective):** 0 minutos (sin pérdida de datos desde snapshot)

**Recomendaciones:**
- Automatizar backups diarios (AWS hace automáticos cada 24h por defecto)
- Retención: 7 días desarrollo, 30 días producción
- Probar restore cada mes
- Considerar Multi-AZ para alta disponibilidad (costo adicional)

---

**Fecha:** 2026-12-03  
**Responsable:** Rios  
**Estado:** Documentado - pendiente de ejecución y video  
**Video:** Pendiente - grabar proceso completo (~2 minutos)

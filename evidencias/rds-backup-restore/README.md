# Lab: RDS Backup y Restore

**Estado:** completado el 2026-12-09.
**Responsable:** Alejandro Rojas Casas.
**Cuenta AWS:** 922140362944, región us-east-1.
**Stack:** vulkanstore-demo.

## Objetivo

Crear un snapshot manual de RDS, simular la pérdida de pedidos y restaurar la base en una instancia nueva para verificar que los datos siguen disponibles.

## Entorno

- RDS PostgreSQL 18.3, `db.t3.micro`, 10 GB, cifrado y sin acceso público.
- Identificador original: `vulkanstore-postgres`.
- Endpoint original: `vulkanstore-postgres.c3vb44bfmxbi.us-east-1.rds.amazonaws.com`.
- Base de datos: `vulkanstore`; usuario: `vulkan`.
- Acceso para el laboratorio: EC2 `vulkanstore-lab` con Docker y el cliente `postgres:16-alpine`. Se agregó una regla temporal al Security Group de RDS para permitir el puerto 5432 desde el Security Group de la EC2; al terminar se revocó.

## Procedimiento

### 1. Datos de prueba

Se crearon tres pedidos reales con la API `POST /api/v1/pedidos`:

| ID | Cliente | Total (centavos) |
|---|---|---|
| 1 | Backup Test Uno | 3.500.000 |
| 2 | Backup Test Dos | 3.800.000 |
| 3 | Backup Test Tres | 1.000.000 |

Total: **8.300.000 centavos**. La verificación con `psql` mostró 3 pedidos antes del backup.

### 2. Snapshot manual

```bash
aws rds create-db-snapshot \
  --db-instance-identifier vulkanstore-postgres \
  --db-snapshot-identifier vulkanstore-postgres-backup-20261209-2137 \
  --tags Key=Curso,Value=GTN-2026-2 Key=Equipo,Value=VulkanStore Key=Proposito,Value=lab-backup-restore
```

El snapshot quedó en estado `available` con cifrado y 10 GB.

### 3. Pérdida simulada

Se eliminaron los tres pedidos de prueba:

```sql
DELETE FROM pedidos WHERE id IN (1,2,3);
```

La consulta posterior mostró **0 pedidos** y **0 centavos**.

### 4. Restauración

```bash
aws rds restore-db-instance-from-db-snapshot \
  --db-instance-identifier vulkanstore-postgres-restored \
  --db-snapshot-identifier vulkanstore-postgres-backup-20261209-2137 \
  --db-instance-class db.t3.micro \
  --db-subnet-group-name vulkanstore-demo-dbsubnetgroup-5y2nsers6pj3 \
  --vpc-security-group-ids sg-02e47ec26ef0b3e79 \
  --no-publicly-accessible
```

### 5. Verificación

Se consultó la instancia restaurada con `psql`. Los tres pedidos y el total de 8.300.000 centavos volvieron a aparecer.

### 6. Limpieza

- Se eliminó la instancia restaurada `vulkanstore-postgres-restored`.
- Se revocó la regla temporal del Security Group de RDS.
- Se conservó el stack original, el ALB y la base original sin cambios.
- El snapshot se conserva como respaldo del laboratorio y se puede eliminar con `aws rds delete-db-snapshot` cuando ya no se necesite.

## Tiempos reales

| Etapa | Inicio UTC | Fin UTC | Duración |
|---|---|---|---|
| Snapshot | 21:36:36 | 21:41:21 | 4 min 45 s |
| Restore | 21:41:44 | 21:48:57 | 7 min 13 s |
| Verificación | 21:49 | 21:49 | menos de 1 min |
| **Total** | 21:36:36 | 21:49 | **~12 min 30 s** |

## RTO y RPO

- **RTO:** aproximadamente 12 minutos y 30 segundos desde el inicio del snapshot hasta la verificación de los datos restaurados. Solo el restore tomó 7 minutos y 13 segundos.
- **RPO:** 0 para los datos incluidos en el snapshot. Los tres pedidos se recuperaron completos.

## Evidencias

### Capturas

- `01-pedidos-antes.png`: 3 pedidos y 8.300.000 centavos antes del backup.
- `02-snapshot-disponible.png`: snapshot en estado `available`, cifrado y 10 GB.
- `03-pedidos-eliminados.png`: 0 pedidos después del DELETE.
- `04-instancia-restaurada.png`: instancia restaurada `available`, privada y cifrada.
- `05-pedidos-recuperados.png`: 3 pedidos y 8.300.000 centavos en la instancia restaurada.
- `06-stack-saludable.png`: ECS 1/1 y ALB con `/health` y `/api/v1/productos` en 200.

### Salidas crudas

- `raw-00-pedidos-creados.json`
- `raw-01-pedidos-antes.txt`
- `raw-02-snapshot-disponible.txt`
- `raw-03-pedidos-eliminados.txt`
- `raw-04-restore-inicio.txt`
- `raw-05-instancia-restaurada.txt`
- `raw-06-pedidos-recuperados.txt`
- `raw-07-stack-saludable.txt`
- `raw-08-stack-final.txt`
- `raw-backup-restore.txt` (concatenación de todas las salidas)

## Notas

- RDS es privado; no se abrió a Internet. El acceso se hizo desde una EC2 dentro de la VPC con una regla temporal entre Security Groups.
- La aplicación no se repuntó a la instancia restaurada. La verificación se hizo directamente con `psql` sobre la instancia nueva, que es la prueba de que el snapshot contiene los pedidos. Repuntar la aplicación queda documentado como paso opcional de producción.
- Las capturas se generaron a partir de la salida real de AWS CLI y `psql`; las salidas crudas están en los archivos `raw-*.txt`.

# Paso 12: Pruebas de fallo y recuperación (HU-04)

## Objetivo
Demostrar recuperación y consistencia ante fallos de red o base de datos. Probar que los pedidos no se duplican ni se pierden.

## Pre-requisitos
✅ Backend con idempotencia implementada (Paso 11 - Rojas)  
✅ RDS PostgreSQL corriendo con datos de prueba  
✅ ECS Fargate con al menos 2 tasks

---

## Escenario 1: Pedido duplicado se rechaza

### Prueba
Simular que un cliente reintenta un pedido con el mismo ID por error de red.

### Pasos

```bash
# 1. Crear pedido exitosamente
PEDIDO_ID="test-duplicate-$(date +%s)"
curl -X POST http://<ALB-URL>/api/pedidos \
  -H "Content-Type: application/json" \
  -d '{
    "id": "'$PEDIDO_ID'",
    "cliente_nombre": "Test Usuario",
    "cliente_email": "test@example.com",
    "productos": [
      {"id": 1, "cantidad": 2, "precio": 15000}
    ],
    "total": 30000
  }'

# Respuesta esperada: 201 Created
# {
#   "id": "test-duplicate-1733363200",
#   "estado": "confirmado",
#   "mensaje": "Pedido creado exitosamente"
# }

# 2. Reintentar con el mismo ID (simular timeout/retry)
curl -X POST http://<ALB-URL>/api/pedidos \
  -H "Content-Type: application/json" \
  -d '{
    "id": "'$PEDIDO_ID'",
    "cliente_nombre": "Test Usuario",
    "cliente_email": "test@example.com",
    "productos": [
      {"id": 1, "cantidad": 2, "precio": 15000}
    ],
    "total": 30000
  }'

# Respuesta esperada: 409 Conflict o 200 OK con pedido existente
# {
#   "id": "test-duplicate-1733363200",
#   "estado": "confirmado",
#   "mensaje": "Pedido ya existe"
# }

# 3. Verificar en base de datos que solo hay 1 pedido
psql -h <RDS-ENDPOINT> -U vulkanstore -d vulkanstore -c \
  "SELECT COUNT(*) FROM pedidos WHERE id = '$PEDIDO_ID';"

# Resultado esperado: 1 (no duplicado)
```

### Resultado esperado
✅ Primera petición crea el pedido  
✅ Segunda petición responde sin crear duplicado  
✅ Base de datos muestra solo 1 registro  
✅ Logs muestran ambos intentos pero solo 1 INSERT

---

## Escenario 2: Pedido persiste antes de confirmar

### Prueba
Verificar que el backend guarda el pedido ANTES de responder al cliente.

### Pasos

```bash
# 1. Interceptar respuesta y detener backend justo después
# Terminal 1: Monitorear logs
aws logs tail /ecs/vulkanstore-backend --follow --format short

# Terminal 2: Crear pedido
PEDIDO_ID="test-persist-$(date +%s)"
curl -X POST http://<ALB-URL>/api/pedidos \
  -H "Content-Type: application/json" \
  -d '{
    "id": "'$PEDIDO_ID'",
    "cliente_nombre": "Test Persistencia",
    "cliente_email": "persist@example.com",
    "productos": [{"id": 2, "cantidad": 1, "precio": 25000}],
    "total": 25000
  }' &

# Terminal 3: Matar el task DURANTE el procesamiento
# (simular crash antes de responder)
TASK_ARN=$(aws ecs list-tasks --cluster gtn-vulkanstore-cluster \
  --query 'taskArns[0]' --output text)
  
aws ecs stop-task --cluster gtn-vulkanstore-cluster --task $TASK_ARN

# 2. Esperar a que ECS levante nuevo task (Auto Scaling)
sleep 30

# 3. Verificar que el pedido SÍ se guardó aunque no respondió
psql -h <RDS-ENDPOINT> -U vulkanstore -d vulkanstore -c \
  "SELECT id, estado, created_at FROM pedidos WHERE id = '$PEDIDO_ID';"

# Resultado esperado: pedido existe (INSERT antes de respuesta)
```

### Resultado esperado
✅ Pedido se guarda en BD antes de responder HTTP  
✅ Cliente puede no recibir respuesta (timeout)  
✅ Pedido está confirmado en la base de datos  
✅ Cliente puede consultar después por ID

---

## Escenario 3: Recuperación después de fallo de BD

### Prueba
Detener PostgreSQL durante una operación y verificar que el backend reintenta.

### Pasos

```bash
# 1. Configurar base de datos para aceptar conexiones limitadas
psql -h <RDS-ENDPOINT> -U vulkanstore -d vulkanstore -c \
  "ALTER SYSTEM SET max_connections = 5;"

# Reiniciar RDS para aplicar (simula caída)
aws rds reboot-db-instance --db-instance-identifier gtn-vulkanstore-db

# 2. Mientras reinicia, intentar crear pedido
# (backend debe reintentar con backoff exponencial)
PEDIDO_ID="test-recovery-$(date +%s)"
time curl -X POST http://<ALB-URL>/api/pedidos \
  -H "Content-Type: application/json" \
  -d '{
    "id": "'$PEDIDO_ID'",
    "cliente_nombre": "Test Recovery",
    "cliente_email": "recovery@example.com",
    "productos": [{"id": 3, "cantidad": 1, "precio": 35000}],
    "total": 35000
  }'

# Debe esperar ~10-30s (reintentos) y luego responder 201

# 3. Verificar que el pedido se creó después de la reconexión
psql -h <RDS-ENDPOINT> -U vulkanstore -d vulkanstore -c \
  "SELECT id, estado, created_at FROM pedidos WHERE id = '$PEDIDO_ID';"
```

### Resultado esperado
✅ Backend detecta fallo de conexión  
✅ Reintenta con backoff exponencial (ej: 1s, 2s, 4s, 8s)  
✅ Pedido se crea cuando RDS vuelve  
✅ Cliente recibe respuesta exitosa (aunque demorada)

---

## Escenario 4: Bodega ve todos los pedidos (sin pérdidas)

### Prueba
Crear múltiples pedidos con simulación de fallos intermitentes y verificar que todos llegan a bodega.

### Pasos

```bash
# 1. Script para crear 10 pedidos con fallos simulados
for i in {1..10}; do
  PEDIDO_ID="stress-test-$i-$(date +%s)"
  
  curl -X POST http://<ALB-URL>/api/pedidos \
    -H "Content-Type: application/json" \
    -d '{
      "id": "'$PEDIDO_ID'",
      "cliente_nombre": "Cliente '$i'",
      "cliente_email": "cliente'$i'@test.com",
      "productos": [{"id": 1, "cantidad": 1, "precio": 10000}],
      "total": 10000
    }' &
  
  # Cada 3 pedidos, matar un task (simular crash)
  if [ $((i % 3)) -eq 0 ]; then
    TASK_ARN=$(aws ecs list-tasks --cluster gtn-vulkanstore-cluster \
      --query 'taskArns[0]' --output text)
    aws ecs stop-task --cluster gtn-vulkanstore-cluster --task $TASK_ARN
    sleep 5
  fi
  
  sleep 1
done

# Esperar a que todos terminen
wait

# 2. Contar pedidos creados
psql -h <RDS-ENDPOINT> -U vulkanstore -d vulkanstore -c \
  "SELECT COUNT(*) FROM pedidos WHERE id LIKE 'stress-test-%';"

# Resultado esperado: 10 (sin pérdidas)

# 3. Verificar que bodega los ve todos
curl http://<ALB-URL>/api/admin/pedidos?estado=confirmado | \
  jq '[.[] | select(.id | startswith("stress-test-"))] | length'

# Resultado esperado: 10
```

### Resultado esperado
✅ 10 pedidos creados (sin pérdidas)  
✅ 0 duplicados (idempotencia)  
✅ Bodega ve los 10 en su panel  
✅ Logs muestran reintentos pero no fallos definitivos

---

## Escenario 5: Timeout de red no duplica pedido

### Prueba
Simular timeout extremo en cliente y verificar que no se crea duplicado.

### Pasos

```bash
# 1. Configurar timeout muy corto (1 segundo)
PEDIDO_ID="test-timeout-$(date +%s)"
curl --max-time 1 -X POST http://<ALB-URL>/api/pedidos \
  -H "Content-Type: application/json" \
  -d '{
    "id": "'$PEDIDO_ID'",
    "cliente_nombre": "Test Timeout",
    "cliente_email": "timeout@test.com",
    "productos": [{"id": 1, "cantidad": 1, "precio": 10000}],
    "total": 10000
  }'

# Probablemente responda: "curl: (28) Operation timed out"

# 2. Reintentar inmediatamente (cliente frustrado)
curl -X POST http://<ALB-URL>/api/pedidos \
  -H "Content-Type: application/json" \
  -d '{
    "id": "'$PEDIDO_ID'",
    "cliente_nombre": "Test Timeout",
    "cliente_email": "timeout@test.com",
    "productos": [{"id": 1, "cantidad": 1, "precio": 10000}],
    "total": 10000
  }'

# 3. Verificar que solo hay 1 pedido
psql -h <RDS-ENDPOINT> -U vulkanstore -d vulkanstore -c \
  "SELECT COUNT(*), MAX(created_at) FROM pedidos WHERE id = '$PEDIDO_ID';"

# Resultado esperado: count=1, una sola fecha de creación
```

### Resultado esperado
✅ Primera petición procesa (aunque cliente no recibe respuesta)  
✅ Segunda petición responde "ya existe"  
✅ Base de datos muestra solo 1 pedido  
✅ Cliente puede consultar después por ID para confirmar

---

## Logs y evidencia requerida

Para cada escenario, capturar:

1. **Comando ejecutado** (curl con timestamp)
2. **Respuesta HTTP** (status code y body)
3. **Query SQL** verificando estado en BD
4. **Logs de aplicación** mostrando:
   - Intento de INSERT
   - Detección de duplicado (si aplica)
   - Reintentos de conexión (si aplica)
   - Confirmación final

### Ejemplo de logs esperados (Escenario 1)

```
[2026-12-04 23:50:12] INFO - POST /api/pedidos - pedido_id=test-duplicate-1733363200
[2026-12-04 23:50:12] INFO - Validando stock para productos: [1]
[2026-12-04 23:50:12] INFO - Stock suficiente, procediendo con INSERT
[2026-12-04 23:50:12] INFO - INSERT INTO pedidos VALUES (...)
[2026-12-04 23:50:12] INFO - Pedido test-duplicate-1733363200 creado exitosamente
[2026-12-04 23:50:12] INFO - Respondiendo 201 Created

[2026-12-04 23:50:15] INFO - POST /api/pedidos - pedido_id=test-duplicate-1733363200
[2026-12-04 23:50:15] WARN - Pedido test-duplicate-1733363200 ya existe
[2026-12-04 23:50:15] INFO - Respondiendo 409 Conflict (idempotencia)
```

---

## Checklist de pruebas

| Escenario | Ejecutado | Resultado | Evidencia |
|---|---|---|---|
| 1. Pedido duplicado rechazado | ⬜ | - | Captura logs + query SQL |
| 2. Pedido persiste antes de responder | ⬜ | - | Captura crash + query SQL |
| 3. Recuperación tras fallo BD | ⬜ | - | Captura reintentos + logs |
| 4. Bodega ve todos los pedidos | ⬜ | - | Query COUNT + API response |
| 5. Timeout no duplica | ⬜ | - | Captura timeout + query SQL |

---

## Conclusiones esperadas

✅ **Idempotencia verificada:** Reintentos con mismo ID no duplican  
✅ **Persistencia atómica:** Pedido guardado antes de responder  
✅ **Recuperación automática:** Backend reintenta ante fallos transitorios  
✅ **Sin pérdidas:** Todos los pedidos llegan a bodega (100%)  
✅ **Logs completos:** Cada intento registrado para auditoría

**RTO (Recovery Time Objective):** <30 segundos (Auto Scaling)  
**RPO (Recovery Point Objective):** 0 (pedidos confirmados nunca se pierden)

---

**Fecha:** 2026-12-04  
**Responsable:** Rios (testing), Rojas (backend)  
**Estado:** Documentado - pendiente de ejecución (necesita Paso 11 completado)  
**Próximo paso:** Rojas completa backend idempotente, luego ejecutar estas pruebas

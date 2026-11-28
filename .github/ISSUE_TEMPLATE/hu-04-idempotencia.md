---
name: HU-04 Pedidos idempotentes
about: Garantizar que los pedidos no se pierden ante fallos
title: 'HU-04: Pedidos idempotentes y recuperación ante fallos'
labels: ['backend', 'testing', 'hu-04', 'historia']
assignees: ['arojascas', 'juansrios']
---

## Historia de usuario
Como **bodega**, necesito que todos los pedidos confirmados lleguen a mi panel sin duplicarse ni perderse, aunque falle la red o la base de datos.

## Criterios de aceptación (Dado/Cuando/Entonces)

**Escenario 1: Pedido duplicado se rechaza**
- **Dado** que un cliente ya confirmó un pedido con ID "abc123"
- **Cuando** el cliente reintenta con el mismo ID por error de red
- **Entonces** el backend responde "Pedido ya procesado" sin crear duplicado

**Escenario 2: Pedido persiste antes de confirmar**
- **Dado** que el backend recibe una solicitud de pedido
- **Cuando** guarda el pedido en la base de datos
- **Entonces** responde "confirmado" solo después de guardar exitosamente

**Escenario 3: Recuperación después de fallo de BD**
- **Dado** que la base de datos se reinicia durante una operación
- **Cuando** el backend detecta el fallo
- **Entonces** reintenta la operación sin perder el pedido

**Escenario 4: Bodega ve todos los pedidos**
- **Dado** que se crearon 10 pedidos en diferentes momentos
- **Cuando** ocurrieron 3 reintentos y 1 caída de base de datos
- **Entonces** bodega ve exactamente 10 pedidos (sin duplicados ni pérdidas)

## Cómo se demostrará
1. Crear pedido y simular timeout antes de respuesta
2. Reintentar con mismo ID y verificar no hay duplicado
3. Detener PostgreSQL durante checkout y verificar reintento
4. Revisar logs y base de datos: 1 pedido, múltiples intentos registrados
5. Documento con capturas de logs y queries de verificación

## Tareas técnicas
1. **Paso 11**: Backend - implementar idempotencia (Rojas)
2. **Paso 12**: Pruebas de fallo y recuperación (Rios)

## Dependencias
- #6 (HU-02 Backend pedidos, paso 7)

## Responsables
- **Backend**: Rojas
- **Testing**: Rios

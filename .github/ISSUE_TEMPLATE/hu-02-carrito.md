---
name: HU-02 Carrito y checkout
about: Implementar carrito de compras y confirmación de pedidos
title: 'HU-02: Carrito y checkout'
labels: ['frontend', 'backend', 'hu-02', 'historia']
assignees: ['arojascas', 'juansrios']
---

## Historia de usuario
Como **cliente**, quiero agregar productos al carrito y confirmar mi pedido para recogerlo en la facultad.

## Criterios de aceptación (Dado/Cuando/Entonces)

**Escenario 1: Agregar producto al carrito**
- **Dado** que veo un producto con stock disponible
- **Cuando** hago clic en "Agregar al carrito"
- **Entonces** el producto se agrega y el contador del carrito aumenta

**Escenario 2: Confirmar pedido exitosamente**
- **Dado** que tengo productos en el carrito
- **Cuando** completo el checkout con mis datos y confirmo
- **Entonces** recibo un número de pedido y el carrito queda vacío

**Escenario 3: Stock insuficiente**
- **Dado** que un producto tiene 2 unidades en stock
- **Cuando** intento agregar 3 unidades al carrito
- **Entonces** veo un mensaje "Solo quedan 2 unidades disponibles"

**Escenario 4: Reintento después de error**
- **Dado** que el backend falló durante el checkout
- **Cuando** hago clic en "Reintentar"
- **Entonces** el pedido se procesa sin duplicar productos

## Cómo se demostrará
1. Agregar 3 productos diferentes al carrito
2. Ir al checkout y completar datos de contacto
3. Confirmar y recibir número de pedido
4. Verificar en base de datos que el pedido se guardó
5. Simular fallo de red y verificar reintento sin duplicar

## Tareas técnicas
1. **Paso 7**: Backend - validar stock/precios y crear pedidos (Rojas)
2. **Paso 8**: Frontend - carrito, checkout, confirmación y reintento (Rios)

## Dependencias
- #4 (HU-01 Frontend catálogo, paso 6)

## Responsables
- **Backend**: Rojas
- **Frontend**: Rios

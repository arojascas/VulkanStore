---
name: HU-03 Administración
about: Panel de administración para tienda y bodega
title: 'HU-03: Administración de productos y pedidos'
labels: ['frontend', 'backend', 'admin', 'hu-03', 'historia']
assignees: ['arojascas', 'juansrios']
---

## Historia de usuario 1
Como **administrador de tienda**, quiero gestionar el catálogo de productos para mantenerlo actualizado.

## Historia de usuario 2
Como **bodega**, quiero ver y preparar los pedidos confirmados para entregarlos a los clientes.

## Criterios de aceptación (Dado/Cuando/Entonces)

**Escenario 1: Administrador crea producto**
- **Dado** que soy administrador de tienda autenticado
- **Cuando** completo el formulario de nuevo producto y guardo
- **Entonces** el producto aparece en el catálogo público

**Escenario 2: Administrador actualiza stock**
- **Dado** que un producto tiene 10 unidades
- **Cuando** edito el stock a 5 unidades
- **Entonces** el catálogo muestra las 5 unidades disponibles

**Escenario 3: Bodega ve pedidos pendientes**
- **Dado** que hay 3 pedidos confirmados sin preparar
- **Cuando** ingreso al panel de bodega
- **Entonces** veo la lista de 3 pedidos con sus productos

**Escenario 4: Bodega marca pedido listo**
- **Dado** que un pedido está en estado "confirmado"
- **Cuando** marco el pedido como "listo para recoger"
- **Entonces** el cliente ve el nuevo estado al consultar su pedido

## Cómo se demostrará
1. Login como administrador y crear 2 productos nuevos
2. Actualizar precio y stock de un producto existente
3. Login como bodega y ver lista de pedidos pendientes
4. Marcar un pedido como listo y verificar cambio de estado
5. Verificar que sin autenticación no se puede acceder

## Tareas técnicas
1. **Paso 9**: Backend - autenticación por roles y APIs (Rojas)
2. **Paso 10**: Frontend - pantallas productos y pedidos (Rios)

## Dependencias
- #3 (HU-01 Backend API, paso 5)

## Responsables
- **Backend**: Rojas
- **Frontend**: Rios

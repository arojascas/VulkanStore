---
name: HU-01 Catálogo de productos
about: Implementar catálogo web con API y frontend
title: 'HU-01: Catálogo de productos'
labels: ['frontend', 'backend', 'hu-01', 'historia']
assignees: ['arojascas', 'juansrios']
---

## Historia de usuario
Como **cliente**, quiero ver el catálogo de productos con fotos, precios y disponibilidad para elegir qué comprar.

## Criterios de aceptación (Dado/Cuando/Entonces)

**Escenario 1: Ver catálogo con productos disponibles**
- **Dado** que hay productos en la base de datos
- **Cuando** el cliente visita la página principal
- **Entonces** ve una lista de productos con foto, nombre, precio y stock

**Escenario 2: Catálogo vacío**
- **Dado** que no hay productos en la base de datos
- **Cuando** el cliente visita la página principal
- **Entonces** ve un mensaje "No hay productos disponibles"

**Escenario 3: Error al cargar**
- **Dado** que el backend no responde
- **Cuando** el cliente visita la página principal
- **Entonces** ve un mensaje de error y un botón para reintentar

## Cómo se demostrará
1. Levantar backend con 5 productos de ejemplo
2. Abrir el navegador en la página principal
3. Verificar que se muestran los 5 productos con sus datos
4. Vaciar la base de datos y verificar mensaje de vacío
5. Apagar el backend y verificar mensaje de error

## Tareas técnicas
1. **Paso 4**: Acordar endpoints, campos, precios y manejo de imágenes
2. **Paso 5**: Construir Flask, modelo de productos, migraciones y API (Rojas)
3. **Paso 6**: Construir catálogo responsive con estados (Rios)

## Dependencias
- Ninguna (puede iniciar)

## Responsables
- **Backend**: Rojas
- **Frontend**: Rios

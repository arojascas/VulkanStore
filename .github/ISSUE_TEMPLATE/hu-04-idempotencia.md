---
name: HU-04 Pedidos idempotentes
about: Garantizar que los pedidos no se pierden ante fallos
title: 'HU-04: Pedidos idempotentes y recuperación ante fallos'
labels: ['backend', 'testing', 'hu-04']
assignees: []
---

## Historia de usuario
Como **sistema**, necesito garantizar que los pedidos no se duplican ni se pierden aunque falle un componente.

## Criterios de aceptación
- [ ] Evitar duplicados
- [ ] Confirmar solo después de persistir el pedido
- [ ] Demostrar recuperación ante fallos de red o base de datos
- [ ] Pruebas documentadas de consistencia

## Tareas técnicas
1. **Paso 11**: Backend - implementar idempotencia (Rojas)
2. **Paso 12**: Pruebas de fallo y recuperación (Rios)

## Dependencias
- HU-03 (paso 9)

## Responsables
- **Backend**: Rojas
- **Testing**: Rios

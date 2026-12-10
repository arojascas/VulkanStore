# Backlog del proyecto

## Historias de usuario principales

### HU-01: Catálogo de productos
**Valor**: Permitir a los clientes ver los productos disponibles.

**Criterios**:
- Contrato de API definido
- Backend con modelo de productos y migraciones
- API de catálogo con pruebas
- Frontend responsivo con manejo de estados (cargando, error, vacío)

**Pasos**: 4, 5, 6  
**Responsables**: Rojas (backend), Rios (frontend)

---

### HU-02: Carrito y checkout
**Valor**: Permitir a los clientes realizar pedidos.

**Criterios**:
- Validación de stock y precios
- Creación de pedidos con transacción
- Carrito funcional
- Checkout y confirmación
- Manejo de reintentos

**Pasos**: 7, 8  
**Responsables**: Rojas (backend), Rios (frontend)  
**Dependencias**: HU-01

---

### HU-03: Administración
**Valor**: Permitir gestión de productos y seguimiento de pedidos.

**Criterios**:
- Autenticación por roles
- APIs para productos y pedidos
- Pantallas de administración para tienda
- Pantallas de despacho para bodega

**Pasos**: 9, 10  
**Responsables**: Rojas (backend), Rios (frontend)  
**Dependencias**: HU-02

---

### HU-04: Pedidos idempotentes
**Valor**: Garantizar consistencia y evitar pérdida de pedidos.

**Criterios**:
- Evitar duplicados
- Confirmación solo después de persistir
- Recuperación ante fallos
- Pruebas documentadas

**Pasos**: 11, 12  
**Responsables**: Rojas (backend), Rios (testing)  
**Dependencias**: HU-03

---

## Prioridad de implementación

1. **HU-01** → Catálogo (base del flujo)
2. **HU-02** → Carrito (valor principal)
3. **HU-03** → Administración (gestión)
4. **HU-04** → Idempotencia (robustez)

---

**Actualizado**: 2026-12-10  
**Estado**: HU-01 a HU-04 implementadas y cerradas; Hito 0 y Hito 1 completos

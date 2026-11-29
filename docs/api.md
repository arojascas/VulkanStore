# Contrato de API: catálogo y pedidos

Contrato para el catálogo de HU-01 y la creación de pedidos de HU-02. El carrito vive en el frontend. Administración, autenticación e idempotencia pertenecen a pasos posteriores.

## Convenciones

- Formato: JSON UTF-8.
- Base local del backend: `http://localhost:8000`.
- Prefijo de API: `/api/v1`.
- Las rutas de imágenes relativas se resuelven desde el origen del frontend.
- El backend puede devolver una URL HTTPS completa cuando las imágenes se alojen en S3 y CloudFront.

## Health check

```http
GET /health
```

Respuesta `200 OK`:

```json
{
  "status": "ok",
  "service": "vulkanstore-backend"
}
```

## Consultar catálogo

```http
GET /api/v1/productos
Accept: application/json
```

Reglas:

- Solo devuelve productos activos.
- Un producto con `stock = 0` aparece con `disponible = false`.
- Orden ascendente por `id`.
- No requiere autenticación ni cuerpo de solicitud.
- No incluye paginación, filtros ni búsqueda en esta versión.

Respuesta `200 OK`:

```json
{
  "items": [
    {
      "id": 1,
      "nombre": "Polo Facultad",
      "descripcion": "Polo de algodón con el logo institucional.",
      "precio_centavos": 3500000,
      "moneda": "COP",
      "imagen_url": "/assets/productos/polo-facultad.svg",
      "stock": 12,
      "disponible": true
    }
  ],
  "total": 1
}
```

El ejemplo completo con cinco productos está en [`ejemplos/productos.json`](ejemplos/productos.json).

### Campos de producto

| Campo | Tipo | Descripción |
|---|---|---|
| `id` | entero | Identificador único. |
| `nombre` | texto | Nombre visible. |
| `descripcion` | texto | Descripción breve. |
| `precio_centavos` | entero | Precio en centavos de COP. Nunca usar decimales. |
| `moneda` | texto | Siempre `COP`. |
| `imagen_url` | texto | Ruta local o URL HTTPS. |
| `stock` | entero | Unidades disponibles, nunca negativo. |
| `disponible` | booleano | `true` cuando `stock > 0`. |
| `total` | entero | Cantidad de elementos en `items`. |

## Catálogo vacío

Un catálogo sin productos activos no es un error:

```http
200 OK
```

```json
{
  "items": [],
  "total": 0
}
```

## Error del catálogo

Si la base de datos o el backend no pueden entregar el catálogo:

```http
503 Service Unavailable
Content-Type: application/json
```

```json
{
  "error": {
    "codigo": "CATALOGO_NO_DISPONIBLE",
    "mensaje": "No se pudo cargar el catálogo. Intenta de nuevo."
  }
}
```

No se exponen trazas, consultas SQL, credenciales ni rutas internas.

## CORS

El origen permitido se configura con `FRONTEND_ORIGIN`.

- Local: `http://localhost:8080`.
- Producción: dominio de CloudFront.

No se permite `*` como origen.

## Crear pedido

```http
POST /api/v1/pedidos
Content-Type: application/json
```

No requiere autenticación. No existen todavía endpoints públicos para listar o consultar pedidos y datos personales.

Solicitud de ejemplo (datos ficticios para pruebas):

```json
{
  "cliente": {
    "nombre": "Comprador de prueba",
    "correo": "prueba@example.com",
    "telefono": "+57 3001234567"
  },
  "items": [
    {
      "producto_id": 1,
      "cantidad": 2,
      "precio_centavos": 3500000
    }
  ]
}
```

### Validación

- `nombre`, `correo` y `telefono` son obligatorios. Se quitan espacios al inicio y al final; no se permiten caracteres de control.
- Nombre: de 1 a 120 caracteres. Correo: hasta 254 caracteres, con validación básica de formato, no de existencia.
- Teléfono: hasta 25 caracteres, de 7 a 15 dígitos; admite un `+` inicial, espacios, paréntesis y guiones.
- `items`: de 1 a 100 productos distintos. Para más unidades del mismo producto se usa `cantidad`, no líneas repetidas.
- `producto_id` y `cantidad`: enteros entre 1 y 2147483647. No se admiten booleanos, decimales ni cadenas numéricas.
- `precio_centavos`: entero no negativo, como máximo 9223372036854775807. Es el precio que vio el comprador, no una fuente confiable de precios.
- El servidor compara ese precio con la BD y calcula los importes con el precio de la BD. Si cambió, no crea el pedido y pide reconfirmación.
- El total no puede superar 9223372036854775807 centavos. Los cálculos son enteros, sin redondeos de punto flotante.
- No se aceptan campos adicionales, incluidos totales, estados o precios de línea calculados por el navegador.
- Límite del cuerpo: 64 KiB.

### Respuesta: `201 Created`

```json
{
  "id": 1,
  "estado": "confirmado",
  "moneda": "COP",
  "total_centavos": 7000000,
  "items": [
    {
      "producto_id": 1,
      "nombre": "Polo Facultad",
      "cantidad": 2,
      "precio_unitario_centavos": 3500000,
      "subtotal_centavos": 7000000
    }
  ]
}
```

- `id` es el número de pedido; no tiene por qué ser consecutivo sin huecos.
- Los detalles se devuelven ordenados por `producto_id`.
- Los nombres y precios de compra se guardan en el detalle para conservar el histórico.
- Se descuentan existencias y se guardan pedido y detalles en una sola transacción. Un conflicto o fallo antes del commit revierte todos los cambios.
- La actualización condicional de stock impide vender las mismas unidades a dos compradores simultáneos.
- Solo se envía éxito después de terminar el commit. La respuesta no repite los datos personales.

### Errores de pedidos

Todos usan `{"error": {"codigo": "...", "mensaje": "..."}}`.

| HTTP | Código | Acción del frontend |
|---|---|---|
| 400 | `JSON_INVALIDO` | Corregir el JSON mal formado. |
| 404 | `PRODUCTO_NO_DISPONIBLE` | Quitar o revisar el producto inexistente/inactivo. Incluye `producto_id`. |
| 409 | `PRECIO_CAMBIADO` | Actualizar el catálogo y pedir confirmación explícita. Incluye `producto_id` y `precio_centavos` vigente. |
| 409 | `STOCK_INSUFICIENTE` | Ajustar cantidades. Incluye `producto_id` y `stock` observado. |
| 413 | `SOLICITUD_DEMASIADO_GRANDE` | Reducir el cuerpo a 64 KiB como máximo. |
| 415 | `JSON_REQUERIDO` | Enviar `Content-Type: application/json`. |
| 422 | `DATOS_INVALIDOS` | Corregir los datos antes de confirmar. |
| 503 | `PEDIDOS_NO_DISPONIBLES` | Mostrar error, sin reintentar automáticamente. |

Ejemplo de precio cambiado:

```json
{
  "error": {
    "codigo": "PRECIO_CAMBIADO",
    "mensaje": "El precio cambió. Revisa el catálogo y confirma de nuevo.",
    "producto_id": 1,
    "precio_centavos": 3800000
  }
}
```

### Límite actual: reintentos

**Este endpoint todavía no es idempotente (paso 11).** Reenviar una solicitud válida puede crear otro pedido y volver a descontar stock.

Si se pierde la respuesta, hay timeout o falla la conexión durante el commit, el cliente no puede saber si el pedido quedó guardado. No vaciar el carrito ni reintentar automáticamente; mostrar que la confirmación es incierta. Deshabilitar el botón durante el envío ayuda, pero no sustituye la idempotencia.

No considerar terminada la prueba de reintento sin duplicados de HU-02 hasta completar el paso 11.

## Fuera de alcance actual

- Crear, editar o desactivar productos.
- Persistir el carrito en el backend, pagos, reservas y cancelaciones.
- Reintentos idempotentes (paso 11).
- Autenticación y roles.
- Paginación y búsqueda.
- Imágenes definitivas o almacenamiento de archivos en RDS.

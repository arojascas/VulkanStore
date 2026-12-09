# Contrato de API: catálogo y pedidos

Contrato para el catálogo de HU-01, la creación de pedidos de HU-02 y la consulta pública de estado. El carrito vive en el frontend. La autenticación y administración de HU-03 se documentan en [`api-admin.md`](api-admin.md). La idempotencia de HU-04 está implementada con `solicitud_id` y probada en el paso 12.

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

Se admiten credenciales para las sesiones del personal, métodos `GET`, `POST` y `PATCH`, y cabeceras `Content-Type`, `X-CSRF-Token` y `X-Pedido-Clave`. El frontend debe usar `credentials: "include"` para la administración. Ver las condiciones de cookies y CSRF en [`api-admin.md`](api-admin.md).

## Crear pedido

```http
POST /api/v1/pedidos
Content-Type: application/json
```

No requiere autenticación. No existen endpoints públicos para listar pedidos ni consultar sus datos personales.

Solicitud de ejemplo (datos ficticios para pruebas):

```json
{
  "solicitud_id": "2a67a739-1dc8-4b2d-9a4c-2d12c05fd4f1",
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

- `solicitud_id` es obligatorio y debe ser un UUID v4 canónico. Se aceptan mayúsculas y se normaliza a minúsculas. Identifica el intento de compra y permite reintentarlo sin duplicar el pedido.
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

La primera solicitud válida crea el pedido. Un reintento con la misma `solicitud_id` y el mismo contenido devuelve `200 OK` con el pedido existente, sin descontar stock otra vez.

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
  ],
  "clave_consulta": "<clave aleatoria de consulta>"
}
```

- `id` es el número de pedido; no tiene por qué ser consecutivo sin huecos.
- `clave_consulta` es un secreto aleatorio de 43 caracteres, entregado en cada respuesta exitosa. Guardarlo junto al número de pedido sin registrarlo en logs. Cada reintento exitoso emite una clave nueva e invalida la anterior. No es el identificador de idempotencia.
- Los detalles se devuelven ordenados por `producto_id`.
- Los nombres y precios de compra se guardan en el detalle para conservar el histórico.
- Se descuentan existencias y se guardan pedido y detalles en una sola transacción. Un conflicto o fallo antes del commit revierte todos los cambios.
- La actualización condicional de stock impide vender las mismas unidades a dos compradores simultáneos.
- Solo se envía éxito después de terminar el commit. La respuesta no repite los datos personales.

## Consultar estado del pedido

```http
GET /api/v1/pedidos/1/estado
X-Pedido-Clave: <clave_consulta entregada al confirmar>
```

Respuesta `200 OK`:

```json
{
  "id": 1,
  "estado": "listo_para_recoger"
}
```

- Solo devuelve `id` y `estado` (`confirmado` o `listo_para_recoger`), nunca contacto, productos ni importes.
- La clave se transmite en una cabecera, no en la URL ni en parámetros de consulta. Tratarla como un secreto y usar HTTPS en producción.
- El backend almacena únicamente su hash SHA-256. La clave no aparece en las APIs del personal.
- Pedido inexistente, clave ausente o incorrecta producen el mismo `404 PEDIDO_NO_ENCONTRADO`.
- Los pedidos anteriores a esta migración conservan sus datos, pero no tienen clave y no admiten consulta pública. El personal puede verlos autenticándose.
- La confirmación y las respuestas de la API llevan `Cache-Control: no-store` y `Referrer-Policy: no-referrer`.
- Un fallo de BD durante esta consulta devuelve `503 SERVICIO_NO_DISPONIBLE`, sin detalles internos.

### Errores de pedidos

Todos usan `{"error": {"codigo": "...", "mensaje": "..."}}`.

| HTTP | Código | Acción del frontend |
|---|---|---|
| 400 | `JSON_INVALIDO` | Corregir el JSON mal formado. |
| 404 | `PRODUCTO_NO_DISPONIBLE` | Quitar o revisar el producto inexistente/inactivo. Incluye `producto_id`. |
| 409 | `PRECIO_CAMBIADO` | Actualizar el catálogo y pedir confirmación explícita. Incluye `producto_id` y `precio_centavos` vigente. |
| 409 | `STOCK_INSUFICIENTE` | Ajustar cantidades. Incluye `producto_id` y `stock` observado. |
| 409 | `SOLICITUD_REUTILIZADA` | La clave ya se usó con otro contenido. Generar una nueva. |
| 413 | `SOLICITUD_DEMASIADO_GRANDE` | Reducir el cuerpo a 64 KiB como máximo. |
| 415 | `JSON_REQUERIDO` | Enviar `Content-Type: application/json`. |
| 422 | `DATOS_INVALIDOS` | Corregir los datos antes de confirmar. |
| 503 | `PEDIDOS_NO_DISPONIBLES` | Mostrar error y reintentar con la misma `solicitud_id` y el mismo contenido. |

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

### Idempotencia y reintentos

- `solicitud_id` se guarda con el pedido y tiene una restricción única en la base de datos.
- Repetir la misma clave con el mismo contenido devuelve el pedido existente con `200`, sin crear otro ni descontar stock de nuevo.
- Reutilizar la clave con otro contenido responde `409 SOLICITUD_REUTILIZADA` y no modifica nada.
- Dos solicitudes simultáneas con la misma clave producen como máximo un pedido.
- La clave queda libre si la solicitud falla antes del commit. Un reintento corregido con la misma clave puede completar la compra.
- Si se pierde la respuesta o hay timeout, conservar la clave y el contenido, y reintentar exactamente igual. No vaciar el carrito ni cambiar datos antes de reintentar.
- Generar una clave nueva si cambian productos, cantidades, precios o datos de contacto.
- No registrar `solicitud_id` ni `clave_consulta` en logs.

## Fuera de alcance actual

- Persistir el carrito en el backend, pagos, reservas y cancelaciones.
- Paginación y búsqueda del catálogo público.
- Imágenes definitivas o almacenamiento de archivos en RDS.

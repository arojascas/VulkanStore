# Contrato de API: catálogo

Contrato inicial para HU-01. Define únicamente el health check y la consulta pública del catálogo. Carrito, pedidos, administración y autenticación pertenecen a historias posteriores.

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

## Fuera de alcance

- Crear, editar o desactivar productos.
- Carrito y creación de pedidos.
- Autenticación y roles.
- Paginación y búsqueda.
- Imágenes definitivas o almacenamiento de archivos en RDS.

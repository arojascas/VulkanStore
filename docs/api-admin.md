# API de administración (paso 9)

Base: `/api/v1`. Usa JSON y los errores `{"error":{"codigo":"...","mensaje":"..."}}`. No incluye pantallas de frontend, registro público, recuperación de contraseñas ni idempotencia del checkout.

## Permisos

| Operación | Administrador | Bodega | Anónimo |
|---|---|---|---|
| Consultar catálogo público y crear pedido | Sí | Sí | Sí |
| Listar, crear, editar y desactivar productos | Sí | No | No |
| Ver pedidos, contacto y detalles | Sí | Sí | No |
| Marcar pedido listo para recoger | Sí | Sí | No |

Las cuentas se crean por CLI, no por una API pública. Para la demo local, el comando seed crea admin/admin y bodega/bodega si no existen. Son credenciales débiles solo para demo; cambiarlas o desactivarlas antes de producción. crear-usuario exige contraseñas de 12 a 128 caracteres para cuentas reales. Los permisos y la activación del usuario se consultan en la BD en cada petición; no se confía en un rol enviado por el navegador.

## Sesiones y CSRF

1. Hacer `GET /auth/sesion` con `credentials: "include"`. Devuelve `usuario` (o `null`), `csrf_token` y `expira_en` en UTC. Establece una cookie anónima cuando no existe una sesión válida.
2. Hacer `POST /auth/login` con `credentials: "include"`, JSON y `X-CSRF-Token` recibido en el paso anterior:

   ```json
   {"usuario": "<cuenta creada por CLI>", "contrasena": "<contraseña de la cuenta>"}
   ```

3. Login correcto: `200` con la misma estructura que `/auth/sesion`, incluyendo el usuario `{id, usuario, rol}`. La cookie y el token CSRF rotan; usar el nuevo token a partir de este punto.
4. Para `POST` y `PATCH` de administración y para logout, enviar `X-CSRF-Token`. No hace falta en `GET`.
5. Hacer `POST /auth/logout` con CSRF para invalidar la sesión en la BD y eliminar la cookie. Devuelve `200 {"mensaje":"Sesión cerrada."}`. Una copia de la cookie anterior deja de funcionar.

La cookie `vulkanstore_session` contiene un identificador aleatorio opaco, no contraseñas, permisos ni datos personales. Es `HttpOnly`, de host y con `Path=/api/v1`. En la BD se guarda su hash. La sesión dura 8 horas desde su creación, sin renovación automática por actividad. El token CSRF no se guarda en `localStorage`; recuperarlo con `/auth/sesion` después de recargar la página.

`SESSION_COOKIE_SECURE` es `true` por defecto. Para HTTP local, usar `false` en el `.env` ignorado; no usar ese ajuste en producción. `SESSION_COOKIE_SAMESITE` admite `Lax` (por defecto), `Strict` o `None`. Si frontend y backend están en sitios distintos, se requiere `None` y HTTPS (`Secure=true`), aunque algunos navegadores pueden bloquear cookies de terceros. Se prefiere publicar la API bajo el mismo sitio del frontend al construir la infraestructura.

El origen del navegador debe coincidir exactamente con `FRONTEND_ORIGIN`, sin barra final. CORS permite credenciales solo para ese origen; una mutación del personal con otro `Origin` también se rechaza en el servidor. Los clientes CLI sin `Origin` siguen necesitando cookie y CSRF.

Cinco contraseñas erróneas bloquean la cuenta activa durante 15 minutos. Credenciales incorrectas, cuenta inexistente, inactiva o bloqueada devuelven el mismo `401 CREDENCIALES_INVALIDAS`. Esto no sustituye una limitación global de peticiones en el despliegue; no exponer el servidor de desarrollo a Internet.

### Ejemplo para Rios

```javascript
const base = "http://localhost:8000/api/v1";
const sesion = await fetch(`${base}/auth/sesion`, {
  credentials: "include",
}).then((respuesta) => respuesta.json());

const respuesta = await fetch(`${base}/auth/login`, {
  method: "POST",
  credentials: "include",
  headers: {
    "Content-Type": "application/json",
    "X-CSRF-Token": sesion.csrf_token,
  },
  body: JSON.stringify({ usuario, contrasena }),
});
if (!respuesta.ok) {
  throw new Error("No se pudo iniciar sesión.");
}
const autenticada = await respuesta.json();
// Usar autenticada.csrf_token para las siguientes mutaciones, no el token anónimo.
```

Las variables `usuario` y `contrasena` provienen del formulario del paso 10; no son credenciales incluidas en el código. No registrar cookies, contraseñas, CSRF ni claves de consulta en logs.

## Productos

### Listar (incluye inactivos)

`GET /admin/productos?pagina=1&limite=20`

Devuelve `{items, total, pagina, limite}`. Cada producto contiene los campos del catálogo público más `activo` y `version`. Orden ascendente por ID. `limite`: 1 a 100; `pagina`: 1 a 1000000. Una página fuera del conjunto devuelve `items: []`.

### Crear

`POST /admin/productos` devuelve `201` con el producto creado:

```json
{
  "nombre": "Producto de prueba",
  "descripcion": "Datos ficticios de ejemplo.",
  "precio_centavos": 3500000,
  "moneda": "COP",
  "imagen_url": "/assets/productos/prueba.svg",
  "stock": 5,
  "activo": true
}
```

Todos los campos son obligatorios excepto `activo`, que comienza en `true`. La ruta de imagen es un ejemplo; este endpoint no crea ni sube archivos. `id`, `disponible` y `version` los calcula el backend.

- Nombre: 1 a 120 caracteres; descripción: hasta 2000 (admite texto vacío).
- Precio: entero de 0 a 9223372036854775807 centavos. Stock: entero de 0 a 2147483647.
- Moneda: solo `COP`. `activo`: booleano, no cadena.
- Imagen: ruta bajo `/assets/productos/` sin segmentos `..`, o URL HTTPS sin credenciales. No se descarga la URL en el backend.
- Se rechazan campos adicionales, caracteres de control y datos fuera de rango.

### Editar y desactivar

`PATCH /admin/productos/1` devuelve `200` con el producto actualizado:

```json
{"version": 1, "stock": 5, "precio_centavos": 3800000}
```

Debe incluir la última `version` leída y al menos un campo editable. Cada edición y compra incrementa la versión. Si hubo una compra u otra edición mientras el administrador tenía el formulario abierto, responde `409 PRODUCTO_MODIFICADO` sin sobrescribir los datos; recargar el producto antes de reconfirmar.

Para desactivar: `{"version": 2, "activo": false}`. No existe borrado físico. Los pedidos conservan nombres y precios históricos aunque se edite o desactive el producto.

## Pedidos del personal

- `GET /admin/pedidos?estado=confirmado&pagina=1&limite=20`: lista paginada, pedidos más recientes primero. `estado` es opcional; admite `confirmado` y `listo_para_recoger`.
- `GET /admin/pedidos/1`: detalle de un pedido.
- `PATCH /admin/pedidos/1/estado` con `{"estado":"listo_para_recoger"}`: única transición admitida, desde `confirmado`. Devuelve el pedido actualizado. Repetirla responde `409 TRANSICION_INVALIDA`; consultar el estado antes de reenviar.

Las respuestas internas contienen el pedido del contrato público más `cliente: {nombre, correo, telefono}`. No muestran claves de consulta, sus hashes ni identificadores de idempotencia. Cambiar el estado no modifica precios, cantidades o stock. La consulta pública del cliente está en [`api.md`](api.md#consultar-estado-del-pedido) y no devuelve contacto ni detalles.

## Errores

| HTTP | Código | Significado |
|---|---|---|
| 400 | `JSON_INVALIDO` | JSON mal formado. |
| 401 | `AUTENTICACION_REQUERIDA` | Sesión ausente, expirada, revocada o usuario inactivo. |
| 401 | `CREDENCIALES_INVALIDAS` | Login fallido o cuenta bloqueada. |
| 403 | `CSRF_INVALIDO` | Falta CSRF, token anterior o `Origin` no permitido. |
| 403 | `PERMISO_DENEGADO` | El rol no puede ejecutar la operación. |
| 404 | `PRODUCTO_NO_ENCONTRADO` / `PEDIDO_NO_ENCONTRADO` | No existe el recurso. |
| 409 | `PRODUCTO_MODIFICADO` | Versión antigua en una edición. |
| 409 | `TRANSICION_INVALIDA` | No se puede hacer ese cambio de estado. |
| 413 | `SOLICITUD_DEMASIADO_GRANDE` | Se superan los 64 KiB. |
| 415 | `JSON_REQUERIDO` | Falta el tipo de contenido JSON. |
| 422 | `DATOS_INVALIDOS` | Campos, tipos o rangos inválidos. |
| 503 | `SERVICIO_NO_DISPONIBLE` | Fallo de BD, sin detalles internos. |

Todas las respuestas de `/api/v1/`, incluidos errores y datos del personal, se envían con `Cache-Control: no-store`. Esto no sustituye TLS, cifrado de RDS, permisos de infraestructura ni la protección contra abuso del despliegue definitivo.

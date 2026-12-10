# Backend local

Requiere Python 3.12 o superior. Los comandos siguientes se ejecutan desde la raíz del repositorio en PowerShell; no instalan herramientas globales.

## Preparación

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r app/requirements-dev.txt
Copy-Item app/.env.example .env
.\.venv\Scripts\python.exe -m flask --app app/src/app db upgrade
.\.venv\Scripts\python.exe -m flask --app app/src/app seed
.\.venv\Scripts\python.exe -m flask --app app/src/app run --host 127.0.0.1 --port 8000
```

No sobrescribir un `.env` existente al preparar el entorno. Flask CLI carga el `.env` de la raíz; también se pueden definir variables de entorno directamente. `python app/src/app.py` conserva el arranque anterior y lee las variables del proceso, no carga `.env` por sí mismo.

- `DATABASE_URL`: por defecto `sqlite:///vulkanstore.db`, guardada en `app/src/instance/` (ignorada por Git).
- `FRONTEND_ORIGIN`: por defecto `http://localhost:8080`. Usar un solo origen explícito, sin `*`.
- `SESSION_COOKIE_SECURE`: `true` por defecto; el `.env.example` usa `false` exclusivamente para HTTP local. En producción debe ser `true`.
- `SESSION_COOKIE_SAMESITE`: `Lax` por defecto. `None` requiere `Secure=true` y HTTPS si frontend y API se publican en sitios distintos.
- PostgreSQL: `postgresql+psycopg://usuario:clave@localhost:5432/vulkanstore`. También se aceptan los prefijos `postgresql://` y `postgres://`.
- Para RDS, configurar la URL con TLS (por ejemplo `?sslmode=require`) y gestionar secretos fuera de Git. RDS cifrado, red y despliegue se implementan en los pasos de infraestructura, no aquí.

El seed inserta los cinco productos de ejemplo que falten por ID y crea las cuentas demo admin/admin y bodega/bodega si no existen. No repone stock, no reactiva productos ni sobrescribe ediciones ni cuentas existentes. `src/productos.json` es la copia empaquetada del ejemplo aprobado en `docs/ejemplos/productos.json`; una prueba exige que coincidan. No ejecutar seed para reponer inventario.

## Consulta y compra de prueba

En otra terminal:

```powershell
Invoke-RestMethod http://localhost:8000/health
Invoke-RestMethod http://localhost:8000/api/v1/productos
$solicitudId = [guid]::NewGuid().ToString()
$pedido = @{
    solicitud_id = $solicitudId
    cliente = @{ nombre = 'Comprador de prueba'; correo = 'prueba@example.com'; telefono = '+57 3001234567' }
    items = @(@{ producto_id = 1; cantidad = 2; precio_centavos = 3500000 })
} | ConvertTo-Json -Depth 4
Invoke-RestMethod http://localhost:8000/api/v1/pedidos -Method Post -ContentType 'application/json' -Body $pedido
```

Contrato completo y errores: [`docs/api.md`](../docs/api.md). La compra descuenta stock de verdad en la base local. Repetir exactamente el mismo `$pedido` con el mismo `$solicitudId` devuelve `200` con el pedido existente y no descuenta stock otra vez. Si cambias productos, cantidades o datos, genera un `$solicitudId` nuevo.

La confirmación entrega `clave_consulta`. Guardarla con el ID del pedido y enviarla como `X-Pedido-Clave` a `GET /api/v1/pedidos/<id>/estado`. No enviarla en la URL ni registrarla en logs. La consulta solo devuelve estado y número de pedido. Cada respuesta exitosa, incluido el reintento, entrega una clave nueva y la anterior deja de funcionar.

## Cuentas del personal

El seed crea las cuentas demo admin/admin y bodega/bodega si no existen. Son credenciales débiles solo para local; cambiarlas o desactivarlas antes de producción. Para cuentas reales, crear por CLI:

```powershell
.\.venv\Scripts\python.exe -m flask --app app/src/app crear-usuario --usuario admin.local --rol administrador
.\.venv\Scripts\python.exe -m flask --app app/src/app crear-usuario --usuario bodega.local --rol bodega
```

`admin.local` y `bodega.local` son nombres de ejemplo, no cuentas preexistentes. Puedes cambiarlos por nombres de 3 a 80 caracteres: minúsculas, números, `.`, `_` o `-`. El comando pide una contraseña de 12 a 128 caracteres y confirmación, sin mostrarla ni incluirla en argumentos. Guarda un hash scrypt, no texto plano, y no sobrescribe cuentas existentes. El seed tampoco sobrescribe cuentas demo existentes.

Contrato para login, cookie, CSRF, permisos, edición de productos y pedidos: [`docs/api-admin.md`](../docs/api-admin.md). Bodega solo ve pedidos y los marca listos; no gestiona productos.

La migración del paso 9 conserva productos, pedidos y detalles existentes. Los productos anteriores comienzan con `version=1`; los pedidos anteriores no obtienen retroactivamente una clave pública de consulta. Esa limitación no impide que el personal los consulte autenticándose. No ejecutar downgrade en una BD con sesiones que se quieran conservar: elimina las cuentas, sesiones, versiones y claves incorporadas en ese paso.

La migración del paso 11 conserva los pedidos existentes. Esos pedidos quedan con `solicitud_id` nulo y no se pueden reintentar de forma idempotente; los nuevos sí.

## Docker local

Desde la raíz:

    cd app
    docker compose up --build

Servicios:

- Frontend: http://localhost:8080
- Backend: http://localhost:8000

El frontend usa nginx y proxy /api/ al backend. La base local es SQLite en el volumen backend-data. Al arrancar, el backend ejecuta las migraciones y el seed, que crea los cinco productos y las cuentas demo admin/admin y bodega/bodega.

Las cuentas demo son solo para local. No usarlas en producción. Para cuentas reales:

    docker compose exec backend flask --app app crear-usuario --usuario admin.local --rol administrador

Comandos útiles:

    docker compose ps
    docker compose logs -f backend
    docker compose down
    docker compose down -v

down detiene los contenedores y conserva el volumen. down -v borra la base y los datos. El Compose local es para demostración. En AWS, RDS cifrado, ECS y ALB están desplegados; CloudFront está bloqueado por AWS Academy y el frontend se sirve desde ECS. Ver el README principal y `docs/despliegue-aws.md`. En ECS, las migraciones deben ejecutarse como una tarea aparte, no en cada instancia.

## Pruebas

```powershell
.\.venv\Scripts\python.exe -m pytest -c app/pytest.ini -q
```

Por defecto cada prueba usa SQLite en un directorio temporal y ejecuta la migración inicial. Las pruebas no usan `DATABASE_URL` ni la base de desarrollo. Las pruebas de concurrencia real se omiten en SQLite y se ejecutan en PostgreSQL.

Para PostgreSQL, usar exclusivamente una base de pruebas y un usuario con permiso para crear esquemas:

```powershell
$env:TEST_DATABASE_URL = 'postgresql+psycopg://usuario:clave@localhost:5432/vulkanstore_test'
.\.venv\Scripts\python.exe -m pytest -c app/pytest.ini -q
Remove-Item Env:TEST_DATABASE_URL
```

Cada prueba crea un esquema `vulkanstore_test_<uuid>` y elimina solo ese esquema al terminar. Se prueban migraciones con datos previos, catálogo, seed, validaciones, idempotencia, stock concurrente, rollback, histórico, sesiones, CSRF, roles, edición versionada, consulta de estado y CORS.

## Migraciones futuras

Después de editar modelos:

```powershell
.\.venv\Scripts\python.exe -m flask --app app/src/app db migrate -m 'describir cambio'
.\.venv\Scripts\python.exe -m flask --app app/src/app db upgrade
.\.venv\Scripts\python.exe -m flask --app app/src/app db check
```

Revisar siempre la migración generada antes de aplicarla. No ejecutar `db downgrade base` sobre datos que se quieran conservar: elimina las tablas de esta entrega.

## Límites de esta entrega

- El servidor de Flask es solo para desarrollo; para la demo local usar Docker Compose.
- El Dockerfile empaqueta src, migrations y el entrypoint. El Compose local usa SQLite en un volumen; la demo en AWS usa RDS y ECS.
- Jenkins y la infraestructura AWS están desplegados. Ver `docs/despliegue-aws.md` y `evidencias/lab04-jenkins/`.
- La API de pedidos es pública y CORS no es autenticación ni protección contra abuso. No exponer este servidor local a Internet.
- Usar solo datos ficticios en desarrollo y pruebas. Los datos reales de compradores deben ir al RDS cifrado del entorno definitivo.
- No hay pagos ni correos salientes. Autenticación, administración e idempotencia están implementadas (pasos 9, 10 y 11).

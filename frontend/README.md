# Frontend de VulkanStore

Aplicación estática de catálogo, carrito, checkout y administración. No tiene framework ni paso de build.

## Cómo ejecutarla

Requisitos: backend en el puerto 8000 y Python para servir archivos.

    # Terminal 1, desde la raíz
    .\.venv\Scripts\python.exe -m flask --app app/src/app run --host 127.0.0.1 --port 8000

    # Terminal 2, desde la raíz
    python -m http.server 8080 --directory frontend

Abrir http://localhost:8080.

El backend debe permitir el origen http://localhost:8080. Es el valor por defecto de FRONTEND_ORIGIN.

La URL de la API se configura en frontend/config.js. Para producción, cambiarla por el dominio de CloudFront o del ALB.

## Docker

El contenedor nginx sirve el frontend y proxy /api/ al backend. Se levanta desde app:

    cd app
    docker compose up --build

Abrir http://localhost:8080. La API queda en http://localhost:8000. El contenedor usa config.docker.js con la API en el mismo origen; config.js sigue siendo para el servidor Python local.

## Páginas

- index.html: catálogo con estados de carga, vacío, error y reintento.
- carrito.html: carrito persistente en localStorage.
- checkout.html: datos de contacto, resumen y confirmación idempotente.
- pedido.html: confirmación y consulta de estado con la clave.
- admin/login.html: acceso del personal.
- admin/productos.html: lista, crea, edita y desactiva productos.
- admin/pedidos.html: lista, filtra, ve el detalle y marca pedidos listos.

## Administración

- El rol administrador gestiona productos y pedidos.
- El rol bodega solo ve pedidos y los marca listos.
- No hay registro público. El seed de demo crea admin/admin y bodega/bodega si no existen.

El seed de productos y cuentas demo:

    .\.venv\Scripts\python.exe -m flask --app app/src/app seed

Las cuentas demo usan la misma palabra como contraseña. Son solo para local; no usarlas en producción. El seed no sobrescribe cuentas existentes.

Para cuentas reales, crear por CLI, desde la raíz:

    .\.venv\Scripts\python.exe -m flask --app app/src/app crear-usuario --usuario admin.local --rol administrador
    .\.venv\Scripts\python.exe -m flask --app app/src/app crear-usuario --usuario bodega.local --rol bodega

El comando pide una contraseña de 12 a 128 caracteres y confirmación. No se guarda en el repositorio.

En local, el frontend corre en el puerto 8080 y la API en el 8000. El backend debe permitir el origen http://localhost:8080. Para que la cookie de sesión funcione por HTTP, el backend local debe usar SESSION_COOKIE_SECURE=false. El archivo app/.env.example ya incluye ese valor para desarrollo.

La sesión vive en una cookie HttpOnly y el CSRF se mantiene en memoria. El frontend no guarda tokens en localStorage. Si la sesión expira, redirige al login.

## Comportamiento importante

- El carrito se guarda en localStorage con la clave vulkanstore.carrito.v1.
- El checkout genera un solicitud_id UUID v4 por intento y lo conserva en localStorage con la clave vulkanstore.checkout.pendiente.v1.
- Si se pierde la respuesta, el botón Reintentar ahora reenvía el mismo intento. No se debe vaciar el carrito ni cambiar los datos antes de reintentar.
- Si cambian productos, cantidades, precios o datos, se genera una clave nueva.
- La confirmación entrega una clave_consulta. Se guarda en localStorage con la clave vulkanstore.pedido.ID.clave y se usa en la cabecera X-Pedido-Clave.
- Cada respuesta exitosa rota la clave_consulta. La anterior deja de funcionar.
- Los datos del formulario se guardan en sessionStorage mientras la pestaña está abierta. No se envían a ningún servicio externo.

## Dirección visual

Catálogo institucional con vidrio líquido como acento.

- Azul facultad, blanco frío, grafito y petróleo.
- Fraunces para titulares y Public Sans para texto.
- Vidrio en la cabecera fija, el resumen del checkout y la tarjeta de login administrativo. Máximo dos elementos por página. Sin vidrio en tarjetas, tablas, botones ni modales.
- Si el navegador no soporta backdrop-filter, se usa un fondo sólido con el mismo contraste.
- Tema claro fijo: la identidad es un catálogo impreso de la facultad; un tema oscuro rompería la metáfora de papel y tinta. Si se necesita más adelante, se implementa con tokens y se prueban ambos modos.
- Las imágenes son SVG de muestra. No simulan fotos reales. Se reemplazan cuando existan fotos definitivas.

## Pruebas manuales recomendadas

1. Catálogo con 5 productos, uno agotado y precios en COP.
2. Catálogo vacío y backend apagado: estados vacío y error con reintento.
3. Agregar, cambiar cantidad, quitar y recargar: el carrito persiste.
4. Checkout exitoso: número de pedido y clave.
5. Precio cambiado: el resumen se actualiza y pide confirmar de nuevo.
6. Stock insuficiente: se ajusta o se quita el producto.
7. Fallo de red: conservar el intento y reintentar con la misma clave.
8. Consulta de estado con clave correcta, incorrecta y sin clave.
9. Administrador: login, crear y editar producto, desactivar y conflicto de versión.
10. Bodega: solo pedidos, filtro, detalle y marcar listo.
11. Sesión expirada, permisos denegados y logout.
12. 360, 768 y 1280 px, teclado, foco y contraste.

## Límites

- Sin framework, sin build y sin dependencias de UI.
- Sin pagos ni correos salientes.
- Las fuentes se cargan desde Google Fonts. Antes de desplegar en S3 y CloudFront, conviene autoalojarlas para evitar una dependencia externa.
- El frontend no valida la identidad del comprador; el backend valida los datos y el stock.
- No se deben registrar claves de consulta ni datos personales en logs.

# Cierre: demo final

Capturas tomadas el 2026-12-10 contra el stack `vulkanstore-demo`.

- `01-demo-catalogo.png`: catálogo servido por el ALB.
- `02-demo-api.png`: respuesta de `/api/v1/productos`.
- `03-demo-admin.png`: acceso al panel administrativo.
- `raw-demo.txt`: cabeceras y cuerpos de `/health` y `/api/v1/productos`.

La prueba automatizada está en `../pruebas/pytest-output-20261210.txt`: 170 aprobadas y 2 omitidas en SQLite. Las dos pruebas de concurrencia real se ejecutan en PostgreSQL con `TEST_DATABASE_URL`.

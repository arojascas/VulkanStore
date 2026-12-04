# 🏷️ VulkanStore

**Tienda virtual de productos institucionales de la facultad.**
Gestión de Tecnologías en la Nube, GTN 2026-2, grupo 04.

| Campo | Valor |
|---|---|
| Proyecto | 04 - Tienda virtual de la facultad |
| Integrantes | Alejandro Rojas, Juan Sebastian Rios |
| URL demo | Pendiente de despliegue |
| Costo mensual real | Pendiente de facturación (objetivo: USD 20) |
| Despliegue previsto | `aws cloudformation deploy --template-file iac/main.yaml --stack-name gtn-vulkanstore --capabilities CAPABILITY_NAMED_IAM` |

## Problema

La tienda de productos institucionales vende actualmente solo de forma física los jueves. El proyecto debe ofrecer un catálogo en línea con carrito simple, soportar los picos de cada lanzamiento y conservar los pedidos aunque falle un componente.

## Alcance

- Catálogo con fotos, precios y disponibilidad.
- Carrito y envío de pedidos para recoger en la facultad.
- Administración de productos y pedidos.
- Preparación y seguimiento de despachos por parte de bodega.
- Persistencia de pedidos que evite pérdidas ante fallos.

## Arquitectura objetivo

- Frontend y backend separados en al menos dos contenedores.
- Backend en ECS Fargate.
- Base de datos relacional cifrada en RDS.
- Archivos estáticos en S3, distribuidos con CloudFront.
- Infraestructura completa y reproducible con CloudFormation.

El diagrama de arquitectura con zonas de disponibilidad se agregará en `docs/arquitectura.png`.

## Decisiones y costos

- Decisiones completas: `docs/decisiones.md`.
- Estimación y comparación de costos: `docs/costos.md`.

## Cómo levantar

Para ejecutar y probar el backend con base de datos, migraciones y catálogo de ejemplo, seguir [`app/README.md`](app/README.md).

Para el catálogo, el carrito, el checkout y la administración local, seguir [`frontend/README.md`](frontend/README.md). El frontend se sirve en `http://localhost:8080` y consume la API en `http://localhost:8000`. El panel de administración está en `http://localhost:8080/admin/login.html`; el seed de ejemplo crea admin/admin y bodega/bodega, y las cuentas reales se crean por CLI según esa guía.

Para levantar la tienda completa en Docker:

```bash
cd app
docker compose up --build
```

Frontend: `http://localhost:8080`.
Backend: `http://localhost:8000`.

El frontend usa nginx y proxy `/api/` al backend. La base local es SQLite en un volumen. El seed crea los productos y las cuentas demo `admin`/`admin` y `bodega`/`bodega`, solo para demostración. El comando de despliegue en AWS quedará habilitado cuando la infraestructura de `iac/` esté completa.

## Estado

El catálogo, el carrito, el checkout, la administración y Docker Compose funcionan en local. La infraestructura AWS, el pipeline, la URL demo y las evidencias se incorporarán progresivamente.

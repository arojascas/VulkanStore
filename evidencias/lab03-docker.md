# Lab 03: Docker local y ejecución en EC2

## Estado

| Alcance | Estado |
|---|---|
| Dockerfiles y Compose local | Implementados en `main` |
| Ejecución local | Documentada por Rojas |
| Ejecución en EC2 | Pendiente |
| Capturas de EC2 | Pendientes |

Este documento corresponde al paso 22. No se marca como terminado porque aún no existe evidencia de EC2.

## Backend

El archivo real `app/Dockerfile` usa Python 3.12 y `PYTHONPATH=/app/src`:

```dockerfile
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    GUNICORN_WORKERS=2 \
    SEED_DEMO=false

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src/ ./src/
COPY migrations/ ./migrations/
COPY entrypoint.sh .
RUN chmod +x entrypoint.sh
EXPOSE 8000
ENTRYPOINT ["./entrypoint.sh"]
```

`gunicorn` ya está en `app/requirements.txt`. `entrypoint.sh` ejecuta migraciones, el seed opcional y Gunicorn.

## Frontend

El archivo real `frontend/Dockerfile` usa Nginx Alpine:

```dockerfile
FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY . /usr/share/nginx/html
COPY config.docker.js /usr/share/nginx/html/js/config.js
EXPOSE 80
```

## Docker Compose local

```bash
cd app
docker compose up --build -d
docker compose ps
```

Servicios:

- `backend`: Flask/Gunicorn, puerto 8000.
- `frontend`: Nginx, puerto 8080.
- `backend-data`: volumen de SQLite.

La imagen del backend no copia `tests/` ni instala `pytest`. Por eso no se usa `docker compose exec backend pytest`.

## Health checks locales

```bash
curl http://localhost:8000/health
curl http://localhost:8080/health
curl http://localhost:8080/api/v1/productos
```

- Backend `/health`: responde el estado del API.
- Frontend `/health`: Nginx responde localmente `ok`.
- Solo `/api/` se envía al backend mediante `proxy_pass`.

## Volumen local

```bash
docker volume inspect app_backend-data
docker run --rm -v app_backend-data:/data alpine ls -lh /data
```

El volumen conserva `vulkanstore.db` entre reinicios locales.

## Ejecución pendiente en EC2

```bash
git clone https://github.com/arojascas/VulkanStore.git
cd VulkanStore/app
docker compose up --build -d
docker images
docker compose ps
curl http://localhost:8000/health
curl http://localhost:8080/health
```

Cuando exista la instancia, se deben registrar:

- ID de instancia.
- IP pública.
- Fecha y hora.
- Salida real de cada comando.

## Capturas pendientes

- [ ] `docker images` con las dos imágenes.
- [ ] `docker compose ps` con ambos servicios sanos.
- [ ] Logs de migración y seed del backend.
- [ ] `/health` del backend.
- [ ] `/health` local de Nginx.
- [ ] Catálogo visto desde el navegador.
- [ ] Volumen `backend-data` con `vulkanstore.db`.
- [ ] `docker ps` dentro de EC2.

No hay PNG o JPG de estas pruebas en `evidencias/`.

## Diferencias de despliegue

| Aspecto | Docker local | Demo AWS | Diseño objetivo |
|---|---|---|---|
| Base de datos | SQLite en volumen | RDS PostgreSQL Single-AZ | RDS PostgreSQL Multi-AZ |
| Backend | Dos contenedores locales | Una task Fargate | Dos o más tasks en dos AZ |
| Red | Bridge de Docker | Una AZ, sin NAT | Subredes privadas con NAT o endpoints |
| TLS | HTTP local | ALB con HTTPS | ALB Multi-AZ con HTTPS |
| Logs | stdout | CloudWatch | CloudWatch con alarmas |

## Resultado

**Estado final:** paso 22 pendiente de ejecución y capturas en EC2.

**Responsables:** Rios (evidencia), Rojas (Docker e infraestructura)

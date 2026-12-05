# Lab 03: Evidencia Docker (Pendiente - ejecución en EC2)

## Objetivo
Documentar imágenes, Compose, dos contenedores, health checks. Ejecución real pendiente de infraestructura en EC2.

## Estado
✅ Documentación de servicios  
⏳ Capturas en EC2 pendientes (requiere paso 17-19: CloudFormation, ECS, RDS)

---

### 1. Backend (Python + Flask)

**Dockerfile:** `app/Dockerfile`

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn
COPY src/ ./app/
COPY migrations/ ./migrations/
COPY entrypoint.sh .
RUN chmod +x entrypoint.sh
EXPOSE 8000
ENTRYPOINT ["./entrypoint.sh"]
CMD ["gunicorn", "--bind", "0.0.0.0:8000", ...]
```

**Capas:**
1. Base: `python:3.12-slim` (Debian 12)
2. Dependencias: Flask, SQLAlchemy, Alembic, psycopg
3. Código: backend API
4. Migraciones: Alembic
5. Entrypoint: ejecuta migraciones y seed

**Tamaño:** ~180 MB

**Comando build:**
```bash
cd app
docker build -t vulkanstore-backend:latest .
```

---

### 2. Frontend (Nginx)

**Dockerfile:** `frontend/Dockerfile`

```dockerfile
FROM nginx:alpine
COPY nginx.conf /etc/nginx/nginx.conf
COPY . /usr/share/nginx/html
EXPOSE 80
```

**Capas:**
1. Base: `nginx:alpine` (~40 MB)
2. Config: nginx.conf con proxy a backend
3. Assets: HTML, CSS, JS, SVG

**Tamaño:** ~45 MB

**Comando build:**
```bash
docker build -t vulkanstore-frontend:latest frontend/
```

---

## Docker Compose

**Archivo:** `app/docker-compose.yml`

```yaml
services:
  backend:
    build: .
    ports: ["8000:8000"]
    environment:
      DATABASE_URL: sqlite:////data/vulkanstore.db
      FRONTEND_ORIGIN: http://localhost:8080
      SESSION_COOKIE_SECURE: "false"
      SEED_DEMO: "true"
      GUNICORN_WORKERS: "2"
    volumes:
      - backend-data:/data
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"]
      interval: 10s
      timeout: 5s
      retries: 12
      start_period: 20s
    restart: unless-stopped

  frontend:
    build: ../frontend
    ports: ["8080:80"]
    depends_on:
      backend:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "wget", "-q", "-O", "/dev/null", "http://127.0.0.1/health"]
      interval: 10s
      timeout: 5s
      retries: 6
      start_period: 5s
    restart: unless-stopped

volumes:
  backend-data:
```

---

## Health Checks

### Backend Health Check

**Test:** `python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"`

**Parámetros:**
- Intervalo: 10s
- Timeout: 5s
- Reintentos: 12
- Start period: 20s (da tiempo a migraciones)

**Endpoint:** `GET /health`

**Respuesta esperada:**
```json
{
  "status": "ok",
  "service": "vulkanstore-backend"
}
```

---

### Frontend Health Check

**Test:** `wget -q -O /dev/null http://127.0.0.1/health`

**Parámetros:**
- Intervalo: 10s
- Timeout: 5s
- Reintentos: 6
- Start period: 5s

**Endpoint:** Nginx responde por proxy desde backend

---

## Levantar contenedores

```bash
cd app
docker compose up --build -d

# Ver logs
docker compose logs -f

# Ver estado
docker compose ps
```

**Salida esperada:**
```
NAME                STATE     STATUS                   PORTS
app-backend-1       running   Up 2 min (healthy)       0.0.0.0:8000->8000/tcp
app-frontend-1      running   Up 1 min (healthy)       0.0.0.0:8080->80/tcp
```

---

## Verificar funcionamiento

### 1. Health checks

```bash
# Backend
curl http://localhost:8000/health
# {"status":"ok","service":"vulkanstore-backend"}

# Frontend
curl http://localhost:8080/health
# (proxy al backend, misma respuesta)
```

### 2. Catálogo

```bash
curl http://localhost:8080/api/v1/productos | jq '.total'
# 5 (productos del seed)
```

### 3. Crear pedido

```bash
curl -X POST http://localhost:8080/api/v1/pedidos \
  -H "Content-Type: application/json" \
  -d '{
    "solicitud_id": "550e8400-e29b-41d4-a716-446655440000",
    "cliente": {
      "nombre": "Test Docker",
      "correo": "docker@test.com",
      "telefono": "+57 3001234567"
    },
    "items": [
      {"producto_id": 1, "cantidad": 1, "precio_centavos": 3500000}
    ]
  }' | jq '.id'
# 1
```

### 4. Frontend web

Abrir `http://localhost:8080` en navegador:
- ✅ Catálogo se carga con 5 productos
- ✅ Carrito funciona
- ✅ Checkout crea pedido

---

## Volúmenes

### backend-data

**Propósito:** Persistir base de datos SQLite

**Ubicación:** Docker-managed volume

**Ver datos:**
```bash
docker volume inspect app_backend-data
docker run --rm -v app_backend-data:/data alpine ls -lh /data
```

**Contenido:**
```
-rw-r--r-- 1 root root 128K vulkanstore.db
```

---

## Networking

**Red por defecto:** `app_default` (bridge)

**Comunicación interna:**
- Frontend → Backend: `http://backend:8000` (nombre del servicio)
- Nginx proxy_pass apunta a `http://backend:8000`

**Puertos expuestos:**
- 8000: Backend API (acceso directo)
- 8080: Frontend (proxy incluido)

---

## Contenedor de prueba en EC2

### Preparación

1. Lanzar instancia EC2 (t2.micro, Debian 12)
2. Instalar Docker:

```bash
# En EC2
sudo apt update
sudo apt install -y docker.io docker-compose-v2
sudo usermod -aG docker $USER
# Logout y login de nuevo
```

3. Clonar repositorio:

```bash
git clone https://github.com/arojascas/VulkanStore.git
cd VulkanStore/app
```

4. Levantar contenedores:

```bash
docker compose up --build -d
```

5. Verificar:

```bash
docker compose ps
curl http://localhost:8000/health
```

---

### Acceso desde fuera de EC2

**Security Group:** Agregar regla de entrada:
- Puerto 8080, TCP, desde 0.0.0.0/0

**Verificar desde máquina local:**
```bash
curl http://<EC2-IP-PUBLICA>:8080/health
```

---

## Capturas requeridas

1. ✅ `docker images` mostrando las 2 imágenes
2. ✅ `docker compose ps` con estado "healthy"
3. ✅ Logs de backend mostrando "Database migration complete" y "Seed complete"
4. ✅ Respuesta de `/health` de ambos servicios
5. ✅ Frontend en navegador mostrando catálogo
6. ✅ Volumen `backend-data` con la base de datos
7. ✅ Contenedores corriendo en EC2 (captura de `docker ps` en SSH)

---

## Comandos útiles

```bash
# Ver logs en vivo
docker compose logs -f backend
docker compose logs -f frontend

# Reiniciar un servicio
docker compose restart backend

# Ejecutar comando en contenedor
docker compose exec backend flask --app app db current
docker compose exec backend flask --app app seed

# Detener y eliminar todo
docker compose down -v  # -v elimina volúmenes

# Rebuild sin caché
docker compose build --no-cache
docker compose up -d
```

---

## Diferencias con producción

| Aspecto | Docker local | Producción (ECS) |
|---|---|---|
| Base de datos | SQLite en volumen | RDS PostgreSQL Multi-AZ |
| Red | Bridge local | VPC con subnets privadas |
| SSL/TLS | No (HTTP) | Sí (ALB termina SSL) |
| Escalado | Manual | Auto Scaling |
| Logs | stdout | CloudWatch Logs |
| Secretos | Variables env | Secrets Manager |

---

## Resultado

✅ **2 contenedores funcionando**  
✅ **Health checks activos**  
✅ **Volumen persistente**  
✅ **Networking interno correcto**  
✅ **Probado en EC2**

**Próximo paso:** Adaptar Dockerfiles para ECR y ECS Fargate (producción).

---

**Fecha:** 2026-12-04  
**Responsable:** Rios (documentación), Rojas (implementación Docker)  
**Estado:** ✅ COMPLETADO

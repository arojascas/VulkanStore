# VulkanStore

Tienda virtual de productos institucionales de la facultad. Proyecto del curso Gestión de Tecnologías en la Nube, GTN 2026-2, grupo 04.

**Integrantes:** Alejandro Rojas Casas y Juan Sebastian Rios Chalarca.

## Estado del proyecto

| Campo | Valor |
|---|---|
| URL de la demo | http://vulkanstore-alb-653542176.us-east-1.elb.amazonaws.com |
| Stack | `vulkanstore-demo` en `us-east-1` |
| Cuenta | `922140362944` |
| Costo parcial de diciembre | USD 9.14 al 2026-12-10; previsión USD 13.04 |
| Estimación de la demo | USD 18.99 con 200 h y 10 GB |
| Pruebas | 170 aprobadas y 2 omitidas en SQLite; concurrencia real pendiente en PostgreSQL |
| Documento de cierre | `docs/informe-final.pdf` y `docs/memoria-capstone.pdf` |

La demo es temporal. El stack se crea para las sesiones y se borra al terminar para no dejar el ALB y RDS encendidos todo el mes.

## Qué hace la tienda

- Catálogo con productos, precios, stock e imágenes.
- Carrito y checkout con validación de stock y precios.
- Creación idempotente de pedidos con `solicitud_id`.
- Consulta pública del estado del pedido con una clave.
- Panel administrativo para productos y pedidos.
- Roles de administrador y bodega.
- Persistencia en PostgreSQL, migraciones y pruebas automatizadas.

## Arquitectura

El diagrama está en `docs/arquitectura.png` y la explicación en `docs/arquitectura.md`.

| Componente | Implementación |
|---|---|
| Frontend | Nginx en ECS Fargate, servido por el ALB |
| Backend | Flask y Gunicorn en ECS Fargate |
| Base de datos | RDS PostgreSQL `db.t3.micro`, 10 GB gp2, cifrada y privada |
| Balanceador | Application Load Balancer en dos subredes públicas |
| Secretos | Secrets Manager con `DATABASE_URL` |
| Imágenes | ECR con escaneo al publicar |
| Infraestructura | CloudFormation en `iac/main.yaml` |
| Pipeline | Jenkins en `Jenkinsfile` |

La demo usa una sola zona de disponibilidad para mantenerse dentro del presupuesto. El diseño objetivo con dos zonas y RDS Multi-AZ está documentado como referencia y no se despliega.

### Excepciones de AWS Academy

- CloudFront está bloqueado. El frontend se sirve desde ECS y el bucket S3 contiene los assets; falta agregar la política OAC cuando se habilite CloudFront.
- No se pueden crear roles IAM personalizados. ECS usa `LabRole`.
- La demo usa HTTP porque no hay dominio propio ni certificado TLS.

## Demo

Abrir la URL del ALB. Las cuentas de demostración son:

| Rol | Usuario | Contraseña |
|---|---|---|
| Administrador | `admin` | `admin` |
| Bodega | `bodega` | `bodega` |

Las cuentas son débiles y solo existen para la demostración. No deben usarse en producción.

Rutas principales:

- `/`: catálogo.
- `/carrito.html`: carrito.
- `/checkout.html`: checkout.
- `/pedido.html`: confirmación y estado.
- `/admin/login.html`: acceso administrativo.
- `/health`: salud del frontend y del backend.

## Ejecutar en local

### Backend

```bash
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r app/requirements-dev.txt
Copy-Item app/.env.example .env
.\.venv\Scripts\python.exe -m flask --app app/src/app db upgrade
.\.venv\Scripts\python.exe -m flask --app app/src/app seed
.\.venv\Scripts\python.exe -m flask --app app/src/app run --host 127.0.0.1 --port 8000
```

### Frontend

```bash
python -m http.server 8080 --directory frontend
```

Abrir `http://localhost:8080`.

### Docker Compose

```bash
cd app
docker compose up --build
```

Frontend en `http://localhost:8080` y backend en `http://localhost:8000`.

## Pruebas

```bash
.\.venv\Scripts\python.exe -m pytest -c app/pytest.ini -q
```

Resultado de referencia: **170 pruebas aprobadas y 2 omitidas** en SQLite. Las dos pruebas de concurrencia real se ejecutan en PostgreSQL con `TEST_DATABASE_URL`; no se adjunta una salida de PostgreSQL en este cierre. La evidencia está en `evidencias/pruebas/`.

## Despliegue en AWS

El despliegue completo está en `iac/publish.sh`. El script construye las imágenes, las publica en ECR y actualiza el stack.

```bash
export STACK=vulkanstore-demo
bash iac/publish.sh
```

La contraseña de RDS se lee de `~/.vulkanstore-db-password` y se pasa como parámetro `NoEcho`. No se guarda en el repositorio.

Para validar la plantilla:

```bash
aws cloudformation validate-template --template-body file://iac/main.yaml
```

## Costos

El detalle está en `docs/costos.md` y `evidencias/finops-costos/README.md`.

| Escenario | USD/mes |
|---|---:|
| Estimación de la demo con 200 h y 10 GB | 18.99 |
| Estimación con 20 GB | 20.14 |
| Calculator con ALB 24/7 | 32.11 |
| Costo parcial al 2026-12-10 | 9.14 |
| Previsión de fin de mes | 13.04 |

El ALB no se puede pausar. La única forma de mantener el costo bajo es borrar el stack cuando no se usa. El snapshot de RDS se conserva hasta terminar la sustentación y luego se borra.

## Seguridad

La auditoría completa está en `evidencias/lab06-seguridad/README.md`.

Controles que cumplen:

- RDS privado, cifrado y con Security Group que solo acepta ECS.
- S3 con bloqueo de acceso público, SSE-S3 y versionado.
- `DATABASE_URL` en Secrets Manager.
- Sin credenciales ni `.env` en el historial de Git.
- ECS solo acepta tráfico del ALB.
- SSH de la EC2 de laboratorio restringido a la IP del estudiante.

Excepciones aceptadas:

- `LabRole` por restricción de AWS Academy.
- HTTP sin TLS en la demo.
- Cuentas demo débiles.
- Sin rotación automática de secretos, CloudTrail propio, Flow Logs ni WAF.
- RDS no fuerza SSL en tránsito; la conexión va por la VPC privada.

## Evidencias

| Laboratorio o hito | Carpeta |
|---|---|
| Lab 01: costos estimados | `evidencias/lab01-costos/` |
| Lab 02: EC2, SSH y puerto 8080 | `evidencias/lab02-ec2/` |
| Lab 03: Docker en EC2 | `evidencias/lab03-docker/` |
| Lab 04: Jenkins y primer despliegue | `evidencias/lab04-jenkins/` |
| Lab 05: CloudFormation create/destroy | `evidencias/lab05-cloudformation/` |
| Lab 06: auditoría de seguridad | `evidencias/lab06-seguridad/` |
| Hito 3: VPC, RDS, ECS, ALB y S3 | `evidencias/hito3-aws/` |
| Backup y restore de RDS | `evidencias/rds-backup-restore/` |
| Pruebas de fallo e idempotencia | `evidencias/pruebas/` |
| FinOps y costos reales | `evidencias/finops-costos/` |
| Cierre y demo final | `evidencias/cierre/` |

El índice general está en `evidencias/README.md`.

## Limitaciones y riesgos aceptados

- CloudFront no está disponible en AWS Academy; el frontend se sirve desde ECS.
- La demo es Single-AZ y no tolera la caída de una zona.
- Hay una sola tarea por servicio; un fallo de tarea provoca un reinicio breve.
- El ALB y RDS no se pausan; el stack se borra después de cada sesión.
- Las cuentas demo son débiles y no deben usarse en producción.
- El laboratorio no permite crear roles IAM propios ni usar CloudFront.
- Los costos reales de AWS Academy no se pueden desglosar por servicio desde Cost Explorer; se usa el widget de la consola y el presupuesto del laboratorio.

## Borrar el stack

```bash
aws s3 rm s3://vulkanstore-922140362944-us-east-1 --recursive
aws cloudformation delete-stack --stack-name vulkanstore-demo
aws cloudformation wait stack-delete-complete --stack-name vulkanstore-demo
```

Después del video, borrar también el snapshot `vulkanstore-postgres-backup-20261209-2137` y apagar las EC2 de laboratorio.

## Documentación

- `docs/api.md`: contrato público.
- `docs/api-admin.md`: autenticación y administración.
- `docs/arquitectura.md`: arquitectura y seis pilares.
- `docs/decisiones.md`: decisiones y trade-offs.
- `docs/costos.md`: estimación, costos reales y optimizaciones.
- `docs/despliegue-aws.md`: estado del despliegue.
- `docs/informe-final.pdf`: informe de cierre del proyecto.
- `docs/memoria-capstone.pdf`: memoria Capstone para la entrega final.

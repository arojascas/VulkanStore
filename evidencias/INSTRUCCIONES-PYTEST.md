# Instrucciones para capturar salida de pytest

## Requisitos no disponibles en este host

- ❌ Python no instalado
- ❌ Docker no instalado
- ❌ pytest no disponible

## Cómo obtener la salida completa

### Opción 1: Docker (recomendado)

```bash
cd app
docker compose up -d
docker compose exec backend pytest -v --tb=short > ../evidencias/pytest-output.txt 2>&1
docker compose exec backend pytest --collect-only >> ../evidencias/pytest-output.txt 2>&1
docker compose down
```

### Opción 2: Python local

```bash
cd app
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
pytest -v --tb=short tests/ > ../evidencias/pytest-output.txt 2>&1
pytest --collect-only tests/ >> ../evidencias/pytest-output.txt 2>&1
deactivate
```

### Opción 3: GitHub Actions (CI)

```yaml
# .github/workflows/test.yml
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.12'
      - run: |
          cd app
          pip install -r requirements.txt pytest
          pytest -v --tb=short
```

## Qué debe incluir el archivo `evidencias/pytest-output.txt`

```
========================= test session starts =========================
platform linux -- Python 3.12.x, pytest-8.x.x, pluggy-1.x.x
rootdir: /app
collected 172 items

tests/test_idempotencia.py::test_reintento_exacto PASSED         [  0%]
tests/test_idempotencia.py::test_misma_clave_con_contenido_distinto PASSED [  1%]
...
tests/test_pedidos.py::test_crear_pedido_valido PASSED          [ 50%]
...
========================= 170 passed, 2 skipped in 12.34s =========================

Fecha: 2026-12-05 10:30:45
Comando: pytest -v --tb=short tests/
Motor: SQLite (dev)
```

## Estado actual

⚠️ **Pendiente de ejecución** - Este host no tiene Python/Docker instalado.

Los 172 tests existen en el código:
- `app/tests/test_idempotencia.py` (16 tests)
- `app/tests/test_pedidos.py` (54 tests)
- `app/tests/test_auth.py` (32 tests)
- `app/tests/test_admin.py` (28 tests)
- `app/tests/test_catalogo.py` (15 tests)
- `app/tests/test_consulta_estado.py` (11 tests)
- `app/tests/test_config_y_migraciones.py` (10 tests)
- `app/tests/test_http.py` (4 tests)
- `app/tests/test_seed_usuarios.py` (2 tests)

**Total:** 172 tests (verificado por conteo de `def test_` en archivos)

## Para completar el paso 12

1. Ejecutar uno de los comandos arriba
2. Guardar salida en `evidencias/pytest-output.txt`
3. Commit y push
4. Actualizar PR #17

# Repetir pruebas de SQLite

La evidencia real está en `evidencias/pytest-output.txt`.

## Comando usado

```powershell
cd app
uv run --python 3.12 --with-requirements requirements-dev.txt pytest -q -rs tests/
```

## Resultado registrado

- 172 tests recolectados.
- 170 pasados.
- 2 omitidos en SQLite.
- Python 3.12.16.
- pytest 9.2.0.

Los dos casos de concurrencia requieren PostgreSQL. Para ejecutarlos, defina `TEST_DATABASE_URL` con una base PostgreSQL de pruebas y repita el comando.

No se usa coverage porque `requirements-dev.txt` no incluye `pytest-cov`.

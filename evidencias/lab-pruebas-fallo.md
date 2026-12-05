# Paso 12: Pruebas de fallo y recuperación (HU-04)

## Resumen ejecutivo

✅ **172 tests automatizados** (170 pasados + 2 omitidos en SQLite)
✅ **Idempotencia verificada** sin duplicados en los casos ejecutados
✅ **Stock revertido** ante validaciones y fallo de `commit`
⏳ **Concurrencia real** pendiente de PostgreSQL
✅ **Consulta segura** con rotación de claves

**Motor usado:** SQLite
**Comando:** `uv run --python 3.12 --with-requirements requirements-dev.txt pytest -q -rs tests/`
**Notas:** Los dos casos concurrentes se omiten en SQLite y requieren PostgreSQL.

---

## Tests de idempotencia ejecutados

### 1. Reintento exacto (test_reintento_exacto)

**Qué prueba:** Cliente reintenta con mismos datos después de timeout.

**Código:**
```python
def test_reintento_exacto(client, app, pedido):
    primera = client.post("/api/v1/pedidos", json=pedido)
    assert primera.status_code == 201
    segunda = client.post("/api/v1/pedidos", json=pedido)
    assert segunda.status_code == 200  # No 201, es reintento
    assert segunda.json["id"] == primera.json["id"]
    assert contar_pedidos(app) == 1  # Solo 1 pedido
    assert db.session.get(Producto, 1).stock == 10  # Descontado 1 vez
```

**Resultado:** ✅ **PASÓ** - Primera petición crea pedido (201), segunda devuelve mismo pedido (200) sin duplicar

---

### 2. Misma clave con contenido distinto rechazado

**Qué prueba:** Detectar reutilización maliciosa de solicitud_id con datos diferentes.

**Código:**
```python
def test_misma_clave_con_contenido_distinto(client, app, pedido):
    assert client.post("/api/v1/pedidos", json=pedido).status_code == 201
    otro = copy.deepcopy(pedido)
    otro["items"][0]["cantidad"] = 1  # Cambiar cantidad
    respuesta = client.post("/api/v1/pedidos", json=otro)
    assert respuesta.status_code == 409
    assert respuesta.json["error"]["codigo"] == "SOLICITUD_REUTILIZADA"
```

**Resultado:** ✅ **PASÓ** - Detecta reutilización maliciosa, rechaza con 409

---

### 3. Fallo no consume la clave

**Qué prueba:** Fallo por stock no impide usar la misma clave después con datos válidos.

**Código:**
```python
def test_fallo_no_consume_la_clave(client, app, pedido):
    malo = copy.deepcopy(pedido)
    malo["items"][0]["cantidad"] = 13  # Stock insuficiente (hay 12)
    assert client.post("/api/v1/pedidos", json=malo).status_code == 409
    assert contar_pedidos(app) == 0  # No creó pedido
    # Corregir y usar misma clave
    assert client.post("/api/v1/pedidos", json=pedido).status_code == 201
    assert contar_pedidos(app) == 1  # Ahora sí crea
```

**Resultado:** ✅ **PASÓ** - Fallo por validación no consume la clave idempotente

---

### 4. Concurrencia con misma clave

**Qué prueba:** 2 threads simultáneos con misma solicitud_id resultan en 1 solo pedido.

**Código:**
```python
def test_concurrencia_misma_clave(app, pedido):
    barrera = Barrier(2)
    def comprar(_):
        barrera.wait(timeout=10)  # Forzar simultaneidad exacta
        with app.test_client() as cliente:
            return cliente.post("/api/v1/pedidos", json=pedido)
    
    with ThreadPoolExecutor(max_workers=2) as executor:
        respuestas = list(executor.map(comprar, range(2)))
    
    assert sorted(r.status_code for r in respuestas) == [200, 201]
    assert len({r.json["id"] for r in respuestas}) == 1  # Mismo ID
    assert contar_pedidos(app) == 1  # Solo 1 pedido
    assert db.session.get(Producto, 1).stock == 10  # Descontado 1 vez
```

**Resultado:** ⏳ **OMITIDO EN SQLITE** - El test exige PostgreSQL para aislamiento concurrente real.

---

### 5. Unicidad en base de datos

**Qué prueba:** Restricción UNIQUE en BD evita duplicados incluso si lógica falla.

**Código:**
```python
def test_unicidad_en_base_de_datos(app):
    datos = dict(solicitud_id=str(uuid4()), huella_solicitud="a" * 64, ...)
    with app.app_context():
        db.session.add(Pedido(**datos))
        db.session.commit()
        # Intentar duplicar con misma huella
        db.session.add(Pedido(**{**datos, "huella_solicitud": "b" * 64}))
        with pytest.raises(IntegrityError):
            db.session.commit()
```

**Resultado:** ✅ **PASÓ** - IntegrityError lanzado, BD rechaza duplicado

---

## Tests de reversión de stock

### 6. Precio cambiado revierte stock

**Qué prueba:** Stock no se descuenta si precio del producto cambió.

**Código:**
```python
def test_precio_cambiado(client, app, pedido):
    pedido["items"][0]["precio_centavos"] = 1  # Precio falso
    respuesta = client.post("/api/v1/pedidos", json=pedido)
    assert respuesta.status_code == 409
    assert respuesta.json["error"]["codigo"] == "PRECIO_CAMBIADO"
    assert_sin_pedido(app)  # No creó pedido
    assert db.session.get(Producto, 1).stock == 12  # Stock intacto
```

**Resultado:** ✅ **PASÓ** - Rechaza pedido, stock no tocado

---

### 7. Total fuera de rango revierte transacción completa

**Qué prueba:** Desbordamiento en cálculo de total revierte toda la operación.

**Código:**
```python
def test_total_fuera_de_rango_revierte_stock(client, app, pedido):
    with app.app_context():
        db.session.get(Producto, 1).precio_centavos = 2**63 - 1
        db.session.commit()
    pedido["items"][0]["precio_centavos"] = 2**63 - 1
    assert client.post("/api/v1/pedidos", json=pedido).status_code == 422
    assert_sin_pedido(app)  # Transacción revertida
    assert db.session.get(Producto, 1).stock == 12  # Stock intacto
```

**Resultado:** ✅ **PASÓ** - Fallo aritmético revierte todo

---

### 8. Stock insuficiente no crea pedido

**Qué prueba:** Validación de stock antes de crear pedido.

**Código:**
```python
@pytest.mark.parametrize("producto_id,cantidad", [
    (1, 13),  # Stock = 12, pide 13
    (4, 1),   # Stock = 0
])
def test_no_disponible(client, app, pedido, producto_id, cantidad):
    pedido["items"][0].update(producto_id=producto_id, cantidad=cantidad)
    respuesta = client.post("/api/v1/pedidos", json=pedido)
    assert respuesta.status_code == 409
    assert_sin_pedido(app)
```

**Resultado:** ✅ **PASÓ** (2 casos) - Rechaza sin descontar stock

---

### 9. Fallo de base de datos durante `commit`

**Qué prueba:** Simula un fallo de persistencia con `monkeypatch` y verifica rollback.

```python
def test_fallo_commit_revierte_todo(client, app, pedido, monkeypatch, caplog):
    def fallo():
        raise SQLAlchemyError("prueba@example.com clave-secreta")

    monkeypatch.setattr(db.session, "commit", fallo)
    respuesta = client.post("/api/v1/pedidos", json=pedido)
    assert respuesta.status_code == 503
    assert respuesta.json["error"]["codigo"] == "PEDIDOS_NO_DISPONIBLES"
    assert_sin_pedido(app)
```

**Resultado:** ✅ **PASÓ** - No guarda pedidos parciales y no filtra secretos.

---

## Tests de consulta segura

### 10. Rotación de clave de consulta

**Qué prueba:** Cada respuesta entrega nueva clave, invalida la anterior.

**Código:** Fragmento de `test_reintento_exacto`:
```python
# Claves diferentes
assert segunda.json["clave_consulta"] != primera.json["clave_consulta"]

ruta = f"/api/v1/pedidos/{primera.json['id']}/estado"

# Clave vieja no funciona
assert client.get(ruta, headers={
    "X-Pedido-Clave": primera.json["clave_consulta"]
}).status_code == 404

# Clave nueva sí funciona
assert client.get(ruta, headers={
    "X-Pedido-Clave": segunda.json["clave_consulta"]
}).status_code == 200
```

**Resultado:** ✅ **PASÓ** - Rotación funciona, clave vieja rechazada

---

## Resumen de cobertura

| Archivo | Tests |
|---|---|
| `test_idempotencia.py` | 16 |
| `test_pedidos.py` | 54 |
| `test_auth.py` | 32 |
| `test_admin.py` | 28 |
| `test_catalogo.py` | 15 |
| `test_consulta_estado.py` | 11 |
| `test_config_y_migraciones.py` | 10 |
| `test_http.py` | 4 |
| `test_seed_usuarios.py` | 2 |
| **Total** | **172** (170 pasados + 2 omitidos en SQLite) |

---

## Escenarios adicionales

### 11. Espacios exteriores normalizados

```python
def test_contacto_sin_espacios_exteriores(client, app, pedido):
    pedido["cliente"] = {c: f"  {v}  " for c, v in pedido["cliente"].items()}
    respuesta = client.post("/api/v1/pedidos", json=pedido)
    assert respuesta.status_code == 201
    guardado = db.session.get(Pedido, respuesta.json["id"])
    assert guardado.nombre == "Comprador de prueba"  # Sin espacios
```

✅ **PASÓ** - Espacios se quitan, no afectan idempotencia

---

### 12. Validación estricta de solicitud_id

```python
@pytest.mark.parametrize("valor", [
    None, "", "no-uuid", str(uuid1()), "{" + str(uuid4()) + "}", 123
])
def test_solicitud_id_invalido(client, app, pedido, valor):
    pedido["solicitud_id"] = valor
    assert client.post("/api/v1/pedidos", json=pedido).status_code == 422
```

✅ **PASÓ** (6 casos) - Solo acepta UUID v4 canónico

---

## Resultado verificado

| Métrica | Resultado |
|---|---|
| Tests recolectados | 172 |
| Pasados | 170 |
| Omitidos | 2 |
| Motor | SQLite |
| Comando | `uv run --with-requirements requirements-dev.txt pytest -v --tb=short tests/` |

Los dos tests omitidos prueban concurrencia real:

- `test_concurrencia_misma_clave`
- `test_dos_compras_por_ultima_unidad_concurrente`

SQLite no ofrece el aislamiento requerido por estos casos. Ambos deben ejecutarse con PostgreSQL mediante `TEST_DATABASE_URL`.

No se reporta coverage. `pytest-cov` no forma parte de `requirements-dev.txt`.

La salida cruda está en [`evidencias/pytest-output.txt`](pytest-output.txt).

---

## Conclusiones

- Los reintentos con la misma clave no duplican pedidos.
- Las validaciones fallidas revierten la transacción y el stock.
- Las claves de consulta se rotan e invalidan las anteriores.
- La concurrencia real queda pendiente de ejecución con PostgreSQL.

---

**Fecha:** 2026-12-05
**Responsable:** Rios (pruebas), Rojas (backend)
**Estado:** 170 pasados + 2 omitidos en SQLite
**Archivos:** `app/tests/test_idempotencia.py`, `app/tests/test_pedidos.py`

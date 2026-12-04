import pytest
from sqlalchemy.exc import SQLAlchemyError

from extensions import db
from models import Producto


@pytest.fixture
def nuevo_producto():
    return {"nombre": "Producto de prueba", "descripcion": "Descripción de prueba.",
            "precio_centavos": 100000, "moneda": "COP", "imagen_url": "/assets/productos/prueba.svg", "stock": 3}


@pytest.mark.parametrize("ruta", ["productos", "pedidos", "pedidos/1"])
def test_sin_sesion_no_hay_acceso(client, ruta):
    respuesta = client.get("/api/v1/admin/" + ruta)
    assert respuesta.status_code == 401
    assert respuesta.json["error"]["codigo"] == "AUTENTICACION_REQUERIDA"


def test_admin_crea_y_edita_producto(client, autenticar, nuevo_producto, catalogo):
    headers = autenticar(client)
    respuesta = client.post("/api/v1/admin/productos", json=nuevo_producto, headers=headers)
    assert respuesta.status_code == 201
    producto = respuesta.json
    assert producto["id"] > 5
    assert producto["version"] == 1 and producto["activo"] is True
    respuesta = client.patch(f"/api/v1/admin/productos/{producto['id']}", json={
        "version": 1, "stock": 5, "precio_centavos": 200000,
    }, headers=headers)
    assert respuesta.status_code == 200
    assert respuesta.json["version"] == 2
    publico = client.get("/api/v1/productos").json["items"][-1]
    assert publico["stock"] == 5 and publico["precio_centavos"] == 200000
    assert "version" not in publico and "activo" not in publico


def test_desactivar_no_borra_historico(client, autenticar, pedido):
    compra = client.post("/api/v1/pedidos", json=pedido).json
    headers = autenticar(client)
    respuesta = client.patch("/api/v1/admin/productos/1", json={"version": 2, "activo": False}, headers=headers)
    assert respuesta.status_code == 200
    assert 1 not in [producto["id"] for producto in client.get("/api/v1/productos").json["items"]]
    guardado = client.get(f"/api/v1/admin/pedidos/{compra['id']}").json
    assert guardado["items"] == compra["items"]
    assert client.get("/api/v1/admin/productos").json["total"] == 5


def test_bodega_no_modifica_productos(client, autenticar, nuevo_producto, catalogo):
    headers = autenticar(client, "bodega.prueba")
    assert client.get("/api/v1/admin/productos").status_code == 403
    assert client.post("/api/v1/admin/productos", json=nuevo_producto, headers=headers).status_code == 403
    assert client.patch("/api/v1/admin/productos/1", json={"stock": 0, "version": 1}, headers=headers).status_code == 403


def test_mutacion_requiere_csrf(client, autenticar, nuevo_producto):
    autenticar(client)
    respuesta = client.post("/api/v1/admin/productos", json=nuevo_producto)
    assert respuesta.status_code == 403


def test_edicion_vieja_no_pisa_una_compra(client, app, autenticar, pedido):
    headers = autenticar(client)
    assert client.get("/api/v1/admin/productos").json["items"][0]["version"] == 1
    assert client.post("/api/v1/pedidos", json=pedido).status_code == 201
    respuesta = client.patch("/api/v1/admin/productos/1", json={"version": 1, "stock": 5}, headers=headers)
    assert respuesta.status_code == 409
    assert respuesta.json["error"]["codigo"] == "PRODUCTO_MODIFICADO"
    with app.app_context():
        assert db.session.get(Producto, 1).stock == 10


def test_pedidos_bodega_y_cambio_de_estado(client, autenticar, pedido):
    compra = client.post("/api/v1/pedidos", json=pedido).json
    headers = autenticar(client, "bodega.prueba")
    listado = client.get("/api/v1/admin/pedidos?estado=confirmado").json
    assert listado["total"] == 1
    assert listado["items"][0]["cliente"] == pedido["cliente"]
    assert "clave_consulta" not in listado["items"][0]
    assert "clave_consulta_hash" not in listado["items"][0]
    assert "solicitud_id" not in listado["items"][0]
    assert "huella_solicitud" not in listado["items"][0]
    ruta = f"/api/v1/admin/pedidos/{compra['id']}/estado"
    respuesta = client.patch(ruta, json={"estado": "listo_para_recoger"}, headers=headers)
    assert respuesta.status_code == 200
    assert respuesta.json["estado"] == "listo_para_recoger"
    assert client.get("/api/v1/admin/pedidos?estado=confirmado").json["total"] == 0
    assert client.get("/api/v1/admin/pedidos?estado=listo_para_recoger").json["total"] == 1
    assert client.patch(ruta, json={"estado": "listo_para_recoger"}, headers=headers).status_code == 409
    estado = client.get(f"/api/v1/pedidos/{compra['id']}/estado", headers={"X-Pedido-Clave": compra["clave_consulta"]})
    assert estado.json == {"id": compra["id"], "estado": "listo_para_recoger"}


@pytest.mark.parametrize("estado", ["confirmado", "cancelado", None, {}])
def test_transicion_invalida(client, autenticar, pedido, estado):
    compra = client.post("/api/v1/pedidos", json=pedido).json
    headers = autenticar(client)
    respuesta = client.patch(f"/api/v1/admin/pedidos/{compra['id']}/estado", json={"estado": estado}, headers=headers)
    assert respuesta.status_code == 409


def test_recursos_inexistentes(client, autenticar):
    headers = autenticar(client)
    assert client.get("/api/v1/admin/pedidos/999").status_code == 404
    assert client.patch("/api/v1/admin/pedidos/999/estado", json={"estado": "listo_para_recoger"}, headers=headers).status_code == 404
    assert client.patch("/api/v1/admin/productos/999", json={"version": 1, "stock": 0}, headers=headers).status_code == 404


def test_paginacion(client, autenticar, catalogo):
    autenticar(client)
    respuesta = client.get("/api/v1/admin/productos?pagina=2&limite=2").json
    assert (respuesta["total"], respuesta["pagina"], respuesta["limite"]) == (5, 2, 2)
    assert [producto["id"] for producto in respuesta["items"]] == [3, 4]


@pytest.mark.parametrize("consulta", ["pagina=0", "limite=101", "limite=-1", "pagina=texto", "pagina=" + "9" * 5000])
def test_paginacion_invalida(client, autenticar, consulta):
    autenticar(client)
    assert client.get("/api/v1/admin/productos?" + consulta).status_code == 422


@pytest.mark.parametrize("campo,valor", [
    ("nombre", ""), ("nombre", "x" * 121), ("nombre", "\ud800"),
    ("descripcion", "x" * 2001), ("stock", -1), ("stock", True), ("stock", 2**31),
    ("precio_centavos", 1.5), ("precio_centavos", -1), ("precio_centavos", 2**63),
    ("moneda", "USD"), ("activo", "true"),
    ("imagen_url", "javascript:alert(1)"), ("imagen_url", "http://ajeno.example/a.svg"),
    ("imagen_url", "/assets/productos/../privado"), ("imagen_url", "/assets/productos/%2e%2e/privado"),
    ("imagen_url", "https://usuario:clave@ajeno.example/a.svg"), ("imagen_url", "https://ejemplo.com:invalido/a.svg"),
])
def test_validacion_producto(client, autenticar, nuevo_producto, campo, valor):
    headers = autenticar(client)
    nuevo_producto[campo] = valor
    assert client.post("/api/v1/admin/productos", json=nuevo_producto, headers=headers).status_code == 422


def test_error_commit_no_cambia_stock(client, app, autenticar, catalogo, monkeypatch):
    headers = autenticar(client)

    def fallo():
        raise SQLAlchemyError("consulta-privada")

    monkeypatch.setattr(db.session, "commit", fallo)
    respuesta = client.patch("/api/v1/admin/productos/1", json={"version": 1, "stock": 0}, headers=headers)
    assert respuesta.status_code == 503
    assert "consulta-privada" not in respuesta.text
    with app.app_context():
        assert db.session.get(Producto, 1).stock == 12
        assert db.session.get(Producto, 1).version == 1


def test_api_admin_rechaza_tipo_y_json_roto(client, autenticar):
    headers = autenticar(client)
    assert client.post("/api/v1/admin/productos", data="{}", headers=headers).status_code == 415
    assert client.post("/api/v1/admin/productos", data="{", content_type="application/json", headers=headers).status_code == 400


def test_ids_fuera_de_rango(client, autenticar):
    headers = autenticar(client)
    assert client.get(f"/api/v1/admin/pedidos/{2**100}").status_code == 404
    assert client.patch(f"/api/v1/admin/productos/{2**100}", json={"version": 1, "stock": 0}, headers=headers).status_code == 404


@pytest.mark.parametrize("metodo,ruta", [
    ("post", "/api/v1/admin/productos"),
    ("patch", "/api/v1/admin/productos/1"),
    ("patch", "/api/v1/admin/pedidos/1/estado"),
])
def test_mutaciones_anonimas(client, metodo, ruta):
    assert getattr(client, metodo)(ruta, json={}).status_code == 401


def test_no_acepta_campos_internos(client, autenticar, nuevo_producto):
    headers = autenticar(client)
    nuevo_producto["id"] = 999
    assert client.post("/api/v1/admin/productos", json=nuevo_producto, headers=headers).status_code == 422

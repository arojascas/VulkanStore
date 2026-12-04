import hashlib

import pytest

from extensions import db
from models import Pedido, Producto


def test_clave_consulta_no_se_guarda_en_claro(client, app, pedido):
    compra = client.post("/api/v1/pedidos", json=pedido).json
    with app.app_context():
        guardado = db.session.get(Pedido, compra["id"])
        assert guardado.clave_consulta_hash == hashlib.sha256(compra["clave_consulta"].encode()).hexdigest()
        assert guardado.clave_consulta_hash != compra["clave_consulta"]
    respuesta = client.get(f"/api/v1/pedidos/{compra['id']}/estado", headers={"X-Pedido-Clave": compra["clave_consulta"]})
    assert respuesta.status_code == 200
    assert respuesta.json == {"id": compra["id"], "estado": "confirmado"}
    assert respuesta.headers["Cache-Control"] == "no-store"
    assert respuesta.headers["Referrer-Policy"] == "no-referrer"


@pytest.mark.parametrize("clave", [None, "incorrecta", "a" * 43])
def test_id_no_es_suficiente(client, pedido, clave):
    compra = client.post("/api/v1/pedidos", json=pedido).json
    headers = {"X-Pedido-Clave": clave} if clave else {}
    respuesta = client.get(f"/api/v1/pedidos/{compra['id']}/estado", headers=headers)
    no_existe = client.get("/api/v1/pedidos/999/estado", headers=headers)
    assert respuesta.status_code == no_existe.status_code == 404
    assert respuesta.json == no_existe.json


def test_clave_no_da_acceso_a_otro_pedido(client, pedido, nueva_solicitud):
    primero = client.post("/api/v1/pedidos", json=pedido).json
    segundo = client.post("/api/v1/pedidos", json=nueva_solicitud(pedido)).json
    assert primero["clave_consulta"] != segundo["clave_consulta"]
    respuesta = client.get(f"/api/v1/pedidos/{segundo['id']}/estado", headers={"X-Pedido-Clave": primero["clave_consulta"]})
    assert respuesta.status_code == 404


def test_clave_en_query_no_se_admite(client, pedido):
    compra = client.post("/api/v1/pedidos", json=pedido).json
    assert client.get(f"/api/v1/pedidos/{compra['id']}/estado?clave={compra['clave_consulta']}").status_code == 404


def test_migracion_con_datos_previos(client, app, pedido):
    compra = client.post("/api/v1/pedidos", json=pedido).json
    runner = app.test_cli_runner()
    resultado = runner.invoke(args=["db", "downgrade", "e93220ac9fe3"])
    assert resultado.exit_code == 0, resultado.output
    resultado = runner.invoke(args=["db", "upgrade"])
    assert resultado.exit_code == 0, resultado.output
    with app.app_context():
        guardado = db.session.get(Pedido, compra["id"])
        assert guardado.total_centavos == compra["total_centavos"]
        assert len(guardado.detalles) == 1
        assert guardado.clave_consulta_hash is None
        assert guardado.solicitud_id is None
        assert guardado.huella_solicitud is None
        producto = db.session.get(Producto, 1)
        assert producto.stock == 10 and producto.version == 1
    assert client.get(f"/api/v1/pedidos/{compra['id']}/estado", headers={"X-Pedido-Clave": compra["clave_consulta"]}).status_code == 404


def test_id_fuera_de_rango(client):
    assert client.get(f"/api/v1/pedidos/{2**100}/estado", headers={"X-Pedido-Clave": "a" * 43}).status_code == 404

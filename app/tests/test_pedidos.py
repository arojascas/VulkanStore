import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from sqlalchemy.exc import SQLAlchemyError

from extensions import db
from models import DetallePedido, Pedido, Producto


def assert_sin_pedido(app):
    with app.app_context():
        assert db.session.scalar(db.select(db.func.count()).select_from(Pedido)) == 0
        assert db.session.scalar(db.select(db.func.count()).select_from(DetallePedido)) == 0
        assert db.session.get(Producto, 1).stock == 12


def test_crear_pedido(client, app, pedido):
    pedido["items"].insert(0, {"producto_id": 5, "cantidad": 3, "precio_centavos": 500000})
    respuesta = client.post("/api/v1/pedidos", json=pedido)
    assert respuesta.status_code == 201
    assert len(respuesta.json["clave_consulta"]) == 43
    assert {campo: valor for campo, valor in respuesta.json.items() if campo != "clave_consulta"} == {
        "id": 1, "estado": "confirmado", "moneda": "COP", "total_centavos": 8500000,
        "items": [
            {"producto_id": 1, "nombre": "Polo Facultad", "cantidad": 2,
             "precio_unitario_centavos": 3500000, "subtotal_centavos": 7000000},
            {"producto_id": 5, "nombre": "Pack de Stickers", "cantidad": 3,
             "precio_unitario_centavos": 500000, "subtotal_centavos": 1500000},
        ],
    }
    assert "cliente" not in respuesta.json
    assert "solicitud_id" not in respuesta.json
    with app.app_context():
        guardado = db.session.get(Pedido, respuesta.json["id"])
        assert (guardado.nombre, guardado.correo, guardado.telefono) == tuple(pedido["cliente"].values())
        assert guardado.solicitud_id == pedido["solicitud_id"]
        assert len(guardado.huella_solicitud) == 64
        assert db.session.get(Producto, 1).stock == 10
        assert db.session.get(Producto, 5).stock == 37
        assert len(guardado.detalles) == 2


def test_precio_cambiado(client, app, pedido):
    pedido["items"][0]["precio_centavos"] = 1
    respuesta = client.post("/api/v1/pedidos", json=pedido)
    assert respuesta.status_code == 409
    assert respuesta.json["error"]["codigo"] == "PRECIO_CAMBIADO"
    assert respuesta.json["error"]["precio_centavos"] == 3500000
    assert_sin_pedido(app)


def test_total_fuera_de_rango_revierte_stock(client, app, pedido):
    with app.app_context():
        db.session.get(Producto, 1).precio_centavos = 2**63 - 1
        db.session.commit()
    pedido["items"][0]["precio_centavos"] = 2**63 - 1
    assert client.post("/api/v1/pedidos", json=pedido).status_code == 422
    assert_sin_pedido(app)


def test_contacto_sin_espacios_exteriores(client, app, pedido):
    pedido["cliente"] = {campo: f"  {valor}  " for campo, valor in pedido["cliente"].items()}
    respuesta = client.post("/api/v1/pedidos", json=pedido)
    assert respuesta.status_code == 201
    with app.app_context():
        guardado = db.session.get(Pedido, respuesta.json["id"])
        assert guardado.nombre == "Comprador de prueba"
        assert guardado.correo == "prueba@example.com"
        assert guardado.telefono == "+57 3001234567"


@pytest.mark.parametrize("producto_id,cantidad,codigo,status", [
    (1, 13, "STOCK_INSUFICIENTE", 409),
    (4, 1, "STOCK_INSUFICIENTE", 409),
    (999, 1, "PRODUCTO_NO_DISPONIBLE", 404),
])
def test_no_disponible(client, app, pedido, producto_id, cantidad, codigo, status):
    pedido["items"][0].update(producto_id=producto_id, cantidad=cantidad)
    if producto_id == 4:
        pedido["items"][0]["precio_centavos"] = 2600000
    respuesta = client.post("/api/v1/pedidos", json=pedido)
    assert respuesta.status_code == status
    assert respuesta.json["error"]["codigo"] == codigo
    assert_sin_pedido(app)


def test_producto_inactivo(client, app, pedido):
    with app.app_context():
        db.session.get(Producto, 1).activo = False
        db.session.commit()
    respuesta = client.post("/api/v1/pedidos", json=pedido)
    assert respuesta.status_code == 404
    assert_sin_pedido(app)


@pytest.mark.parametrize("segundo", [
    {"producto_id": 4, "cantidad": 1, "precio_centavos": 2600000},
    {"producto_id": 5, "cantidad": 1, "precio_centavos": 1},
    {"producto_id": 999, "cantidad": 1, "precio_centavos": 100},
])
def test_rollback_si_falla_otro_producto(client, app, pedido, segundo):
    pedido["items"].append(segundo)
    assert client.post("/api/v1/pedidos", json=pedido).status_code in (404, 409)
    assert_sin_pedido(app)


def test_fallo_commit_revierte_todo(client, app, pedido, monkeypatch, caplog):
    def fallo():
        raise SQLAlchemyError("prueba@example.com clave-secreta")

    monkeypatch.setattr(db.session, "commit", fallo)
    respuesta = client.post("/api/v1/pedidos", json=pedido)
    assert respuesta.status_code == 503
    assert respuesta.json["error"]["codigo"] == "PEDIDOS_NO_DISPONIBLES"
    assert "clave-secreta" not in respuesta.text + caplog.text
    assert "prueba@example.com" not in respuesta.text + caplog.text
    assert_sin_pedido(app)


def test_guarda_precios_y_nombres_historicos(client, app, pedido):
    respuesta = client.post("/api/v1/pedidos", json=pedido)
    with app.app_context():
        producto = db.session.get(Producto, 1)
        producto.nombre = "Nombre nuevo"
        producto.precio_centavos = 999
        db.session.commit()
        esperado = {campo: valor for campo, valor in respuesta.json.items() if campo != "clave_consulta"}
        assert db.session.get(Pedido, respuesta.json["id"]).to_dict() == esperado


def test_dos_compras_por_ultima_unidad_secuencial(client, app, pedido, nueva_solicitud):
    with app.app_context():
        db.session.get(Producto, 1).stock = 1
        db.session.commit()
    pedido["items"][0]["cantidad"] = 1
    assert client.post("/api/v1/pedidos", json=pedido).status_code == 201
    respuesta = client.post("/api/v1/pedidos", json=nueva_solicitud(pedido))
    assert respuesta.status_code == 409
    assert respuesta.json["error"]["codigo"] == "STOCK_INSUFICIENTE"
    with app.app_context():
        assert db.session.get(Producto, 1).stock == 0
        assert db.session.scalar(db.select(db.func.count()).select_from(Pedido)) == 1


def test_dos_compras_por_ultima_unidad_concurrente(app, pedido, nueva_solicitud):
    if not app.config["SQLALCHEMY_DATABASE_URI"].startswith("postgresql"):
        pytest.skip("La concurrencia real se prueba en PostgreSQL.")
    with app.app_context():
        db.session.get(Producto, 1).stock = 1
        db.session.commit()
    pedido["items"][0]["cantidad"] = 1
    barrera = Barrier(2)

    def comprar(_):
        datos = nueva_solicitud(pedido)
        barrera.wait(timeout=10)
        with app.test_client() as cliente:
            return cliente.post("/api/v1/pedidos", json=datos)

    with ThreadPoolExecutor(max_workers=2) as executor:
        respuestas = list(executor.map(comprar, range(2)))
    assert sorted(respuesta.status_code for respuesta in respuestas) == [201, 409]
    with app.app_context():
        assert db.session.get(Producto, 1).stock == 0
        assert db.session.scalar(db.select(db.func.count()).select_from(Pedido)) == 1


@pytest.mark.parametrize("campo,valor", [
    ("cantidad", 0), ("cantidad", -1), ("cantidad", True), ("cantidad", 1.5),
    ("cantidad", "2"), ("cantidad", 2**31), ("cantidad", None),
    ("producto_id", False), ("producto_id", 0),
    ("precio_centavos", -1), ("precio_centavos", 1.5),
    ("precio_centavos", True), ("precio_centavos", 2**63),
])
def test_items_invalidos(client, app, pedido, campo, valor):
    pedido["items"][0][campo] = valor
    assert client.post("/api/v1/pedidos", json=pedido).status_code == 422
    assert_sin_pedido(app)


@pytest.mark.parametrize("campo,valor", [
    ("nombre", " "), ("nombre", "x" * 121), ("nombre", 123),
    ("nombre", "Nombre\x00inválido"),
    ("correo", "sin-arroba"), ("correo", "con espacios@example.com"),
    ("telefono", "123"), ("telefono", "abcdefghijk"), ("telefono", None),
])
def test_contacto_invalido(client, app, pedido, campo, valor):
    pedido["cliente"][campo] = valor
    assert client.post("/api/v1/pedidos", json=pedido).status_code == 422
    assert_sin_pedido(app)


@pytest.mark.parametrize("datos", [
    None, [], {}, {"cliente": {}, "items": []},
    {"cliente": "comprador", "items": [1]},
])
def test_estructura_invalida(client, datos):
    respuesta = client.post("/api/v1/pedidos", data=json.dumps(datos), content_type="application/json")
    assert respuesta.status_code == 422


@pytest.mark.parametrize("items", [[], [None], [{}], [1], "producto"])
def test_lista_invalida(client, app, pedido, items):
    pedido["items"] = items
    assert client.post("/api/v1/pedidos", json=pedido).status_code == 422
    assert_sin_pedido(app)


def test_rechaza_productos_repetidos(client, app, pedido):
    pedido["items"] *= 2
    assert client.post("/api/v1/pedidos", json=pedido).status_code == 422
    assert_sin_pedido(app)


def test_rechaza_total_del_navegador(client, app, pedido):
    pedido["total_centavos"] = 1
    assert client.post("/api/v1/pedidos", json=pedido).status_code == 422
    assert_sin_pedido(app)


def test_limite_items(client, app, pedido):
    pedido["items"] *= 101
    assert client.post("/api/v1/pedidos", json=pedido).status_code == 422
    assert_sin_pedido(app)


def test_json_invalido(client):
    respuesta = client.post("/api/v1/pedidos", data="{", content_type="application/json")
    assert respuesta.status_code == 400


def test_tipo_contenido(client):
    assert client.post("/api/v1/pedidos", data="{}").status_code == 415


def test_limite_cuerpo(client):
    respuesta = client.post("/api/v1/pedidos", data=" " * 65537, content_type="application/json")
    assert respuesta.status_code == 413
    assert respuesta.json["error"]["codigo"] == "SOLICITUD_DEMASIADO_GRANDE"


def test_preflight_checkout(client):
    respuesta = client.options("/api/v1/pedidos", headers={
        "Origin": "http://localhost:8080",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "Content-Type",
    })
    assert respuesta.status_code == 200
    assert respuesta.headers["Access-Control-Allow-Origin"] == "http://localhost:8080"
    assert "POST" in respuesta.headers["Access-Control-Allow-Methods"]
    assert respuesta.headers["Access-Control-Allow-Headers"] == "Content-Type"

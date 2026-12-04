import copy
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid1, uuid4

import pytest
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import Pedido, Producto


def contar_pedidos(app):
    with app.app_context():
        return db.session.scalar(db.select(db.func.count()).select_from(Pedido))


def test_reintento_exacto(client, app, pedido):
    primera = client.post("/api/v1/pedidos", json=pedido)
    assert primera.status_code == 201
    segunda = client.post("/api/v1/pedidos", json=pedido)
    assert segunda.status_code == 200
    assert segunda.json["id"] == primera.json["id"]
    assert segunda.json["total_centavos"] == primera.json["total_centavos"]
    assert segunda.json["items"] == primera.json["items"]
    assert segunda.json["clave_consulta"] != primera.json["clave_consulta"]
    assert contar_pedidos(app) == 1
    with app.app_context():
        assert db.session.get(Producto, 1).stock == 10
    ruta = f"/api/v1/pedidos/{primera.json['id']}/estado"
    assert client.get(ruta, headers={"X-Pedido-Clave": primera.json["clave_consulta"]}).status_code == 404
    assert client.get(ruta, headers={"X-Pedido-Clave": segunda.json["clave_consulta"]}).status_code == 200


def test_misma_clave_con_contenido_distinto(client, app, pedido):
    assert client.post("/api/v1/pedidos", json=pedido).status_code == 201
    otro = copy.deepcopy(pedido)
    otro["items"][0]["cantidad"] = 1
    respuesta = client.post("/api/v1/pedidos", json=otro)
    assert respuesta.status_code == 409
    assert respuesta.json["error"]["codigo"] == "SOLICITUD_REUTILIZADA"
    assert contar_pedidos(app) == 1
    with app.app_context():
        assert db.session.get(Producto, 1).stock == 10


def test_misma_clave_con_otro_cliente(client, app, pedido):
    assert client.post("/api/v1/pedidos", json=pedido).status_code == 201
    otro = copy.deepcopy(pedido)
    otro["cliente"]["nombre"] = "Otro comprador"
    respuesta = client.post("/api/v1/pedidos", json=otro)
    assert respuesta.status_code == 409
    assert respuesta.json["error"]["codigo"] == "SOLICITUD_REUTILIZADA"
    assert contar_pedidos(app) == 1


def test_espacios_exteriores_no_cambian_la_huella(client, pedido):
    assert client.post("/api/v1/pedidos", json=pedido).status_code == 201
    copia = copy.deepcopy(pedido)
    copia["cliente"] = {campo: f"  {valor}  " for campo, valor in copia["cliente"].items()}
    assert client.post("/api/v1/pedidos", json=copia).status_code == 200


@pytest.mark.parametrize("valor", [
    None,
    "",
    "no-es-un-uuid",
    str(uuid1()),
    "{" + str(uuid4()) + "}",
    "urn:uuid:" + str(uuid4()),
    " " + str(uuid4()),
    123,
])
def test_solicitud_id_invalido(client, app, pedido, valor):
    pedido["solicitud_id"] = valor
    respuesta = client.post("/api/v1/pedidos", json=pedido)
    assert respuesta.status_code == 422
    assert contar_pedidos(app) == 0


def test_solicitud_id_mayusculas_se_normaliza(client, app, pedido):
    pedido["solicitud_id"] = pedido["solicitud_id"].upper()
    respuesta = client.post("/api/v1/pedidos", json=pedido)
    assert respuesta.status_code == 201
    assert "solicitud_id" not in respuesta.json
    with app.app_context():
        guardado = db.session.scalar(db.select(Pedido))
        assert guardado.solicitud_id == pedido["solicitud_id"].lower()
        assert len(guardado.huella_solicitud) == 64


def test_fallo_no_consume_la_clave(client, app, pedido):
    malo = copy.deepcopy(pedido)
    malo["items"][0]["cantidad"] = 13
    assert client.post("/api/v1/pedidos", json=malo).status_code == 409
    assert contar_pedidos(app) == 0
    assert client.post("/api/v1/pedidos", json=pedido).status_code == 201
    assert contar_pedidos(app) == 1


def test_unicidad_en_base_de_datos(app):
    datos = dict(
        nombre="A", correo="a@example.com", telefono="3001234567",
        total_centavos=0, solicitud_id=str(uuid4()), huella_solicitud="a" * 64,
    )
    with app.app_context():
        db.session.add(Pedido(**datos))
        db.session.commit()
        db.session.add(Pedido(**{**datos, "huella_solicitud": "b" * 64}))
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_concurrencia_misma_clave(app, pedido):
    if not app.config["SQLALCHEMY_DATABASE_URI"].startswith("postgresql"):
        pytest.skip("La concurrencia real se prueba en PostgreSQL.")
    barrera = Barrier(2)

    def comprar(_):
        barrera.wait(timeout=10)
        with app.test_client() as cliente:
            return cliente.post("/api/v1/pedidos", json=pedido)

    with ThreadPoolExecutor(max_workers=2) as executor:
        respuestas = list(executor.map(comprar, range(2)))
    assert sorted(respuesta.status_code for respuesta in respuestas) == [200, 201]
    assert len({respuesta.json["id"] for respuesta in respuestas}) == 1
    assert contar_pedidos(app) == 1
    with app.app_context():
        assert db.session.get(Producto, 1).stock == 10

from pathlib import Path

import pytest
from sqlalchemy.exc import SQLAlchemyError

from extensions import db
from models import Producto


def test_health(client):
    respuesta = client.get("/health")
    assert respuesta.status_code == 200
    assert respuesta.json == {"status": "ok", "service": "vulkanstore-backend"}


def test_catalogo_coincide_con_contrato(client, catalogo):
    respuesta = client.get("/api/v1/productos")
    assert respuesta.status_code == 200
    assert respuesta.json == catalogo
    assert respuesta.json["items"][3]["disponible"] is False


def test_seed_empaquetado_coincide_con_ejemplo():
    raiz = Path(__file__).resolve().parents[2]
    assert (raiz / "app/src/productos.json").read_bytes() == (raiz / "docs/ejemplos/productos.json").read_bytes()


def test_catalogo_vacio(client):
    respuesta = client.get("/api/v1/productos")
    assert respuesta.status_code == 200
    assert respuesta.json == {"items": [], "total": 0}


def test_inactivos_y_orden(client, app, catalogo):
    with app.app_context():
        db.session.get(Producto, 2).activo = False
        db.session.commit()
    respuesta = client.get("/api/v1/productos").json
    assert [item["id"] for item in respuesta["items"]] == [1, 3, 4, 5]
    assert respuesta["total"] == 4


def test_solo_inactivos_es_catalogo_vacio(client, app, catalogo):
    with app.app_context():
        db.session.execute(db.update(Producto).values(activo=False))
        db.session.commit()
    assert client.get("/api/v1/productos").json == {"items": [], "total": 0}


def test_error_bd_no_expone_detalles(client, monkeypatch, caplog):
    def fallo(*args, **kwargs):
        raise SQLAlchemyError("clave-secreta consulta-interna")

    monkeypatch.setattr(db.session, "execute", fallo)
    respuesta = client.get("/api/v1/productos")
    assert respuesta.status_code == 503
    assert respuesta.json == {"error": {
        "codigo": "CATALOGO_NO_DISPONIBLE",
        "mensaje": "No se pudo cargar el catálogo. Intenta de nuevo.",
    }}
    assert "clave-secreta" not in respuesta.text + caplog.text


@pytest.mark.parametrize("origen,permitido", [
    ("http://localhost:8080", True),
    ("https://sitio-ajeno.example", False),
    ("http://localhost:8080.evil.example", False),
])
def test_cors(client, origen, permitido):
    respuesta = client.get("/api/v1/productos", headers={"Origin": origen})
    assert respuesta.headers.get("Access-Control-Allow-Origin") == (origen if permitido else None)


def test_seed_no_duplica_ni_sobrescribe(app, catalogo):
    with app.app_context():
        producto = db.session.get(Producto, 1)
        producto.stock = 3
        producto.nombre = "Nombre editado"
        producto.activo = False
        db.session.commit()
    resultado = app.test_cli_runner().invoke(args=["seed"])
    assert resultado.exit_code == 0
    assert "Productos agregados: 0" in resultado.output
    with app.app_context():
        assert db.session.scalar(db.select(db.func.count()).select_from(Producto)) == 5
        producto = db.session.get(Producto, 1)
        assert (producto.stock, producto.nombre, producto.activo) == (3, "Nombre editado", False)


def test_secuencia_despues_de_seed(app, catalogo):
    with app.app_context():
        producto = Producto(
            nombre="Producto de prueba", descripcion="", precio_centavos=100,
            imagen_url="/assets/prueba.svg", stock=1,
        )
        db.session.add(producto)
        db.session.commit()
        assert producto.id > 5

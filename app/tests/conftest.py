import copy
import json
import os
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.schema import CreateSchema, DropSchema
from werkzeug.security import generate_password_hash

from app import create_app
from extensions import db
from models import Usuario


@pytest.fixture
def app(tmp_path):
    url = os.getenv("TEST_DATABASE_URL", f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    opciones = {"hide_parameters": True}
    admin = None
    if url.startswith("postgresql"):
        esquema = f"vulkanstore_test_{uuid4().hex}"
        admin = create_engine(url)
        with admin.begin() as conexion:
            conexion.execute(CreateSchema(esquema))
        opciones["connect_args"] = {"options": f"-csearch_path={esquema}"}
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": url,
        "SQLALCHEMY_ENGINE_OPTIONS": opciones,
        "FRONTEND_ORIGIN": "http://localhost:8080",
        "SESSION_COOKIE_SECURE": False,
    })
    try:
        resultado = app.test_cli_runner().invoke(args=["db", "upgrade"])
        assert resultado.exit_code == 0, resultado.output
        yield app
    finally:
        with app.app_context():
            db.session.remove()
            db.engine.dispose()
        if admin is not None:
            with admin.begin() as conexion:
                conexion.execute(DropSchema(esquema, cascade=True))
            admin.dispose()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def catalogo(app):
    resultado = app.test_cli_runner().invoke(args=["seed"])
    assert resultado.exit_code == 0, resultado.output
    return json.loads(
        (Path(__file__).resolve().parents[2] / "docs/ejemplos/productos.json").read_text(encoding="utf-8")
    )


@pytest.fixture
def pedido(catalogo):
    return {
        "solicitud_id": str(uuid4()),
        "cliente": {"nombre": "Comprador de prueba", "correo": "prueba@example.com", "telefono": "+57 3001234567"},
        "items": [{"producto_id": 1, "cantidad": 2, "precio_centavos": 3500000}],
    }


@pytest.fixture
def nueva_solicitud():
    def crear(datos):
        copia = copy.deepcopy(datos)
        copia["solicitud_id"] = str(uuid4())
        return copia
    return crear


@pytest.fixture(scope="session")
def contrasena_hash():
    return generate_password_hash("credencial-solo-para-pruebas")


@pytest.fixture
def personal(app, contrasena_hash):
    with app.app_context():
        db.session.add_all([
            Usuario(usuario="admin.prueba", rol="administrador", contrasena_hash=contrasena_hash),
            Usuario(usuario="bodega.prueba", rol="bodega", contrasena_hash=contrasena_hash),
        ])
        db.session.commit()


@pytest.fixture
def autenticar(personal):
    def iniciar(cliente, usuario="admin.prueba"):
        csrf = cliente.get("/api/v1/auth/sesion").json["csrf_token"]
        respuesta = cliente.post("/api/v1/auth/login", json={
            "usuario": usuario, "contrasena": "credencial-solo-para-pruebas",
        }, headers={"X-CSRF-Token": csrf})
        assert respuesta.status_code == 200, respuesta.json
        return {"X-CSRF-Token": respuesta.json["csrf_token"]}
    return iniciar

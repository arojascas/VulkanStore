import pytest
from sqlalchemy.exc import IntegrityError

from app import create_app
from extensions import db
from models import DetallePedido, Producto


def test_rechaza_cors_abierto():
    with pytest.raises(ValueError, match="FRONTEND_ORIGIN"):
        create_app({"FRONTEND_ORIGIN": "*"})


def test_cookie_falla_cerrada(monkeypatch):
    monkeypatch.setenv("SESSION_COOKIE_SECURE", "valor-invalido")
    with pytest.raises(ValueError, match="SESSION_COOKIE_SECURE"):
        create_app()


def test_samesite_none_requiere_https():
    with pytest.raises(ValueError, match="SameSite=None"):
        create_app({"SESSION_COOKIE_SECURE": False, "SESSION_COOKIE_SAMESITE": "None"})


@pytest.mark.parametrize("prefijo", ["postgres://", "postgresql://", "postgresql+psycopg://"])
def test_url_postgresql(monkeypatch, prefijo):
    monkeypatch.setenv("DATABASE_URL", prefijo + "usuario:clave@localhost/bd")
    app = create_app({"FRONTEND_ORIGIN": "http://localhost:8080"})
    assert app.config["SQLALCHEMY_DATABASE_URI"] == "postgresql+psycopg://usuario:clave@localhost/bd"
    with app.app_context():
        db.engine.dispose()


@pytest.mark.parametrize("campo,valor", [("stock", -1), ("precio_centavos", -1), ("moneda", "USD")])
def test_restricciones_producto(app, catalogo, campo, valor):
    with app.app_context():
        setattr(db.session.get(Producto, 1), campo, valor)
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_claves_foraneas(app):
    with app.app_context():
        db.session.add(DetallePedido(
            pedido_id=999, producto_id=999, nombre="No existe",
            cantidad=1, precio_unitario_centavos=100,
        ))
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_migraciones_reversibles(app):
    runner = app.test_cli_runner()
    resultado = runner.invoke(args=["db", "downgrade", "base"])
    assert resultado.exit_code == 0, resultado.output
    with app.app_context():
        assert "productos" not in db.inspect(db.engine).get_table_names()
    resultado = runner.invoke(args=["db", "upgrade"])
    assert resultado.exit_code == 0, resultado.output
    resultado = runner.invoke(args=["db", "check"])
    assert resultado.exit_code == 0, resultado.output

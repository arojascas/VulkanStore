import json
from datetime import timedelta

import pytest
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.security import check_password_hash

from auth import ahora_utc, hash_token
from extensions import db
from models import Sesion, Usuario


def test_sesion_anonima_y_cookie(client, app):
    respuesta = client.get("/api/v1/auth/sesion")
    assert respuesta.status_code == 200
    assert respuesta.json["usuario"] is None
    assert len(respuesta.json["csrf_token"]) == 43
    cookie = respuesta.headers["Set-Cookie"]
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie and "Path=/api/v1" in cookie
    assert "Max-Age=28800" in cookie
    assert respuesta.headers["Cache-Control"] == "no-store"
    token = client.get_cookie("vulkanstore_session", path="/api/v1").value
    with app.app_context():
        assert db.session.get(Sesion, token) is None
        assert db.session.get(Sesion, hash_token(token)).usuario_id is None
    assert client.get("/api/v1/auth/sesion").json == respuesta.json


def test_cookie_secure_en_produccion(client, app):
    app.config.update(SESSION_COOKIE_SECURE=True, SESSION_COOKIE_SAMESITE="None")
    cookie = client.get("/api/v1/auth/sesion", base_url="https://localhost").headers["Set-Cookie"]
    assert "Secure" in cookie and "HttpOnly" in cookie and "SameSite=None" in cookie


def test_login_rota_cookie_y_csrf(client, app, autenticar):
    anonima = client.get("/api/v1/auth/sesion").json
    cookie_anterior = client.get_cookie("vulkanstore_session", path="/api/v1").value
    headers = autenticar(client)
    actual = client.get_cookie("vulkanstore_session", path="/api/v1").value
    assert cookie_anterior != actual
    assert headers["X-CSRF-Token"] != anonima["csrf_token"]
    datos = client.get("/api/v1/auth/sesion").json
    assert datos["usuario"]["rol"] == "administrador"
    assert set(datos["usuario"]) == {"id", "usuario", "rol"}
    with app.app_context():
        assert db.session.get(Sesion, hash_token(cookie_anterior)) is None
    assert client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": anonima["csrf_token"]}).status_code == 403


@pytest.mark.parametrize("csrf", [None, "incorrecto", "ñ" * 43])
def test_csrf_login(client, personal, csrf):
    client.get("/api/v1/auth/sesion")
    headers = {} if csrf is None else {"X-CSRF-Token": csrf}
    respuesta = client.post("/api/v1/auth/login", json={
        "usuario": "admin.prueba", "contrasena": "credencial-solo-para-pruebas",
    }, headers=headers)
    assert respuesta.status_code == 403
    assert respuesta.json["error"]["codigo"] == "CSRF_INVALIDO"


def test_rechaza_origen_ajeno(client, personal):
    csrf = client.get("/api/v1/auth/sesion").json["csrf_token"]
    respuesta = client.post("/api/v1/auth/login", json={
        "usuario": "admin.prueba", "contrasena": "credencial-solo-para-pruebas",
    }, headers={"X-CSRF-Token": csrf, "Origin": "https://ajeno.example"})
    assert respuesta.status_code == 403
    assert "Access-Control-Allow-Origin" not in respuesta.headers


def test_logout_revoca_cookie_copiada(client, app, autenticar):
    headers = autenticar(client)
    cookie = client.get_cookie("vulkanstore_session", path="/api/v1").value
    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 200
    client.set_cookie("vulkanstore_session", cookie, path="/api/v1")
    assert client.get("/api/v1/admin/productos").status_code == 401
    with app.app_context():
        assert db.session.get(Sesion, hash_token(cookie)) is None


def test_expiracion_no_se_extiende(client, app, autenticar):
    autenticar(client)
    cookie = client.get_cookie("vulkanstore_session", path="/api/v1").value
    with app.app_context():
        sesion = db.session.get(Sesion, hash_token(cookie))
        sesion.expira_en = ahora_utc() - timedelta(seconds=1)
        db.session.commit()
    assert client.get("/api/v1/admin/productos").status_code == 401
    assert client.get("/api/v1/auth/sesion").json["usuario"] is None
    with app.app_context():
        assert db.session.get(Sesion, hash_token(cookie)) is None


def test_usuario_desactivado_pierde_acceso(client, app, autenticar):
    autenticar(client)
    with app.app_context():
        usuario = db.session.scalar(db.select(Usuario).where(Usuario.usuario == "admin.prueba"))
        usuario.activo = False
        db.session.commit()
    assert client.get("/api/v1/admin/productos").status_code == 401
    assert client.get("/api/v1/auth/sesion").json["usuario"] is None


def test_rol_se_consulta_en_bd(client, app, autenticar):
    autenticar(client)
    with app.app_context():
        db.session.scalar(db.select(Usuario).where(Usuario.usuario == "admin.prueba")).rol = "bodega"
        db.session.commit()
    assert client.get("/api/v1/admin/productos").status_code == 403
    assert client.get("/api/v1/admin/pedidos").status_code == 200


def test_bloqueo_tras_cinco_fallos(client, app, personal):
    csrf = client.get("/api/v1/auth/sesion").json["csrf_token"]
    headers = {"X-CSRF-Token": csrf}
    for _ in range(5):
        respuesta = client.post("/api/v1/auth/login", json={
            "usuario": "admin.prueba", "contrasena": "incorrecta",
        }, headers=headers)
        assert respuesta.status_code == 401
    correcta = {"usuario": "admin.prueba", "contrasena": "credencial-solo-para-pruebas"}
    assert client.post("/api/v1/auth/login", json=correcta, headers=headers).status_code == 401
    with app.app_context():
        usuario = db.session.scalar(db.select(Usuario).where(Usuario.usuario == "admin.prueba"))
        assert usuario.fallos_login == 5
        usuario.bloqueado_hasta = ahora_utc() - timedelta(seconds=1)
        db.session.commit()
    assert client.post("/api/v1/auth/login", json=correcta, headers=headers).status_code == 200
    with app.app_context():
        usuario = db.session.scalar(db.select(Usuario).where(Usuario.usuario == "admin.prueba"))
        assert usuario.fallos_login == 0 and usuario.bloqueado_hasta is None


def test_login_no_revela_si_usuario_existe(client, personal):
    csrf = client.get("/api/v1/auth/sesion").json["csrf_token"]
    respuestas = [client.post("/api/v1/auth/login", json={
        "usuario": usuario, "contrasena": "incorrecta",
    }, headers={"X-CSRF-Token": csrf}) for usuario in ("admin.prueba", "no.existe")]
    assert [respuesta.status_code for respuesta in respuestas] == [401, 401]
    assert respuestas[0].json == respuestas[1].json


@pytest.mark.parametrize("datos", [{}, None, {"usuario": 1, "contrasena": "clave"},
                                       {"usuario": "admin.prueba", "contrasena": "\ud800"}])
def test_login_invalido(client, datos):
    csrf = client.get("/api/v1/auth/sesion").json["csrf_token"]
    respuesta = client.post("/api/v1/auth/login", data=json.dumps(datos),
                            content_type="application/json", headers={"X-CSRF-Token": csrf})
    assert respuesta.status_code == 422


def test_error_bd_no_filtra_credenciales(client, monkeypatch, caplog):
    def fallo(*args, **kwargs):
        raise SQLAlchemyError("clave-secreta")

    monkeypatch.setattr(db.session, "get", fallo)
    client.set_cookie("vulkanstore_session", "a" * 43, path="/api/v1")
    respuesta = client.get("/api/v1/auth/sesion")
    assert respuesta.status_code == 503
    assert "clave-secreta" not in respuesta.text + caplog.text


def test_crear_usuario_por_cli(app):
    resultado = app.test_cli_runner().invoke(args=["crear-usuario", "--usuario", "operador.prueba", "--rol", "bodega"],
                                            input="contrasena-solo-prueba\ncontrasena-solo-prueba\n")
    assert resultado.exit_code == 0, resultado.output
    assert "contrasena-solo-prueba" not in resultado.output
    with app.app_context():
        usuario = db.session.scalar(db.select(Usuario).where(Usuario.usuario == "operador.prueba"))
        assert usuario.rol == "bodega"
        assert usuario.contrasena_hash != "contrasena-solo-prueba"
        assert check_password_hash(usuario.contrasena_hash, "contrasena-solo-prueba")


def test_cli_no_sobrescribe_usuario(app, personal):
    resultado = app.test_cli_runner().invoke(args=["crear-usuario", "--usuario", "admin.prueba", "--rol", "bodega"],
                                            input="otra-clave-de-prueba\notra-clave-de-prueba\n")
    assert resultado.exit_code != 0
    with app.app_context():
        usuario = db.session.scalar(db.select(Usuario).where(Usuario.usuario == "admin.prueba"))
        assert usuario.rol == "administrador"
        assert check_password_hash(usuario.contrasena_hash, "credencial-solo-para-pruebas")


def test_cli_rechaza_clave_corta(app):
    resultado = app.test_cli_runner().invoke(args=["crear-usuario", "--usuario", "operador", "--rol", "bodega"],
                                            input="corta\ncorta\n")
    assert resultado.exit_code != 0


def test_cors_credenciales_y_preflight(client):
    respuesta = client.options("/api/v1/admin/productos/1", headers={
        "Origin": "http://localhost:8080", "Access-Control-Request-Method": "PATCH",
        "Access-Control-Request-Headers": "Content-Type,X-CSRF-Token",
    })
    assert respuesta.status_code == 200
    assert respuesta.headers["Access-Control-Allow-Credentials"] == "true"
    assert "PATCH" in respuesta.headers["Access-Control-Allow-Methods"]
    assert "X-CSRF-Token" in respuesta.headers["Access-Control-Allow-Headers"]

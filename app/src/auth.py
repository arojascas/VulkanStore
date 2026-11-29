import hashlib
import re
import secrets
from datetime import UTC, datetime, timedelta
from functools import wraps

import click
from flask import Blueprint, current_app, g, jsonify, request
from flask.cli import with_appcontext
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from werkzeug.security import check_password_hash, generate_password_hash

from api import ErrorAPI, objeto_json
from extensions import db
from models import Sesion, Usuario

auth = Blueprint("auth", __name__, url_prefix="/api/v1/auth")
HASH_FICTICIO = generate_password_hash(secrets.token_urlsafe(32))
DURACION_SESION = timedelta(hours=8)


def ahora_utc():
    return datetime.now(UTC).replace(tzinfo=None)


def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


def cargar_sesion():
    token = request.cookies.get(current_app.config["SESSION_COOKIE_NAME"], "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{43}", token):
        return None
    sesion = db.session.get(Sesion, hash_token(token))
    if sesion is not None and sesion.expira_en > ahora_utc():
        return sesion
    return None


def respuesta_sesion(usuario=None):
    if g.sesion is not None:
        db.session.delete(g.sesion)
    db.session.execute(db.delete(Sesion).where(Sesion.expira_en <= ahora_utc()))
    token = secrets.token_urlsafe(32)
    sesion = Sesion(
        token_hash=hash_token(token), usuario_id=usuario.id if usuario else None,
        csrf_token=secrets.token_urlsafe(32), expira_en=ahora_utc() + DURACION_SESION,
    )
    db.session.add(sesion)
    db.session.commit()
    respuesta = jsonify(
        usuario=usuario.to_dict() if usuario else None,
        csrf_token=sesion.csrf_token, expira_en=sesion.expira_en.isoformat() + "Z",
    )
    respuesta.set_cookie(
        current_app.config["SESSION_COOKIE_NAME"], token,
        max_age=int(DURACION_SESION.total_seconds()), httponly=True,
        secure=current_app.config["SESSION_COOKIE_SECURE"],
        samesite=current_app.config["SESSION_COOKIE_SAMESITE"], path="/api/v1",
    )
    return respuesta


@auth.before_app_request
def proteger_personal():
    if request.blueprint not in {"auth", "admin"} or request.method == "OPTIONS":
        return
    g.sesion = cargar_sesion()
    g.usuario = db.session.get(Usuario, g.sesion.usuario_id) if g.sesion and g.sesion.usuario_id else None
    if g.usuario is not None and not g.usuario.activo:
        g.usuario = None
    if request.blueprint == "admin" and g.usuario is None:
        raise ErrorAPI("AUTENTICACION_REQUERIDA", "Inicia sesión para continuar.", 401)
    if request.method in {"POST", "PATCH", "DELETE", "PUT"}:
        origen = request.headers.get("Origin")
        csrf = request.headers.get("X-CSRF-Token", "")
        if (
            (origen is not None and origen != current_app.config["FRONTEND_ORIGIN"])
            or g.sesion is None
            or not re.fullmatch(r"[A-Za-z0-9_-]{43}", csrf)
            or not secrets.compare_digest(csrf, g.sesion.csrf_token)
        ):
            raise ErrorAPI("CSRF_INVALIDO", "Actualiza la sesión y vuelve a intentarlo.", 403)


def roles_requeridos(*roles):
    def decorar(funcion):
        @wraps(funcion)
        def protegida(*args, **kwargs):
            if g.usuario.rol not in roles:
                raise ErrorAPI("PERMISO_DENEGADO", "No tienes permiso para esta operación.", 403)
            return funcion(*args, **kwargs)
        return protegida
    return decorar


@auth.get("/sesion")
def consultar_sesion():
    if g.sesion is None or (g.sesion.usuario_id is not None and g.usuario is None):
        return respuesta_sesion()
    return jsonify(
        usuario=g.usuario.to_dict() if g.usuario else None,
        csrf_token=g.sesion.csrf_token, expira_en=g.sesion.expira_en.isoformat() + "Z",
    )


@auth.post("/login")
def login():
    datos = objeto_json({"usuario", "contrasena"})
    nombre, contrasena = datos["usuario"], datos["contrasena"]
    if (
        not isinstance(nombre, str) or not re.fullmatch(r"[a-z0-9_.-]{3,80}", nombre)
        or not isinstance(contrasena, str) or not 1 <= len(contrasena) <= 128
        or any(0xD800 <= ord(c) <= 0xDFFF for c in contrasena)
    ):
        raise ErrorAPI("DATOS_INVALIDOS", "Usuario o contraseña con formato inválido.")
    usuario = db.session.scalar(
        db.select(Usuario).where(Usuario.usuario == nombre).with_for_update()
        .execution_options(populate_existing=True)
    )
    valida = check_password_hash(usuario.contrasena_hash if usuario else HASH_FICTICIO, contrasena)
    ahora = ahora_utc()
    bloqueado = usuario is not None and usuario.bloqueado_hasta is not None and usuario.bloqueado_hasta > ahora
    if usuario is None or not usuario.activo or bloqueado or not valida:
        if usuario is not None and usuario.activo and not bloqueado:
            if usuario.bloqueado_hasta is not None:
                usuario.fallos_login = 0
                usuario.bloqueado_hasta = None
            usuario.fallos_login += 1
            if usuario.fallos_login >= 5:
                usuario.bloqueado_hasta = ahora + timedelta(minutes=15)
            db.session.commit()
        raise ErrorAPI("CREDENCIALES_INVALIDAS", "No se pudo iniciar sesión con esas credenciales.", 401)
    usuario.fallos_login = 0
    usuario.bloqueado_hasta = None
    return respuesta_sesion(usuario)


@auth.post("/logout")
def logout():
    db.session.delete(g.sesion)
    db.session.commit()
    respuesta = jsonify(mensaje="Sesión cerrada.")
    respuesta.delete_cookie(
        current_app.config["SESSION_COOKIE_NAME"], path="/api/v1", httponly=True,
        secure=current_app.config["SESSION_COOKIE_SECURE"],
        samesite=current_app.config["SESSION_COOKIE_SAMESITE"],
    )
    return respuesta


@click.command("crear-usuario")
@click.option("--usuario", required=True)
@click.option("--rol", type=click.Choice(["administrador", "bodega"]), required=True)
@click.password_option(prompt="Contraseña (12 a 128 caracteres)", confirmation_prompt=True)
@with_appcontext
def crear_usuario(usuario, rol, password):
    if not re.fullmatch(r"[a-z0-9_.-]{3,80}", usuario):
        raise click.ClickException("Usa de 3 a 80 letras minúsculas, números, puntos, guiones o guiones bajos.")
    if not 12 <= len(password) <= 128:
        raise click.ClickException("La contraseña debe tener de 12 a 128 caracteres.")
    try:
        db.session.add(Usuario(usuario=usuario, rol=rol, contrasena_hash=generate_password_hash(password)))
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise click.ClickException("El usuario ya existe.") from None
    except SQLAlchemyError:
        db.session.rollback()
        raise click.ClickException("No se pudo crear el usuario. Revisa la BD y las migraciones.") from None
    click.echo("Usuario creado.")

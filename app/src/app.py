import os
import re
from pathlib import Path
from urllib.parse import urlsplit

from flask import Flask, current_app, jsonify, request
from flask_cors import CORS
from flask_migrate import Migrate
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.exceptions import BadRequest

from admin import admin
from api import ErrorAPI
from auth import auth, crear_usuario
from catalogo import catalogo
from extensions import db
from pedidos import pedidos
from seed import seed


def create_app(config=None):
    app = Flask(__name__)
    cookie_secure = os.getenv("SESSION_COOKIE_SECURE", "true").lower()
    if cookie_secure not in {"true", "false"}:
        raise ValueError("SESSION_COOKIE_SECURE debe ser true o false.")
    database_url = os.getenv("DATABASE_URL", "sqlite:///vulkanstore.db")
    for prefijo in ("postgres://", "postgresql://"):
        if database_url.startswith(prefijo):
            database_url = database_url.replace(prefijo, "postgresql+psycopg://", 1)
    app.config.from_mapping(
        SQLALCHEMY_DATABASE_URI=database_url,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SQLALCHEMY_ENGINE_OPTIONS={"pool_pre_ping": True, "hide_parameters": True},
        FRONTEND_ORIGIN=os.getenv("FRONTEND_ORIGIN", "http://localhost:8080"),
        MAX_CONTENT_LENGTH=64 * 1024,
        SESSION_COOKIE_NAME="vulkanstore_session",
        SESSION_COOKIE_SECURE=cookie_secure == "true",
        SESSION_COOKIE_SAMESITE=os.getenv("SESSION_COOKIE_SAMESITE", "Lax"),
    )
    if config:
        app.config.update(config)
    origen = app.config["FRONTEND_ORIGIN"]
    url = urlsplit(origen) if isinstance(origen, str) else None
    if (
        url is None or url.scheme not in {"http", "https"} or not url.hostname
        or url.path or url.query or url.fragment or url.username or url.password or "*" in origen
    ):
        raise ValueError("FRONTEND_ORIGIN debe ser un origen HTTP(S) explícito, sin comodines.")
    if app.config["SESSION_COOKIE_SAMESITE"] not in {"Lax", "Strict", "None"}:
        raise ValueError("SESSION_COOKIE_SAMESITE debe ser Lax, Strict o None.")
    if app.config["SESSION_COOKIE_SAMESITE"] == "None" and not app.config["SESSION_COOKIE_SECURE"]:
        raise ValueError("SameSite=None requiere SESSION_COOKIE_SECURE=true y HTTPS.")
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    db.init_app(app)
    Migrate(app, db, directory=str(Path(__file__).resolve().parent.parent / "migrations"))
    CORS(
        app, resources={r"/api/v1/.*": {"origins": [re.compile(re.escape(origen) + r"\Z")]}},
        methods=["GET", "POST", "PATCH", "OPTIONS"], supports_credentials=True,
        allow_headers=["Content-Type", "X-CSRF-Token", "X-Pedido-Clave"],
    )
    app.register_blueprint(catalogo)
    app.register_blueprint(pedidos)
    app.register_blueprint(auth)
    app.register_blueprint(admin)
    app.cli.add_command(seed)
    app.cli.add_command(crear_usuario)

    @app.errorhandler(ErrorAPI)
    def error_api(error):
        db.session.rollback()
        return jsonify(error=error.error), error.status

    @app.errorhandler(SQLAlchemyError)
    def error_base_de_datos(_):
        db.session.rollback()
        current_app.logger.error("Fallo de base de datos en una operación de la API")
        return jsonify(error={"codigo": "SERVICIO_NO_DISPONIBLE", "mensaje": "Servicio no disponible."}), 503

    @app.errorhandler(BadRequest)
    def json_invalido(_):
        return jsonify(error={"codigo": "JSON_INVALIDO", "mensaje": "El JSON no es válido."}), 400

    @app.after_request
    def no_guardar_respuestas_privadas(respuesta):
        if request.path.startswith("/api/v1/"):
            respuesta.headers["Cache-Control"] = "no-store"
            respuesta.headers["Referrer-Policy"] = "no-referrer"
        return respuesta

    @app.get("/health")
    def health():
        return jsonify(status="ok", service="vulkanstore-backend")

    @app.errorhandler(413)
    def solicitud_demasiado_grande(_):
        return jsonify(error={
            "codigo": "SOLICITUD_DEMASIADO_GRANDE", "mensaje": "El cuerpo supera los 64 KiB.",
        }), 413

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=8000)

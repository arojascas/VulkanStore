import os
from pathlib import Path

from flask import Flask, jsonify
from flask_cors import CORS
from flask_migrate import Migrate

from catalogo import catalogo
from extensions import db
from pedidos import pedidos
from seed import seed


def create_app(config=None):
    app = Flask(__name__)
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
    )
    if config:
        app.config.update(config)
    origen = app.config["FRONTEND_ORIGIN"]
    if not isinstance(origen, str) or not origen.startswith(("http://", "https://")) or "*" in origen:
        raise ValueError("FRONTEND_ORIGIN debe ser un origen HTTP(S) explícito, sin comodines.")
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    db.init_app(app)
    Migrate(app, db, directory=str(Path(__file__).resolve().parent.parent / "migrations"))
    CORS(app, resources={r"/api/v1/*": {"origins": [origen]}}, methods=["GET", "POST", "OPTIONS"])
    app.register_blueprint(catalogo)
    app.register_blueprint(pedidos)
    app.cli.add_command(seed)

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

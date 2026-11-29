from flask import Blueprint, current_app, jsonify
from sqlalchemy.exc import SQLAlchemyError

from extensions import db
from models import Producto

catalogo = Blueprint("catalogo", __name__)


@catalogo.get("/api/v1/productos")
def listar_productos():
    try:
        productos = db.session.execute(
            db.select(Producto).where(Producto.activo.is_(True)).order_by(Producto.id)
        ).scalars().all()
        items = [producto.to_dict() for producto in productos]
        return jsonify(items=items, total=len(items))
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.error("Fallo de base de datos al consultar el catálogo")
        return jsonify(error={
            "codigo": "CATALOGO_NO_DISPONIBLE",
            "mensaje": "No se pudo cargar el catálogo. Intenta de nuevo.",
        }), 503

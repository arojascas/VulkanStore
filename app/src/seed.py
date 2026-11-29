import json
from pathlib import Path

import click
from flask.cli import with_appcontext
from sqlalchemy.exc import SQLAlchemyError

from extensions import db
from models import Producto


@click.command("seed")
@with_appcontext
def seed():
    productos = json.loads(Path(__file__).with_name("productos.json").read_text(encoding="utf-8"))
    agregados = 0
    try:
        for item in productos["items"]:
            if db.session.get(Producto, item["id"]) is None:
                datos = {campo: valor for campo, valor in item.items() if campo != "disponible"}
                db.session.add(Producto(**datos, activo=True))
                agregados += 1
        if agregados and db.engine.dialect.name == "postgresql":
            db.session.flush()
            # PostgreSQL no adelanta la secuencia al insertar los IDs explícitos del catálogo de ejemplo.
            db.session.execute(db.text(
                "SELECT setval(pg_get_serial_sequence('productos', 'id'), "
                "GREATEST((SELECT MAX(id) FROM productos), "
                "nextval(pg_get_serial_sequence('productos', 'id'))))"
            ))
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise click.ClickException("No se pudo cargar el catálogo. Verifica la BD y las migraciones.") from None
    click.echo(f"Productos agregados: {agregados}")

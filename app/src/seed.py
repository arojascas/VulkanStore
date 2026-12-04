import json
from pathlib import Path

import click
from flask.cli import with_appcontext
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.security import generate_password_hash

from extensions import db
from models import Producto, Usuario

CUENTAS_DEMO = (("admin", "administrador"), ("bodega", "bodega"))


@click.command("seed")
@with_appcontext
def seed():
    productos = json.loads(Path(__file__).with_name("productos.json").read_text(encoding="utf-8"))
    agregados = 0
    usuarios_agregados = 0
    try:
        for item in productos["items"]:
            if db.session.get(Producto, item["id"]) is None:
                datos = {campo: valor for campo, valor in item.items() if campo != "disponible"}
                db.session.add(Producto(**datos, activo=True))
                agregados += 1
        for nombre, rol in CUENTAS_DEMO:
            if db.session.scalar(db.select(Usuario).where(Usuario.usuario == nombre)) is None:
                db.session.add(Usuario(
                    usuario=nombre,
                    rol=rol,
                    contrasena_hash=generate_password_hash(nombre),
                ))
                usuarios_agregados += 1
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
        raise click.ClickException("No se pudo cargar el catálogo ni las cuentas demo. Verifica la BD y las migraciones.") from None
    click.echo(f"Productos agregados: {agregados}")
    click.echo(f"Usuarios demo agregados: {usuarios_agregados}")
    if usuarios_agregados < len(CUENTAS_DEMO):
        click.echo("Los usuarios demo existentes no se modificaron.")

from logging.config import fileConfig

from alembic import context
from flask import current_app

config = context.config
fileConfig(config.config_file_name)
migrate = current_app.extensions["migrate"]
db = migrate.db


def evitar_revision_vacia(contexto, revision, directivas):
    if getattr(config.cmd_opts, "autogenerate", False) and directivas[0].upgrade_ops.is_empty():
        directivas[:] = []


if context.is_offline_mode():
    context.configure(
        url=db.engine.url.render_as_string(hide_password=False),
        target_metadata=db.metadata,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    opciones = dict(migrate.configure_args)
    opciones.setdefault("process_revision_directives", evitar_revision_vacia)
    with db.engine.connect() as connection:
        context.configure(connection=connection, target_metadata=db.metadata, **opciones)
        with context.begin_transaction():
            context.run_migrations()

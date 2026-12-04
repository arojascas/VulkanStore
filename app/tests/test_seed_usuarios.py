from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db
from models import Usuario


def test_seed_crea_cuentas_demo(app):
    resultado = app.test_cli_runner().invoke(args=["seed"])
    assert resultado.exit_code == 0, resultado.output
    assert "Usuarios demo agregados: 2" in resultado.output
    with app.app_context():
        admin = db.session.scalar(db.select(Usuario).where(Usuario.usuario == "admin"))
        bodega = db.session.scalar(db.select(Usuario).where(Usuario.usuario == "bodega"))
        assert admin is not None and bodega is not None
        assert admin.rol == "administrador"
        assert bodega.rol == "bodega"
        assert check_password_hash(admin.contrasena_hash, "admin")
        assert check_password_hash(bodega.contrasena_hash, "bodega")


def test_seed_usuarios_idempotente(app):
    runner = app.test_cli_runner()
    assert runner.invoke(args=["seed"]).exit_code == 0
    resultado = runner.invoke(args=["seed"])
    assert resultado.exit_code == 0
    assert "Usuarios demo agregados: 0" in resultado.output
    assert "no se modificaron" in resultado.output
    with app.app_context():
        assert db.session.scalar(db.select(db.func.count()).select_from(Usuario)) == 2


def test_seed_no_sobrescribe_cuentas(app):
    assert app.test_cli_runner().invoke(args=["seed"]).exit_code == 0
    with app.app_context():
        admin = db.session.scalar(db.select(Usuario).where(Usuario.usuario == "admin"))
        admin.contrasena_hash = generate_password_hash("otra-clave")
        db.session.commit()

    resultado = app.test_cli_runner().invoke(args=["seed"])
    assert resultado.exit_code == 0
    assert "Usuarios demo agregados: 0" in resultado.output
    with app.app_context():
        admin = db.session.scalar(db.select(Usuario).where(Usuario.usuario == "admin"))
        assert check_password_hash(admin.contrasena_hash, "otra-clave")

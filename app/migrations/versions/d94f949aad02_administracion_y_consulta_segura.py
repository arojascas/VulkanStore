"""Agregar usuarios, sesiones y consulta segura de pedidos.

Revision ID: d94f949aad02
Revises: e93220ac9fe3
Create Date: 2026-11-29 14:12:49.061900

"""
from alembic import op
import sqlalchemy as sa


revision = 'd94f949aad02'
down_revision = 'e93220ac9fe3'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('usuarios',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('usuario', sa.String(length=80), nullable=False),
    sa.Column('contrasena_hash', sa.String(length=255), nullable=False),
    sa.Column('rol', sa.String(length=20), nullable=False),
    sa.Column('activo', sa.Boolean(), nullable=False),
    sa.Column('fallos_login', sa.Integer(), nullable=False),
    sa.Column('bloqueado_hasta', sa.DateTime(), nullable=True),
    sa.CheckConstraint("rol IN ('administrador', 'bodega')", name='usuario_rol_valido'),
    sa.CheckConstraint('fallos_login >= 0', name='usuario_fallos_no_negativos'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('usuario')
    )
    op.create_table('sesiones',
    sa.Column('token_hash', sa.String(length=64), nullable=False),
    sa.Column('usuario_id', sa.Integer(), nullable=True),
    sa.Column('csrf_token', sa.String(length=43), nullable=False),
    sa.Column('expira_en', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['usuario_id'], ['usuarios.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('token_hash')
    )
    with op.batch_alter_table('sesiones', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_sesiones_expira_en'), ['expira_en'], unique=False)

    # Agregar columnas e índice sin reconstruir las tablas conserva sus claves foráneas en SQLite.
    op.add_column('pedidos', sa.Column('clave_consulta_hash', sa.String(length=64), nullable=True))
    op.create_index('ix_pedidos_clave_consulta_hash', 'pedidos', ['clave_consulta_hash'], unique=True)
    op.add_column('productos', sa.Column('version', sa.Integer(), server_default='1', nullable=False))


def downgrade():
    op.drop_column('productos', 'version')
    op.drop_index('ix_pedidos_clave_consulta_hash', table_name='pedidos')
    op.drop_column('pedidos', 'clave_consulta_hash')

    with op.batch_alter_table('sesiones', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_sesiones_expira_en'))

    op.drop_table('sesiones')
    op.drop_table('usuarios')

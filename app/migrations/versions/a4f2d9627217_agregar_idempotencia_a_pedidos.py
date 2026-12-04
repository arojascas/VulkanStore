"""Agregar idempotencia a pedidos.

Revision ID: a4f2d9627217
Revises: d94f949aad02
Create Date: 2026-12-03 23:27:52.264786

"""
from alembic import op
import sqlalchemy as sa


revision = 'a4f2d9627217'
down_revision = 'd94f949aad02'
branch_labels = None
depends_on = None


def upgrade():
    # Añadir columnas directamente evita reconstruir pedidos y conservar sus claves foráneas.
    op.add_column('pedidos', sa.Column('solicitud_id', sa.String(length=36), nullable=True))
    op.add_column('pedidos', sa.Column('huella_solicitud', sa.String(length=64), nullable=True))
    op.create_index('ix_pedidos_solicitud_id', 'pedidos', ['solicitud_id'], unique=True)


def downgrade():
    op.drop_index('ix_pedidos_solicitud_id', table_name='pedidos')
    op.drop_column('pedidos', 'huella_solicitud')
    op.drop_column('pedidos', 'solicitud_id')

"""crear productos pedidos y detalles

Revision ID: e93220ac9fe3
Revises:
Create Date: 2026-11-29 01:25:40.317102

"""
from alembic import op
import sqlalchemy as sa


revision = 'e93220ac9fe3'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('pedidos',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('nombre', sa.String(length=120), nullable=False),
    sa.Column('correo', sa.String(length=254), nullable=False),
    sa.Column('telefono', sa.String(length=25), nullable=False),
    sa.Column('estado', sa.String(length=20), nullable=False),
    sa.Column('moneda', sa.String(length=3), nullable=False),
    sa.Column('total_centavos', sa.BigInteger(), nullable=False),
    sa.Column('creado_en', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.CheckConstraint("moneda = 'COP'", name='pedido_moneda_cop'),
    sa.CheckConstraint('total_centavos >= 0', name='pedido_total_no_negativo'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('productos',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('nombre', sa.String(length=120), nullable=False),
    sa.Column('descripcion', sa.Text(), nullable=False),
    sa.Column('precio_centavos', sa.BigInteger(), nullable=False),
    sa.Column('moneda', sa.String(length=3), nullable=False),
    sa.Column('imagen_url', sa.String(length=2048), nullable=False),
    sa.Column('stock', sa.Integer(), nullable=False),
    sa.Column('activo', sa.Boolean(), nullable=False),
    sa.CheckConstraint("moneda = 'COP'", name='producto_moneda_cop'),
    sa.CheckConstraint('precio_centavos >= 0', name='producto_precio_no_negativo'),
    sa.CheckConstraint('stock >= 0', name='producto_stock_no_negativo'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('detalles_pedido',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('pedido_id', sa.Integer(), nullable=False),
    sa.Column('producto_id', sa.Integer(), nullable=False),
    sa.Column('nombre', sa.String(length=120), nullable=False),
    sa.Column('cantidad', sa.Integer(), nullable=False),
    sa.Column('precio_unitario_centavos', sa.BigInteger(), nullable=False),
    sa.CheckConstraint('cantidad > 0', name='detalle_cantidad_positiva'),
    sa.CheckConstraint('precio_unitario_centavos >= 0', name='detalle_precio_no_negativo'),
    sa.ForeignKeyConstraint(['pedido_id'], ['pedidos.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['producto_id'], ['productos.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('pedido_id', 'producto_id', name='detalle_producto_unico')
    )


def downgrade():
    op.drop_table('detalles_pedido')
    op.drop_table('productos')
    op.drop_table('pedidos')

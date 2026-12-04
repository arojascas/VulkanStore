from extensions import db


class Producto(db.Model):
    __tablename__ = "productos"
    __table_args__ = (
        db.CheckConstraint("precio_centavos >= 0", name="producto_precio_no_negativo"),
        db.CheckConstraint("stock >= 0", name="producto_stock_no_negativo"),
        db.CheckConstraint("moneda = 'COP'", name="producto_moneda_cop"),
    )

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    descripcion = db.Column(db.Text, nullable=False)
    precio_centavos = db.Column(db.BigInteger, nullable=False)
    moneda = db.Column(db.String(3), nullable=False, default="COP")
    imagen_url = db.Column(db.String(2048), nullable=False)
    stock = db.Column(db.Integer, nullable=False)
    activo = db.Column(db.Boolean, nullable=False, default=True)
    version = db.Column(db.Integer, nullable=False, default=1, server_default="1")

    def to_dict(self):
        return {
            "id": self.id,
            "nombre": self.nombre,
            "descripcion": self.descripcion,
            "precio_centavos": self.precio_centavos,
            "moneda": self.moneda,
            "imagen_url": self.imagen_url,
            "stock": self.stock,
            "disponible": self.stock > 0,
        }


class Pedido(db.Model):
    __tablename__ = "pedidos"
    __table_args__ = (
        db.CheckConstraint("total_centavos >= 0", name="pedido_total_no_negativo"),
        db.CheckConstraint("moneda = 'COP'", name="pedido_moneda_cop"),
    )

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    correo = db.Column(db.String(254), nullable=False)
    telefono = db.Column(db.String(25), nullable=False)
    estado = db.Column(db.String(20), nullable=False, default="confirmado")
    moneda = db.Column(db.String(3), nullable=False, default="COP")
    total_centavos = db.Column(db.BigInteger, nullable=False)
    creado_en = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())
    clave_consulta_hash = db.Column(db.String(64), unique=True, index=True, nullable=True)
    solicitud_id = db.Column(db.String(36), unique=True, index=True, nullable=True)
    huella_solicitud = db.Column(db.String(64), nullable=True)
    detalles = db.relationship(
        "DetallePedido", cascade="all, delete-orphan", order_by="DetallePedido.producto_id"
    )

    def to_dict(self):
        return {
            "id": self.id,
            "estado": self.estado,
            "moneda": self.moneda,
            "total_centavos": self.total_centavos,
            "items": [detalle.to_dict() for detalle in self.detalles],
        }


class DetallePedido(db.Model):
    __tablename__ = "detalles_pedido"
    __table_args__ = (
        db.UniqueConstraint("pedido_id", "producto_id", name="detalle_producto_unico"),
        db.CheckConstraint("cantidad > 0", name="detalle_cantidad_positiva"),
        db.CheckConstraint("precio_unitario_centavos >= 0", name="detalle_precio_no_negativo"),
    )

    id = db.Column(db.Integer, primary_key=True)
    pedido_id = db.Column(
        db.Integer, db.ForeignKey("pedidos.id", ondelete="CASCADE"), nullable=False
    )
    producto_id = db.Column(
        db.Integer, db.ForeignKey("productos.id", ondelete="RESTRICT"), nullable=False
    )
    nombre = db.Column(db.String(120), nullable=False)
    cantidad = db.Column(db.Integer, nullable=False)
    precio_unitario_centavos = db.Column(db.BigInteger, nullable=False)

    def to_dict(self):
        return {
            "producto_id": self.producto_id,
            "nombre": self.nombre,
            "cantidad": self.cantidad,
            "precio_unitario_centavos": self.precio_unitario_centavos,
            "subtotal_centavos": self.cantidad * self.precio_unitario_centavos,
        }


class Usuario(db.Model):
    __tablename__ = "usuarios"
    __table_args__ = (
        db.CheckConstraint("rol IN ('administrador', 'bodega')", name="usuario_rol_valido"),
        db.CheckConstraint("fallos_login >= 0", name="usuario_fallos_no_negativos"),
    )

    id = db.Column(db.Integer, primary_key=True)
    usuario = db.Column(db.String(80), unique=True, nullable=False)
    contrasena_hash = db.Column(db.String(255), nullable=False)
    rol = db.Column(db.String(20), nullable=False)
    activo = db.Column(db.Boolean, nullable=False, default=True)
    fallos_login = db.Column(db.Integer, nullable=False, default=0)
    bloqueado_hasta = db.Column(db.DateTime, nullable=True)

    def to_dict(self):
        return {"id": self.id, "usuario": self.usuario, "rol": self.rol}


class Sesion(db.Model):
    __tablename__ = "sesiones"

    token_hash = db.Column(db.String(64), primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=True)
    csrf_token = db.Column(db.String(43), nullable=False)
    expira_en = db.Column(db.DateTime, nullable=False, index=True)

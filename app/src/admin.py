from urllib.parse import unquote, urlsplit

from flask import Blueprint, jsonify, request

from api import ErrorAPI, objeto_json
from auth import roles_requeridos
from extensions import db
from models import Pedido, Producto

admin = Blueprint("admin", __name__, url_prefix="/api/v1/admin")
CAMPOS_PRODUCTO = {"nombre", "descripcion", "precio_centavos", "moneda", "imagen_url", "stock", "activo"}


def producto_admin(producto):
    return {**producto.to_dict(), "activo": producto.activo, "version": producto.version}


def validar_producto(datos):
    for campo in {"nombre", "descripcion", "imagen_url"} & datos.keys():
        valor = datos[campo]
        limite = {"nombre": 120, "descripcion": 2000, "imagen_url": 2048}[campo]
        if (
            not isinstance(valor, str) or len(valor.strip()) > limite
            or (campo != "descripcion" and not valor.strip())
            or any(ord(c) < 32 or 0xD800 <= ord(c) <= 0xDFFF for c in valor)
        ):
            raise ErrorAPI("DATOS_INVALIDOS", f"El campo {campo} no es válido.")
        datos[campo] = valor.strip()
    if "imagen_url" in datos:
        valor = datos["imagen_url"]
        try:
            url = urlsplit(valor)
            local = (
                valor.startswith("/assets/productos/") and not url.query and not url.fragment
                and not any(p in {".", ".."} for p in unquote(url.path).split("/"))
                and "\\" not in unquote(url.path)
            )
            https = (
                url.scheme == "https" and url.hostname and not url.username and not url.password
                and (url.port is None or url.port > 0)
            )
        except ValueError:
            raise ErrorAPI("DATOS_INVALIDOS", "La imagen debe ser una ruta de productos o una URL HTTPS.") from None
        if not local and not https:
            raise ErrorAPI("DATOS_INVALIDOS", "La imagen debe ser una ruta de productos o una URL HTTPS.")
    for campo, limite in (("precio_centavos", 2**63 - 1), ("stock", 2**31 - 1)):
        if campo in datos and (type(datos[campo]) is not int or not 0 <= datos[campo] <= limite):
            raise ErrorAPI("DATOS_INVALIDOS", f"El campo {campo} debe ser un entero no negativo válido.")
    if "moneda" in datos and datos["moneda"] != "COP":
        raise ErrorAPI("DATOS_INVALIDOS", "La moneda debe ser COP.")
    if "activo" in datos and type(datos["activo"]) is not bool:
        raise ErrorAPI("DATOS_INVALIDOS", "El campo activo debe ser booleano.")
    return datos


@admin.before_request
def validar_identificadores():
    for campo, valor in (request.view_args or {}).items():
        if not 1 <= valor <= 2**31 - 1:
            recurso = "PRODUCTO" if campo == "producto_id" else "PEDIDO"
            raise ErrorAPI(f"{recurso}_NO_ENCONTRADO", "El recurso no existe.", 404)


def paginar(consulta, serializar):
    pagina, limite = request.args.get("pagina", "1"), request.args.get("limite", "20")
    if (
        len(pagina) > 7 or len(limite) > 3 or not pagina.isascii() or not pagina.isdecimal()
        or not limite.isascii() or not limite.isdecimal()
    ):
        raise ErrorAPI("DATOS_INVALIDOS", "Página y límite deben ser enteros positivos.")
    if not 1 <= int(pagina) <= 1000000 or not 1 <= int(limite) <= 100:
        raise ErrorAPI("DATOS_INVALIDOS", "Página fuera de rango o límite mayor de 100.")
    resultado = db.paginate(consulta, page=int(pagina), per_page=int(limite), error_out=False)
    return jsonify(items=[serializar(item) for item in resultado.items], total=resultado.total,
                   pagina=resultado.page, limite=resultado.per_page)


@admin.get("/productos")
@roles_requeridos("administrador")
def listar_productos_admin():
    return paginar(db.select(Producto).order_by(Producto.id), producto_admin)


@admin.post("/productos")
@roles_requeridos("administrador")
def crear_producto():
    datos = validar_producto(objeto_json(CAMPOS_PRODUCTO - {"activo"}, {"activo"}))
    producto = Producto(**datos)
    db.session.add(producto)
    db.session.flush()
    respuesta = producto_admin(producto)
    db.session.commit()
    return jsonify(respuesta), 201


@admin.patch("/productos/<int:producto_id>")
@roles_requeridos("administrador")
def editar_producto(producto_id):
    datos = objeto_json({"version"}, CAMPOS_PRODUCTO)
    version = datos.pop("version")
    if type(version) is not int or not 1 <= version < 2**31 - 1 or not datos:
        raise ErrorAPI("DATOS_INVALIDOS", "Envía una versión válida y al menos un campo a editar.")
    datos = validar_producto(datos)
    resultado = db.session.execute(
        db.update(Producto).where(Producto.id == producto_id, Producto.version == version)
        .values(**datos, version=Producto.version + 1).execution_options(synchronize_session=False)
    )
    producto = db.session.get(Producto, producto_id, populate_existing=True)
    if resultado.rowcount != 1:
        db.session.rollback()
        if producto is None:
            raise ErrorAPI("PRODUCTO_NO_ENCONTRADO", "El producto no existe.", 404)
        raise ErrorAPI("PRODUCTO_MODIFICADO", "El producto cambió. Recarga antes de editar.", 409)
    respuesta = producto_admin(producto)
    db.session.commit()
    return jsonify(respuesta)


def pedido_admin(pedido):
    return {**pedido.to_dict(), "cliente": {
        "nombre": pedido.nombre, "correo": pedido.correo, "telefono": pedido.telefono,
    }}


@admin.get("/pedidos")
@roles_requeridos("administrador", "bodega")
def listar_pedidos_admin():
    consulta = db.select(Pedido).order_by(Pedido.id.desc())
    estado = request.args.get("estado")
    if estado is not None:
        if estado not in {"confirmado", "listo_para_recoger"}:
            raise ErrorAPI("DATOS_INVALIDOS", "El estado no es válido.")
        consulta = consulta.where(Pedido.estado == estado)
    return paginar(consulta, pedido_admin)


@admin.get("/pedidos/<int:pedido_id>")
@roles_requeridos("administrador", "bodega")
def consultar_pedido_admin(pedido_id):
    pedido = db.session.get(Pedido, pedido_id)
    if pedido is None:
        raise ErrorAPI("PEDIDO_NO_ENCONTRADO", "El pedido no existe.", 404)
    return jsonify(pedido_admin(pedido))


@admin.patch("/pedidos/<int:pedido_id>/estado")
@roles_requeridos("administrador", "bodega")
def cambiar_estado(pedido_id):
    datos = objeto_json({"estado"})
    if datos["estado"] != "listo_para_recoger":
        raise ErrorAPI("TRANSICION_INVALIDA", "Solo se permite marcar listo para recoger.", 409)
    resultado = db.session.execute(
        db.update(Pedido).where(Pedido.id == pedido_id, Pedido.estado == "confirmado")
        .values(estado="listo_para_recoger").execution_options(synchronize_session=False)
    )
    pedido = db.session.get(Pedido, pedido_id, populate_existing=True)
    if resultado.rowcount != 1:
        db.session.rollback()
        if pedido is None:
            raise ErrorAPI("PEDIDO_NO_ENCONTRADO", "El pedido no existe.", 404)
        raise ErrorAPI("TRANSICION_INVALIDA", "El pedido ya no está confirmado.", 409)
    respuesta = pedido_admin(pedido)
    db.session.commit()
    return jsonify(respuesta)

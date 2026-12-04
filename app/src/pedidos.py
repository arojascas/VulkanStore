import json
import re
import secrets
from hashlib import sha256
from uuid import RFC_4122, UUID

from flask import Blueprint, current_app, jsonify, request
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from werkzeug.exceptions import BadRequest

from extensions import db
from models import DetallePedido, Pedido, Producto

pedidos = Blueprint("pedidos", __name__)
MAX_DINERO = 2**63 - 1


class ErrorPedido(Exception):
    def __init__(self, codigo, mensaje, status=422, **detalles):
        self.error = {"codigo": codigo, "mensaje": mensaje, **detalles}
        self.status = status


def validar_solicitud_id(valor):
    if not isinstance(valor, str):
        raise ErrorPedido("DATOS_INVALIDOS", "El campo solicitud_id no es válido.")
    try:
        identificador = UUID(valor)
    except (AttributeError, ValueError):
        raise ErrorPedido("DATOS_INVALIDOS", "El campo solicitud_id no es válido.") from None
    if (
        identificador.version != 4
        or identificador.variant != RFC_4122
        or str(identificador) != valor.lower()
    ):
        raise ErrorPedido("DATOS_INVALIDOS", "El campo solicitud_id debe ser un UUID v4.")
    return str(identificador)


def validar_pedido(datos):
    if not isinstance(datos, dict) or set(datos) != {"solicitud_id", "cliente", "items"}:
        raise ErrorPedido("DATOS_INVALIDOS", "Envía únicamente solicitud_id, cliente e items.")
    solicitud_id = validar_solicitud_id(datos["solicitud_id"])
    cliente = datos["cliente"]
    campos = {"nombre": 120, "correo": 254, "telefono": 25}
    if not isinstance(cliente, dict) or set(cliente) != set(campos):
        raise ErrorPedido("DATOS_INVALIDOS", "Nombre, correo y teléfono son obligatorios.")
    for campo, limite in campos.items():
        valor = cliente[campo]
        if (
            not isinstance(valor, str)
            or not 1 <= len(valor.strip()) <= limite
            or any(ord(caracter) < 32 for caracter in valor)
        ):
            raise ErrorPedido("DATOS_INVALIDOS", f"El campo {campo} no es válido.")
    cliente = {campo: valor.strip() for campo, valor in cliente.items()}
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", cliente["correo"]):
        raise ErrorPedido("DATOS_INVALIDOS", "El correo no es válido.")
    if (
        not re.fullmatch(r"\+?[0-9 ()-]+", cliente["telefono"])
        or not 7 <= len(re.sub(r"\D", "", cliente["telefono"])) <= 15
    ):
        raise ErrorPedido("DATOS_INVALIDOS", "El teléfono no es válido.")
    items = datos["items"]
    if not isinstance(items, list) or not 1 <= len(items) <= 100:
        raise ErrorPedido("DATOS_INVALIDOS", "El pedido debe incluir de 1 a 100 productos.")
    ids = set()
    for item in items:
        if not isinstance(item, dict) or set(item) != {"producto_id", "cantidad", "precio_centavos"}:
            raise ErrorPedido("DATOS_INVALIDOS", "Los campos de un producto no son válidos.")
        for campo, minimo, maximo in (
            ("producto_id", 1, 2**31 - 1),
            ("cantidad", 1, 2**31 - 1),
            ("precio_centavos", 0, MAX_DINERO),
        ):
            if type(item[campo]) is not int or not minimo <= item[campo] <= maximo:
                raise ErrorPedido("DATOS_INVALIDOS", f"El campo {campo} debe ser un entero válido.")
        if item["producto_id"] in ids:
            raise ErrorPedido("DATOS_INVALIDOS", "No repitas productos; usa la cantidad.")
        ids.add(item["producto_id"])
    return solicitud_id, cliente, sorted(items, key=lambda item: item["producto_id"])


def huella_pedido(cliente, items):
    contenido = json.dumps(
        {"cliente": cliente, "items": items},
        sort_keys=True, ensure_ascii=False, separators=(",", ":"),
    )
    return sha256(contenido.encode("utf-8")).hexdigest()


def guardar_pedido(solicitud_id, cliente, items, reintentar=True):
    huella = huella_pedido(cliente, items)
    clave_consulta = secrets.token_urlsafe(32)
    pedido = Pedido(
        **cliente,
        total_centavos=0,
        solicitud_id=solicitud_id,
        huella_solicitud=huella,
        clave_consulta_hash=sha256(clave_consulta.encode()).hexdigest(),
    )
    db.session.add(pedido)
    try:
        db.session.flush()
    except IntegrityError:
        db.session.rollback()
        existente = db.session.scalar(
            db.select(Pedido)
            .where(Pedido.solicitud_id == solicitud_id)
            .execution_options(populate_existing=True)
        )
        if existente is None:
            if reintentar:
                return guardar_pedido(solicitud_id, cliente, items, reintentar=False)
            raise
        if existente.huella_solicitud != huella:
            raise ErrorPedido(
                "SOLICITUD_REUTILIZADA",
                "La solicitud ya se usó con otro contenido. Genera una nueva.",
                status=409,
            ) from None
        nueva_clave = secrets.token_urlsafe(32)
        existente.clave_consulta_hash = sha256(nueva_clave.encode()).hexdigest()
        db.session.commit()
        respuesta = existente.to_dict()
        respuesta["clave_consulta"] = nueva_clave
        return respuesta, False

    for item in items:
        producto_id = item["producto_id"]
        # El orden por ID evita bloqueos cruzados; la condición protege el stock también en SQLite.
        resultado = db.session.execute(
            db.update(Producto)
            .where(
                Producto.id == producto_id,
                Producto.activo.is_(True),
                Producto.precio_centavos == item["precio_centavos"],
                Producto.stock >= item["cantidad"],
            )
            .values(stock=Producto.stock - item["cantidad"], version=Producto.version + 1)
            .execution_options(synchronize_session=False)
        )
        producto = db.session.get(Producto, producto_id, populate_existing=True)
        if resultado.rowcount != 1:
            if producto is None or not producto.activo:
                raise ErrorPedido(
                    "PRODUCTO_NO_DISPONIBLE", "El producto no existe o está inactivo.",
                    status=404, producto_id=producto_id,
                )
            if producto.precio_centavos != item["precio_centavos"]:
                raise ErrorPedido(
                    "PRECIO_CAMBIADO", "El precio cambió. Revisa el catálogo y confirma de nuevo.",
                    status=409, producto_id=producto_id, precio_centavos=producto.precio_centavos,
                )
            raise ErrorPedido(
                "STOCK_INSUFICIENTE", "No hay unidades suficientes del producto.",
                status=409, producto_id=producto_id, stock=producto.stock,
            )
        pedido.total_centavos += producto.precio_centavos * item["cantidad"]
        if pedido.total_centavos > MAX_DINERO:
            raise ErrorPedido("DATOS_INVALIDOS", "El total del pedido supera el límite permitido.")
        pedido.detalles.append(DetallePedido(
            producto_id=producto.id,
            nombre=producto.nombre,
            cantidad=item["cantidad"],
            precio_unitario_centavos=producto.precio_centavos,
        ))
    db.session.flush()
    respuesta = pedido.to_dict()
    respuesta["clave_consulta"] = clave_consulta
    db.session.commit()
    return respuesta, True


@pedidos.post("/api/v1/pedidos")
def crear_pedido():
    if not request.is_json:
        return jsonify(error={"codigo": "JSON_REQUERIDO", "mensaje": "Envía application/json."}), 415
    try:
        solicitud_id, cliente, items = validar_pedido(request.get_json())
        respuesta, creado = guardar_pedido(solicitud_id, cliente, items)
        return jsonify(respuesta), 201 if creado else 200
    except BadRequest:
        return jsonify(error={"codigo": "JSON_INVALIDO", "mensaje": "El JSON no es válido."}), 400
    except ErrorPedido as error:
        db.session.rollback()
        return jsonify(error=error.error), error.status
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.error("Fallo de base de datos al crear un pedido")
        return jsonify(error={
            "codigo": "PEDIDOS_NO_DISPONIBLES",
            "mensaje": "No se pudo confirmar el pedido. Reintenta con la misma solicitud_id.",
        }), 503


@pedidos.get("/api/v1/pedidos/<int:pedido_id>/estado")
def consultar_estado_publico(pedido_id):
    clave = request.headers.get("X-Pedido-Clave", "")
    if not 1 <= pedido_id <= 2**31 - 1 or not re.fullmatch(r"[A-Za-z0-9_-]{43}", clave):
        return jsonify(error={"codigo": "PEDIDO_NO_ENCONTRADO", "mensaje": "El pedido no existe o la clave no es válida."}), 404
    pedido = db.session.scalar(db.select(Pedido).where(
        Pedido.id == pedido_id, Pedido.clave_consulta_hash == sha256(clave.encode()).hexdigest(),
    ))
    if pedido is None:
        return jsonify(error={"codigo": "PEDIDO_NO_ENCONTRADO", "mensaje": "El pedido no existe o la clave no es válida."}), 404
    return jsonify(id=pedido.id, estado=pedido.estado)

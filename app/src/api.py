from flask import request


class ErrorAPI(Exception):
    def __init__(self, codigo, mensaje, status=422):
        self.error = {"codigo": codigo, "mensaje": mensaje}
        self.status = status


def objeto_json(obligatorios, opcionales=()):
    if not request.is_json:
        raise ErrorAPI("JSON_REQUERIDO", "Envía application/json.", 415)
    datos = request.get_json()
    if (
        not isinstance(datos, dict)
        or not set(obligatorios) <= datos.keys()
        or not datos.keys() <= set(obligatorios) | set(opcionales)
    ):
        raise ErrorAPI("DATOS_INVALIDOS", "Los campos de la solicitud no son válidos.")
    return datos

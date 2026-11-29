import json
from http.cookiejar import CookieJar
from threading import Thread
from urllib.request import HTTPCookieProcessor, Request, build_opener

from werkzeug.serving import make_server

from extensions import db
from models import Pedido, Producto


def test_catalogo_compra_login_y_bodega_por_http(app, pedido, personal):
    server = make_server("127.0.0.1", 0, app)
    hilo = Thread(target=server.serve_forever, daemon=True)
    hilo.start()
    base = f"http://127.0.0.1:{server.server_port}"
    navegador = build_opener(HTTPCookieProcessor(CookieJar()))

    def solicitar(ruta, datos=None, metodo=None, headers=None):
        solicitud = Request(
            base + ruta, data=json.dumps(datos).encode() if datos is not None else None,
            headers={"Content-Type": "application/json", **(headers or {})}, method=metodo,
        )
        with navegador.open(solicitud, timeout=5) as respuesta:
            return respuesta.status, json.load(respuesta)

    try:
        assert solicitar("/health")[1]["status"] == "ok"
        assert solicitar("/api/v1/productos")[1]["total"] == 5
        status, resultado = solicitar("/api/v1/pedidos", pedido, "POST")
        assert status == 201
        anonima = solicitar("/api/v1/auth/sesion")[1]
        status, autenticada = solicitar("/api/v1/auth/login", {
            "usuario": "bodega.prueba", "contrasena": "credencial-solo-para-pruebas",
        }, "POST", {"X-CSRF-Token": anonima["csrf_token"], "Origin": "http://localhost:8080"})
        assert status == 200 and autenticada["usuario"]["rol"] == "bodega"
        assert solicitar("/api/v1/admin/pedidos")[1]["total"] == 1
        status, listo = solicitar(f"/api/v1/admin/pedidos/{resultado['id']}/estado", {
            "estado": "listo_para_recoger",
        }, "PATCH", {"X-CSRF-Token": autenticada["csrf_token"], "Origin": "http://localhost:8080"})
        assert status == 200 and listo["estado"] == "listo_para_recoger"
        publico = solicitar(f"/api/v1/pedidos/{resultado['id']}/estado", headers={
            "X-Pedido-Clave": resultado["clave_consulta"],
        })[1]
        assert publico == {"id": resultado["id"], "estado": "listo_para_recoger"}
        assert solicitar("/api/v1/auth/logout", metodo="POST", headers={
            "X-CSRF-Token": autenticada["csrf_token"],
        })[0] == 200
    finally:
        server.shutdown()
        hilo.join(timeout=5)
        server.server_close()
    with app.app_context():
        assert db.session.get(Pedido, resultado["id"]).total_centavos == 7000000
        assert db.session.get(Producto, 1).stock == 10

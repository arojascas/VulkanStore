import json
from threading import Thread
from urllib.request import Request, urlopen

from werkzeug.serving import make_server

from extensions import db
from models import Pedido, Producto


def test_catalogo_y_compra_por_http(app, pedido):
    server = make_server("127.0.0.1", 0, app)
    hilo = Thread(target=server.serve_forever, daemon=True)
    hilo.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        with urlopen(base + "/health", timeout=5) as respuesta:
            assert json.load(respuesta)["status"] == "ok"
        with urlopen(base + "/api/v1/productos", timeout=5) as respuesta:
            assert json.load(respuesta)["total"] == 5
        solicitud = Request(
            base + "/api/v1/pedidos",
            data=json.dumps(pedido).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(solicitud, timeout=5) as respuesta:
            assert respuesta.status == 201
            resultado = json.load(respuesta)
    finally:
        server.shutdown()
        hilo.join(timeout=5)
        server.server_close()
    with app.app_context():
        assert db.session.get(Pedido, resultado["id"]).total_centavos == 7000000
        assert db.session.get(Producto, 1).stock == 10

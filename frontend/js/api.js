const API_URL = (window.VULKANSTORE_API_URL || "").replace(/\/+$/, "");

export class ApiError extends Error {
  constructor(status, codigo, mensaje, datos) {
    super(mensaje);
    this.name = "ApiError";
    this.status = status;
    this.codigo = codigo;
    this.datos = datos || {};
  }
}

async function solicitar(ruta, opciones) {
  const config = opciones || {};
  const controlador = new AbortController();
  const temporizador = setTimeout(function () {
    controlador.abort();
  }, 15000);

  try {
    const cabeceras = Object.assign(
      { Accept: "application/json" },
      config.body ? { "Content-Type": "application/json" } : {},
      config.headers || {}
    );
    const respuesta = await fetch(API_URL + ruta, Object.assign({}, config, {
      signal: controlador.signal,
      headers: cabeceras,
    }));
    const texto = await respuesta.text();
    let datos = null;

    if (texto) {
      try {
        datos = JSON.parse(texto);
      } catch (error) {
        datos = null;
      }
    }

    if (!respuesta.ok) {
      const detalle = datos && datos.error ? datos.error : {};
      throw new ApiError(
        respuesta.status,
        detalle.codigo || "ERROR_API",
        detalle.mensaje || "No se pudo completar la solicitud.",
        detalle
      );
    }

    return datos;
  } catch (error) {
    if (error && error.name === "AbortError") {
      throw new ApiError(0, "TIEMPO_AGOTADO", "La solicitud tardó demasiado. Revisa tu conexión.");
    }
    if (error instanceof ApiError) {
      throw error;
    }
    throw new ApiError(0, "SIN_CONEXION", "No se pudo conectar con la tienda. Revisa tu conexión.");
  } finally {
    clearTimeout(temporizador);
  }
}

export const api = {
  catalogo: function () {
    return solicitar("/api/v1/productos");
  },
  crearPedido: function (pedido) {
    return solicitar("/api/v1/pedidos", {
      method: "POST",
      body: JSON.stringify(pedido),
    });
  },
  estadoPedido: function (id, clave) {
    return solicitar("/api/v1/pedidos/" + id + "/estado", {
      headers: { "X-Pedido-Clave": clave },
    });
  },
};

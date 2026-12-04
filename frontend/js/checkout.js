import { api, ApiError } from "./api.js";
import { carrito } from "./cart.js";
import { precioCOP } from "./format.js";
import { montarCabecera } from "./tienda.js";
import { anunciar, mostrarEstado, qs } from "./ui.js";

const PENDIENTE = "vulkanstore.checkout.pendiente.v1";
const BORRADOR = "vulkanstore.checkout.cliente.v1";
const ULTIMO = "vulkanstore.ultimoPedido";
const form = qs("#form-checkout");
const layout = qs(".checkout__layout");
const contenedorEstado = qs("#estado-checkout");
const resumenItems = qs("#resumen-items");
const resumenTotal = qs("#resumen-total");
const estadoEnvio = qs("#estado-envio");
const botonConfirmar = qs("#boton-confirmar");
const pendienteBloque = qs("#pendiente");
const pendienteTexto = qs("#pendiente-texto");
const botonReintentar = qs("#reintentar-pendiente");
const botonDescartar = qs("#descartar-pendiente");
let enviando = false;

montarCabecera();
iniciar();

async function iniciar() {
  if (carrito.items().length === 0) {
    mostrarVacio();
    return;
  }

  restaurarBorrador();
  renderResumen();

  try {
    const datos = await api.catalogo();
    const resultado = carrito.reconciliar(datos && datos.items ? datos.items : []);
    if (resultado.cambio) {
      renderResumen();
      anunciar("Actualizamos precios y stock antes de confirmar.", "info");
    }
    if (carrito.items().length === 0) {
      mostrarVacio();
      return;
    }
  } catch (error) {
    anunciar("No pudimos actualizar precios y stock. El servidor validará al confirmar.", "aviso");
  }

  revisarPendiente();
}

function mostrarVacio() {
  layout.hidden = true;
  mostrarEstado(contenedorEstado, "vacio", {
    titulo: "Tu carrito está vacío",
    mensaje: "Agrega productos antes de confirmar un pedido.",
    accion: { texto: "Ver catálogo", href: "index.html" },
  });
}

function renderResumen() {
  const items = carrito.items();
  resumenItems.replaceChildren();
  items.forEach(function (item) {
    const fila = document.createElement("li");
    const nombre = document.createElement("span");
    nombre.textContent = item.nombre + " × " + item.cantidad;
    const valor = document.createElement("span");
    valor.textContent = precioCOP(item.cantidad * item.precio_centavos);
    fila.append(nombre, valor);
    resumenItems.append(fila);
  });
  resumenTotal.textContent = precioCOP(carrito.subtotalCentavos());
}

function leerCliente() {
  return {
    nombre: form.elements.nombre.value.trim(),
    correo: form.elements.correo.value.trim(),
    telefono: form.elements.telefono.value.trim(),
  };
}

function guardarBorrador() {
  sessionStorage.setItem(BORRADOR, JSON.stringify(leerCliente()));
}

function restaurarBorrador() {
  try {
    const datos = JSON.parse(sessionStorage.getItem(BORRADOR) || "null");
    if (!datos) {
      return;
    }
    form.elements.nombre.value = datos.nombre || "";
    form.elements.correo.value = datos.correo || "";
    form.elements.telefono.value = datos.telefono || "";
  } catch (error) {
    return;
  }
}

function huellaLocal(cliente, items) {
  return JSON.stringify({
    cliente: cliente,
    items: items.slice().sort(function (a, b) {
      return a.producto_id - b.producto_id;
    }).map(function (item) {
      return {
        producto_id: item.producto_id,
        cantidad: item.cantidad,
        precio_centavos: item.precio_centavos,
      };
    }),
  });
}

function leerPendiente() {
  try {
    const datos = JSON.parse(localStorage.getItem(PENDIENTE) || "null");
    if (!datos || typeof datos.solicitud_id !== "string" || typeof datos.huella !== "string") {
      return null;
    }
    return datos;
  } catch (error) {
    return null;
  }
}

function guardarPendiente(solicitudId, huella) {
  localStorage.setItem(PENDIENTE, JSON.stringify({
    solicitud_id: solicitudId,
    huella: huella,
  }));
}

function nuevoUuid() {
  if (window.crypto && typeof window.crypto.randomUUID === "function") {
    return window.crypto.randomUUID();
  }
  const bytes = new Uint8Array(16);
  window.crypto.getRandomValues(bytes);
  bytes[6] = (bytes[6] & 0x0f) | 0x40;
  bytes[8] = (bytes[8] & 0x3f) | 0x80;
  const hex = Array.from(bytes).map(function (byte) {
    return byte.toString(16).padStart(2, "0");
  }).join("");
  return hex.slice(0, 8) + "-" + hex.slice(8, 12) + "-" + hex.slice(12, 16) + "-" + hex.slice(16, 20) + "-" + hex.slice(20);
}

function revisarPendiente() {
  const pendiente = leerPendiente();
  if (!pendiente || !pendienteBloque) {
    if (pendienteBloque) {
      pendienteBloque.hidden = true;
    }
    return;
  }
  const huella = huellaLocal(leerCliente(), carrito.items());
  if (pendiente.huella !== huella) {
    pendienteBloque.hidden = true;
    return;
  }
  pendienteTexto.textContent = "Hay una confirmación pendiente. Si ya enviaste el pedido, reintenta con el mismo intento para no duplicarlo.";
  pendienteBloque.hidden = false;
}

function validar(cliente) {
  const digitos = cliente.telefono.replace(/[^0-9]/g, "");
  const campos = [
    {
      elemento: form.elements.nombre,
      mensaje: "Escribe tu nombre completo.",
      valido: cliente.nombre.length >= 1 && cliente.nombre.length <= 120,
    },
    {
      elemento: form.elements.correo,
      mensaje: "Escribe un correo válido.",
      valido: cliente.correo.length <= 254 && /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(cliente.correo),
    },
    {
      elemento: form.elements.telefono,
      mensaje: "Escribe un teléfono de 7 a 15 dígitos.",
      valido: /^\+?[0-9 ()-]+$/.test(cliente.telefono) && cliente.telefono.length <= 25 && digitos.length >= 7 && digitos.length <= 15,
    },
  ];
  let primero = null;

  campos.forEach(function (campo) {
    campo.elemento.setCustomValidity(campo.valido ? "" : campo.mensaje);
    campo.elemento.setAttribute("aria-invalid", campo.valido ? "false" : "true");
    if (!campo.valido && !primero) {
      primero = campo.elemento;
    }
  });

  if (primero) {
    form.reportValidity();
    primero.focus();
    return false;
  }
  return true;
}

function finalizarCompra(respuesta) {
  localStorage.removeItem(PENDIENTE);
  sessionStorage.removeItem(BORRADOR);
  carrito.vaciar();
  localStorage.setItem(ULTIMO, JSON.stringify({
    id: respuesta.id,
    clave: respuesta.clave_consulta,
    creadoEn: Date.now(),
  }));
  localStorage.setItem("vulkanstore.pedido." + respuesta.id + ".clave", respuesta.clave_consulta);
  window.location.assign("pedido.html?id=" + respuesta.id);
}

function manejarError(error) {
  if (!(error instanceof ApiError)) {
    estadoEnvio.textContent = "Ocurrió un error inesperado.";
    anunciar("Ocurrió un error inesperado.", "error");
    return;
  }

  const productoId = error.datos && error.datos.producto_id;

  if (error.codigo === "PRECIO_CAMBIADO" && productoId) {
    carrito.actualizar(productoId, { precio_centavos: error.datos.precio_centavos });
    localStorage.removeItem(PENDIENTE);
    if (pendienteBloque) {
      pendienteBloque.hidden = true;
    }
    renderResumen();
    estadoEnvio.textContent = "El precio cambió. Revisa el resumen y confirma de nuevo.";
    anunciar("El precio de un producto cambió. Revisa el resumen.", "aviso");
    return;
  }

  if (error.codigo === "STOCK_INSUFICIENTE" && productoId) {
    const item = carrito.items().find(function (elemento) {
      return elemento.producto_id === productoId;
    });
    if (item) {
      if (error.datos.stock > 0) {
        carrito.actualizar(productoId, {
          stock: error.datos.stock,
          cantidad: Math.min(item.cantidad, error.datos.stock),
        });
      } else {
        carrito.quitar(productoId);
      }
    }
    localStorage.removeItem(PENDIENTE);
    if (pendienteBloque) {
      pendienteBloque.hidden = true;
    }
    renderResumen();
    if (carrito.items().length === 0) {
      mostrarVacio();
    }
    estadoEnvio.textContent = "El stock cambió. Revisa el carrito y confirma de nuevo.";
    anunciar("El stock de un producto cambió. Revisa el carrito.", "aviso");
    return;
  }

  if (error.codigo === "PRODUCTO_NO_DISPONIBLE" && productoId) {
    carrito.quitar(productoId);
    localStorage.removeItem(PENDIENTE);
    if (pendienteBloque) {
      pendienteBloque.hidden = true;
    }
    renderResumen();
    if (carrito.items().length === 0) {
      mostrarVacio();
    }
    estadoEnvio.textContent = "Un producto ya no está disponible. Revisa el carrito.";
    anunciar("Un producto ya no está disponible y se quitó del carrito.", "aviso");
    return;
  }

  if (error.codigo === "SOLICITUD_REUTILIZADA") {
    localStorage.removeItem(PENDIENTE);
    if (pendienteBloque) {
      pendienteBloque.hidden = true;
    }
    estadoEnvio.textContent = "El intento anterior ya no coincide. Revisa el carrito y confirma de nuevo.";
    anunciar("El intento anterior ya no coincide. Se generará uno nuevo.", "aviso");
    return;
  }

  if (error.status === 0 || error.status === 503 || error.status >= 500) {
    estadoEnvio.textContent = "No sabemos si el pedido se guardó. Reintenta con el mismo intento para evitar duplicados.";
    if (pendienteBloque) {
      pendienteTexto.textContent = "La confirmación es incierta. Reintenta con el mismo intento; no cambies el carrito ni tus datos.";
      pendienteBloque.hidden = false;
    }
    anunciar("No sabemos si el pedido se guardó. Reintenta con el mismo intento.", "error");
    return;
  }

  if (error.status === 422) {
    localStorage.removeItem(PENDIENTE);
    if (pendienteBloque) {
      pendienteBloque.hidden = true;
    }
    estadoEnvio.textContent = error.message;
    anunciar(error.message, "error");
    return;
  }

  estadoEnvio.textContent = error.message || "No se pudo confirmar el pedido.";
  anunciar(estadoEnvio.textContent, "error");
}

async function enviar(event) {
  event.preventDefault();
  if (enviando) {
    return;
  }

  const cliente = leerCliente();
  if (!validar(cliente)) {
    return;
  }

  const items = carrito.items();
  if (items.length === 0) {
    mostrarVacio();
    return;
  }

  const huella = huellaLocal(cliente, items);
  let pendiente = leerPendiente();
  if (!pendiente || pendiente.huella !== huella) {
    pendiente = {
      solicitud_id: nuevoUuid(),
      huella: huella,
    };
    guardarPendiente(pendiente.solicitud_id, pendiente.huella);
  }

  const payload = {
    solicitud_id: pendiente.solicitud_id,
    cliente: cliente,
    items: items.slice().sort(function (a, b) {
      return a.producto_id - b.producto_id;
    }).map(function (item) {
      return {
        producto_id: item.producto_id,
        cantidad: item.cantidad,
        precio_centavos: item.precio_centavos,
      };
    }),
  };

  enviando = true;
  botonConfirmar.disabled = true;
  botonConfirmar.setAttribute("aria-busy", "true");
  estadoEnvio.textContent = "Confirmando pedido...";

  try {
    const respuesta = await api.crearPedido(payload);
    finalizarCompra(respuesta);
  } catch (error) {
    manejarError(error);
  } finally {
    if (document.body.contains(botonConfirmar)) {
      enviando = false;
      botonConfirmar.disabled = false;
      botonConfirmar.removeAttribute("aria-busy");
    }
  }
}

form.addEventListener("input", function (event) {
  if (event.target && event.target.setCustomValidity) {
    event.target.setCustomValidity("");
    event.target.setAttribute("aria-invalid", "false");
  }
  guardarBorrador();
  revisarPendiente();
});

form.addEventListener("submit", enviar);

if (botonReintentar) {
  botonReintentar.addEventListener("click", function () {
    form.requestSubmit();
  });
}

if (botonDescartar) {
  botonDescartar.addEventListener("click", function () {
    if (!window.confirm("Si el pedido ya se guardó, descartar el intento puede crear un duplicado. ¿Descartar de todas formas?")) {
      return;
    }
    localStorage.removeItem(PENDIENTE);
    if (pendienteBloque) {
      pendienteBloque.hidden = true;
    }
    anunciar("Intento pendiente descartado. La próxima confirmación usará una clave nueva.", "aviso");
  });
}

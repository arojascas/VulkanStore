import { api, ApiError } from "./api.js";
import { etiquetaEstado, mensajeEstado } from "./format.js";
import { montarCabecera } from "./tienda.js";
import { anunciar, mostrarEstado, qs } from "./ui.js";

const parametros = new URLSearchParams(window.location.search);
const idInicial = Number(parametros.get("id"));
const titulo = qs("#titulo-pedido");
const subtitulo = qs("#subtitulo-pedido");
const detalle = qs("#detalle-pedido");
const consulta = qs("#consulta-pedido");
const contenedorEstado = qs("#estado-pedido");
const form = qs("#form-consulta");
const botonCopiar = qs("#copiar-clave");
let claveActual = "";

montarCabecera();

if (Number.isInteger(idInicial) && idInicial > 0) {
  const clave = localStorage.getItem("vulkanstore.pedido." + idInicial + ".clave") || claveUltimo(idInicial);
  if (clave) {
    consultar(idInicial, clave);
  } else {
    mostrarConsulta(idInicial);
  }
} else {
  mostrarConsulta();
}

function claveUltimo(id) {
  try {
    const ultimo = JSON.parse(localStorage.getItem("vulkanstore.ultimoPedido") || "null");
    return ultimo && ultimo.id === id ? ultimo.clave : "";
  } catch (error) {
    return "";
  }
}

async function consultar(id, clave) {
  mostrarEstado(contenedorEstado, "cargando", {
    titulo: "Consultando pedido",
    mensaje: "Un momento.",
  });
  detalle.hidden = true;

  try {
    const datos = await api.estadoPedido(id, clave);
    claveActual = clave;
    localStorage.setItem("vulkanstore.pedido." + id + ".clave", clave);
    mostrarDetalle(datos, clave);
    contenedorEstado.replaceChildren();
  } catch (error) {
    detalle.hidden = true;
    if (error instanceof ApiError && error.status === 404) {
      mostrarEstado(contenedorEstado, "error", {
        titulo: "No encontramos ese pedido",
        mensaje: "Revisa el número de pedido y la clave de consulta.",
        accion: { texto: "Intentar de nuevo", alHacerClic: function () { mostrarConsulta(id); } },
      });
    } else {
      mostrarEstado(contenedorEstado, "error", {
        titulo: "No pudimos consultar el pedido",
        mensaje: error.message || "Revisa tu conexión e inténtalo de nuevo.",
        accion: { texto: "Reintentar", alHacerClic: function () { consultar(id, clave); } },
      });
    }
    mostrarConsulta(id);
  }
}

function mostrarDetalle(datos, clave) {
  titulo.textContent = datos.estado === "listo_para_recoger" ? "Pedido listo para recoger" : "Pedido confirmado";
  subtitulo.textContent = mensajeEstado(datos.estado);
  qs("#pedido-id").textContent = "#" + datos.id;
  qs("#pedido-estado").textContent = etiquetaEstado(datos.estado);
  qs("#pedido-clave").textContent = clave;
  detalle.hidden = false;
  consulta.hidden = true;
  document.title = "Pedido #" + datos.id + " | VulkanStore";
}

function mostrarConsulta(id) {
  titulo.textContent = "Consulta tu pedido";
  subtitulo.textContent = "Ingresa el número y la clave que recibiste al confirmar.";
  detalle.hidden = true;
  consulta.hidden = false;
  if (id) {
    form.elements.id.value = String(id);
  }
  const campo = form.elements.id.value ? form.elements.clave : form.elements.id;
  if (campo) {
    campo.focus();
  }
}

form.addEventListener("submit", function (event) {
  event.preventDefault();
  const id = Number(form.elements.id.value);
  const clave = form.elements.clave.value.trim();
  const idValido = Number.isInteger(id) && id > 0;

  form.elements.id.setCustomValidity(idValido ? "" : "Escribe un número de pedido válido.");
  form.elements.clave.setCustomValidity(clave ? "" : "Escribe la clave de consulta.");

  if (!form.reportValidity()) {
    return;
  }
  consultar(id, clave);
});

if (botonCopiar) {
  botonCopiar.addEventListener("click", async function () {
    if (!claveActual) {
      return;
    }
    try {
      await navigator.clipboard.writeText(claveActual);
      anunciar("Clave copiada.", "exito");
    } catch (error) {
      const codigo = qs("#pedido-clave");
      const rango = document.createRange();
      rango.selectNodeContents(codigo);
      const seleccion = window.getSelection();
      seleccion.removeAllRanges();
      seleccion.addRange(rango);
      anunciar("Seleccionamos la clave. Cópiala manualmente.", "aviso");
    }
  });
}

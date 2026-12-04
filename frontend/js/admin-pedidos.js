import { api, ApiError } from "./api.js";
import { etiquetaEstado, precioCOP } from "./format.js";
import { conCsrf, manejarErrorSesion, requerirSesion } from "./admin-sesion.js";
import { abrirDialogo, cerrarDialogo, montarCabeceraAdmin, mostrarPermisoDenegado } from "./admin-comun.js";
import { anunciar, mostrarEstado, qs } from "./ui.js";

const LIMITE = 20;
const estadoContenedor = qs("#estado-pedidos");
const contenido = qs("#contenido-pedidos");
const paginacion = qs("#paginacion-pedidos");
const filtro = qs("#filtro-estado");
const dialogo = qs("#dialogo-pedido");
const detalle = qs("#detalle-pedido-contenido");
const tituloDialogo = qs("#titulo-dialogo-pedido");
const errorPedido = qs("#error-pedido");
const botonListo = qs("#marcar-listo");
let pagina = 1;
let pedidoActual = null;
let sesion = null;

iniciar();

async function iniciar() {
  try {
    sesion = await requerirSesion(["administrador", "bodega"]);
  } catch (error) {
    mostrarEstado(estadoContenedor, "error", {
      titulo: "No pudimos comprobar la sesión",
      mensaje: error.message || "Revisa tu conexión e inténtalo de nuevo.",
      accion: { texto: "Reintentar", alHacerClic: iniciar },
    });
    return;
  }

  if (!sesion) {
    return;
  }

  montarCabeceraAdmin(sesion);

  if (sesion.denegado) {
    mostrarPermisoDenegado(estadoContenedor, sesion.usuario);
    return;
  }

  filtro.addEventListener("change", function () {
    pagina = 1;
    cargar();
  });
  dialogo.querySelectorAll("[data-cerrar]").forEach(function (boton) {
    boton.addEventListener("click", function () {
      cerrarDialogo(dialogo);
    });
  });
  botonListo.addEventListener("click", marcarListo);
  cargar();
}

async function cargar() {
  mostrarEstado(estadoContenedor, "cargando", {
    titulo: "Cargando pedidos",
    mensaje: "Un momento.",
  });
  contenido.replaceChildren();
  paginacion.replaceChildren();

  try {
    const datos = await api.adminPedidos(pagina, LIMITE, filtro.value || null);
    estadoContenedor.replaceChildren();

    if (!datos.items.length) {
      const opciones = {
        titulo: "No hay pedidos para este filtro",
        mensaje: filtro.value ? "Prueba con otro estado o vuelve a ver todos." : "Cuando llegue un pedido, aparecerá aquí.",
      };
      if (filtro.value) {
        opciones.accion = {
          texto: "Ver todos",
          alHacerClic: function () {
            filtro.value = "";
            pagina = 1;
            cargar();
          },
        };
      }
      mostrarEstado(contenido, "vacio", opciones);
      return;
    }

    contenido.append(tabla(datos.items));
    renderPaginacion(datos);
  } catch (error) {
    if (manejarErrorSesion(error)) {
      return;
    }
    mostrarEstado(estadoContenedor, "error", {
      titulo: "No pudimos cargar los pedidos",
      mensaje: error.message || "Revisa tu conexión e inténtalo de nuevo.",
      accion: { texto: "Reintentar", alHacerClic: cargar },
    });
  }
}

function tabla(pedidos) {
  const contenedor = document.createElement("div");
  contenedor.className = "tabla-contenedor";
  const table = document.createElement("table");
  table.className = "tabla";
  const caption = document.createElement("caption");
  caption.textContent = "Pedidos recibidos, más recientes primero.";

  const thead = document.createElement("thead");
  const fila = document.createElement("tr");
  ["Pedido", "Cliente", "Total", "Estado", "Acciones"].forEach(function (texto) {
    const th = document.createElement("th");
    th.scope = "col";
    th.textContent = texto;
    fila.append(th);
  });
  thead.append(fila);

  const tbody = document.createElement("tbody");
  pedidos.forEach(function (pedido) {
    tbody.append(filaPedido(pedido));
  });

  table.append(caption, thead, tbody);
  contenedor.append(table);
  return contenedor;
}

function filaPedido(pedido) {
  const fila = document.createElement("tr");

  const id = document.createElement("td");
  id.className = "tabla__numero";
  id.textContent = "#" + pedido.id;

  const cliente = document.createElement("td");
  const nombre = document.createElement("strong");
  nombre.textContent = pedido.cliente.nombre;
  const correo = document.createElement("span");
  correo.className = "tabla__secundario";
  correo.textContent = pedido.cliente.correo;
  cliente.append(nombre, document.createElement("br"), correo);

  const total = document.createElement("td");
  total.className = "tabla__numero";
  total.textContent = precioCOP(pedido.total_centavos);

  const estado = document.createElement("td");
  const badge = document.createElement("span");
  badge.className = "estado-badge " + (pedido.estado === "listo_para_recoger" ? "estado-badge--listo" : "estado-badge--confirmado");
  badge.textContent = etiquetaEstado(pedido.estado);
  estado.append(badge);

  const acciones = document.createElement("td");
  acciones.className = "tabla__acciones";
  const ver = document.createElement("button");
  ver.type = "button";
  ver.className = "boton boton--secundario";
  ver.id = "detalle-" + pedido.id;
  ver.textContent = "Ver detalle";
  ver.addEventListener("click", function () {
    abrirPedido(pedido.id, ver);
  });
  acciones.append(ver);

  fila.append(id, cliente, total, estado, acciones);
  return fila;
}

async function abrirPedido(id, disparador) {
  pedidoActual = null;
  errorPedido.textContent = "";
  tituloDialogo.textContent = "Pedido #" + id;
  botonListo.hidden = true;
  detalle.replaceChildren();
  const cargando = document.createElement("p");
  cargando.textContent = "Cargando pedido...";
  detalle.append(cargando);
  abrirDialogo(dialogo, disparador);

  try {
    const pedido = await api.adminPedido(id);
    renderDetalle(pedido);
  } catch (error) {
    if (manejarErrorSesion(error)) {
      return;
    }
    detalle.replaceChildren();
    const mensaje = document.createElement("p");
    mensaje.className = "campo__error";
    mensaje.textContent = error.message || "No se pudo cargar el pedido.";
    detalle.append(mensaje);
  }
}

function renderDetalle(pedido) {
  pedidoActual = pedido;
  errorPedido.textContent = "";
  detalle.replaceChildren();

  const bloque = document.createElement("div");
  bloque.className = "detalle-pedido";

  const datos = document.createElement("dl");
  datos.className = "detalle-pedido__datos";
  [
    ["Cliente", pedido.cliente.nombre],
    ["Correo", pedido.cliente.correo],
    ["Teléfono", pedido.cliente.telefono],
    ["Estado", etiquetaEstado(pedido.estado)],
    ["Total", precioCOP(pedido.total_centavos)],
  ].forEach(function (par) {
    const dato = document.createElement("div");
    dato.className = "detalle-pedido__dato";
    const termino = document.createElement("dt");
    termino.textContent = par[0];
    const definicion = document.createElement("dd");
    definicion.textContent = par[1];
    dato.append(termino, definicion);
    datos.append(dato);
  });

  const tituloItems = document.createElement("h3");
  tituloItems.textContent = "Productos";
  const items = document.createElement("ul");
  items.className = "detalle-pedido__items";
  pedido.items.forEach(function (item) {
    const fila = document.createElement("li");
    const descripcion = document.createElement("span");
    descripcion.textContent = item.nombre + " × " + item.cantidad;
    const subtotal = document.createElement("span");
    subtotal.textContent = precioCOP(item.subtotal_centavos);
    fila.append(descripcion, subtotal);
    items.append(fila);
  });

  bloque.append(datos, tituloItems, items);
  detalle.append(bloque);
  botonListo.hidden = pedido.estado !== "confirmado";
}

async function marcarListo() {
  if (!pedidoActual) {
    return;
  }
  botonListo.disabled = true;
  botonListo.setAttribute("aria-busy", "true");
  errorPedido.textContent = "";

  try {
    await conCsrf(function (token) {
      return api.adminPedidoEstado(pedidoActual.id, "listo_para_recoger", token);
    });
    cerrarDialogo(dialogo);
    anunciar("Pedido #" + pedidoActual.id + " marcado listo para recoger.", "exito");
    cargar();
  } catch (error) {
    if (manejarErrorSesion(error)) {
      return;
    }
    if (error instanceof ApiError && error.codigo === "TRANSICION_INVALIDA") {
      cerrarDialogo(dialogo);
      anunciar("El pedido ya no está confirmado. Recargamos la lista.", "aviso");
      cargar();
      return;
    }
    errorPedido.textContent = error.message || "No se pudo cambiar el estado del pedido.";
  } finally {
    if (document.body.contains(botonListo)) {
      botonListo.disabled = false;
      botonListo.removeAttribute("aria-busy");
    }
  }
}

function renderPaginacion(datos) {
  paginacion.replaceChildren();
  const totalPaginas = Math.max(1, Math.ceil(datos.total / LIMITE));
  const texto = document.createElement("p");
  texto.textContent = datos.total + (datos.total === 1 ? " pedido" : " pedidos") + ". Página " + datos.pagina + " de " + totalPaginas + ".";
  const botones = document.createElement("div");
  botones.className = "paginacion__botones";

  const anterior = document.createElement("button");
  anterior.type = "button";
  anterior.className = "boton boton--secundario";
  anterior.textContent = "Anterior";
  anterior.disabled = datos.pagina <= 1;
  anterior.addEventListener("click", function () {
    pagina = datos.pagina - 1;
    cargar();
  });

  const siguiente = document.createElement("button");
  siguiente.type = "button";
  siguiente.className = "boton boton--secundario";
  siguiente.textContent = "Siguiente";
  siguiente.disabled = datos.pagina >= totalPaginas;
  siguiente.addEventListener("click", function () {
    pagina = datos.pagina + 1;
    cargar();
  });

  botones.append(anterior, siguiente);
  paginacion.append(texto, botones);
}

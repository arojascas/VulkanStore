import { api } from "./api.js";
import { carrito } from "./cart.js";
import { precioCOP } from "./format.js";
import { montarCabecera } from "./tienda.js";
import { anunciar, mostrarEstado, qs } from "./ui.js";

const lista = qs("#lista-carrito");
const layout = qs(".carrito__layout");
const contenedorEstado = qs("#estado-carrito");
const total = qs("#total-carrito");

montarCabecera();
render();
reconciliar();

function render() {
  const items = carrito.items();
  if (items.length === 0) {
    layout.hidden = true;
    mostrarEstado(contenedorEstado, "vacio", {
      titulo: "Tu carrito está vacío",
      mensaje: "Agrega productos del catálogo para empezar.",
      accion: { texto: "Ver catálogo", href: "index.html" },
    });
    return;
  }

  contenedorEstado.replaceChildren();
  layout.hidden = false;
  lista.replaceChildren();
  items.forEach(function (item) {
    lista.append(linea(item));
  });
  total.textContent = precioCOP(carrito.subtotalCentavos());
}

function linea(item) {
  const articulo = document.createElement("article");
  articulo.className = "linea-carrito";

  const imagen = document.createElement("img");
  imagen.src = item.imagen_url;
  imagen.alt = item.nombre;
  imagen.width = 96;
  imagen.height = 120;
  imagen.addEventListener("error", function () {
    imagen.hidden = true;
  });

  const cuerpo = document.createElement("div");
  cuerpo.className = "linea-carrito__cuerpo";

  const nombre = document.createElement("h2");
  nombre.textContent = item.nombre;

  const precio = document.createElement("p");
  precio.className = "linea-carrito__precio";
  precio.textContent = precioCOP(item.precio_centavos) + " por unidad";

  const cantidad = document.createElement("div");
  cantidad.className = "cantidad";

  const menos = document.createElement("button");
  menos.type = "button";
  menos.className = "cantidad__boton";
  menos.textContent = "−";
  menos.dataset.accion = "menos";
  menos.dataset.id = String(item.producto_id);
  menos.setAttribute("aria-label", "Quitar una unidad de " + item.nombre);
  menos.disabled = item.cantidad <= 1;
  menos.addEventListener("click", function () {
    cambiar(item.producto_id, -1);
  });

  const valor = document.createElement("span");
  valor.className = "cantidad__valor";
  valor.textContent = String(item.cantidad);
  valor.setAttribute("aria-live", "polite");

  const mas = document.createElement("button");
  mas.type = "button";
  mas.className = "cantidad__boton";
  mas.textContent = "+";
  mas.dataset.accion = "mas";
  mas.dataset.id = String(item.producto_id);
  mas.setAttribute("aria-label", "Agregar una unidad de " + item.nombre);
  mas.disabled = item.cantidad >= item.stock;
  mas.addEventListener("click", function () {
    cambiar(item.producto_id, 1);
  });

  cantidad.append(menos, valor, mas);
  cuerpo.append(nombre, precio, cantidad);

  const subtotalLinea = document.createElement("p");
  subtotalLinea.className = "linea-carrito__subtotal";
  subtotalLinea.textContent = precioCOP(item.cantidad * item.precio_centavos);

  const quitar = document.createElement("button");
  quitar.type = "button";
  quitar.className = "boton-texto";
  quitar.textContent = "Quitar";
  quitar.setAttribute("aria-label", "Quitar " + item.nombre + " del carrito");
  quitar.addEventListener("click", function () {
    carrito.quitar(item.producto_id);
    render();
    anunciar(item.nombre + " se quitó del carrito.", "info");
  });

  articulo.append(imagen, cuerpo, subtotalLinea, quitar);
  return articulo;
}

function cambiar(id, delta) {
  const item = carrito.items().find(function (elemento) {
    return elemento.producto_id === id;
  });
  if (!item) {
    return;
  }

  carrito.cambiarCantidad(id, item.cantidad + delta);
  render();

  const selector = '[data-accion="' + (delta > 0 ? "mas" : "menos") + '"][data-id="' + id + '"]';
  const mismo = qs(selector);
  if (mismo && !mismo.disabled) {
    mismo.focus();
    return;
  }
  const opuesto = qs('[data-accion="' + (delta > 0 ? "menos" : "mas") + '"][data-id="' + id + '"]');
  if (opuesto && !opuesto.disabled) {
    opuesto.focus();
  }
}

async function reconciliar() {
  if (carrito.items().length === 0) {
    return;
  }
  try {
    const datos = await api.catalogo();
    const resultado = carrito.reconciliar(datos && datos.items ? datos.items : []);
    if (resultado.cambio) {
      render();
      anunciar("Actualizamos precios y stock del carrito.", "info");
    }
  } catch (error) {
    anunciar("No pudimos actualizar precios y stock. El servidor validará al confirmar.", "aviso");
  }
}

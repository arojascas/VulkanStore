import { api } from "./api.js";
import { carrito } from "./cart.js";
import { precioCOP } from "./format.js";
import { montarCabecera } from "./tienda.js";
import { anunciar, esqueletos, mostrarEstado, qs } from "./ui.js";

const grilla = qs("#grilla-productos");
const contenedorEstado = qs("#estado-catalogo");

montarCabecera();
cargar();

async function cargar() {
  contenedorEstado.replaceChildren();
  grilla.setAttribute("aria-busy", "true");
  esqueletos(grilla, 6);

  try {
    const datos = await api.catalogo();
    const productos = datos && Array.isArray(datos.items) ? datos.items : [];
    grilla.setAttribute("aria-busy", "false");

    if (productos.length === 0) {
      grilla.replaceChildren();
      mostrarEstado(grilla, "vacio", {
        titulo: "No hay productos disponibles",
        mensaje: "Vuelve a intentarlo más tarde.",
        accion: { texto: "Reintentar", alHacerClic: cargar },
      });
      return;
    }

    grilla.replaceChildren();
    productos.forEach(function (producto, indice) {
      grilla.append(tarjeta(producto, indice === 0));
    });

    const resultado = carrito.reconciliar(productos);
    if (resultado.cambio) {
      anunciar("Actualizamos tu carrito con los precios y el stock más recientes.", "info");
    }
  } catch (error) {
    grilla.setAttribute("aria-busy", "false");
    grilla.replaceChildren();
    mostrarEstado(grilla, "error", {
      titulo: "No pudimos cargar el catálogo",
      mensaje: error.message || "Revisa tu conexión e inténtalo de nuevo.",
      accion: { texto: "Reintentar", alHacerClic: cargar },
    });
  }
}

function tarjeta(producto, destacado) {
  const articulo = document.createElement("article");
  articulo.className = "producto" + (destacado ? " producto--destacado" : "");

  const figura = document.createElement("figure");
  figura.className = "producto__figura";
  const imagen = document.createElement("img");
  imagen.src = producto.imagen_url;
  imagen.alt = producto.nombre;
  imagen.width = 400;
  imagen.height = 500;
  imagen.loading = "lazy";
  imagen.addEventListener("error", function () {
    imagen.hidden = true;
    figura.classList.add("producto__figura--sin-imagen");
    figura.dataset.inicial = producto.nombre.charAt(0);
  });
  figura.append(imagen);

  const cuerpo = document.createElement("div");
  cuerpo.className = "producto__cuerpo";

  const nombre = document.createElement("h3");
  nombre.textContent = producto.nombre;

  const descripcion = document.createElement("p");
  descripcion.className = "producto__descripcion";
  descripcion.textContent = producto.descripcion;

  const pie = document.createElement("div");
  pie.className = "producto__pie";

  const precio = document.createElement("p");
  precio.className = "producto__precio";
  precio.textContent = precioCOP(producto.precio_centavos);

  const stock = document.createElement("p");
  stock.className = "producto__stock" + (producto.stock === 0 ? " producto__stock--agotado" : "");
  if (producto.stock === 0) {
    stock.textContent = "Agotado";
  } else if (producto.stock <= 3) {
    stock.textContent = "Últimas " + producto.stock + " unidades";
  } else {
    stock.textContent = "Disponible";
  }

  const boton = document.createElement("button");
  boton.type = "button";
  boton.className = "boton boton--producto";
  boton.textContent = producto.stock === 0 ? "No disponible" : "Agregar al carrito";
  boton.disabled = producto.stock === 0;

  if (producto.stock > 0) {
    boton.addEventListener("click", function () {
      const antes = carrito.totalUnidades();
      carrito.agregar(producto, 1);
      const despues = carrito.totalUnidades();
      if (despues > antes) {
        anunciar(producto.nombre + " se agregó al carrito.", "exito");
      } else {
        anunciar("Ya tienes el máximo disponible de este producto.", "aviso");
      }
    });
  }

  pie.append(precio, stock, boton);
  cuerpo.append(nombre, descripcion, pie);
  articulo.append(figura, cuerpo);
  return articulo;
}

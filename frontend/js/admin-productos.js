import { api, ApiError } from "./api.js";
import { precioCOP } from "./format.js";
import { conCsrf, manejarErrorSesion, requerirSesion } from "./admin-sesion.js";
import { abrirDialogo, cerrarDialogo, montarCabeceraAdmin, mostrarPermisoDenegado } from "./admin-comun.js";
import { anunciar, mostrarEstado, qs } from "./ui.js";

const LIMITE = 20;
const estadoContenedor = qs("#estado-productos");
const contenido = qs("#contenido-productos");
const paginacion = qs("#paginacion-productos");
const dialogo = qs("#dialogo-producto");
const form = qs("#form-producto");
const errorForm = qs("#error-producto");
const botonNuevo = qs("#nuevo-producto");
let pagina = 1;
let modo = "crear";
let productoActual = null;
let sesion = null;

iniciar();

async function iniciar() {
  try {
    sesion = await requerirSesion(["administrador"]);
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
    botonNuevo.hidden = true;
    mostrarPermisoDenegado(estadoContenedor, sesion.usuario);
    return;
  }

  botonNuevo.addEventListener("click", function () {
    abrirFormulario(null, botonNuevo);
  });
  form.addEventListener("submit", guardar);
  dialogo.querySelectorAll("[data-cerrar]").forEach(function (boton) {
    boton.addEventListener("click", function () {
      cerrarDialogo(dialogo);
    });
  });
  cargar();
}

async function cargar() {
  mostrarEstado(estadoContenedor, "cargando", {
    titulo: "Cargando productos",
    mensaje: "Un momento.",
  });
  contenido.replaceChildren();
  paginacion.replaceChildren();

  try {
    const datos = await api.adminProductos(pagina, LIMITE);
    estadoContenedor.replaceChildren();

    if (!datos.items.length) {
      mostrarEstado(contenido, "vacio", {
        titulo: "Aún no hay productos",
        mensaje: "Crea el primero para que aparezca en el catálogo.",
        accion: {
          texto: "Crear producto",
          alHacerClic: function () { abrirFormulario(null, botonNuevo); },
        },
      });
      return;
    }

    contenido.append(tabla(datos.items));
    renderPaginacion(datos);
  } catch (error) {
    if (manejarErrorSesion(error)) {
      return;
    }
    mostrarEstado(estadoContenedor, "error", {
      titulo: "No pudimos cargar los productos",
      mensaje: error.message || "Revisa tu conexión e inténtalo de nuevo.",
      accion: { texto: "Reintentar", alHacerClic: cargar },
    });
  }
}

function tabla(productos) {
  const contenedor = document.createElement("div");
  contenedor.className = "tabla-contenedor";
  const table = document.createElement("table");
  table.className = "tabla";
  const caption = document.createElement("caption");
  caption.textContent = "Productos registrados. La versión evita sobrescribir cambios recientes.";

  const thead = document.createElement("thead");
  const fila = document.createElement("tr");
  ["ID", "Producto", "Precio", "Stock", "Estado", "Versión", "Acciones"].forEach(function (texto) {
    const th = document.createElement("th");
    th.scope = "col";
    th.textContent = texto;
    fila.append(th);
  });
  thead.append(fila);

  const tbody = document.createElement("tbody");
  productos.forEach(function (producto) {
    tbody.append(filaProducto(producto));
  });

  table.append(caption, thead, tbody);
  contenedor.append(table);
  return contenedor;
}

function filaProducto(producto) {
  const fila = document.createElement("tr");

  const id = document.createElement("td");
  id.className = "tabla__numero";
  id.textContent = String(producto.id);

  const nombre = document.createElement("td");
  const titulo = document.createElement("strong");
  titulo.textContent = producto.nombre;
  const descripcion = document.createElement("span");
  descripcion.className = "tabla__secundario";
  descripcion.textContent = producto.descripcion.length > 90 ? producto.descripcion.slice(0, 90) + "..." : producto.descripcion;
  nombre.append(titulo, document.createElement("br"), descripcion);

  const precio = document.createElement("td");
  precio.className = "tabla__numero";
  precio.textContent = precioCOP(producto.precio_centavos);

  const stock = document.createElement("td");
  stock.className = "tabla__numero";
  stock.textContent = String(producto.stock);

  const estado = document.createElement("td");
  const badge = document.createElement("span");
  badge.className = "estado-badge " + (producto.activo ? "estado-badge--activo" : "estado-badge--inactivo");
  badge.textContent = producto.activo ? "Activo" : "Inactivo";
  estado.append(badge);

  const version = document.createElement("td");
  version.className = "tabla__numero";
  version.textContent = String(producto.version);

  const acciones = document.createElement("td");
  acciones.className = "tabla__acciones";

  const editar = document.createElement("button");
  editar.type = "button";
  editar.className = "boton boton--secundario";
  editar.id = "editar-" + producto.id;
  editar.textContent = "Editar";
  editar.addEventListener("click", function () {
    abrirFormulario(producto, editar);
  });

  const cambiar = document.createElement("button");
  cambiar.type = "button";
  cambiar.className = "boton boton--secundario" + (producto.activo ? " boton--peligro" : "");
  cambiar.id = "estado-" + producto.id;
  cambiar.textContent = producto.activo ? "Desactivar" : "Activar";
  cambiar.addEventListener("click", function () {
    cambiarEstado(producto, cambiar);
  });

  acciones.append(editar, cambiar);
  fila.append(id, nombre, precio, stock, estado, version, acciones);
  return fila;
}

function abrirFormulario(producto, disparador) {
  modo = producto ? "editar" : "crear";
  productoActual = producto;
  errorForm.textContent = "";
  form.reset();
  form.elements.nombre.value = producto ? producto.nombre : "";
  form.elements.descripcion.value = producto ? producto.descripcion : "";
  form.elements.precio_cop.value = producto ? String(producto.precio_centavos / 100) : "";
  form.elements.stock.value = producto ? String(producto.stock) : "";
  form.elements.imagen_url.value = producto ? producto.imagen_url : "";
  form.elements.activo.checked = producto ? producto.activo : true;
  qs("#titulo-dialogo-producto").textContent = producto ? "Editar producto" : "Nuevo producto";
  qs("#guardar-producto").textContent = producto ? "Guardar cambios" : "Crear producto";
  abrirDialogo(dialogo, disparador);
  form.elements.nombre.focus();
}

async function guardar(event) {
  event.preventDefault();
  errorForm.textContent = "";
  const nombre = form.elements.nombre.value.trim();
  const descripcion = form.elements.descripcion.value.trim();
  const precioTexto = form.elements.precio_cop.value.trim();
  const stockTexto = form.elements.stock.value.trim();
  const imagen = form.elements.imagen_url.value.trim();

  if (!nombre || nombre.length > 120) {
    errorForm.textContent = "El nombre es obligatorio y debe tener máximo 120 caracteres.";
    return;
  }
  if (descripcion.length > 2000) {
    errorForm.textContent = "La descripción debe tener máximo 2000 caracteres.";
    return;
  }
  if (!precioTexto) {
    errorForm.textContent = "Escribe el precio en COP.";
    return;
  }
  const precioCop = Number(precioTexto);
  if (!Number.isInteger(precioCop) || precioCop < 0) {
    errorForm.textContent = "El precio debe ser un entero no negativo en COP.";
    return;
  }
  if (!stockTexto) {
    errorForm.textContent = "Escribe el stock.";
    return;
  }
  const stock = Number(stockTexto);
  if (!Number.isInteger(stock) || stock < 0 || stock > 2147483647) {
    errorForm.textContent = "El stock debe ser un entero entre 0 y 2147483647.";
    return;
  }
  if (!imagen) {
    errorForm.textContent = "La imagen es obligatoria.";
    return;
  }

  const datos = {
    nombre: nombre,
    descripcion: descripcion,
    precio_centavos: Math.round(precioCop * 100),
    moneda: "COP",
    imagen_url: imagen,
    stock: stock,
    activo: form.elements.activo.checked,
  };
  if (modo === "editar") {
    datos.version = productoActual.version;
  }

  const boton = qs("#guardar-producto");
  boton.disabled = true;
  boton.setAttribute("aria-busy", "true");

  try {
    if (modo === "editar") {
      await conCsrf(function (token) {
        return api.adminProductoEditar(productoActual.id, datos, token);
      });
    } else {
      await conCsrf(function (token) {
        return api.adminProductoCrear(datos, token);
      });
    }
    cerrarDialogo(dialogo);
    anunciar(modo === "editar" ? "Producto actualizado." : "Producto creado.", "exito");
    cargar();
  } catch (error) {
    if (manejarErrorSesion(error)) {
      return;
    }
    if (error instanceof ApiError && error.codigo === "PRODUCTO_MODIFICADO") {
      cerrarDialogo(dialogo);
      anunciar("El producto cambió mientras editabas. Recargamos la lista.", "aviso");
      cargar();
      return;
    }
    errorForm.textContent = error.message || "No se pudo guardar el producto.";
  } finally {
    if (document.body.contains(boton)) {
      boton.disabled = false;
      boton.removeAttribute("aria-busy");
    }
  }
}

async function cambiarEstado(producto, disparador) {
  const accion = producto.activo ? "desactivar" : "activar";
  if (!window.confirm("¿Seguro que quieres " + accion + " " + producto.nombre + "?")) {
    return;
  }
  disparador.disabled = true;
  try {
    await conCsrf(function (token) {
      return api.adminProductoEditar(producto.id, { version: producto.version, activo: !producto.activo }, token);
    });
    anunciar("Producto " + (producto.activo ? "desactivado" : "activado") + ".", "exito");
    cargar();
  } catch (error) {
    if (manejarErrorSesion(error)) {
      return;
    }
    if (error instanceof ApiError && error.codigo === "PRODUCTO_MODIFICADO") {
      anunciar("El producto cambió. Recargamos la lista.", "aviso");
      cargar();
      return;
    }
    anunciar(error.message || "No se pudo cambiar el estado.", "error");
  } finally {
    if (document.body.contains(disparador)) {
      disparador.disabled = false;
    }
  }
}

function renderPaginacion(datos) {
  paginacion.replaceChildren();
  const totalPaginas = Math.max(1, Math.ceil(datos.total / LIMITE));
  const texto = document.createElement("p");
  texto.textContent = datos.total + (datos.total === 1 ? " producto" : " productos") + ". Página " + datos.pagina + " de " + totalPaginas + ".";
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

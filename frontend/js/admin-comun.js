import { cerrarSesion } from "./admin-sesion.js";
import { qs } from "./ui.js";

export function montarCabeceraAdmin(datos) {
  const nav = qs("#admin-nav");
  const sesion = qs("#admin-sesion");
  const pagina = document.body.dataset.pagina || "";

  if (nav) {
    nav.replaceChildren();
    if (datos.usuario.rol === "administrador") {
      nav.append(enlace("productos.html", "Productos", pagina === "productos"));
    }
    nav.append(enlace("pedidos.html", "Pedidos", pagina === "pedidos"));
    nav.append(enlace("../index.html", "Ver tienda", false));
  }

  if (sesion) {
    sesion.replaceChildren();
    const rol = document.createElement("span");
    rol.className = "admin-rol";
    rol.textContent = datos.usuario.rol === "administrador" ? "Administrador" : "Bodega";
    const boton = document.createElement("button");
    boton.type = "button";
    boton.className = "boton boton--claro";
    boton.textContent = "Cerrar sesión";
    boton.addEventListener("click", function () {
      cerrarSesion();
    });
    sesion.append(rol, boton);
  }
}

function enlace(href, texto, actual) {
  const a = document.createElement("a");
  a.href = href;
  a.textContent = texto;
  if (actual) {
    a.setAttribute("aria-current", "page");
  }
  return a;
}

export function mostrarPermisoDenegado(contenedor, usuario) {
  const destino = usuario.rol === "administrador" ? "productos.html" : "pedidos.html";
  const nombreDestino = usuario.rol === "administrador" ? "Productos" : "Pedidos";
  contenedor.replaceChildren();
  const bloque = document.createElement("section");
  bloque.className = "estado estado--error";
  const titulo = document.createElement("h2");
  titulo.textContent = "No tienes permiso para esta página";
  const mensaje = document.createElement("p");
  mensaje.textContent = "Tu cuenta tiene el rol " + usuario.rol + ". Puedes continuar en " + nombreDestino + ".";
  const enlaceDestino = document.createElement("a");
  enlaceDestino.className = "boton";
  enlaceDestino.href = destino;
  enlaceDestino.textContent = "Ir a " + nombreDestino;
  bloque.append(titulo, mensaje, enlaceDestino);
  contenedor.append(bloque);
}

export function abrirDialogo(dialogo, disparador) {
  if (disparador) {
    dialogo.dataset.disparador = disparador.id || "";
  }
  if (!dialogo.dataset.cierreConfigurado) {
    dialogo.addEventListener("close", function () {
      const id = dialogo.dataset.disparador;
      if (id) {
        const elemento = document.getElementById(id);
        if (elemento) {
          elemento.focus();
        }
      }
    });
    dialogo.dataset.cierreConfigurado = "true";
  }
  dialogo.showModal();
}

export function cerrarDialogo(dialogo) {
  dialogo.close();
}

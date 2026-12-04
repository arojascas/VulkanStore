export function qs(selector, raiz) {
  return (raiz || document).querySelector(selector);
}

export function qsa(selector, raiz) {
  return Array.from((raiz || document).querySelectorAll(selector));
}

let contadorAvisos = 0;

export function anunciar(mensaje, tipo) {
  const region = qs("#avisos");
  if (!region) {
    return;
  }
  const aviso = document.createElement("p");
  aviso.className = "aviso aviso--" + (tipo || "info");
  aviso.id = "aviso-" + (++contadorAvisos);
  aviso.textContent = mensaje;
  region.append(aviso);
  setTimeout(function () {
    aviso.remove();
  }, tipo === "error" ? 8000 : 5000);
}

export function mostrarEstado(contenedor, tipo, opciones) {
  const datos = opciones || {};
  contenedor.replaceChildren();
  const bloque = document.createElement("section");
  bloque.className = "estado estado--" + tipo;

  if (tipo === "cargando") {
    bloque.setAttribute("aria-busy", "true");
  }

  const titulo = document.createElement("h2");
  titulo.textContent = datos.titulo || "";
  bloque.append(titulo);

  if (datos.mensaje) {
    const mensaje = document.createElement("p");
    mensaje.textContent = datos.mensaje;
    bloque.append(mensaje);
  }

  if (datos.accion) {
    if (datos.accion.href) {
      const enlace = document.createElement("a");
      enlace.className = "boton";
      enlace.href = datos.accion.href;
      enlace.textContent = datos.accion.texto;
      bloque.append(enlace);
    } else {
      const boton = document.createElement("button");
      boton.type = "button";
      boton.className = "boton";
      boton.textContent = datos.accion.texto;
      boton.addEventListener("click", datos.accion.alHacerClic);
      bloque.append(boton);
    }
  }

  contenedor.append(bloque);
}

export function esqueletos(contenedor, cantidad) {
  contenedor.replaceChildren();
  const total = cantidad || 6;
  for (let i = 0; i < total; i += 1) {
    const articulo = document.createElement("article");
    articulo.className = "producto producto--esqueleto";
    articulo.setAttribute("aria-hidden", "true");
    articulo.innerHTML = '<div class="esqueleto esqueleto--imagen"></div><div class="producto__cuerpo"><div class="esqueleto esqueleto--linea"></div><div class="esqueleto esqueleto--linea esqueleto--corta"></div><div class="esqueleto esqueleto--boton"></div></div>';
    contenedor.append(articulo);
  }
  const mensaje = document.createElement("p");
  mensaje.className = "sr-only";
  mensaje.textContent = "Cargando catálogo.";
  contenedor.append(mensaje);
}

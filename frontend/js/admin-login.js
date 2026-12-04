import { api } from "./api.js";
import { iniciarSesion, redirigirPorRol } from "./admin-sesion.js";
import { qs } from "./ui.js";

const form = qs("#form-login");
const error = qs("#login-error");
const boton = qs("#login-boton");
const motivo = new URLSearchParams(window.location.search).get("motivo");

iniciar();

async function iniciar() {
  if (motivo === "sesion") {
    error.textContent = "Tu sesión expiró. Inicia sesión de nuevo.";
  } else if (motivo === "salida") {
    error.textContent = "Sesión cerrada.";
    error.classList.add("login-admin__error--info");
  }

  try {
    const datos = await api.sesion();
    if (datos.usuario) {
      redirigirPorRol(datos.usuario.rol);
    }
  } catch (errorApi) {
    error.textContent = errorApi.message || "No se pudo comprobar la sesión.";
  }
}

form.addEventListener("submit", async function (event) {
  event.preventDefault();
  error.textContent = "";
  error.classList.remove("login-admin__error--info");
  const usuario = form.elements.usuario.value.trim();
  const contrasena = form.elements.contrasena.value;

  if (!usuario || !contrasena) {
    error.textContent = "Escribe usuario y contraseña.";
    return;
  }

  boton.disabled = true;
  boton.setAttribute("aria-busy", "true");

  try {
    const datos = await iniciarSesion(usuario, contrasena);
    redirigirPorRol(datos.usuario.rol);
  } catch (errorApi) {
    error.textContent = errorApi.message || "No se pudo iniciar sesión.";
  } finally {
    if (document.body.contains(boton)) {
      boton.disabled = false;
      boton.removeAttribute("aria-busy");
    }
  }
});

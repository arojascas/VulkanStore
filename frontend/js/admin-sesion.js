import { api, ApiError } from "./api.js";

let csrf = "";

export async function cargarSesion() {
  const datos = await api.sesion();
  csrf = datos.csrf_token;
  return datos;
}

export async function requerirSesion(rolesPermitidos) {
  const datos = await cargarSesion();
  if (!datos.usuario) {
    window.location.replace("login.html?motivo=sesion");
    return null;
  }
  if (!rolesPermitidos.includes(datos.usuario.rol)) {
    return { denegado: true, usuario: datos.usuario, csrf_token: datos.csrf_token };
  }
  return datos;
}

export async function iniciarSesion(nombre, contrasena) {
  const anonima = await api.sesion();
  const datos = await api.login(nombre, contrasena, anonima.csrf_token);
  csrf = datos.csrf_token;
  return datos;
}

export async function cerrarSesion() {
  try {
    if (csrf) {
      await api.logout(csrf);
    }
  } finally {
    csrf = "";
    window.location.replace("login.html?motivo=salida");
  }
}

export async function conCsrf(accion) {
  try {
    return await accion(csrf);
  } catch (error) {
    if (error instanceof ApiError && error.status === 403 && error.codigo === "CSRF_INVALIDO") {
      await cargarSesion();
      return accion(csrf);
    }
    throw error;
  }
}

export function manejarErrorSesion(error) {
  if (error instanceof ApiError && error.status === 401) {
    window.location.replace("login.html?motivo=sesion");
    return true;
  }
  return false;
}

export function redirigirPorRol(rol) {
  window.location.replace(rol === "administrador" ? "productos.html" : "pedidos.html");
}

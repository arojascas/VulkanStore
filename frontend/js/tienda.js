import { carrito } from "./cart.js";

export function montarCabecera() {
  const contador = document.querySelector("[data-contador-carrito]");
  const enlace = contador ? contador.closest("a") : null;

  function actualizar() {
    const total = carrito.totalUnidades();
    if (contador) {
      contador.textContent = String(total);
      contador.hidden = total === 0;
    }
    if (enlace) {
      enlace.setAttribute(
        "aria-label",
        total === 0 ? "Carrito, vacío" : "Carrito, " + total + (total === 1 ? " producto" : " productos")
      );
    }
  }

  actualizar();
  window.addEventListener("carrito:cambio", actualizar);
}

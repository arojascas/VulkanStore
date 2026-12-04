const formatoCOP = new Intl.NumberFormat("es-CO", {
  style: "currency",
  currency: "COP",
  maximumFractionDigits: 0,
});

export function precioCOP(centavos) {
  return formatoCOP.format(Number(centavos) / 100);
}

export function etiquetaEstado(estado) {
  if (estado === "listo_para_recoger") {
    return "Listo para recoger";
  }
  return "Confirmado";
}

export function mensajeEstado(estado) {
  if (estado === "listo_para_recoger") {
    return "Tu pedido está listo para recoger en la facultad.";
  }
  return "Recibimos tu pedido. Te avisaremos cuando esté listo para recoger.";
}

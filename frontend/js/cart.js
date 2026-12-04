const CLAVE = "vulkanstore.carrito.v1";

function leer() {
  try {
    const datos = JSON.parse(localStorage.getItem(CLAVE) || "[]");
    return Array.isArray(datos) ? datos : [];
  } catch (error) {
    return [];
  }
}

function guardar(items) {
  localStorage.setItem(CLAVE, JSON.stringify(items));
  window.dispatchEvent(new CustomEvent("carrito:cambio", { detail: { items: items } }));
}

export const carrito = {
  items: leer,
  guardar: guardar,
  agregar: function (producto, cantidad) {
    const items = leer();
    if (!producto || producto.stock <= 0) {
      return items;
    }
    const cantidadAgregar = Math.max(1, cantidad || 1);
    const existente = items.find(function (item) {
      return item.producto_id === producto.id;
    });

    if (existente) {
      existente.cantidad = Math.min(existente.cantidad + cantidadAgregar, producto.stock);
      existente.stock = producto.stock;
      existente.precio_centavos = producto.precio_centavos;
      existente.nombre = producto.nombre;
      existente.imagen_url = producto.imagen_url;
    } else {
      items.push({
        producto_id: producto.id,
        nombre: producto.nombre,
        precio_centavos: producto.precio_centavos,
        imagen_url: producto.imagen_url,
        stock: producto.stock,
        cantidad: Math.min(cantidadAgregar, producto.stock),
      });
    }

    guardar(items);
    return items;
  },
  cambiarCantidad: function (id, cantidad) {
    const items = leer();
    const item = items.find(function (elemento) {
      return elemento.producto_id === id;
    });
    if (!item) {
      return items;
    }
    item.cantidad = Math.max(1, Math.min(Number(cantidad), item.stock));
    guardar(items);
    return items;
  },
  actualizar: function (id, cambios) {
    const items = leer().map(function (item) {
      return item.producto_id === id ? Object.assign({}, item, cambios) : item;
    });
    guardar(items);
    return items;
  },
  quitar: function (id) {
    const items = leer().filter(function (item) {
      return item.producto_id !== id;
    });
    guardar(items);
    return items;
  },
  vaciar: function () {
    guardar([]);
  },
  totalUnidades: function () {
    return leer().reduce(function (total, item) {
      return total + item.cantidad;
    }, 0);
  },
  subtotalCentavos: function () {
    return leer().reduce(function (total, item) {
      return total + item.cantidad * item.precio_centavos;
    }, 0);
  },
  reconciliar: function (productos) {
    const porId = new Map(productos.map(function (producto) {
      return [producto.id, producto];
    }));
    let cambio = false;
    const items = leer().flatMap(function (item) {
      const producto = porId.get(item.producto_id);
      if (!producto || producto.stock <= 0) {
        cambio = true;
        return [];
      }
      const cantidad = Math.min(item.cantidad, producto.stock);
      if (
        cantidad !== item.cantidad ||
        item.stock !== producto.stock ||
        item.precio_centavos !== producto.precio_centavos ||
        item.nombre !== producto.nombre ||
        item.imagen_url !== producto.imagen_url
      ) {
        cambio = true;
      }
      return [{
        producto_id: item.producto_id,
        nombre: producto.nombre,
        precio_centavos: producto.precio_centavos,
        imagen_url: producto.imagen_url,
        stock: producto.stock,
        cantidad: cantidad,
      }];
    });

    if (cambio) {
      guardar(items);
    }
    return { items: items, cambio: cambio };
  },
};

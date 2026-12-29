---
title: "Catálogo, home y contenidos"
read_when: "Productos, variantes, promociones, banners o pantallas"
updated: 2026-12-29
language: es-AR
---

# Catálogo, home y contenidos

## Catálogo y variantes

Todo producto tiene al menos una variante, aunque el cliente no la vea. Así el stock, el precio y el carrito funcionan igual para una remera con talles que para un producto único.

| Ejemplo | Opciones | Variantes que se crean |
| --- | --- | --- |
| Remera | Talle S, M, L y color negro, blanco | 6, una por combinación |
| Zapatilla | Talle 38 a 43 | 6, una por talle |
| Taza | Ninguna | 1, creada automáticamente y oculta |

**Cada variante tiene:** código propio (SKU), precio, stock, estado y, si hace falta, código de barras, peso y medidas.

**El producto agrupa:** nombre, descripción, marca, categoría, fotos por color, guía de talles y atributos como material o género.

**Reglas:**

- Las opciones se definen por producto, sin una lista fija de talle y color. Eso permite sumar otros rubros.
- Un talle sin stock se muestra deshabilitado, no desaparece.
- El stock se reserva al iniciar el pago y se libera si el pago vence.
- El pedido guarda una copia del nombre, la variante y el precio. Un cambio posterior en el catálogo no altera pedidos viejos.
- Un producto pasa por borrador, publicado y archivado. No se borra si tiene ventas.

## Home, promociones y contenidos

La tienda tiene una home con banners, promociones y productos destacados. Todo se carga desde el backoffice, sin depender de un desarrollador.

**Bloques de la home, en orden:**

| Bloque | Qué muestra | Cómo se maneja |
| --- | --- | --- |
| Aviso superior | Una línea: envío gratis, días de reparto o un cambio importante | Texto, enlace y fechas |
| Banner principal | Hasta 3 imágenes con título y botón | Imagen para celular y computadora, enlace, orden y fechas |
| Categorías | Accesos con foto | Se eligen y ordenan a mano |
| Promociones | Productos con precio rebajado vigente | Automático, según la promoción |
| Destacados y novedades | Hasta 8 productos por grupo | Destacados a mano; novedades por fecha |
| Cómo comprar | Localidades, días de reparto, medios de pago y cambios | Textos editables |
| Pie | Páginas legales, contacto, redes y botón de arrepentimiento | El botón de arrepentimiento no se puede ocultar |

**Reglas de los banners:**

- Se programan con inicio y fin, y se pueden ver antes de publicarlos.
- Requieren un texto alternativo. El texto importante no va dentro de la imagen.
- No avanzan solos, para no molestar en celulares ni a lectores de pantalla.
- Un bloque vacío no se muestra.

**Promociones de la primera versión:**

- Porcentaje o precio rebajado por producto o categoría, con fechas.
- Envío gratis desde un monto, por localidad.
- Si coinciden dos descuentos, se aplica el mejor para el cliente. No se suman.
- El precio tachado es el que se cobró antes de verdad. El sistema lo toma del historial, no se escribe a mano.
- La promoción también se valida en el checkout. Si vence durante la compra, el cliente lo ve antes de pagar.

Los cupones, los “2x1” y las promociones bancarias quedan para después.

**Páginas informativas:** quiénes somos, envíos, cambios y devoluciones, preguntas frecuentes, contacto, términos y privacidad.

**Mientras no haya producto**, la misma home funciona como página de lista de espera, con un formulario de email. Se construye en la etapa 2; no es parte de la etapa 1.

### Pantallas

| Tienda | Backoffice |
| --- | --- |
| Home | Inicio con pendientes y alertas |
| Categoría y resultados, con filtros | Productos, variantes y stock |
| Producto, con talles, fotos y entrega | Categorías |
| Carrito | Pedidos y su historial |
| Checkout: datos, entrega, pago | Vueltas de reparto y hoja de ruta |
| Resultado del pago | Devoluciones y reembolsos |
| Seguimiento sin iniciar sesión | Banners, promociones y páginas |
| Registro, login y recuperación | Localidades, tarifas y calendario |
| Mi cuenta, direcciones y pedidos | Clientes |
| Arrepentimiento | Usuarios, roles y auditoría |
| Páginas informativas y error 404 | Configuración de cuotas, factura y topes |

**Calidad de las pantallas:** se diseñan primero para celular, cumplen accesibilidad WCAG 2.2 AA y muestran el contenido principal en menos de 2,5 segundos.

**Buscadores y medición:** direcciones legibles, mapa del sitio y datos de producto con JSON-LD. Se miden visitas, productos agregados, inicios de checkout y compras; las cookies no esenciales piden permiso.

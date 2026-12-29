---
title: "Emails y operación diaria"
read_when: "Notificaciones o tareas del backoffice"
updated: 2026-12-29
language: es-AR
---

# Emails y operación diaria

## Emails

Cada email sale de un evento del sistema y se envía por la cola, así que una falla del proveedor no frena una compra.

| Evento | Destinatario | Contenido |
| --- | --- | --- |
| Registro | Cliente | Enlace para verificar el email |
| Email verificado | Cliente | Bienvenida |
| Recuperar contraseña | Cliente | Enlace con vencimiento |
| Cambio de contraseña o de email | Cliente | Aviso de seguridad |
| Pedido por transferencia | Cliente | Alias, CVU, importe y vencimiento |
| Pago confirmado | Cliente y tienda | Resumen, dirección, fecha estimada y factura |
| Pago rechazado o vencido | Cliente | Motivo general y enlace para reintentar |
| Pedido en camino | Cliente | Fecha prevista y enlace de seguimiento |
| No entregado | Cliente y tienda | Motivo y cómo coordinar |
| Entregado | Cliente | Confirmación y cómo pedir un cambio |
| Arrepentimiento o devolución | Cliente y tienda | Número de trámite y pasos |
| Reembolso realizado | Cliente | Importe, medio y nota de crédito |
| Stock bajo o tarea fallida | Tienda | Producto o pedido que requiere atención |

Si la factura todavía no está lista, el email de pago sale igual y la factura va en otro mensaje.

**Proveedor:** Resend, que incluye [3.000 emails por mes con un tope de 100 por día](https://geekflare.com/software/transactional-email-services/). Con unos 4 emails por compra, alcanza para cerca de 25 pedidos diarios. El plan siguiente cuesta USD 20 por mes.

**Reglas:**

- Se usa un dominio propio con SPF, DKIM y DMARC, para no caer en spam.
- Un mismo evento no envía dos veces el mismo email.
- El backoffice muestra qué se envió, si llegó, y permite reenviarlo.
- Las plantillas viven en el repositorio, con los textos en `es-AR`.
- Las promociones van aparte: requieren permiso del cliente y un enlace de baja.
- El enlace de seguimiento lleva un código imposible de adivinar y no muestra datos personales completos.

## Operación diaria

Una sola persona puede operar la tienda al principio, con una rutina fija y un tablero que muestre lo pendiente.

| Momento | Tarea |
| --- | --- |
| Mañana | Revisar pedidos nuevos, pagos sin confirmar y alertas |
| Antes de la hora de corte | Preparar, controlar y etiquetar los paquetes del día |
| Tarde | Entregar la hoja de ruta y cargar los resultados del reparto |
| Cierre | Responder consultas, devoluciones y arrepentimientos |
| Semanal | Contar el stock de los productos más vendidos y reponer |
| Mensual | Revisar costos de envío, cuotas y facturación acumulada |

**Para publicar un producto**, el backoffice exige:

1. Nombre, categoría y descripción.
2. Opciones y variantes, o producto único.
3. SKU, precio y stock de cada variante.
4. Guía de talles en indumentaria y calzado.

El peso y las medidas del paquete son opcionales: hoy no se usan para calcular nada.

Las fotos no son obligatorias: sin fotos se muestra una imagen de reemplazo. Se recomiendan al menos tres, y una por color si hay colores.

El producto se guarda como borrador hasta completar la lista. Para cargas grandes hay una importación por planilla, que muestra los errores antes de aplicar cambios.

**Al inicio son dos personas**, las dos con rol `admin`. Conviene repartir tareas fijas: una se ocupa de catálogo y consultas, la otra de preparación y reparto.

**Reembolsos:** hasta definir un tope, todo reembolso lo aprueba un `admin` y el límite de `store_manager` es $0. Se cambia desde la configuración cuando haya empleados.

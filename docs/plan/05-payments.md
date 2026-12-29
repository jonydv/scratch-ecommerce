---
title: "Cobros, cuotas y sandbox"
read_when: "Medios de pago, cuotas, webhooks o reembolsos"
updated: 2026-12-29
language: es-AR
---

# Cobros, cuotas y sandbox

## Cobros

La propuesta es cobrar tarjetas con Getnet o Nave, según cuál pase mejor las pruebas, y transferencias con Talo. Ambos demoran 8 días hábiles en acreditar el crédito en un pago, a cambio de una comisión menor a la mitad que Ualá Bis.

| Proveedor | Medio | Comisión | Acreditación | Costo sobre $100.000, con IVA |
| --- | --- | --- | --- | --- |
| [Getnet](https://www.getnet.net/ar/legal/terminos-y-condiciones) | Débito, siendo monotributista | 0% mientras ARCA mantenga el beneficio | 1 día hábil | $0 |
| [Getnet](https://getnet.net/ar/aranceles) | Crédito en 1 pago | Hasta 2% + IVA | 8 días hábiles | Hasta $2.420 |
| Nave | Crédito en 1 pago | 1,8% + IVA | 8 días hábiles | $2.178 |
| [Talo](https://talo.com.ar/herramientas/calculadora-comisiones-pasarelas) | Transferencia | 0,8% a 1% + IVA | Al instante | $968 a $1.210 |
| [Ualá Bis](https://paymentreview.com/reviews/uala-bis/) | Todas las tarjetas | 4,9% + IVA | Al instante, sujeta a validación | $5.929 |
| [Mercado Pago](https://www.mercadopago.com.ar/herramientas-para-vender/cobrar) | Checkout | 6,29% + IVA | Al instante | $7.611 |

Un monotributista no recupera el IVA de las comisiones, así que el costo real es el de la última columna.

**Integración con Getnet.** Ofrece una [API para tiendas propias](https://www.getnet.net/ar/nuestras-soluciones/cobros-online/checkout-para-ecommerce) con formulario embebido, ventana emergente o redirección. Se usa la redirección: es la más simple y deja los datos de tarjeta fuera de la tienda.

**Integración con Talo.** Cada pedido recibe un CVU y un alias propios. El cliente transfiere, Talo avisa a la API y esta verifica el pago antes de confirmar el pedido.

**A confirmar con Getnet antes de integrar:**

- El alta se hace con un ejecutivo de ventas. Getnet evalúa la situación crediticia y puede rechazarla.
- Si el 0% en débito aplica también a ventas online.
- Cómo se devuelve un pago por API, y qué dirección y tarjetas de prueba corresponden a Argentina.

**Nave es la alternativa a probar en paralelo**, porque ya hay cuenta en Galicia y esa cuenta es el requisito de alta. En julio [anunció cuotas con una tasa anual de 39%](https://bankmagazine.com.ar/nave-habilita-cuotas-ultra-accesibles-para-aumentar-el-consumo/), contra 50% publicado por Getnet, así que el cliente pagaría menos interés. La [comisión en un pago](https://lupapago.com/mercado-pago-vs-nave/) es similar.

La duda es la integración: su aplicación para Tiendanube tiene [2,9 de calificación](https://www.tiendanube.com/tienda-aplicaciones-nube/nave), con quejas sobre el checkout en celulares. Una tienda propia usa otra integración, por eso se decide probando las dos.

**Cómo elegir entre Getnet y Nave.** En su propio sandbox, cada uno tiene que completar: pago aprobado, rechazado y abandonado, 3 y 6 cuotas, aviso repetido, consulta de estado, reembolso, compra desde un celular y uso con teclado y lector de pantalla. Gana el que pase todo; si empatan, Nave, por las cuotas y la cuenta existente.

Getnet pide una cuenta a nombre del titular, que puede ser la de Galicia. Santander solo hace falta para la acreditación inmediata. Ualá Bis queda como tercera opción.

### Quién paga cada costo

**En un solo pago, el precio tiene que ser el mismo con cualquier medio.** La [Ley 25.065 y la Resolución 51/2017](https://www.chejefe.com/blog/finanzas/recargo-por-pago-con-tarjeta) no permiten cobrar más por usar tarjeta. Un descuento por transferencia también puede quedar alcanzado, así que se consulta con el abogado antes de ofrecerlo.

Por eso la comisión se incluye en el precio de todos los productos. Para recibir $60.000 netos con una comisión de 2% + IVA, el precio debe ser $61.488.

**En cuotas sí se puede cobrar el interés al cliente**, siempre que se muestre como precio financiado.

### Cuotas

Se propone empezar con 3 y 6 cuotas, con el interés a cargo del cliente. Getnet publica un coeficiente: el precio de contado se multiplica por ese número y se divide por la cantidad de cuotas.

| Para un producto de $60.000 | Coeficiente | Total que paga el cliente | Cada cuota |
| --- | --- | --- | --- |
| 1 pago | 1 | $60.000 | $60.000 |
| 3 cuotas | 1,0913 | $65.478 | $21.826 |
| 6 cuotas | 1,1666 | $69.996 | $11.666 |

Los coeficientes son los de tarjetas bancarias [publicados por Getnet](https://www.getnet.net/ar/aranceles) y consultados con fecha de octubre de 2026. Cambian seguido: otra versión de la misma página mostraba 1,11 para 3 cuotas. Se guardan en el backoffice, nunca en el código.

- **Con interés:** lo paga el cliente y la tienda recibe el precio de contado, menos el arancel. Es la opción inicial.
- **Sin interés:** lo paga la tienda. Con esos valores costaría cerca de 7,4% en 3 cuotas y 12,6% en 6, más IVA. Sirve para promociones puntuales, con el margen calculado antes.

Las ventas en cuotas se acreditan en 2 días hábiles, antes que las de un pago, según los aranceles publicados por Getnet.

La página del producto y el checkout tienen que mostrar el precio de contado, la cantidad y el monto de cada cuota, el total y el costo financiero total (CFT) efectivo anual.

### Reglas para cualquier medio de pago

- La tienda nunca recibe ni guarda datos de tarjeta.
- Un pedido se confirma solo después de consultar el estado a la API del proveedor, no por el aviso ni por la redirección.
- Cada operación lleva una clave de idempotencia, para no cobrar ni facturar dos veces.
- `PaymentProvider` permite sumar o cambiar proveedores sin tocar los pedidos.
- Los contracargos los paga la tienda, así que se guarda siempre la prueba de entrega.

## Cobros contra el sandbox

Los cobros se desarrollan y se prueban contra el sandbox de cada proveedor, también en la computadora de cada desarrollador. Si algo falla, falla con su API y no con una imitación nuestra.

| Proveedor | Sandbox | Cómo se consigue | A tener en cuenta |
| --- | --- | --- | --- |
| Talo | [`sandbox-api.talo.com.ar`](https://docs.talo.com.ar/sandbox) | Alta propia en `sandbox.talo.com.ar`, separada de la cuenta real | Incluye un [simulador de transferencias](https://docs.talo.com.ar/sandbox/simulator), por pantalla y por API |
| Nave | [`api-sandbox.ranty.io`](https://de-ch.wordpress.org/plugins/nave-for-woocommerce/) | Credenciales que entrega Nave | En diciembre, [un equipo que lo integra](https://github.com/MyD-Org/crm-shop/pull/1144) informó caídas y rutas distintas a las del complemento de WooCommerce. Valen las del portal oficial |
| Getnet | Preproducción de Web Checkout | [Client ID y Client Secret que entrega Getnet Argentina](https://urutienda.com/ayuda/cobros/getnet-ar) | Confirmar la dirección para Argentina. Su API regional usa [`api-sbx.globalgetnet.com`](https://docs.globalgetnet.com/en/products/online-payments/regional-api?doc=create-pre-authorized-payment) |
| ARCA | Homologación | Certificado de prueba con clave fiscal | Las facturas no tienen validez |

**Se empieza por Talo**, porque el alta no depende de un ejecutivo. Mientras llegan las credenciales de Getnet y Nave, se construye con Talo el recorrido completo de un pago.

**Cómo se provoca cada caso:**

| Caso | En el sandbox |
| --- | --- |
| Aprobado, rechazado y en cuotas | Con las tarjetas de prueba de cada proveedor |
| Transferencia exacta, menor y mayor | Con el simulador de Talo, cambiando el importe |
| Abandonado | Sin completar la página de pago |
| Aviso repetido | Reenviando un aviso real ya recibido |
| Aviso que no llega | Cortando la recepción y dejando que la consulta de estado lo resuelva |
| Pago tardío | Con un vencimiento corto, pagando después |
| Reembolso | Con la API del proveedor, si la ofrece en el sandbox |
| Contracargo y proveedor caído | Con una respuesta grabada, porque suelen no poder provocarse |

**Avisos en local:** un túnel de Cloudflare da una dirección pública a cada computadora, para recibir los webhooks reales del sandbox. Si un proveedor admite una sola dirección, apunta al entorno de prueba y en local se consulta el estado por API.

**Reglas:**

- Ningún medio de cobro se da por integrado si no pasó todos sus casos contra el sandbox.
- Las respuestas grabadas salen del sandbox, sin claves ni datos personales. Todas las noches se comparan con las actuales, para detectar un cambio del proveedor.
- Cada llamada registra proveedor, código de respuesta, demora e identificador. El informe de la prueba separa un error de ellos de uno nuestro.
- Si el sandbox está caído, los cambios de pagos esperan y el resto sigue. No se aprueban con una simulación.
- `PAYMENTS_ENV` vale `sandbox` o `production`. La API no arranca en producción con el sandbox, ni en otro entorno con claves reales.
- Un sandbox no garantiza el comportamiento real. Antes de abrir se hace una compra chica con cada medio y se reembolsa.

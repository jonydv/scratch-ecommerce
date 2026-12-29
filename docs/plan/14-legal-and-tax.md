---
title: "Requisitos para vender en Argentina"
read_when: "Facturación, monotributo, arrepentimiento o datos personales"
updated: 2026-12-29
language: es-AR
---

# Requisitos para vender en Argentina

Estos puntos entran en la primera versión. El contador y el abogado deben validarlos antes de publicar la tienda.

| Tema | Qué tiene que hacer la tienda |
| --- | --- |
| Factura electrónica | Emitir factura C y pedir el CAE a ARCA después del cobro, con reintentos si el servicio no responde |
| Condición frente al IVA | Informar la del cliente en cada factura; por defecto, consumidor final |
| Precio sin impuestos | [No alcanza a monotributistas](https://www.consejosalta.org.ar/wp-content/uploads/CONSULTA-Facturacion-15.pdf). Se activa al pasar a responsable inscripto |
| Precio en cuotas | Mostrar contado, cantidad y monto de cuotas, y CFT efectivo anual |
| Botón de arrepentimiento | Estar visible en el primer acceso, funcionar sin registro y cubrir 10 días corridos |
| Datos personales | Cumplir la Ley 25.326: consentimiento, acceso, corrección y borrado |
| Datos fuera del país | Revisar con el abogado el alojamiento en Brasil o Estados Unidos |

El [botón de arrepentimiento](https://www.boletinoficial.gob.ar/detalleAviso/primera/338248/20260206?busqueda=1) admite verificar la identidad con pasos razonables, según la Disposición 3/2026.

## Límites del monotributo

El tope anual se alcanza rápido vendiendo productos, porque cuenta todo lo facturado y no la ganancia. El sistema tiene que permitir el cambio a responsable inscripto sin rehacer la facturación.

| Límite, [desde agosto de 2026](https://estudiodelamo.com/categorias-monotributo/) | Valor | Con una venta promedio de $60.000 |
| --- | --- | --- |
| Categoría A, facturación anual | $12.009.410 | Unos 200 pedidos por año |
| Categoría K, facturación anual | $126.610.839 | Unos 2.110 pedidos por año |
| [Precio máximo de un producto](https://hruseful.com/convenios-colectivos-de-trabajo/monotributo-categorias-facturacion-y-recategorizacion/) | $716.841 | No aplica |

- El backoffice muestra lo facturado en los últimos 12 meses y avisa al llegar al 70% y al 90% de la categoría.
- Cargar un precio mayor al máximo genera una advertencia.
- La condición fiscal, el tipo de factura y los topes son configuración, no código.

## Dos personas, un solo negocio

**No conviene contar con dos monotributos para duplicar el tope.** Repartir entre dos CUIT las ventas de una misma actividad puede considerarse [desdoblamiento y terminar en la exclusión](https://contasilvia.com/facturar-varias-empresas) del régimen. El monotributo es individual y la tienda sería un único negocio.

Propuesta para revisar con el contador:

- Una sola persona es titular: compra, cobra y factura con su CUIT. Las cuentas de cobro van a su nombre.
- El acuerdo entre los dos queda por escrito: aportes, ganancias y qué pasa si uno se retira.
- Al acercarse al tope, se evalúa pasar a responsable inscripto o formar una sociedad.

**Titular previsto:** quien hoy tiene la cuenta de Galicia, todavía sin confirmar. La otra persona puede abrir una cuenta si terminara siendo titular. Las facturas, las cuentas de cobro y el dominio tienen que quedar a nombre de la misma persona.

El sistema usa un único emisor de facturas, configurable. Cambiar de titular antes de abrir solo implica cargar otras credenciales; después de abrir también obliga a separar numeración e historial.

## Trámites, en orden

El monotributo cobra una cuota desde el alta, así que se activa recién cuando haya producto y falten solo las pruebas reales.

| Momento | Trámite |
| --- | --- |
| Ahora, sin monotributo | Consultar al contador, abrir el sandbox de Talo, pedir el de Getnet y Nave, registrar dominio y marca |
| Durante el desarrollo | Cobrar en los sandbox y facturar en ARCA de homologación, con su certificado de prueba |
| Con el producto elegido | Activar monotributo e Ingresos Brutos de San Luis, y consultar la habilitación municipal |
| Antes de abrir | Obtener las cuentas de cobro reales, el certificado de producción y el punto de venta para facturar |
| Apertura | Hacer una compra real completa, con factura, entrega y devolución |

**Ingresos Brutos se paga aparte del monotributo.** En San Luis la [alícuota general 2026 es 4,20%](https://yo-facturo.com/blog/ingresos-brutos-san-luis/), con un [mínimo de $8.424 por mes](https://dpip.sanluis.gov.ar/rentas_sanluis/?page_id=11860). Hay que sumarlo al precio. El contador define la alícuota exacta y si algún domicilio en Buenos Aires cambia algo.

**Otras consultas para el contador:** la categoría inicial, y si el interés de las cuotas y el envío suman al tope.

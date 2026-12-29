---
title: "Envíos"
read_when: "Localidades, tarifas, vueltas de reparto o entregas"
updated: 2026-12-29
language: es-AR
---

# Envíos

La tienda empieza con reparto propio en la Costa de los Comechingones, de Papagayos a Merlo. No hay retiro al inicio ni integración con un correo.

## Zona de reparto

| Localidad | Vuelta | Distancia aproximada desde Cortaderas |
| --- | --- | --- |
| Merlo | Norte | 18,8 km |
| Carpintería | Norte | 10,7 km |
| Los Molles | Norte | 7,7 km |
| Cortaderas | Salida | 0 km |
| Villa Larca | Sur | 12,7 km |
| Papagayos | Sur | 19,4 km |

Los pedidos salen de Cortaderas, en el medio del corredor. Las distancias son aproximadas y se calculan a partir de las [medidas desde Merlo](https://surdelsur.com/ar/circuito-sur-merlo/).

| Vuelta | Localidades | Ida y vuelta | Días propuestos | Tarifa |
| --- | --- | --- | --- | --- |
| Norte | Los Molles, Carpintería, Cerro de Oro, Merlo | 38 km | Martes y viernes | Por definir |
| Sur | Villa Larca, Papagayos | 39 km | Jueves | Por definir |
| Local | Cortaderas, Villa Elena | Corta | Cualquier día de reparto | Por definir |

**Por qué dos vueltas:** salir al norte y al sur el mismo día son unos 76 km. Separarlas permite juntar entregas y prometer una fecha fija.

**La tarifa se define por localidad, no por código postal.** Carpintería, Los Molles, Cortaderas y Papagayos [comparten el 5883](https://codigo-postal.co/en-us/argentina/san-luis/carpinteria/), aunque están a distancias muy distintas.

## Cómo calcular el costo

Costo por entrega = (kilómetros de la vuelta × costo por kilómetro + horas × valor de la hora) ÷ entregas de esa vuelta.

La cantidad de entregas pesa más que la distancia. En una vuelta de 38 km:

| Entregas en la vuelta | Kilómetros que paga cada una |
| --- | --- |
| 1 | 38 |
| 5 | 8 |
| 10 | 4 |

Si una vuelta no llega al mínimo de entregas, el sistema avisa y propone pasarla a la fecha siguiente. La decisión la toma una persona, y el cliente recibe el aviso.

## Reglas de entrega

- El cliente elige su localidad de una lista y ve el costo y la próxima fecha antes de pagar. La lista evita confundir Villa de Merlo con Merlo de Buenos Aires.
- La dirección pide referencia, punto en el mapa y teléfono, porque muchas casas no tienen numeración.
- Un campo opcional permite indicar hasta qué día está en la zona, para quien compra durante sus vacaciones.
- Cada vuelta tiene una hora de corte. Un pedido posterior pasa a la fecha siguiente.
- Si la vuelta se suspende por clima o por un problema, un botón la reprograma y avisa a todos los clientes.
- Fuera de zona, la tienda lo informa y guarda la localidad, para saber hacia dónde crecer.
- El domicilio particular nunca se publica en la tienda, los emails ni las etiquetas. Se usa la localidad y un teléfono de contacto.

**Devoluciones:** sin un local, se retiran en la vuelta siguiente. Si es un arrepentimiento, el costo del retiro lo asume la tienda; conviene confirmarlo con el abogado.

## Estados del pedido

```mermaid
stateDiagram-v2
    [*] --> pending_payment
    pending_payment --> paid
    pending_payment --> expired
    expired --> paid: pago tardío, con stock
    paid --> preparing
    paid --> cancelled
    preparing --> cancelled
    preparing --> in_transit
    preparing --> ready_for_pickup: sin uso al inicio
    ready_for_pickup --> delivered
    in_transit --> delivered
    in_transit --> delivery_failed
    delivery_failed --> in_transit: un solo reintento
    delivery_failed --> returned
    delivered --> returned
```

“Para retirar” queda previsto, pero no se usa hasta tener un punto de retiro. Solo se permiten los cambios marcados con flechas, más la reactivación de un pedido vencido si el pago llega tarde y queda stock. Cada uno guarda fecha, autor y motivo. Un pedido no entregado se vuelve a intentar una vez; si falla de nuevo, regresa y se contacta al cliente.

## Preparación y entrega

1. El sistema muestra los pedidos pagados, ordenados por zona y fecha prometida.
2. El responsable imprime la lista de preparación y la etiqueta con código QR.
3. Al armar el paquete, controla cada SKU y marca el pedido como listo.
4. El repartidor recibe la hoja de ruta del día.
5. En la entrega registra nombre, documento y foto o firma. Esa prueba sirve ante un reclamo o contracargo.

El cliente sigue su pedido desde un enlace en el email, sin necesidad de iniciar sesión.

## Cuándo sumar un correo

Conviene cuando las ventas fuera de zona sean constantes. La primera opción a evaluar es MiCorreo, de Correo Argentino, porque [se da de alta online con DNI o CUIT](https://zendaenvios.com/blog/que-es-micorreo-correo-argentino/) y cotiza por API.

Ese mismo análisis, de un proveedor de integraciones, encontró que la API no entrega etiqueta ni seguimiento. Hay que probarla antes de elegirla y compararla con Andreani. `ShippingProvider` permite agregar cualquiera de los dos junto a las zonas propias.

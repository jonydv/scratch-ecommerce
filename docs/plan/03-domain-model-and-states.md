---
title: "Módulos, datos, compra y estados"
read_when: "Tablas, módulos, recorrido de una compra o cambios de estado"
updated: 2026-12-29
language: es-AR
---

# Módulos, datos, compra y estados

## Módulos y datos

Cada módulo es dueño de sus tablas. Otro módulo le pide datos a su servicio y nunca lee sus tablas directamente. Una prueba automática controla esa regla.

| Módulo | Se ocupa de | Tablas principales |
| --- | --- | --- |
| `auth` | Sesiones, contraseñas, Google, roles | `users`, `identities`, `sessions`, `roles` |
| `customers` | Datos y direcciones del cliente | `customers`, `addresses` |
| `catalog` | Productos, variantes, categorías y fotos | `products`, `variants`, `categories`, `images` |
| `inventory` | Stock y reservas | `stock_levels`, `stock_reservations`, `stock_movements` |
| `pricing` | Precios, promociones y cuotas | `prices`, `price_history`, `promotions`, `installment_plans` |
| `content` | Home, banners y páginas | `banners`, `home_sections`, `pages` |
| `cart` | Carrito de invitados y clientes | `carts`, `cart_items` |
| `orders` | Pedido y su historial | `orders`, `order_items`, `order_events` |
| `payments` | Cobros y reembolsos | `payments`, `refunds`, `webhook_events` |
| `invoicing` | Facturas y notas de crédito | `invoices`, `issuer_settings` |
| `shipping` | Localidades, tarifas, vueltas y entregas | `localities`, `delivery_runs`, `shipments`, `delivery_attempts` |
| `returns` | Arrepentimiento, cambios y devoluciones | `return_requests`, `return_items` |
| `notifications` | Emails y su estado | `email_messages` |
| `audit` | Quién cambió qué | `audit_log`, `outbox_events` |

**Reglas de datos:**

- Los identificadores son UUIDv7. El cliente ve un número de pedido corto que no revela cuántas ventas hay.
- El stock no se edita: se registra un movimiento con motivo y autor, y el saldo se calcula y controla en la misma transacción.
- El precio vigente y su historial se guardan por separado. El precio tachado sale del historial.
- `order_events`, `stock_movements` y `audit_log` solo admiten agregar filas.
- Las reglas críticas también están en la base: stock nunca negativo, un pago por identificador del proveedor y una factura por pedido.
- Los datos personales se concentran en `customers` y `addresses`. Así se pueden exportar o anonimizar sin romper las ventas.

### Estructura del repositorio

```
apps/
  web/                 Next.js: storefront and backoffice
    src/app/           routes
    src/features/      one folder per feature
    src/components/ui/ design system components
    src/styles/        design tokens
    src/lib/api/       client generated from OpenAPI
    src/messages/      es-AR texts
    .storybook/        component catalog
  api/                 FastAPI
    app/modules/       one folder per module
      orders/
        router.py      HTTP only
        service.py     business rules and permissions
        repository.py  database access
        models.py      tables
        schemas.py     input and output
        enums.py       states and events
        constants.py   named values
    app/integrations/  payments, invoicing, email
    app/core/          settings, security, database, telemetry
    migrations/
    tests/
infra/                 Terraform
docs/plan/             this plan, in Markdown
docs/adr/              decisions
AGENTS.md              rules for people and AI agents
.env.example
```

Las rutas no contienen reglas de negocio. Un servicio no conoce HTTP, así que lo pueden usar la API, una tarea o una herramienta de IA.

## Recorrido de una compra

1. El cliente elige producto y variante. La tienda muestra precio, stock y próxima fecha de entrega para su localidad.
2. En el checkout carga email, entrega y medio de pago.
3. FastAPI recalcula precio, promoción, envío y cuotas. Si algo cambió, lo muestra antes de seguir.
4. En una sola transacción crea el pedido, reserva el stock y guarda el evento.
5. Pide el cobro al proveedor con una clave de idempotencia y envía al cliente a la página de pago.
6. El proveedor avisa por webhook. FastAPI lo guarda, responde enseguida y procesa el aviso en la cola.
7. La tarea consulta el estado real, compara importe y pedido, y recién entonces marca el pago como aprobado.
8. El stock reservado pasa a vendido. Se encolan la factura, el email y la asignación a la próxima vuelta.
9. El cliente ve el resultado consultando a la tienda, no por lo que diga la dirección de regreso.

### Qué pasa si algo falla

| Situación | Respuesta del sistema |
| --- | --- |
| Dos personas compran la última unidad | La primera reserva gana; la otra ve “sin stock” antes de pagar |
| El cliente cierra la página de pago | El pedido vence, se libera el stock y se envía un enlace para reintentar |
| El webhook llega dos veces | Se reconoce por su identificador y se ignora el segundo |
| El webhook no llega | Una tarea consulta al proveedor antes de vencer el pedido, y otra vez en la conciliación diaria |
| El pago se aprueba después del vencimiento | Si queda stock, el pedido se reactiva. Si no, se avisa al equipo y se reembolsa |
| La transferencia llega por otro importe | El pedido no se confirma; una persona lo resuelve desde el backoffice |
| ARCA no responde | La venta sigue, la factura se reintenta y se alerta si pasa 1 hora |
| Falla el email | Se reintenta; el pedido no se ve afectado |
| El proveedor de tarjetas está caído | Se oculta ese medio y queda disponible la transferencia |

La devolución de dinero siempre la aprueba una persona, incluso en el caso del pago tardío.

## Estados

Pedido, pago, factura, entrega y devolución tienen estados separados. Un pedido puede estar pagado con la factura pendiente, y un solo campo no alcanza para mostrarlo.

### Pedido

| Desde | Hacia | Quién lo cambia | Qué dispara |
| --- | --- | --- | --- |
| `pending_payment` | `paid` | Sistema, con el pago verificado | Factura, email y vuelta de reparto |
| `pending_payment` | `expired` | Sistema, al vencer el plazo | Libera stock y envía enlace para reintentar |
| `expired` | `paid` | Sistema, si el pago llega tarde y queda stock | Lo mismo que un pago a tiempo |
| `paid` | `preparing` | Responsable | Imprime preparación y etiqueta |
| `paid`, `preparing` | `cancelled` | Responsable o cliente, antes de salir | Reembolso, nota de crédito y stock |
| `preparing` | `in_transit` | Responsable, al salir la vuelta | Email con fecha y seguimiento |
| `preparing` | `ready_for_pickup` | Sin uso al inicio | Email de retiro |
| `ready_for_pickup` | `delivered` | Sin uso al inicio | Email de confirmación |
| `in_transit` | `delivered` | Repartidor, con prueba de entrega | Email y plazo de arrepentimiento |
| `in_transit` | `delivery_failed` | Repartidor, con motivo | Aviso y nueva fecha |
| `delivery_failed` | `in_transit` | Responsable, una sola vez | Email con la nueva fecha |
| `delivery_failed`, `delivered` | `returned` | Responsable, al recibir el producto | Control del producto y reembolso si corresponde |

Cualquier otro cambio se rechaza con el error `INVALID_STATE_TRANSITION`.

### Los demás estados

| Objeto | Estados | Regla principal |
| --- | --- | --- |
| Pago | `created`, `pending`, `approved`, `rejected`, `expired`, `refund_pending`, `refunded`, `charged_back` | Solo cambia después de consultar al proveedor |
| Factura | `pending`, `authorized`, `rejected`, `credited` | Una factura autorizada no se modifica; se corrige con nota de crédito |
| Vuelta de reparto | `planned`, `closed`, `in_progress`, `completed`, `suspended` | Al cerrarse no admite pedidos nuevos |
| Devolución | `requested`, `approved`, `collected`, `inspected`, `refunded`, `exchanged`, `rejected` | Un arrepentimiento válido dentro del plazo no se puede rechazar |
| Email | `queued`, `sent`, `delivered`, `bounced`, `failed` | Un rebote genera una alerta en el pedido |
| Producto | `draft`, `published`, `archived` | Solo se publica con la ficha completa |

### Qué ve el cliente

El cliente ve textos simples: esperando pago, pago confirmado, preparando tu pedido, en camino, entregado y no pudimos entregarlo. Los estados internos no se muestran.

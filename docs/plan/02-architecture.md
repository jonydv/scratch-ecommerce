---
title: "Arquitectura e infraestructura"
read_when: "Servicios, despliegue, API, tareas en segundo plano o valores iniciales"
updated: 2026-12-29
language: es-AR
---

# Arquitectura e infraestructura

## Arquitectura

```mermaid
flowchart TB
    customers["Clientes"] --> web
    staff["Equipo interno"] --> web
    web["Next.js en Cloud Run, detrás de Cloudflare<br/>Tienda y backoffice"] --> api
    api["FastAPI en Cloud Run<br/>Reglas, permisos, precios, stock, auditoría"] --> db[("PostgreSQL en Neon")]
    api --> r2[("Cloudflare R2<br/>Fotos y copias")]
    api --> queue["Cloud Tasks<br/>Tareas con reintentos"]
    queue --> api
    api <--> ext["Externos: Getnet o Nave, Talo, ARCA, email, Google"]
```

El navegador solo habla con Next.js. Next.js guarda la sesión en una cookie `HttpOnly` y llama a la API desde el servidor. FastAPI recibe los webhooks de los medios de pago.

El backend es un monolito modular: un solo despliegue, con catorce módulos separados. La lista, los datos de cada uno y el recorrido de una compra están en [03-domain-model-and-states.md](03-domain-model-and-states.md).

- **Una sola puerta a las reglas.** La API, el backoffice y la futura capa de IA llaman a los mismos servicios internos. Ninguno escribe directo en la base.
- **Eventos guardados con el pedido.** El cambio y su evento se graban en la misma transacción. Si falla ARCA o el correo, la venta sigue y la tarea se reintenta.
- **Integraciones detrás de interfaces.** `PaymentProvider`, `InvoiceProvider` y `ShippingProvider` permiten cambiar de proveedor sin tocar los pedidos.

## Infraestructura gratuita

Next.js y FastAPI corren como dos contenedores en Cloud Run y comparten su cuota gratuita. Para crecer se suben límites; el código no cambia.

| Servicio | Uso | Incluido por mes | Qué pasa al llegar al límite |
| --- | --- | --- | --- |
| [Cloud Run](https://cloud.google.com/run/pricing) | Next.js y FastAPI | 2 millones de pedidos, 180.000 vCPU-segundos, 360.000 GiB-segundos | Cobra el excedente; exige tarjeta |
| [Neon](https://neon.com/docs/introduction/plans.md) | PostgreSQL | 100 CU-horas, 1 GB, 5 GB de tráfico | Suspende la base hasta el mes siguiente o hasta pagar |
| [Cloudflare Workers](https://developers.cloudflare.com/workers/platform/limits/) | Dominio propio y caché, con un proxy mínimo | 100.000 pedidos por día | Devuelve error hasta las 21 h de Argentina |
| Cloudflare R2 | Fotos y copias | 10 GB | Cobra el excedente |
| [Cloud Tasks](https://cloud.google.com/tasks/pricing) | Cola con reintentos | 1 millón de operaciones | Cobra USD 0,40 por millón |
| [Cloud Scheduler](https://cloud.google.com/scheduler/pricing) | Copias y conciliación diaria | 3 tareas programadas | Cobra USD 0,10 por tarea |

**Dónde alojar Next.js.** Tres opciones quedaron descartadas para vender gratis:

- **Vercel Hobby** solo admite uso personal, no comercial.
- **Cloudflare Workers** limita cada pedido a 10 ms de CPU, poco para generar páginas con Next.js. El plan de USD 5 quita ese límite.
- **Netlify** da 300 créditos por mes y pausa el sitio cuando se agotan.

**Límites que hay que aceptar al principio:**

- La primera visita después de un rato sin uso demora más, porque los contenedores y la base se duermen.
- La base prendida todo el mes consumiría 182 CU-horas. Por eso ningún proceso la consulta cada minuto.
- Neon gratis permite volver atrás 6 horas como máximo. Una copia diaria cifrada va a R2.
- La cuota de Cloud Run se calcula con precios de Estados Unidos, así que en São Paulo rinde menos.
- Se configuran alertas de gasto desde el primer día.

**Cuándo empezar a pagar:**

| Señal | Cambio | Costo aproximado |
| --- | --- | --- |
| Hay ventas todas las semanas | Neon Launch con 0,25 CU siempre activo | USD 19 por mes, más USD 0,35 por GB |
| Más de 70.000 pedidos web por día | Cloudflare Workers pago | USD 5 por mes |
| La primera visita lenta afecta ventas | Una instancia siempre lista en Cloud Run | A calcular según región |
| Hot Sale o campaña fuerte | Subir máximos y hacer prueba de carga antes | Según uso |

Los precios están en dólares y sin impuestos.

## Por qué se eligió cada pieza

| Decisión | Motivo | Qué se descartó | Cuándo revisarla |
| --- | --- | --- | --- |
| Monolito modular | Dos personas lo pueden mantener, y una compra se resuelve en una sola transacción | Microservicios: más costo y más fallas de red | Varios equipos trabajando a la vez |
| FastAPI | Valida datos, genera el contrato de la API y facilita sumar IA. El equipo conoce Python | Medusa: necesita procesos siempre activos y cobra los permisos por rol | Si se requieren funciones que una plataforma ya trae |
| Next.js | Buen posicionamiento en buscadores y experiencia del equipo | Una aplicación solo en el navegador: carga peor y se indexa peor | No está previsto |
| PostgreSQL | Transacciones para el stock y búsqueda en la misma base | MongoDB: menos control sobre stock y pagos | No está previsto |
| Cloud Run | Corre los dos contenedores, tiene cuota gratuita y admite uso comercial | Vercel gratis: no permite vender. Kubernetes: demasiado para empezar | Consumo alto y constante |
| Cloud Tasks | Reintenta tareas sin un servidor siempre prendido | Redis con Celery: exige un proceso permanente | Miles de tareas por minuto |
| La API no se expone al navegador | Menos superficie de ataque y sesiones más simples | Llamadas directas desde el navegador | Si se crea una app móvil |
| Reparto propio sin integración | Una sola ruta y poco volumen | Correo por API: aporta poco en 38 km | Ventas constantes fuera de la zona |
| Pago en la página del proveedor | La tienda no toca datos de tarjeta | Formulario propio: más riesgo y obligaciones | Si el abandono en ese paso es alto |
| Sandbox real para los cobros | Los errores aparecen contra la API del proveedor, antes de abrir | Un simulador propio: solo prueba lo que supusimos | No está previsto |
| Sistema de diseño propio sobre shadcn/ui | El código queda en el repositorio, se adapta a la marca y parte de una base accesible | Una librería cerrada: más peso y difícil de adaptar. Todo desde cero: más errores de accesibilidad | Al definir la marca |

## Reglas de la API

- Las rutas empiezan con `/api/v1` y usan nombres en inglés y en plural.
- Los errores siguen un formato único, con código, mensaje técnico y `trace_id`. Nunca incluyen detalles internos.
- Crear pedidos, pagos y reembolsos exige el encabezado `Idempotency-Key`.
- Las listas usan paginación por cursor y tienen un máximo por página.
- El contrato OpenAPI se publica en cada versión. Si un cambio rompe el frontend, el control automático falla.
- Todas las rutas exigen una credencial interna de Next.js o de Cloud Tasks. Los webhooks son la excepción y se verifican por separado.

## Tareas en segundo plano

| Tarea | Cuándo corre | Si falla |
| --- | --- | --- |
| Procesar un webhook | Al recibirlo | Reintenta con espera creciente |
| Vencer un pedido | Programada al crear el pedido | La conciliación diaria lo detecta |
| Emitir factura | Al aprobarse el pago | Reintenta y alerta después de 1 hora |
| Enviar email | Con cada evento | Reintenta hasta 24 horas |
| Publicar o terminar banners y promociones | A la hora programada | La fecha también se controla al mostrarlos |
| Copia de seguridad | Todos los días | Alerta inmediata |
| Conciliar pedidos, pagos y facturas | Todos los días | Alerta inmediata |
| Borrar carritos y enlaces vencidos | Una vez por semana | Se corrige en la siguiente |

Las tres últimas usan las tres tareas programadas gratuitas de Cloud Scheduler. El vencimiento de cada pedido usa Cloud Tasks, sin revisar la base cada minuto.

## Valores iniciales

Son puntos de partida. Los que decide el negocio se cambian desde el backoffice.

| Nombre | Valor | Se cambia en |
| --- | --- | --- |
| `CARD_PAYMENT_EXPIRATION_MINUTES` | 30 | Backoffice |
| `TRANSFER_PAYMENT_EXPIRATION_HOURS` | 24 | Backoffice |
| `MAX_UNITS_PER_VARIANT` | 5 | Backoffice |
| `MAX_ACTIVE_BANNERS` | 3 | Backoffice |
| `LOW_STOCK_THRESHOLD` | 3 | Backoffice |
| `STORE_MANAGER_REFUND_LIMIT` | $0 | Backoffice |
| `MAX_DELIVERY_ATTEMPTS` | 2 | Backoffice |
| `INVOICE_CAP_ALERT_PERCENTAGES` | 70 y 90 | Backoffice |
| `CUSTOMER_SESSION_DAYS` | 30 | Código |
| `STAFF_SESSION_HOURS` | 12 | Código |
| `EMAIL_VERIFICATION_HOURS` | 24 | Código |
| `PASSWORD_RESET_MINUTES` | 30 | Código |
| `MAX_LOGIN_ATTEMPTS` | 5 antes de demorar | Código |

# Plan de la tienda online

Una sola tienda para Argentina, con Next.js al frente y FastAPI atrás, que arranca en capas gratuitas y crece sin reescribirse. Este plan define alcance, tecnología y reglas; todavía no se escribe código.

El detalle técnico, el sistema de diseño, las pruebas y los accesos están más abajo, en este mismo archivo.

## Decisiones

| Tema | Elección | Estado |
| --- | --- | --- |
| Modelo | Una sola tienda, venta a consumidor final | Definido |
| Frontend | Next.js con TypeScript | Definido |
| Sistema de diseño | Tokens y componentes propios sobre shadcn/ui, con WCAG 2.2 AA y presupuesto de velocidad | Propuesto |
| Backend | FastAPI, monolito modular | Definido |
| Base de datos | PostgreSQL en Neon | Propuesto |
| Infraestructura | Capas gratuitas al principio, pago por uso al crecer | Definido |
| Condición fiscal | Monotributo de un titular, a confirmar y aún sin activar; sistema listo para responsable inscripto | Definido |
| Catálogo | Productos con variantes y sin variantes | Definido |
| Cobros | Tarjetas con Getnet o Nave, y transferencia con Talo | Propuesto |
| Prueba de cobros | Contra el sandbox de cada proveedor, también en local | Definido |
| Cuotas | 3 y 6 cuotas, con el interés a cargo del cliente | Propuesto |
| Ingreso | Email con contraseña, Google e invitado | Definido |
| Envíos | Reparto propio de Papagayos a Merlo, sin retiro; correo nacional después | Propuesto |
| Emails | Resend | Propuesto |
| Código | En inglés, sin magic strings, con secretos fuera del repositorio | Definido |
| Producto, volumen y precio promedio | No frenan el desarrollo; definen márgenes, stock y tarifas | A confirmar |

## Alcance de la primera versión

La primera versión termina cuando una compra real se cobra, factura, despacha y devuelve sin tocar la base de datos a mano.

| Área | Entra | Queda para después |
| --- | --- | --- |
| Catálogo | Productos con y sin variantes, categorías, fotos, guía de talles, búsqueda por texto | Reseñas, comparador, búsqueda semántica |
| Home y contenidos | Banners programables, promociones con precio rebajado, destacados y páginas informativas | Blog, promociones bancarias y contenido personalizado |
| Compra | Carrito, compra como invitado, tarjeta en 1, 3 y 6 cuotas, transferencia | Cupones, puntos, listas de deseos, suscripciones |
| Cuenta | Registro, verificación, login con contraseña y Google, recuperación, direcciones, historial de pedidos | Varios usuarios por empresa |
| Stock | Un depósito, reserva con vencimiento | Varios depósitos, reposición automática |
| Envío | Reparto propio de Papagayos a Merlo, tarifa y días por localidad, estados y seguimiento | Punto de retiro, correo nacional y cotización automática |
| Posventa | Botón de arrepentimiento, devolución total y cambio de talle desde el backoffice | Devoluciones parciales y cambios autogestionados por el cliente |
| Facturación | Factura C y nota de crédito electrónicas | Facturas A y B, integración con sistema contable |
| Backoffice | Productos, stock, pedidos, reembolsos, usuarios | Reportes avanzados, asistente de IA |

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

El backend es un monolito modular: un solo despliegue, con catorce módulos separados. La lista, los datos de cada uno y el recorrido de una compra están en la sección Módulos y datos.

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

## Envíos

La tienda empieza con reparto propio en la Costa de los Comechingones, de Papagayos a Merlo. No hay retiro al inicio ni integración con un correo.

### Zona de reparto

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

### Cómo calcular el costo

Costo por entrega = (kilómetros de la vuelta × costo por kilómetro + horas × valor de la hora) ÷ entregas de esa vuelta.

La cantidad de entregas pesa más que la distancia. En una vuelta de 38 km:

| Entregas en la vuelta | Kilómetros que paga cada una |
| --- | --- |
| 1 | 38 |
| 5 | 8 |
| 10 | 4 |

Si una vuelta no llega al mínimo de entregas, el sistema avisa y propone pasarla a la fecha siguiente. La decisión la toma una persona, y el cliente recibe el aviso.

### Reglas de entrega

- El cliente elige su localidad de una lista y ve el costo y la próxima fecha antes de pagar. La lista evita confundir Villa de Merlo con Merlo de Buenos Aires.
- La dirección pide referencia, punto en el mapa y teléfono, porque muchas casas no tienen numeración.
- Un campo opcional permite indicar hasta qué día está en la zona, para quien compra durante sus vacaciones.
- Cada vuelta tiene una hora de corte. Un pedido posterior pasa a la fecha siguiente.
- Si la vuelta se suspende por clima o por un problema, un botón la reprograma y avisa a todos los clientes.
- Fuera de zona, la tienda lo informa y guarda la localidad, para saber hacia dónde crecer.
- El domicilio particular nunca se publica en la tienda, los emails ni las etiquetas. Se usa la localidad y un teléfono de contacto.

**Devoluciones:** sin un local, se retiran en la vuelta siguiente. Si es un arrepentimiento, el costo del retiro lo asume la tienda; conviene confirmarlo con el abogado.

### Estados del pedido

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

### Preparación y entrega

1. El sistema muestra los pedidos pagados, ordenados por zona y fecha prometida.
2. El responsable imprime la lista de preparación y la etiqueta con código QR.
3. Al armar el paquete, controla cada SKU y marca el pedido como listo.
4. El repartidor recibe la hoja de ruta del día.
5. En la entrega registra nombre, documento y foto o firma. Esa prueba sirve ante un reclamo o contracargo.

El cliente sigue su pedido desde un enlace en el email, sin necesidad de iniciar sesión.

### Cuándo sumar un correo

Conviene cuando las ventas fuera de zona sean constantes. La primera opción a evaluar es MiCorreo, de Correo Argentino, porque [se da de alta online con DNI o CUIT](https://zendaenvios.com/blog/que-es-micorreo-correo-argentino/) y cotiza por API.

Ese mismo análisis, de un proveedor de integraciones, encontró que la API no entrega etiqueta ni seguimiento. Hay que probarla antes de elegirla y compararla con Andreani. `ShippingProvider` permite agregar cualquiera de los dos junto a las zonas propias.

## Registro, login y permisos

El login con Google usa OpenID Connect (OIDC), que funciona sobre OAuth 2.0. OAuth autoriza el acceso; OIDC confirma quién es la persona.

**Formas de entrar en la primera versión:**

- **Email y contraseña**, con verificación del email y recuperación.
- **Google**, con un botón en registro, login y checkout.
- **Invitado.** Puede comprar sin cuenta y crearla después con el mismo email. Al verificarlo, ve también sus compras anteriores.

**Recorrido del login con Google:**

1. Next.js envía a la persona a Google, con `state`, `nonce` y PKCE.
2. Google devuelve un código temporal.
3. FastAPI cambia ese código por la identidad y valida firma, emisor, destinatario y vencimiento.
4. FastAPI crea la sesión y Next.js la guarda en una cookie `HttpOnly`, `Secure` y `SameSite=Lax`.

**Reglas:**

- La cuenta de Google se identifica por `sub`, no por el email, [como indica Google](https://developers.google.com/identity/openid-connect/openid-connect).
- Si ya existe una cuenta con contraseña, Google se vincula solo si informa el email como verificado y la persona confirma con su contraseña.
- Solo se piden los permisos `openid`, `email` y `profile`.
- Las sesiones se pueden cerrar desde el servidor. Nada se guarda en `localStorage`.
- El equipo interno entra por una ruta separada, con segundo factor obligatorio: un código de un solo uso enviado por email. Registrarse nunca da acceso al backoffice.

### Flujos de la cuenta

| Flujo | Recorrido | Seguridad |
| --- | --- | --- |
| Registro | Nombre, email y contraseña. Recibe un enlace para verificar | El enlace vence en 24 horas y sirve una vez |
| Verificación | Abre el enlace y la cuenta queda activa | Puede pedir otro, con límite de envíos |
| Login | Email y contraseña | Espera creciente después de varios intentos fallidos |
| Olvidé mi contraseña | Ingresa su email y recibe un enlace | La respuesta es la misma, exista o no la cuenta |
| Nueva contraseña | Abre el enlace, la define e inicia sesión | Vence en 30 minutos, sirve una vez y cierra las demás sesiones |
| Cambio de contraseña | Desde la cuenta, con la contraseña actual | Avisa por email |
| Cambio de email | Confirma desde la dirección nueva | Avisa también a la anterior |
| Cuenta creada con Google | Puede agregar una contraseña con el flujo de recuperación | Requiere acceso al email |
| Cierre de cuenta | Lo pide desde su perfil | Se borran sus datos, salvo los que exige la ley |

**Contraseñas:**

- Mínimo 12 caracteres, sin obligar símbolos ni cambios periódicos.
- Se rechazan las que figuran en filtraciones conocidas.
- Se guardan con Argon2id. Nadie del equipo puede verlas.

La recuperación sigue las [recomendaciones de OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html).

**Permisos por rol**, validados siempre en FastAPI:

| Rol | Puede | No puede |
| --- | --- | --- |
| `customer` | Ver y gestionar sus datos y pedidos | Ver datos de otros clientes |
| `support` | Ver pedidos e iniciar devoluciones | Cambiar precios |
| `warehouse` | Preparar, despachar y ajustar stock | Ver datos de cobro |
| `catalog_manager` | Editar productos, fotos y precios | Reembolsar |
| `store_manager` | Catálogo, stock, pedidos y reembolsos hasta un tope | Gestionar usuarios o cambiar medios de cobro |
| `finance` | Reembolsar hasta un tope y conciliar | Gestionar usuarios |
| `admin` | Gestionar usuarios y configuración | Modificar la auditoría |

Una persona puede tener varios roles. Al inicio son dos personas y las dos tienen `admin`. `store_manager` queda definido para la primera persona empleada que opere la tienda; los demás se usan cuando el equipo crezca.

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
4. Al menos tres fotos, y una por color si hay colores.
5. Guía de talles en indumentaria y calzado.
6. Peso y medidas del paquete.

El producto se guarda como borrador hasta completar la lista. Para cargas grandes hay una importación por planilla, que muestra los errores antes de aplicar cambios.

**Al inicio son dos personas**, las dos con rol `admin`. Conviene repartir tareas fijas: una se ocupa de catálogo y consultas, la otra de preparación y reparto.

**Reembolsos:** hasta definir un tope, todo reembolso lo aprueba un `admin` y el límite de `store_manager` es $0. Se cambia desde la configuración cuando haya empleados.

## Convenciones de código

Cada pull request pasa por controles automáticos y por la revisión de otra persona. Si un control falla, el cambio no se integra.

### Idioma

- Todo el código va en inglés: variables, funciones, archivos, tablas, columnas, endpoints, eventos, logs, commits y documentación técnica.
- Los textos que ve el cliente van en español de Argentina, en archivos de traducción (`es-AR`), nunca escritos dentro de los componentes.
- Los términos fiscales sin traducción clara se conservan: `cuit`, `cae`, `iva`.
- La API devuelve códigos de error en inglés, como `OUT_OF_STOCK`. El frontend los traduce.
- El plan se mantiene en español para que lo revisen los dos. `AGENTS.md`, los ADR y la documentación del código van en inglés.

### Sin magic strings ni magic numbers

- Estados, roles, permisos, eventos y códigos de error se definen una sola vez como `StrEnum` en Python.
- El frontend genera sus tipos desde el OpenAPI de FastAPI. No se copian a mano.
- Las constantes viven en el módulo que las usa. No hay un archivo global con todo.
- Los números con significado llevan nombre y unidad: `STOCK_RESERVATION_MINUTES`, `MAX_LOGIN_ATTEMPTS`.
- Las rutas y las claves de caché también salen de constantes o funciones.
- Un texto que se usa una vez y se entiende solo no necesita constante.

| Tipo de valor | Dónde va |
| --- | --- |
| Fijo y parte de la lógica | Constante o enum en el código |
| Cambia entre desarrollo y producción | Variable de entorno |
| Secreto | Secret Manager |
| Lo cambia el negocio | Configuración en la base, editable desde el backoffice |

### Variables de entorno y secretos

- `.env` y sus variantes están en `.gitignore` y en `.dockerignore` desde el primer commit.
- Al repositorio solo sube `.env.example`, con los nombres y sin valores reales.
- La aplicación valida las variables al arrancar, con `pydantic-settings` en FastAPI y Zod en Next.js. Si falta una, no arranca.
- `NEXT_PUBLIC_` se usa solo para datos públicos, porque esos valores llegan al navegador.
- Los secretos de producción viven en Google Secret Manager. GitHub Actions se conecta con OIDC, sin claves permanentes.
- Un control busca secretos antes de cada commit y en cada pull request. Si uno se filtra, se reemplaza; borrarlo del historial no alcanza.

### Dinero y fechas

- Los importes se guardan en centavos como enteros, junto con su moneda. Nunca como decimales flotantes.
- Las fechas se guardan en UTC y se muestran en la hora de Argentina.

### Repositorio y calidad

- Un solo repositorio con `apps/web`, `apps/api`, `infra` y `docs`.
- TypeScript en modo estricto con ESLint y Prettier. Python con Ruff y mypy.
- Commits con el formato Conventional Commits y revisión de otra persona antes de integrar.
- Las pruebas son obligatorias en precios, stock, pagos, permisos y facturación.
- Los cambios en la base se hacen solo con migraciones de Alembic.
- Las decisiones importantes quedan escritas en `docs/adr`, con su motivo.

## Seguridad y trazabilidad

La API no confía en nada que llegue del navegador: precio, stock, descuentos y permisos se recalculan en el servidor.

**Seguridad mínima antes de vender:**

- Límite de intentos en login, códigos, checkout y búsqueda.
- Verificación del origen de cada webhook, más la consulta al proveedor.
- Política de contenido (CSP) estricta y protección contra CSRF.
- Escaneo de dependencias y de imágenes Docker en cada cambio.
- Copia diaria cifrada y una restauración probada antes de salir a producción.
- Entornos separados, sin datos reales de clientes fuera de producción.

**Trazabilidad:** tres registros unidos por un mismo `trace_id`.

| Registro | Responde | Contenido |
| --- | --- | --- |
| Técnico | ¿Qué falló y dónde? | Trazas con OpenTelemetry, logs en JSON y errores |
| De negocio | ¿Qué pasó con este pedido? | Eventos que no se editan: creado, pagado, facturado, despachado, devuelto |
| Auditoría | ¿Quién cambió esto? | Autor, acción, valor anterior y nuevo, y si fue persona, sistema o agente |

Los logs nunca incluyen contraseñas, códigos de acceso, tokens ni datos personales completos. Una conciliación diaria compara pedidos, cobros y facturas.

## Requisitos para vender en Argentina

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

### Límites del monotributo

El tope anual se alcanza rápido vendiendo productos, porque cuenta todo lo facturado y no la ganancia. El sistema tiene que permitir el cambio a responsable inscripto sin rehacer la facturación.

| Límite, [desde agosto de 2026](https://estudiodelamo.com/categorias-monotributo/) | Valor | Con una venta promedio de $60.000 |
| --- | --- | --- |
| Categoría A, facturación anual | $12.009.410 | Unos 200 pedidos por año |
| Categoría K, facturación anual | $126.610.839 | Unos 2.110 pedidos por año |
| [Precio máximo de un producto](https://hruseful.com/convenios-colectivos-de-trabajo/monotributo-categorias-facturacion-y-recategorizacion/) | $716.841 | No aplica |

- El backoffice muestra lo facturado en los últimos 12 meses y avisa al llegar al 70% y al 90% de la categoría.
- Cargar un precio mayor al máximo genera una advertencia.
- La condición fiscal, el tipo de factura y los topes son configuración, no código.

### Dos personas, un solo negocio

**No conviene contar con dos monotributos para duplicar el tope.** Repartir entre dos CUIT las ventas de una misma actividad puede considerarse [desdoblamiento y terminar en la exclusión](https://contasilvia.com/facturar-varias-empresas) del régimen. El monotributo es individual y la tienda sería un único negocio.

Propuesta para revisar con el contador:

- Una sola persona es titular: compra, cobra y factura con su CUIT. Las cuentas de cobro van a su nombre.
- El acuerdo entre los dos queda por escrito: aportes, ganancias y qué pasa si uno se retira.
- Al acercarse al tope, se evalúa pasar a responsable inscripto o formar una sociedad.

**Titular previsto:** quien hoy tiene la cuenta de Galicia, todavía sin confirmar. La otra persona puede abrir una cuenta si terminara siendo titular. Las facturas, las cuentas de cobro y el dominio tienen que quedar a nombre de la misma persona.

El sistema usa un único emisor de facturas, configurable. Cambiar de titular antes de abrir solo implica cargar otras credenciales; después de abrir también obliga a separar numeración e historial.

### Trámites, en orden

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

## Preparación para IA

La primera versión no usa IA, pero deja listos los datos y las acciones para sumarla sin rehacer el backend.

**Desde el principio:**

- Atributos de producto estructurados, como talle, material y medidas, además de la descripción.
- Datos de producto legibles por buscadores y asistentes, con JSON-LD.
- Servicios internos con entradas y salidas tipadas, permisos e idempotencia.
- Historial de eventos completo desde el primer pedido.

**Orden para agregarla:**

1. Búsqueda semántica con `pgvector`, en la misma base.
2. Servidor MCP de solo lectura para catálogo, stock y estado del pedido.
3. Asistente de atención que deriva a una persona cuando no sabe.
4. Acciones que modifican datos, siempre con aprobación humana.

Los permisos van en los servicios, no en las rutas. [Las dependencias de FastAPI no protegen las herramientas MCP](https://fastapi.tiangolo.com/tutorial/mcp/).

## Etapas

Cada etapa se cierra con un resultado que se puede probar, no con una fecha.

| Etapa | Trabajo | Se cierra cuando |
| --- | --- | --- |
| 0. Definición | Pantallas, modelo de datos y consulta con el contador. En paralelo, buscar el producto | Los dos aprueban este plan |
| 1. Base | Repositorio, controles, entornos, despliegue, sistema de diseño básico, cuentas completas, emails de cuenta, roles y auditoría | Una persona se registra, verifica su email, recupera su contraseña y entra con Google en el entorno de prueba |
| 2. Catálogo | Productos, variantes, fotos, stock, backoffice y lista de espera en la home | Se cargan un producto con talles y otro sin variantes, sin ayuda técnica |
| 3. Venta | Carrito, localidades, vueltas de reparto, checkout, cuotas, factura y emails, con cobros en sandbox. Comparar Getnet y Nave | Una compra de prueba recorre todos los estados y queda elegido el medio de cobro |
| 4. Apertura | Producto elegido, trámites, cobros y facturas reales, devoluciones, alertas, copias y prueba de carga | Una compra real se entrega y se devuelve, y una copia se restaura |
| 5. IA | Búsqueda semántica y asistentes | Cada función mejora una métrica elegida antes |

**Producto sin definir.** El desarrollo usa un catálogo de ejemplo con una remera, una zapatilla y una taza. Conviene buscar el producto en paralelo y no al final: una página simple con lista de espera mide el interés antes de comprar stock.

**Supuesto de diseño.** Hasta tener datos reales, se dimensiona para 200 productos y 10 pedidos por día. Entra en las capas gratuitas previstas y se revisa al abrir.

## Preguntas abiertas

Ninguna frena el inicio del desarrollo.

**Para resolver pronto:**

- [x] Localidad de salida

  Cortaderas.
- [ ] Confirmar quién será el titular, junto con el contador.
- [ ] ¿Con qué vehículo se reparte y cuántos kilómetros hace por litro?
- [ ] ¿Qué nombre y dominio tendrá la tienda?
- [ ] ¿Hay logo y colores, o hay que definir la identidad visual?

**Antes de abrir:**

- [ ] Producto, proveedores, precio promedio y margen.
- [ ] Tarifa de envío por localidad y mínimo de entregas por vuelta.
- [ ] Tope de reembolso para un empleado.
- [ ] Pedidos esperados por mes.

## Fuentes

Precios y límites consultados en diciembre de 2026. Conviene confirmarlos con cada proveedor antes de contratar.

- [Comparación de comisiones](https://talo.com.ar/herramientas/calculadora-comisiones-pasarelas), publicada por Talo, que es parte interesada
- [Aranceles de Getnet](https://getnet.net/ar/aranceles)
- [Análisis de Ualá Bis](https://paymentreview.com/reviews/uala-bis/), de un tercero
- [Transferencias en Talo](https://docs.talo.com.ar/transfers)
- [Límites de Neon](https://neon.com/docs/introduction/plans.md)
- [Capas gratuitas de alojamiento](https://flaviocopes.com/hosting-free-tiers/), comparación de un tercero
- [OpenID Connect de Google](https://developers.google.com/identity/openid-connect/openid-connect)
- [MCP en FastAPI](https://fastapi.tiangolo.com/tutorial/mcp/)
- [Disposición 3/2026](https://www.boletinoficial.gob.ar/detalleAviso/primera/338248/20260206?busqueda=1)
- [Términos de Getnet](https://www.getnet.net/ar/legal/terminos-y-condiciones)
- [Checkout de Getnet](https://www.getnet.net/ar/nuestras-soluciones/cobros-online/checkout-para-ecommerce)
- [Precios con tarjeta y cuotas](https://www.chejefe.com/blog/finanzas/recargo-por-pago-con-tarjeta), resumen de un tercero con enlaces a las normas
- [Categorías del monotributo](https://estudiodelamo.com/categorias-monotributo/)
- [Recuperación de contraseña, OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html)
- [MiCorreo y su API](https://zendaenvios.com/blog/que-es-micorreo-correo-argentino/), de un proveedor de integraciones
- [Circuito sur de Merlo](https://surdelsur.com/ar/circuito-sur-merlo/), distancias del corredor
- [Códigos postales 5883](https://codigo-postal.co/en-us/argentina/san-luis/carpinteria/)
- [Cuotas de Nave](https://bankmagazine.com.ar/nave-habilita-cuotas-ultra-accesibles-para-aumentar-el-consumo/), nota de julio de 2026
- [Comisiones de Nave](https://lupapago.com/mercado-pago-vs-nave/), comparación de un tercero
- [Facturar con varios CUIT](https://contasilvia.com/facturar-varias-empresas), de un proveedor de facturación
- [Ingresos Brutos en San Luis](https://dpip.sanluis.gov.ar/rentas_sanluis/?page_id=11860)
- [Sandbox de Talo](https://docs.talo.com.ar/sandbox) y su [simulador](https://docs.talo.com.ar/sandbox/simulator)
- [Sandbox de Nave](https://github.com/MyD-Org/crm-shop/pull/1144), experiencia de un tercero en diciembre de 2026
- [Pruebas con Getnet Argentina](https://urutienda.com/ayuda/cobros/getnet-ar), guía de un tercero
- [Novedades de WCAG 2.2](https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/)
- [Core Web Vitals](https://web.dev/articles/vitals)

# Detalle técnico

Cómo se construye la tienda y por qué se eligió cada pieza.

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

# Sistema de diseño

La tienda y el backoffice comparten los mismos colores, medidas y componentes. Todo cumple WCAG 2.2 AA y entra en un presupuesto de peso que se controla en cada cambio.

La marca todavía no está definida. Los colores de este documento son provisorios y se reemplazan en un solo archivo cuando haya logo.

## Herramientas

| Pieza | Para qué | Por qué |
| --- | --- | --- |
| Tailwind CSS 4 | Convertir los tokens en estilos | Genera solo el CSS que se usa y los tokens quedan como variables |
| shadcn/ui sobre Base UI | Base de los componentes | El código se copia al repositorio y se adapta. Base UI resuelve foco y teclado |
| Storybook | Ver y probar cada componente aislado | Documenta los estados y corre el control de accesibilidad |
| Playwright y axe | Probar pantallas completas | Ya se usan en el resto del plan |
| Lighthouse CI | Controlar velocidad y peso | Frena un cambio que empeora la tienda |

[Base UI es la opción por defecto de shadcn/ui](https://ui.shadcn.com/docs/changelog/2026-07-base-ui-default) desde julio de 2026. Todas estas herramientas tienen versión gratuita. Si más adelante se suma una librería de chat para IA, hay que revisar que sea compatible con Base UI.

## Tokens

Un token es un valor con nombre. Ningún componente usa un color o una medida escrita a mano; un control automático lo rechaza.

| Nivel | Ejemplo | Quién lo usa |
| --- | --- | --- |
| Base | `green-700` | Solo el archivo de tokens |
| Con significado | `color-primary`, `color-text-muted` | Todos los componentes |
| De componente | `button-height` | Un componente, cuando hace falta |

Para cambiar la marca se edita el primer nivel. Los componentes no se tocan.

### Colores provisorios

WCAG AA pide un contraste de 4,5 en texto normal y de 3 en bordes de campos, íconos y foco. Todos los pares cumplen.

| Token | Color | Sobre | Contraste |
| --- | --- | --- | --- |
| `color-text` | `#1F2421` | Blanco | 15,8 |
| `color-text-muted` | `#56605A` | `color-surface` | 6,0 |
| `color-primary` | `#1F5F4A` | Blanco | 7,5 |
| `color-primary-hover` | `#174A3A` | Blanco | 10,1 |
| `color-sale` | `#A63A1E` | Blanco | 6,5 |
| `color-danger` | `#B3261E` | Blanco | 6,5 |
| `color-success` | `#1B6E3C` | Blanco | 6,3 |
| `color-warning` | `#8A5200` | Blanco | 6,4 |
| `color-focus` | `#0B57D0` | `color-surface` | 5,9 |
| `color-control-border` | `#7A857E` | `color-surface` | 3,5 |

`color-surface` es `#F5F6F4`, el fondo gris claro de las secciones. Los colores de estado siempre van con un texto o un ícono, nunca solos.

### Medidas

| Grupo | Valores |
| --- | --- |
| Letra | 14, 16, 18, 20, 24 y 32 px, escritos en `rem`. Texto normal de 16 px |
| Fuente | Una sola familia variable, servida desde la tienda |
| Espacios | 4, 8, 12, 16, 24, 32, 48 y 64 px |
| Bordes redondeados | 4, 8 y 12 px |
| Sombras | 2 niveles: tarjeta y ventana |
| Anchos de pantalla | 640, 768, 1024 y 1280 px |
| Botones y campos | 44 px de alto como mínimo en la tienda |
| Movimiento | 150 y 250 ms, y se anula si la persona pidió menos animaciones |

La primera versión tiene solo tema claro. El oscuro se puede sumar después con otro juego de valores.

## Componentes

| Grupo | Componentes |
| --- | --- |
| Base | Botón, enlace, campo, selector, casilla, opción, ventana, aviso, pestañas, paginación, carga |
| Tienda | Tarjeta de producto, precio, cuotas, selector de variante, cantidad, localidad, fecha de entrega, banner, resumen del pedido, seguimiento |
| Backoffice | Tabla con filtros, etiqueta de estado, formulario por secciones, carga de fotos, confirmación, historial |

**Cada componente define:**

- Sus estados: normal, foco, presionado, deshabilitado, cargando, con error y vacío, según corresponda.
- Su uso con teclado y lo que anuncia un lector de pantalla.
- Sus textos, que vienen de los archivos `es-AR`.
- Una historia en Storybook por cada estado, con su prueba.

**Reglas de uso:**

- Antes de crear uno nuevo, se revisa si alcanza con uno existente.
- Un componente pasa al sistema cuando lo usan dos pantallas.
- `Price` es el único que muestra importes, y `OrderStatus` el único que muestra estados. Así se ven igual en la tienda, la cuenta y el backoffice.
- Los emails usan los mismos colores y textos, con plantillas propias, porque los programas de correo no admiten el mismo CSS.

## Accesibilidad

La meta es WCAG 2.2 nivel AA en la tienda, el backoffice y los emails.

| Tema | Cómo se aplica |
| --- | --- |
| Teclado | Se puede comprar sin mouse. El foco siempre se ve y sigue el orden de la pantalla |
| Foco tapado | El encabezado fijo y la barra de compra no cubren el elemento activo |
| Zoom | Funciona al 200% y en 320 px de ancho, sin desplazamiento horizontal |
| Zonas táctiles | La norma pide 24 px. La tienda usa 44 px en las acciones principales |
| Formularios | Etiqueta siempre visible. El error dice qué pasó y cómo corregirlo, junto al campo |
| Talles y colores | Cada opción tiene nombre. Sin stock se anuncia como no disponible, no solo en gris |
| Precios rebajados | El lector dice “precio anterior” y “precio actual” |
| Cambios en pantalla | Carrito, stock y vencimientos se anuncian sin mover el foco |
| Datos repetidos | El checkout no vuelve a pedir lo que la persona ya cargó |
| Login | Permite pegar la contraseña y usar un gestor. No hay acertijos |
| Arrastrar | Ordenar fotos y banners también se puede con botones |
| Ayuda | Contacto y ayuda están siempre en el mismo lugar |
| Imágenes | Texto alternativo obligatorio al cargar, o marcada como decorativa |
| Idioma | Las páginas declaran `es-AR` |

Foco tapado, zonas táctiles, datos repetidos, login, arrastrar y ayuda son [criterios que agregó WCAG 2.2](https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/).

**La página de pago es del proveedor**, así que la tienda no puede corregirla. Su uso con teclado y lector de pantalla se evalúa al comparar Getnet y Nave.

**Revisión manual al cerrar cada etapa:** una compra completa solo con teclado, una con NVDA en Windows, una con VoiceOver en iPhone y una con TalkBack en Android. Las herramientas automáticas no detectan todos los problemas.

## Velocidad

Las metas son las de [Core Web Vitals](https://web.dev/articles/vitals), medidas en celular y para el 75% de las visitas.

| Medida | Qué indica | Meta |
| --- | --- | --- |
| LCP | Cuánto tarda en verse lo principal | 2,5 segundos o menos |
| INP | Cuánto tarda en responder a un toque | 200 ms o menos |
| CLS | Cuánto se mueve la pantalla al cargar | 0,1 o menos |

**Presupuesto por página de la tienda**, comprimido. Son valores propuestos y se ajustan con la primera medición:

| Recurso | Máximo |
| --- | --- |
| JavaScript inicial | 170 KB |
| CSS | 30 KB |
| Fuentes | 60 KB |
| Imagen principal en celular | 150 KB |
| Foto de una tarjeta | 40 KB |
| Página completa al abrir | 900 KB |

**Cómo se logra:**

- Las páginas del catálogo llegan armadas desde el servidor y quedan en la caché de Cloudflare. Así la mayoría de las visitas no espera a que despierte un contenedor.
- Solo llevan JavaScript las partes que lo necesitan: variantes, carrito, filtros y formularios.
- Al cargar una foto se generan varios tamaños en AVIF y WebP, y se guardan en R2. No se procesan en cada visita, lo que también ahorra cuota de Cloud Run.
- Toda imagen reserva su espacio. Solo la principal se carga con prioridad.
- Los mapas y las mediciones se cargan después, y solo donde se usan.

## Controles automáticos

| Control | Qué frena el cambio | Cuándo corre |
| --- | --- | --- |
| Reglas de código | Un color o una medida fuera de los tokens, o un error de accesibilidad en el código | En cada cambio |
| Contraste de tokens | Un par por debajo de 4,5 en texto o 3 en controles | Al cambiar los tokens |
| Storybook con axe | Cualquier error de accesibilidad en un componente | En cada cambio |
| Comparación visual | Una diferencia que nadie aprobó | En cada cambio de componentes |
| Playwright con axe | Errores en home, producto, carrito, checkout, cuenta y backoffice | Antes de cada publicación |
| Lighthouse CI | Accesibilidad menor a 100, velocidad menor a 90 o presupuesto superado | En cada cambio de la tienda |

Desde la apertura también se miden visitas reales con `web-vitals`, porque el laboratorio no refleja los celulares ni la conexión de la zona.

## Orden de trabajo

1. **Base:** tokens, componentes básicos, Storybook y controles. Va en la etapa 1, antes de la primera pantalla.
2. **Catálogo:** componentes de producto y de backoffice, con la etapa 2.
3. **Venta:** checkout, entrega y seguimiento, con la etapa 3.
4. **Marca:** al definir logo y colores se cambian los tokens, y los controles verifican el contraste.

Los tokens viven en `apps/web/src/styles/tokens.css` y los componentes en `apps/web/src/components/ui`.

# Pruebas y despliegue

Nada llega a producción sin pasar los controles automáticos, y todo cambio se puede deshacer.

## Tipos de prueba

El esfuerzo se concentra en dinero, stock, permisos y facturas, donde un error cuesta caro.

| Prueba | Qué controla | Herramienta | Cuándo corre |
| --- | --- | --- | --- |
| Unitaria | Precios, promociones, cuotas, estados y permisos | pytest, Vitest | En cada cambio |
| Integración | Módulos con una base PostgreSQL real | pytest con Testcontainers | En cada cambio |
| Contrato | Que la API cumpla lo publicado y el frontend no se rompa | Schemathesis y cliente generado | En cada cambio |
| Proveedores | Getnet o Nave, Talo, ARCA y Resend | El sandbox de cada uno; respuestas grabadas de ese sandbox para repetir casos | Sandbox en cada cambio de pagos o facturas, y todas las noches |
| Recorrido completo | Comprar, pagar, despachar y devolver | Playwright, en celular y computadora | Antes de cada publicación |
| Accesibilidad | Teclado, contraste y lectores de pantalla | axe en Storybook y Playwright, más revisión manual | Componentes en cada cambio; pantallas antes de publicar |
| Visual | Que un cambio no altere otros componentes | Capturas de Playwright sobre Storybook | En cada cambio de componentes |
| Velocidad | Metas de carga y peso de cada página | Lighthouse CI | En cada cambio de la tienda |
| Seguridad | Secretos, dependencias, imágenes y permisos | Gitleaks, Trivy, pruebas propias | En cada cambio |
| Carga | Comportamiento con muchos clientes a la vez | k6 | Antes de abrir y antes de una campaña |
| Manual | Que una persona real entienda y complete la compra | Guía escrita | Al cerrar cada etapa |

**Reglas:**

- Ninguna prueba usa datos reales ni cobra dinero real, salvo la compra final de apertura.
- Un error corregido suma una prueba que lo reproduce.
- Los módulos de precios, stock, pagos y permisos exigen 90% de cobertura. En el resto se revisa que esté probado lo importante.
- Una prueba que falla a veces se arregla o se quita. No se ignora.
- Las pruebas controlan la hora y los datos aleatorios, para que den siempre lo mismo.

## Casos obligatorios

La tienda no abre si alguno de estos casos falla.

| Área | Casos |
| --- | --- |
| Stock | 20 compras simultáneas de la última unidad venden una sola. El vencimiento devuelve la reserva |
| Precio | Un importe alterado en el navegador se ignora. La promoción vence en la hora exacta. No se suman descuentos |
| Cuotas | Las cuotas suman el total sin perder centavos. Un pago único cuesta igual con cualquier medio |
| Pagos | Aprobado, rechazado, abandonado, repetido, tardío, por importe distinto y reembolsado |
| Webhooks | Uno falso se rechaza. Uno repetido no duplica el pedido |
| Facturas | Emisión correcta, ARCA caído, rechazo y nota de crédito. Nunca dos facturas para un pedido |
| Cuentas | Enlace usado o vencido, email inexistente, vinculación con Google y cierre de sesiones |
| Permisos | Cada rol contra cada acción. Un cliente no puede ver el pedido de otro |
| Entregas | Localidad fuera de zona, hora de corte, feriado, vuelta suspendida y segundo intento |
| Estados | Todos los cambios permitidos funcionan y todos los demás se rechazan |
| Arrepentimiento | Funciona sin cuenta, da un número de trámite y respeta los 10 días |
| Home | Un banner aparece y desaparece en su horario. Un bloque vacío no se muestra |
| Emails | Cada evento envía uno solo, con los datos correctos |
| Copias | Una copia se restaura en otra base y los totales coinciden |

**Prueba de carga inicial:** 50 clientes navegando y 10 compras por minuto durante 15 minutos. El 95% de las respuestas del catálogo tarda menos de 500 ms y no hay ningún pedido duplicado. Se corre en un entorno temporal, porque la base gratuita puede agotarse.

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

## Entornos

| Entorno | Para qué | Datos y servicios |
| --- | --- | --- |
| Local | Programar | Docker Compose con PostgreSQL y un buzón de email local. Cobros contra el sandbox |
| Revisión | Probar cada pull request | Una rama temporal de Neon, con datos inventados. Sandbox si el cambio toca pagos |
| Prueba | Ensayar la versión completa | Sandbox de los medios de cobro y ARCA de homologación |
| Producción | Vender | Cuentas y claves reales, con acceso restringido |

Prueba y producción usan proyectos separados de Google Cloud. Google también [lo exige para el login](https://developers.google.com/identity/verification/authentication-policy-compliance?hl=en). El entorno de prueba pide contraseña y no aparece en buscadores.

## Despliegue

1. Un pull request corre formato, tipos, pruebas, accesibilidad, velocidad, construcción y seguridad.
2. Otra persona lo revisa y lo aprueba.
3. Al integrarse, se publica solo en el entorno de prueba.
4. Corre el recorrido completo con Playwright.
5. Una persona aprueba el pase a producción.
6. Se aplican las migraciones y se publica **la misma imagen** ya probada.
7. La versión nueva recibe primero una parte de las visitas. Si no hay errores, recibe todas.

**Vuelta atrás:** Cloud Run conserva la versión anterior y se vuelve a ella en minutos. Las migraciones se hacen en dos pasos: primero agregar, y borrar lo viejo en una publicación posterior. Así la versión anterior sigue funcionando.

**Límite a tener en cuenta:** GitHub gratis incluye [2.000 minutos por mes](https://docs.github.com/en/get-started/learning-about-github/githubs-plans), y las reglas para impedir cambios sin revisión en repositorios privados requieren un plan pago. Hasta contratarlo, el equipo respeta la regla por acuerdo y el despliegue a producción queda siempre manual.

## Cuándo un trabajo está terminado

- Cumple lo pedido y tiene pruebas de los casos normales y de error.
- Respeta las convenciones: inglés, constantes, textos en `es-AR` y sin secretos.
- Controla permisos y registra auditoría si cambia datos.
- Usa el sistema de diseño, funciona en celular y con teclado, y respeta el presupuesto de velocidad.
- Si toca pagos, pasó contra el sandbox del proveedor.
- Tiene logs y alertas si puede fallar en producción.
- Actualiza la documentación y otra persona lo probó en el entorno de prueba.

## Monitoreo y alertas

Las alertas llegan por email a las dos personas y siempre dicen qué hacer.

| Alerta | Se activa cuando | Primera acción |
| --- | --- | --- |
| Tienda caída | Falla 2 controles seguidos | Volver a la versión anterior |
| Compras con error | Más de 3 en 10 minutos | Revisar el estado del proveedor de pago |
| Pago aprobado sin pedido | Aparece uno | Resolverlo a mano el mismo día |
| Factura pendiente | Pasa 1 hora | Revisar ARCA y reintentar |
| Email rebotado | Aparece uno en un pedido | Llamar al cliente |
| Consumo de la base | Llega al 70% de la cuota | Pasar al plan pago antes de que se suspenda |
| Gasto de la nube | Supera USD 5, 10 y 20 en el mes | Buscar el servicio que lo genera |
| Copia de seguridad | No termina | Repetirla y revisar la causa |

**Herramientas gratuitas:** Sentry para errores, con [5.000 por mes y un usuario](https://sentry.io/pricing/), y [Grafana Cloud](https://grafana.com/products/cloud/free-tier) para logs y trazas, con 14 días de historial. La auditoría y los eventos de pedidos no dependen de ellas: quedan en la base.

## Contingencias

| Problema | Plan |
| --- | --- |
| La base gratuita se suspende | Pasar a Neon pago, que no exige mínimo mensual. Los datos no se borran |
| Se filtra una clave | Reemplazarla, revisar su uso y registrar lo ocurrido |
| Se pierde la base | Restaurar la última copia y completar con los datos de los proveedores |
| No se puede repartir | Suspender la vuelta y avisar a todos con un botón |
| Una persona pierde el acceso | La otra entra con su propia cuenta de administrador |
| Error grave en ventas | Activar el modo mantenimiento, que pausa el checkout y deja ver el catálogo |

La copia diaria implica que, en el peor caso, se pierde hasta un día de datos. Al empezar a vender todas las semanas conviene pasar al plan pago de Neon, con recuperación más fina.

# Accesos y agente de IA

Las personas abren cuentas, aceptan términos, prueban su identidad y pagan. El agente configura y programa con permisos limitados, y nunca accede a producción.

## Quién consigue cada acceso

Las etapas son las del plan: 0 definición, 1 base, 2 catálogo, 3 venta y 4 apertura.

| Acceso | Qué consigue la persona | Qué puede hacer el agente | Etapa |
| --- | --- | --- | --- |
| Dominio `.com.ar` | Registrarlo en [NIC Argentina](https://hubert.com.ar/guias/como-registrar-un-dominio-com-ar) con CUIT y clave fiscal nivel 2. Cuesta $8.500 por año | Preparar los registros DNS | 0 |
| Email de la empresa | Crear una casilla común para todas las cuentas | Nada | 0 |
| GitHub | Crear la organización e invitar a los dos | Repositorio, flujos y plantillas | 1 |
| Google Cloud | Cuenta con tarjeta, dos proyectos y alertas de gasto | Recursos con Terraform en el proyecto de prueba | 1 |
| Login con Google | Crear las credenciales y [verificar la marca](https://support.google.com/cloud/answer/9110914) | Dar las direcciones exactas a cargar y programar el login | 1 |
| Neon | Crear la cuenta y una clave limitada al proyecto de prueba | Base, ramas temporales y migraciones | 1 |
| Cloudflare | Crear la cuenta y un token limitado | DNS, proxy, caché y R2 de prueba | 1 |
| Resend | Crear la cuenta y una clave de prueba | Plantillas, dominio de envío y pruebas | 1 |
| Sentry y Grafana | Crear las cuentas | Configurar errores, tableros y alertas | 1 |
| ARCA de prueba | Adherir WSASS y sacar el certificado con su clave fiscal | Generar el pedido de certificado e integrar la facturación | 3 |
| Sandbox de Talo | Crear la cuenta en `sandbox.talo.com.ar` y generar `client_id`, `client_secret` y `user_id` | Integrar y probar contra el sandbox | 3 |
| Sandbox de Getnet | Pedir a un ejecutivo credenciales de preproducción de Web Checkout y tarjetas de prueba | Integrar y correr la comparación | 3 |
| Sandbox de Nave | Pedir credenciales de sandbox y acceso al portal de desarrolladores | Integrar y correr la comparación | 3 |
| Monotributo e Ingresos Brutos | Inscribirse con el contador | Nada | 4 |
| ARCA real | Certificado, punto de venta y permiso, con clave fiscal nivel 3 | Dar la guía paso a paso | 4 |
| Cobros reales | Contratos y cuentas a nombre del titular | Preparar la lista de control | 4 |
| Textos legales | Aprobar términos y privacidad con el abogado | Escribir borradores | 4 |
| Fotos y textos de productos | Fotos propias y datos reales | Ordenar, recortar y proponer descripciones | 4 |

**ARCA de prueba se puede pedir antes del monotributo.** [WSASS](https://www.afip.gov.ar/ws/WSASS/WSASS_como_adherirse.pdf) pide la clave fiscal de una persona, nivel 2 o superior, y no se puede delegar. Su guía no menciona otro requisito; hay que confirmarlo al hacerlo.

**A nombre de quién:** el dominio, ARCA y los cobros van a nombre del titular. Las cuentas técnicas se abren con la casilla común y tienen a las dos personas como administradoras.

**Protección:** todas las cuentas usan segundo factor. Las claves y los códigos de recuperación se guardan en un gestor de contraseñas compartido, nunca en chats ni emails.

## Variables de entorno

El repositorio incluye solo `.env.example`, con estos nombres y sin valores. En la columna Secreto, “sí” significa que en la nube se guarda en Secret Manager.

| Variable | Aplicación | Secreto |
| --- | --- | --- |
| `APP_ENV` | Las dos | No |
| `NEXT_PUBLIC_SITE_URL` | Web | No |
| `API_BASE_URL` | Web | No |
| `SESSION_SECRET` | Las dos | Sí |
| `INTERNAL_API_TOKEN` | Las dos | Sí |
| `DATABASE_URL` | API | Sí |
| `GOOGLE_CLIENT_ID` | API | No |
| `GOOGLE_CLIENT_SECRET` | API | Sí |
| `CARD_PAYMENT_PROVIDER` | API | No |
| `PAYMENTS_ENV` | API | No |
| `GETNET_API_BASE_URL`, `NAVE_API_BASE_URL`, `TALO_API_BASE_URL` | API | No |
| `GETNET_CLIENT_ID`, `GETNET_CLIENT_SECRET` | API | Sí |
| `GETNET_WEBHOOK_USER`, `GETNET_WEBHOOK_PASSWORD` | API | Sí |
| `NAVE_CLIENT_ID`, `NAVE_CLIENT_SECRET` | API | Sí |
| `TALO_CLIENT_ID`, `TALO_CLIENT_SECRET`, `TALO_USER_ID` | API | Sí |
| `ARCA_ENV`, `ARCA_CUIT`, `ARCA_POINT_OF_SALE` | API | No |
| `ARCA_CERTIFICATE`, `ARCA_PRIVATE_KEY` | API | Sí |
| `RESEND_API_KEY`, `RESEND_WEBHOOK_SECRET` | API | Sí |
| `R2_ACCOUNT_ID`, `R2_BUCKET` | API | No |
| `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` | API | Sí |
| `CLOUD_TASKS_QUEUE` | API | No |
| `SENTRY_DSN` | Las dos | No |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | Las dos | No |
| `OTEL_EXPORTER_OTLP_HEADERS` | Las dos | Sí |

Cada entorno tiene sus propios valores. En local alcanza con las claves del sandbox de cobros; la base y el buzón de email corren en la computadora. Las etapas de base y catálogo no necesitan ninguna clave de cobro.

## Reglas para el agente de IA

El agente trabaja como un desarrollador más: propone cambios en una rama y una persona los aprueba.

| Puede solo | Necesita aprobación | Nunca |
| --- | --- | --- |
| Leer el repositorio y el plan | Agregar una dependencia | Acceder a claves o datos de producción |
| Escribir código, pruebas y documentación | Cambiar la base o borrar datos de prueba | Integrar o publicar sin una persona |
| Correr pruebas en local | Modificar permisos, pagos o facturación | Abrir cuentas o aceptar términos |
| Abrir un pull request | Crear recursos en la nube de prueba | Pagar, cobrar o reembolsar |
| Proponer migraciones | Cambiar estas reglas | Pedir contraseñas o códigos por chat |

**Por qué estos límites:** el agente puede leer instrucciones engañosas en una página o en una dependencia. Si no tiene acceso a producción, el daño posible queda acotado.

**Cómo se le entrega una clave de prueba:** la persona la guarda en su archivo `.env` local o en Secret Manager. El agente usa el nombre de la variable y no necesita ver el valor. Las claves tienen permisos mínimos y vencimiento.

**Forma de trabajo:**

1. Cada tarea indica objetivo, límites, criterios de aceptación y sección del plan.
2. El agente explica su plan antes de cambios grandes.
3. Los cambios son chicos y tratan un solo tema.
4. El pull request dice qué cambió, cómo se probó y qué riesgo tiene.
5. Pagos, permisos, facturas y migraciones los revisa una persona línea por línea.

`AGENTS.md` resume estas reglas, las convenciones y los comandos del proyecto, para que cualquier agente las siga. El plan completo se guarda en `docs/plan`, dividido por tema, para que lea solo lo que necesita.

## Lista para las personas

**Antes de programar:**

- [ ] Consultar al contador sobre el titular, el monotributo e Ingresos Brutos.
- [ ] Elegir nombre, revisar que la marca esté libre y registrar el dominio.
- [ ] Crear la casilla común y el gestor de contraseñas.
- [ ] Verificar que la clave fiscal del titular sea nivel 3.
- [ ] Crear la cuenta de sandbox de Talo, y pedir a Getnet y Nave sus credenciales de sandbox. Preguntar si las dan antes de activar el monotributo.

**Durante la base:**

- [ ] Abrir GitHub, Google Cloud, Neon, Cloudflare, Resend, Sentry y Grafana.
- [ ] Activar segundo factor y sumar a la otra persona como administradora.
- [ ] Configurar alertas de gasto antes de crear recursos.
- [ ] Crear las credenciales de Google y las claves de prueba.

**Antes de la etapa de venta:**

- [ ] Sacar el certificado de prueba de ARCA.
- [ ] Definir localidades, tarifas, días y hora de corte.
- [ ] Tener las claves de sandbox de Talo y, al menos, las de Getnet o Nave.

**Antes de abrir:**

- [ ] Activar el monotributo e Ingresos Brutos, y consultar la habilitación municipal.
- [ ] Obtener las cuentas reales de cobro y el certificado real de ARCA.
- [ ] Cargar productos, fotos, banners y páginas legales aprobadas.
- [ ] Verificar la marca en Google para que el login muestre el nombre de la tienda.
- [ ] Hacer la compra real completa y restaurar una copia.

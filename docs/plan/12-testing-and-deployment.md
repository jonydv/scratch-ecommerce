---
title: "Pruebas y despliegue"
read_when: "Pruebas, entornos, publicación, alertas o contingencias"
updated: 2026-12-29
language: es-AR
---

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

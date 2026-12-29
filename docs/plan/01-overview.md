---
title: "Resumen, alcance y etapas"
read_when: "Siempre, antes de la primera tarea"
updated: 2026-12-29
language: es-AR
---

# Resumen, alcance y etapas

Una sola tienda para Argentina, con Next.js al frente y FastAPI atrás, que arranca en capas gratuitas y crece sin reescribirse. Este plan define alcance, tecnología y reglas; todavía no se escribe código.

El resto está en los demás archivos de esta carpeta. El índice es [README.md](README.md).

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

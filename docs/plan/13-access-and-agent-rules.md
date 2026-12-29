---
title: "Accesos, variables y reglas del agente"
read_when: "Claves, variables de entorno o permisos del agente"
updated: 2026-12-29
language: es-AR
---

# Accesos, variables y reglas del agente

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
| `SESSION_SECRET` | API | Sí |
| `INTERNAL_API_TOKEN` | Las dos | Sí |
| `DATABASE_URL` | API | Sí |
| `SITE_URL` | API | No |
| `SMTP_HOST`, `SMTP_PORT`, `EMAIL_FROM` | API | No |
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
| `TASKS_CALLER_EMAIL`, `API_PUBLIC_URL` | API | No |
| `SITE_ACCESS_PASSWORD` | Web | Sí |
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

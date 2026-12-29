---
title: "Registro, login y permisos"
read_when: "Cuentas, sesiones, Google, contraseñas o roles"
updated: 2026-12-29
language: es-AR
---

# Registro, login y permisos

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

## Flujos de la cuenta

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

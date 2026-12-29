---
title: "Índice del plan"
read_when: "Siempre, para elegir qué archivo leer"
updated: 2026-12-29
language: es-AR
---

# Plan de la tienda online

Una sola tienda para Argentina, con Next.js al frente y FastAPI atrás. Este plan define alcance, tecnología y reglas. Está aprobado y la etapa 1 está en curso. Las decisiones posteriores quedan en [docs/adr](../adr/).

## Qué leer

| Archivo | Tema | Leer cuando la tarea toca |
| --- | --- | --- |
| [01-overview.md](01-overview.md) | Resumen, alcance y etapas | Siempre, antes de la primera tarea |
| [02-architecture.md](02-architecture.md) | Arquitectura e infraestructura | Servicios, despliegue, API, tareas en segundo plano o valores iniciales |
| [03-domain-model-and-states.md](03-domain-model-and-states.md) | Módulos, datos, compra y estados | Tablas, módulos, recorrido de una compra o cambios de estado |
| [04-catalog-and-content.md](04-catalog-and-content.md) | Catálogo, home y contenidos | Productos, variantes, promociones, banners o pantallas |
| [05-payments.md](05-payments.md) | Cobros, cuotas y sandbox | Medios de pago, cuotas, webhooks o reembolsos |
| [06-shipping.md](06-shipping.md) | Envíos | Localidades, tarifas, vueltas de reparto o entregas |
| [07-auth-and-permissions.md](07-auth-and-permissions.md) | Registro, login y permisos | Cuentas, sesiones, Google, contraseñas o roles |
| [08-emails-and-operations.md](08-emails-and-operations.md) | Emails y operación diaria | Notificaciones o tareas del backoffice |
| [09-design-system.md](09-design-system.md) | Sistema de diseño | Cualquier pantalla, componente, estilo o imagen |
| [10-coding-conventions.md](10-coding-conventions.md) | Convenciones de código | Siempre, antes de escribir código |
| [11-security-and-traceability.md](11-security-and-traceability.md) | Seguridad y trazabilidad | Entradas externas, datos personales, logs o auditoría |
| [12-testing-and-deployment.md](12-testing-and-deployment.md) | Pruebas y despliegue | Pruebas, entornos, publicación, alertas o contingencias |
| [13-access-and-agent-rules.md](13-access-and-agent-rules.md) | Accesos, variables y reglas del agente | Claves, variables de entorno o permisos del agente |
| [14-legal-and-tax.md](14-legal-and-tax.md) | Requisitos para vender en Argentina | Facturación, monotributo, arrepentimiento o datos personales |
| [15-ai-readiness.md](15-ai-readiness.md) | Preparación para IA | Búsqueda semántica, MCP o asistentes |
| [16-sources.md](16-sources.md) | Fuentes | Verificar un precio, un límite o una norma |

## Cómo interpretar el plan

- **Definido:** se respeta. Cambiarlo requiere la aprobación de una persona y un ADR.
- **Propuesto:** se usa como punto de partida. Si aparece un problema, se avisa antes de cambiarlo.
- **A confirmar** o **Por definir:** no se inventa un valor. Se pregunta, o se deja como configuración sin valor.
- Los precios, límites y normas se consultaron en diciembre de 2026. Se verifican antes de depender de ellos.

## Qué falta definir

La lista completa está en [01-overview.md](01-overview.md), en Preguntas abiertas. Las que más afectan al código:

- Nombre, dominio, logo y colores de la tienda.
- Titular y condición fiscal.
- Getnet o Nave para las tarjetas.
- Tarifas de envío, días de reparto y hora de corte.
- Tope de reembolso para un empleado. Hasta definirlo es $0.

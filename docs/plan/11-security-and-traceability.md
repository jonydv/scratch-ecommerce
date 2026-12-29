---
title: "Seguridad y trazabilidad"
read_when: "Entradas externas, datos personales, logs o auditoría"
updated: 2026-12-29
language: es-AR
---

# Seguridad y trazabilidad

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

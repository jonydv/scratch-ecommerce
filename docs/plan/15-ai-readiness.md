---
title: "Preparación para IA"
read_when: "Búsqueda semántica, MCP o asistentes"
updated: 2026-12-29
language: es-AR
---

# Preparación para IA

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

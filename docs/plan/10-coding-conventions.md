---
title: "Convenciones de código"
read_when: "Siempre, antes de escribir código"
updated: 2026-12-29
language: es-AR
---

# Convenciones de código

Cada pull request pasa por controles automáticos y por la revisión de otra persona. Si un control falla, el cambio no se integra.

## Idioma

- Todo el código va en inglés: variables, funciones, archivos, tablas, columnas, endpoints, eventos, logs, commits y documentación técnica.
- Los textos que ve el cliente van en español de Argentina, en archivos de traducción (`es-AR`), nunca escritos dentro de los componentes.
- Los términos fiscales sin traducción clara se conservan: `cuit`, `cae`, `iva`.
- La API devuelve códigos de error en inglés, como `OUT_OF_STOCK`. El frontend los traduce.
- El plan se mantiene en español para que lo revisen los dos. `AGENTS.md`, los ADR y la documentación del código van en inglés.

## Sin magic strings ni magic numbers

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

## Variables de entorno y secretos

- `.env` y sus variantes están en `.gitignore` y en `.dockerignore` desde el primer commit.
- Al repositorio solo sube `.env.example`, con los nombres y sin valores reales.
- La aplicación valida las variables al arrancar, con `pydantic-settings` en FastAPI y Zod en Next.js. Si falta una, no arranca.
- `NEXT_PUBLIC_` se usa solo para datos públicos, porque esos valores llegan al navegador.
- Los secretos de producción viven en Google Secret Manager. GitHub Actions se conecta con OIDC, sin claves permanentes.
- Un control busca secretos antes de cada commit y en cada pull request. Si uno se filtra, se reemplaza; borrarlo del historial no alcanza.

## Dinero y fechas

- Los importes se guardan en centavos como enteros, junto con su moneda. Nunca como decimales flotantes.
- Las fechas se guardan en UTC y se muestran en la hora de Argentina.

## Repositorio y calidad

- Un solo repositorio con `apps/web`, `apps/api`, `infra` y `docs`.
- TypeScript en modo estricto con ESLint y Prettier. Python con Ruff y mypy.
- Commits con el formato Conventional Commits y revisión de otra persona antes de integrar.
- Las pruebas son obligatorias en precios, stock, pagos, permisos y facturación.
- Los cambios en la base se hacen solo con migraciones de Alembic.
- Las decisiones importantes quedan escritas en `docs/adr`, con su motivo.

---
title: "Sistema de diseño"
read_when: "Cualquier pantalla, componente, estilo o imagen"
updated: 2026-12-30
language: es-AR
---

# Sistema de diseño

La tienda y el backoffice comparten los mismos colores, medidas y componentes. Todo cumple WCAG 2.2 AA y entra en un presupuesto de peso que se controla en cada cambio.

El estilo se llama **Pulso** (lima sobre casi negro, formas muy redondeadas), con tema claro y oscuro. Se eligió sobre el [boceto](../design/propuesta.html). El logo todavía no existe; cuando esté, los colores se cambian en un solo archivo.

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

### Colores

WCAG AA pide un contraste de 4,5 en texto normal y de 3 en bordes de campos, íconos y foco. Un test revisa todos los pares en los dos temas, así que la tabla no repite las cifras.

| Token | Claro | Oscuro | Uso |
| --- | --- | --- | --- |
| `color-background` | `#F3F4EE` | `#0B0C0A` | Fondo de la página |
| `color-card` | `#FFFFFF` | `#151713` | Tarjetas, campos y ventanas |
| `color-surface` | `#E9EBE1` | `#1F221B` | Zonas secundarias |
| `color-text` | `#0D0F0C` | `#F2F5EA` | Texto |
| `color-text-muted` | `#4F5449` | `#A8AE9D` | Texto secundario |
| `color-primary` | `#0D0F0C` | `#D2FA45` | Acción principal y enlaces |
| `color-on-primary` | `#D2FA45` | `#0D0F0C` | Texto sobre la acción principal |
| `color-accent` | `#D2FA45` | `#D2FA45` | Bloques de marca y opción elegida |
| `color-sale` | `#B80F45` | `#FF7BA3` | Precio rebajado |
| `color-danger` | `#B3261E` | `#FF8A80` | Errores y borrar |
| `color-focus` | `#0B57D0` | `#9CC0FF` | Foco del teclado |

**El lima nunca se usa como texto sobre fondo claro**, porque no se lee. Los colores de estado siempre van con un texto o un ícono, nunca solos.

**Tema:** sigue al del sistema hasta que la persona lo cambia con el botón, y esa elección se recuerda en su navegador.

### Medidas

| Grupo | Valores |
| --- | --- |
| Letra | 14, 16, 18, 20, 24, 32, 40 y 72 px, escritos en `rem`. Texto normal de 16 px |
| Fuente | Figtree para el texto y Bricolage Grotesque 800 para los títulos, servidas desde la tienda |
| Espacios | 4, 8, 12, 16, 24, 32, 48 y 64 px |
| Bordes redondeados | 6, 14 y 24 px; los botones, redondos |
| Sombras | 2 niveles: tarjeta y ventana |
| Anchos de pantalla | 640, 768, 1024 y 1280 px |
| Botones y campos | 44 px de alto como mínimo en la tienda |
| Movimiento | 150 y 250 ms, y se anula si la persona pidió menos animaciones |

Cada color se define una vez como `light-dark(claro, oscuro)`, así que ningún componente sabe qué tema está activo.

**Celular y computadora:** en pantallas angostas la navegación va abajo, al alcance del pulgar; desde 768 px va arriba. El backoffice tiene su propio menú y no muestra el de la tienda.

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

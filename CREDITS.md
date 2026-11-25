# Créditos

## Referencia de diseño: teo-lin/translate-renpy

- Repositorio: `https://github.com/teo-lin/translate-renpy`
- Commit estudiado: `6e04748f0f5f961e16f31f180e7ca761140df51b`
- Licencia detectada: **MIT** (`Copyright (c) 2025 teolin`), archivo `LICENSE`
  del repositorio de referencia.

### Uso en LinguaForge

La licencia MIT permite adaptar fragmentos. **No se copió código**: solo
inspiración de diseño, sin código copiado. Se estudió el pipeline
`Config → Extract → Translate → Correct → Merge` y la idea de una etapa
explícita de revisión ("Correct"). La implementación de LinguaForge se
escribió desde cero, con una arquitectura de núcleo y plugins que no replica
la estructura monolítica ni el acoplamiento a un proveedor del repositorio
original.

Por tanto, la tabla de archivos adaptados queda vacía:

| Archivo origen | Archivo destino | Qué se modificó |
|---|---|---|
| _(ninguno)_ | _(ninguno)_ | _(ninguno)_ |

## Terceros

- **Argos Translate** (extra opcional `argos`): licencia MIT.
- **Stanza** (dependencia de Argos para segmentación): se usa a través de
  Argos; consulta la licencia del proyecto Stanza.
- **Apertium** (extra opcional `apertium`): herramienta externa GPL; se invoca
  como proceso, no se enlaza con el núcleo.
- **Ren'Py SDK** (uso opcional): se invoca como herramienta externa para
  generar y validar traducciones; consulta la licencia incluida en el SDK.
- **Ollama** (proveedor opcional): servidor externo; consulta su licencia.
- **LibreTranslate** (proveedor opcional): servicio externo; se usa por HTTP,
  no se enlaza con el núcleo; consulta su licencia.
- **Cloud**: el proveedor `cloud` es un stub propio de LinguaForge; no incluye
  código de ningún servicio.

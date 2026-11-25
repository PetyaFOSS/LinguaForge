# LinguaForge

Núcleo modular de localización de videojuegos. El MVP apunta a juegos de
Ren'Py (inglés → español), pero `core/` es agnóstico de motor: todo lo
específico de Ren'Py vive en `plugins/renpy/`.

## Estado

**Fase 0** (esqueleto y modelos), **Fase 1** (núcleo sin motor), **Fase 2**
(proveedores offline: glosario, TM, Argos y manual), **Fase 3** (plugin
Ren'Py: SDK, detector, parser, extractor, injector y golden real) y
**Fase 4** (CLI, pipeline completo, E2E y benchmark) completadas. Consulta
`docs/PROGRESS.md` para el detalle y lo pendiente.

## Requisitos

- Python 3.11–3.13. El mínimo es **3.11** porque el núcleo usa `tomllib`;
  el máximo es **< 3.14** por compatibilidad de las dependencias opcionales
  de Argos. En este repo se probó con Python 3.12.
- Linux o Windows (todo el código usa `pathlib` y `subprocess` con listas).

## Instalación de desarrollo

Con [uv](https://docs.astral.sh/uv/) (recomendado si tu Python del sistema es
demasiado nuevo, p. ej. 3.14):

```bash
uv venv --python 3.12 .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
uv pip install -e ".[dev]"
pytest -q
```

Con `pip` y un Python 3.11–3.13 ya disponible:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
```

## Extras opcionales

| Extra | Qué aporta | Red / GPU |
|---|---|---|
| — | Núcleo con glosario, TM y revisión manual | No / No |
| `argos` | Traducción automática local con Argos Translate | Descarga única al instalar el modelo / No |
| `apertium` | Proveedor Apertium (CLI externo, Fase 5) | No / No |
| `ollama` | LLM local vía HTTP (Fase 5) | Sí, a localhost / GPU opcional |
| `cloud` | APIs en la nube (Fase 5) | Sí / No |
| `dev` | pytest | No / No |

## Licencia

MIT. Ver `LICENSE` y `CREDITS.md`.

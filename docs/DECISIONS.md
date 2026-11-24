# Decisiones

Registro de decisiones tomadas durante el proyecto, incluidas las que se
apartan del prompt y las verificaciones hechas contra herramientas reales.

## 2026-11-24 — Fase 0

### Python mínimo 3.11 por `tomllib`

El núcleo usa `tomllib` para leer `linguaforge.toml`; `tomllib` entró en la
biblioteca estándar en Python 3.11. Para no añadir `tomli` ni dependencias
condicionales, `requires-python = ">=3.11,<3.14"`.

- El sistema de esta máquina tiene solo Python 3.14.10, que queda fuera del
  rango permitido.
- El entorno de pruebas se creó con `uv venv --python 3.12 .venv`; la versión
  real usada se anota en `docs/PROGRESS.md`.
- El límite `<3.14` sigue la especificación (dependencias de Argos).

### Licencia de la referencia

`~/references/translate-renpy` se clonó en el commit
`6e04748f0f5f961e16f31f180e7ca761140df51b`. Su `LICENSE` es MIT
(`Copyright (c) 2025 teolin`). Siendo permisiva, se podrían adaptar
fragmentos, pero en la Fase 0 no se copió código: solo inspiración de diseño
(pipeline Config → Extract → Translate → Correct → Merge). Ver `CREDITS.md`.

### Backend de build: hatchling

Se eligió `hatchling` como backend. El glosario semilla se empaqueta así:

- `[tool.hatch.build.targets.wheel] packages = ["src/linguaforge"]`
- `artifacts = ["src/linguaforge/data/*.csv"]` para que los CSV de `data/`
  viajen en el wheel aunque no sean módulos Python.

Se verificó construyendo un wheel y listando su contenido (ver
`docs/PROGRESS.md`). La carga en código usará `importlib.resources.files`,
nunca rutas relativas al repo.

### Extras vacíos para herramientas sin dependencias Python

`[project.optional-dependencies]` incluye los cinco extras pedidos.
`apertium` queda vacío porque es un CLI externo (subprocess), y `ollama` y
`cloud` quedan vacíos porque los proveedores correspondientes usarán `urllib`
de la biblioteca estándar. `argos` declara `argostranslate`; `dev` declara
`pytest`.

### Sin entry point `linguaforge` todavía

La CLI es la Fase 4. Para no instalar un ejecutable que apunte a un módulo
inexistente, `[project.scripts]` se añadirá junto con `cli.py` en la Fase 4.
`pip install -e .[dev]` funciona igualmente.

### Sin `cli.py` ni stubs de módulos futuros

La Fase 0 solo crea lo exigido: `errors.py`, `models.py`, `conftest.py`,
`pyproject.toml`, documentación y datos semilla. No se crean módulos vacíos de
fases posteriores para no aparentar funcionalidad inexistente. Las carpetas
`providers/`, `engines/`, `plugins/renpy/` existen con `.gitkeep`.

### Fixtures de Ren'Py vacíos hasta la Fase 3

`tests/fixtures/renpy_sample_game/game/` y
`tests/fixtures/golden/tl_spanish/` existen como carpetas, pero su contenido
debe ser un juego de ejemplo realista y la salida dorada generada por el SDK
real. Inventarlos ahora produciría tests engañosos; se completan en la Fase 3.
El fixture `sample_game` falla con un mensaje claro si la carpeta no existe;
como hoy existe vacía, una prueba prematura que solo copie el árbol pasaría
sin validar nada, así que los tests reales del juego llegan en la Fase 3.

### Test trivial en `tests/test_models.py`

La sección 14 exige un test que instancie `DetectionResult`,
`ExtractionResult` e `InjectionReport`, pero la lista de archivos de tests de
la sección 4 no incluye un archivo de Fase 0. Se añadió
`tests/test_models.py`, que también cubre `TranslationUnit` y
`ProviderResult`.

### Búsqueda del SDK en `conftest.py`

La Fase 3 implementará `plugins/renpy/sdk.py` como fuente canónica. En la
Fase 0, `conftest.py` necesita saber si hay SDK para omitir tests `sdk` sin
importar el plugin, así que incluye una búsqueda mínima y sin ejecución:
`[engine.renpy].sdk_path` del `linguaforge.toml` actual > `RENPY_SDK` >
`renpy.sh`/`renpy.exe`/`renpy` en `PATH`. `--sdk` es una opción de CLI y no
está disponible durante la colección de pytest.

### Códigos de salida en `errors.py`

`errors.py` asocia `exit_code` a las excepciones que ya tienen código en la
sección 11: SDK no encontrado (3), motor no reconocido (4), proveedor no
disponible (5) y placeholders inválidos (6). El resto usa 1. La CLI de la
Fase 4 consumirá este atributo.

## 2026-11-24 — Fase 1

### Tests adicionales para módulos exigidos sin archivo de test

La sección 14 exige `config.py` y `plugin_loader.py`, pero la lista de tests
de la sección 4/14 no incluye archivos para ellos. Se añadieron
`tests/test_config.py` y `tests/test_plugin_loader.py` para no dejar código
sin ejecutar. Son los únicos tests fuera de la lista pedida.

### `__init__.py` en `providers/` y `engines/`

La sección 4 solo lista `base.py` en esas carpetas, pero se añadieron
`providers/__init__.py` y `engines/__init__.py` para que sean subpaquetes
regulares y viajen de forma fiable en el wheel. Verificado listando el
contenido del wheel.

### La cadena delega la coincidencia concreta en los proveedores

`provider_chain.py` implementa el orden, el fallback, la retención de la
sugerencia difusa, el enmascarado, la validación, los lotes y la
concurrencia. La coincidencia exacta de glosario y TM, y la marca de revisión
de `manual`, viven en los proveedores de la Fase 2, tal como reparte la
sección 14 las fases. Así el núcleo no duplica la lógica de búsqueda y los
proveedores siguen siendo enchufables.

### Enmascarado: un solo escáner, escapes con prioridad en su posición

La sección 9 enumera el orden "etiquetas, interpolaciones, formatos,
escapes". En la implementación, `{{` y `[[` se reconocen antes que `{` y `[`
en la misma posición; de lo contrario, `{{literal}}` se consumiría como
etiqueta. El resultado observable es el pedido: los cuatro escapes se
enmascaran como tokens y se restauran idénticos.

### Glosario: prioridad global en solapamientos

La regla "si dos entradas colisionan, gana la de mayor prioridad; empate, la
más larga" se aplica también a solapamientos anidados (`new york` contra
`york`), no solo a coincidencias del mismo tramo. Se ordena por prioridad,
longitud y posición, y se eligen intervalos no solapados.

### TM: formato de CSV y firma de búsqueda

La especificación no fija columnas para el CSV de TM. La exportación usa
`src_lang,tgt_lang,source,target,quality,project`, pero la importación acepta
como mínimo `source,target` y rellena idiomas por defecto (`en`/`es`) y
calidad `machine`. `TMEntry` es el tipo de entrada; `lookup_exact` y
`lookup_fuzzy` permiten omitir los idiomas si se usan los del constructor.
El TMX exporta la calidad como `<prop type="quality">`.

### TM: tres intentos de red y backoff

La sección 7 dice "3 intentos, backoff 1s/2s/4s". Se interpreta como **tres
llamadas en total**; por eso solo se usan las esperas de 1 s y 2 s entre
ellas. El valor 4 s queda en la tupla configurable para no alterar la
secuencia pedida, pero no llega a usarse con tres intentos. El test de la
cadena verifica 3 llamadas y esperas `[1.0, 2.0]`.

### Timeout de red: el hilo no se puede matar

El timeout de 30 s se aplica con `future.result(timeout=...)`. Si un
proveedor queda bloqueado en una llamada de red que ignora el timeout, el
hilo puede sobrevivir hasta que termine; Python no permite matarlo. Los
proveedores reales de la Fase 2 deben usar además timeouts de socket/HTTP.
Se documenta esta limitación en vez de prometer cancelación forzada.

### Unidades en `ERROR` se reintentan sin `--force`

La sección 7 dice que no se re-traducen las unidades con estado distinto de
`PENDING`/`ERROR` salvo `--force`. Se aplica literalmente: `ERROR` es
elegible por defecto; al tener éxito se limpian las notas de error.

### Configuración genérica de motores

`config.py` no conoce identificadores de motor concretos. Valida
`[engine.<id>]` como tabla y expone `engine_options`; las claves propias de
cada motor (por ejemplo, la ruta del SDK) las valida su plugin. Esto mantiene
`core/` agnóstico y evita que la palabra prohibida aparezca en el núcleo.

### `api_version` en proveedores

La interfaz de proveedores de la sección 6 no declara `api_version`.
`plugin_loader` comprueba el atributo si existe y, si no, asume la versión 1;
así los plugins de motor se rechazan siempre y los de proveedor también
cuando lo declaren, sin inventar un campo en la interfaz.

### Concurrencia y escrituras

`provider_chain` solo usa `ThreadPoolExecutor` con proveedores
`requires_network` y `max_workers > 1`. Los resultados se indexan y se
aplican en orden en el hilo principal; el checkpoint también se invoca desde
el hilo principal (probado con ids de hilo). La conexión SQLite usa
`check_same_thread=True`, de modo que cualquier intento de escritura desde un
hilo de trabajo falla en vez de corromper la base.


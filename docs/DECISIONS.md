# Decisiones

Registro de decisiones tomadas durante el proyecto, incluidas las que se
apartan del prompt y las verificaciones hechas contra herramientas reales.

## Índice

- [Fase 0](#2026-11-24--fase-0)
- [Fase 1](#2026-11-24--fase-1)
- [Fase 2](#2026-11-24--fase-2)
- [Fase 2.1 — experimento de tokens](#fase-21--experimento-de-tokens)
- [Fase 2.2 — Stanza y red](#fase-22--stanza-y-red)
- [Fase 3 — SDK real y plugin Ren'Py](#fase-3--sdk-real-y-plugin-renpy)
- [Fase 4 — CLI, pipeline y benchmark](#fase-4--cli-pipeline-y-benchmark)
- [Fase 4.1 — Optimización de la TM fuzzy](#fase-41--optimización-de-la-tm-fuzzy)
- [Fase 4.2 — TM con distribuciones realistas](#fase-42--tm-con-distribuciones-realistas)
- [Fase 4.3 — Tope de candidatos fuzzy](#fase-43--tope-de-candidatos-fuzzy-y-benchmark-realista)
- [Fase 5a — Proveedor Ollama](#fase-5a--proveedor-ollama)
- [Fase 5b — Apertium y LibreTranslate](#fase-5b--proveedores-apertium-y-libretranslate)
- [Fase 5c — Cloud y cierre de Fase 5](#fase-5c--proveedor-cloud-y-cierre-de-la-fase-5)
- [Fase 6 — Documentación y cierre](#fase-6--documentación-y-cierre-del-mvp)
- [Fase 7 — Juegos reales](#fase-7--juegos-reales)
- [Fase 7.1 — Diagnóstico](#fase-71--diagnóstico)
- [Fase 7.2 — SDK nuevo](#fase-72--sdk-nuevo)
- [Fase 7.3 — Aviso de extracción parcial](#fase-73--aviso-de-extracción-parcial)
- [Fase 8 — Norika's Case](#fase-8--norikas-case)
- [Fase 8.1 — texto real de tl/english](#fase-81--texto-real-de-tlenglish)
- [Fase 8.2 — Parser: cabeceras indentadas y sentencias intermedias](#fase-82--parser-cabeceras-indentadas-y-sentencias-intermedias)
- [Fase 8.3 — translate sobre .rpyc](#fase-83--translate-sobre-rpyc)
- [Fase 8.4 — aviso para juegos compilados, test corregido y README](#fase-84--aviso-para-juegos-compilados-test-corregido-y-readme)
- [Fase 9 — Bloom Again](#fase-9--bloom-again)
- [Fase 9.1 — traducción completa e inyección real](#fase-91--traducción-completa-e-inyección-real)
- [Fase 10.0 — lanzador gráfico e instalador de modelos](#fase-100--lanzador-gráfico-e-instalador-de-modelos)
- [Fase 10.0b — UX de selección de carpetas](#fase-100b--ux-de-selección-de-carpetas)
- [Fase 10.0c — Corrección del motor en zenity](#fase-100c--corrección-del-motor-en-zenity)
- [Fase 10.1 — Proveedor OPUS-MT](#fase-101--proveedor-opus-mt)
- [Fase 10.2 — Soporte para .rpa](#fase-102--soporte-para-rpa)
- [Fase 10.3 — Deduplicación de strings en el inyector](#fase-103--deduplicación-de-strings-en-el-inyector)
- [Fase 10.4 — Erradicación de duplicados de strings](#fase-104--erradicación-de-duplicados-de-strings)
- [Fase 10.5 — Soporte ru→es y colisiones con el .rpa](#fase-105--soporte-rues-y-colisiones-con-el-rpa)
- [Fase 10.6 — Flag game-path en inject](#fase-106--flag-game-path-en-inject)
- [Fase 10.7 — Errores reales en la GUI](#fase-107--errores-reales-en-la-gui)
- [Fase 10.7b — Reinicio seguro](#fase-107b--reinicio-seguro)
- [Fase 10.8 — Ventana única Tkinter](#fase-108--ventana-única-tkinter)
- [Fase 10.9 — Causa real de errores y etiquetas portables](#fase-109--causa-real-de-errores-y-etiquetas-portables)
- [Fase 10.10 — Salida del SDK en el error](#fase-1010--salida-del-sdk-en-el-error)
- [Fase 10.11 — Fallar rápido con juegos no compatibles](#fase-1011--fallar-rápido-con-juegos-no-compatibles)
- [Fase 10.12 — doctor-game: informe de estructura](#fase-1012--doctor-game-informe-de-estructura)
- [Fase 10.13 — Verificar doctor y arreglos de .rpa anidado y avisos](#fase-1013--verificar-doctor-y-arreglos-de-rpa-anidado-y-avisos)
- [Fase 10.14 — Selección de SDK por versión de motor](#fase-1014--selección-de-sdk-por-versión-de-motor)
- [Fase 10.15 — Espacio libre y Stormside con muestra](#fase-1015--espacio-libre-y-stormside-con-muestra)
- [Fase 10.16 — Unidades largas y marcadores en Stormside](#fase-1016--unidades-largas-y-marcadores-en-stormside)
- [Fase 11.0 — Banco de calidad a ciegas](#fase-110--banco-de-calidad-a-ciegas)
- [Fase 12.0 — Extracción de juegos solo .rpyc](#fase-120--extracción-de-juegos-solo-rpyc)
- [Fase 12.1 — Validar traducción de juegos solo .rpyc y menús](#fase-121--validar-traducción-de-juegos-solo-rpyc-y-menús)
- [Fase 13.0 — Diagnóstico de estrategias de extracción](#fase-130--diagnóstico-de-estrategias-de-extracción)
- [Fase 13.1 — DDLC, copia ligera y cadena de estrategias](#fase-131--ddlc-copia-ligera-y-cadena-de-estrategias)
- [Fase 13.2 — Extracción tolerante en la ventana, DDLC completo y glifos](#fase-132--extracción-tolerante-en-la-ventana-ddlc-completo-y-glifos)
- [Fase 13.3 — Compatibilidad de motores antiguos y respaldo de fuentes](#fase-133--compatibilidad-de-motores-antiguos-y-respaldo-de-fuentes)
- [Fase 13.4 — Diagnóstico de cadenas de pantalla en juegos solo .rpyc](#fase-134--diagnóstico-de-cadenas-de-pantalla-en-juegos-solo-rpyc)
- [Fase 13.5 — Diagnóstico de pantallas SL2 por AST](#fase-135--diagnóstico-de-pantallas-sl2-por-ast)
- [Fase 13.6 — Diagnóstico de captura de pantallas SL2](#fase-136--diagnóstico-de-captura-de-pantallas-sl2)
- [Fase 14.0 — Modo de captura de textos sin traducir](#fase-140--modo-de-captura-de-textos-sin-traducir)
- [Fase 14.1 — Verificación final no bloqueante](#fase-141--verificación-final-no-bloqueante)
- [Fase 14.2 — Escape correcto y validación estática de cadenas](#fase-142--escape-correcto-y-validación-estática-de-cadenas)
- [Fase 14.4 — Importación de capturas segura](#fase-144--importación-de-capturas-segura)
- [Fase 14.6 — Retirada de captura previa al inyectar](#fase-146--retirada-de-captura-previa-al-inyectar)
- [Fase 15.0 — Cierre del flujo en Linux](#fase-150--cierre-del-flujo-en-linux)
- [Fase 16.0 — Port a Windows portable](#fase-160--port-a-windows-portable)
- [Fase 16.1 — Cierre de lagunas del port](#fase-161--cierre-de-lagunas-del-port)
- [Fase 16.2 — Respaldos fuera de game y regresión](#fase-162--respaldos-fuera-de-game-y-regresión)
- [Fase 16.3 — DDLC y archivos de datos del init](#fase-163--ddlc-y-archivos-de-datos-del-init)
- [Fase 16.4 — Regresión de extracción DDLC](#fase-164--regresión-de-extracción-ddlc)
- [Fase 16.5 — Archivos empaquetados: RPA-1/2/3 y escritor](#fase-165--archivos-empaquetados-rpa-123-y-escritor)
- [Fase 16.6 — Extracción tolerante automática](#fase-166--extracción-tolerante-automática)
- [Fase 16.7 — Extracción profunda y texto dinámico](#fase-167--extracción-profunda-y-texto-dinámico)
- [Fase 16.8 — Juegos con idioma base distinto del fuente](#fase-168--juegos-con-idioma-base-distinto-del-fuente)
- [Fase 16.9 — Claves de cadenas y menús en juegos multiidioma](#fase-169--claves-de-cadenas-y-menús-en-juegos-multiidioma)
- [Fase 16.10 — Juegos Windows con .exe](#fase-1610--juegos-windows-con-exe)
- [Fase 16.11 — Calidad: contexto de escena, UI y OPUS big](#fase-1611--calidad-contexto-de-escena-ui-y-opus-big)
- [Fase 16.12 — Traducción experimental de imágenes](#fase-1612--traducción-experimental-de-imágenes)
- [Fase 16.13 — Imágenes en la UI (beta) y revisión del frontal](#fase-1613--imágenes-en-la-ui-beta-y-revisión-del-frontal)
- [Fase 16.14 — Extracción tolerante reforzada](#fase-1614--extracción-tolerante-reforzada)
- [Fase 16.15 — RPA-1 e imágenes empaquetadas](#fase-1615--rpa-1-e-imágenes-empaquetadas)
- [Fase 16.16 — Hablante llamado old](#fase-1616--hablante-llamado-old)
- [Fase 16.17 — Perfiles de rendimiento](#fase-1617--perfiles-de-rendimiento)
- [Fase 16.18 — Checkpoints y TM por lote](#fase-1618--checkpoints-y-tm-por-lote)
- [Fase 16.19 — Deduplicación, lotes adaptativos y multiproceso](#fase-1619--deduplicación-lotes-adaptativos-y-multiproceso)
- [Fase 16.20 — Windows portable construido](#fase-1620--windows-portable-construido)
- [Fase 16.21 — Correcciones del portable Windows](#fase-1621--correcciones-del-portable-windows)
- [Fase 16.22 — WinError 193 y fallback del motor](#fase-1622--winerror-193-y-fallback-del-motor)
- [Fase 16.23 — WinError 5 y guardado concurrente](#fase-1623--winerror-5-y-guardado-concurrente)
- [Fase 16.24 — Lanzador Linux y OpenGL en Wine](#fase-1624--lanzador-linux-y-opengl-en-wine)
- [Tabla final de desviaciones](#tabla-final-de-desviaciones-respecto-al-prompt-maestro)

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

## 2026-11-24 — Fase 2

### Reintentos: decisión confirmada

Queda confirmado que "3 intentos, backoff 1s/2s/4s" significa **3 llamadas
totales** con esperas de 1 s y 2 s entre ellas. El 4 s no se usa. No se tocó
`provider_chain.py` ni `test_provider_chain.py`.

### Verificación real de Argos

- El venv no tenía Argos: `importlib.metadata.version('argostranslate')`
  lanzó `PackageNotFoundError` y `import argostranslate.translate` lanzó
  `ModuleNotFoundError`.
- Instalación única en el venv:
  `uv pip install --python .venv/bin/python -e ".[argos]"` → exit 0.
- Versión instalada: **argostranslate 1.11.0**.
- Paquete de idioma instalado una sola vez con la API real:
  `argostranslate.package.update_package_index()`,
  `get_available_packages()`, selección de `from_code == "en"` y
  `to_code == "es"`, `download()` e `install()`. Salida literal:

  ```
  disponibles: 100
  paquete: English → Spanish
  descargado en: /home/catp/.local/cache/argos-translate/downloads/translate-en_es.argosmodel
  instalado: English → Spanish
  instalados: [('en', 'es')]
  ```

- Verificación pedida:

  ```
  $ python -c "import importlib.metadata as m; print(m.version('argostranslate'))"
  1.11.0

  $ python -c "import argostranslate.translate as t; print(t.translate('Hello', 'en', 'es'))"
  2026-11-24 17:32:01 WARNING: Language en package default expects mwt, which has been added
  Hola.
  ```

  En la primera carga también apareció un `SyntaxWarning` interno de `stanza`
  (`invalid escape sequence '\T'`); no impide traducir.
- El Python del sistema (3.14) **no** tiene Argos: `PackageNotFoundError` y
  `ModuleNotFoundError`. `pacman -Qs argos` no devolvió nada. Por tanto no hay
  una versión distinta del sistema que documentar.
- API usada: `get_installed_packages()`,
  `get_translation_from_codes(src, tgt)` y el método
  `CachedTranslation.translate(input_text)`.
- CPU: `argostranslate.settings.device` vale `cpu` por defecto y
  `ARGOS_DEVICE_TYPE` es la variable de entorno que lo controla
  (`compute_type` queda en `auto`). No se fuerza nada en código porque el
  valor por defecto ya es CPU.

### Convención de la cadena para resultados ausentes y texto crudo

Leído `core/provider_chain.py` sin modificarlo:

- Un proveedor "sin resultado" simplemente **omite** la unidad de la lista
  devuelta. La cadena indexa solo los `ProviderResult` presentes; un
  `text=None` tampoco se aplica.
- `glossary`, `tm` y `manual` están en `_LOCAL_PROVIDER_IDS`, así que la
  cadena les pasa el **texto crudo** (`source`), no enmascarado. Por eso las
  coincidencias exactas de glosario/TM con textos que contienen `{b}` o
  `[player]` funcionan sin problema. La advertencia del enunciado sobre texto
  enmascarado no aplica a estos tres; sí aplica a Argos, que es automático.
- Los proveedores no enmascaran, desenmascaran ni validan: eso queda en la
  cadena.

### TM exacta y `record()`

- Coincidencia exacta `human` → `TM_EXACT`, confianza 1.0, `final=True`.
- Coincidencia exacta solo `machine` → `MT`, confianza
  `MACHINE_EXACT_CONFIDENCE = 0.9`, `final=True`.
- Si existen ambas, `lookup_exact` ya devuelve `human`.
- `record()` guarda `REVIEWED` como `human` y `MT` como `machine`; ignora
  `PENDING`, `ERROR`, `GLOSSARY`, `TM_EXACT`, `TM_FUZZY` y `target is None`.
  Si ya hay una entrada `human` para la misma fuente, no inserta una
  `machine` redundante. Se documenta en el docstring que debe llamarse desde
  el hilo principal.

### Argos en la cadena: fallo real de placeholders (no se ocultó)

El test exigido con `"Hello, {b}[player]{/b}!"` **falla**:

- Texto enmascarado: `Hello, XPH0XXPH1XXPH2X!`
- Argos tokeniza los tokens adyacentes así:
  `['▁Hello', ',', '▁X', 'PH', '0', 'X', 'X', 'PH', '1', 'X', 'X', 'PH', '2', 'X', '!']`
- Argos devuelve `¡Hola, XPH0XXPH1XPH2X!`, donde `XPH2X` queda corrupto.
- La cadena reintenta una vez, Argos vuelve a corromperlo y la unidad queda
  `ERROR`, con `target = source` y
  `notes = "placeholders alterados por argos"`.
- No se debilitó el test ni se cambió `placeholders.py` ni la cadena.

Mini-corpus real de 20 frases con 1–3 placeholders: **1/20 en ERROR (5 %)**.
El único error fue `u6`, `"Literal {{braces}} and [[brackets]]."`. Al no
superar el 10 %, no es obligatorio proponer otro formato; aun así, la
alternativa que se estudiaría en una fase posterior (sin implementarla) es un
token delimitado que no se fusione con palabras vecinas, por ejemplo
`⟦0⟧` o tokens separados por espacios, lo que requeriría cambiar el núcleo.

### Extras de constructor y firmas

- `TMProvider(config, glossary=None, tm=None, fuzzy_threshold=None)`:
  `fuzzy_threshold` se lee de `config["fuzzy_threshold"]` si no se pasa.
- `ArgosProvider(config, glossary=None, src_lang=None, tgt_lang=None)`:
  `is_available()` no recibe el par (la interfaz base no lo permite), así que
  usa los idiomas del constructor/config, por defecto `en`/`es`.
- `ManualProvider.apply_import(units, rows, tm=None, src_lang="en",
  tgt_lang="es")`.
- `ManualProvider.translate_batch` devuelve lista vacía; `write_csv` y
  `export_rows` son `staticmethod` para poder usarse con o sin instancia.

### Git

El directorio no era un repositorio git. Se inicializó y se hizo un commit
base antes de crear los proveedores para poder verificar la instrucción de
cierre. `git diff --stat -- src/linguaforge/core src/linguaforge/engines
src/linguaforge/providers/base.py` sale vacío; los archivos nuevos de
`providers/` están sin seguimiento y no afectan a ese diff.

### Resultado de la fase

`pytest -q -ra`: **126 passed, 1 failed, 0 skipped**. El único fallo es el
test de integración Argos descrito arriba; no se ocultó ni se marcó como
`xfail`. Argos está realmente instalado, por eso los tests `argos` se
ejecutaron y no se omitieron.

## Fase 2.1 — experimento de tokens

Medición realizada en `scratch/bench_tokens.py` con el Argos 1.11.0 ya
instalado y el par en→es local. No se modificó `src/`, `tests/` ni el test
(c) fallido. `scratch/` está en `.gitignore`.

- Corpus: 60 frases (20 adyacentes, 15 separadas, 10 escapes, 8 printf,
  7 control); 27 frases tienen un token al inicio o al final.
- Validación: multiconjunto de tokens del formato en el resultado igual al
  original y, tras desenmascarar, conteo exacto de cada placeholder original.
  En F no se insertan tokens en la frase: la validación de tokens es
  vacua y los placeholders se reinsertan por construcción.
- Argos se ejecutó con `socket.connect` deshabilitado. Stanza refresca
  siempre su índice `resources.json` por HTTP aunque los modelos ya estén
  locales; el arnés neutraliza únicamente esa actualización
  (`download_resources_json`) y usa los modelos locales de Argos. No se
  descargó ningún modelo durante el experimento.
- Calentamiento previo: `'Hola.'` en 0.70 s.

| formato | adyacentes | separadas | escapes | printf | control | total |
|---|---:|---:|---:|---:|---:|---:|
| A `XPH{n}X` sin fusión | 14/20 | 15/15 | 10/10 | 8/8 | 7/7 | 54/60 |
| B `XPH{n}X` + fusión | 19/20 | 15/15 | 10/10 | 8/8 | 7/7 | 59/60 |
| C `⟦{n}⟧` + fusión | 5/20 | 4/15 | 0/10 | 3/8 | 2/7 | 14/60 |
| D `__PH{n}__` + fusión | 0/20 | 0/15 | 0/10 | 0/8 | 0/7 | 0/60 |
| E `XPH{n}X` + fusión + espacios | 19/20 | 15/15 | 9/10 | 8/8 | 7/7 | 58/60 |
| F segmentación | 20/20 | 15/15 | 10/10 | 8/8 | 7/7 | 60/60 |

Tiempos totales con modelo caliente:

| formato | segundos |
|---|---:|
| A | 1.45 |
| B | 1.22 |
| C | 1.13 |
| D | 3.78 |
| E | 1.26 |
| F | 0.86 |

A se repitió: 1.41 s (segunda pasada). **Argos fue determinista**: las 60
salidas crudas coincidieron exactamente entre las dos pasadas de A.

Fallos por formato: A 6 (c01, c05, c14, c16, c19, c20); B 1 (c20); C 46;
D 60; E 2 (c20, c40); F 0. La salida completa con `masked`, `raw` y
`target` de cada fallo, y los 8 ejemplos por formato con semilla 42, está en
`scratch/bench_output.txt`.

### Fase 2.1b — corpus real y red de Stanza

- Juego comprobado (variable `LINGUAFORGE_TEST_GAME` o ruta por defecto):
  `/home/catp/Escritorio/juegos prueva/DEEP_VAULT_69-0.7.7-pc`.
- La carpeta existe y contiene `game/`. Acceso de solo lectura; no se copió
  ni se escribió nada dentro del juego.
- Contenido de `game/`: **0 archivos `.rpy`** (excluyendo `tl/`),
  **0 `.rpyc`**, **1 `.rpa`** (`archive.rpa`, 960 453 185 bytes) y
  **1 `.rpyb`** (`cache/bytecode-312.rpyb`).
- Cadenas encontradas: **0**. Porcentaje con placeholders: no calculable
  (0/0). Porcentaje con tokens adyacentes: no calculable. Conteos por tipo y
  top de etiquetas/interpolaciones: no aplicables. No se extrajo ni se
  imprimió diálogo del juego.
- Según la condición de parada de la fase, **no se generó
  `scratch/corpus_real.py`**, **no se ejecutaron los formatos A–F sobre un
  corpus real** y **no se ejecutó la medición de red de Stanza** del
  apartado 4. No hay tabla de corpus real, métrica de residuos ni ejemplos.
- Salida real de `scratch/scan_game.py`:

  ```
  juego: /home/catp/Escritorio/juegos prueva/DEEP_VAULT_69-0.7.7-pc
  archivos .rpy en game/ (sin tl/): 0
  archivos .rpyc en game/: 0
  archivos .rpa en game/: 1
  archivos .rpyb en game/: 1
  DETENIDO: no hay archivos .rpy en game/; no se calculan porcentajes ni se continúa con el corpus.
  ```

## Fase 2.2 — Stanza y red

### Decisión de formato

Resumen de la Fase 2.1: A 54/60, B 59/60, C 14/60, D 0/60, E 58/60,
F 60/60. Se adopta B (tokens `XPH{n}X` con fusión de adyacentes) como camino
principal y F (segmentación) como respaldo. C, D y E quedan descartados.

### Fusión de placeholders

- `mask()` mantiene el formato `XPH{n}X` y ahora fusiona placeholders
  adyacentes en un solo token; `tokens[n]` guarda la concatenación exacta.
- `unmask()` y `validate()` conservan firma y semántica de multiconjunto.
- Aserciones nuevas verificadas:
  - `mask("Hello {b}[player]{/b}!")` → `("Hello XPH0X!", ["{b}[player]{/b}"])`.
  - `mask("{b}{i}Hi{/i}{/b}")` → `("XPH0XHiXPH1X", ["{b}{i}", "{/i}{/b}"])`.
  - `mask("[a][b]")` → `("XPH0X", ["[a][b]"])`.
  - `mask("{b}Hi{/b} [x]")` → `("XPH0XHiXPH1X XPH2X", ["{b}", "{/b}", "[x]"])`.
- Aserciones de escapes añadidas: `"{{[["`, `"100%%\\n"`, `"{{[[%%"` y
  `"{b}\\n"` fusionan en un único token con el valor concatenado.
- Aserciones antiguas modificadas en `tests/test_placeholders.py`:
  - `test_mask_spec_example` pasa a esperar la fusión.
  - `test_unmask_spec_example` añade el caso fusionado.
  - Las pruebas de `validate` de reordenación/pérdida/duplicado/invención
    usan ahora una fuente con tokens separados (`"{b}Hello [player] {/b}!"`)
    para seguir probando el multiconjunto sin depender de tokens pegados.
  - `test_lost_placeholder_becomes_error_after_one_retry` se sustituye por
    `test_lost_placeholder_does_not_retry_and_uses_segment_fallback`.
- Función nueva `has_stray_chars(masked_source, masked_translation)`: cuenta
  `[ ] { } %` y devuelve True solo si hay más en la traducción.
- La protección de términos de glosario y los placeholders se construyen
  ahora con la misma lista de tramos: si un término es adyacente a un
  placeholder, se fusionan en un token y al restaurar se usa el `target` del
  término. Probado en `test_glossary_term_adjacent_to_placeholder_is_fused`.

### Cadena: fin del reintento y respaldo por segmentos

- Se eliminó el reintento por placeholders alterados.
- Una unidad falla si `validate` es False o si `has_stray_chars` es True
  después del desenmascarado.
- Respaldo para proveedores automáticos:
  - Se parte el `source` original en los mismos tramos protegidos.
  - Solo se traducen tramos con al menos un carácter alfabético; los tramos
    de espacios, dígitos o puntuación se copian.
  - Se conservan los espacios iniciales y finales de cada tramo.
  - Todos los tramos de las unidades fallidas se envían al mismo proveedor
    con ids `"<id>#seg<k>"`; los reintentos de red de la sección 7 siguen
    aplicándose.
  - Puntuación: si el original termina en `,` `:` `;` y la traducción en
    `.` o `-`, se sustituye el carácter final; si el original no termina en
    `.` `!` `?` ni `…` y la traducción termina en `.`, se elimina ese punto.
  - Éxito: `MT`, confianza `0.4`, `notes="traducción por segmentos"`.
  - Fallo de un tramo o residuos: `ERROR`, `target=source`,
    `notes="placeholders alterados por <provider>"`.
- Los proveedores no automáticos mantienen su comportamiento.

### Stanza y red

- Sonda en dos procesos limpios con `socket.socket.connect` y
  `socket.getaddrinfo` lanzando `OSError`, sin neutralizar nada:
  - proceso 1: `ConnectionError` en 0.032 s.
  - proceso 2: `ConnectionError` en 0.032 s.
  - Mensaje truncado: `HTTPSConnectionPool(host='raw.githubusercontent.com',
    port=443): Max retries exceeded with url:
    /stanfordnlp/stanza-resources/main/resources_1.10.0.json ...`
  - Resultado válido: no.
- Stanza 1.10.1 documenta en `stanza.Pipeline` el parámetro
  `download_method`; su propio log indica que el refresco se desactiva con
  `download_method=None` o `DownloadMethod.REUSE_RESOURCES`. Existe además
  `DownloadMethod.NONE`. No hay un parámetro equivalente expuesto por la API
  de Argos.
- Mitigación aplicada en `providers/argos_provider.py`: durante la traducción
  se envuelve `stanza.Pipeline` de forma temporal para usar
  `download_method=DownloadMethod.NONE`, y se restaura al terminar. No hay
  efecto global permanente.
- Comprobación con red bloqueada: primera llamada válida (`Hola.`) en
  0.692 s. El test `test_translation_does_not_use_network` bloquea
  `connect` y `getaddrinfo` y pasa. `argos_provider` no descarga ni consulta
  red.

### Resultado

`pytest -q -ra`: **139 passed, 0 skipped**. Corpus Argos de 60 frases:
0 errores, 0 residuos, 0 placeholders perdidos; 2 unidades usaron el
respaldo (`c20`, `c41`). Mini-corpus Argos de 20 frases: 0 errores.

## Fase 3 — SDK real y plugin Ren'Py

### 3a.1 Verificación real del SDK

- SDK localizado en `/opt/renpy-sdk` (también disponible como `/usr/bin/renpy`).
- `renpy.sh --version`:

  ```
  Ren'Py 8.4.1.25072401
  ```

- `renpy.sh --help` incluye, entre otros, los comandos `lint`, `translate`,
  `compile`, `extract_strings`, `dialogue`, `merge_strings` y `test`.
  Salida literal (recortada):

  ```
  Available commands are: add_from, android_build, compile, dialogue,
  director, distribute, extract_strings, generate_gui,
  get_projects_directory, gui_images, ios_create, ios_populate, lint,
  merge_strings, quit, rmpersistent, run, set_project,
  set_projects_directory, test, translate, update, update_old_game,
  web_build.
  ```

- `renpy.sh <juego> translate --help` confirma las opciones reales:
  `--rot13`, `--piglatin`, `--empty`, `--count`, `--min-priority`,
  `--max-priority`, `--strings-only`, `--common-only`, `--no-todo` y
  `--string`. Salida literal (recortada):

  ```
  --rot13               Apply rot13 while generating translations.
  --piglatin            Apply pig latin while generating translations.
  --empty               Produce empty strings while generating translations.
  --count               Instead of generating files, print a count of missing
                        translations.
  --strings-only        Only translate strings (not dialogue).
  --common-only         Only translate string from the common code.
  --no-todo             Do not include the TODO flag.
  --string STRING       Translate a single string.
  ```
- Ejecución sin pantalla: `SDL_VIDEODRIVER=dummy` y
  `SDL_AUDIODRIVER=dummy` funcionan tanto para `translate` como para `lint`
  (código de salida 0 en ambos).
- El motor del juego real es `8.5.2.26010301`; el SDK es
  `8.4.1.25072401`, así que se añade el warning de SDK más antiguo.
- La versión del motor se lee sin ejecutarlo de `renpy/vc_version.py`
  (o, como respaldo, de una asignación `version = '...'` en
  `renpy/__init__.py`).

### Golden real

- Generado ejecutando el SDK sobre una copia temporal del fixture, nunca a
  mano:

  ```
  rm -rf /tmp/opencode/golden_build
  cp -a tests/fixtures/renpy_sample_game /tmp/opencode/golden_build
  SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy \
    /opt/renpy-sdk/renpy.sh /tmp/opencode/golden_build translate spanish --empty
  ```

- Producidos `script.rpy`, `common.rpy`, `options.rpy` y `screens.rpy` en
  `tests/fixtures/golden/tl_spanish/`.
- La opción usada fue `--empty`. El SDK escribe BOM UTF-8; se conserva para
  que el parser pueda hacer round-trip byte a byte. Esto se aparta de la
  indicación genérica de "UTF-8 sin BOM", pero es necesario para tratar
  exactamente lo que genera el SDK real.
- El fixture original pasa `lint` (13 bloques de diálogo, 1 menú, 2 imágenes,
  1 pantalla).

### Copia de trabajo

- Modo `scripts`: copia `.rpy`, `.rpyc`, `.rpym`, `.rpymc`, `.rpa` y el `tl/`
  existente; omite imágenes y otros recursos.
- Modo `full`: copia todo el contenido de `game/`.
- Los archivos regulares con tamaño >= `link_threshold` se enlazan con
  `os.symlink`; si falla, se copian. Los directorios nunca se enlazan.
- Verificado con hashes de árbol: el original no cambia y un `.rpa` grande
  queda como symlink en la copia.

### Parser

- Tokenizador por posiciones absolutas; no usa regex para extraer el contenido
  de los literales. Preserva BOM, comentarios, líneas vacías, indentación,
  saltos finales y estructuras desconocidas.
- Diálogo: `translate <idioma> <label>:` con comentario de fuente y línea
  activa; IDs `label#n`; `extend` y narrador tienen `speaker=None`; las
  atribuciones de imagen usan el primer identificador (`e happy` → `e`).
- Cadenas: `old`/`new`; IDs `strings#<sha1(old)[:10]>`; los duplicados dentro
  del mismo archivo comparten target.
- Los literales se guardan en crudo (sin decodificar escapes); los targets se
  escriben con comillas dobles y se escapan `\`, `"`, `\r` y `\n`.
- Un target con NUL o con Unicode no codificable en UTF-8 lanza
  `InjectionError` con el id y no se escribe nada.
- Las estructuras no reconocidas se conservan y generan warning.
- El golden completo (334 entradas únicas) hace round-trip byte a byte.

### Extractor e injector

- `extract` ejecuta `translate <idioma> --empty` con entorno SDL dummy,
  copia `tl/<idioma>` a `workspace/tl_generated/<idioma>/`, parsea los `.rpy`
  y genera `TranslationUnit` con `speaker`, `context_prev` y `origin`.
- Avisos: `.rpa` sin salida, SDK más antiguo que el motor y el aviso de
  fuentes (`Verifica que la fuente ...`).
- `inject` escribe primero en `workspace/tl_out/<idioma>/`; solo publica en
  `game/tl/<idioma>/` tras serializar todo. Respaldo
  `tl/<idioma>.bak-YYYYmmdd-HHMMSS/` salvo `overwrite`.
- `dry_run` no escribe en el juego. `set_default_language` añade
  `zz_linguaforge_lang.rpy` con `define config.default_language = "<idioma>"`
  y `lint` lo acepta.
- Error de serialización: no se toca el juego.
- La publicación usa un directorio temporal y restaura el respaldo si falla
  el renombrado final.

### Plugin y registro

- `RenpyPlugin` (`id="renpy"`, `api_version=1`) delega detector, extractor e
  injector; `validate_environment` informa de SDK ausente o más antiguo.
- Entry point en `pyproject.toml`:
  `linguaforge.engines` → `renpy = "linguaforge.plugins.renpy:RenpyPlugin"`.
- Tras `pip install -e ".[dev]"`, `plugin_loader` descubre el plugin y elige
  `renpy` con 0.95 sobre el fixture.

### Resultado real

- `pytest -q -ra` con `RENPY_SDK` y `LINGUAFORGE_TEST_GAME`:
  **186 passed, 0 failed, 0 skipped**.
- Juego real (solo lectura): 12 unidades, 25.0 % con placeholder, 0.0 %
  adyacentes, 0 errores; hashes del juego idénticos antes/después y sin
  `game/tl/` nuevo. Tiempo de `extract`: 2.75 s.
- Evaluación 3c: 12 unidades extraídas, 3 con placeholder; muestra 3/3
  (0 adyacentes, 3 separadas); 0 ERROR, 0 residuos, 0 respaldos; cadena 1.86 s.
- No se imprime texto del juego real en tests, docs ni logs.

## Fase 4 — CLI, pipeline y benchmark

### Estructura y project

- `Project.create` genera `linguaforge.toml`, `units.json` (schema 1),
  `tm.sqlite`, `glossary.csv` (copia del semilla) y `workspace/`.
- `Project.load` usa `core/config.py`; las rutas son propiedades `pathlib`.
- `units.json` se escribe de forma atómica con `os.replace`; un esquema
  distinto de 1 lanza `UnitsFileError` con un mensaje claro.
- El `game_path` se guarda absoluto; al cargar, un valor relativo se resuelve
  respecto al directorio del proyecto.
- `Project.tm` mantiene una sola conexión por proceso y se usa solo desde el
  hilo principal.

### Pipeline

- `extract`: detector/plugin elegido por `plugin_loader`, `opts` genéricos y
  guardado de unidades con el id del motor.
- `translate`: construye proveedores integrados y descubiertos, respeta
  `--chain`, `--force` y `--offline`; guarda `units.json` y llama a
  `TMProvider.record()` tras cada checkpoint de lote.
- `review_import`: reutiliza `ManualProvider.apply_import`; las filas
  modificadas pasan a `REVIEWED` y a TM `human`.
- `inject`: delega en el plugin con `overwrite`, `dry_run` y
  `set_default_language`.
- El respaldo por lote se hace con el checkpoint de la cadena; no hay
  escrituras desde hilos de trabajo.

### CLI

- Subcomandos implementados: `detect`, `init`, `extract`, `translate`,
  `inject`, `review export/import`, `glossary import/export`,
  `tm import/export`, `models install argos` y `doctor`.
- `main(argv=None) -> int`, sin `sys.exit` en las funciones de comando.
- Mapeo de errores: `SdkNotFoundError` → 3, `EngineNotFoundError` → 4,
  `ProviderUnavailableError` → 5, placeholders → 6, argumentos → 2, resto 1.
- `--offline` aborta con código 5 si algún proveedor de la cadena requiere
  red. `--verbose` muestra el traceback; sin él no se imprime.
- `init` crea exactamente los archivos indicados.
- `review export csv` usa la cabecera `id,status,speaker,source,target,notes`
  y reutiliza `ManualProvider.export_rows`; `review export po` genera PO con
  `msgctxt` = id, cabecera UTF-8 y escapes de comillas, barras y saltos.
  `review import` acepta CSV y PO, y solo actualiza ids existentes.
- `glossary` y `tm` importan/exportan por extensión.
- `models install argos` es la única acción de red; usa la API real ya
  verificada y es idempotente si el par ya está instalado.
- `doctor` informa de Python, SDK, Argos, Stanza, par en→es, Apertium,
  motores y proveedores; cada comprobación es independiente y no lanza.

### E2E y benchmark

- E2E con SDK falso y proveedor local falso: `init → extract → translate →
  review export → review import → inject`; `units.json`, TM `machine`/`human`,
  `tl/spanish`, hash del resto del juego y segunda pasada sin re-traducir.
- Benchmark con 50 000 entradas y 100 consultas fuzzy:
  **262.706 s totales, 2627.06 ms por consulta**.
  Supera ampliamente los 50 ms. Propuesta sin implementar: precomputar una
  columna/índice de longitud (o un índice por buckets de longitud) para que el
  prefiltro no recorra la tabla completa; alternativa: caché por lote. No se
  tocó `translation_memory.py`.
- Con `pytest -q -ra` (sin benchmark): **204 passed, 1 skipped**; el omitido
  es el benchmark, que solo corre con `--run-benchmark`.
- Con `pytest --run-benchmark -s tests/test_tm_benchmark.py`:
  **1 passed en 263.24 s**.

### Desviaciones

- `init` escribe una configuración mínima (project/chain/argos); las opciones
  de motor se pasan por `opts` y no se escriben en el TOML.
- `review export` escribe a stdout, no a un archivo (el enunciado no fija
  destino).
- El benchmark usa consultas sintéticas independientes de las entradas; es
  un caso de consultas no coincidentes. El número es el real y está por
  encima del umbral.
- El CLI usa el import perezoso indicado de `linguaforge.plugins.renpy.sdk`
  solo en `doctor`; el núcleo (`core/`) sigue sin contener la palabra.
- `Apertium` no está instalado en este entorno (`doctor` muestra
  `no encontrado`).
- `git diff --stat -- src/linguaforge/engines src/linguaforge/providers
  src/linguaforge/plugins` sale vacío; `core/` solo añade `project.py` y
  `pipeline.py`.

## Fase 4.1 — Optimización de la TM fuzzy

### Perfilado (antes de cambiar código)

`scratch/profile_tm.py`, 50 000 entradas de 20–200 caracteres, semilla 42,
100 consultas (50 variaciones leves de entradas y 50 frases sin relación).
Línea base:

| etapa | media | % del tiempo |
|---|---:|---:|
| SQL | 43.29 ms | 1.2 % |
| filas Python | 16.27 ms | 0.5 % |
| `SequenceMatcher` | 3479.32 ms | 98.3 % |
| total | 3538.88 ms / 100 consultas | 35.39 ms/consulta |

Candidatos por consulta: media **18 122.1**, mínimo **2 185**, máximo
**27 145**.

### Optimizaciones

| versión | total 100 consultas | media/consulta | SQL | filas | matcher |
|---|---:|---:|---:|---:|---:|
| línea base | 3538.88 ms | 35.39 ms | 1.2 % | 0.5 % | 98.3 % |
| O1: columna `length` + índice `(src_lang, tgt_lang, length)` | 3469.07 ms | 34.69 ms | 1.0 % | 0.4 % | 98.6 % |
| O2: `real_quick_ratio`/`quick_ratio` + matcher reutilizado | 317.72 ms | **3.18 ms** | 10.6 % | 4.6 % | 84.8 % |

- O1 añade la columna `length` y rellena `length = length(source_norm)` de
  forma idempotente al abrir una TM antigua. El índice único de la sección 10
  no cambia. Se añade `idx_entries_length`; los inserts nuevos escriben
  `length`.
- O2 usa un único `SequenceMatcher` con `set_seq2(consulta)` y
  `set_seq1(candidato)`, descarta con `real_quick_ratio` y `quick_ratio` y
  solo calcula `ratio` para los candidatos que superan las cotas.
- O3 no se aplicó: O1+O2 ya dejan la media del perfil exigido en 3.18 ms,
  por debajo de 50 ms. Un prototipo de multiconjunto de caracteres medía
  +45.9 % de tamaño de base y no mejoraba el caso del benchmark legado; no se
  implementó.
- Benchmark legado de `tests/test_tm_benchmark.py` (todas las consultas son
  frases aleatorias del mismo vocabulario y sin relación con las entradas):
  **137.219 s totales, 1372.19 ms/consulta** tras O2 (antes 262.706 s /
  2627.06 ms). Es una carga distinta del perfil 50/50; no se cambió el test
  para ocultar el número.

### Equivalencia y cierre

- `tests/test_tm_equivalence.py`: 2 000 entradas, 200 consultas, referencia
  ingenua que recorre todas las entradas con el prefiltro de longitud. Se
  comparan mejor coincidencia, similitud y preferencia `human`; pasa. También
  comprueba `journal_mode == "wal"` y que `real_quick_ratio`/`quick_ratio` son
  cotas superiores de `ratio` en 100 pares.
- La migración antigua → `length` está probada y es idempotente; conserva
  `idx_entries_unique`.
- `git diff --stat -- src` lista solo
  `src/linguaforge/core/translation_memory.py`.
- Recuento de tests: 203 era el estado antes de añadir el test CLI de SDK;
  204 después; **207** tras las pruebas de equivalencia y migración. El
  benchmark sigue omitido sin `--run-benchmark`.
- `pytest -q -ra`: **207 passed, 1 skipped** (benchmark) en 46.44 s.
- `pytest --run-benchmark -s tests/test_tm_benchmark.py`: 1 passed en
  137.83 s.
## Fase 4.2 — TM con distribuciones realistas

Medición en `scratch/tm_corpora.py` y `scratch/bench_tm_matrix.py`; no se
modificó `src/` ni `tests/`.

- S1: mismo generador del benchmark actual (vocabulario reducido, 20 palabras).
- S2: 5 000 palabras sintéticas con frecuencia Zipf, frases de 4–30 palabras.
- S3: novela visual con ~780 palabras, 99 nombres y 133 objetos, plantillas
  de diálogo, 10 % de frases largas y 10 % de interjecciones.
- Consultas: (a) variación leve, (b) 20–30 % de palabras cambiadas,
  (c) frase sin relación. 100 consultas por celda.
- Solo una celda se redujo a 20 consultas: S2, tamaño 50 000, clase (a),
  porque la estimación superaba 5 minutos. Está marcada en la tabla.

```csv
corpus,size,class,n,mean_ms,p95_ms,cand_len,cand_ratio,reduced
S1,1000,a,100,13.72,47.90,356.5,49.2,no
S1,1000,b,100,14.13,51.15,350.2,46.8,no
S1,1000,c,100,2.46,4.43,337.5,0.0,no
S1,5000,a,100,69.10,236.26,1839.3,218.9,no
S1,5000,b,100,59.11,196.52,1821.6,209.5,no
S1,5000,c,100,12.12,21.91,1688.0,0.0,no
S1,20000,a,100,205.31,840.96,6779.2,648.1,no
S1,20000,b,100,219.55,771.56,7240.5,683.0,no
S1,20000,c,100,53.04,95.62,6793.7,0.0,no
S1,50000,a,100,486.37,1864.21,17485.3,1439.7,no
S1,50000,b,100,499.34,1673.78,17893.1,1603.2,no
S1,50000,c,100,135.17,241.61,17016.6,0.1,no
S2,1000,a,100,59.99,162.46,359.0,170.8,no
S2,1000,b,100,36.07,130.68,337.4,115.8,no
S2,1000,c,100,1.99,3.69,325.4,0.0,no
S2,5000,a,100,276.90,796.41,1785.3,855.6,no
S2,5000,b,100,246.32,773.89,1806.2,691.7,no
S2,5000,c,100,10.36,19.05,1644.8,0.0,no
S2,20000,a,100,1346.67,3515.53,6713.6,3419.9,no
S2,20000,b,100,948.62,3104.00,6686.4,2546.8,no
S2,20000,c,100,45.93,80.38,6615.4,0.0,no
S2,50000,a,20,3195.19,8660.53,17784.8,9318.0,si
S2,50000,b,100,2315.40,7323.40,18034.0,6605.4,no
S2,50000,c,100,116.06,204.57,16589.4,0.0,no
S3,1000,a,100,1.93,2.69,569.9,9.0,no
S3,1000,b,100,1.74,2.39,559.5,4.6,no
S3,1000,c,100,1.43,2.05,512.2,1.4,no
S3,5000,a,100,8.13,13.90,2294.0,32.6,no
S3,5000,b,100,7.33,10.36,2295.2,13.7,no
S3,5000,c,100,5.85,8.57,2011.0,4.0,no
S3,20000,a,100,23.99,39.91,6623.6,97.0,no
S3,20000,b,100,21.20,29.57,6367.7,38.1,no
S3,20000,c,100,17.11,25.22,5897.6,11.4,no
S3,50000,a,100,55.93,121.39,13660.1,219.6,no
S3,50000,b,100,49.24,59.17,13795.0,66.5,no
S3,50000,c,100,38.62,56.65,11874.9,21.6,no
```

### Estimación de uso

Media de las clases (b) y (c), suponiendo 50 % de cada una:

| corpus | TM | unidades PENDING | media b/c | tiempo total |
|---|---:|---:|---:|---:|
| S1 | 1 000 | 5 000 | 8.29 ms | 41.5 s |
| S1 | 5 000 | 20 000 | 35.62 ms | 712.3 s |
| S1 | 20 000 | 50 000 | 136.30 ms | 6 814.8 s |
| S2 | 1 000 | 5 000 | 19.03 ms | 95.2 s |
| S2 | 5 000 | 20 000 | 128.34 ms | 2 566.8 s |
| S2 | 20 000 | 50 000 | 497.27 ms | 24 863.8 s |
| S3 | 1 000 | 5 000 | 1.58 ms | 7.9 s |
| S3 | 5 000 | 20 000 | 6.59 ms | 131.8 s |
| S3 | 20 000 | 50 000 | 19.16 ms | 957.8 s |

En S3, con consultas (b)/(c) mayoritarias, la media no supera 50 ms/consulta
en ninguno de los tamaños probados: 1.58 ms (1 000), 6.59 ms (5 000),
19.16 ms (20 000) y 43.93 ms (50 000). La clase (a) de S3 sí supera 50 ms
solo en 50 000 (55.93 ms).

## Fase 4.3 — Tope de candidatos fuzzy y benchmark realista

### Parámetro y semántica

- `chain.fuzzy_max_candidates`: entero >= 0, por defecto **2000**; `0`
  desactiva el tope. La validación vive en `config.py` y el error incluye
  `chain.fuzzy_max_candidates`.
- `TranslationMemory.lookup_fuzzy(..., max_candidates=None)`: si es `None`
  usa el valor por defecto de la instancia; `0` significa sin tope. Si hay
  más candidatos que el tope, se ordenan por distancia de longitud al texto y,
  en empate, por `source_norm`, y se evalúan solo los primeros. Se registra
  `logger.debug` con el número descartado.
- Cableado sin tocar providers: `Project.create` escribe el valor en la
  configuración y `Project.tm` lo aplica a la instancia `TranslationMemory`
  (`default_max_candidates`). `TMProvider` ya usa esa misma instancia y llama
  a `lookup_fuzzy` sin pasar el argumento, por lo que hereda el tope por la
  vía de config existente. No hizo falta modificar `pipeline.py`.
- El tope puede cambiar resultados en casos extremos: si un candidato de
  longitud menos cercana tiene una similitud alta pero queda fuera de los
  primeros 2000, deja de evaluarse. Los candidatos de longitud exacta tienen
  prioridad; por eso una coincidencia de longitud exacta sigue encontrándose.

### Benchmark realista

`tests/test_tm_benchmark.py` usa un generador tipo S3 (plantillas de diálogo,
vocabulario amplio, 10 % frases largas y 10 % interjecciones), TM de 20 000
entradas y 100 consultas mezcladas a/b/c. Resultado real:

```
TM benchmark S3: con tope 2000: 0.976s, 9.76 ms/consulta;
sin tope: 1.704s, 17.04 ms/consulta
1 passed in 2.84s
```

Con el tope por defecto la media es **9.76 ms/consulta**, por debajo de 50 ms.

Peor caso adverso medido en `scratch/worst_case_cap.py` (S2, 20 000 entradas,
clase a, tope 2000):

```
S2 20000 clase a tope 2000: media=463.46 ms, p95=1221.62 ms, n=100
```

### Tests y cierre

- `test_tm_candidates.py`: tope efectivo (contador de `ratio`), determinismo,
  longitud exacta con tope, cap 0 idéntico a sin tope, log DEBUG y rechazo de
  negativos.
- `test_tm_equivalence.py` sigue sin modificarse y en verde.
- `test_config.py` valida negativos, float y booleanos con la ruta de clave.
- `test_project.py` comprueba que `Project.tm` hereda el valor 2000.
- Recuento: **216 passed, 1 skipped** (benchmark). El total anterior era 207;
  se añadieron 5 tests de tope y 4 de configuración.
- `git diff --stat -- src` lista solo
  `core/translation_memory.py`, `core/config.py` y `core/project.py`;
  `engines/`, `providers/` y `plugins/` siguen vacíos.
- `pip install -e ".[dev]"` y `compileall -q src tests`: OK.

## Fase 5a — Proveedor Ollama

### Verificación real

- `which ollama`: `/usr/bin/ollama`.
- Cliente/servidor: **Ollama 0.40.17**.
- Servidor arrancado temporalmente con `ollama serve`; `/api/tags` devolvió
  literalmente `{"models":[]}`.
- Llamada mínima a `/api/chat` sin modelo instalado:
  `{"error":"model 'no-such-model' not found"}` (HTTP 404).
- No hay modelos instalados; no se descargó ninguno. **No se probó contra un
  modelo real.**
- El formato de `/api/chat` se tomó de la documentación oficial:
  `https://docs.ollama.com/api/chat` (OpenAPI `0.1.0`, consultada el
  2026-11-24). Campos usados: `model`, `messages` (`role`/`content`),
  `stream`, `options.temperature`, `options.num_ctx`; respuesta
  `message.content`. No se inventaron campos.

### Implementación

- `providers/ollama_provider.py`: `id="ollama"`, `requires_network=True`,
  `requires_gpu=False`, `supports_glossary=False`.
- Config: `host` (solo `http://`/`https://`), `model` obligatorio,
  `temperature` (0.2), `timeout` (30), `num_ctx` opcional.
- `is_available()`: modelo vacío, servidor caído (timeout 3 s) o modelo
  ausente; mensajes con `ollama serve` / `ollama pull <model>`.
- Una petición `/api/chat` por unidad con `stream:false`; prompt de sistema
  fijo, contexto (`context_prev`/`speaker`) marcado como contexto y texto
  original intacto.
- Limpieza: `strip()` y un par de comillas envolventes solo si el original no
  las tenía. Sin heurísticas sobre `XPH{n}X`.
- Respuesta vacía, JSON inválido o campo ausente: `ProviderResult` con error
  por unidad; no excepción; continúa con las demás.
- `confidence=0.6`, `status=MT`, `final=True`.
- Logs: solo DEBUG con número de unidades; nunca texto de unidad en INFO.
- Sin escrituras en TM/units.json; la concurrencia la controla la cadena.

### Registro y tests

- Entry point:
  `linguaforge.providers` → `ollama = "linguaforge.providers.ollama_provider:OllamaProvider"`.
- Registro integrado en `pipeline._provider_classes()` para que
  `--chain ollama` funcione aunque el entry point aún no esté recién
  instalado. Es el único cambio en `core/` y está justificado por el registro.
- Tests con `http.server` local en `tests/test_ollama_provider.py`:
  disponibilidad (modelo vacío, servidor caído, modelo ausente, correcto),
  validación de host, petición/prompt/contexto, respuesta correcta, vacía,
  JSON roto, HTTP 500, timeout, comillas, cadena con placeholders, respaldo
  por segmentos al destruir `XPH0X`, `max_workers=1` vs 4 y logs.
- `linguaforge doctor` muestra
  `proveedores: argos(api 1), glossary(api 1), manual(api 1), ollama(api 1), tm(api 1)`.

### Resultado y límites

- `pytest -q -ra`: **231 passed, 1 skipped** (benchmark).
- `pip install -e ".[dev]"` y `compileall -q src tests`: OK.
- `src/` solo cambia `providers/ollama_provider.py` (nuevo) y el registro en
  `core/pipeline.py`; `engines/`, `plugins/` y `providers/base.py` intactos.
- **No probado:** un modelo Ollama real, calidad de traducción, GPU, ni
  respuestas de un servidor con modelos. Tampoco Windows.

## Fase 5b — Proveedores Apertium y LibreTranslate

### Verificación

- Apertium **no está instalado** en este entorno: `which apertium` falla y
  `apertium -l` no existe. No se instaló nada del sistema.
- Interfaz documentada desde el manpage oficial de Debian
  `apertium 3.9.12-2+b2`
  (`https://manpages.debian.org/unstable/apertium/apertium.1.en.html`,
  actualizado 2026-06-28): `apertium [opciones] par`, `-l` lista direcciones,
  stdin/stdout por defecto y `-u` desactiva el marcado de desconocidas con
  `*`. Se usa sin `-u` precisamente para detectar `*`.
- LibreTranslate no tiene servidor local en esta máquina. El formato se tomó
  de la API Reference oficial
  `https://docs.libretranslate.com/api/operations/translate/`, consultada el
  2026-11-24 (la página no muestra número de versión explícito): formulario
  `q`, `source`, `target`, `format`, `api_key`; respuesta `translatedText`.
- **No se probó contra el binario real de Apertium ni contra un servidor
  LibreTranslate real.** Solo contra dobles locales.

### Implementación

- `providers/apertium_provider.py`: `id="apertium"`, sin red ni GPU; tabla
  ISO 639-1→639-3; `is_available()` comprueba `apertium` y el modo
  `eng-spa`/equivalente en `apertium -l`; un `subprocess.run` por unidad con
  lista de argumentos, `shell=False`, stdin/stdout y timeout. `*` baja la
  confianza a 0.3; confianza normal 0.45; errores y timeout por unidad.
- `providers/libretranslate_provider.py`: `id="libretranslate"`, red;
  `host` solo http/https; `api_key_env` guarda el **nombre** de la variable y
  la clave se lee en cada petición; nunca se registra ni se guarda. `/languages`
  con timeout de 3 s, `POST /translate` por unidad con `format=text`;
  respuestas inválidas/HTTP 500/timeout son errores por unidad.
- Ambos registrados en el mapa integrado de `pipeline.py`; entry points en
  `pyproject.toml`; extras `apertium=[]` y `libretranslate=[]` sin
  dependencias.
- La cadena conserva placeholders y usa el respaldo por segmentos si el
  proveedor los destruye; probado con ambos dobles.

### Limpieza de tests

Aserciones de `tests/test_plugin_loader.py` ajustadas para que añadir
proveedores no las rompa:

- `test_discover_and_select_engine`: igualdad de conjunto de motores →
  pertenencia (`{"demo", "other"} <= ids`).
- `test_discover_provider_classes`: lista exacta → pertenencia y búsqueda
  explícita de `demo_provider`.
- Nuevo test `test_discovered_plugin_ids_are_unique`: ids de motores y
  proveedores sin duplicados.

No se cambió ningún test de fases anteriores salvo esta limpieza.

### Resultado

- `pytest -q -ra`: **245 passed, 1 skipped** (benchmark).
- `doctor`:
  `proveedores: apertium(api 1), argos(api 1), glossary(api 1),
  libretranslate(api 1), manual(api 1), ollama(api 1), tm(api 1)`.
- `src/` solo añade los dos providers y registra ambos en
  `core/pipeline.py`; `engines/`, `plugins/` y `providers/base.py` intactos.
- `pip install -e ".[dev]"` y `compileall -q src tests`: OK.

### Límites

- Apertium real no instalado; no se probaron pares/modos reales.
- LibreTranslate real no disponible; no se probó calidad ni API keys reales.
- Windows, GPU y cargas reales no probados.

## Fase 5c — Proveedor cloud y cierre de la Fase 5

### Marcador `*` de Apertium

- Se pasa `-u` al binario, documentado en el manpage de Apertium 3.9.12
  (`-u Disable marking of unknown words with the '*' character`), para que el
  marcado no llegue al target.
- Si aun así aparece un `*` residual en stdout, el proveedor devuelve un
  `ProviderResult` con error y `text=None`; nunca se inyecta ese marcador.
- Test añadido: un binario falso que marca con `*` no deja `*` en el target
  final; se actualizó el test anterior de `*` para la nueva decisión.

### Stub cloud

- `providers/cloud_api_provider.py`: `id="cloud"`, red, sin GPU ni glosario.
- Contrato propio documentado en el docstring: `POST <endpoint>` con JSON
  `{"text","source","target"}` y respuesta `{"translation"}`; la clave se
  envía en `Authorization: Bearer <clave>`.
- Config: `endpoint` http/https, `api_key_env` (nombre de variable), `timeout`
  (30). No hay servicio real integrado; cada servicio necesitará su adaptador.
- `is_available()` no hace red: exige endpoint y variable de entorno no vacía;
  no muestra el valor de la clave.
- La clave se lee en cada petición y no aparece en logs, errores, `repr` ni
  `units.json`.
- Registro manual en `pipeline._provider_classes()` (decisión explícita) y
  entry point en `pyproject.toml`; extra `cloud=[]` sin dependencias.

### Auditoría de claves

`scratch/key_audit.py` ejecuta la cadena real contra servidores falsos de
LibreTranslate y cloud, con una clave centinela en el entorno, y busca la
clave en logs DEBUG, `units.json`, `tm.sqlite`, `linguaforge.toml`,
`workspace/` y stdout/stderr del CLI:

```
LibreTranslate requests: 1
Cloud requests: 1
CLI exit: 0, 0
apariciones de la clave: 0
```

### Resultado

- `pytest -q -ra`: **257 passed, 1 skipped** (benchmark).
- `doctor`:
  `proveedores: apertium(api 1), argos(api 1), cloud(api 1),
  glossary(api 1), libretranslate(api 1), manual(api 1), ollama(api 1),
  tm(api 1)`.
- `git diff --stat -- src`: solo `apertium_provider.py` (ajuste `*`),
  `cloud_api_provider.py` (nuevo) y el registro en `pipeline.py`;
  `engines/`, `plugins/` y `providers/base.py` intactos.
- `pip install -e ".[dev]"` y `compileall -q src tests`: OK.
- El `--offline` de `cloud`, `ollama` y `libretranslate` está cubierto con
  código de salida 5 y mensaje claro.

### Límites

- El proveedor cloud es un stub, no un servicio real.
- No se probó Apertium real, LibreTranslate real ni calidad de traducción.
- Windows y cargas reales no probados.


## Fase 6 — Documentación y cierre del MVP

- README reescrito con qué es/no es, instalación, flujo real de seis comandos,
  tabla de proveedores, rendimiento de Argos/TM, activación de tests
  omitidos, seguridad, ejemplo ejecutable de plugin y limitaciones.
- `tests/test_docs.py` comprueba el ejemplo de plugin, los subcomandos del
  CLI, la licencia/commit de referencia en CREDITS y la ausencia de rutas
  personales/claves.
- CREDITS ampliado con Stanza, Ren'Py SDK, Ollama y LibreTranslate; se indica
  explícitamente "inspiración de diseño, sin código copiado" para la
  referencia MIT.
- Apertium: un `*` residual solo es error si hay más asteriscos que en el
  source; `*sigh*` se conserva y una marca añadida se rechaza.
- No se añadieron funcionalidades.
- Resultado final: **261 passed, 1 skipped** (benchmark); `pip install -e` y
  `compileall` OK.

### Tabla final de desviaciones respecto al prompt maestro

| Área | Desviación | Justificación |
|---|---|---|
| Tests Fase 0 | Se añadió `tests/test_models.py`, no listado en la estructura. | La sección 14 exige una prueba trivial de instanciación. |
| Raíz del proyecto | Se trabajó directamente en el cwd, no en una subcarpeta `linguaforge/`. | Decisión indicada por el usuario; el paquete sigue en `src/linguaforge/`. |
| Empaquetado | `hatchling` + `artifacts` para el CSV semilla. | El backend no estaba fijado; se verificó que el wheel incluye el glosario. |
| Unicode en golden | Se conserva el BOM UTF-8 que emite el SDK. | Es necesario para el round-trip byte a byte de los archivos reales. |
| Parser | `speaker` de `extend`/narrador es `None`; los atributos de imagen usan el primer identificador. | Es la interpretación práctica del comentario generado por el SDK. |
| TM | Se añadieron `length`, índice y `fuzzy_max_candidates`; el índice único no cambia. | Rendimiento medido en Fases 4.1–4.3, con equivalencia contra la referencia. |
| Benchmark TM | El benchmark legado usa consultas no relacionadas del mismo vocabulario; el perfil S3 usa otra mezcla. | Se reportan ambos números sin cambiar el benchmark para ocultar el peor caso. |
| Apertium | Se pasa `-u` y un `*` residual se convierte en error. | Evita que marcas de palabras desconocidas lleguen al target. |
| Apertium | No se probó el binario real. | No está instalado; se usó un ejecutable falso y la documentación oficial. |
| LibreTranslate | No se probó un servidor real. | No hay servidor local; se usó HTTP falso y la API oficial. |
| Ollama | No se probó un modelo real. | El servidor respondió sin modelos; no se descargó ninguno. |
| Cloud | Es un stub con contrato propio, no un servicio real. | El prompt pide una plantilla genérica sin integrar un servicio concreto. |
| Registro de proveedores | Se añaden imports al mapa de `pipeline.py`. | Permite `--chain <id>` sin depender de que el entry point se haya reinstalado. |
| CLI review | `review export` escribe a stdout. | La especificación no fija un archivo de destino; permite redirección shell. |
| Entorno | Sistema con Python 3.14; venv de pruebas con 3.12. | `requires-python` es `>=3.11,<3.14`; 3.14 queda fuera. |
| Windows | No probado. | No hay máquina Windows disponible; el código usa `pathlib` y listas de argumentos. |

## Fase 7 — Juegos reales

Medición de solo lectura sobre dos juegos; no se modificó `src/` ni `tests/`.
Los proyectos están fuera del repo, en `~/proyectos/prueba_juegoA` y
`~/proyectos/prueba_juegoB`.

### Reconocimiento

| dato | Juego A | Juego B |
|---|---:|---:|
| `detect` | `renpy 0.60` (código 0) | `renpy 0.60` (código 0) |
| `.rpy` / `.rpyc` / `.rpa` / `.rpym` en `game/` sin `tl/` | 0 / 0 / 1 / 0 | 0 / 0 / 5 / 0 |
| tamaño del juego | 1.1 GB | 1.5 GB |
| motor del juego vs SDK 8.4.1.25072401 | 8.5.2.26010301 (más nuevo) | desconocido; `game/cache/build_info.json` indica 21.0.0-wip.8194 |
| espacio libre en `~` | 1.6 TB | 1.6 TB |

Hashes previos (SHA-256 por archivo y agregado del manifiesto):

| juego | archivos | bytes | tiempo | agregado |
|---|---:|---:|---:|---|
| A | 1 402 | 1 081 685 627 | 0.51 s | `e6d6a14842b8daf671bc9ad1f3afd2c4ca0a0c50463c58a070cc56d06909c3a5` |
| B | 1 149 | 1 508 719 179 | 0.74 s | `87b8a8ff4fd44f926e72af1e5ff06118d66c995759213dd3f99c437708ba2c08` |

Los hashes posteriores coincidieron exactamente con estos dos agregados.

### Extracción

| juego | unidades | kind | warnings | tiempo | código | workspace |
|---|---:|---|---|---:|---:|---:|
| A | 12 | string=12, dialogue=0 | 2: fuente y SDK más viejo | 2.765 s | 0 | 1.8 MB |
| B | 0 | — | — | 0.851 s | 1 | 7.4 MB |

A generó únicamente `common.rpy` y las 12 unidades tienen origen
`renpy/common/...`; no se extrajo contenido de `archive.rpa`. No apareció el
aviso de `.rpa` porque el SDK sí generó un archivo de traducción (`common.rpy`).

B falló al cargar el juego. Últimas líneas relevantes del log del SDK (sin
texto de diálogo):

```
File "game/src/+config.rpy", line 1, in <module>
File "game/src/+config.rpy", line 2, in _execute_python_hide
ModuleNotFoundError: No module named 'saga'
```

### Estadísticas de placeholders

| métrica | A | B |
|---|---:|---:|
| unidades | 12 | 0 |
| con placeholder | 3/12 (25.0 %) | — |
| con tokens adyacentes | 0/12 (0.0 %) | — |
| `{etiqueta}` / `[interpolación]` / `%formato` | 1 / 3 / 0 | — |
| escapes `{{` / `[[` / `%%` / `\n` | 0 / 0 / 0 / 0 | — |
| top etiquetas | `/color=1` | — |
| top interpolaciones | `identifier=1`, `tl.filename=1`, `tl.linenumber=1` | — |
| longitud (min/mediana/p95/max) | 4 / 22 / 42 / 52 | — |
| source con `*` | 0/12 | — |
| con speaker / speakers distintos | 0/12 (0.0 %) / 0 | — |

### Traducción

- A `translate --chain glossary,tm,manual --offline`: **0 targets**, 0.052 s;
  no hubo coincidencias de glosario/TM sobre las 12 unidades.
- Muestra Argos de A: disponibles 3 con placeholder y 9 sin; muestra 12/12
  (semilla 42). **0 ERROR, 0 residuos, 0 respaldos**; 1.94 s, 6.19 unidades/s.
  Estimación lineal para las 12 unidades: 1.94 s.
- B no se tradujo: no hay unidades extraídas.
- No se ejecutó la traducción completa con Argos: no hubo confirmación en el
  chat (la estimación de A sería pequeña, pero B no tiene datos).

### Inyección y lint

- A `inject --dry-run`: **1 archivo** (`common.rpy`).
- A sobre una copia temporal `build_game_copy` (scripts): 1 archivo escrito,
  `game/tl/spanish/` existe y `renpy.sh <copia> lint` devuelve **0**.
  El original no cambió (hash igual).
- B no se inyectó: no hay unidades ni `tl_generated`.
- No se abrió ninguna interfaz gráfica.

### Hallazgos clasificados

1. **Bug del proyecto (aviso de archivos `.rpa`, gravedad media):** con A, el
   SDK solo generó `common.rpy`, no extrajo el contenido del juego, y
   `warnings_for_archives()` no avisó porque vio un `.rpy` generado. Pasos:
   `linguaforge extract` sobre A; las 12 unidades son `renpy/common/...` y no
   aparece el aviso de `.rpa`. No se corrige en esta fase.
2. **Problema del juego/SDK (gravedad alta para B):** el SDK 8.4.1 no puede
   cargar el juego B; el log muestra `ModuleNotFoundError: No module named
   'saga'` en `game/src/+config.rpy`. Es independiente del pipeline de
   LinguaForge; no se intentó un parche.
3. **Problema del juego/SDK (A):** el motor 8.5.2 es más nuevo que el SDK
   8.4.1; puede explicar que no se extraiga el contenido del `.rpa`. Se emitió
   el aviso de versión.
4. **Dato nuevo:** A solo aporta 12 cadenas de interfaz comunes; el análisis de
   placeholders no representa el texto del juego. No se observaron tokens
   raros adicionales en esas 12 cadenas.
5. **Dato nuevo:** no hubo unidades con `*`, por lo que el ajuste de Apertium
   no se ejercitó con texto real; solo con dobles.
6. **Rendimiento:** 12 unidades no permiten medir TM/checkpoint a escala.
   `/usr/bin/time -v` no está instalado; no se obtuvo memoria máxima.
7. **Inyección:** A pasa lint con el `common.rpy` generado; no hay evidencia de
   lint con contenido real del juego.

## Fase 7.1 — diagnóstico

Solo medición; no se modificó `src/` ni `tests/`. Los juegos originales no
cambiaron (hashes A/B idénticos a los de la Fase 7).

### Juego B con `copy_mode = "full"`

- Proyecto: `~/proyectos/prueba_juegoB_full`.
- `df -h ~`: 1.6 TB libres antes de la copia (suficiente para 1.5 GB).
- `extract` con `copy_mode="full"`: **código 1**, **0 unidades**, sin `kind`,
  0 warnings, **0.686 s**, `workspace/` 9.2 MB.
- Error final del log del SDK:

  ```
  ModuleNotFoundError: No module named 'saga'
  ```

- El error es el mismo que en la Fase 7; `full` no lo cambia.
- En el `game/` original no existe físicamente `game/src/`; el único
  directorio de primer nivel es `cache/` y hay **0 archivos `.py`**. El
  contenido fuente está dentro de los `.rpa`.
- El único SDK del sistema es `/opt/renpy-sdk`
  (`pacman`: `renpy-sdk-bin 8.4.1.25072401-1`); no hay otra versión instalada.

### Juego A: cabecera e índice del `.rpa`

Lectura de solo lectura. La cabecera es:

```
RPA-3.0 00000000393ddf98 42424242
```

- Formato: **RPA-3.0**
- Offset del índice: `0x393ddf98` = 960 356 248.
- El índice se inspeccionó con `pickletools.genops` sobre los bytes
  descomprimidos, sin deserializar el pickle (no se ejecutó código del
  archivo). Índice descomprimido: 512 146 bytes, 7 516 rutas candidatas.
- Entradas por extensión:

| extensión | entradas |
|---|---:|
| `.webp` | 4 034 |
| `.rpyc` | 1 490 |
| `.rpy` | 1 453 |
| `.webm` | 220 |
| `.png` | 200 |
| `.mp3` | 76 |
| `.ogg` | 13 |
| `.wav` | 12 |
| `.ttf` | 4 |
| `.rpyb` | 3 |
| `.txt` | 2 |
| `.otf` | 2 |
| `.jpg` | 2 |
| `.rar` | 2 |
| `.psd` | 1 |
| `.rpym` | 1 |
| `.rpymc` | 1 |
| **total** | **7 516** |

### Hallazgos clasificados

1. **Problema del juego/SDK (B):** `saga` no existe como paquete/directorio
   físico en `game/src/` (no hay `game/src/` ni `.py`), y el SDK 8.4.1 falla
   al cargar `game/src/+config.rpy`. `copy_mode="full"` no cambia el error.
2. **Dato nuevo (B):** el código fuente está dentro de los `.rpa`; no hay una
   carpeta `game/src/` que inspeccionar.
3. **Problema del juego/SDK / limitación conocida (A):** el RPA-3.0 contiene
   1 453 `.rpy` y 1 490 `.rpyc`, pero el SDK 8.4.1 solo produjo las 12 cadenas
   de `renpy/common`. El archivo es legible; la causa probable es la diferencia
   motor 8.5.2 / SDK 8.4.1 o el formato interno del juego.
4. **Bug del proyecto (A, ya reportado en Fase 7):** el aviso de `.rpa` no
   aparece cuando el SDK genera solo `common.rpy`. No se corrigió.
5. **Dato nuevo:** no hay otro SDK instalado que permita probar A con 8.5.2.
6. **Rendimiento:** con 12 unidades no se puede medir TM/checkpoint a escala;
   `/usr/bin/time -v` no está instalado, así que no se midió memoria máxima.

## Fase 7.2 — SDK nuevo

### Verificación del SDK

- `~/sdks/` contiene `renpy-8.5.3-sdk`.
- `renpy.sh --version`: **Ren'Py 8.5.3.26051504**.
- El motor de A es **8.5.2.26010301**: el SDK nuevo es **posterior**.
- `/opt/renpy-sdk` sigue intacto: **8.4.1.25072401**, mismas marcas de tiempo
  de `renpy.sh` y `renpy/vc_version.py`.
- No se instaló ni descargó nada.

### Extracciones

| proyecto | SDK | copy_mode | unidades | kind | warnings | tiempo | código | workspace |
|---|---|---|---:|---|---:|---:|---:|---:|
| A full | 8.4.1 | full | 12 | string=12 | 2 (fuente, SDK viejo) | 1.899 s | 0 | 1.9 MB |
| A scripts | 8.5.3 | scripts | 12 | string=12 | 1 (fuente) | 2.559 s | 0 | 1.8 MB |
| A full | 8.5.3 | full | 12 | string=12 | 1 (fuente) | 1.660 s | 0 | 1.9 MB |
| B scripts | 8.5.3 | scripts | 0 | — | 0 | 0.645 s | 1 | 7.4 MB |

- A sigue produciendo solo 12 cadenas, todas con origen `renpy/common`; el
  modo `full` y el SDK 8.5.3 no cambian el resultado.
- B falla con la misma última línea: `ModuleNotFoundError: No module named
  'saga'`. El error no cambia respecto a 8.4.1.
- No hay unidades reales nuevas; no se ejecutó `real_stats.py` ni la muestra
  de Argos (no había >12 unidades de contenido real).

### Hashes y clasificación

- Hashes A/B idénticos a la Fase 7:
  A `e6d6a14842b8daf671bc9ad1f3afd2c4ca0a0c50463c58a070cc56d06909c3a5`,
  B `87b8a8ff4fd44f926e72af1e5ff06118d66c995759213dd3f99c437708ba2c08`.

1. **Problema del juego/SDK (A):** incluso con SDK 8.5.3 y copia `full`, el
   SDK solo extrae `renpy/common`; el RPA-3.0 es legible, pero su contenido no
   aparece en la extracción. No es un problema de symlink ni de versión de SDK
   únicamente.
2. **Problema del juego/SDK (B):** sigue faltando el módulo `saga`; SDK 8.5.3
   no lo resuelve.
3. **Dato nuevo:** A y B no aportan unidades reales en este entorno; no se
   pueden medir placeholders ni Argos sobre contenido real.
4. **Limitación conocida:** el aviso de `.rpa` de A sigue sin dispararse
   cuando solo se genera `common.rpy` (Fase 7).
5. **Dato nuevo:** `/opt` no se tocó; el SDK nuevo está separado en `~/sdks`.

No se recomienda ni se aplica ningún cambio de código.

## Fase 7.3 — Aviso de extracción parcial

- Se verificó el formato real de `origin` en
  `~/proyectos/prueba_juegoA_full/units.json`: por ejemplo
  `renpy/common/000statements.rpy:28` y, para contenido del juego,
  `game/<archivo>.rpy:<línea>`.
- `partial_extraction_warnings(units, game_dir)` en `archives.py`: si hay al
  menos un `.rpa`, hay unidades y ninguna tiene origen bajo `game/`, devuelve
  el aviso:

  > Solo se extrajeron cadenas de interfaz del motor; el contenido del juego
  > puede estar dentro de archivos .rpa que el SDK no pudo cargar. El
  > desempaquetado queda fuera del MVP.

- `extractor.py` añade ese aviso junto a los demás. No falla y no se muestra
  si no hay `.rpa` o si alguna unidad tiene origen `game/`.
- Tests añadidos en `test_renpy_extractor.py`:
  `.rpa` + solo `common.rpy` → aviso; `.rpa` + `script.rpy` del juego → sin
  aviso; sin `.rpa` + solo `common.rpy` → sin aviso. Los tests anteriores
  siguen pasando.
- `linguaforge extract` sobre `~/proyectos/prueba_juegoA_full` con SDK 8.4.1:
  código 0, 12 unidades, **3 warnings** (fuente, extracción parcial y SDK
  anterior al motor), 1.894 s. El texto del aviso parcial es el anterior.
- Hashes A/B idénticos a la Fase 7:
  A `e6d6a14842b8daf671bc9ad1f3afd2c4ca0a0c50463c58a070cc56d06909c3a5`,
  B `87b8a8ff4fd44f926e72af1e5ff06118d66c995759213dd3f99c437708ba2c08`.

### Clasificación

- **Bug del proyecto corregido:** el aviso falso negativo de la Fase 7 ya no
  ocurre en A cuando solo se extrae `common.rpy` y hay `.rpa`.
- **Limitación conocida:** el aviso describe el problema, pero el contenido
  real del `.rpa` sigue sin extraerse con este SDK.
- **Dato nuevo:** el formato de `origin` es una ruta POSIX relativa con
  `:línea`; la comprobación usa `game/` y `renpy/common/`.

No se recomienda ni se aplica ningún otro cambio.

## Fase 8 — Norika's Case

Solo medición de solo lectura; no se modificó `src/` ni `tests/`. El juego
original no cambió (hash idéntico antes/después). No se pegó texto del juego.

### Reconocimiento

| dato | valor |
|---|---|
| `linguaforge detect` | `renpy 0.95` (código 0, 0.083 s) |
| `.rpy` en `game/` (total / sin `tl/`) | 19 / **1** (`WITHBLINK/WITHBLINK.rpy`) |
| `.rpyc` en `game/` (total / sin `tl/`) | 41 / **23** |
| `.rpa` en `game/` | **0** |
| `.rpym` / `.rpymc` en `game/` | 1 / 1 (ambos en `tl/None/`) |
| `game/tl/` | existe |
| idiomas en `game/tl/` | `english`, `None` (no hay `spanish`) |
| `tl/english` | 18 `.rpy` + 18 `.rpyc` |
| `tl/None` | `common.rpym` + `common.rpymc` |
| tamaño | 3.6 GB |
| motor del juego | `8.3.2.24090902` (`renpy/vc_version.py`) |
| SDK nuevo | `8.5.3.26051504` (motor del juego **anterior** al SDK) |
| Python del juego / del SDK | 3.9 / 3.12 |

No hay `.rpa`, así que no hubo cabecera ni índice que leer.

Hash SHA-256 previo (manifiesto completo, solo lectura):

| archivos | bytes | tiempo | agregado |
|---:|---:|---:|---|
| 5 007 | 3 767 116 564 | 1.97 s | `f06a770a0932677faf5c5077536d2f9a052698457609a9d3e98f8a18fc2f4ba5` |

El hash posterior coincidió exactamente; el original no se tocó.

### Extracción

Proyecto `~/proyectos/prueba_norika`, `copy_mode` por defecto (`scripts`),
`RENPY_SDK=~/sdks/renpy-8.5.3-sdk`.

| métrica | valor |
|---|---:|
| código de salida | **0** |
| unidades | **316** |
| kind | `string=316`, `dialogue=0` |
| warnings propios | **2** (fuente; `SyntaxWarning` del SDK `invalid escape sequence '\L'`) |
| tiempo | **3.063 s** |
| workspace | 11 MB |

Las 316 unidades tienen origen bajo `renpy/common/` (19 archivos distintos);
**ninguna** tiene origen bajo `game/`. El SDK generó
`game/tl/spanish/common.rpy` (28 183 bytes) y nada más del juego.

No apareció el aviso de extracción parcial de la Fase 7.3 porque ese aviso
requiere al menos un `.rpa` y este juego no tiene ninguno (comportamiento
esperado según la especificación de 7.3).

### Causa raíz (código del SDK, no del proyecto)

En `renpy/translation/generation.py`, `translate_list_files()` solo incluye
archivos que terminan en `.rpy`, `.rpym` o `_ren.py`, y descarta las rutas que
empiezan por `tl/`. Los `.rpyc` no se escanean para generar traducciones.

- Norika solo trae `.rpyc` sueltos; su único `.rpy` fuera de `tl/` es
  `WITHBLINK/WITHBLINK.rpy` (trivial).
- El texto del juego está en `.rpyc` y en `tl/english/*.rpy`; estos últimos
  quedan excluidos por estar bajo `tl/`.
- Por eso `translate spanish` solo produce cadenas de `renpy/common`
  (316), aunque el juego cargó sin error (`log.txt`: `Loading script took
  2245 ms`).

No se repitió con `/opt/renpy-sdk` porque el resultado no fue un fallo (código
0), sino extracción parcial, y la regla de la fase indica detenerse aquí.

### Parada

Según el apartado 2, al ser una extracción solo de `renpy/common`, se detuvo
la fase antes del apartado 3. Por tanto **no** se ejecutaron estadísticas de
placeholders, round-trip, muestra Argos, traducción ni inyección.

### Clasificación

1. **Limitación conocida (SDK Ren'Py):** `renpy translate` no escanea
   `.rpyc` ni `tl/`; un juego solo-`.rpyc` no genera diálogo traducible.
2. **Problema del juego/SDK:** el juego distribuye el texto en `.rpyc` y en
   `tl/english/*.rpy`, sin `.rpa` y sin fuentes `.rpy` jugables fuera de `tl/`.
3. **Dato nuevo:** la versión no es la causa; el motor 8.3.2 es anterior al
   SDK 8.5.3 y el script cargó correctamente (Python 3.9 → 3.12).
4. **Limitación conocida del proyecto:** el aviso de extracción parcial de la
   Fase 7.3 está condicionado a la presencia de `.rpa`, por lo que un juego
   solo-`.rpyc` también queda sin aviso. Es el comportamiento especificado en
   7.3; no se cambia aquí.
5. **Dato nuevo:** el único warning técnico es un `SyntaxWarning` del SDK
   (`invalid escape sequence '\L'`) al cargar el juego; no es del pipeline.
6. **Dato nuevo:** con 316 cadenas de interfaz y 0 del juego no se pueden
   medir placeholders ni Argos sobre texto real.

No se recomienda ni se aplica ningún cambio de código.

## Fase 8.1 — texto real de tl/english

Solo medición; no se modificó `src/` ni `tests/`. El juego original no cambió
(hash idéntico al de la Fase 8). No se reprodujo texto del juego.

### 1. Formato

`game/tl/english/`: **18 `.rpy`**, **3 650 962 bytes**. Nombres: `beach`,
`common`, `emiroom`, `final`, `gallery`, `gameev`, `gasev`, `h6`, `h7`,
`katiepark`, `kattennis`, `monoffice`, `options`, `photostudio`, `sci_game`,
`screens`, `script`, `valentine` (todos `.rpy`).

| archivo | bloques diálogo | bloques `strings:` | `old` | `new` | bytes |
|---|---:|---:|---:|---:|---:|
| `script.rpy` | 3 729 | 20 | 94 | 94 | 966 569 |
| `common.rpy` | 0 | 1 | 312 | 312 | 30 766 |
| `beach.rpy` | 506 | 5 | 19 | 19 | 116 227 |

El formato es `translate english <label>:` para diálogo y
`translate english strings:` con pares `old`/`new` para cadenas. `tl_parser`
acepta el idioma `english` (no filtra por idioma), así que el formato general
coincide. Excepción: **un** `translate english strings:` está indentado
(`h7.rpy`) y `_HEADER_RE` lo exige en columna 0, por lo que no lo reconoce.

BOM: **17 de 18** archivos tienen BOM UTF-8 (todos menos `valentine.rpy`). La
primera línea es un comentario en todos, así que el BOM no oculta ninguna
cabecera.

### 2. Round-trip del parser

| comprobación | resultado |
|---|---|
| archivos leídos | 18/18 |
| `serialize(parse(t)) == t` byte a byte | **0 fallos** |
| errores de lectura/parseo | 0 |
| entradas con centinela | 14 821 |
| spans solapados | 0 |
| fallos del round-trip con centinela | **0** |
| warnings | **14** |

Los 14 warnings: **12** de “estructura no reconocida” (10 de un bloque
`strings:` indentado: 5 `old` + 5 `new`; 2 de las líneas activas `nvl`) y
**2** de “línea activa sin cadena” (`nvl clear`).

Contabilidad de unidades: 14 067 bloques de diálogo + 761 pares `old`/`new`
= **14 828** esperadas; extraídas **14 821**; faltan **7** (5 cadenas + 2
diálogos) = **0.047 %**.

### 3. Estadísticas de placeholders

El `source` de las unidades es el comentario `# …` de los bloques de diálogo
y el `old` de los bloques `strings:` (texto original en inglés). El `new` o
línea activa es la traducción inglesa ya existente; no se reprodujo.

| métrica | valor |
|---|---:|
| unidades únicas | **14 821** |
| `dialogue` / `string` | **14 065 / 756** |
| con placeholder | 1 237/14 821 (**8.3 %**) |
| con adyacentes (piezas contiguas reales) | 56/14 821 (**0.4 %**) |
| tokens fusionados por adyacencia | **62** |
| `{etiqueta}` / `[interpolación]` / `%formato` | 1 314 / 571 / 6 |
| `{{` / `[[` / `%%` / `\n` | 0 / 0 / 0 / 18 |
| longitud min / mediana / p95 / max | 1 / 50 / 132 / 437 |
| con `*` en el source | 164/14 821 (**1.1 %**) |
| con speaker | 9 531/14 821 (**64.3 %**) |
| speakers distintos | **47** |
| fallos `unmask(mask(s)) == s` | **0** |

Top 15 etiquetas: `size=578`, `/size=577`, `a=55`, `/a=48`, `#month=12`,
`#month_short=12`, `#weekday=7`, `#weekday_short=7`, `<omitido>=4`,
`image=4`, `used_mercenaries=2`, `/color=1`, `#file_time=1`, `#auto_page=1`,
`#quick_page=1`.

Top 15 interpolaciones: `viname=539`, `viname2=11`, `text=7`,
`renpy.display.tts.last=1`, `identifier=1`, `tl.filename=1`,
`tl.linenumber=1`, `u.version=1`, `index=1`, `count=1`, `problem=1`,
`name=1`, `i=1`, `total=1`, `control=1`.

Construcciones revisadas (unidades que las contienen / restauradas intactas):

| construcción | unidades | intactas |
|---|---:|---:|
| `{=estilo}` | 0 | 0 |
| `[var!q]` | 0 | 0 |
| `[var!t]` | 1 | 1 |
| `[a[0]]` | 0 | 0 |
| `%(x)s` | 0 | 0 |
| `{#comentario}` | 41 | 41 |
| `{vspace=...}` | 0 | 0 |
| `{image=...}` | 4 | 4 |

No apareció ninguna construcción que rompa `mask`/`unmask`; las 6
interpolaciones `%formato` son simples (`%s`/`%d`), no con nombre.

### 4. Muestra con Argos

Muestra en memoria desde el parser (no se tocó ningún proyecto): 1 237
disponibles con placeholder y 13 584 sin; **600** unidades (300 + 300,
semilla 42), 573 `dialogue` y 27 `string`.

| métrica | valor |
|---|---:|
| ERROR | **0** |
| `has_stray_chars` | **0** |
| vacías | 0 |
| respaldo por segmentos | **50** (todas del grupo con placeholder; 0/300 sin) |
| tiempo | **63.73 s** |
| unidades/s | **9.41** |
| extrapolación lineal a 14 821 | **1 574.26 s** (~26.2 min, estimación) |

No se tradujo el total: falta confirmación explícita.

### 5. Rendimiento del parseo

`parse` + `serialize` de los 18 archivos: **0.374 s**, 14 821 entradas,
RSS máximo **31 812 KB**. No se escribió `units.json` ni se creó proyecto.

### Clasificación

1. **Bug del proyecto (parser), gravedad baja:** `_HEADER_RE` no admite
   indentación; el bloque `translate english strings:` indentado de `h7.rpy`
   no se reconoce y sus **5 pares `old`/`new`** quedan como texto opaco (no
   se extraen). Reproducir: `parse()` sobre `h7.rpy`; 10 warnings en las
   líneas 3402/3403/3406/3407/3410… y 5 cadenas ausentes de `entries`.
2. **Bug del proyecto (parser), gravedad baja:** cuando una sentencia sin
   cadena (`nvl clear`) se interpone entre el comentario `# kaid_nvl "…"` y
   la línea activa, el parser empareja el comentario con `nvl clear` y pierde
   la unidad. Afecta a **2 diálogos** de `script.rpy` (líneas 543–546).
   Reproducir: `parse()` sobre `script.rpy`; 2 warnings de “línea activa sin
   cadena” y 2 de estructura opaca.
3. **Limitación de la métrica de scratch:** contar adyacentes con
   `token_spans(masked)` da 0 porque `mask` fusiona placeholders contiguos;
   la adyacencia real es 56 unidades y 62 tokens. `mask`/`unmask` restaura
   todo intacto; no es un fallo del pipeline.
4. **Dato nuevo:** 17/18 archivos con BOM; el round-trip byte a byte sigue
   siendo idéntico y la primera línea es un comentario, sin cabeceras ocultas.
5. **Dato nuevo:** el respaldo por segmentos se usó en 50/300 unidades con
   placeholder (16.7 %) y en 0/300 sin placeholder; el respaldo no produjo
   errores ni residuos.
6. **Limitación conocida / problema del juego-SDK:** el texto real solo es
   accesible desde `tl/english`; el comando `translate` del SDK no escanea
   `tl/` ni `.rpyc`, así que `linguaforge extract` sigue viendo solo
   `renpy/common` (Fase 8). Esta fase parseó `tl/english` directamente, fuera
   del pipeline normal.
7. **Dato nuevo:** el juego tiene 14 821 unidades reales; el parseo completo
   tarda 0.374 s y usa ~31.8 MB de RSS.
8. **Dato nuevo:** `%formato` simple = 6; `[var!t]` = 1; `{#…}` = 41;
   `{image=…}` = 4; `{=estilo}`, `[a[0]]`, `{vspace=…}` y `[var!q]` = 0.
   Todas las encontradas se restauran intactas.

No se recomienda ni se aplica ningún cambio de código.

## Fase 8.2 — Parser: cabeceras indentadas y sentencias intermedias

Solo se modificó `src/linguaforge/plugins/renpy/tl_parser.py` y sus tests.
`core/`, `engines/`, `providers/` y el resto de `plugins/` no se tocaron. Los
tests usan texto propio; el juego original no cambió.

### Bug 1 — cabecera indentada

Reproducción previa con texto propio:

```
  translate spanish strings:
      old "Hello"
      new "Hola"
```

Antes: **0 unidades y 0 warnings** (fallo silencioso). Causa: `_HEADER_RE`
estaba anclado a columna 0 (`^translate`).

Arreglo: `_HEADER_RE` admite espacios iniciales (`^\s*translate…`). La
indentación se conserva intacta porque solo se sustituyen spans de target.

Después: 1 unidad (`strings#…`), `source` correcto, round-trip byte a byte.

### Bug 2 — sentencia sin cadena entre comentario y línea activa

Reproducción previa con texto propio:

```
# game/script.rpy:1
translate spanish start_test:

    # kaid_nvl "Hello"
    nvl clear
    kaid_nvl "Hola"
```

Antes: **0 unidades y 2 warnings** (“línea activa sin cadena” y “estructura
no reconocida”). Causa: el comentario se emparejaba con la primera línea
activa (`nvl clear`), que no tiene cadena, y la línea con cadena quedaba como
texto opaco.

Arreglo: si la línea activa no contiene cadena, se marca como conservada
(consumida) y se busca la siguiente línea activa con cadena dentro del mismo
bloque. La sentencia intermedia no genera unidad ni warning de pérdida y se
serializa intacta.

Después: 1 unidad (`start_test#0`), `source`/`speaker` correctos, 0 warnings,
round-trip byte a byte.

### Tests

- Nuevo caso parametrizado por bug (2 variantes cada uno) y un caso combinado
  (cabecera indentada + sentencia intermedia).
- `tests/test_renpy_tl_parser.py`: 25 tests, todos en verde.
- Los tests anteriores y el round-trip de `golden/` no se modificaron y siguen
  pasando.
- `pytest -q -ra`: **268 passed, 2 skipped** (`sdk` sin
  `LINGUAFORGE_TEST_GAME`; benchmark sin `--run-benchmark`).

### Verificación real (solo lectura)

Sobre `game/tl/english/` de Norika's Case:

| métrica | antes 8.1 | después 8.2 |
|---|---:|---:|
| round-trip byte a byte | 0 fallos | **0 fallos** |
| warnings del parser | 14 | **0** |
| unidades | 14 821 | **14 828** |
| `dialogue` / `string` | 14 065 / 756 | **14 067 / 761** |
| centinela: entradas / solapamientos / fallos | 14 821 / 0 / 0 | **14 828 / 0 / 0** |
| fallos `unmask(mask(s))` | 0 | **0** |

Se alcanzó exactamente el esperado: **14 828 unidades y 0 warnings**. No se
ajustó el parser para forzarlo.

Hash del juego: `f06a770a0932677faf5c5077536d2f9a052698457609a9d3e98f8a18fc2f4ba5`,
idéntico al de la Fase 8.

### Clasificación

1. **Bug del proyecto corregido:** cabecera `translate …:` indentada no
   reconocida; ahora se reconoce y conserva la indentación.
2. **Bug del proyecto corregido:** sentencia intermedia sin cadena entre el
   comentario y la línea activa; ahora se conserva y se empareja el comentario
   con la línea que sí tiene cadena.
3. **Dato nuevo:** la verificación real pasa de 14 821 a 14 828 unidades y de
   14 a 0 warnings, exactamente lo previsto.
4. **Dato nuevo:** `pip install -e ".[dev]"` y `compileall` terminan con
   código 0; solo `tl_parser.py` cambia en `src/`.

No se recomienda ni se aplica ningún otro cambio.

## Fase 8.3 — translate sobre .rpyc

Solo medición; no se modificó `src/` ni `tests/`. Las pruebas se hicieron sobre
copias en `/tmp/opencode`, fuera del repo; el juego original no cambió (hash
idéntico al de la Fase 8).

### 1. Lectura del SDK (`renpy/translation/generation.py`)

- `translate_command()`: si no es `--strings-only`, recorre
  `for filename in translate_list_files(): write_translates(...)`; después
  llama a `write_strings(...)` y `close_tl_files()`.
- `translate_list_files()`: parte de `renpy.config.translate_files` y de
  `renpy.loader.listdirfiles()`; descarta `dirname is None` (contenido de
  `.rpa`) y rutas que empiezan por `tl/`; solo conserva `.rpy`, `.rpym` y
  `_ren.py` que existan en disco. **Los `.rpyc` no entran en la lista.**
- `write_translates(filename, …)`: calcula la salida
  `game/tl/<idioma>/<fn>` y recorre
  `renpy.game.script.translator.file_translates[filename]`, escribiendo un
  bloque `translate <idioma> <id>:` por cada nodo `Translate`/`TranslateSay`
  del idioma por defecto aún sin traducir. El filtro decide **qué archivos se
  visitan** y, con ello, qué nodos se traducen; no es solo el nombre de salida.
- `Translator.take_translates(nodes)`: llena `file_translates` desde el AST
  cargado (`renpy.game.script`), con el `filename` normalizado a absoluto. El
  cargador de Ren'Py sí carga `.rpyc` cuando no hay `.rpy`, así que los nodos
  existen en memoria; pero si su `filename` no aparece en
  `translate_list_files()`, `write_translates()` nunca los recorre.
- `write_strings(…)`: es independiente de esa lista; usa
  `scanstrings.scan(…)` y `translation_filename(…)`. Por eso un juego
  `.rpyc`-only sí genera `common.rpy` (cadenas del motor), pero no diálogo.

En resumen: la generación de diálogo está guiada por una lista de fuentes
`.rpy`/`.rpym`/`_ren.py`; los `.rpyc` y el contenido de `.rpa` quedan fuera.

### 2. Pruebas sobre copias

Comando base usado en todas:

```
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy \
  ~/sdks/renpy-8.5.3-sdk/renpy.sh <copia> translate spanish
```

| prueba | copia | contenido | bloques diálogo | bloques `strings:` | generado |
|---|---|---|---:|---:|---|
| a | `norika83a` | 23 `.rpyc` + 1 `.rpy` trivial, sin `tl/` | **0** | 1 (316 `old`/`new`) | solo `common.rpy` |
| b | `norika83b` | igual + `tl/english` y `tl/None` | **0** | 1 (316) | solo `common.rpy` |
| c | `sample83` | fixture compilado y `.rpy` borrados (solo `.rpyc`) | **0** | 1 (316) | solo `common.rpy` |
| c+ | `sample83_rpy` | fixture con sus `.rpy` | **13** | 4 | `common`, `options`, `screens`, `script` |

Detalles:

- (a) salida 0; stdout y stderr vacíos; `common.rpy` de 36 618 bytes.
- (b) salida 0; stdout vacío; stderr solo con dos `SyntaxWarning`
  (`invalid escape sequence '\L'`); `common.rpy` byte-idéntico a (a).
- (c) `compile` con el SDK, borrado de los 3 `.rpy` y `translate spanish`:
  salida 0; stdout/stderr vacíos; solo `common.rpy`.
- (c+) control positivo: 13 bloques de diálogo en `script.rpy`, 1 bloque de
  cadenas en cada uno de `options.rpy`, `screens.rpy` y `script.rpy`, más
  `common.rpy` (321 `old`/`new` en total).

El `common.rpy` generado tiene el mismo SHA-256 en las cuatro pruebas:
`280123e81c2e28be220afbb42e77975b6f998d7ff05a7a366579fa8dbabaeaa0`.

### 3. Conclusión

**`translate` no genera diálogo desde `.rpyc`.** El control (c), que solo tiene
`.rpyc`, tampoco lo genera; por tanto es un **límite del SDK**, no de Norika.
El control positivo (c+), con `.rpy`, sí genera 13 bloques de diálogo, lo que
confirma que el comando funciona y que el fixture es traducible. La causa es el
filtro de extensiones de `translate_list_files()`; la presencia de
`tl/english` no cambia el resultado.

### 4. Test de integración con el juego real

```
LINGUAFORGE_TEST_GAME="/home/catp/Escritorio/juegos prueva/NorikasCase-1.1-pc" \
RENPY_SDK=~/sdks/renpy-8.5.3-sdk pytest -q -ra
```

Resultado real:

```
1 failed, 268 passed, 1 skipped in 60.16s
```

- Skip: benchmark (`tests/test_tm_benchmark.py`).
- Fallo: `test_real_game_is_read_only` en
  `assert not (real / "game" / "tl").exists()`, porque Norika ya trae
  `game/tl/english` y `game/tl/None`. La aserción anterior
  (`after == before`) pasó: el extract tardó 2.74 s, produjo 316 unidades
  (solo `common`) y el `inject` fue sobre la copia temporal. El original no se
  modificó.

### Clasificación

1. **Limitación conocida del SDK (no bug del proyecto):**
   `translate_list_files()` solo admite `.rpy`/`.rpym`/`_ren.py` y excluye
   `.rpyc` y el contenido de `.rpa`; un juego solo-`.rpyc` no genera diálogo.
   Reproducir: prueba (c) con el fixture compilado y sin `.rpy`.
2. **Dato nuevo:** un juego solo-`.rpyc` sí genera las cadenas del motor
   (316 `old`/`new` en `common.rpy`), porque `write_strings()` no depende de
   `translate_list_files()`.
3. **Dato nuevo:** `tl/english` no cambia nada; el `common.rpy` es
   byte-idéntico (mismo SHA-256) con y sin `tl/english`.
4. **Dato nuevo:** el control positivo con `.rpy` genera 13 bloques de
   diálogo; el comando del SDK funciona y el fixture es traducible.
5. **Bug del test / limitación conocida, gravedad baja:**
   `test_real_game_is_read_only` asume que el juego real no tiene `game/tl/`;
   falla con juegos que ya lo traen. Reproducir: ejecutar el test con
   `LINGUAFORGE_TEST_GAME` apuntando a Norika; falla en la línea 198 después de
   comprobar que el hash no cambió. No se corrige aquí.
6. **Dato nuevo:** hash del juego
   `f06a770a0932677faf5c5077536d2f9a052698457609a9d3e98f8a18fc2f4ba5`,
   idéntico al de la Fase 8.

No se recomienda ni se aplica ningún cambio de código.

## Fase 8.4 — aviso para juegos compilados, test corregido y README

Cierre del MVP. Solo se tocaron `archives.py` (en `src/`), los tests
autorizados, `README.md` y `docs/`.

### Aviso ampliado

Se verificó el formato real de `origin` en `~/proyectos/prueba_norika/units.json`:
`renpy/common/…` para cadenas del motor y `game/…` para contenido del juego.

- Nuevo `find_compiled_scripts(game_dir)`: lista los `.rpyc` **fuera de `tl/`**.
- `partial_extraction_warnings(units, game_dir)` conserva la firma y emite el
  aviso cuando se cumplen las dos condiciones:
  (a) hay al menos un `.rpa` o al menos un `.rpyc` fuera de `tl/`, y
  (b) ninguna unidad extraída tiene `origin` bajo `game/` (incluye el caso sin
  unidades).
  Nunca falla. No aparece si alguna unidad tiene origen `game/`.
- Texto nuevo del aviso:

  > Solo se extrajeron cadenas de interfaz del motor; el comando `translate`
  > del SDK de Ren'Py solo lee scripts `.rpy` en claro y no procesa `.rpyc`
  > ni el contenido de `.rpa`; el desempaquetado o la descompilación quedan
  > fuera del MVP.

- `extractor.py` no necesitó cambios: ya pasaba `units` y el directorio del
  juego copiado, y el nuevo escaneo de `.rpyc` ocurre dentro del aviso.

### Tests del aviso (texto propio, SDK falso)

Casos nuevos en `tests/test_renpy_extractor.py`:

- solo `.rpyc` fuera de `tl/` + solo `common.rpy` → **aviso**;
- `.rpyc` + `script.rpy` del juego → **sin aviso**;
- `.rpyc` solo bajo `tl/` + solo `common.rpy` → **sin aviso**;
- sin `.rpa` ni `.rpyc` + solo `common.rpy` → **sin aviso**;
- sin unidades + `.rpyc` fuera de `tl/` → **aviso**.

Los casos de `.rpa` de la Fase 7.3 siguen pasando sin cambios. La batería de
`test_renpy_extractor.py` queda en 10 tests.

### Corrección de `test_real_game_is_read_only`

- Aserción sustituida: `assert not (real / "game" / "tl").exists()`.
- Motivo: Norika ya trae `game/tl/english` y `game/tl/None`, así que fallaba
  aunque el juego no se hubiera modificado.
- Nueva comprobación: `tl_before = hash_tree(real / "game" / "tl")` antes del
  extract y `tl_after = hash_tree(...)` después; se exige
  `tl_after == tl_before`. Funciona con `tl/` presente (hash igual) y ausente
  (`{} == {}`).
- Se mantiene sin cambios la comprobación global `assert after == before`.

### README

- Nueva sección **«Alcance de esta versión»** antes de la instalación, con la
  declaración exacta solicitada.
- Subsección **«Juegos probados»** con tabla de conteos y estado:
  - fixture propio (`.rpy` en claro): flujo completo
    `extract → translate → inject → lint` con SDK real;
  - DEEP_VAULT (`.rpa`): extracción parcial, 12 cadenas del motor;
  - Summertime Saga (`.rpa`): el SDK falla al cargar
    (`No module named 'saga'`);
  - Norika's Case (`.rpyc`): extracción parcial, 316 cadenas del motor.
- Párrafo aclaratorio: la validación con texto real cubre parser,
  placeholders y Argos (14 828 unidades, 0 fallos de round-trip, 0 ERROR en
  una muestra de 600); el flujo completo con un juego comercial no se ha
  probado porque ninguno de los tres es compatible.
- Se adaptó el resto del README: el intro habla de `.rpy` en claro, «No es»
  añade el descompilador de `.rpyc` y el alcance de plataforma queda limitado
  a Arch Linux.
- `tests/test_docs.py` comprueba la declaración y la presencia de
  «Juegos probados».

### Verificación

| comprobación | resultado |
|---|---|
| `pip install -e ".[dev]"` | código 0 |
| `compileall -q src tests` | código 0 |
| `pytest` con `LINGUAFORGE_TEST_GAME` y `RENPY_SDK` | **275 passed, 1 skipped** (benchmark) |
| `pytest` sin variables | **274 passed, 2 skipped** (sdk real game + benchmark) |
| `extract` en `~/proyectos/prueba_norika84` | 316 unidades, 3 warnings, 2.841 s, código 0 |
| hash del juego | `f06a770a…` idéntico |
| `git diff --stat -- src` | solo `archives.py` (23 inserciones, 5 borrados) |

Warnings del extract real (3): fuente, aviso parcial nuevo y
`SyntaxWarning` del SDK. Las 316 unidades son `string` y todas tienen origen
`renpy/common/…`.

### Cierre del MVP y deudas abiertas

MVP cerrado: el fixture propio completa `extract → translate → inject → lint`
con el SDK real; los tres juegos reales están medidos y documentados; el aviso
declara con honestidad el límite de los juegos compilados; el parser, el
enmascarado y Argos se validaron con 14 828 unidades reales de `tl/english`.

Deudas abiertas:

- Los juegos `.rpa`/`.rpyc` no están soportados: no se desempaquetan ni se
  descompilan (fuera del MVP).
- Summertime Saga no carga en el SDK (`No module named 'saga'`).
- DEEP_VAULT y Norika's Case solo aportan cadenas del motor en el flujo normal.
- El flujo completo con un juego comercial real no se ha probado porque
  ninguno de los tres es compatible.
- La traducción completa con Argos de las 14 828 unidades de Norika no se
  ejecutó (solo la estimación de ~26 min).
- Memoria máxima no medida (`/usr/bin/time` no está instalado).
- GUI, calidad subjetiva y otros SDK no probados.
- Alcance de plataforma: solo Arch Linux.

### Clasificación

1. **Bug del proyecto corregido:** el aviso no cubría `.rpyc`; Norika quedaba
   en silencio. Ahora emite el aviso.
2. **Bug del test corregido:** la aserción de ausencia de `game/tl/` no valía
   para juegos que ya lo traen; ahora se compara el hash del árbol `tl/`.
3. **Limitación conocida:** los juegos compilados no están soportados; el
   README y el aviso lo declaran.
4. **Dato nuevo:** el extract real de Norika produce 316 unidades y 3 warnings,
   incluido el aviso nuevo.
5. **Dato nuevo:** README y tests de documentación alineados; alcance Arch
   Linux.

No se recomienda ni se aplica ningún otro cambio.

## Fase 9 — Bloom Again

Solo medición; no se modificó `src/` ni `tests/`. El juego original no cambió
(hash idéntico). Proyecto: `~/proyectos/prueba_bloom`.

### Reconocimiento

| dato | valor |
|---|---|
| `linguaforge detect` | `renpy 0.95` |
| `.rpy` / `.rpyc` fuera de `tl/` | 14 / 14 |
| `.rpa` | 0 |
| `.rpym` / `.rpymc` | 1 / 1 (en `tl/None`) |
| `game/tl/` | solo `None` (sin `spanish`) |
| tamaño | 1.6 GB |
| motor del juego | `8.3.4.24120703` |
| SDK usado | `8.5.3.26051504` (posterior) |
| hash previo y posterior | `4ba6c7ad80fca9c34d2305608a5ce75a5c7f6b8b3b38f31fb40e7acf173a36fd` (4 824 archivos, 1 684 768 481 bytes) |

### Extracción

| métrica | valor |
|---|---:|
| código de salida | 0 |
| unidades | **7 025** |
| kind | `dialogue=6 607`, `string=418` |
| origen | `game=6 719`, `renpy=306` |
| warnings | 1 (fuente) |
| tiempo | **2.020 s** |
| workspace | 4.4 MB |

El SDK generó **9 archivos** `.rpy` (aiko, common, hina, kaede, miu, options,
screens, script, senri), 990 735 bytes en total. No apareció el aviso de
extracción parcial porque hay unidades con origen `game/`.

### Estadísticas de placeholders

| métrica | valor |
|---|---:|
| con placeholder | 929/7 025 (**13.2 %**) |
| con adyacentes reales (sobre `source` con `mask`) | 64/7 025 (**0.9 %**), 121 grupos fusionados |
| `{etiqueta}` / `[interpolación]` / `%formato` | 1 700 / 21 / 6 |
| `{{` / `[[` / `%%` / `\n` | 0 / 0 / 2 / 9 |
| longitud min / mediana / p95 / max | 1 / 48 / 135 / 307 |
| unidades con `*` | 43/7 025 (**0.6 %**) |
| con speaker | 5 614/7 025 (**79.9 %**) |
| speakers distintos | **39** |
| fallos `unmask(mask(s)) == s` | **0** |

Top 15 etiquetas: `/i=519`, `i=511`, `w=381`, `size=38`, `/size=35`, `/b=23`,
`b=17`, `#month=12`, `#month_short=12`, `a=10`, `#weekday=7`,
`#weekday_short=7`, `/a=7`, `p=4`, `image=3`.

Top 15 interpolaciones: `text=7`, `renpy.display.tts.last=1`, `identifier=1`,
`tl.filename=1`, `tl.linenumber=1`, `u.version=1`, `index=1`, `count=1`,
`problem=1`, `name=1`, `i=1`, `total=1`, `control=1`, `kind=1`,
`renpy.version_only=1`.

Se omitieron 107 nombres fusionados o con aspecto de diálogo.

| construcción | unidades | intactas |
|---|---:|---:|
| `{=estilo}` | 0 | 0 |
| `[var!q]` | 0 | 0 |
| `[var!t]` | 1 | 1 |
| `[a[0]]` | 0 | 0 |
| `%(x)s` | 0 | 0 |
| `{#comentario}` | 41 | 41 |
| `{vspace=...}` | 0 | 0 |
| `{image=...}` | 3 | 3 |

Round-trip del parser sobre los 9 archivos generados: 990 735 bytes,
7 025 entradas, BOM en 9/9, **0 fallos** de `serialize(parse(t)) == t` y
**0 warnings** de estructura (0.120 s).

### Traducción

a) `translate --chain glossary,tm,manual --offline`: **0 targets**,
10.740 s, RSS máximo 54 296 KB. El checkpoint guarda `units.json` + TM tras
cada lote de 32 unidades (~220 lotes para 7 025).

b) Muestra Argos (copia de `units.json` en `scratch/`, 300 + 300, semilla 42):
553 `dialogue` y 47 `string`. **ERROR=0**, `has_stray_chars=0`, vacías=0,
respaldo por segmentos=**22** (todas con placeholder; 0/300 sin placeholder).
20.50 s, **29.27 unidades/s**; extrapolación lineal a 7 025:
**240.02 s** (~4.0 min). RSS máximo de la muestra: 1 200 796 KB.

c) No se ejecutó la traducción completa con Argos: la estimación es < 2 h,
pero falta la confirmación explícita del usuario.

### Inyección y lint

- `inject --dry-run`: **9 archivos** (aiko, common, hina, kaede, miu, options,
  screens, script, senri).
- Copia temporal `/tmp/opencode/bloom_game_copy` con
  `build_game_copy(mode="scripts")`; `inject` escribió **9 archivos**,
  `game/tl/spanish/` existe (9 archivos) y el hash del original no cambió.
- La inyección tuvo **0 targets**: la muestra Argos no se persistió en el
  `units.json` del proyecto, así que se probó la publicación de archivos, no
  el reemplazo de targets.
- `renpy.sh <copia> lint`: **código 0**. La copia inyectada y una copia base
  sin `tl/spanish` dan **0 errores y 2 296 mensajes de lint idénticos**
  (2 067 de imagen); los avisos vienen
  del modo `scripts` (sin imágenes), no de `tl/spanish`. `tl/spanish` no añade
  errores ni avisos.
- No se abrió la GUI.

### Rendimiento y memoria

| medición | valor |
|---|---:|
| `units.json` | 2 901 719 bytes |
| proyecto completo | 8.2 MB |
| extract | 2.020 s |
| estadísticas | 0.080 s |
| parser de los 9 archivos | 0.120 s |
| glosario/TM/manual | 10.740 s |
| muestra Argos | 20.50 s |
| RSS estadísticas | 35 268 KB |
| RSS glosario/TM (hijo) | 54 296 KB |
| RSS muestra Argos | 1 200 796 KB |

### Hallazgos clasificados

1. **Dato nuevo (positivo):** primer juego real con `.rpy` en claro que extrae
   diálogo: 6 607 `dialogue` + 418 `string`, 7 025 unidades, sin fallos.
2. **Dato nuevo:** 13.2 % con placeholder y 0.9 % con placeholders adyacentes
   reales (64 unidades, 121 grupos fusionados); `mask`/`unmask` restaura todo
   intacto, incluidas `[var!t]`, `{#…}` y `{image=…}`.
3. **Dato nuevo:** el parser real no falla en los 9 archivos generados
   (0 warnings, BOM conservado).
4. **Limitación conocida (métrica de scratch):** contar adyacentes con
   `token_spans` del enmascarado subestima; la cifra correcta es 64 unidades
   y 121 grupos. No se toca `src/`.
5. **Limitación conocida (modo `scripts`):** `lint` da 2 296 mensajes
   idénticos (2 067 de imagen) con y sin `tl/spanish` porque la copia no
   incluye imágenes; no es un fallo de la inyección.
6. **Dato nuevo:** glosario/TM/manual resolvieron 0 unidades en este juego.
7. **Dato nuevo:** Argos no produjo errores ni residuos; 22 respaldos, todos
   en unidades con placeholder; 29.27 unidades/s y estimación de ~4 min.
8. **Limitación de la prueba:** al no persistir la muestra, la inyección se
   probó con 0 targets; el reemplazo real de targets queda pendiente de una
   traducción completa autorizada.
9. **Dato nuevo:** el hash del original sigue idéntico; solo se modificaron
   `docs/DECISIONS.md` y `docs/PROGRESS.md`.

No se recomienda ni se aplica ningún cambio de código.

## Fase 9.1 — traducción completa e inyección real

Solo medición; no se modificó `src/` ni `tests/`. El juego original no cambió
(hash idéntico). Proyecto principal: `~/proyectos/prueba_bloom`, que partía de
7 025 unidades `pending` y 0 targets (verificado antes de empezar). La prueba
de reanudación usó una copia en `/tmp/opencode/bloom_resume_project` con el
`units.json` pending de la Fase 9; el proyecto principal se reservó para
integridad, revisión e inyección.

### Traducción completa

Comando:

```
SDL_VIDEODRIVER=dummy RENPY_SDK=~/sdks/renpy-8.5.3-sdk \
  linguaforge translate --project ~/proyectos/prueba_bloom \
  --chain glossary,tm,argos,manual --offline
```

| métrica | valor |
|---|---:|
| unidades | 7 025 |
| status | **mt=7 025** |
| targets | 7 025 |
| respaldo por segmentos | **67** |
| errores | **0** |
| `has_stray_chars` | **0** |
| tiempo | **233.383 s** |
| unidades/s | **30.10** |
| RSS máximo | **1 302 636 KB** |

### Idempotencia

- Segunda pasada de la misma cadena sin `--force`: **0.082 s**, RSS 42 424 KB,
  `units.json` con el mismo SHA-256.
- Con un contador en `ArgosProvider.translate_batch`: **0 lotes, 0 unidades**,
  0.028 s.
- Tras la revisión, otra pasada `glossary,tm,manual`: 0.075 s; las 20 unidades
  revisadas siguen intactas y el hash de `units.json` no cambia.

### Reanudación

- Copia con 7 025 unidades `pending`; `translate --force` interrumpido con
  SIGINT a los **4.7 s**: el checkpoint dejó **64 mt y 6 961 pending**, con
  7 025 ids únicos.
- Relanzado sin `--force`: **221.5 s**, final **7 025 mt**, `ids_lost=0`,
  `ids_extra=0` y **0** targets previos modificados (los 64 conservados).
- El checkpoint se guarda tras cada lote de 32 unidades; la interrupción cayó
  tras dos lotes completos.

### Integridad de los targets

| comprobación | resultado |
|---|---:|
| multiconjunto de placeholders target/source | **0 fallos** |
| targets vacíos | **0** |
| `*` de más en target | **0** (source 85, target 85) |
| ratio longitud target/source: min / mediana / p95 / max | 0.231 / 1.000 / 1.311 / 7.250 |
| `target == source` | **495** |
| — solo placeholders | 281 |
| — nombre propio | 25 |
| — otros | 189 |
| unidades con adyacentes en el source | 64 |

### Revisión round-trip

- `review export --format csv`: 1 031 007 bytes.
- `review export --format po`: 1 158 421 bytes.
- Reimport CSV sin cambios: **0 actualizadas, 7 025 sin cambios, 0 desconocidas**.
- Reimport PO sin cambios: **0 actualizadas, 7 025 sin cambios, 0 desconocidas**.
- 20 filas modificadas mecánicamente en `scratch/` (sufijo ` [R]`): import →
  **20 actualizadas, 7 005 sin cambios, 0 desconocidas**.
- Unidades: **20 reviewed, 7 005 mt**.
- TM: **20 entradas `human`** (todas con el marcador) y **6 550 `machine`**
  (total 6 570). La TM conserva las filas `machine` de las mismas fuentes
  porque el índice único incluye `quality`; la búsqueda prioriza `human`. El
  número de `machine` es 6 550, no 7 005, por la deduplicación de fuentes.
- Nueva pasada `translate --chain glossary,tm,manual --offline`: 0.075 s; las
  20 revisadas siguen `reviewed` y con el marcador; `units.json` con el mismo
  SHA-256.

### Inyección real sobre copia

- `inject --dry-run`: **9 archivos**.
- Copia `/tmp/opencode/bloom_game_copy_real` con
  `build_game_copy(mode="scripts")`; `inject` escribió **9 archivos** y
  `game/tl/spanish/` quedó con **9 `.rpy`**.
- Re-parseo de los 9 archivos: **7 025 esperadas, 7 025 entradas**, 0 fallos de
  decodificación, **0 missing, 0 mismatch**; los 20 marcadores `reviewed`
  aparecen.
- Round-trip byte a byte: **0 fallos** de identidad y **0 fallos** al
  re-serializar los targets.
- Hash del original: `4ba6c7ad…36fd`, idéntico.
- `renpy.sh <copia> lint`: **código 0** en las copias inyectada, base y con
  idioma por defecto. Las tres dan **2 296 mensajes de lint** (2 067 de
  imagen), **0** con prefijo `error:`/`warning:` y **0** menciones a
  `tl/spanish`; son idénticos, así que la inyección no añade avisos.
- Con `--set-default-language` en una segunda copia: **10 `.rpy`**,
  `zz_linguaforge_lang.rpy` existe con
  `define config.default_language = "spanish"`, y `lint` da código 0 con los
  mismos conteos.

**Corrección de la Fase 9:** el «74 avisos» anterior era el número de líneas
que contenían la palabra «warning» (coincidía con un nombre de imagen), no el
total de mensajes de lint. El total real es 2 296 (2 067 de imagen); la
comparación inyectada vs. base sigue siendo idéntica.

### Prueba de arranque (descrita, no ejecutada)

Comando exacto para la copia con idioma por defecto:

```
~/sdks/renpy-8.5.3-sdk/renpy.sh /tmp/opencode/bloom_game_copy_default
```

Esperado: el juego arranca en español porque `zz_linguaforge_lang.rpy` define
`config.default_language = "spanish"`. La copia es `scripts` (sin imágenes ni
audio), así que para una prueba visual real habría que usar una copia `full`
e inyectar allí. No se abrió la GUI.

### Rendimiento y memoria

| medición | valor |
|---|---:|
| `units.json` final | 3 278 808 bytes |
| `tm.sqlite` final | 2 412 544 bytes |
| proyecto completo | 12 MB |
| traducción completa | 233.383 s |
| RSS traducción completa | 1 302 636 KB |
| segunda pasada | 0.082 s / 42 424 KB |
| reanudación | 221.5 s |

### Hallazgos clasificados

1. **Dato nuevo (positivo):** la traducción completa con Argos terminó:
   7 025/7 025 `mt`, 0 errores, 0 residuos, 67 respaldos, 233.4 s y
   30.10 unidades/s.
2. **Dato nuevo:** la idempotencia es real: 0 llamadas a Argos, 0.082 s y
   `units.json` sin cambios.
3. **Dato nuevo:** la reanudación desde checkpoint funciona: 64 unidades
   conservadas, 6 961 retomadas, 0 pérdidas y 0 duplicados.
4. **Dato nuevo:** integridad de targets perfecta: 0 fallos de placeholders,
   0 vacíos, 0 `*` de más; 495 `target == source`, de los cuales 281 son solo
   placeholders y 25 nombres propios.
5. **Dato nuevo:** revisión CSV/PO sin cambios y 20 filas revisadas; la TM
   guarda 20 `human` y 6 550 `machine`; las revisadas no se sobrescriben.
6. **Dato nuevo:** inyección real: 0 discrepancias, 0 fallos de round-trip y
   `lint` sin errores; `--set-default-language` genera el archivo de idioma y
   es aceptado.
7. **Corrección de medición:** el «74» de la Fase 9 era parcial; el total de
   mensajes de lint es 2 296 (2 067 de imagen). No es un bug del proyecto.
8. **Limitación conocida:** la copia `scripts` no incluye imágenes/audio, por
   eso `lint` emite 2 067 mensajes de imagen; una copia `full` sería necesaria
   para una prueba visual.
9. **Dato nuevo:** la TM mantiene filas `machine` y `human` para la misma
   fuente porque el índice único incluye `quality`; la búsqueda prioriza
   `human`. No es un fallo.
10. **Limitación de la prueba:** no se ejecutó el arranque/GUI ni una prueba
    visual con la copia `full`.

No encontré bugs del proyecto. No se recomienda ni se aplica ningún cambio de
código.

## Fase 10.0 — lanzador gráfico e instalador de modelos

Solo se crearon archivos nuevos bajo `scripts/`, `tests/test_scripts.py`,
`docs/CREDITS_MODELS.md` y `scratch/`; no se modificó `src/`. La fase empezó
detenida porque faltaba `shellcheck`; se instaló `shellcheck 0.11.0` y se
reanudó. `zenity 4.2.2`, `python3 3.14.10` y `jq 1.8.2` estaban disponibles.
`doctor` no lista `opus_mt`, así que la GUI muestra OPUS-MT como no disponible
hasta la Fase 10.1.

### Instalador de modelos (`scripts/install_models.sh`)

- Opciones: `--model base|big|all`, `--dir`, `--yes`, `--dry-run`.
- Modelos: `Helsinki-NLP/opus-mt-en-es` y
  `Helsinki-NLP/opus-mt-tc-big-en-es`; licencia **CC-BY-4.0**, atribución en
  `docs/CREDITS_MODELS.md`.
- Antes de descargar muestra repositorio, licencia, destino, espacio libre
  (`df`) y tamaño estimado (API de Hugging Face; `desconocido` si no hay red).
- `--dry-run` no descarga ni escribe nada: imprime el plan, usa `/dev/null`
  como log y no crea el directorio destino.
- Instalación real (no ejecutada en esta fase): venv temporal creado con
  `mktemp -d`, `trap EXIT` con borrado seguro solo bajo `$TMPDIR`/`/tmp`,
  PyTorch desde el índice CPU si está disponible, y
  `ctranslate2 transformers sentencepiece`. Convierte con
  `ct2-transformers-converter --quantization int8 --copy_files source.spm
  target.spm` y guarda solo el modelo convertido más `model_info.json`.
- Prueba de humo con `"Hello, how are you?"`; si falla, el modelo se marca
  como no instalado. Idempotencia mediante `model_info.json` con
  `"smoke_test": "ok"` y `model.bin`; no se vuelve a descargar.
- La model card del modelo big se consultó (solo metadatos) el 2026-11-25:
  declara `source language(s): eng` y `target language(s): spa`, sin token de
  idioma destino. El instalador, si no puede determinarlo, prueba sin token y
  con `>>es<<`.
- Salida `PROGRESS <0-100> <mensaje>` en stdout; log completo a archivo.
  Errores claros para red, espacio, conversión y prueba de humo.

### Lanzador gráfico (`scripts/linguaforge_gui.sh`)

- Pantallas zenity: bienvenida/chequeos, carpeta del juego, carpeta del SDK
  (recordada en `~/.config/linguaforge/launcher.conf`), idioma, motor,
  resumen/confirmación y progreso.
- Tabla de idiomas en `scripts/lib/langs.sh`: solo **en→es** → `spanish`.
- Motor: radiolist con Argos disponible y OPUS-MT base/big marcados como
  «no disponible (requiere Fase 10.1)». Zenity no permite filas deshabilitadas;
  se muestran con el motivo y, si se seleccionan, la GUI muestra el error y
  vuelve a preguntar.
- El juego original nunca se modifica: se crea una copia jugable (`cp -a`),
  se muestra su tamaño con `du` y se confirma antes de copiar. El proyecto se
  crea contra la copia.
- Etapas 1–5 (detectar/iniciar, extraer, traducir, inyectar, verificar) con
  `zenity --progress` en el centro. En traducción se lee `units.json` cada
  segundo con `python3 -I`, se muestra «Traducidas X de Y · quedan ~mm:ss» y
  una ETA de media móvil de 5 muestras.
- Cancelar mata el grupo de procesos (`setsid` + `kill -TERM -- -PID`), avisa
  de que el progreso se guardó y se puede reanudar. La reanudación detecta
  `units.json` existente, omite copia/init/extract y no retraduce.
- Errores: tabla 0–6 (`0` éxito, `1` general, `2` uso, `3` SDK, `4` motor,
  `5` proveedor, `6` placeholders/inyección), últimas 15 líneas del log
  saneadas (sin tracebacks ni secretos) y ruta del log en `<proyecto>/logs/`.
- Resultado: crea `jugar_es.sh` en la copia, que hace
  `export RENPY_LANGUAGE=spanish` y ejecuta el `.sh` ejecutable detectado, sin
  editar el lanzador original. Se usa `RENPY_LANGUAGE` porque en Ren'Py 8.5.3
  `_set_preferences` del `persistent` impide que `config.default_language` se
  aplique. Pregunta «¿Abrir el juego ahora?» y no abre nada sin confirmación.
- Modo `--headless` con `LF_GAME`, `LF_SDK`, `LF_ENGINE`, `LF_TARGET`
  (opcionales `LF_PROJECT`, `LF_COPY`, `LF_CLI`).
- `set -Eeuo pipefail`, comillas, sin `eval`, sin `sudo`, validación de rutas
  antes de copiar/borrar y `trap` de limpieza.

### Pruebas

- `bash -n` y `shellcheck -x` limpios en los tres scripts.
- `tests/test_scripts.py`: 11 tests (sintaxis, shellcheck, `install_models.sh
  --dry-run` sin red, flujo headless con SDK falso, cancelación/reanudación,
  zenity falso y flujo con SDK real marcado `@pytest.mark.sdk`).
- Flujo headless con el fixture: 334 unidades, todas `mt`, `jugar_es.sh` con
  `RENPY_LANGUAGE=spanish`; cancelación a 64 traducidas y reanudación sin
  sobrescribir esas 64; hash del juego original intacto.
- `pytest -q -ra`: **285 passed, 2 skipped** (sdk del juego real sin
  `LINGUAFORGE_TEST_GAME` y benchmark).
- `install_models.sh --dry-run --model all`: código 0, plan con ambos
  repositorios, CC-BY-4.0, espacio libre y tamaño `desconocido` sin red; no
  crea directorio ni log.

### Clasificación

1. **Decisión de diseño:** zenity para la GUI; shellcheck como puerta de
   calidad; venv temporal para instalar modelos; wrapper `jugar_es.sh` con
   `RENPY_LANGUAGE` para evitar el bloqueo de `_set_preferences`.
2. **Dato nuevo:** `doctor` no lista `opus_mt`; OPUS-MT queda no disponible
   hasta 10.1, pero el instalador de modelos funciona.
3. **Dato nuevo:** la model card del big no pide token de idioma destino.
4. **Limitación de la prueba:** GUI real, descarga real de modelos y modelo
   tc-big no ejecutados; se marcan como no probados.
5. **Bug corregido durante la fase:** `lf_lang_tags` omitía el campo de idioma
   Ren'Py; el label de la lista quedaba vacío. Se corrigió antes de los tests.

No se recomienda ni se aplica ningún otro cambio de código.

## Fase 10.0b — UX de selección de carpetas

- **Comprobación de zenity:** `zenity --file-selection --directory --title='PRUEBA'`
  se abrió con `DISPLAY=:0`; el `timeout 3` la cerró con código 124, así que no
  se pudo verificar visualmente si el título aparece. `zenity
  --help-file-selection` no lista `--title` en su sección (es una opción
  general); por eso la GUI no depende del título.
- **Instrucciones siempre visibles:** antes de cada selector se muestra un
  `zenity --info` con texto grande y concreto y se imprime la misma
  instrucción en la terminal. Paso 1: bienvenida/chequeo. Paso 2: carpeta del
  juego (la que contiene `game/`). Paso 3: carpeta del SDK (la que contiene
  `renpy.sh`).
- **Carpeta inicial:** última ruta válida recordada, o `$HOME/proyectos` si
  existe, o `$HOME`. El selector usa `--filename` con esa ruta.
- **Alternativa manual:** en cada paso se ofrece «Escribir la ruta a mano»
  (`zenity --entry`) además de abrir el selector.
- **Confirmación:** tras elegir se muestra la ruta y lo detectado
  (`Motor: renpy ✔` o `SDK: renpy.sh ✔`). Zenity 4.2.2 no soporta
  `--ok-label`/`--cancel-label`; se usa una lista de dos filas con las
  etiquetas «Continuar» y «Elegir otra» como aproximación más cercana.
- **Autocorrección:** si la ruta está dentro de `game/` (por ejemplo
  `.../game/tl/None`), se propone la carpeta que contiene `game/` y se pide
  confirmación; nunca se aplica sin preguntar.
- **Errores no fatales:** una ruta inválida muestra el motivo y vuelve al paso,
  con un máximo de 3 intentos. Si `launcher.conf` recuerda un SDK sin
  `renpy.sh`, se descarta, se avisa y se vuelve a preguntar. El conf guarda
  `GAME=` y `SDK=`.
- **Test con zenity falso:** elegir `.../game/tl/None` propone la carpeta
  contenedora; elegir la misma carpeta para juego y SDK muestra el error y
  reintenta; `SDK=/home/catp/proyectos/bloom_jugable` se descarta; el hash del
  juego original queda intacto y no se crea copia.
- `pytest -q -ra`: **285 passed, 2 skipped**; `shellcheck` 0;
  `git diff --stat -- src` vacío.

## Fase 10.0c — Corrección del motor en zenity

Evidencia real de la GUI (capturas del usuario): con `argos` seleccionado en el
radiolist, zenity 4.2.2 devolvió `TRUE` y la GUI mostró
«Motor no disponible: TRUE».

- Causa: en un `--radiolist`, `--print-column=1` imprime la columna de
  selección (radio), no la primera columna de texto.
- Corrección: el radiolist usa **`--print-column=2`** (columna «Motor»). Si el
  valor recibido es `TRUE`, `FALSE` o vacío, se muestra un error específico y
  se reintenta; ya no se confunde con un motor OPUS-MT.
- El test con zenity falso comprueba que la línea del `--radiolist` usa
  `--print-column=2`.
- `pytest -q -ra`: **285 passed, 2 skipped**; `shellcheck` 0.

## Fase 10.1 — Proveedor OPUS-MT

- Entorno: modelo base `opus-mt-en-es` **instalado** (79 MB, int8),
  `ctranslate2 4.9.1`, `sentencepiece 0.2.3`; `doctor` lista
  `opus_mt(api 1)`. El modelo big **no** está instalado.
- Nuevo `src/linguaforge/providers/opus_mt_provider.py`:
  `id="opus_mt"`, `requires_network=False`, `requires_gpu=False`,
  `supports_glossary=False`; imports perezosos de CTranslate2/SentencePiece.
- Config `[providers.opus_mt]`: `variant` (`base`|`big`), `model_dir`
  (por defecto el directorio de `install_models.sh`, resolviendo el subdirectorio
  del modelo), `beam_size` (4), `compute_type` (`int8`), `max_batch_size`
  (**32**, medido con lotes 8/16/32/64; 32/64 fueron los mejores),
  `intra_threads` (0 = automático). Cada clave valida con su ruta
  `providers.opus_mt.<clave>` en el error.
- `is_available()` comprueba extra, directorio, `model.bin`,
  `shared_vocabulary.json|txt` y `source.spm`/`target.spm`; el motivo incluye
  `scripts/install_models.sh --model <variant>`. No usa red.
- Formato verificado con el modelo real y la documentación oficial de
  CTranslate2 OPUS-MT: se tokeniza con `source.spm`, **se añade `</s>`**
  al final de la entrada (sin él la salida degenera), se decodifica con
  `target.spm` y se elimina un `</s>` final de la hipótesis si aparece.
  Si `model_info.json` trae `target_token` no vacío, se antepone a los tokens
  de entrada; `null`/vacío/ausente no añaden token.
- Resultados por unidad: `status=MT`, `confidence=0.5` (igual que Argos),
  `final=True`; un error del lote o del modelo se devuelve por unidad sin
  excepción. El proveedor no toca los tokens `XPH…`; la cadena valida y usa
  el respaldo por segmentos.
- Registro: `pipeline.py` solo añade el import y la entrada `"opus_mt"` (2
  líneas). `pyproject.toml`: extra `[opus]` (`ctranslate2`, `sentencepiece`),
  entry point `linguaforge.providers` y marker `opus`.
- `scripts/install_models.sh`: el smoke test ahora añade `</s>`, usa
  `source.spm`/`target.spm`, falla si la salida está vacía o es idéntica a la
  entrada, y escribe `target_token` como `null` o el token. Verificado con el
  script embebido real: `SMOKE_OK Hola, ¿cómo estás?`.
- `scripts/linguaforge_gui.sh`: la fila OPUS-MT muestra «disponible» cuando
  `doctor` lista `opus_mt` y el modelo está instalado; «no instalado (se puede
  instalar)» si el proveedor está registrado pero falta el modelo, con oferta
  de ejecutar `install_models.sh`; solo muestra «no disponible (requiere Fase
  10.1)» si el proveedor no está registrado.
- Tests: 17 en `tests/test_opus_mt_provider.py` (disponibilidad, config,
  token, errores por unidad, cadena con placeholders y respaldo por segmentos,
  y real). El test real de 20 frases tardó **0.0686 s** en total
  (**0.0034 s/frase**) tras un warm-up. Test de GUI con zenity falso para fila
  disponible, selección de `opus_base` y oferta de instalación de `opus_big`;
  E2E headless con `opus_base` sobre el fixture.
- `pytest -q -ra`: **305 passed, 2 skipped**. Los tests `opus` se ejecutaron
  (modelo base instalado); no hubo skips `opus`. Solo se omiten el SDK real
  sin `LINGUAFORGE_TEST_GAME` y el benchmark.
- `pip install -e ".[dev,opus]"` y `compileall` con código 0; `shellcheck` 0.
- No se tocaron `engines/`, `plugins/` ni `providers/base.py`.

No se recomienda ni se aplica ningún otro cambio de código.

## Fase 10.2 — Soporte para .rpa

### Extractor RPA (`plugins/renpy/rpa_extractor.py`)

- Usa solo biblioteca estándar: `pickle`, `zlib` y `struct`.
- Cabecera válida: `RPA-3.0` o `RPA-2.0`. En RPA-3.0 lee el offset del índice
  y la clave; el índice viene comprimido con zlib y es un pickle. Los
  offsets/longitudes del índice están XOR con la clave de la cabecera (la
  clave se interpreta como entero hexadecimal, igual que el SDK; no como
  little-endian de bytes). RPA-2.0 no usa XOR.
- El índice se carga con un `pickle.Unpickler` restringido que prohíbe
  `find_class`; no se ejecuta código del archivo. Soporta trozos de 2 o 3
  campos (con prefijo `start`) y rechaza rutas absolutas, `..` y nombres
  vacíos antes de escribir.
- Comprobación real de solo lectura sobre DEEP_VAULT: RPA-3.0, clave
  `0x42424242`, **7 516 entradas** y 960 228 442 bytes. El flujo completo
  sobre ese juego real no se ejecutó; sí el fixture sintético.

### Extractor de Ren'Py

- Si `game/` tiene al menos un `.rpa` y **menos de 2** archivos `.rpy`/`.rpyc`
  sueltos fuera de `tl/` (el caso DEEP_VAULT), se usa la rama RPA:
  - crea `workspace/game_unpacked/game/`;
  - extrae `.rpy`, `.rpyc`, `.rpym` y `.rpymc` del/los `.rpa`;
  - elimina un `game_unpacked/game/tl/spanish/` que pudiera venir del `.rpa`;
  - ejecuta el SDK sobre `workspace/game_unpacked/`;
  - copia el `tl/spanish/` generado a `workspace/tl_generated/spanish/`;
  - limpia `game_unpacked/` en un `finally` (solo si su padre es el
    workspace).
- Se añade el aviso `Se extrajo archive.rpa para la extracción (N archivos
  .rpy/.rpyc).`; no se pega texto del juego. El resto de la extracción
  (unidades, warnings, versión del motor) es común.
- La rama normal conserva `build_game_copy` y el comportamiento anterior.

### Inyector y prioridad de `game/tl/`

- El inyector escribe la carpeta física `game/tl/<idioma>/` junto al `.rpa`;
  **nunca** modifica el `.rpa`. Se añadió el comentario de seguridad en
  `_publish`.
- El cargador de Ren'Py consulta primero los archivos físicos
  (`load_from_filesystem`) para `renpy.loader.load`; el test con el SDK real
  devuelve `PHYSICAL_MARKER`. Sin embargo, **esto no significa que el `tl/`
  físico sustituya al del `.rpa`**: el cargador de traducciones también carga
  los `tl/` empaquetados y los `old` duplicados abortan con `already exists`.
  Por eso la Fase 10.5 usa un idioma aislado (`spanish_lf`) cuando detecta
  `tl/<idioma>/` dentro de un `.rpa`.

### Fixture y flujo completo

- `tests/fixtures/renpy_rpa_game/game/archive.rpa`: RPA-3.0 de 6 828 bytes,
  7 entradas, clave `0xDEADBEEF`, con los `.rpy`/`.rpyc` del juego de prueba y
  un `tl/spanish/priority.rpy` marcador. SHA-256:
  `759931c872e233372d831b165d9335983c7f19fb6bd1dbcbbfecb2f4351a2177`.
- Flujo CLI sobre una copia: `extract` → **334 unidades** (13 diálogo + 321
  cadena; 18 con origen `game/`), aviso de extracción del `.rpa`, espacio
  `game_unpacked` limpio; `translate --chain opus_mt,manual --offline` →
  **334/334 `mt`**, todas con `provider="opus_mt"`; `inject` → **4 archivos**
  en `game/tl/spanish/` (common, options, screens, script). El SHA-256 del
  `.rpa` no cambia (copia y fixture original).
- Tests: 7 en `tests/test_rpa_extractor.py` (cabecera/índice, extracción,
  path traversal, RPA-2.0, cabecera inválida, flujo CLI con OPUS-MT y
  prioridad física). `pytest -q -ra`: **312 passed, 2 skipped** (SDK real sin
  `LINGUAFORGE_TEST_GAME` y benchmark). `compileall` código 0.
- No se modificaron `providers/` ni `core/translation_memory.py`.

### No probado

- Flujo completo sobre DEEP_VAULT real (solo se leyó su índice).
- Modelo OPUS-MT big.
- GUI real completa.

## Fase 10.3 — Deduplicación de strings en el inyector

### Reproducción

- Fixture propio con `old "Duplicate interface line."` en `a.rpy` y `b.rpy`
  (dos archivos de traducción). El inyector anterior escribía el mismo par en
  ambos archivos.
- `renpy.sh lint` mostraba:

  ```
  Exception: A translation for "Duplicate interface line." already exists at
  game/tl/spanish/a.rpy:4.
  ```

  El código de `lint` puede ser 0, pero el motor rechaza la traducción
  duplicada; el juego no puede cargar correctamente.

### Restricción de Ren'Py y solución

- Ren'Py mantiene un mapa global de `old` de strings: el mismo `old` no puede
  aparecer en dos archivos `tl/<idioma>/` distintos.
- El inyector ahora separa las unidades por `kind`:
  - `dialogue`: se aplican en sus archivos como antes.
  - `string`: no se escriben en sus archivos de origen. `_strip_strings_blocks`
    elimina todos los bloques `translate <idioma> strings:` de cada archivo
    generado, conservando los bloques de diálogo.
- Se crea un único `zz_linguaforge_strings.rpy` con un solo bloque
  `translate spanish strings:` y los pares `old`/`new` únicos. Si hay
  duplicados se elige la traducción de mayor `confidence` (empate: la primera).
- El archivo consolidado se escribe en UTF-8 **sin BOM**; el `old` conserva el
  contenido crudo del `old` generado y el `new` se escapa con comillas,
  barras y saltos de línea.
- El `inject` reporta ahora los archivos de diálogo (vacíos si solo tenían
  strings) más `zz_linguaforge_strings.rpy`; el flujo RPA inyecta 5 archivos en
  lugar de 4.

### Tests

- Unitario: 3 strings (dos iguales y uno diferente) → un solo bloque con **2
  pares únicos**; `Igual B` (mayor confianza) gana sobre `Igual A`; los
  archivos de diálogo no contienen `translate spanish strings:`; el archivo
  consolidado no tiene BOM.
- Integración con SDK real: se inyecta el fixture con `a.rpy`/`b.rpy`
  duplicados y se ejecuta `renpy.sh lint`; ya no aparece
  `already exists`. `lint` termina con código 0 y el resumen del juego.
- `pytest -q -ra`: **314 passed, 2 skipped**. Los tests de OPUS-MT siguen en
  verde. Skips: SDK real sin `LINGUAFORGE_TEST_GAME` y benchmark.
- No se tocaron `providers/` ni `core/translation_memory.py`.

### Log antes/después

Antes (inyector anterior):

```
written ['a.rpy', 'b.rpy']
Exception: A translation for "Duplicate interface line." already exists at
game/tl/spanish/a.rpy:4.
```

Después (inyector corregido):

```
written ['a.rpy', 'b.rpy', 'zz_linguaforge_strings.rpy']
a.rpy: 0 bytes; b.rpy: 0 bytes
zz_linguaforge_strings.rpy:
  translate spanish strings:
      old "Duplicate interface line."
      new "Línea duplicada."
lint_exit 0 · already_exists_count 0
The game contains 13 dialogue blocks, 1 menus, 2 images, and 1 screens.
```

## Fase 10.4 — Erradicación de duplicados de strings

### Causa

La limpieza de la Fase 10.3 usaba una expresión regular por líneas. En juegos
reales como DEEP_VAULT, un archivo de diálogo generado (por ejemplo
`g_script/.../jeny_quest_0_1_19.rpy`) puede mezclar bloques
`translate spanish <label>:` con un bloque `translate spanish strings:`. Si la
cabecera no coincidía exactamente con el patrón, el bloque quedaba en el
archivo de diálogo y, al existir también en `zz_linguaforge_strings.rpy`,
Ren'Py abortaba con `A translation for ... already exists`.

### Limpieza profunda

- `_strip_strings_blocks()` ya no recorre líneas con una regex propia: usa las
  mismas cabeceras y límites de bloque que `tl_parser.parse` (`_HEADER_RE`,
  `_line_starts`, `_line_content`). Reconstruye el archivo conservando el
  preámbulo y **solo** los bloques cuyo label no es `strings`.
- Cualquier bloque `translate <idioma> strings:` se elimina completo, con sus
  comentarios, `old` y `new`; los archivos de diálogo quedan únicamente con
  bloques `translate spanish <label>:`.
- Todos los pares `old`/`new` únicos siguen yendo a
  `zz_linguaforge_strings.rpy`.

### Validación estricta

Antes de publicar, `_validate_dialogue_outputs()` recorre todos los `.rpy`
generados (excepto el consolidado `zz_linguaforge_strings.rpy`) y busca:

- una cabecera `translate ... strings:`;
- una instrucción `old`.

Si encuentra cualquiera, lanza `InjectionError` con el archivo relativo y
**no escribe nada** en el juego; nunca se publica un parche roto.

### Pruebas

- 10 tests en `tests/test_renpy_injector.py`:
  - unitario de archivo mixto diálogo + `strings:` → diálogo intacto y string
    movido al consolidado;
  - archivo anidado `g_script/quests/jeny_quest_0_1_19.rpy` → `grep` sin
    `strings:` ni `old "Back"`, bloque de diálogo conservado;
  - validación interna con una cabecera malformada (`strings :`) → error y
    juego intacto;
  - integración con SDK real: `lint` sin `already exists`.
- Flujo RPA `extract → translate → inject` sigue pasando (5 archivos, incluido
  el consolidado).
- `pytest -q -ra`: **316 passed, 2 skipped**; OPUS-MT en verde.
- No se tocaron `providers/` ni `core/translation_memory.py`.

### Demostración

Fixture con `jeny_quest_0_1_19.rpy` (texto propio "Back", no texto del juego):

```
$ grep -nE 'strings:|old "Back"' \
    game/tl/spanish/g_script/quests/jeny_quest_0_1_19.rpy
NOT_FOUND

$ grep -n 'translate spanish' .../jeny_quest_0_1_19.rpy
1:translate spanish jeny_quest_0_1_19:

# zz_linguaforge_strings.rpy
translate spanish strings:
    old "Back"
    new "Atrás"
```

No se usó texto del juego real; el fixture simula la estructura de
DEEP_VAULT. El flujo completo sobre el DEEP_VAULT real no se ejecutó.

## Fase 10.5 — Soporte ru→es y colisiones con el .rpa

### Modelo ru→es

- `OpusMtProvider` elige la variante por par de idiomas cuando
  `providers.opus_mt.variant` es `auto` o no existe:
  `en→es` → `base`, `ru→es` → `ru`.
- `supports()` y `translate_batch()` comparan el par contra el modelo elegido;
  ya no está fijado a `en→es`.
- `scripts/install_models.sh --model ru` instala
  `Helsinki-NLP/opus-mt-ru-es`, con prueba de humo en ruso.
- `--model all` incluye `base`, `big` y `ru`.

### Colisión real con traducciones dentro de archive.rpa

La prueba con DEEP_VAULT reveló que el juego **ya incluye** una traducción
parcial al español dentro de `game/archive.rpa` (`tl/spanish/common.rpy` y
otras 200 archivos). Se comprobó con un `.rpa` mínimo que Ren'Py carga esas
entradas **además** de un archivo físico con el mismo nombre: el archivo
físico no las sustituye. Por eso un `zz_linguaforge_strings.rpy` con los
mismos `old` provocaba 1767 errores `already exists`. Además, muchos `new`
del `.rpa` están vacíos, así que Ren'Py muestra el texto original ruso.

Solución en el inyector:

- Si algún `game/*.rpa` contiene `tl/<idioma>/`, se publica un idioma aislado
  `tl/<idioma>_lf/` y se reescriben las cabeceras
  `translate <idioma> ...` a `translate <idioma>_lf ...`.
- Se escribe `game/zz_linguaforge_language.rpy` con
  `init -1700 python: os.environ["RENPY_LANGUAGE"] = "<idioma>_lf"` y
  `define config.language`. La prioridad `-1700` corre antes de
  `_init_language` (`-1600`), por lo que gana incluso si el lanzador define
  `RENPY_LANGUAGE=spanish`.
- Al no compartir idioma con el `.rpa`, no hay colisiones de strings: el
  consolidado incluye **todos** los pares únicos (1727 en DEEP_VAULT) y los
  `new` vacíos del `.rpa` dejan de usarse.
- Si un `.rpa` no se puede leer, el inyector lanza `InjectionError` en vez de
  publicar un parche potencialmente roto.
- Los archivos de diálogo siguen sin contener `strings:` ni `old`; la
  validación estricta de la Fase 10.4 se mantiene.

### Resultado real

- `extract`: 27 745 unidades (26 017 diálogo, 1728 strings), `.rpa` de 2945
  archivos `.rpy/.rpyc`.
- `translate --chain opus_mt,manual`: 27 745 con target; 27 739 MT y 6 avisos
  por placeholders alterados (se inyectan como pendientes, sin romper nada).
- `inject`: 567 archivos (566 en `tl/spanish_lf/` más el forzador de idioma),
  `zz_linguaforge_strings.rpy` con 1727 pares.
- `renpy.sh lint`: código 0, **0** `already exists`.
- Arranque real en la sesión gráfica: el juego carga el guion, inicializa la
  traducción y abre el menú; los botones de interfaz aparecen en español
  (`Atrás`, `Pases`, `Guardar`, `Opciones`) y no se genera `traceback.txt`.
- El original conserva su hash
  `e6d6a14842b8daf671bc9ad1f3afd2c4ca0a0c50463c58a070cc56d06909c3a5`.

## Fase 10.6 — Flag game-path en inject

### Cómo se pasa la ruta sin tocar core

`Project.game_path` es una propiedad calculada a partir de
`config.project.game_path`; `pipeline.inject` la lee al ejecutar. Por eso no
hizo falta modificar `core/`: `_cmd_inject` guarda el valor original, asigna
temporalmente `project.config.project.game_path` a la ruta validada y lo
restaura en `finally`.

### Validación

Antes de escribir, `--game-path` se resuelve con `Path.resolve()` y se exige:

1. que exista y sea un directorio;
2. que contenga `game/`;
3. que `select_engine()` (la misma detección que `linguaforge detect`)
   reconozca el motor;
4. que el motor detectado coincida con `project.engine` cuando el proyecto
   fija uno distinto de `auto`.

Cualquier fallo imprime `error: ...` en stderr y devuelve **código 2**, sin
escribir nada.

### Seguridad con el original

- Si la ruta resuelta coincide con el `game_path` original del proyecto, se
  avisa por stderr y se pide confirmación interactiva `[s/N]`.
- `--yes` omite la pregunta.
- Si se rechaza, se devuelve código 2 y el original no se toca.
- El esquema actual del proyecto **no guarda un hash de origen**. Por eso la
  regla es más estricta: cualquier inyección sobre la misma ruta del original
  está siempre condicionada a confirmación, incluso si su contenido cambió
  desde el `init`. No existe un camino silencioso hacia el original.
- Inyectar en una copia (ruta resuelta distinta) no pide confirmación.

### `--dry-run`

`inject --dry-run --game-path <ruta>` imprime `destino: ...` y una línea
`archivo: ...` por cada archivo previsto, y no escribe en el juego. Sin
`--game-path`, el destino es el `game_path` del proyecto.

### GUI

`scripts/linguaforge_gui.sh` ya ejecuta `init "$COPY"` y después
`inject --project "$PROJECT"`, por lo que el proyecto apunta a la copia desde
el principio. No se modificó la GUI.

### Tests

- `inject --game-path` escribe en la copia y el hash del original no cambia.
- Ruta sin `game/` → código 2.
- Ruta con `game/` pero sin motor reconocido → código 2.
- Ruta igual al original: con `n` se cancela (código 2, sin escrituras); con
  `--yes` se permite.
- `--dry-run` lista destino y archivos sin crear `game/tl`.

`pytest -q -ra`: **330 passed, 2 skipped**; `compileall` sin errores.
`git diff --stat -- src` solo muestra `cli.py`.

### Log real sobre una copia del fixture

```
original: files=4 sha256=eac42de6df80...622e7c
copia:    files=4 sha256=eac42de6df80...622e7c
$ linguaforge inject --project proj --game-path copia --dry-run
destino: /tmp/opencode/fase106/copia
archivo: .../game/tl/spanish/common.rpy
archivo: .../game/tl/spanish/options.rpy
archivo: .../game/tl/spanish/screens.rpy
archivo: .../game/tl/spanish/script.rpy
archivo: .../game/tl/spanish/zz_linguaforge_strings.rpy
archivos: 5
$ linguaforge inject --project proj --game-path copia --overwrite
destino: /tmp/opencode/fase106/copia
archivos: 5
original: files=4 sha256=eac42de6df80...622e7c  (intacto)
copia:    files=9 sha256=8ccc26b60b4b...7bf4f8c
```

## Fase 10.7 — Errores reales en la GUI

### Diagnóstico

Proyectos reales (solo lectura, sin texto del juego):

- `~/proyectos/linguaforge_Stormside-v0_23_1_4-linux/`
- `~/proyectos/linguaforge_summertimesaga-21_0_0-wip_8194-pc/`

Ambos contienen `linguaforge.toml`, `units.json` de **99 bytes** con
`"units": []`, `workspace/` vacío y `logs/`. El `extract` **sí se ejecutó** en
la primera pasada y falló:

```
PROGRESS 15 Etapa 2 de 5: extrayendo
...
error: El SDK falló con código 1.
```

El `init` había creado `units.json` vacío antes de que fallara el extractor.

Por qué se reanudó en la segunda pasada:

```
if [[ -d "$COPY" ]]; then
  SKIP_COPY=1
  if [[ -f "$PROJECT/units.json" ]]; then
    RESUME=1
```

Solo comprobaba que existiera `units.json`; no que tuviera unidades ni que
existiera `tl_generated`.

Por qué aparecía «Error 0: Éxito»:

```
if ! run_monitored ...; then
  handle_error $?
fi
```

Dentro del `then`, `$?` es el estado de `!` (siempre 0), no el del comando.
`handle_error 0` mostraba el texto de `exit_message 0` («Éxito») y salía con
código 0. El mismo patrón estaba en `run_translate` y en el `lint`.

Por qué otra ejecución terminó en silencio: los selectores y el resumen usaban
`|| exit 0`, y `progress_stop` ejecutaba `exec 3>&- 2>/dev/null`, que dejaba
stderr redirigido a `/dev/null` para el resto del proceso. Los mensajes de
cancelación se perdían.

### Correcciones

- `RESUME` solo si hay copia completa (`.linguaforge_copy_ok` + `game/`),
  `linguaforge.toml`, `units.json` con **≥1 unidad** y
  `workspace/tl_generated/<idioma>/`. Si el proyecto existe pero está
  incompleto, se pregunta si reiniciarlo (en headless se acepta).
- Los logs van primero a
  `${XDG_STATE_HOME:-$HOME/.local/state}/linguaforge/logs/`; no se crea
  `$PROJECT` antes del `init`. Al terminar (éxito, error o cancelación) se
  copian a `$PROJECT/logs/` si el proyecto ya está inicializado.
- `run_stage` captura el estado real con `run_monitored` y llama a
  `handle_error "$rc"`. `handle_error` convierte un 0 en 1: ya no puede
  mostrarse «Error 0».
- Tras `extract`, si `units.json` tiene 0 unidades o no existe
  `tl_generated`, se detiene el flujo con código 7 y se muestran los avisos
  del log. Si aparece `No module named`/`ModuleNotFoundError`, el mensaje
  añade: «El SDK no pudo cargar este juego; probablemente usa módulos
  propios.»
- Cancelar un selector, el idioma o el motor muestra «Cancelado por el
  usuario» y sale con 130. El resumen inicial, si el usuario responde que no,
  muestra el mismo mensaje y sale con 0 (no se inició ningún trabajo).
- `progress_stop` ya no redirige stderr a `/dev/null`.
- La comprobación final de `tl/` acepta `spanish` y `spanish_lf` (Fase 10.5).

### Tests

- Proyecto con solo `logs/`: ejecuta `init` + `extract`, no reanuda.
- Proyecto con `linguaforge.toml` y `units.json` vacío: reinicia y extrae.
- `extract` con 0 unidades: código 7, no llega a `translate` ni `inject`,
  muestra el aviso y la explicación de módulos propios.
- Fallo dentro de una tubería con `tee`: el código 1 real llega al error.
- Cancelar el selector del SDK: «Cancelado por el usuario» y código 130.
- `pytest -q -ra`: **335 passed, 2 skipped**.
- `shellcheck -x scripts/*.sh scripts/lib/*.sh`: sin avisos.
- `git diff --stat -- src`: vacío.

### No probado

- La GUI real con zenity sobre Stormside o Summertime Saga; solo se usaron
  zenity falso y CLI falso, además de los tests headless existentes.
- El extractor real de esos dos juegos (el SDK falla por módulos propios);
  no se modificó `src/`.

## Fase 10.7b — Reinicio seguro

### Qué borraba el reinicio

`reset_project()` eliminaba exactamente:

- `workspace/` completo (recursivo);
- `linguaforge.toml`;
- `units.json`;
- `tm.sqlite`;
- `glossary.csv`.

Conservaba `logs/` y cualquier otro archivo del proyecto. Si `units.json`
tenía trabajo o `tm.sqlite` entradas humanas, ese trabajo se perdía.

### Protección del trabajo

Antes de borrar, la GUI comprueba:

- `units.json`: alguna unidad con `target` distinto de `null` **o** estado
  `reviewed`;
- `tm.sqlite`: alguna fila con `quality = 'human'`.

Si el archivo está corrupto o no se puede leer, se trata como trabajo
presente (protección conservadora).

Comportamiento:

- **Interactivo**: pregunta, muestra la ruta de la copia y, si se acepta,
  crea `<proyecto>.bak-AAAAMMDD-HHMMSS` con `cp -a` antes de borrar. Si se
  rechaza, sale con 130 sin tocar nada.
- **`--headless`**: aborta con código 8 y un mensaje que pide
  `LF_FORCE_RESET=1`. Con `LF_FORCE_RESET=1` se hace igualmente la copia de
  seguridad y después se reinicia.
- **Sin trabajo** (`units: []`, sin TM humana): se reinicia sin preguntar ni
  crear copia.

La copia se crea como hermana del proyecto; si ya existe una con la misma
marca de tiempo se añade `-1`, `-2`, etc.

### Tests

- 1 unidad `reviewed` sin `tl_generated`: headless aborta con código 8; no se
  borra nada; no se crea copia.
- La misma unidad con `LF_FORCE_RESET=1`: se crea una copia
  `project.bak-*`, la copia conserva `target`/`reviewed` y luego se ejecuta
  `init` + `extract`.
- `units: []`: reinicio sin preguntar y sin copia.
- `tm.sqlite` con una entrada `human`: headless aborta con código 8 y no toca
  el proyecto.
- Interactivo con zenity falso: pregunta, crea la copia y conserva la unidad
  revisada en ella.

`pytest -q -ra`: **340 passed, 2 skipped**.
`shellcheck -x scripts/*.sh scripts/lib/*.sh`: sin avisos.
`git diff --stat -- src`: vacío.

## Fase 10.8 — Ventana única Tkinter

### Verificación previa

```
$ python3 -c "import tkinter; print(tkinter.TkVersion)"
ImportError: libtk8.6.so: cannot open shared object file

$ .venv/bin/python -c "import tkinter; print(tkinter.TkVersion)"
9.0

$ which xvfb-run
xvfb-run no encontrado

$ echo "$XDG_SESSION_TYPE $XDG_CURRENT_DESKTOP"
wayland KDE

$ grep -E '^(ID|ID_LIKE)=' /etc/os-release
ID=cachyos
ID_LIKE=arch
```

El Python del sistema no tiene Tk utilizable, pero el del `.venv` sí (Tk 9.0).
`xvfb-run` no está instalado, así que el humo de la ventana quedó omitido con
motivo explícito.

### Por qué Tk y por qué un frontal fino

- Es la única interfaz gráfica de la biblioteca estándar: no añade
  dependencias ni empaqueta un runtime web.
- La ventana **no reimplementa** el pipeline: lanza
  `scripts/linguaforge_gui.sh --headless` con
  `subprocess.Popen(..., start_new_session=True)`, lee stdout/stderr en un
  hilo y entrega eventos a Tk mediante una cola y `after()`. Así la ventana
  nunca se bloquea y se conserva todo el comportamiento ya probado del flujo.

### Banderas nuevas

- `--wizard`: conserva el asistente zenity anterior.
- `--list-pairs`: una línea por par, formato `src|tgt|idioma|etiqueta`.
- `--list-engines`: una línea por motor, formato
  `id|nombre|estado`, con estado `instalado`, `no instalado` o
  `no disponible`.

Sin banderas, el lanzador intenta Tk si hay un Python con `tkinter` (prefiere
`$LF_TK_PYTHON`, luego `.venv/bin/python`, luego `python3`) y un entorno
gráfico. Si no, muestra el comando de instalación según `/etc/os-release`
(pacman, apt, dnf o zypper) **sin ejecutarlo** y cae al asistente. `--headless`
sigue funcionando igual.

### Ventana

- Una sola ventana `ttk` con secciones «Propiedades del juego» y «Opciones de
  traducción».
- Juego, SDK, idioma y motor con validación inmediata (✔/✘). EMPEZAR está
  deshabilitado hasta que todo es válido y el motor está instalado.
- Iconos «!» con tooltip al pasar el ratón y diálogo de ayuda al pulsarlos.
- Confirmación con la ruta de la copia y tamaño estimado vía `du -sh`.
- Sección «Estado» que aparece al arrancar y hace crecer la ventana, sin
  geometría fija: etapa, barra, ETA y registro desplegable.
- CANCELAR envía SIGINT al grupo del proceso; cerrar durante la ejecución
  pide confirmación.
- Al terminar ofrece «Abrir juego» y «Abrir carpeta» con `xdg-open`/el
  lanzador, nunca abre nada sin preguntar.
- Código 8: muestra el error real y ofrece relanzar con `LF_FORCE_RESET=1`.
  Código 130: «Cancelado por el usuario».
- Configuración en `~/.config/linguaforge/launcher.conf` con
  `GAME`, `SDK`, `PAIR`, `ENGINE`, validando cada valor antes de guardarlo.

### Lógica pura y pruebas

`scripts/lib/lf_gui_core.py` no importa Tk e incluye validación de carpetas,
parseo de `PROGRESS`/`RESULT`/`ERROR`/`LOG`, construcción de entorno y orden,
ETA, configuración y `HeadlessRunner`. `scripts/lf_gui_tk.py` es la capa Tk.

- Tests de core: validación, conf, eventos, ETA, entorno, banderas.
- Integración sin ventana: flujo completo con SDK falso, código 8 +
  `LF_FORCE_RESET=1`, error de extracción con código 1 y cancelación con
  reanudación usando el lanzador interno.
- Humo Tk: `pytest` lo omite porque no hay `xvfb-run`.
- Los tests zenity existentes ahora invocan `--wizard`; su lógica no cambió.
- `pytest -q -ra`: **349 passed, 3 skipped**.
- `shellcheck -x scripts/*.sh scripts/lib/*.sh`: sin avisos.
- `git diff --stat -- src`: vacío.

### Captura de texto del flujo (fixture + SDK falso)

```
PROGRESS 5 Etapa 1 de 5: copiando juego
PROGRESS 10 Etapa 1 de 5: iniciando proyecto
PROGRESS 15 Etapa 2 de 5: extrayendo
PROGRESS 40 Etapa 3 de 5: traduciendo
PROGRESS 43 Etapa 3 de 5: traduciendo · Traducidas 32 de 334 · quedan ~00:28
PROGRESS 59 Etapa 3 de 5: traduciendo · Traducidas 160 de 334 · quedan ~00:04
PROGRESS 78 Etapa 3 de 5: traduciendo · Traducidas 320 de 334 · quedan ~00:00
PROGRESS 80 Etapa 3 de 5: traducción terminada
PROGRESS 85 Etapa 4 de 5: inyectando
PROGRESS 95 Etapa 5 de 5: verificando
PROGRESS 100 Etapa 5 de 5: listo
RESULT game=... copy=... project=... wrapper=.../jugar_es.sh
```

### No probado

- La ventana real en pantalla: no hay `xvfb-run` y el humo Tk quedó omitido.
- KDE, GNOME y Wayland: no se afirma compatibilidad; solo se comprobó el
  entorno (`wayland KDE`) y el código.
- La instalación real de modelos desde el botón Tk y los diálogos nativos.

## Fase 10.9 — Causa real de errores y etiquetas portables

### Diagnóstico

`--verbose` es una opción **global**, no de `extract`:

```
$ linguaforge --help
usage: linguaforge [-h] [--verbose] {...}
$ linguaforge extract --help
usage: linguaforge extract [-h] --project PROJECT [--sdk SDK]
```

Extract contra una copia del proyecto de Summertime Saga:

```
$ linguaforge extract --project <copia> --sdk <sdk>
EXIT=1
error: El SDK falló con código 1.
```

Con `--verbose` global aparece el traceback de Python de LinguaForge, pero
**no** la causa real del SDK. Repitiendo el comando del SDK a mano se ve que
Ren'Py escribe el error en **stdout**, no en stderr:

```
ModuleNotFoundError: No module named 'saga'
  File "game/src/+config.rpy", line 2, in _execute_python_hide
```

El `sdk.run` del núcleo solo incorpora las últimas líneas de stderr a su
excepción; por eso el CLI perdía la causa. Como `src/` está prohibido, la GUI
captura la salida del SDK con un envoltorio temporal de `renpy.sh` que hace
`2>&1 | tee` a un archivo, y filtra solo líneas técnicas.

### Correcciones

- La etapa de extracción usa `linguaforge --verbose extract` y un `renpy.sh`
  temporal que captura stdout y stderr. Del archivo se guardan las últimas 20
  líneas que contienen `Error`, `Exception`, `No module named`,
  `ModuleNotFoundError`, `Traceback`, `.py/.rpy` o `line N`; nada de texto
  del juego.
- Si aparece `No module named`/`ModuleNotFoundError`, el mensaje final es:
  «El SDK no pudo cargar este juego: usa módulos propios (<módulo>). Este
  juego no es compatible con esta versión.» Para otros fallos se muestran
  las líneas filtradas.
- El diálogo Tk de error tiene un área de texto con scroll, incluye el motivo
  y las líneas filtradas, y abre automáticamente «Mostrar detalles».
- `progress_update` omite líneas `PROGRESS` idénticas consecutivas; el log ya
  no las duplica.
- Etiquetas portables: `Inglés a Español`, `OPUS-MT base - instalado`,
  `Etapa 3 de 5 - traduciendo`. Se eliminaron `→`, `·` y `—` de los scripts.
  La coincidencia interna con el texto de `doctor` usa una expresión regular
  sin depender de `→`.

### Comprobación real (solo lectura del juego)

Ejecución headless contra una copia de Summertime Saga:

```
ERROR 1 Error general
El SDK no pudo cargar este juego: usa módulos propios (saga). Este juego no es compatible con esta versión.
LOG /tmp/opencode/f109state/linguaforge/logs/...
duplicados_consecutivos=0
```

El log filtrado contiene `ModuleNotFoundError: No module named 'saga'` y las
líneas `File "...", line ...`, sin texto del juego.

### Tests

- SDK simulado con `No module named 'saga'` → mensaje de módulos propios con
  el nombre `saga`, sin contenido del juego.
- Otro error del SDK → solo las líneas filtradas.
- Log sin `PROGRESS` duplicados.
- Ninguna etiqueta de los scripts contiene `→`, `·` ni `—`.
- Integración con SDK falso que escribe el módulo en stdout.
- `pytest -q -ra`: **354 passed, 3 skipped**.
- `shellcheck -x scripts/*.sh scripts/lib/*.sh`: sin avisos.
- `git diff --stat -- src`: vacío.

### No probado

- La ventana Tk real en pantalla y los diálogos nativos; `xvfb-run` sigue sin
  estar instalado.
- KDE, GNOME y Wayland no se validaron visualmente.

## Fase 10.10 — Salida del SDK en el error

### Diagnóstico

Antes del cambio, `linguaforge extract` solo mostraba:

```
error: El SDK falló con código 1.
```

La causa estaba en que Ren'Py escribe el fallo en **stdout** y `sdk.run` solo
incorporaba el final de **stderr**:

```
ModuleNotFoundError: No module named 'saga'
File "game/src/+config.rpy", line 2, in _execute_python_hide
```

### Cambio en `sdk.py`

`_filtered_output()` combina las últimas líneas de stdout y stderr y conserva
solo las que contienen `Error`, `Exception`, `No module named`,
`ModuleNotFoundError`, `Traceback`, `.py/.rpy` o `line N`, con un máximo de
20 líneas y 2000 caracteres. También se aplica al timeout.

El mensaje conserva el prefijo y el `exit_code` actuales:

```
El SDK falló con código 1. <líneas filtradas>
```

Si aparece `No module named '<x>'`, se añade:

```
El SDK no pudo cargar este juego: usa módulos propios (<x>).
Este juego no es compatible con esta versión.
```

Comprobación real con Summertime Saga (solo lectura del juego):

```
error: El SDK falló con código 1. Full traceback:
...
ModuleNotFoundError: No module named 'saga'
...
El SDK no pudo cargar este juego: usa módulos propios (saga).
Este juego no es compatible con esta versión.
```

No se incluyó texto del juego; solo líneas técnicas y rutas.

### GUI

El envoltorio de `renpy.sh` que añadió la Fase 10.9 sigue funcionando, pero
ahora **sobra para obtener la causa**, porque `sdk.run` ya incorpora stdout.
Se dejó intacto porque esta fase solo permite tocar `sdk.py`, `tests/` y
`docs/`; puede simplificarse en una fase posterior.

### Tests

- SDK falso con el error en stdout → mensaje con `No module named` y la
  explicación de módulo propio.
- SDK falso con el error en stderr → se incluye el final de stderr.
- SDK falso con error en ambos → se incluyen ambos.
- 30 líneas técnicas → solo se conservan 20.
- Texto ajeno al error no aparece en el mensaje.
- Tests existentes sin cambios.
- `pytest -q -ra`: **358 passed, 3 skipped**.

## Fase 10.11 — Fallar rápido con juegos no compatibles

### Diagnóstico

`build_game_copy()` ya crea una copia ligera en el workspace (`mode="scripts"`,
sin imágenes ni audio) y el extractor la usa por defecto. La GUI, en cambio,
copiaba primero el juego completo (1,5 GB en Summertime Saga) y después
extraía. Además, `inject --game-path` permite inyectar en la copia completa
sin que el proyecto apunte a ella.

Conclusiones:

- La extracción puede hacerse directamente sobre el original, porque el
  extractor solo lee y trabaja en el workspace del proyecto.
- La copia completa solo hace falta al final, para inyectar y jugar.
- El flujo anterior creaba una copia inútil antes de saber si el SDK podía
  cargar el juego.

### Flujo nuevo

1. `init` apunta al juego original.
2. `extract` usa el original y la copia ligera del workspace.
3. `translate` se ejecuta sobre el proyecto.
4. Solo si extracción y traducción terminan bien, se copia el juego completo
   a `COPY`.
5. `inject --game-path "$COPY"` publica la traducción en la copia.
6. `lint` se ejecuta sobre la copia y se crea `jugar_es.sh`.

Si algo falla antes del paso 4, no existe copia completa fuera del proyecto.
Si falla después, `cleanup` elimina únicamente la copia que **esta ejecución**
creó (`COPY_CREATED=1`), comprobando que la ruta no sea `/`, `$HOME`, el
proyecto, el juego ni una ruta dentro del juego. Nunca toca una copia previa.

### Código 9

Nuevo código de salida:

- **9 = Juego no compatible**: `No module named` / `ModuleNotFoundError`.
- La cabecera es «Juego no compatible», no «Error general».
- El mensaje muestra primero la explicación en español y después un único
  detalle filtrado, sin líneas duplicadas ni `Full traceback`.
- Se mantienen 7 (sin unidades), 8 (reinicio bloqueado) y 130 (cancelado).

### Comprobación real (solo lectura del juego)

Ejecución headless contra Summertime Saga:

```
EXIT=9
ERROR 9 Juego no compatible
El SDK no pudo cargar este juego: usa módulos propios (saga). Este juego no es compatible con esta versión.
ModuleNotFoundError: No module named 'saga'
LOG ...
copia existe? NO
Full traceback en log: 0
dup_progress=0
```

### GUI

Se eliminó el envoltorio de `renpy.sh` de la Fase 10.9: `sdk.run` ya incluye
stdout/stderr filtrados y el flujo canónico del CLI basta. La ventana sigue
mostrando el diálogo con scroll y «Mostrar detalles» automático.

### Tests

- SDK falso con `No module named 'x'`: no se crea copia completa, código 9,
  explicación una sola vez y antes del detalle.
- Detalle repetido: deduplicado y en orden.
- Flujo correcto: copia completa + `jugar_es.sh` y hash del original intacto.
- Cancelación/reanudación y código 8 siguen pasando.
- `pytest -q -ra`: **358 passed, 3 skipped**.
- `shellcheck -x scripts/*.sh scripts/lib/*.sh`: sin avisos.
- `git diff --stat -- src`: vacío.

### No probado

- La ventana Tk real y los diálogos nativos; `xvfb-run` no está instalado.
- KDE, GNOME y Wayland no se validaron visualmente.
- La limpieza de una copia parcial por fallo de disco o de inyección no se
  reprodujo con un fallo real de disco.

## Fase 10.12 — doctor-game: informe de estructura

### Comando

`linguaforge doctor-game <ruta> [--json] [--sdk <ruta>]`

- Solo lee. No copia, no extrae y no escribe dentro del juego.
- Código 2 si la ruta no existe o no es carpeta.
- Código 0 siempre que pueda informar; la compatibilidad va en el veredicto.
- JSON con `schema: 1`, claves ordenadas y salida byte a byte determinista.

### Informe

Incluye raíz, candidatas de scripts, conteos sueltos, `.rpyc` sin `.rpy`,
`.rpa/.rpi` (versión y entradas por extensión), traducciones sueltas y
empaquetadas, código propio/imports desconocidos, `config.force_archives`,
idioma por defecto, BOM/CRLF, fuentes y versión del motor comparada con
`--sdk`.

El veredicto puede ser `directo`, `rpa_con_rpy`, `rpa_solo_rpyc`,
`solo_rpyc`, `modulos_propios_sospechosos` o `desconocido`, con el soporte
actual: soportado, parcial o no soportado.

### Hallazgos de diagnóstico

a) `_archive_has_language` usa `(game_root / "game").glob("*.rpa")`, por lo
que **solo mira el primer nivel**. Fixture sintética con
`game/sub/archive.rpa` que contiene `tl/spanish`:

```
a) nested rpa: False
```

b) `partial_extraction_warnings` considera origen de juego solo si empieza
por `game/`. Con una carpeta `data/` y scripts compilados da falso positivo:

```
b) warning: ["Solo se extrajeron cadenas de interfaz del motor; ..."]
```

No se tocaron `injector.py` ni `archives.py`; quedan anotados como hallazgos.

### Tabla real (solo lectura)

| Juego | Carpeta de scripts | Etiqueta | Soporte actual |
| --- | --- | --- | --- |
| BloomAgain 0.8 | game | directo | soportado |
| DEEP_VAULT 69 | game | rpa_con_rpy | soportado |
| Summertime Saga (original) | game | rpa_solo_rpyc | parcial |
| Stormside 0.23.1.4 | game | rpa_con_rpy | soportado estructuralmente |
| Norika's Case 1.1 | game | solo_rpyc | parcial |

En Summertime Saga el `src.rpa` de esa copia solo contiene `.rpyc`. Norika
tiene un único `.rpy` trivial y 22 `.rpyc` sin hermano, por lo que el veredicto
es `solo_rpyc`. Stormside tiene `game/rpatool.py`, una herramienta de
empaquetado conocida: en la Fase 10.13 deja de activar la etiqueta de código
propio (ver más abajo).

### Stormside: causa del fallo anterior

La Fase 10.12 citó por error la causa de Summertime. La reproducción nueva de
la Fase 10.13 falla con:

```
error: El SDK falló con código 1. File "game/MechanicalScripts/Phone.rpy", line 249: the box_wrap keyword argument was not given a value.
```

`game/rpatool.py` es una herramienta de empaquetado conocida y no activa por
sí sola la etiqueta de módulos propios.

### Tests

- Fixtures sintéticas: `.rpy` sueltos, RPA-3 con `.rpy`, RPA-3 solo `.rpyc`,
  solo `.rpyc`, carpeta `data/`, import propio, BOM+CRLF y `.rpa` anidado.
- Determinismo de JSON y árbol del juego sin cambios.
- Ruta inválida → código 2.
- `pytest -q -ra`: **366 passed, 3 skipped**.
- `shellcheck -x scripts/*.sh scripts/lib/*.sh`: sin avisos.
- `git diff --stat` solo contiene los archivos permitidos.

### Limitaciones

- RPA-1 se detecta por cabecera pero no se parsea (el lector existente solo
  soporta RPA-2/3); se informa como versión conocida sin entradas.
- `.rpi` no estándar se informa como desconocido.
- No se validaron visualmente los juegos reales ni se modificó ninguno.

## Fase 10.13 — Verificar doctor y arreglos de .rpa anidado y avisos

### A. Diagnóstico

**Norika's Case.** `doctor-game --json` devuelve:

```
loose: rpy=1, rpyc=23, rpyc_without_rpy=22
archives: ninguno
```

El único `.rpy` es `game/WITHBLINK/WITHBLINK.rpy`, trivial. No es otra copia:
la nota anterior «solo `.rpyc`» era correcta para el texto jugable, pero el
doctor lo clasificaba como `directo` por ese archivo trivial. Corregido: con
1 `.rpy` y `.rpyc` sin hermano el veredicto es `solo_rpyc` (parcial).

**Stormside.** Proyecto temporal nuevo
`/tmp/opencode/f1013_storm_project`, `init` (código 0) + `extract` (código 1)
sobre el original, log `/tmp/opencode/f1013_storm_extract.log`. Causa
filtrada:

```
error: El SDK falló con código 1. File "game/MechanicalScripts/Phone.rpy", line 249: the box_wrap keyword argument was not given a value.
```

El `saga` citado en la fase anterior era de Summertime; el fallo de Stormside
no se reproduce con esa causa.

**`game/rpatool.py`.** El doctor lo contaba como código propio y activaba
`modulos_propios_sospechosos`. Es una herramienta de empaquetado conocida. Se
añadió una lista cerrada (`rpatool.py`, `unrpa.py`, etc.); ahora aparece en
`known_tools` y no activa la etiqueta por sí sola. Stormside pasa a
`rpa_con_rpy` estructuralmente; su fallo real de `box_wrap` queda fuera del
informe.

### B. Arreglos

1. `_archive_has_language` recorre `.rpa` recursivamente bajo la carpeta de
   scripts (o bajo `game/` si existe), no solo `game/*.rpa`.
2. `partial_extraction_warnings` usa el nombre de la carpeta de scripts
   recibida (`data/`, `game/`, etc.) para reconocer orígenes del juego.
3. `game_report.py`:
   - lista de herramientas conocidas;
   - nota «los imports dentro de `.rpyc`/`.rpa` no son visibles aquí»;
   - heurística de `.rpy` suficientes para no llamar `directo` a un juego con
     un `.rpy` trivial y mayoría de `.rpyc`.
4. Fixture de Norika-like (1 `.rpy` + 2 `.rpyc`) y de `rpatool.py`.

### Correcciones documentales

- Se corrigió el claim de 10.2: `renpy.loader.load` devuelve el archivo físico,
  pero el cargador de traducciones también carga `tl/` del `.rpa`; por eso el
  `tl/` físico no sustituye las traducciones empaquetadas. La solución real es
  el idioma aislado de 10.5.
- `README.md` y `tests/test_docs.py` ya no dicen que los `.rpa` no están
  soportados: RPA-2/3 con `.rpy` se extraen; `.rpyc` no se descompila.
- `README` y la tabla de 10.12 se actualizan con los veredictos corregidos.

### Tests

- `.rpa` anidado: `_archive_has_language` devuelve `True`.
- Carpeta `data/`: sin falso positivo con origen `data/...`; el aviso sigue
  apareciendo con origen `renpy/common/...`.
- Norika-like: 1 `.rpy` trivial + `.rpyc` → `solo_rpyc`.
- `rpatool.py` conocido → no activa `modulos_propios_sospechosos`.
- `pytest -q -ra`: **368 passed, 3 skipped**.
- `shellcheck -x scripts/*.sh scripts/lib/*.sh`: sin avisos.

### No probado

- Extracción de Stormside con un SDK distinto; el fallo `box_wrap` es del
  juego/SDK actual.
- Validación visual de los juegos reales; no se modificó ninguno.

## Fase 10.14 — Selección de SDK por versión de motor

### A. Diagnóstico

| Juego | Versión del juego | SDK instalado | ¿Misma serie? |
| --- | --- | --- | --- |
| BloomAgain 0.8 | 8.3.4.24120703 | 8.5.3.26051504 | no (8.3 vs 8.5) |
| DEEP_VAULT 69 | 8.5.2.26010301 | 8.5.3.26051504 | sí (8.5) |
| Summertime original | no incluida | 8.5.3.26051504 | desconocida |
| Stormside 0.23.1.4 | 7.5.3 (rama PY2) | 8.5.3.26051504 | no (7.5 vs 8.5) |
| Norika's Case 1.1 | 8.3.2.24090902 | 8.5.3.26051504 | no (8.3 vs 8.5) |

Solo hay instalado `~/sdks/renpy-8.5.3-sdk`. Stormside incluye `renpy/`
(8,4 MB) y `lib/` (55 MB); el juego completo pesa 7,4 GB, así que **no se
copió completo**. Se hizo una copia ligera de motor + `scripts.rpa` (120 MB)
en `/tmp`; con ella:

- `./Stormside.sh . lint` sobre la copia: código 0, sin `box_wrap`.
- Extrayendo los 301 `.rpy` de `scripts.rpa` y eliminando el `.rpa` de la
  copia, el motor propio 7.5.3 carga `Phone.rpy` sin el error.

Conclusión: **(a)** el desajuste de versión explica el fallo; el SDK 8.5.3 es
más estricto que el motor 7.5.3 del juego.

### B. Cambios

- `sdk.py`:
  - `discover_sdks()` lista `~/sdks`, `RENPY_SDK` y rutas extra;
  - `recommend_sdk()` prefiere la misma serie mayor.menor y, si no existe,
    elige el más cercano con aviso;
  - `detect_game_engine_version()` lee también `version_tuple`;
  - `sdk_download_url()` y `sdk_install_command()` generan la sugerencia;
  - `materialize_game_engine_sdk()` copia `renpy/`, `lib/` y el lanzador a un
    destino temporal y crea `renpy.sh`.
- `cli.py`:
  - `extract` sin `--sdk` usa el SDK recomendado cuando conoce la versión del
    juego; si el usuario pasa `--sdk`, lo respeta y solo avisa;
  - `--game-engine` es opt-in, copia el motor a `/tmp` y lo elimina al
    terminar; nunca ejecuta el motor del original.
- `game_report.py` añade `available_sdks` y `recommended_sdk`; el texto muestra
  «SDK recomendado».
- `scripts/lf_gui_tk.py` muestra el SDK recomendado y ofrece la casilla opt-in
  «Usar el motor del propio juego»; `linguaforge_gui.sh` traduce
  `LF_GAME_ENGINE=1` a `extract --game-engine`.
- El mensaje de fallo de `sdk.run` añade, si hay parseo fallido y series
  distintas:

```
El juego usa Ren'Py 7.5.3; el SDK es 8.5.3.26051504. Prueba el SDK de la
serie 7.5.3: https://www.renpy.org/dl/7.5.3/renpy-7.5.3-sdk.tar.bz2.
Extrae con: tar xjf renpy-7.5.3-sdk.tar.bz2 -C ~/sdks
```

Comprobación real de `extract` sin `--sdk` sobre Stormside:

```
aviso: El juego usa Ren'Py 7.5.3; el SDK es 8.5.3.26051504. Puede fallar.
error: El SDK falló con código 1. ... box_wrap ...
... Prueba el SDK de la serie 7.5.3: https://www.renpy.org/dl/7.5.3/...
```

La opción opt-in con el motor propio de Stormside extrajo **40 780 unidades**
y terminó con código 0. La copia temporal se eliminó.

### Tests

- SDK falsos 7.5.3/8.0.3/8.5.3: se elige la serie exacta y, sin coincidencia,
  el más cercano con aviso.
- `--sdk` explícito se respeta.
- Fallo con `box_wrap` y versiones distintas: incluye URL y comando.
- `--game-engine` crea una copia temporal, la usa y la elimina.
- `pytest -q -ra`: **375 passed, 3 skipped**.
- `shellcheck -x scripts/*.sh scripts/lib/*.sh`: sin avisos.

### No probado

- No hay SDK 7.5.3 real instalado; la extracción completa con ese SDK no se
  ejecutó.
- La ventana Tk real y el aviso visual del SDK recomendado; `xvfb-run` no está
  instalado.
- Traducción/inyección completas con el motor propio; solo se probó `extract`.
- El juego completo de Stormside no se copió (7,4 GB); se usó una copia ligera.

## Fase 10.15 — Espacio libre y Stormside con muestra

### A. Comprobación de espacio

Antes de crear la copia jugable completa, `check_copy_space()` calcula:

- `du -sk` del juego original;
- 10 % de margen;
- `du -sk` del proyecto;
- espacio libre del destino con `df -Pk` (o `LF_FAKE_FREE_KB` en tests).

Si no alcanza, no se crea `COPY`; se registra:

```
espacio insuficiente: necesario X GB, libre Y GB, destino /ruta
ERROR 10 Espacio insuficiente
```

Código **10** añadido junto a 7, 8, 9 y 130. Tk muestra la cabecera «Espacio
insuficiente».

Tests: `LF_FAKE_FREE_KB=0` → código 10, sin copia, sin `inject`; con espacio
simulado suficiente → flujo normal y copia creada.

### B. Stormside con muestra

El CLI `translate` no tiene límite/filtro de unidades (`--help` solo muestra
`--chain`, `--force`, `--offline`). Se creó un proyecto temporal `/tmp` con
`extract --game-engine` (40 780 unidades) y se recortó `units.json` a **300
unidades** agrupadas por archivo de `origin` y repartidas en round-robin por
los 32 archivos presentes. El proyecto es desechable y el original no se tocó.

Traducción de la muestra con OPUS-MT base:

| métrica | valor |
|---|---:|
| unidades | 300 |
| con target | 268 |
| pendientes por secuencia larga (>512) | 32 |
| tiempo | 3,059 s |
| velocidad | 98,1 unidades/s |
| memoria máxima (RSS) | 328 536 KB (~321 MiB) |

Estimación para 40 780 unidades: **~416 s (6 min 56 s)** a 98,1 u/s; si se
cuenta solo las 268 traducidas, ~466 s (7 min 46 s). Es una **estimación**,
no una medición del juego completo.

Inyección sobre la copia ligera `/tmp` (motor propio 7.5.3 + 301 `.rpy`
extraídos de `scripts.rpa`, sin el `.rpa` de 7,4 GB): **98 archivos**.

Lint con el motor propio sobre esa copia: código 0. Categorías:

- 21 446 líneas «not loadable» (imágenes/audio ausentes en la copia ligera);
- 118 «screen ... has not been given a parameter list»;
- 0 errores de parseo.

Marcadores alterados en la muestra: **7 de 300**. No se encontró un bug de
`src/`; no se tocó `src/`.

### Limpieza

Se eliminaron solo las rutas `/tmp/opencode/f1015_*` creadas en esta
ejecución, comprobando el prefijo antes de cada `rm -rf`.

### Tests

- `pytest -q -ra`: **377 passed, 3 skipped**.
- `shellcheck -x scripts/*.sh scripts/lib/*.sh`: sin avisos.

### No probado

- Abrir el juego en pantalla.
- Traducción/inyección de las 40 780 unidades completas; solo la muestra.
- El lint completo de una copia con imágenes/audio; la copia ligera produce
  las 21 446 ausencias de recursos esperadas.

## Fase 10.16 — Unidades largas y marcadores en Stormside

### A. Diagnóstico

Proyecto temporal nuevo de Stormside con `--game-engine`: **40 780 unidades**.
Histograma de tokens (SentencePiece en→es):

| rango | unidades |
|---|---:|
| <=128 | 40 691 |
| 129-256 | 81 |
| 257-512 | 6 |
| 513-1024 | 1 |
| >1024 | 1 |

Solo **2 unidades** superan 512 tokens:

- `strings#f7bfb05ec4`: 1 733 caracteres, 619 tokens, 41 etiquetas `{…}`,
  sin saltos de línea, sin origen;
- `strings#b6b4d74b0f`: 8 747 caracteres, 3 060 tokens, 4 etiquetas,
  `game/options.rpy`, sin saltos de línea.

Ambas son `string`; ninguna es diálogo. DEEP_VAULT no tiene ninguna >512
(máximo 258 tokens; 506 caracteres), así que el problema es específico de
Stormside.

El fallo de una unidad larga **contamina el lote**: en la muestra anterior 32
unidades quedaban pendientes aunque solo una fuera larga. Tras aislarla, en
una muestra nueva de 1 000 quedó **1 pendiente** (la larga) y **999 con
target**.

Marcadores: con un analizador que respeta `[[`/`{{` como escapes, la muestra
traducida tiene **0 alteraciones** en Stormside (999 unidades) y **0** en
DEEP_VAULT (1 000). Las 7 alteraciones observadas antes eran unidades
pendientes por el lote largo, no un fallo del enmascarado. No se tocó el
enmascarado.

Lint con motor propio sobre copia ligera:

| momento | screen parameter | not loadable | parse |
|---|---:|---:|---:|
| antes de inyectar | 118 | 21 446 | 0 |
| después de inyectar | 118 | 21 446 | 0 |

Los 118 «screen … parameter list» ya estaban antes; no los introduce la
inyección.

### B. Corrección aplicada

Causa clara y acotada: unidades >512 tokens. En
`providers/opus_mt_provider.py`:

- se tokeniza antes de agrupar;
- las unidades >512 se separan del lote;
- se marcan con `notes = "unidad demasiado larga (N tokens > 512); pendiente
  de traducción"` y no se traducen;
- el resto del lote se traduce normalmente.

No se dividen por frases porque las dos unidades no tienen saltos de línea y
contienen 41/4 etiquetas; hacerlo no era seguro. No se cambió el manejo de
marcadores porque A no mostró un fallo en unidades traducidas.

Test nuevo: 600 palabras + una unidad normal; la larga queda pendiente con
nota y la normal se traduce sin arrastrar el lote.

### Limpieza

Se eliminaron solo las rutas `/tmp/opencode/f1016_*` creadas en esta
ejecución, comprobando el prefijo antes de cada `rm -rf`.

### Tests

- `pytest -q -ra`: **378 passed, 3 skipped**.
- `shellcheck -x scripts/*.sh scripts/lib/*.sh`: sin avisos.

### No probado

- Traducción de las 40 780 unidades completas; solo muestras.
- Abrir el juego en pantalla.
- Lint con todos los recursos presentes; la copia ligera mantiene las
  ausencias esperadas.

## Fase 11.0 — Banco de calidad a ciegas

### Procedimiento

Nuevos scripts:

- `scripts/bench_blind.py`: genera muestra estratificada, traduce directamente
  con Argos y OPUS-MT (sin glosario ni TM) y escribe CSV + clave separada.
- `scripts/bench_score.py`: valida los puntajes y calcula métricas por motor.

La muestra es por `kind` (diálogo/string), tramo de longitud (≤40, ≤160,
≤512 tokens) y archivo de `origin`; reserva 10 unidades con marcadores
`[x]`, `{tag}`, `%s`, `[[` o `{{`. Excluye unidades con target previo, vacías
y >512 tokens. El CSV baraja A/B/C por unidad y nunca contiene nombres de
motor; la clave JSON guarda el orden, semilla y versiones.

El CSV usa `puntaje` y `errores` separados por `;` en el orden A/B/C. La
puntuación calcula media, % de 0/1/2 y códigos `PH/NOM/LIT/GEN/REG/OMI/ING/OTR`.
No revela la clave hasta validar todos los puntajes.

Documentación de uso: `docs/BENCHMARK_BLIND.md`.

### Generación en seco (sin puntuar)

Proyectos temporales:

- BloomAgain: `/tmp/opencode/f110_bloom`
- Stormside: `/tmp/opencode/f110_storm` (extraído con `--game-engine`)

| juego | candidatas | muestra | marcadores | tipos | motores |
|---|---:|---:|---:|---|---|
| BloomAgain | 7 025 | 100 | 38 | dialogue=46, string=54 | argos + opus_base |
| Stormside | 40 776 | 100 | 37 | dialogue=58, string=42 | argos + opus_base |

`OPUS-MT big: no instalado` en ambos casos.

Salidas:

```
/tmp/opencode/f110_bloom/bench/bench_BloomAgain_blind.csv
/tmp/opencode/f110_bloom/bench/bench_BloomAgain_key.json
/tmp/opencode/f110_storm/bench/bench_Stormside_blind.csv
/tmp/opencode/f110_storm/bench/bench_Stormside_key.json
```

No se puntuaron; el CSV tiene `puntaje` y `errores` vacíos.

### Tests

- Misma semilla → misma muestra; estratos de tipo/archivo.
- Reparto equilibrado de motores por posición A/B.
- CSV sin nombres de motor y clave en archivo distinto.
- Scoring sintético con medias, porcentajes y códigos; falla con puntajes
  faltantes o fuera de 0/1/2.
- `pytest -q -ra`: **383 passed, 3 skipped**.
- `shellcheck -x scripts/*.sh scripts/lib/*.sh`: sin avisos.

### No probado

- Puntuación humana real; solo datos sintéticos.
- OPUS-MT big (no instalado).
- Lectura del CSV en una hoja de cálculo distinta de la estándar.

## Fase 12.0 — Extracción de juegos solo .rpyc

### A. Diagnóstico

Norika's Case ocupa 3,6 GB, así que no se copió completo. Se usó una copia
ligera de 105 MB: motor propio (`renpy/` 11 MB, `lib/` 83 MB) y solo scripts
(`.rpyc`, `.rpy`, `tl/`, 7 MB). `Summertime` queda como caso RPA solo-`.rpyc`
con módulo propio.

a) `renpy/translation/generation.py::translate_list_files()` solo acepta
`.rpy`, `.rpym` y `_ren.py`, y descarta paths `tl/`. Los `.rpyc` no se leen.
Por eso el SDK generó las **316 cadenas de `renpy/common`** y no el diálogo.

b) El motor **sí carga los `.rpyc`**: `lint` sobre la copia reporta 13 478
bloques de diálogo y 116 menús. Un `init 999 python` temporal que recorrió
`renpy.game.script.all_stmts` encontró **13 478 nodos `Say`** (13 477 con
`identifier`) y **116 `Menu`**. El AST está disponible; no hace falta
decompilar.

c) Los `.rpyc` empiezan por `RENPY RPC2` (RPC2). El índice/pickle contiene
clases del AST; el unpickler restringido de `.rpa` prohíbe clases, así que un
lector propio exigiría replicar/deserializar el AST con whitelist y tiene
riesgo alto. No se implementó.

Conclusión: **ruta A viable**: un script temporal dentro de una copia puede
volcar los nodos `Say` con su `identifier` de Ren'Py. La ruta B (lector
propio) queda descartada por riesgo. Los menús no se extraen en esta primera
versión; se avisa.

### B. Implementación

En `plugins/renpy/extractor.py`:

- `_loose_rpyc_primary()` activa la ruta solo si no hay `.rpy` suficientes y
  el contenido empaquetado no incluye `.rpy` (equivalente a `solo_rpyc` /
  `rpa_solo_rpyc`). Nunca se activa para Bloom, DEEP ni Stormside.
- `_extract_rpyc_units()` construye una copia de scripts en el workspace,
  añade `zz_linguaforge_dump.rpy`, ejecuta el SDK (`lint`) y lee un JSON con
  `Say.identifier`, texto, speaker y origen. No toca el original.
- Genera `tl_generated/<idioma>/rpyc_dump.rpy` con bloques
  `translate <idioma> <identifier>:` y comentario de origen, para que el
  inyector ya probado encuentre la unidad y escriba el target.
- Los menús detectados se cuentan y se emite un aviso; no se inventan IDs.

Resultado real con Norika:

```
unidades: 13793
kinds: string=316, dialogue=13477
aviso: rpyc: 116 menús detectados; solo se extraen nodos Say
```

Los 316 strings de motor se conservan desde la extracción normal; los 13 477
diálogos vienen del AST. La inyección usa IDs como `<label_hash>#0`.

### Tabla actualizada

| Juego | Etiqueta doctor | Soporte actual |
| --- | --- | --- |
| BloomAgain | directo | soportado |
| DEEP_VAULT | rpa_con_rpy | soportado |
| Summertime Saga | rpa_solo_rpyc | no soportado: módulo propio (`saga`) |
| Stormside | rpa_con_rpy | estructural; runtime `box_wrap` |
| Norika's Case | solo_rpyc | **parcial**: diálogo vía AST; menús no |

### Tests

- `_loose_rpyc_primary` para `.rpyc` suelto y exclusión cuando el `.rpa`
  contiene `.rpy`.
- Volcado AST simulado: unidad `Say` con ID, archivo `rpyc_dump.rpy` e
  inyección del target.
- SDK real: compila un `.rpy` a `.rpyc`, borra el `.rpy` y extrae diálogo;
  `@pytest.mark.sdk` con skip si falta SDK.
- `pytest -q -ra`: **386 passed, 3 skipped**.
- `shellcheck -x scripts/*.sh scripts/lib/*.sh`: sin avisos.

### No probado

- Traducción completa de los 13 477 diálogos de Norika y lint con todos los
  recursos; solo extracción y una inyección sintética.
- Menús y elecciones de menú desde `.rpyc`.
- Juegos `rpa_solo_rpyc` sin módulo propio; Summertime falla por `saga`.
- Abrir el juego en pantalla.

## Fase 12.1 — Validar traducción de juegos solo .rpyc y menús

### A. Validación de que el motor aplica la traducción

Proyecto temporal de Norika con la ruta `.rpyc` de 12.0. Muestra de **300
diálogos** estratificada por archivo (15 archivos), traducida con OPUS-MT
base: 300/300 con target, 22,44 s. Inyección en copia ligera `/tmp` (motor
propio + scripts): **2 archivos**.

Un `init 999 python` en la copia, con idioma activo `spanish`, resolvió los
ids de la muestra mediante `translator.lookup_translate`:

```
total: 300
resolved: 299
same: 1
missing: 0
errors: 0
```

**99,7 %** de los ids resolvió a un texto distinto del original (≥ 95 %). El
único `same` es `agnescall_a20cefa7#0`: OPUS devolvió la misma cadena que el
original. No hubo ids perdidos ni errores de resolución.

Lint con motor propio:

| momento | diálogo | menús | español | parse |
|---|---:|---:|---:|---:|
| antes | 13 478 | 116 | — | 0 |
| después | 13 478 | 116 | 13 477 bloques | 0 |

Las únicas líneas nuevas del lint después fueron el resumen de la traducción
española y el timestamp; no aparecieron avisos nuevos.

Nodos `Say` sin identificador: **1** (`game/script.rpyc`, línea 735,
`who=kaid_nvl`). Es un nodo sin `identifier` en el AST; no se puede mapear a
un bloque `translate` y queda fuera de la extracción. Con identificador:
13 477.

### B. Menús y pantallas

**Menús:** se comprobó con un fixture sintético y el SDK real que los captions
de `Menu` acaban en un bloque `translate spanish strings:` (`old`/`new`), no
en un `translate <label>`. El volcado añade los captions como unidades
`string` (198 únicos en Norika) y el inyector los consolida en
`zz_linguaforge_strings.rpy`. En Norika: 316 strings de motor + 13 477
diálogos + 198 captions = **13 991 unidades**. El archivo
`rpyc_dump.rpy` contiene solo diálogo; los captions van por la vía de strings.

**Pantallas:** los `Screen` del AST envuelven `SLScreen` de SL2; sus
`text`/`textbutton` no se exponen como nodos `Say`/`Menu` ni mediante la API
de traducción de nodos. Volcarlos exigiría recorrer SL2 y fabricar IDs de
cadena sin una vía estable; no se implementó. Queda documentado como
pendiente, no silencioso.

### Tabla corregida

| Juego | Etiqueta doctor | Soporte actual |
| --- | --- | --- |
| BloomAgain | directo | soportado |
| DEEP_VAULT | rpa_con_rpy | soportado |
| Summertime Saga | rpa_solo_rpyc | no soportado: módulo propio (`saga`) |
| Stormside | rpa_con_rpy | **soportado con `--game-engine`** (10.14/10.15); sin él, `box_wrap` |
| Norika's Case | solo_rpyc | **parcial-alto**: diálogo + menús vía AST; pantallas pendientes |

### Tests

- Muestra de 300, inyección y resolución real de IDs (299/300).
- Menús como strings e inyección en `zz_linguaforge_strings.rpy`.
- Extracción real de `.rpyc` compilado con SDK, incluyendo menú.
- Tests existentes sin cambios.
- `pytest -q -ra`: **386 passed, 3 skipped**.
- `shellcheck -x scripts/*.sh scripts/lib/*.sh`: sin avisos.

### No probado

- Traducción y lint de los 13 477 diálogos completos.
- Captions de pantallas SL2.
- `rpa_solo_rpyc` sin módulo propio; Summertime falla por `saga`.
- Abrir el juego en pantalla.

## Fase 13.0 — Diagnóstico de estrategias de extracción

### A. Diagnóstico

#### DDLC

- Tamaño: 270 MB (<2 GB); `renpy/` 8,3 MB, `lib/` 62 MB, `game/` 199 MB.
- `doctor-game`: motor **6.99.12**, veredicto `modulos_propios_sospechosos`
  (no soportado), con señal `rpa_solo_rpyc`; `scripts.rpa` contiene 35
  `.rpyc` y 0 `.rpy`.
- `singleton` está en
  `game/python-packages/singleton.py`. Ren'Py 6.99 lo busca con su importador
  de `python-packages/`; el SDK 8.5.3 falla con
  `ModuleNotFoundError: No module named 'singleton'`.
- Prueba propia con el motor del juego en copia ligera de 73 MB
  (motor + `scripts.rpa` + `python-packages`, sin el resto de assets):
  `lint` carga 10 821 nodos `Say` y 14 `Menu`, pero **0 `Say` tienen
  `identifier`**. Ren'Py 6.99 no rellena ese campo en estos `.rpyc`, así que
  no se pueden generar bloques `translate <id>` ni inyectar con el mecanismo
  probado. Además, `_build_game_copy` no copia `.py`/`python-packages`, por
  lo que `--game-engine` actual falla con `singleton` antes de llegar al AST.
- Conclusión DDLC: **ninguna estrategia actual sirve** (SDK: singleton;
  motor propio: sin identificadores).

#### Summertime Saga

- `doctor-game`: `rpa_solo_rpyc`, motor no incluido en el informe.
- `saga` vive dentro de `game/lib.rpa` (`saga/*.pyc`); no hay
  `python-packages` suelto.
- `extract --game-engine` falla con
  `ModuleNotFoundError: No module named 'saga'` y 0 unidades.

### Tabla de estrategias

| Juego | SDK recomendado | Motor del juego | Resultado |
| --- | --- | --- | --- |
| BloomAgain | sí | no probado | extracción normal |
| DEEP_VAULT | sí | no probado | extracción normal |
| Stormside | falla `box_wrap` | **sí** (`--game-engine`, 40 780 unidades) | motor propio |
| Norika's Case | sí (AST `.rpyc`) | no necesario | diálogo + menús |
| DDLC | falla `singleton` | carga, pero `Say` sin `identifier` | **ninguna** |
| Summertime Saga | falla `saga` | falla `saga` | **ninguna** |

### Parada

El motor propio de DDLC **no sirve** para la extracción traducible: no hay
`Say.identifier`, por lo que la ruta A de 12.0 no puede producir IDs válidos.
Según el criterio de la fase, se detiene aquí y no se implementa la Parte B.

### No probado

- Ruta B (lector propio de `.rpyc`) para DDLC/Summertime; descartada por
  riesgo y no implementada.
- Extracción tolerante con módulos de relleno.
- Abrir los juegos en pantalla.

## Fase 13.1 — DDLC, copia ligera y cadena de estrategias

### A. Diagnóstico

#### A.1 Nodos Translate en DDLC

En la copia ligera con el motor propio 6.99.12:

```
Translate: 10821
Translate con identifier: 10821
EndTranslate: 10821
Say: 10821
Say.identifier: 0
Say.next es Say: 0
```

Cada `Translate` tiene `block[0]` de clase `Say` y un `identifier`; ese es el
ID real en DDLC. En Norika (8.3) el ID está en `Say.identifier`, como ya usaba
12.0. La ruta con `Translate` es por tanto necesaria para DDLC.

#### A.2 Copia ligera

`_SCRIPT_SUFFIXES` solo copiaba `.rpy/.rpyc/.rpym/.rpymc/.rpa`; quedaban
fuera:

- `game/python-packages/**` (por ejemplo `singleton.py`);
- `.py/.pyc/.pyo` sueltos del juego;
- `game/lib.rpa` y otros `.rpa` sí estaban, pero el código Python embebido no;
- `lib/` y `renpy/` del motor no forman parte de `game/` (los aporta
  `--game-engine`).

Se corrigió para copiar `.py/.pyc/.pyo` y `python-packages` en la copia normal
y en la rama `.rpa`; nunca en el original.

#### A.3 SDK con copia corregida

El SDK 8.5.3, sobre una copia con `python-packages`, llega a cargar DDLC y el
volcado AST produce los mismos 10 821 `Translate` con ID. La extracción real
con SDK recomendado terminó en **11 163 unidades** (316 strings de motor,
10 821 diálogos desde `Translate`, 26 captions de menú).

#### A.4 Summertime con relleno

En una copia con un stub `saga` en `python-packages`, el motor propio llegó a
volcar el AST: **37 260 `Say`** (37 253 con ID) y **255 menus**. La copia
mínima falló después por assets ausentes (`changelog.txt`/art), pero el
volcado ya se había producido. La extracción tolerante real devolvió
**37 842 unidades** (37 164 diálogos, 678 strings; 362 captions de menú).

### B. Implementación

1. `workspace.py` copia `.py/.pyc/.pyo` y `python-packages`; la rama `.rpa`
   también copia los paquetes Python del juego.
2. El volcado AST emite unidades desde `Translate.identifier` cuando el `Say`
   no tiene `identifier`; mismo formato `id#0` y `translate <idioma> <id>:`.
3. `extract` encadena:
   - SDK recomendado;
   - si falla con módulo ausente/parseo, reintenta con una copia del motor del
     juego (`aviso: Reintentando con el motor del juego en una copia`);
   - si todo falla, `_GameIncompatibleError` código **9** con la lista de
     estrategias.
4. `--tolerant-imports`: crea stubs en la copia de extracción para los
   módulos que el motor reporte como ausentes (incluido `saga`/`saga.pref`),
   los reporta y avisa de posible parcialidad. Nunca toca el original.
5. DDLC: muestra de **300** diálogos traducida e inyectada; con el motor
   propio y `spanish` activo, **300/300** IDs resuelven a texto distinto del
   original, 0 errores.

### Tabla de soporte

| Juego | Estrategia | Soporte |
| --- | --- | --- |
| BloomAgain | SDK recomendado | soportado |
| DEEP_VAULT | SDK recomendado | soportado |
| Stormside | motor del juego (`--game-engine` / cadena) | soportado |
| Norika's Case | SDK + AST `.rpyc` | diálogo + menús; pantallas pendientes |
| DDLC | SDK + copia con `python-packages` + `Translate` | **soportado para extracción**; 300/300 muestra |
| Summertime Saga | SDK/motor con `--tolerant-imports` | **parcial**: AST 37 842; runtime no validado |

### Tests

- SDK falso que falla por módulo y motor falso que funciona → reintento.
- Ambos fallan → código 9 con estrategias una vez.
- IDs desde `Translate`.
- Copia con `python-packages`.
- Stubs de relleno solo en la copia y hash del original intacto.
- `pytest -q -ra`: **390 passed, 3 skipped**.
- `shellcheck -x scripts/*.sh scripts/lib/*.sh`: sin avisos.

### No probado

- Traducción completa e inyección de DDLC/Summertime.
- Lint con todos los assets; la copia mínima de Summertime falla por
  `changelog.txt`/art aunque el AST se genera.
- Abrir los juegos en pantalla.

## Fase 13.2 — Extracción tolerante en la ventana, DDLC completo y glifos

### A. Diagnóstico

#### A.1 DDLC completo

Proyecto temporal con el juego original en solo lectura (270 MB):

```
unidades: 11163 (10821 diálogos + 342 strings)
traducción OPUS-MT base: 11163 con target, 0 pendientes
tiempo: 133,5 s; RSS máximo del proceso: 442,2 MB
inyección en copia ligera: 3 archivos generados
```

Comprobación con el motor propio 6.99.12 y `spanish` activo sobre los
**10.821** diálogos:

```
total: 10821
resuelven a texto distinto: 10013 (92,5 %)
quedan igual que el original: 808 (7,5 %)
sin texto / errores: 0 / 0
```

Causa de las 808: la salida de OPUS-MT era idéntica al original. Por forma:

```
solo puntuación: 218
una sola palabra: 576
varias palabras: 14
longitud <= 5 caracteres: 473
```

También quedaron idénticos 48 strings (no forman parte del diálogo). No hay
unidades pendientes, targets vacíos, placeholders perdidos ni caracteres
sobrantes (`[]{}%`): 0 en cada caso. No se corrigió código de traducción porque
no hay un defecto acotado que arreglar; es comportamiento del proveedor.

El `lint` completo de esa copia termina después con
`AttributeError: 'module' object has no attribute 'pure'` en
`renpy/common/00definitions.rpy` del motor 6.99.12. La comprobación se ejecuta
en `init 999` antes de ese fallo; el fallo es del lint del motor antiguo, no de
la inyección.

#### A.2 Glifos

Herramienta: `fc-query` (fontconfig, ya instalada) para el inventario inicial y
un lector propio de la tabla `cmap` para el informe. No se añadió ninguna
dependencia. Caracteres comprobados:
`á é í ó ú ü ñ ¿ ¡ Á É Í Ó Ú Ü Ñ`.

Inventario (fuentes sueltas y dentro de `.rpa`):

| Juego | Fuentes | No cubren español |
| --- | --- | --- |
| DDLC | 12 (11 ttf, 1 otf) | `F25_Bank_Printer.ttf` (¡), `y3.ttf` (todos) |
| BloomAgain | 60 | `LINESeedSans_Rg.ttf`, `NotoSansMyanmar-*.ttf` (9), `NotoColorEmoji-Regular.ttf`, `Symbola*.ttf` (mayúsculas acentuadas), `handwritting.ttf`, `poetry.ttf` |
| DEEP_VAULT | 6 | `IrinaC_Regular.otf` (¿ ¡) |
| Stormside | 14 | `TeleSys.ttf` (todos salvo ¿ ¡), `NotoEmoji-Regular.ttf`, `SunnyRegular-K7jmW.ttf` |
| Norika's Case | 10 | `18068.ttf` (ñ ¿ ¡ Ñ), `Zametka_Parletter.otf` (todos) |
| Summertime Saga | 4 | `sourcehansans-mvps.otf` (todos) |

Uso en el guion (solo nombres de fuente):

- DDLC: `y3.ttf` y `F25_Bank_Printer.ttf` aparecen como `gui.font`/`gui.fonth`;
  afectarían a texto de interfaz que use esos estilos.
- BloomAgain: `LINESeedSans_Rg.ttf`, `NotoSansMyanmar-Regular.ttf`, `Symbola.ttf`
  y `handwritting.ttf` están referenciadas en el AST; `handwritting.ttf` también
  en etiquetas `{font=...}`.
- Stormside: `TeleSys.ttf` en definiciones de estilo; `NotoEmoji-Regular.ttf` en
  etiquetas `{font=...}` (contexto de emoji).
- Norika's Case: `Zametka_Parletter.otf` aparece 90 veces como `font`/`fontr`.
- DEEP_VAULT: las fuentes referenciadas (`DINCondensed-Light.ttf`, `coll_f.ttf`)
  cubren todo; `IrinaC_Regular.otf` no está referenciada.
- Summertime: las fuentes referenciadas cubren todo; `sourcehansans-mvps.otf`
  no está referenciada.

Aviso: varias de las que faltan son fuentes de reserva para otros alfabetos o
emoji; el informe las lista igualmente para que la decisión sea explícita.

#### A.3 Summertime

`doctor-game` no da una estimación numérica de unidades: solo cuenta `.rpyc`
(362 en `game/src.rpa`) y emite `rpa_solo_rpyc (parcial)`. La extracción
tolerante real da **37.842** unidades (37.164 diálogos + 678 strings; 362
captions de menú). En el diagnóstico AST eran 37.260 `Say` (37.253 con ID) y
255 menús. La cifra es coherente: ~104,5 unidades por `.rpyc`, y la diferencia
sale de deduplicar IDs y sumar strings/menús. Tiempo de extracción: 7,1 s;
RSS máximo 180,7 MB.

#### A.4 Ventana ante el código 9

Antes de esta fase, el diálogo de error de código 9 solo mostraba el motivo y
un botón «Cerrar»; no ofrecía `--tolerant-imports`. Tampoco se propagaba el
modo tolerante por el flujo headless.

### B. Implementación

1. **Ventana**: `lf_gui_core.build_env` propaga `LF_TOLERANT_IMPORTS`;
   `linguaforge_gui.sh` añade `--tolerant-imports` y anuncia
   «Extracción tolerante: puede ser parcial». En código 9, si el motivo
   contiene «módulos propios» o «No module named» y no se intentó ya, el
   diálogo ofrece «Reintentar con extracción tolerante». Nunca es automático y
   no se ofrece por segunda vez. El resumen final lista los módulos
   sustituidos.
2. **Glifos**: `doctor-game` incluye «Fuentes que no cubren el español» con
   nombre, ubicación y caracteres que faltan. Cubre fuentes sueltas y dentro de
   `.rpa`, TTF/OTF/TTC, formatos `cmap` 0, 4, 6 y 12. Si una fuente no se puede
   leer, se marca como no legible y el informe sigue. No se modifica ninguna
   fuente.
3. **DDLC**: no se cambió la traducción; las 808 coincidencias son salida
   idéntica de OPUS-MT y no hay pendientes ni marcadores alterados.
4. **Sin cambios** en el comportamiento de BloomAgain, DEEP_VAULT, Stormside ni
   Norika's Case; sus pruebas específicas siguen igual.

### Tabla de soporte

| Juego | Estrategia | Soporte |
| --- | --- | --- |
| BloomAgain | SDK recomendado | soportado |
| DEEP_VAULT | SDK recomendado | soportado |
| Stormside | motor del juego (`--game-engine` / cadena) | soportado; 40 780 unidades |
| Norika's Case | SDK + AST `.rpyc` | diálogo + menús; pantallas pendientes |
| DDLC | SDK + copia con `python-packages` + `Translate` | **extracción completa**; 10 821/10 821 IDs con texto, 10 013 distintos |
| Summertime Saga | `--tolerant-imports` (ventana o CLI) | **parcial**: 37 842 unidades; runtime no validado |

### Tests

- Cobertura de fuentes: `cmap` 4 y 12, TTC, fuente ilegible, fuentes en `.rpa`.
- Informe `doctor-game` con fuentes que faltan y sección renderizada.
- `LF_TOLERANT_IMPORTS` en el entorno y `--tolerant-imports` en el flujo
  headless.
- Detección de «módulos propios»/`No module named` para ofrecer el reintento.
- `pytest -q -ra`: **399 passed, 3 skipped**.
- `shellcheck -x scripts/*.sh scripts/lib/*.sh`: sin avisos.

### No probado

- Pulsar el botón de reintento en una pantalla real (no hay `xvfb-run`); la
  lógica y el flujo headless sí están cubiertos.
- Traducción e inyección completas de Summertime, y `lint` con todos sus
  assets.
- Abrir DDLC o Summertime en pantalla.

## Fase 13.3 — Compatibilidad de motores antiguos y respaldo de fuentes

### A. Diagnóstico

#### A.1 `renpy.pure` y API de la inyección

Copias ligeras, solo lectura del original:

| Juego | Motor | Lint sin inyectar | Lint tras inyectar |
| --- | --- | --- | --- |
| DDLC | 6.99.12.4 | 0 | 0 |
| Stormside | 7.5.3 | 0 | 0 |

El fallo `AttributeError: 'module' object has no attribute 'pure'` de la Fase
13.2 **no lo provoca la inyección**. Se reproduce en la copia **sin inyectar**
si un `init 999 python` hace `renpy.game.preferences.language = "spanish"`:
el motor 6.99 llega a `renpy/common/00definitions.rpy:383` antes de que
`renpy.pure` esté disponible. Sin ese cambio de idioma en `init`, el lint
pasa. La comprobación de 13.2 era un archivo temporal de diagnóstico, no un
archivo de LinguaForge.

Los archivos generados revisados son:

- `tl/<idioma>/common.rpy`;
- `tl/<idioma>/rpyc_dump.rpy`;
- `tl/<idioma>/zz_linguaforge_strings.rpy`;
- `tl/<idioma>/zz_linguaforge_fonts.rpy` (nuevo en esta fase);
- `zz_linguaforge_language.rpy`, solo si se fuerza el idioma.

Solo usan `translate`, `old`, `new`, `define config.default_language` y
`init 1500 python`. No hay `renpy.pure`, decoradores nuevos ni sintaxis nueva.
El único `renpy.pure` encontrado está en el motor del juego
(`renpy/common/00definitions.rpy:383`), no en lo generado.

#### A.2 Mecanismo de fuentes

`FontGroup` existe en los cuatro motores:

| Motor | `FontGroup` | `add(font, None, None)` | `config.font_name_map` |
| --- | --- | --- | --- |
| 6.99.12.4 | sí | no | no |
| 7.5.3 | sí | sí | no |
| 8.3.2 | sí | sí | sí |
| 8.5.3 | sí | sí | sí |

En 6.99 solo hay rangos `(font, start, end)` y gana el primer rango. Desde 7.5
se puede declarar una fuente por defecto con `add(font, None, None)`. Desde
8.3, `font_name_map` permite resolver un nombre de fuente a un `FontGroup`
también en etiquetas `{font=...}`; 6.99 y 7.5 no tienen ese mapa.

`config.font_replacement_map` es distinto: mapea la tupla
`(fuente, negrita, cursiva)` a otra tupla completa y se aplica en `get_font`.
No permite elegir fuente por carácter; solo sustituye la fuente entera. Por
eso no sirve para un respaldo por glifo sin cambiar todo el estilo.

`renpy/common/DejaVuSans.ttf` está en los cuatro motores, con el mismo tamaño
(756 072 bytes) y cobertura completa de
`á é í ó ú ü ñ ¿ ¡ Á É Í Ó Ú Ü Ñ`.

#### A.3 Dónde se usa cada fuente problemática

| Juego | Fuente | Contexto | Texto afectado |
| --- | --- | --- | --- |
| DDLC | `F25_Bank_Printer.ttf` (falta ¡) | `style.console_text` | consola de desarrollo, no diálogo normal |
| DDLC | `y3.ttf` (faltan todos) | `style.yuri_text_3` | solo el texto que usa ese estilo concreto |
| BloomAgain | `handwritting.ttf` (faltan todos) | etiquetas `{font=...}` | solo los tramos etiquetados |
| BloomAgain | `LINESeedSans_Rg.ttf`, `NotoSansMyanmar-Regular.ttf` (faltan todos), `Symbola.ttf` (mayúsculas acentuadas) | referencias del AST | texto que use esos estilos |
| DEEP_VAULT | `IrinaC_Regular.otf` (faltan ¿ ¡) | no referenciada | ninguno |
| Stormside | `TeleSys.ttf` (faltan acentos y mayúsculas) | `Character Dev`, `who_font` | el nombre mostrado por ese personaje |
| Stormside | `NotoEmoji-Regular.ttf` (faltan todos) | etiquetas `{font=...}` | solo emoji; motor 7.5 sin alias |
| Norika's Case | `Zametka_Parletter.otf` (faltan todos) | etiquetas `{font=...}` | los tramos etiquetados (90 referencias) |
| Norika's Case | `18068.ttf` (faltan ñ ¿ ¡ Ñ) | no referenciada | ninguno |
| Summertime Saga | `sourcehansans-mvps.otf` (faltan todos) | no referenciada | ninguno |

DDLC no tiene etiquetas `{font=...}`. Stormside usa `NotoEmoji` en etiquetas
inline; en 7.5 no se puede envolver por carácter sin tocar la fuente, así que
se avisa y se deja intacta.

#### A.4 Solución propuesta

Sí hay una forma segura para estilos y `Character`: `FontGroup` con la fuente
original para todo y `DejaVuSans.ttf` solo para los caracteres españoles que
faltan. Se puede aplicar en 6.99, 7.5, 8.3 y 8.5; en 6.99 se usa el rango
`0..0x10FFFF` para la fuente original porque no existe el valor por defecto.
Para `{font=...}` se usa `config.font_name_map` en 8.3+; en 6.99/7.5 se omite
con aviso, sin modificar fuentes. No hace falta detenerse en A.

### B. Implementación

1. **Compatibilidad:** no se encontró API inexistente en lo generado; no se
   cambió el formato de inyección. La cadena de bloques `translate` y los
   `old`/`new` siguen siendo válidos en 6.99 y 7.5.
2. **Respaldo de fuentes:** el inyector genera
   `tl/<idioma>/zz_linguaforge_fonts.rpy` solo en el idioma traducido. El
   archivo:
   - detecta fuentes sueltas y dentro de `.rpa`;
   - solo envuelve fuentes problemáticas **referenciadas** en `.rpy`/`.rpyc`;
   - crea un `FontGroup` por fuente, con `DejaVuSans.ttf` para los caracteres
     que faltan y la fuente original para el resto;
   - aplica el grupo a estilos y a `who_args`/`what_args` de `Character`;
   - en 8.3+ registra alias en `config.font_name_map` para `{font=...}`;
   - se ejecuta en `init 1500` y en `config.start_callbacks`, con
     `renpy.style.rebuild()` si hubo cambios;
   - no modifica ni sustituye ningún archivo de fuente.
3. **Avisos:** se informa de cada fuente envuelta y de los caracteres que
   faltan. Si una fuente no cubre 10 o más de los 14 caracteres, se avisa de
   que el aspecto del texto cambiará. Si no hay `DejaVuSans.ttf` completa, no
   se genera el archivo y se avisa. Si una fuente solo aparece en
   `{font=...}` con motor < 8.3, se avisa de que no se puede envolver.
4. **Opción:** `[engine.renpy] font_fallback = false` desactiva la generación.
5. **DDLC:** el lint de línea base y el posterior coinciden (ambos 0), así que
   DDLC pasa a soportado para extracción e inyección.
6. **Sin cambios** en las pruebas específicas de BloomAgain, DEEP_VAULT,
   Stormside y Norika's Case.

### Verificación con motores propios

- DDLC 6.99.12: lint sin inyectar 0; con inyección y respaldo 0. En ejecución
  real, `style.yuri_text_3` es un `FontGroup` que manda los 14 caracteres a
  `DejaVuSans.ttf`; `style.console_text` usa `F25` para los acentos y
  `DejaVuSans.ttf` solo para `¡`.
- Norika 8.3.2: lint sin inyectar 0; con inyección y respaldo 0. Los alias de
  `Zametka_Parletter.otf` en `config.font_name_map` son `FontGroup` y mandan
  los caracteres españoles a `DejaVuSans.ttf`.
- Stormside 7.5.3: lint sin inyectar 0; con inyección y respaldo 0. El
  `who_args["font"]` del personaje `Dev` es un `FontGroup` con `TeleSys` y
  `DejaVuSans.ttf`.

### Tabla de soporte

| Juego | Estrategia | Soporte |
| --- | --- | --- |
| BloomAgain | SDK recomendado | soportado |
| DEEP_VAULT | SDK recomendado | soportado |
| Stormside | motor del juego (`--game-engine` / cadena) | soportado; 40 780 unidades |
| Norika's Case | SDK + AST `.rpyc` | diálogo + menús; pantallas pendientes |
| DDLC | SDK + copia con `python-packages` + `Translate` + `FontGroup` | **soportado**; lint base/post 0; 10 821/10 821 IDs |
| Summertime Saga | `--tolerant-imports` (ventana o CLI) | parcial; 37 842 unidades; runtime no validado |

### Tests

- Generación de `FontGroup` para fuente usada, fuente no usada y opción
  desactivada.
- Respaldo incompleto: no se genera archivo.
- `init` compatible con 6.99 (`0x10FFFF`) y 7.5 (`None`).
- Alias `font_name_map` en 8.3+; aviso en 7.5 para `{font=...}`.
- Fuente que no cubre casi nada marcada para aviso.
- El archivo generado se publica en `tl/<idioma>/`.
- `pytest -q -ra`: **408 passed, 3 skipped**.
- `shellcheck -x scripts/*.sh scripts/lib/*.sh`: sin avisos.

### No probado

- Abrir los juegos en pantalla y comprobar visualmente el cambio de glifos.
- `{font=...}` con fuente problemática en motores < 8.3 (Stormside/NotoEmoji):
  se avisa y no se envuelve.
- Traducción e inyección completas de Summertime y lint con todos sus assets.

## Fase 13.4 — Diagnóstico de cadenas de pantalla en juegos solo `.rpyc`

### A. Diagnóstico

#### A.1 Qué escanea el motor

`renpy/translation/scanstrings.py` combina dos fuentes:

1. `translator.additional_strings[filename]`, rellenado al cargar el AST;
2. `renpy.lexer.list_logical_lines(filename)` con `STRING_RE`, que busca
   llamadas `_(...)`, `__(...)`, `___(...)` y `_p(...)` en el **texto fuente**.

`renpy.translation.generation.translate_list_files()` solo acepta `.rpy`,
`.rpym` y `_ren.py`; descarta `tl/` y exige que el archivo exista. Los `.rpyc`
no entran. `write_strings()` filtra por prioridad y, opcionalmente, por
`common_only`; el comando `translate` usa `common_only=False` por defecto, pero
en un juego `.rpyc`-only no hay archivos de guion que escanear: solo quedan los
`.rpy`/`.rpym` de `renpy/common`. Por eso la extracción anterior solo veía las
cadenas de `renpy/common` (316 con el SDK 8.5), no las pantallas.

`additional_strings` tampoco aporta pantallas:

- 6.99: solo añade los captions de `Menu`;
- 8.3: añade `Menu` y `UserStatement` con `translation_strings`;
- 8.5: generaliza a `Node.get_translation_strings()`, pero `Screen` y los
  nodos SL2 no lo implementan; solo `Menu` y `UserStatement` devuelven algo.

El regex del escáner solo ve `_()` en fuente. Los literales de `text`/
`textbutton` sin `_()` no se recogen ni siquiera cuando existe el `.rpy`.

#### A.2 Recuentos en copias ligeras

Copia DDLC 6.99.12 (73 MB) y Norika 8.3.2 (100 MB), con un `init python`
temporal en la copia. Comparación por SHA-256 con las unidades `string`
actuales:

| Juego | `translate_list_files` | `scan()` | Ya cubiertas | Nuevas | `additional_strings` | Pantallas |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| DDLC | 71 (45 `.rpy`, 26 `.rpym`) | 190 | 118 | 72 | 48, todas cubiertas | 43 nodos, 0 cadenas |
| Norika | 89 (59 `.rpy`, 27 `.rpym`, 3 `.py`) | 382 | 299 | 83 | 289, todas cubiertas | 139 nodos, 0 cadenas |

Las 72/83 cadenas nuevas son `_()` de `renpy/common` que no estaban en la
extracción hecha con el SDK 8.5; no son de pantallas. Las 48/289 de
`additional_strings` son captions de menú ya presentes en las unidades
(captions o el mismo texto en diálogo). `UserStatement.translation_strings`
devolvió 0 cadenas en ambos juegos.

`scan()` devolvió 190/382 cadenas; el filtro `common_only` no fue la causa
(se ejecutó con `False` y prioridad 0..9999). El límite está en
`translate_list_files()` y en la ausencia de `.rpy`.

El proceso de `lint` de estas copias terminó con errores del motor
(`renpy.pure` en 6.99, `renpy.music` en 8.3), pero el script de diagnóstico ya
había escrito los recuentos. El escáner en sí existe y se ejecutó; el fallo es
del entorno de lint de la copia mínima.

#### A.3 Aplicación de `translate strings`

Se añadió en las copias un bloque sintético:

```
translate spanish strings:
    old "LF_PROBE_SCREEN_STRING"
    new "LF_PROBE_SCREEN_STRING_ES"
```

y se llamó a `renpy.translation.translate_string` con `language="spanish"`.
En DDLC y Norika devolvió el valor distinto del original (`changed=True`), así
que la vía `old/new` funciona. No hay ninguna cadena de pantalla extraída por
el escáner que se pueda inyectar por esta vía.

#### A.4 Conclusión

No hay una vía fiable con el escáner del motor para las pantallas de juegos
solo `.rpyc`:

- el escáner trabaja sobre archivos `.rpy`, no sobre el AST de pantallas;
- `additional_strings` no incluye `Screen`/SL2;
- los literales de `text`/`textbutton` sin `_()` no se recogen ni con fuente;
- para `.rpyc` no hay fuente que escanear.

Se detiene la fase tras A. No se toca `src/`, no se añade el informe de
cobertura de `doctor-game` y no se implementa la extracción de pantallas.

### Tabla de soporte

| Juego | Estrategia | Soporte |
| --- | --- | --- |
| BloomAgain | SDK recomendado | soportado |
| DEEP_VAULT | SDK recomendado | soportado |
| Stormside | motor del juego (`--game-engine` / cadena) | soportado; 40 780 unidades |
| Norika's Case | SDK + AST `.rpyc` | diálogo + menús; **pantallas pendientes** |
| DDLC | SDK + copia con `python-packages` + `Translate` | diálogo + menús; **pantallas pendientes** |
| Summertime Saga | `--tolerant-imports` | parcial; runtime no validado |

### Tests

- No se modificó código ni pruebas en esta fase.
- `pytest -q -ra`: **408 passed, 3 skipped**.
- `shellcheck -x scripts/*.sh scripts/lib/*.sh`: sin avisos.

### No probado

- Extracción de pantallas por otra vía (no se implementó).
- Ejecución visual de las pantallas traducidas.

## Fase 13.5 — Diagnóstico de pantallas SL2 por AST

### A. Diagnóstico

#### A.1 El motor sí traduce los literales de pantalla

Se creó un fixture en `/tmp` con una pantalla que contiene `text "X"` y
`textbutton "Y"` sin `_()`, más un bloque `translate spanish strings` con esos
`old`/`new`. Se comprobó la cadena que recibe el displayable `Text`:

| Motor | `Text` creado tras fijar español | `substitute()` | `translate_string()` |
| --- | --- | --- | --- |
| 8.5.3 | sí, texto distinto | sí | sí |
| 6.99.12.4 | sí, texto distinto | sí | sí |
| 7.5.3 | sí, texto distinto | sí | sí |

`Text.set_text()` llama a `renpy.substitutions.substitute()`, y
`substitute()` llama a `translate_string()` antes de interpolar. Por tanto, un
literal de pantalla se traduce si existe `translate strings` con ese `old`; no
hace falta `_()`. La diferencia entre versiones es solo de implementación; el
resultado es el mismo.

#### A.2 Recorrido del AST de pantallas

Se intentó recorrer `renpy.ast.Screen` → `screen.screen` (`SLScreen`) en copias
ligeras de DDLC, Norika, Bloom, Stormside y DEEP_VAULT, con un `init python`
temporal. API observada:

- `SLScreen`/`SLDisplayable`/`SLIf.entries`/`SLFor.children`/`SLUse.block`
  existen con la misma forma en 6.99, 7.5, 8.3 y 8.5;
- `SLDisplayable.positional` y `.keyword` contienen expresiones `PyExpr`;
- `SLIf.entries` contiene pares `(condición, bloque)` y `SLFor`/`SLBlock`
  contienen `children`.

El problema no es la API, sino el estado del AST en tiempo de extracción:

- al cargar el juego, los nodos `Screen` existen, pero `screen.children` es una
  lista vacía;
- tras preparar/mostrar una pantalla, `screen.children` pasa a `None`;
- `const_ast` y `not_const_ast` también están vacíos o no contienen los hijos.

Recuento de nodos `Screen` encontrados y cadenas de pantalla recuperadas:

| Juego | Nodos `Screen` | Literales recuperados | No literales |
| --- | ---: | ---: | ---: |
| DDLC | 43 | 0 | 0 |
| Norika’s Case | 139 | 0 | 0 |
| BloomAgain | 79 | 0 | 0 |
| Stormside | 224 | 0 | 0 |
| DEEP_VAULT | 240 | 0 | 0 |

El motor descarta el árbol SL2 de pantallas después de compilarlo; no queda
disponible en `renpy.ast.Screen` para un recorrido tardío. Los `.rpyc` no
tienen fuente `.rpy` alternativa que escanear.

#### A.3 Conclusión

A.1 confirma que la hipótesis de traducción es correcta, pero A.2 demuestra
que no hay una vía fiable para **extraer** los literales de pantallas con el
AST cargado: el árbol ya no está. No se puede implementar el recorrido
prometido en B sin recompilar/desensamblar el `.rpyc` o usar una fuente
alternativa, y eso queda fuera de esta fase.

**Se detiene la fase tras A.** No se toca `src/`, no se añaden tests nuevos y
no se implementa el informe de cobertura de `doctor-game`.

### Tabla de soporte

| Juego | Estrategia | Soporte |
| --- | --- | --- |
| BloomAgain | SDK recomendado | soportado |
| DEEP_VAULT | SDK recomendado | soportado |
| Stormside | motor del juego (`--game-engine` / cadena) | soportado; 40 780 unidades |
| Norika's Case | SDK + AST `.rpyc` | diálogo + menús; **pantallas pendientes** |
| DDLC | SDK + copia con `python-packages` + `Translate` | diálogo + menús; **pantallas pendientes** |
| Summertime Saga | `--tolerant-imports` | parcial; runtime no validado |

### Tests

- No se modificó código ni pruebas en esta fase.
- `pytest -q -ra`: **408 passed, 3 skipped**.
- `shellcheck -x scripts/*.sh scripts/lib/*.sh`: sin avisos.

### No probado

- Extracción de pantallas por una vía alternativa (desensamblado/recompilación).
- Render visual de las pantallas con los literales traducidos.

## Fase 13.6 — Diagnóstico de captura de pantallas SL2

### A. Diagnóstico

#### A.1 Ciclo de vida de `SLScreen.children`

En 6.99, 7.5, 8.3 y 8.5 el parser rellena `SLScreen.children`; el nodo
`renpy.ast.Screen` conserva la referencia a `screen.screen`. Sin embargo, en
las copias de extracción:

- `init 999 python`: `children` es una lista vacía;
- `init -1000 python`: sigue vacía;
- tras mostrar/preparar una pantalla: `children` pasa a `None`;
- `const_ast`/`not_const_ast` no contienen los hijos.

El árbol se libera al compilar/definir la pantalla; no queda disponible para
un recorrido tardío.

#### A.2 Puntos de captura probados

| Punto | Resultado |
| --- | --- |
| `init 999` / `init -1000` | 0 literales |
| gancho en `renpy.ast.Screen.execute` antes de `define` | 0 literales |
| `SLScreen.define` / `define_screen` | no hay hijos que recorrer |
| `SLScreen.analyze_screen` / `prepare_screen` | no se invoca en `lint`; tras invocarlo, los hijos siguen vacíos |
| re-parseo de `.rpy` con `renpy.parser.parse` | devuelve `Init`/`Label`/`Return`, sin nodos `Screen` utilizables en esta prueba |

Nodos `Screen` vistos y literales recuperados:

| Juego | Nodos `Screen` | Literales recuperados |
| --- | ---: | ---: |
| DDLC | 43 | 0 |
| Norika’s Case | 139 | 0 |
| BloomAgain | 79 | 0 |
| Stormside | 224 | 0 |
| DEEP_VAULT | 240 | 0 |

#### A.3 Conclusión

Ningún punto de captura probado conserva el árbol SL2 con los literales. El
re-parseo no produjo nodos `Screen` utilizables en la prueba. Por tanto no hay
una vía fiable para implementar B; se detiene la fase tras A.

No se toca `src/`, no se añaden unidades ni el informe de cobertura de
`doctor-game`.

### Tabla de soporte

| Juego | Estrategia | Soporte |
| --- | --- | --- |
| BloomAgain | SDK recomendado | soportado |
| DEEP_VAULT | SDK recomendado | soportado |
| Stormside | motor del juego (`--game-engine` / cadena) | soportado; 40 780 unidades |
| Norika's Case | SDK + AST `.rpyc` | diálogo + menús; **pantallas pendientes** |
| DDLC | SDK + copia con `python-packages` + `Translate` | diálogo + menús; **pantallas pendientes** |
| Summertime Saga | `--tolerant-imports` | parcial; runtime no validado |

### Tests

- No se modificó código ni pruebas en esta fase.
- `pytest -q -ra`: **408 passed, 3 skipped**.
- `shellcheck -x scripts/*.sh scripts/lib/*.sh`: sin avisos.

### No probado

- Una captura dentro del parser, antes de que se libere el árbol.
- Re-parseo con un contexto de parser distinto.
- Render visual de pantallas con literales traducidos.

## Fase 14.0 — Modo de captura de textos sin traducir

### A. Diagnóstico

#### A.1 Punto de enganche

En 6.99, 7.5, 8.3 y 8.5, `renpy.substitutions.substitute()` llama a
`renpy.translation.translate_string()` por **atributo en tiempo de llamada**.
También existen las referencias:

- `renpy.exports.translate_string`, alias importado al cargar el módulo;
- `renpy.minstore.__`, importado como alias (no pasa por el atributo);
- `renpy.translate_string` cuando el motor lo expone.

El envoltorio se instala sobre `renpy.translation.translate_string` y, si
existen, sobre `renpy.exports.translate_string` y `renpy.translate_string`.
Así pasa por él el texto de pantallas (`Text` → `substitute`), `_()` cuando
llega a `Text`, y el texto de código que use `renpy.translate_string`. Las
llamadas internas que usan el alias importado `__` no se capturan, pero no son
la vía de los literales de pantalla.

#### A.2 Prueba del envoltorio

Fixture sintético con `CAPTURE_HIT` (con traducción) y `CAPTURE_MISSING` (sin
traducción), ejecutado en 6.99.12.4, 7.5.3 y 8.5.3:

| Motor | Capturadas | `CAPTURE_HIT` distinto | `CAPTURE_MISSING` intacto | Alias `exports` |
| --- | ---: | --- | --- | --- |
| 6.99.12.4 | 3 | sí | sí | sí |
| 7.5.3 | 3 | sí | sí | sí |
| 8.5.3 | 3 | sí | sí | sí |

El resultado devuelto por el envoltorio es siempre el original.

#### A.3 Diálogo ya traducido

Los nodos `Translate` entregan el texto ya traducido y también pueden pasar por
`translate_string`, generando ruido. `harvest` descarta las cadenas que
coinciden con un `new` conocido de las unidades o de las `tl` del juego,
además de las que ya son `old` o están extraídas.

#### A.4 Almacenamiento

La captura se guarda en `game/zz_linguaforge_capture.json` dentro de la copia
jugable. El envoltorio escribe un JSON temporal y lo renombra; el volcado se
hace en callbacks periódicos, de interacción, de salida y de fin de proceso
según estén disponibles. Compatible con Python 2.7 y 3.

### B. Implementación

1. `inject --capture` genera `game/zz_linguaforge_capture.rpy`; está apagado
   por defecto y nunca escribe en el original. La ventana tiene la casilla
   «Modo de captura» y el flujo headless usa `LF_CAPTURE=1`.
2. `linguaforge harvest <proyecto> --from <captura.json>` lee, filtra y añade
   unidades `string` con origen `capture`, y las traduce con el pipeline.
3. Filtros: vacías, espacios, solo números/puntuación, solo etiquetas,
   duplicadas, ya extraídas, ya traducidas y presentes en `tl`. Se conservan
   `[var]` y `{tag}`.
4. La inyección publica las nuevas en `zz_linguaforge_strings.rpy` sin
   duplicar `old`. Importar dos veces no duplica unidades.
5. En la ventana, «Importar captura» ejecuta `harvest`; el botón y la casilla
   no se probaron con `xvfb`, pero sí la lógica y el flujo headless.

### Validación

DDLC 6.99.12 y Stormside 7.5.3, copias ligeras con una pantalla sintética:

```
captura leídas: 1; filtradas: ninguna; nuevas: 1; traducidas: 1
segunda pasada: translated=true
lint antes: 0; lint después: 0
```

### Tabla de soporte

| Juego | Estrategia | Soporte |
| --- | --- | --- |
| BloomAgain | SDK recomendado | soportado |
| DEEP_VAULT | SDK recomendado | soportado |
| Stormside | motor del juego (`--game-engine` / cadena) | soportado; captura disponible |
| Norika's Case | SDK + AST `.rpyc` | diálogo + menús; **pantallas por captura** |
| DDLC | SDK + copia con `python-packages` + `Translate` | diálogo + menús; **pantallas por captura** |
| Summertime Saga | `--tolerant-imports` | parcial; captura disponible |

### Tests

- Envoltorio sin alterar el resultado y con excepciones silenciadas.
- Filtros de `harvest`, `[var]`/`{tag}`, deduplicación contra `tl` e
  idempotencia.
- `inject --capture` solo en la copia; sin `--capture` no se escribe.
- `pytest -q -ra`: **416 passed, 3 skipped**.
- `shellcheck -x scripts/*.sh scripts/lib/*.sh`: sin avisos.

### No probado

- Jugar con pantalla real y abrir todos los menús.
- Capturar textos construidos por código sin `translate_string`, texto dentro
  de imágenes o argumentos no literales.
- El botón «Importar captura» con `xvfb`; sí el comando y el flujo headless.

## Fase 14.1 — Verificación final no bloqueante

### A. Diagnóstico

La verificación se ejecutaba como:

```sh
run_stage 95 "Etapa 5 de 5: verificando" "$SDK/renpy.sh" "$COPY" lint
create_wrapper
KEEP_COPY=1
```

`run_stage` llamaba a `handle_error "$rc"` con el código del lint. Para
`ModuleNotFoundError: No module named 'saga'`, `handle_error` aplicaba
`sdk_module_hint`, convertía el código a 9 y terminaba. En ese momento
`KEEP_COPY` todavía era 0, así que `cleanup` ejecutaba
`remove_created_copy`: la copia —con `tl/` ya inyectado— se borraba. Como
`create_wrapper` iba después del lint, tampoco existía `jugar_es.sh`. El
mensaje salía por la ruta de error 9, no por el flujo de éxito; el detalle
técnico podía quedar como traceback sin la explicación esperada.

### B. Corrección

1. `KEEP_COPY=1` se activa inmediatamente después de que la inyección
   termina, antes de la verificación. Un fallo posterior ya no borra la copia.
2. La verificación usa `run_monitored`, no `run_stage`, y clasifica el fallo:
   - error de parseo en `zz_linguaforge_*` o `tl/<idioma>/` → sigue siendo
     error y no se crea `jugar_es.sh`;
   - `No module named` / `ModuleNotFoundError` → «Terminado con avisos» con
     el mensaje de módulos propios;
   - extracción tolerante → «Terminado con avisos»;
   - assets ausentes (`Could not find`, `FileNotFoundError`, etc.) →
     «Terminado con avisos».
3. En los casos no concluyentes se crea `jugar_es.sh`, se conserva la copia y
   se sale con **código 0 + `WARN`**. No se añade un código nuevo; los
   códigos 7, 8, 9, 10 y 130 conservan su significado.
4. El aviso se emite una sola vez. El detalle técnico queda en el log y el
   mensaje final es estable.
5. La ventana interpreta `WARN`, muestra «Terminado con avisos» y ofrece abrir
   el juego.

### Tests

- Lint falso con `No module named` tras inyección correcta: código 0, `WARN`
  una vez, `jugar_es.sh` presente y `tl/` conservado.
- Lint falso con `ParseError` en un archivo inyectado: sigue siendo error;
  la copia se conserva y no se crea `jugar_es.sh`.
- Flujos de Bloom, DEEP_VAULT, Stormside, Norika y DDLC sin cambios.
- `pytest -q -ra`: **418 passed, 3 skipped**.
- `shellcheck -x scripts/*.sh scripts/lib/*.sh`: sin avisos.

### No probado

- Reproducir el flujo real de Summertime con todos sus assets; el caso se
  cubrió con SDK falso y con el diagnóstico del código.
- Abrir la ventana Tk con `xvfb` para ver el estado «Terminado con avisos».

## Fase 14.2 — Escape correcto y validación estática de cadenas

### A. Diagnóstico

#### A.1 Summertime

El `zz_linguaforge_strings.rpy` de la copia tenía **678** `old` y **678**
`new`. Una única línea `old` (la 979) no era un literal válido: el texto de
origen contenía un salto de línea real y `_quote_old` lo escribía entre
comillas sin escaparlo. La línea 980 era la continuación física del literal;
la 981 contenía el `new`, que quedaba como `new` sin `old` para el parser.

Por tipo de carácter en las unidades de Summertime:

| Campo | `\n` | `\t` | `\r` | `\\` | `"` |
| --- | ---: | ---: | ---: | ---: | ---: |
| source | 27 | 0 | 0 | 8 | 117 |
| target | 27 | 0 | 0 | 8 | 107 |

De los 27 `source` con salto, **1 era `string`** y 26 diálogo; el `string` era
el que llegaba a `zz_linguaforge_strings.rpy`. No había tabuladores ni
retornos de carro en las unidades.

#### A.2 DDLC y Norika

- DDLC: 11 163 unidades; 1 diálogo con `\n` (no entraba en el archivo de
  strings), 8 con `\\`; el `zz_linguaforge_strings.rpy` de 342 `old`/`new`
  era válido.
- Norika: 13 991 unidades; 8 con `\\`; sin `\n`, `\t` ni `\r`; sin errores de
  literal.
- Bloom: 7 025 unidades; sin controles, pero 94 `\\` y 83 `"` en source.
- DEEP_VAULT: 27 745 unidades; 22 `\\` y 1 `"`; sin controles.
- Stormside: 40 780 unidades; 512 `\\` y 304 `"`; sin controles.

Los `old` con `"` o `\\` no producían el fallo de Summertime, pero
`_quote_old` tampoco los escapaba; quedaban a merced de la sintaxis.

#### A.3 Por qué no lo detectó la validación

`_quote_old` solo envolvía el valor entre comillas. `_quote_target` escapaba
`\\`, `"`, `\r` y `\n`, pero no `\t` ni otros controles. La única validación
existente, `_validate_dialogue_outputs`, solo comprobaba que no quedaran
bloques `strings:`/`old` en los archivos de diálogo. El lint del SDK no llegó
a leer el archivo: se detuvo antes en `No module named 'saga'`.

### B. Corrección

1. `quote_renpy_literal()` es el escritor único:
   - escapa `\\`, `"`, `\n`, `\r`, `\t` y cualquier control C0/`0x7f` como
     `\xNN`;
   - rechaza NUL y texto no UTF-8 con el error interno existente;
   - para textos sin caracteres especiales produce exactamente el mismo
     literal que antes.
2. `_quote_old`, `_quote_target` y `_serialize_target` usan ese escritor.
3. `_validate_generated_literals()` se ejecuta siempre en `_build_outputs`,
   antes de publicar:
   - cada línea `old`/`new` debe ser un literal de una línea;
   - `old`/`new` deben ir en pareja;
   - no puede haber `old` duplicado (archivo y línea en el error);
   - `ast.literal_eval` debe devolver exactamente el `source`/`target` de la
     unidad.
   Un fallo lanza `InjectionError` (código 6 existente) sin mostrar texto y
   sin escribir en la copia.
4. Copias ya generadas se reparan sin recopiar el juego:
   ```bash
   linguaforge inject \
     --project /home/catp/proyectos/linguaforge_summertimesaga-21_0_0-wip_8194-pc \
     --game-path "/home/catp/Escritorio/juegos prueva/summertimesaga-21_0_0-wip_8194-pc_linguaforge_es" \
     --yes --overwrite
   ```
   Regenera solo la publicación `tl/<idioma>` (y los archivos propios de
   LinguaForge); no copia el juego ni toca el original.
5. La validación estática es independiente del SDK y se ejecuta aunque el lint
   final sea no concluyente.

### Verificación

- DDLC completo: inyección en copia ligera con motor propio, lint **0**.
- Norika completo: 13 991 unidades, inyección en copia ligera con motor
  propio, lint **0**.
- Summertime: `_build_outputs` del proyecto completo genera 678 `old`/678
  `new`, **0** literales inválidos.
- No se modificó el comportamiento de Bloom, DEEP_VAULT, Stormside, Norika ni
  DDLC para textos sin controles.

### Tests

- Ida y vuelta de `\n`, `\t`, `\r`, `\\`, `"`, unicode, `%`, llaves y
  corchetes.
- Salida byte a byte idéntica para textos sin controles.
- Validación estática de línea rota, duplicado, pareja incompleta e ida y
  vuelta distinta.
- Inyección de cadenas con controles y reparación de una copia con un archivo
  generado roto.
- `pytest -q -ra`: **433 passed, 3 skipped**.
- `shellcheck -x scripts/*.sh scripts/lib/*.sh`: sin avisos.

### No probado

- Reparar la copia real de Summertime (solo se validó la generación completa y
  una copia sintética).
- Arrancar Summertime con todos sus assets.

## Fase 14.4 — Importación de capturas segura

### A. Diagnóstico

#### A.1 Ubicación y momento del volcado

En 6.99 el envoltorio escribe en `renpy.config.gamedir`, que en una copia con
`jugar_es.sh` es **`<copia>/game/zz_linguaforge_capture.json`**. El archivo
de la captura de DDLC existe en esa ruta. El volcado se hace en callbacks
periódicos/de interacción y, si el motor los tiene, de salida/fin de proceso.
La captura no depende del directorio de trabajo de `jugar_es.sh`.

La ventana fallaba porque `Importar captura` construía una sola ruta fija y no
buscaba variantes. Ahora `harvest` y la ventana prueban: juego original,
`game/`, raíz, `saves/`, copia `*_linguaforge_es` y proyecto; si no hay
archivo, muestran todas las rutas probadas.

#### A.2 Importación simulada de DDLC

Captura de **1 950** cadenas con el proyecto completo:

| Categoría | Cantidad |
| --- | ---: |
| ya traducida (`new` conocida) | 1 446 |
| ya extraída (`old` conocida) | 77 |
| duplicada tras normalizar | 44 |
| mensaje `Image '…' not found.` | 94 |
| número/fecha/contador | 20 |
| fecha formateada `{#…}` | 3 |
| vacía/solo etiquetas | 6 |
| probablemente español | 3 |
| solo símbolos | 3 |
| **nuevas** | **254** |

De las 254 nuevas, **238 son palabras sueltas** (poemario/interfaz) y 16 son
otras cadenas de interfaz. Las 94 imágenes no corresponden a archivos `.rpa`:
son etiquetas de imagen que el juego no resuelve.

#### A.3 Cadenas `{#month}`/`{#weekday}`

En DDLC hay **12** unidades con `{#month}` y **7** con `{#weekday}`, todas
`string` del motor. Dos tenían el nombre vacío tras la etiqueta:
`November` y `Wednesday`; el resto conservaba un nombre. La traducción de esas
dos quedó en solo `{#month}`/`{#weekday}`. Se corrige al inyectar, sin tocar
las demás: se añade el nombre español (`noviembre`, `miércoles`, etc.) cuando
la etiqueta está presente y el target no tiene texto alfabético detrás.

#### A.4 Imágenes de la copia

Los cuatro `.rpa` de DDLC (`audio`, `fonts`, `images`, `scripts`) tienen el
mismo nombre y tamaño en original y copia. La copia solo añade
`zz_linguaforge_capture.*`. No falta ningún `.rpa`: el constructor de la copia
y la inyección no explican los mensajes; las etiquetas `Image '…'` no son
nombres de archivo dentro de los archivos empaquetados.

### B. Corrección

- `harvest` normaliza comillas exteriores, espacios y etiquetas antes de
  comparar.
- Filtros nuevos: ya `old`/`new` (incluidas las `tl`), mensajes de imagen,
  números/contadores/fechas, solo etiquetas, probable español y glitch/
  símbolos. Los dudosos se omiten por defecto y se pueden incluir con
  `--include-uncertain`.
- `--dry-run` informa sin escribir nada.
- `harvest` sin `--from` busca la captura en las rutas habituales y muestra
  las probadas si no existe.
- La ventana usa la búsqueda del comando, no una ruta fija.
- La inyección restaura el nombre del mes/día tras `{#month}`/`{#weekday}`.
- No se modifica la copia para los `.rpa`: no faltaba ninguno.

### Tests

- Filtros sintéticos de cada categoría y `--include-uncertain`.
- Diálogo ya traducido con y sin comillas no se reimporta.
- `{#month}`/`{#weekday}` conservan el nombre; texto glitch no se traduce.
- `--dry-run` no escribe; búsqueda de captura y rutas probadas.
- Idempotencia y deduplicación contra `tl`.
- `pytest -q -ra`: **438 passed, 4 skipped**.
- `shellcheck -x scripts/*.sh scripts/lib/*.sh`: sin avisos.

### No probado

- Reproducir la partida completa de DDLC con pantalla real.
- Resolver las etiquetas `Image '…'` del juego; no son archivos de la copia.
- Probar el botón de la ventana bajo `xvfb`.

## Fase 14.6 — Retirada de captura previa al inyectar

### Comportamiento

- `inject` sin `--capture` comprueba `game/zz_linguaforge_capture.rpy`.
- Solo actúa si el archivo empieza por la cabecera generada:
  `# Archivo generado por LinguaForge: modo de captura.`
- Si la cabecera es válida, retira `.rpy`, `.rpyc` y `.json` de esa captura.
- Nunca toca el juego original: el bloqueo de `inject` sobre el original sigue
  vigente y la limpieza se omite cuando el destino es el original.
- Informa una sola vez: `captura previa retirada (N archivos)`.
- `--dry-run` informa `captura previa a retirar (N archivos)` y no borra.
- `--capture` conserva los archivos existentes; el flujo de la ventana pasa
  `--capture` solo con la casilla marcada.

### Tests

- Captura marcada + inject sin flag: desaparecen los tres archivos y el
  original no cambia.
- Mismo nombre sin cabecera: no se borra.
- `--dry-run`: no se borra.
- `--capture`: se conserva.
- `pytest -q -ra`: **442 passed, 4 skipped**.
- `shellcheck -x scripts/*.sh scripts/lib/*.sh`: sin avisos.

### No probado

- Repetir el ciclo completo sobre la copia real de DDLC; se validó con copias
  sintéticas y la suite.

## Fase 15.0 — Cierre del flujo en Linux

### Estado de la 14.5

La Fase 14.5 no estaba commiteada. La GUI llamaba a
`python -m linguaforge harvest`, pero no existía
`src/linguaforge/__main__.py`; el comando fallaba con
`No module named linguaforge.__main__`.

Se añadió `src/linguaforge/__main__.py`, que delega en `linguaforge.cli.main`.
Es la opción más robusta porque usa el mismo intérprete del venv que el resto
del frontal y no depende de que `linguaforge` esté en `PATH`.

### Importación desde la GUI

- La GUI llama a `harvest` con el proyecto calculado a partir del juego, sin
  pedir rutas a mano; el CLI busca la captura en la copia y sus rutas
  habituales.
- Tras importar, la ventana muestra el informe y ofrece **reinyectar sin
  captura**. La reinyección usa `inject --game-path <copia> --overwrite`, que
  deja la copia limpia conforme a 14.6.
- Si no hay captura, el CLI muestra las rutas probadas y explica que hay que
  activar el modo, jugar la copia y recorrer los menús.
- Si la captura está vacía, se avisa y se mantiene el proyecto sin cambios.

### Captura entre sesiones

La captura **fusiona** el JSON anterior al arrancar (`_lf_capture_load`) y
vuelca la unión del `set` en cada sesión. No se pierde lo capturado
anteriormente. La documentación de usuario lo indica y hay un test que
comprueba la presencia de la carga/unión en el script generado.

### Errores de ruta

`_project` comprueba antes de cargar:

- si la ruta no existe: `el proyecto <ruta> no existe; sugerencia: revisa
  <HOME>/proyectos`;
- si no es un directorio;
- si falta `linguaforge.toml`: `no es un proyecto de LinguaForge (falta
  <archivo>)`.

No se muestra el `No such file or directory` crudo de Python.

### Tests omitidos

| Test | Motivo | Se activa con |
| --- | --- | --- |
| `test_tk_smoke_under_xvfb` | no hay `xvfb-run` | instalar `xvfb-run` |
| `test_fake_zenity_offers_opus_install` | el modelo OPUS-MT big ya está instalado | un entorno sin el modelo big |
| `test_real_game_is_read_only` | falta `LINGUAFORGE_TEST_GAME` | definir un juego real y `RENPY_SDK` |
| `test_tm_fuzzy_realistic_benchmark` | benchmark opt-in | `pytest --run-benchmark` |

### Limitaciones

Se añadió `docs/LIMITACIONES.md` con cobertura de captura, fuentes sin
acentos, SL2 solo `.rpyc`, calidad no medida y validación limitada a Linux
sin entorno gráfico automatizado.

### Tests de esta fase

- `python -m linguaforge` funciona; GUI usa los mismos helpers de comando.
- Proyecto inexistente/sin configuración con mensajes claros.
- Captura/reinyección desde la GUI (comandos) y fusión entre sesiones.
- `pytest -q -ra`: **447 passed, 4 skipped** (el benchmark se ejecutó aparte
  con `--run-benchmark`; ver informe final).
- `shellcheck -x scripts/*.sh scripts/lib/*.sh`: sin avisos.

## Fase 16.0 — Port a Windows portable

### Auditoría

El informe completo está en `port windows/AUDITORIA.md`. Hallazgos altos:

- `scripts/linguaforge_gui.sh` depende de bash, zenity, `/tmp`, `HOME`,
  `chmod`, `realpath`, `find` y grupos de procesos POSIX.
- La copia ligera usaba symlinks (`workspace.py`).
- El SDK se lanzaba con `renpy.sh`; en Windows `renpy.exe` puede ser GUI y no
  devolver stdout/stderr.
- `materialize_game_engine_sdk` creaba un wrapper `.sh` y aplicaba `chmod`.
- La cancelación de la GUI usaba `os.killpg`/`SIGINT`.
- `jugar_es.sh` no tiene equivalente nativo y los modelos se instalaban con
  `install_models.sh` (bash/curl/jq).

### Capa de portabilidad

Se añadió `src/linguaforge/platform.py`, integrado en:

- `cli._project` para el directorio de proyectos;
- `sdk.discover_sdks` para SDK;
- `sdk._command_prefix` (elige el Python del SDK en Windows y conserva el
  comportamiento Linux);
- `workspace.build_game_copy` (sin symlinks en Windows);
- `materialize_game_engine_sdk` (copia sin symlinks).

Incluye:

- modo portable por `LINGUAFORGE_PORTABLE`/`sys.frozen`, con fallback al
  perfil;
- temporales con `tempfile` y limpieza con prefijo verificado;
- rutas largas `\\?\` en Windows;
- UTF-8 explícito, detección de consola no UTF-8;
- nombres reservados y colisiones sin distinguir mayúsculas;
- reemplazo atómico y cancelación equivalente;
- `engine_command_prefix` con `lib\py3-*\python.exe` + `renpy.py`.

### Carpeta de port

`/home/catp/Escritorio/port windows` contiene:

- `LEEME.md`, `AUDITORIA.md`, `PRUEBAS_WINDOWS.md`;
- `build/LinguaForge.spec`, `build_windows.ps1`,
  `requirements-windows.txt` y workflow de GitHub Actions;
- `launchers/LinguaForge.bat`, `jugar_es.bat`, `entrypoint.py`;
- `models/LEEME_MODELOS.md`.

No se duplica el código: el `.spec` construye desde el repositorio y la
carpeta solo añade lo específico de Windows.

### Decisiones

- Se elige `python -m linguaforge` con `src/linguaforge/__main__.py` para la
  GUI ya existente, porque usa el mismo intérprete del venv.
- Se elige modo carpeta PyInstaller, no un `.exe` autoextraíble, para reducir
  falsos positivos de antivirus y permitir inspeccionar el contenido.
- Los modelos quedan fuera del ZIP; se instalan o copian aparte.
- `jugar_es.bat` fija `RENPY_LANGUAGE=spanish`; para máxima fiabilidad también
  se documenta `inject --set-default-language`.

### Tests

- `tests/test_platform.py`: modo portable, temporales, rutas largas, nombres
  reservados, colisiones, comando de motor Windows/Linux, UTF-8 y consola.
- La suite Linux sigue pasando; el port Windows no se ha ejecutado.
- `pytest -q -ra`: **456 passed, 4 skipped**.
- `shellcheck -x scripts/*.sh scripts/lib/*.sh`: sin avisos.

### No probado

- Todo lo que requiere Windows: ejecución de `LinguaForge.exe`,
  `renpy.exe`, Tkinter, SmartScreen/antivirus, OneDrive, rutas >260, modelos
  Windows y el workflow real.

## Fase 16.1 — Cierre de lagunas del port

### GUI y plataforma

- `HeadlessRunner.cancel()` delega en `platform.cancel_process()`. En Linux
  sigue enviando la señal de grupo y la GUI mantiene el código 130; en Windows
  usa `CTRL_BREAK_EVENT` y cae a `terminate()`.
- `lf_gui_core` resuelve proyectos con `platform.projects_dir()`, acepta SDK
  con `renpy.sh`, `renpy.exe` o `renpy.py`, y acepta un backend `.py` además
  del `.sh` histórico.
- `lf_gui_tk` toma `LF_GUI_SCRIPT` y usa `platform.config_dir/projects_dir/
  sdk_dir` en lugar de `Path.home`.
- `launchers/entrypoint.py --gui` abre la misma ventana Tk, pero apunta
  `LF_GUI_SCRIPT` a `launchers/gui_backend.py`: un backend Python sin bash ni
  zenity. En un ejecutable congelado usa `--backend` para ejecutar ese script
  con el propio `.exe`.
- `gui_backend.py` implementa `--list-pairs`, `--list-engines`, `PROGRESS`,
  `RESULT` y `ERROR`, y conserva los códigos 7, 8, 9, 10 y 130 mediante el
  código de retorno del CLI.

### Modelos y lanzadores

- Nuevo `scripts/install_models.py`: equivalente Python de
  `install_models.sh`, con `urllib`, `shutil.disk_usage`, `tempfile` y
  `platform`; sin curl, jq ni bash. `--dry-run` no descarga ni consulta red.
- `build_windows.ps1` y `models/LEEME_MODELOS.md` lo referencian.
- `jugar_es.bat` fija `RENPY_LANGUAGE=spanish`, usa `%~dp0` y funciona con
  rutas con espacios; se documenta `--set-default-language` como alternativa
  más fiable.

### Auditoría

`AUDITORIA.md` incluye la tabla final hallazgo → resuelto / pendiente /
requiere Windows. Quedan pendientes de validación Windows:
`renpy.exe`, Tkinter, SmartScreen/antivirus, OneDrive, rutas largas, la
comprobación de espacio del backend y el wrapper de `materialize` para
`--game-engine`.

### Tests

- Cancelación delegada a plataforma.
- Backend `.py` para pairs/headless y modo congelado (`--backend`).
- `install_models.py --dry-run` sin descarga.
- `jugar_es.bat` con idioma y rutas relativas.
- Suite Linux: **496 passed, 4 skipped**.
- Shellcheck sin avisos.

## Fase 16.2 — Respaldos fuera de game y regresión

### Corrección

- Los respaldos de `tl/<idioma>` se guardan ahora en
  `<copia>/linguaforge_backups/<idioma>.bak-<fecha>`, nunca dentro de
  `game/tl`.
- Cada respaldo nuevo lleva `.linguaforge_backup` con el idioma.
- Al inyectar se detectan respaldos antiguos `game/tl/<idioma>.bak-YYYYMMDD-HHMMSS`
  y se mueven a `linguaforge_backups/legacy-...`; no se borran.
- El `trash` temporal de `--overwrite` también queda fuera de `game/tl`.
- La verificación GUI detecta `already exists` por respaldos en `game/tl` y
  muestra «traducciones duplicadas por respaldos»; no se limita a un código
  126. `exit_message 126` explica que no se pudo ejecutar un componente del
  SDK (permiso/ruta).

### Regresión

Se comparó el estado `cca31e7` (`linux-estable`) con `HEAD`:

- el cambio intencionado es la ubicación del respaldo (antes dentro de
  `game/tl`, ahora fuera);
- `sdk._command_prefix` cambió en 16.0 a la capa `platform`, pero en Linux
  resuelve `renpy.sh` igual; los tests de SDK y la suite lo confirman;
- `workspace.build_game_copy` conserva symlinks en Linux
  (`can_use_symlinks()` es verdadero);
- la GUI mantiene los códigos 7/8/9/10/130 y el flujo tolerante; los tests de
  `test_scripts`/`test_lf_gui_core` pasan.
No hay otro cambio de comportamiento en Linux por el port en estas rutas.

### Tests

- Respaldo fuera de `game/` con marcador.
- Respaldo antiguo dentro de `game/tl` movido fuera.
- Original intacto.
- Mensaje de duplicados y código 126.
- Suite **496 passed, 4 skipped**; shellcheck limpio.

## Fase 16.3 — DDLC y archivos de datos del init

### Diagnóstico

`poemwords.txt` está dentro de `game/scripts.rpa`. Una copia ligera de solo
scripts conserva el `.rpa` (visible para Ren'Py), pero la ruta de extracción
`_extract_from_rpa` descomprimía únicamente `.rpy/.rpyc/.rpym/.rpymc`; al
ejecutar el init del motor copiado, `poemwords.txt` no existía.

### Corrección

- `workspace.build_game_copy` copia datos pequeños sueltos con extensiones
  `.txt`, `.json`, `.csv`, `.ini`, `.dat`, `.yaml`, `.yml`, `.cfg`, `.conf`,
  `.poem`, además de scripts y `.rpa`.
- `_extract_from_rpa` extrae esas mismas extensiones de datos.
- `sdk._failure_message` reconoce `Couldn't find file`/`No such file` y
  explica «archivo de datos ausente»; `cli._fallbackable` incluye esos casos,
  por lo que la cadena pasa a la siguiente estrategia en vez de terminar en
  código 1.
- El original no se toca; las pruebas usan copias.

### Verificación

- Copia ligera de DDLC y `extract --game-engine` con el motor propio:
  **142 unidades**, sin `poemwords.txt` ausente.
- Tests: archivo de datos suelto copiado, fallback por IOError de archivo
  ausente, original intacto.
- Suite **496 passed, 4 skipped**; shellcheck limpio.

### No probado

- Una extracción completa de DDLC desde el original de prueba dentro de la
  GUI; se validó la ruta de extracción en copia ligera.

## Fase 16.4 — Regresión de extracción DDLC

### Diagnóstico

Con el motor propio 6.99 el SDK devolvía 142 cadenas de interfaz, pero el
volcado AST fallaba antes de escribir:

- `_DUMP_SCRIPT` usaba `open(..., encoding="utf-8")`, que en Python 2.7 no
  acepta `encoding`;
- `json.dump` con `ensure_ascii=False` sobre un archivo de texto en Python 2
  exigía `unicode`;
- el filtro de origen exigía `/game/` y descartaba nombres de nodos `.rpyc`
  que llegan sin prefijo.

Resultado antes de la corrección: 142 unidades `string`, 0 `dialogue`. La
estrategia que daba diálogos era el volcado AST con un SDK Python 3 (8.5.3),
no el motor 6.99.

### Corrección

- `_DUMP_SCRIPT` usa `io.open(..., "wb")`, serializa con `json.dumps` y
  escribe UTF-8; es compatible con Python 2.7 y 3.
- El origen de nodos sin `game/` se normaliza a `game/<archivo>` para que la
  cobertura los reconozca.
- Captions de menú aceptan `basestring` en Python 2.
- La extracción **combina** el resultado del motor y el AST y deduplica por
  `id#0`; nunca se queda con el resultado menor.
- Protección del proyecto: si ya había unidades traducidas y la nueva
  extracción da menos del **80 %** de esas unidades, se restaura el
  `units.json` anterior y se sale con código **8**. El umbral está en
  `_EXTRACTION_MIN_RATIO`.
- La salida de `extract` muestra estrategia y tipos:
  `estrategia: ...` y `tipos: dialogue=N, string=M`; la GUI lo añade al estado
  de la etapa 2.

### Conteos

Juego de referencia: DDLC 6.99.12, copia ligera.

| Estrategia | Unidades | Diálogo | Strings |
| --- | ---: | ---: | ---: |
| Motor propio solo | 142 | 0 | 142 |
| AST `.rpyc` | 10 847 | 10 821 | 26 |
| Unión actual con motor | **10 989** | **10 821** | **168** |
| Referencia `tl/spanish` existente | 11 163 | 10 821 | 342 |

La diferencia es de 174 cadenas de `renpy/common` que el motor 6.99 no
expone; el diálogo coincide al 100 %. Margen documentado: **≥ 10 000
unidades y ≥ 10 000 diálogos** en el test de regresión.

### Regresión

- El cambio de `build_game_copy` de 16.3 (datos pequeños) hizo que el motor
  dejara de fallar por `poemwords.txt`; al aceptar la estrategia, antes se
  perdía el AST. Ahora se combinan ambos.
- `cca31e7` no tenía la corrección Python 2 del volcado; la ruta con motor
  propio no era la que producía los diálogos. La comparación deja claro qué
  estrategia aporta cada conjunto y evita aceptar la más pobre.
- No se cambió el comportamiento para juegos con `.rpy` que ya usan SDK.

### Tests

- Regresión real de DDLC en copia ligera: ≥ 10 000 unidades y ≥ 10 000
  diálogos.
- Guardia del 80 % con `units.json` previo.
- Test de archivo de datos ausente y fallback.
- Suite **496 passed, 4 skipped**; shellcheck limpio.

### No probado

- Traducción/inyección completa de DDLC con la referencia; solo extracción.
- Summertime (37 842), Stormside (40 780) y Norika (13 991) se reejecutaron:
  mismos conteos por tipo que antes.

## Fase 16.5 — Archivos empaquetados: RPA-1/2/3 y escritor

### Cobertura

- **RPA-3.0**: cabecera con clave XOR, índice zlib + pickle.
- **RPA-2.0**: cabecera sin clave.
- **RPA-1.0**: se reconoce la cabecera y se lee el índice con la misma
  estructura sin XOR; si un archivo antiguo guarda el pickle sin zlib, se
  prueba el fallback sin compresión.
- **Claro**: archivos `.rpy`, `.rpyc` y datos sueltos siguen su ruta normal.
- **Personalizado/ofuscado**: cualquier cabecera no reconocida o índice que no
  sea un pickle seguro se rechaza con `RpaError` explícito; no se ejecuta
  código del archivo. No se promete soporte de cifrados arbitrarios.

### Escritura

`rpa_extractor.write_archive()` escribe RPA-2/3 de forma atómica:

- índice pickle + zlib;
- XOR correcto por entrada en RPA-3;
- nombres normalizados y sin path traversal;
- rechazo de duplicados y de rutas no seguras.

`rewrite_archive()` lee un archivo existente, aplica reemplazos/añadidos y
escribe una **copia** de destino; el archivo fuente no se modifica. La
inyección normal sigue sin reescribir `.rpa` del juego: publica `tl` físico,
que Ren'Py prioriza.

### Tests

- Lectura/extracción RPA-1, RPA-2 y RPA-3.
- Ida y vuelta de `write_archive`.
- `rewrite_archive` reemplaza y añade entradas sin tocar el fuente.
- Cobertura sintética de path traversal y cabecera inválida existente.
- Suite Linux: **496 passed, 4 skipped**; shellcheck limpio.

### No probado

- Un juego real con RPA-1.0; la prueba es sintética.
- Cifrados/formatos personalizados no estándar: se rechazan de forma segura.
- RPA con claves o índices que no sigan el pickle estándar.

## Fase 16.6 — Extracción tolerante automática

Cuando la extracción normal termina con un error de módulo propio
(`No module named` / `ModuleNotFoundError`), el CLI no se detiene en el
mensaje de «juego no compatible»:

1. activa stubs de importación **solo en la copia**;
2. reintenta la estrategia actual;
3. si funciona, devuelve las unidades con el aviso de que el resultado puede
   ser parcial;
4. si también falla, aplica la cadena normal (motor del juego) y, si no queda
   ninguna, termina en código 9 con la lista de estrategias.

La opción explícita `--tolerant-imports` sigue funcionando igual. La GUI ya no
necesita que el usuario pulse el reintento para este caso, aunque conserva el
botón para los errores que lleguen a código 9.

El reintento tolerante se prueba **antes** de caer al motor del juego cuando el
error es de módulos; así no se pierde un SDK que sí puede extraer el juego. La
etiqueta de `estrategia:` indica qué ruta funcionó: `SDK recomendado
(tolerante)`, `SDK explícito (tolerante)` o `motor del juego (tolerante)`.

### Comprobación real

Summertime, sin `--tolerant-imports` (solo `extract --project`):

- antes: error de `saga` y mensaje de juego no compatible;
- ahora: reintento tolerante automático, módulos `saga` y `saga.pref`
  sustituidos, **37 842 unidades** (37 164 diálogo, 678 strings), igual que
  con la opción manual.

Con `--game-engine` el motor propio de Summertime sigue fallando con `saga`;
la tolerante no puede rescatar esa ruta porque el módulo que trae el juego no
es sustituible en su copia. La ruta recomendada (SDK) sí funciona y es la que
usa la GUI por defecto.

## Fase 16.7 — Extracción profunda y texto dinámico

### Problema

El modo captura solo traduce lo que el jugador llega a ver: menús y
minijuegos que no se juegan, textos generados al vuelo y pantallas que no se
abren quedaban fuera. La extracción estática anterior solo unía diálogo del
AST y las cadenas `_()` que Ren'Py podía escanear desde `.rpy`.

### Extracción profunda

El volcado del AST ahora recoge, además de diálogo y menús:

- literales de `_()`, `__()`, `___()` y `_p()` en el **código Python**
  conservado en los `.rpyc` (`PyCode.source`);
- literales de `_()` en **pantallas SL2**, y el texto literal de
  `text`, `textbutton` y `label` aunque no esté envuelto en `_()`;
- cadenas de **archivos de datos que el juego lee** con `renpy.file`,
  `renpy.open_file` u `open`: listas de palabras de minijuegos
  (`poemwords.txt`), textos de apoyo, CSV, etc. Se descartan comentarios,
  claves, números y valores demasiado largos;
- `config.name`, para el título de la ventana.

Los datos se buscan primero sueltos en `game/` y, si no están, dentro de los
`.rpa`; el archivo original nunca se modifica.

### Texto dinámico en pantalla

La inyección genera `zz_linguaforge_ui.rpy`, que envuelve
`renpy.text.text.Text.__init__` y pasa el texto por
`renpy.translation.translate_string` antes de dibujarlo. Con eso se traducen
también los textos que el juego crea sin `_()`:

- botones y palabras de minijuegos (`ui.textbutton(word.word, ...)`);
- etiquetas de pantalla con texto literal;
- cadenas de datos y elementos construidos por el juego.

Solo cambia el texto si existe una entrada exacta en el diccionario de
cadenas; si no existe, se deja igual. No altera la lógica del juego ni los
diálogos ya traducidos por bloques `translate`.

### Conteos DDLC 6.99

| Concepto | Antes (16.4) | Ahora |
| --- | ---: | ---: |
| Diálogo | 10 821 | 10 821 |
| Strings de interfaz | 168 | 451 |
| **Total** | **10 989** | **11 272** |

Desglose de los 451 strings:

- 142 del SDK/motor;
- 26 captions de menú;
- 20 `_()` de código Python;
- 18 `_()` de pantallas;
- 244 de datos referenciados (poemwords, textos ocultos, etc.);
- 1 `config.name`.

La captura de referencia de DDLC tiene 596 cadenas; la extracción profunda
cubre **389**. Las 207 restantes son mayormente cadenas internas de Ren'Py
8.x (accesibilidad, sincronización, pantallas de desarrollador) que no
existen en el motor 6.99 de DDLC, más texto incrustado en imágenes.

### Límites

- **Texto dentro de imágenes/CG**: no es texto de Ren'Py; requeriría OCR y
  edición de imágenes. Fuera del alcance.
- **Cadenas construidas en tiempo de ejecución** que no estén en el
  diccionario (nombres concatenados, fechas formateadas, valores de
  variables) siguen sin traducirse. El parche solo aplica coincidencias
  exactas.
- **Minijuegos con lógica propia** que no lean `.txt/.csv` ni usen `Text`
  pueden necesitar una regla específica o captura.
- La captura sigue siendo útil como red de seguridad para esos casos, pero
  deja de ser obligatoria para menús, pantallas, poemas y textos de datos.

### Verificación

- DDLC, copia ligera, motor propio: 11 272 unidades; lint correcto con las
  451 cadenas inyectadas y `zz_linguaforge_ui.rpy`.
- Prueba del parche en Ren'Py 6.99 y 8.5.3: un `Text("happiness")` sin `_()`
  pasa a mostrar la traducción del diccionario.
- Tests nuevos: filtrado de datos, pantallas y datos referenciados con SDK
  real, y presencia del parche al inyectar.
- Otros juegos reejecutados:
  - **Summertime**: 38 060 unidades (37 164 diálogo + 896 strings), antes
    37 842 (678 strings).
  - **Norika**: 14 182 (13 477 + 705), antes 13 991 (514 strings).
  - **Stormside**: 40 780 sin cambios; sus scripts vienen como `.rpy` dentro
    de `.rpa` y la extracción profunda del AST no se activa, pero el SDK ya
    cubre su diálogo, menús y cadenas `_()`.

## Fase 16.8 — Juegos con idioma base distinto del fuente

### Problema

DEEP_VAULT 69 tiene el texto base en ruso y una traducción inglesa dentro
de `archive.rpa` (`tl/english`, 574 archivos). El proyecto estaba configurado
con `source_lang = "en"`, pero el comando `translate` de Ren'Py genera desde
el idioma base. Resultado:

- 27 067 de 27 745 unidades tenían texto cirílico;
- Argos en→es recibió ruso y produjo traducciones inválidas o vacías;
- la inyección publicó `tl/spanish_lf` porque el archivo ya traía `tl/spanish`;
- el menú del juego solo ofrece `english` y `None` (ruso), así que al elegir
  inglés se cargaba `tl/english` y el español nunca aparecía.

### Extracción desde el idioma fuente incluido

`extract` detecta que el texto base es mayoritariamente cirílico y que existe
`tl/<source_lang>` (suelto o dentro de un `.rpa`). Entonces:

- lee los bloques `translate <source_lang>` y `translate <source_lang> strings:`;
- sustituye la fuente de cada diálogo por el texto inglés usando su
  identificador estable;
- sustituye las cadenas por el `new` inglés y recalcula su `id`;
- omite las unidades que no tienen texto en el idioma fuente y siguen en
  cirílico, para no traducirlas con un modelo inglés→español;
- avisa de cuántas se sustituyeron y cuántas se omitieron.

No se activa en juegos cuyo texto base ya es el idioma fuente (por ejemplo
DDLC), así que no cambia su extracción.

### Publicación en el hueco del selector

El juego solo conoce `english` y ruso. Para no reescribir el `.rpa` ni el
menú, la inyección admite:

```bash
--publish-language english_lf --alias-language english
```

- publica el español como `tl/english_lf` (código aislado, sin choques con
  `tl/english` del archivo);
- genera `zz_linguaforge_language_alias.rpy`, que envuelve `Language` y
  `SetVariable` para que el botón inglés cargue `english_lf`;
- el archivo forzado arranca en `english_lf` antes de `_init_language`;
- el wrapper generado por la GUI lee ese idioma forzado en vez de asumir el
  código destino.

La GUI acepta `LF_PUBLISH_LANGUAGE` y `LF_ALIAS_LANGUAGE` para pasar estas
opciones sin cambiar el formulario.

### Resultado DEEP_VAULT 69

| Concepto | Antes | Ahora |
| --- | ---: | ---: |
| Unidades | 27 745 (ruso) | 27 470 (inglés) |
| Diálogo | 26 017 | 25 804 |
| Strings | 1 728 | 1 666 |
| Desde inglés | 0 | 27 042 |
| Omitidas sin inglés | 0 | 249 |

- Traducción: 27 470 unidades con destino español.
- En ejecución: 26 017 nodos `english_lf`, 25 801 con texto, 1 666 cadenas,
  solo 6 con cirílico; `config.language = english_lf`.
- El alias convierte `Language("english")` en `english_lf`.
- Lint correcto; los avisos restantes son `define` duplicados del propio
  juego, no de LinguaForge.
- La captura anterior se retiró y el original no se tocó.

### Límites

- Si el selector del juego no usa `Language` ni `SetVariable` (por ejemplo,
  botones propios que asignan otra variable), el alias puede no interceptarlo;
  el arranque forzado sigue mostrando español.
- Las líneas sin texto inglés se quedan en el idioma base (ruso).
- El texto incrustado en imágenes sigue fuera de alcance.

## Fase 16.9 — Claves de cadenas y menús en juegos multiidioma

### Problema

En la fase anterior, al usar `tl/english` como fuente, se sustituía el
`source` de las cadenas por el inglés y se recalculaba su `id`. La inyección
escribía entonces:

```text
old "English text"
new "Texto español"
```

Pero el juego base llama a `_("texto ruso")`: la clave de búsqueda es el texto
base, no el inglés. Por eso los diálogos sí se traducían (usan identificadores
estables) pero menús, botones y pantallas seguían en ruso. Además se perdían
las cadenas que solo existían en `tl/english`.

### Corrección

- `TranslationUnit` añade `mt_source`: el texto que debe traducir el
  proveedor cuando difiere de la clave de inyección.
- `source` sigue siendo la clave base (rusa) y el `id` no cambia.
- La cadena de proveedores traduce `mt_source`, pero restaura `source` antes
  de guardar el checkpoint.
- La inyección escribe `old <texto base> new <español>`.
- Las cadenas que solo existen en `tl/english` se añaden con su `old` base y
  su inglés como `mt_source`.
- El parche de `Text` también busca el texto base que muestra el juego, por
  lo que menús y botones dinámicos encuentran la traducción.

### DEEP_VAULT 69

- Extracción: 27 756 unidades (25 804 diálogo + 1 952 cadenas).
- 1 467 claves de cadena siguen en cirílico; 1 952 entradas de cadena.
- Diálogo en ejecución: 25 804 nodos con texto.
- `translate_string` sobre una clave base devuelve el español.
- Se conservaron 25 804 traducciones de diálogo y 1 710 de cadenas; las 242
  cadenas nuevas se tradujeron aparte.
- Solo 5 valores de cadena conservan cirílico (nombres propios).

### No se rompe el progreso

- Los diálogos ya traducidos se reutilizaron por identificador.
- Las cadenas se reutilizaron por su texto inglés (`mt_source`).
- Respaldos: `.antes-fuente-en` y `.antes-claves`.
- No se volvió a traducir el diálogo; solo las cadenas nuevas.

## Fase 16.10 — Juegos Windows con .exe

### Problema

GentleFall 0.0 está empaquetado solo para Windows: incluye `GentleFall.exe`,
`lib/py3-windows-x86_64` y `renpy/`, pero ningún `.sh`. La extracción con el
motor del propio juego fallaba antes de empezar:

```text
error: no se encontró un lanzador .sh para el motor del juego
```

### Soporte

- `materialize_game_engine_sdk` copia también el `.exe` del juego.
- Si no hay `.sh` pero hay `.exe` y **Wine** está disponible, crea un
  `renpy.sh` que ejecuta el `.exe` con Wine.
- Si no hay Wine, el CLI no se detiene: avisa y continúa con el SDK de
  Ren'Py, que puede leer los scripts y el `.rpa` del juego de Windows.
- La GUI genera para estos juegos:
  - `jugar_es.sh` con Wine (Linux);
  - `jugar_es.bat` para ejecutar el `.exe` en Windows.
- El idioma del wrapper se toma del archivo forzado, igual que en Linux.

### GentleFall 0.0

- Extracción con el motor del juego mediante Wine: **686 unidades**
  (276 diálogo + 410 cadenas).
- Traducción e inyección completas.
- Lint con el SDK: correcto, 276 bloques de diálogo traducidos.
- Copia con `GentleFall.exe` intacto y wrappers `.sh`/`.bat`.
- El original no se modificó.

### No se rompe lo existente

- Los juegos Linux siguen usando su `.sh` como antes.
- El soporte `.exe` solo se activa si no hay `.sh` o si el motor nativo falla.
- Las opciones de inyección y los datos del proyecto no cambian.

## Fase 16.11 — Calidad: contexto de escena, UI y OPUS big

### Contexto de escena

- La extracción rellena `context_prev` con las **dos líneas anteriores** y
  `context_next` con la siguiente, reiniciando al cambiar de archivo/escena.
- El proveedor Ollama incluye en el prompt las líneas anterior/siguiente, el
  hablante y el archivo de escena. Así una frase ambigua se interpreta con la
  conversación, no aislada.
- Argos y OPUS-MT son modelos de traducción automática neuronal: traducen
  oraciones completas, pero **no aceptan memoria de escena**. Para memoria
  real hace falta un LLM local (Ollama); el prompt ya está preparado.
- El contexto no altera la clave de inyección ni los diálogos ya traducidos.

### Más texto de interfaz

El volcado del AST recoge también literales de llamadas de interfaz:

- `ui.text`, `ui.textbutton`, `ui.label`, `ui.button`;
- `renpy.notify`, `renpy.say`, `renpy.input`;
- `Text("...")`.

Se filtran rutas, nombres de estilo, colores y textos sin letras. Con el
parche de `Text`, esos menús y botones se traducen aunque el juego no use
`_()`.

### OPUS-MT big

La GUI permitía elegir `opus_big`, pero el CLI no recibía la variante y el
proveedor caía en el modelo base. Ahora:

```bash
linguaforge translate --project ... --chain opus_mt --opus-variant big
```

La GUI pasa automáticamente `base` o `big` según el motor elegido. Big suele
dar una redacción más natural que base/Argos, a costa de velocidad.

### Aviso de calidad

Al terminar `translate` se cuentan las unidades que parecen seguir en inglés
o sin traducir (texto igual a la fuente, o con mayoría de palabras inglesas).
Se emite un aviso con el número para revisarlas; no se sobrescribe nada.

### Límites

- El texto dentro de imágenes o vídeos sigue fuera de alcance.
- Las líneas sin texto en el idioma fuente se quedan en el idioma base.
- El contexto de escena solo lo aprovechan proveedores tipo LLM; para Argos y
  OPUS la mejora viene de traducir oraciones completas y usar el modelo big.
- No se ha descargado ningún modelo LLM en esta fase; Ollama queda como opción
  del usuario.

## Fase 16.12 — Traducción experimental de imágenes

### Enfoque

La traducción de imágenes se hace **antes de jugar**, nunca con OCR en vivo.
Así no se añade latencia ni se muestran cajas encima del juego.

Comandos:

```bash
linguaforge images scan --project ... --offline
linguaforge images apply --project ... --game-path <copia>
```

- `scan` recorre imágenes sueltas de la copia/original, ejecuta Tesseract,
  traduce los bloques detectados y genera `workspace/images_scan.json`.
- `apply` solo escribe en una copia, nunca en el original, y guarda respaldo
  en `<copia>/linguaforge_backups/images/`.
- El modo por defecto es conservador: solo aplica **una etiqueta única** con
  fondo plano, confianza suficiente, contraste alto y texto traducido. Las
  imágenes con varias regiones (logos, menús compuestos) se omiten.
- Las letras se redibujan con una fuente del sistema y el color del texto
  original; se ajusta el tamaño para que quepa.

### Pruebas

- GentleFall: 503 imágenes, OCR encontró 5 imágenes con texto (7 regiones) y
  4 regiones seguras; todas pertenecen a un botón con logo y varias líneas,
  por lo que `apply` las omite y no modifica nada.
- Imagen sintética de prueba: botón plano `START` → `INICIO`, con respaldo y
  sin cambiar el tamaño.
- Prueba automática de OCR + re-render y de rechazo de imágenes con varias
  regiones.

### Límites

- Las imágenes dentro de `.rpa` aún no se escanean; de momento se trabaja con
  imágenes sueltas en `game/`.
- Texto artístico, logotipos o CGs sobre dibujo necesitan inpainting/revisión
  manual; el modo automático los omite.
- OCR depende de Tesseract y del paquete de idioma (`eng` instalado; `rus`
  requiere `tesseract-data-rus`).
- `apply` no toca el flujo normal de extracción, traducción o inyección.

### Dependencia

El extra opcional `images` instala Pillow. Tesseract es un programa externo.

## Fase 16.13 — Imágenes en la UI (beta) y revisión del frontal

### Casilla beta

La ventana Tk incorpora:

```text
[ ] Traducir texto de imágenes (beta)
```

- Está desactivada por defecto.
- Si se marca, `build_env` añade `LF_IMAGES=1` y el flujo headless ejecuta
  `images scan` y `images apply` sobre la copia después de inyectar.
- El escaneo ocurre antes de la verificación final; si falla, se añade un
  aviso y la traducción del juego continúa.
- La UI muestra el progreso de las etapas de imágenes y conserva la copia.

### Revisión del frontal

- Los checkbuttons de opciones (abrir, motor propio, captura e imágenes) se
  deshabilitan durante la ejecución y se rehabilitan al terminar.
- El botón “Importar captura” también se bloquea mientras corre el flujo.
- El nuevo checkbox tiene ayuda emergente y texto beta.
- `build_env` tiene pruebas para `LF_IMAGES`.
- No se pudo abrir una ventana real en este entorno (no hay `xvfb-run`); la
  comprobación fue de sintaxis, flujo headless y pruebas de la lógica Tk.

### Imágenes y seguridad

- El modo beta sigue siendo conservador: una etiqueta única, fondo plano y
  confianza suficiente. Si no hay imágenes aplicables, no modifica nada.
- Las imágenes se respaldan antes de escribir.
- El original nunca se toca.

### Suite

`484 passed, 4 skipped`; shellcheck limpio.

## Fase 16.14 — Extracción tolerante reforzada

### Síntoma

En Summertime, la GUI reintentó con extracción tolerante y solo toleró
`saga`; el segundo intento volvió a fallar con el mismo módulo y terminó en
código 9.

La misma extracción ejecutada después, con el mismo proyecto y SDK, funcionó
y produjo **38 065 unidades**.

### Causa probable

La copia temporal podía conservar un módulo real o parcialmente escrito en
`game/python-packages`. `_install_tolerant_modules` no sobrescribía un
archivo/paquete existente, así que el relleno no ganaba y el import seguía
fallando.

### Corrección

- En la copia de extracción, el módulo tolerado **se sobrescribe siempre**
  con el relleno.
- También se reescribe el `__init__.py` de los paquetes padre.
- Sigue siendo solo la copia temporal: el juego original no se toca.
- Se añadió una prueba de regresión con un `saga.py` roto.

### Estado

- Proyecto de Summertime extraído: 38 065 unidades.
- Al volver a abrir la GUI, el proyecto se reanuda en la etapa de traducción,
  sin repetir la extracción.
- Suite **496 passed, 4 skipped**; shellcheck limpio.

## Fase 16.15 — RPA-1 e imágenes empaquetadas

### RPA-1

El lector ya soportaba RPA-1, pero el informe `doctor-game` lo trataba como
formato desconocido y no contaba sus scripts, traducciones ni fuentes. Se
corrigieron las cuatro comprobaciones para aceptar RPA-1 junto a RPA-2/3.

### Imágenes dentro de RPA

`images scan` acepta ahora:

```bash
linguaforge images scan --project ... --include-rpa
```

- extrae temporalmente las imágenes del `.rpa` para OCR;
- guarda en el informe la ruta del RPA y la ruta interna;
- `images apply` lee la imagen del RPA de la copia, la re-renderiza y escribe
  una **imagen física** en `game/...`, que Ren'Py prioriza sobre el RPA;
- no reescribe el `.rpa` ni el original;
- guarda respaldo en `linguaforge_backups/images/`.

Sigue siendo conservador: una etiqueta única, fondo plano y confianza
suficiente. Las imágenes con logo, varias líneas o CGs se omiten.

### Pruebas

- Informe RPA-1 con scripts y traducciones.
- Imagen sintética dentro de un RPA: scan, apply y respaldo.
- Suite **496 passed, 4 skipped**; shellcheck limpio.

## Fase 16.16 — Hablante llamado `old`

### Problema

Eternum usa un personaje llamado literalmente `old`. La validación de
inyección prohibía cualquier línea que empezara por `old`, así que confundía
diálogos válidos como:

```text
old "" with hpunch
```

con bloques `strings:`/`old` de traducción. La inyección abortaba con
“script5.rpy conserva un bloque strings:/old” aunque el bloque `strings:` sí
se había eliminado.

### Corrección

- La validación de diálogo solo prohíbe una cabecera real
  `translate <idioma> strings:`, con o sin espacio antes de `:`.
- La validación de literales `old`/`new` se limita a
  `zz_linguaforge_strings.rpy`; los archivos de diálogo pueden tener
  personajes llamados `old`.
- Prueba de regresión con un hablante `old` y con un `strings:` mal formado.
- Inyección de prueba del proyecto Eternum: 18 archivos, sin el falso error.

No se retocó ninguna traducción ni el proyecto.

## Fase 16.17 — Perfiles de rendimiento

### Opciones

La UI incorpora:

```text
Rendimiento: [ Por defecto | Bajo | Medio | Alto | GPU ]
```

“Por defecto” queda preseleccionado y conserva el comportamiento histórico.

- Bajo: 1 hilo, lote 8.
- Medio: mitad de núcleos, lote 32.
- Alto: todos menos uno, lote 64.
- GPU: pide CUDA con `int8`; si faltan `libcublas`/cuDNN, cae a CPU en vez
  de dejar unidades sin traducir.
- En Argos el perfil no cambia el motor; Argos traduce unidad por unidad.

No se promete un porcentaje exacto de CPU: se controlan hilos y lote.

### Medición

Muestra de 1 000 diálogos de Summertime con OPUS-MT big, sin tocar el
proyecto real:

| Perfil | Tiempo |
| --- | ---: |
| Por defecto | 17,5 s |
| Medio | 13,2 s |
| Alto | 15,6 s |
| GPU | 18,2 s (sin CUDA disponible; cayó a CPU) |

La GPU no acelera en este entorno porque falta `libcublas.so.12`; el
fallback funciona. En una máquina con CUDA completo puede ser mucho más
rápida.

Suite **496 passed, 4 skipped**; shellcheck limpio.

## Fase 16.18 — Checkpoints y TM por lote

### Problema

En cada lote de 32 unidades se hacía:

1. serializar y escribir todo `units.json`;
2. recorrer **todas** las unidades para grabar la TM;
3. hacer un `commit` de SQLite por unidad.

Con 70 000 unidades esto era O(n²) y explicaba parte de la lentitud.

### Corrección

- La TM recibe solo las unidades nuevas del lote y usa un único commit por
  lote (`add_many`).
- `units.json` se guarda al primer lote y luego como máximo cada ~1,5 s.
- Al terminar se hace un guardado final.
- La cadena de proveedores conserva su callback de checkpoint por lote y
  añade `checkpoint_batch` sin romper llamadas antiguas.

### Resultado

Misma muestra de 1 000 diálogos:

```text
Por defecto: 19,2 s → 17,5 s
Medio:       15,1 s → 13,2 s
Alto:        19,6 s → 15,6 s
GPU:         20,2 s → 18,2 s (fallback CPU)
```

La mejora crece con juegos grandes porque evita repetir trabajo cuadrático.

## Fase 16.19 — Deduplicación, lotes adaptativos y multiproceso

### Deduplicación

- Se agrupan diálogos con el mismo `source`, hablante y `context_prev`.
- El proveedor traduce un representante y el resultado se copia a los
  duplicados; el JSON conserva todas las unidades.
- No se agrupan hablantes distintos ni contextos distintos.
- Las cadenas de interfaz ya se deduplicaban por id hash.

### Lotes adaptativos

- En perfiles distintos de `Por defecto`, el lote se corta por cantidad de
  caracteres además de por número de unidades.
- Se evita meter una línea muy larga junto a muchas cortas.

### Multiproceso

Se probó dividiendo 1 000 diálogos en 1, 2 y 4 procesos temporales:

```text
1 proceso, Medio:  14 s
2 procesos, Medio: 16 s
4 procesos, Medio: 228 s
2 procesos, Bajo:  40 s
4 procesos, Bajo:  24 s
```

En este equipo el multiproceso empeora el tiempo por competencia de CPU,
memoria y carga de modelos. No se integra por defecto; queda como prueba y
opción futura.

Suite **496 passed, 4 skipped**; shellcheck limpio.

## Fase 16.20 — Windows portable construido

### Resultado

Se generó una carpeta nueva:

```text
/home/catp/Escritorio/LinguaForge-Windows-Portable
```

Contenido principal:

```text
LinguaForge.exe       GUI sin consola
LinguaForgeCLI.exe    CLI con consola
_internal/            runtime y dependencias
models/opus-mt/       base, big y ru→es
sdks/renpy-8.5.3-sdk  SDK de Windows
launchers/            backend y lanzadores
```

Tamaño aproximado: **880 MB**. No requiere instalación ni administrador.

### Construcción

- Python 3.12 de Windows instalado bajo Wine.
- PyInstaller 6.16 en modo carpeta.
- Dependencias: ctranslate2, sentencepiece, numpy, Pillow.
- Dos ejecutables: uno con consola para CLI y otro sin consola para GUI.
- Datos de `linguaforge`, metadatos de entry points y `tkinter` incluidos.
- Modelos y SDK copiados junto al ejecutable.

### Correcciones necesarias

- Los datos `linguaforge/data/glossary_slang_en_es.csv` no se incluían.
- Los entry points de motores/proveedores no se veían sin `copy_metadata`.
- `tkinter.font` no se incluía.
- El entrypoint congelado buscaba `scripts/` en el directorio actual.
- El backend Windows no tenía UTF-8 y fallaba al imprimir acentos.
- OPUS-MT buscaba modelos en la ruta de Linux; ahora usa la carpeta portable.

### Verificación bajo Wine

- GUI abierta; SDK incluido autoseleccionado; OPUS base/big instalados.
- `init` + `extract` de GentleFall: 686 unidades.
- `translate` OPUS big: 686 con destino.
- `inject` en copia: 9 archivos y `jugar_es.bat`.
- Flujo completo del backend Windows: etapas 1–5 y RESULT correcto.
- El original no se tocó.

### Límites

- No se probó en Windows nativo; solo Wine.
- Argos no está incluido; se usa OPUS-MT.
- La traducción de imágenes beta requiere Tesseract instalado aparte.
- SmartScreen/antivirus pueden pedir confirmación.

La suite Linux sigue en **496 passed, 4 skipped**.

## Fase 16.21 — Correcciones del portable Windows

### Síntoma

En la versión Windows, la inyección se quedaba tras el aviso de fuente
envuelta. Además, la UI mostraba acentos como `Ã±` y no se veía el progreso
de traducción.

### Correcciones

- Si la copia ya tiene `game/tl/<idioma>`, el backend Windows publica en un
  código aislado (`spanish_lf`, `spanish_lf2`, …) y fuerza ese idioma, en vez
  de renombrar/borrar una carpeta grande. Evita el bloqueo del publicador.
- `HeadlessRunner` y las lecturas de `--list-pairs`/`--list-engines` decodifican
  UTF-8; los acentos ya se ven bien en la UI.
- El backend emite progreso real de traducción leyendo `units.json`, y un
  latido durante la publicación de la inyección.
- El CLI se ejecuta sin buffer (`PYTHONUNBUFFERED=1`) para que los avisos
  aparezcan en la GUI.
- Se mantiene el wrapper `jugar_es.bat` con el idioma forzado real.

### Verificación

- Construcción PyInstaller final y arranque de la GUI bajo Wine.
- Captura de la ventana: “Inglés a Español”, SDK incluido y OPUS instalados.
- Backend Windows: etapas 1–5, progreso por unidades y `RESULT` correcto.
- Segunda inyección sobre una copia con `tl/spanish`: publica `spanish_lf`
  sin bloquearse.

No se modificó el proyecto Linux ni sus traducciones.

## Fase 16.22 — WinError 193 y fallback del motor

### Problema

En Windows, al marcar “usar el motor del propio juego”, el motor podía no ser
ejecutable:

```text
[WinError 193] Formato EXE erróneo en %1
```

`subprocess` lanzaba `OSError` directamente, fuera del manejo de
`LinguaForgeError`; la extracción abortaba y no se intentaba el SDK.

### Corrección

- `sdk.run` convierte `OSError` en `LinguaForgeError` con el detalle real.
- Si el motor del juego falla por cualquier motivo (arquitectura, plataforma,
  WinError 193, etc.), el CLI cae automáticamente al SDK de Ren'Py.
- En Windows, `materialize_game_engine_sdk` comprueba que existan binarios
  Windows (`lib/*/python.exe` o `renpy.exe`) antes de intentar usarlo.
- El mensaje indica la causa y la estrategia final:
  `SDK (motor del juego no nativo)`.

### Verificación

- DDLC con `--game-engine` bajo Wine: WinError 193 y caída automática al SDK.
- Resultado: **11 465 unidades**, sin abortar.
- Prueba unitaria de `OSError` en `sdk.run`.
- Prueba unitaria del fallback en CLI.

El original no se toca y la suite Linux sigue pasando.

## Fase 16.23 — WinError 5 y guardado concurrente

### Problema

En Windows, mientras la GUI leía `units.json` para mostrar progreso, el CLI
podía fallar al publicar el archivo temporal:

```text
[WinError 5] Acceso denegado:
.units.json.tmp-... -> units.json
```

El guardado usaba `os.replace` directo y el lector de progreso podía abrir el
destino en ese instante. Antivirus/indexadores de Windows también pueden
retener el archivo unos milisegundos.

### Corrección

- `portability.atomic_replace` reintenta `os.replace` ante
  `PermissionError`/WinError 5 o 32, con espera progresiva.
- Ya no se borra el destino antes del reemplazo.
- El temporal no bloquea el guardado si su limpieza falla.
- El backend de progreso tolera lecturas fallidas y sigue reintentando; el
  CLI no se detiene por una lectura de la GUI.

### Verificación

- Backend Windows completo con DDLC: **11 465 unidades traducidas**, copia e
  inyección terminadas, sin WinError 5.
- Prueba unitaria de reintentos de `atomic_replace`.
- La traducción y la GUI siguen funcionando en Linux/Wine.

## Fase 16.24 — Lanzador Linux y OpenGL en Wine

### Problema

Al abrir la copia traducida de DDLC con el `.exe` de Windows bajo Wine:

```text
error: No matching GL pixel format available
```

No era un fallo de la traducción: el DDLC original, sin traducir, falla
exactamente igual. Ren'Py 6.99/SDL2 pide un formato de píxel sin aceleración
(`WGL_NO_ACCELERATION_ARB`) y el backend EGL de Wine solo ofrece formatos
acelerados. En Windows nativo no ocurre.

DDLC incluye binarios Linux (`DDLC.sh` y `lib/linux-*`), pero al copiar desde
Windows/Wine se perdía el bit de ejecución y el backend solo generaba
`jugar_es.bat`; por eso el botón «Abrir juego» terminaba arrancando el `.exe`
bajo Wine.

### Corrección

- `gui_backend._write_launcher` genera también `jugar_es.sh` cuando la copia
  trae un lanzador Linux. El script repara los permisos de `*.sh` y
  `lib/linux-*` en cada arranque.
- `jugar_es.sh` se escribe con LF y se marca ejecutable; `jugar_es.bat`
  conserva CRLF.
- Bajo Wine, «Abrir juego» convierte la ruta con `winepath -u` y ejecuta
  `start /unix /bin/sh <script>`, sin depender del bit `+x`.
- El GUI Linux acepta `.sh` aunque hayan perdido el permiso y lo repara.

### Verificación

- DDLC original bajo Wine: mismo error GL (confirma que no es la traducción).
- DDLC traducido con `jugar_es.sh`: menú en español, sin traceback.
- Backend Windows/Wine: 11 465 unidades, copia e inyección, wrappers
  `jugar_es.sh` (LF, 0755) y `jugar_es.bat` (CRLF).
- Suite **498 passed, 4 skipped**; shellcheck limpio.

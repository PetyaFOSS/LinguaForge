# Progreso

## Fase 0 — Referencia y esqueleto ✅ (2026-11-24)

### Hecho

- Referencia clonada en `~/references/translate-renpy` (fuera del repo),
  commit `6e04748f0f5f961e16f31f180e7ca761140df51b`.
  - Licencia leída: **MIT**, `Copyright (c) 2025 teolin`.
  - No se copió código; solo inspiración del pipeline
    Config → Extract → Translate → Correct → Merge. Registrado en
    `CREDITS.md` y `docs/DECISIONS.md`.
- Esqueleto de carpetas de la sección 4.
- `pyproject.toml` con hatchling, `requires-python = ">=3.11,<3.14"`,
  extras, package-data para `src/linguaforge/data/*.csv` y la sección
  `[tool.pytest.ini_options]` exacta.
- `core/models.py` con todos los tipos de la sección 5 y `core/errors.py`.
- `tests/conftest.py` con `--run-benchmark`, skips con motivo y fixtures
  `sample_game`, `golden_tl_dir`, `sdk_path`.
- `tests/test_models.py`, glosario semilla, `README.md`, `CREDITS.md`,
  `LICENSE` (MIT), `docs/DECISIONS.md`, `.gitignore`.
- Entorno de pruebas: Python **3.12.16** vía `uv`, en `.venv/`.

### Verificaciones ejecutadas

- `python -c "import linguaforge"` → `0.1.0 1`.
- `python -m pip install -e ".[dev]"` → OK.
- `pytest -q` → `4 passed` (sin warnings).
- Wheel con `linguaforge/data/glossary_slang_en_es.csv`.

---

## Fase 1 — Núcleo sin motor ✅ (2026-11-24)

### Hecho

- `core/placeholders.py`: `mask`, `unmask`, `restore`, `validate`,
  `token_spans`. Tokens `XPH{n}X` para etiquetas, interpolaciones, formatos
  printf y escapes `{{`, `[[`, `%%`, `\n`. La validación compara
  multiconjuntos (reordenar sí; perder, duplicar o inventar no).
- `core/glossary.py`: `GlossaryEntry` y `Glossary` con CSV (cabecera exacta),
  JSON (lista o `{"entries": [...]}`) y TBX 2.0. Carga del glosario semilla
  vía `importlib.resources`. Coincidencia exacta y en frase con `whole_word`,
  `case_sensitive`, prioridad y desempate por longitud. `dnt` fuerza
  `target = source`.
- `core/translation_memory.py`: `TMEntry` y `TranslationMemory` sobre SQLite.
  Al abrir ejecuta `PRAGMA journal_mode=WAL` y `PRAGMA synchronous=NORMAL`.
  `source_norm` colapsa espacios; índice único
  `(src_lang, tgt_lang, source_norm, quality)`. Búsqueda exacta que prefiere
  `human`, y difusa con prefiltro SQL por longitud ±30 % antes de
  `SequenceMatcher`. Import/export CSV y TMX.
- `core/config.py`: carga de `linguaforge.toml`, valores por defecto y
  validación con rutas de clave en los mensajes (por ejemplo
  `chain.fuzzy_threshold debe ser número entre 0 y 1`).
- `core/provider_chain.py`: cadena configurable, fallback ante proveedores no
  disponibles o que lanzan excepciones, reintentos solo de red, máscara de
  placeholders y términos de glosario para proveedores automáticos,
  validación con un reintento, sugerencia difusa no final, lotes con
  checkpoint y paralelización solo de proveedores de red.
- `core/plugin_loader.py`: descubrimiento por entry points
  (`linguaforge.engines`, `linguaforge.providers`) y por carpeta local
  (`~/.config/linguaforge/plugins/` o `%APPDATA%\linguaforge\plugins\`),
  rechazo de `api_version != 1`, y selección del motor con mayor confianza
  (mínimo 0.5).
- `engines/base.py` y `providers/base.py`: interfaces exactas de la sección 6.
- `errors.py` ampliado con `GlossaryError` y `TranslationMemoryError`.
- Tests: `test_placeholders.py`, `test_glossary.py`,
  `test_translation_memory.py`, `test_provider_chain.py`,
  `test_core_isolation.py`, más `test_config.py` y `test_plugin_loader.py`
  (ver desviaciones).

### Lo que pasa (resultado real)

```
........................................................................ [ 76%]
......................                                                   [100%]
94 passed in 0.06s
```

- 0 omitidos y 0 warnings en la suite.
- `test_translation_memory.py` afirma explícitamente que
  `PRAGMA journal_mode` devuelve `wal`.
- `test_core_isolation.py` recorre todos los `.py` de
  `src/linguaforge/core/` y falla si aparece `renpy` (case-insensitive) o una
  importación de `linguaforge.plugins`.
- `python -m compileall -q src tests` → OK.
- `grep -rin renpy src/linguaforge/core/` → sin coincidencias.
- `grep -rn linguaforge.plugins src/linguaforge/core/` → sin coincidencias.
- `uv build --wheel` → OK; el wheel contiene los seis módulos de núcleo
  nuevos, las dos interfaces y el CSV semilla.

### Lo que no se probó (y por qué)

- **Proveedores reales** (`glossary_provider`, `tm_provider`,
  `argos_provider`, `manual_provider`): pertenecen a la Fase 2. La cadena se
  probó con proveedores falsos deterministas.
- **Argos Translate**: no estaba instalado en el venv durante la Fase 1;
  se instaló y probó en la Fase 2.
- **SDK de Ren'Py**: no se ejecutó; el plugin es Fase 3.
- **Entry points instalados**: el descubrimiento por carpeta local está
  probado; no hay ningún paquete de terceros con entry points instalado en
  este entorno, así que esa vía no se ejecutó de extremo a extremo.
- **Timeout de 30 s**: la ruta existe, pero no se probó con una llamada de red
  realmente bloqueada. Los reintentos y el backoff sí se probaron con un
  proveedor falso (3 llamadas, esperas 1 s y 2 s).
- **Windows**: no hay máquina disponible; las rutas usan `pathlib` y
  `os.name`, pero no se ejecutaron allí.
- **Benchmark de TM**: es Fase 4 y no se ejecutó.

### Pendiente

- **Fase 3**: plugin Ren'Py y fixtures reales.
- **Fase 4**: CLI, pipeline completo, `units.json`, E2E y benchmark.
- **Fase 5**: Apertium, Ollama, LibreTranslate, cloud.
- **Fase 6**: README completo y documentación final.

---

## Fase 2 — Proveedores offline ✅ (cerrada en Fase 2.2)

### Hecho

- `providers/glossary_provider.py`: coincidencia exacta de la unidad completa,
  `final=True`, `UnitStatus.GLOSSARY`, respeta `case_sensitive`, `priority` y
  `dnt`.
- `providers/tm_provider.py`: exacta `human` (`TM_EXACT`/1.0/final), exacta
  `machine` (`MT`/0.9/final), difusa (`TM_FUZZY`, no final) y
  `record()` para `REVIEWED`/`MT` con calidad `human`/`machine`.
- `providers/argos_provider.py`: import perezoso, disponibilidad por par,
  caché de modelos por proceso con `threading.Lock`, traducción unidad por
  unidad, errores por unidad y log INFO con unidades/segundo. No descarga
  nada al traducir.
- `providers/manual_provider.py`: `needs_review`, `export_rows`,
  `write_csv` con la cabecera exacta y `apply_import` con `ImportReport`.
- Tests nuevos: `test_glossary_provider.py`, `test_tm_provider.py`,
  `test_manual_provider.py`, `test_argos_provider.py` y
  `test_chain_offline.py`.
- Argos instalado en el venv: **1.11.0**, paquete en→es instalado con la API
  real. Detalles y salidas literales en `docs/DECISIONS.md`.

### Resultado real

```
........F............................................................... [ 56%]
.......................................................                  [100%]
=================================== FAILURES ===================================
_________________ test_argos_through_chain_keeps_placeholders _________________
...
FAILED tests/test_chain_offline.py::test_argos_through_chain_keeps_placeholders
1 failed, 126 passed in 2.61s
```

- **126 passed, 1 failed, 0 skipped.** Argos está instalado, así que los tests
  `argos` se ejecutaron y no se omitieron.
- El fallo es el exigido en el punto (c): con
  `"Hello, {b}[player]{/b}!"`, Argos devuelve
  `¡Hola, XPH0XXPH1XPH2X!` (corrompe `XPH2X`), la cadena reintenta una vez y
  deja la unidad en `ERROR` con `notes="placeholders alterados por argos"`.
  No se debilitó el test ni se modificó el núcleo.
- Mini-corpus Argos de 20 frases con placeholders: **1/20 en ERROR (5 %)**;
  el único error fue `u6` (`"Literal {{braces}} and [[brackets]]."`).
- `git diff --stat -- src/linguaforge/core src/linguaforge/engines
  src/linguaforge/providers/base.py` → vacío.
- `python -m pip install -e ".[dev]"` y
  `python -m compileall -q src tests` → OK.
- `test_core_isolation.py` sigue en verde.

### Lo que no se probó

- **Windows**: sin máquina disponible.
- **Otros pares de idiomas de Argos**: solo se instaló y probó `en→es`.
- **SDK de Ren'Py**: es Fase 3.
- **Corpus largos de Argos**: solo el mini-corpus de 20 frases y pruebas
  unitarias; no hay benchmark de rendimiento.
- **Timeout real de red**: sin probar con una conexión bloqueada.
- **Entry points de terceros**: sigue sin haber un paquete externo instalado
  que los use.

### Pendiente

- **Fase 3**: plugin Ren'Py (`sdk.py`, detector, `tl_parser`, extractor,
  injector, archives) y fixtures reales.
- **Fase 4**: CLI, pipeline completo, `units.json`, E2E y benchmark.
- **Fase 5**: Apertium, Ollama, LibreTranslate, cloud.
- **Fase 6**: README completo y documentación final.
- **Limitación conocida**: el formato `XPH{n}X` se corrompe con tokens
  adyacentes en Argos; resuelta en la Fase 2.2 con fusión y respaldo por
  segmentos (ver abajo).

---

## Fase 2.2 — Cierre de Fase 2 ✅

### Hecho

- `core/placeholders.py`: fusión de placeholders adyacentes en un solo token
  `XPH{n}X`; `unmask()`/`validate()` conservan firma y semántica; nueva
  `has_stray_chars()`.
- `core/provider_chain.py`: eliminado el reintento por placeholders alterados;
  detección de tokens alterados o residuos; respaldo por segmentos con una
  sola llamada al mismo proveedor por lote, conservación de espacios,
  corrección de puntuación, `MT`/confianza 0.4/`notes="traducción por
  segmentos"`; error final si el respaldo falla.
- Protección de términos de glosario unificada con los placeholders: los
  términos adyacentes se fusionan y se restauran con su `target`.
- `providers/argos_provider.py`: mitigación acotada de Stanza con
  `download_method=DownloadMethod.NONE` durante la traducción, restaurada al
  terminar.
- Corpus sintético movido a `tests/fixtures/token_corpus_en.json` (60 frases).
- Tests nuevos/actualizados: `test_placeholders.py`,
  `test_provider_chain.py`, `test_chain_fallback.py`,
  `test_argos_provider.py` y `test_chain_offline.py`.

### Resultado real

```
........................................................................ [ 51%]
...................................................................      [100%]
139 passed in 3.74s
```

- **139 passed, 0 failed, 0 skipped.** Los tests `argos` se ejecutaron.
- Corpus Argos de 60 frases: **0 ERROR, 0 residuos, 0 placeholders perdidos**;
  **2 frases usaron el respaldo** (`c20`, `c41`).
- Mini-corpus Argos de 20 frases: **0/20 en ERROR**.
- El test (c) existente `test_argos_through_chain_keeps_placeholders` pasa
  sin modificarlo.
- `test_core_isolation.py` sigue en verde.

### Stanza

- Sin neutralización y con `connect`/`getaddrinfo` bloqueados, Argos lanza
  `ConnectionError` en **0.032 s** en dos procesos limpios; no devuelve
  resultado válido.
- Mecanismo documentado: `stanza.Pipeline(..., download_method=...)` con
  `DownloadMethod.NONE` (también `None`/`REUSE_RESOURCES`). Aplicado solo
  dentro de `argos_provider` y restaurado al salir.
- Con la mitigación, la primera llamada devuelve `Hola.` en **0.692 s** y el
  test con `connect`/`getaddrinfo` bloqueados pasa.

### Lo que no se probó

- **Windows**.
- **Otros pares de idiomas de Argos** distintos de `en→es`.
- **SDK de Ren'Py**: es Fase 3.
- **Juego real**: `DEEP_VAULT_69-0.7.7-pc` solo tenía `archive.rpa`, sin `.rpy`.
- **Benchmark de rendimiento** de la TM/Argos: es Fase 4.
- **Entry points de terceros**.

### Pendiente

- **Fase 3**: plugin Ren'Py.
- **Fase 4**: CLI, pipeline completo, `units.json`, E2E y benchmark.
- **Fase 5**: Apertium, Ollama, LibreTranslate, cloud.
- **Fase 6**: README completo y documentación final.

---

## Fase 3 — Plugin Ren'Py ✅

### Hecho

- `sdk.py`: localización por CLI/TOML/`RENPY_SDK`/PATH, versión, ejecución con
  lista de argumentos y `shell=False`, timeout y versión del motor del juego.
- `detector.py`: 0.95 con `.rpy`/`.rpyc`, 0.6 solo con `.rpa`, 0.0 en el resto;
  detalles con conteos y versión del motor.
- `archives.py`, `workspace.py` (modos `scripts`/`full`, symlinks para
  archivos grandes, nunca directorios).
- `tl_parser.py`: tokenizador por posiciones absolutas, round-trip byte a byte,
  diálogo, cadenas, duplicados, escapes, comillas triples, estructuras opacas
  con warning.
- `extractor.py`, `injector.py`: extracción real, avisos, respaldo,
  publicación casi atómica, `dry_run` y `set_default_language`.
- `RenpyPlugin` y entry point `linguaforge.engines`.
- Fixture propio (`script.rpy`, `options.rpy`, `screens.rpy`), validado con
  `lint`, y golden real generado con el SDK 8.4.1.25072401.
- Tests: detector, SDK, workspace, parser, extractor, injector, plugin,
  integración con SDK real y juego real opcional.

### Resultado real

```
........................................................................ [ 38%]
........................................................................ [ 77%]
..........................................                               [100%]
186 passed in 9.64s
```

- **186 passed, 0 failed, 0 skipped** con `RENPY_SDK` y
  `LINGUAFORGE_TEST_GAME` definidas.
- Golden: 4 archivos, 334 unidades únicas; round-trip byte a byte.
- Juego real: 12 unidades, 25.0 % con placeholder, 0.0 % adyacentes;
  hash del juego idéntico antes/después, sin `game/tl/` nuevo; `extract`
  2.75 s.
- 3c: 12 unidades extraídas, 3 con placeholder; muestra 3/3; 0 ERROR,
  0 residuos, 0 respaldos; cadena 1.86 s.

### Lo que no se probó

- **Windows**.
- **Otras versiones del SDK** distintas de 8.4.1.25072401.
- **Otros juegos**; el juego real de prueba solo contiene `archive.rpa`, no
  `.rpy`, y aporta 12 unidades.
- **Desempaquetado de `.rpa`**: fuera del MVP.
- **CLI completa y pipeline E2E**: Fase 4.
- **Benchmark**: Fase 4.

### Pendiente

- **Fase 4**: CLI, pipeline completo, `units.json`, E2E y benchmark.
- **Fase 5**: Apertium, Ollama, LibreTranslate, cloud.
- **Fase 6**: README completo y documentación final.

---

## Fase 4 — CLI, pipeline y benchmark ✅

### Hecho

- `core/project.py`: estructura del proyecto, `Project.create/load`, rutas,
  TM única, `load_units/save_units` atómicos con schema 1.
- `core/pipeline.py`: `extract`, `translate`, `review_import`, `inject`;
  proveedores integrados/descubiertos, checkpoint por lote, TM machine/human,
  idempotencia y `--offline`.
- `cli.py`: todos los subcomandos, códigos de salida, PO, import/export de
  glosario/TM, `models install argos` y `doctor`.
- Entry point `linguaforge = "linguaforge.cli:main"`.
- Tests: `test_project.py`, `test_pipeline.py`, `test_cli.py`,
  `test_e2e.py`, `test_tm_benchmark.py` y la ampliación de
  `test_sdk_integration.py`.

### Resultado real

```
204 passed, 1 skipped in 11.63s
```

- 1 omitido: `test_tm_benchmark.py`, porque solo corre con
  `--run-benchmark`.
- Con `pytest --run-benchmark -s tests/test_tm_benchmark.py`: 1 passed en
  263.24 s.
- Benchmark: **262.706 s totales, 2627.06 ms por consulta fuzzy**.
  Por encima de 50 ms; propuesta no implementada: índice/columna de longitud
  o caché por lote.
- `linguaforge detect tests/fixtures/renpy_sample_game`:

  ```
  renpy 0.95
  ```

  código 0.
- `doctor` (con `RENPY_SDK`) informa Python 3.12.16, SDK 8.4.1.25072401,
  Argos 1.11.0, Stanza 1.10.1, par en→es, Apertium no encontrado, motor
  `renpy` y proveedores `argos/glossary/manual/tm` con api 1.
- E2E con SDK/proveedor falsos y flujo real por CLI: OK.
- `pytest` con `RENPY_SDK` y `LINGUAFORGE_TEST_GAME`: los tests `sdk` y
  `argos` se ejecutaron.

### Lo que no se probó

- Windows.
- Otras versiones del SDK; solo 8.4.1.25072401.
- Apertium no está instalado.
- El benchmark es una sola pasada; no es una comparación estadística.
- Juego real: solo 12 unidades y 3 con placeholder; el E2E real queda
  limitado a esa muestra.
- Los subcomandos de modelos distintos de Argos y las Fases 5/6.

### Pendiente

- **Fase 5**: Apertium, Ollama, LibreTranslate, cloud.
- **Fase 6**: README completo y documentación final.

---

## Fase 4.1 — Optimización de la TM fuzzy ✅

### Hecho

- Perfilado de 50 000 entradas y 100 consultas 50/50 en
  `scratch/profile_tm.py`: 35.39 ms/consulta de línea base, 98.3 % en
  `SequenceMatcher`, 18 122 candidatos de media.
- O1: columna `length`, migración idempotente y índice
  `(src_lang, tgt_lang, length)`: 34.69 ms/consulta.
- O2: cotas `real_quick_ratio`/`quick_ratio`, matcher reutilizado y
  `ratio` solo para candidatos prometedores: **3.18 ms/consulta**.
- O3 no aplicado: el perfil exigido ya está por debajo de 50 ms; el
  prototipo de multiconjunto crecía 45.9 % y no mejoraba el caso del
  benchmark legado.
- `tests/test_tm_equivalence.py`: 2 000 entradas, 200 consultas, referencia
  ingenua, WAL y cotas de `quick_ratio`; verde.
- Test de migración de esquema antiguo y reapertura idempotente.

### Resultado real

```
207 passed, 1 skipped in 46.44s
```

- 1 omitido: benchmark, que solo corre con `--run-benchmark`.
- `pytest --run-benchmark -s tests/test_tm_benchmark.py`: 1 passed en
  137.83 s; **1372.19 ms/consulta** (benchmark legado con consultas del
  mismo vocabulario, distinto del perfil 50/50).
- `git diff --stat -- src` solo
  `src/linguaforge/core/translation_memory.py`.

### Lo que no se probó

- O3 no se implementó (no era necesario para el perfil; su prototipo no
  mejoraba).
- El benchmark legado sigue por encima de 50 ms; se reporta sin cambiar su
  distribución.
- Windows y otras cargas de TM.

### Pendiente

- **Fase 5**: Apertium, Ollama, LibreTranslate, cloud.
- **Fase 6**: README completo y documentación final.

---

## Fase 4.3 — Tope de candidatos fuzzy y benchmark realista ✅

### Hecho

- `chain.fuzzy_max_candidates` (entero >= 0, por defecto 2000; 0 = sin tope)
  validado en `config.py` con la ruta de la clave.
- `TranslationMemory.lookup_fuzzy(..., max_candidates=None)` selecciona los
  candidatos de longitud más cercana con desempate determinista por
  `source_norm`; registra DEBUG con los descartados.
- `Project.create` persiste el valor y `Project.tm` lo aplica a la instancia
  de TM; `TMProvider` lo hereda sin cambios en providers/pipeline.
- Benchmark `test_tm_benchmark.py` reescrito con S3 realista (20 000 entradas,
  100 consultas a/b/c), con y sin tope.
- Tests de tope, determinismo, longitud exacta, cap 0, log y validación de
  config.
- Medición adversa en `scratch/worst_case_cap.py`.

### Resultado real

```
216 passed, 1 skipped in 45.32s
```

- 1 omitido: benchmark, que solo corre con `--run-benchmark`.
- Benchmark S3 con tope 2000: **0.976 s, 9.76 ms/consulta**.
- Benchmark S3 sin tope: **1.704 s, 17.04 ms/consulta**.
- Peor caso S2/20 000/clase a con tope 2000: **463.46 ms de media, p95
  1221.62 ms** (n=100).
- Los tests `sdk` y `argos` se ejecutaron.
- `git diff --stat -- src`: solo `translation_memory.py`, `config.py` y
  `project.py`; `engines/`, `providers/` y `plugins/` vacíos.

### Lo que no se probó

- Windows.
- Otras distribuciones y tamaños fuera de la matriz 4.2.
- El peor caso adverso sigue por encima de 50 ms incluso con el tope; se
  reporta y no se optimiza más en esta fase.
- No se modificó `pipeline.py` porque no fue necesario para el cableado.

### Pendiente

- **Fase 5**: Apertium, Ollama, LibreTranslate, cloud.
- **Fase 6**: README completo y documentación final.

---

## Fase 5a — Proveedor Ollama ✅

### Hecho

- `providers/ollama_provider.py` con host validado, modelo obligatorio,
  temperatura/timeout/`num_ctx`, disponibilidad vía `/api/tags` y una petición
  `/api/chat` por unidad.
- Prompt con contexto (`context_prev`/`speaker`) y texto intacto; limpieza de
  comillas; errores por unidad sin excepción; logs sin texto del juego en INFO.
- Registro por entry point y en `pipeline._provider_classes()`; cambio mínimo
  justificado en `core/pipeline.py`.
- 15 tests con servidor HTTP falso local; cadena con placeholders, respaldo
  por segmentos y `max_workers` 1 vs 4.

### Verificación real

- Ollama 0.40.17 disponible; servidor temporal arrancado.
- `/api/tags`: `{"models":[]}`.
- `/api/chat` sin modelo: `{"error":"model 'no-such-model' not found"}`.
- Sin modelos instalados; no se descargó ninguno.
- Formato tomado de `https://docs.ollama.com/api/chat` (OpenAPI 0.1.0).

### Resultado real

```
231 passed, 1 skipped in 51.40s
```

- 1 omitido: benchmark.
- `doctor`: proveedores `argos`, `glossary`, `manual`, `ollama`, `tm`, todos
  api 1.
- `git diff --stat -- src`: solo `ollama_provider.py` y el registro en
  `pipeline.py`; `engines/`, `plugins/` y `providers/base.py` intactos.

### Lo que no se probó

- Un modelo Ollama real y la calidad de sus traducciones.
- GPU.
- Windows.
- Servidor real con modelos instalados; solo el falso local.

### Pendiente

- **Fase 5b**: siguientes proveedores/acciones de la Fase 5.
- **Fase 6**: README completo y documentación final.

---

## Fase 5b — Apertium y LibreTranslate ✅

### Hecho

- `providers/apertium_provider.py`: detección de binario/modo, tabla
  ISO 639-1→639-3, subprocess por unidad con stdin/stdout, `*` baja confianza
  a 0.3, errores y timeout por unidad.
- `providers/libretranslate_provider.py`: host http/https, `api_key_env` como
  nombre de variable, clave leída en cada petición y nunca registrada;
  `/languages` y `POST /translate` con `format=text`, errores por unidad.
- Registro en `pipeline.py`, entry points y extras sin dependencias.
- Tests con binario Apertium falso y servidor HTTP LibreTranslate local;
  placeholders y respaldo por segmentos en ambos.
- `test_plugin_loader.py` limpiado para comprobar pertenencia y unicidad.

### Verificación

- Apertium no instalado; interfaz tomada de manpage Debian
  `apertium 3.9.12-2+b2` (actualizado 2026-06-28).
- LibreTranslate sin servidor local; formato de la API Reference oficial,
  consultada 2026-11-24.

### Resultado real

```
245 passed, 1 skipped in 56.68s
```

- 1 omitido: benchmark.
- `doctor`: `apertium`, `argos`, `glossary`, `libretranslate`, `manual`,
  `ollama` y `tm`, todos api 1.
- `src/` solo añade los dos providers y el registro en `pipeline.py`;
  `engines/`, `plugins/` y `providers/base.py` intactos.

### Lo que no se probó

- Apertium real y sus pares/modos; no está instalado.
- LibreTranslate real, calidad y API keys reales.
- Windows, GPU y cargas reales.

### Pendiente

- **Fase 5c**: siguiente parte de la Fase 5.
- **Fase 6**: README completo y documentación final.

---

## Fase 5c — Cloud stub y cierre de Fase 5 ✅

### Hecho

- Apertium: se pasa `-u`; un `*` residual se trata como error y no llega al
  target. Test específico añadido.
- `providers/cloud_api_provider.py`: stub documentado con contrato JSON propio,
  `endpoint`, `api_key_env`, timeout, sin red en `is_available`, clave no
  expuesta.
- Registro en `pipeline.py` y entry point; extra `cloud` sin dependencias.
- Tests cloud con servidor local, `--offline` para cloud/Ollama/LibreTranslate
  y auditoría de clave centinela.

### Resultado real

```
257 passed, 1 skipped in 59.93s
```

- 1 omitido: benchmark.
- `doctor`: proveedores `apertium`, `argos`, `cloud`, `glossary`,
  `libretranslate`, `manual`, `ollama` y `tm`, todos api 1.
- Auditoría de claves:
  `LibreTranslate requests: 1`, `Cloud requests: 1`,
  `CLI exit: 0, 0`, `apariciones de la clave: 0`.
- `git diff --stat -- src`: solo `apertium_provider.py` (star), `cloud_api_provider.py`
  (nuevo) y `pipeline.py` (registro); `engines/`, `plugins/` y
  `providers/base.py` intactos.

### Lo que no se probó

- El cloud es un stub, no un servicio real.
- Apertium real y LibreTranslate real; calidad, claves y pares reales.
- Windows y cargas reales.

### Pendiente

- **Fase 6**: README completo y documentación final.
- Fin de la Fase 5.

---

## Fase 6 — Documentación y cierre del MVP ✅

### Hecho

- README completo: alcance, instalación, flujo real de seis comandos con
  salidas, tabla de proveedores, rendimiento, tests omitidos, seguridad,
  ejemplo de plugin ejecutable y limitaciones.
- `CREDITS.md` con la referencia MIT/commit y terceros (Argos, Stanza,
  Ren'Py SDK, Apertium, Ollama, LibreTranslate, cloud stub).
- `docs/DECISIONS.md` con índice y tabla final de desviaciones.
- `tests/test_docs.py`: ejemplo de plugin, comandos del CLI, licencia/commit y
  ausencia de rutas personales/claves.
- Apertium: `*` residual solo es error si supera el número de asteriscos del
  source; `*sigh*` se conserva.

### Resultado final

```
261 passed, 1 skipped in 60.51s
```

- 1 omitido: benchmark.
- `pip install -e ".[dev]"` y `compileall -q src tests`: OK.
- `doctor`: proveedores `apertium`, `argos`, `cloud`, `glossary`,
  `libretranslate`, `manual`, `ollama`, `tm`, todos api 1.
- Flujo real de seis comandos sobre una copia del fixture: 334 unidades,
  334 con target, review export/import y 4 archivos inyectados.

### Deudas abiertas

- Windows no probado.
- Apertium real no instalado; LibreTranslate sin servidor real; Ollama sin
  modelos; cloud es un stub.
- `.rpa` no se desempaqueta.
- El peor caso TM S2 con tope sigue por encima de 50 ms.
- No hay GUI ni otros motores/idiomas.

### Estado

MVP cerrado hasta la Fase 6. No se añadieron funcionalidades en esta fase.

---

## Fase 7 — Juegos reales ✅ (solo medición)

### Hecho

- Reconocimiento de solo lectura de A y B, versiones, espacio y hashes.
- Proyectos separados en `~/proyectos/prueba_juegoA` y `prueba_juegoB`.
- Extracción y estadísticas de A; B falla por `ModuleNotFoundError: saga`.
- Traducción glosario/TM/manual en A, muestra Argos real, dry-run e inyección
  sobre copia; no se ejecutó Argos completo ni se tocó el juego original.

### Resultado

- A: 12 unidades (todas `string`, todas de `renpy/common`), 25 % con
  placeholder, 0 % adyacentes, 0 `*`, 0 speakers; extract 2.765 s.
- B: 0 unidades; extract falla en `game/src/+config.rpy` por
  `ModuleNotFoundError: No module named 'saga'`.
- A `translate` glosario/TM/manual: 0 targets en 0.052 s.
- Muestra Argos A (12/12): 0 ERROR, 0 residuos, 0 respaldos; 1.94 s,
  6.19 u/s.
- A dry-run: 1 archivo; inyección en copia: 1 archivo, `tl/spanish` existe,
  lint código 0.
- Hashes originales A/B idénticos antes/después.
- Hallazgo 1: el aviso de `.rpa` no salta si el SDK genera solo `common.rpy`
  (clasificado como bug del proyecto, no corregido).
- Hallazgo 2: B es un problema del juego/SDK (módulo `saga`), no del pipeline.

### No probado

- Traducción completa con Argos (sin confirmación).
- Inyección de B (no hay unidades).
- GUI, otros SDK y calidad subjetiva.
- Memoria máxima (`/usr/bin/time` no está instalado).

### Deudas abiertas

- Bug del aviso de `.rpa` cuando solo se genera `common.rpy`.
- Juego B no extraíble con el SDK 8.4.1.
- A no expone contenido del juego con el SDK actual.

---

## Fase 7.1 — Diagnóstico ✅ (solo medición)

- B con `copy_mode="full"` sigue fallando: código 1, 0 unidades, 0.686 s,
  `ModuleNotFoundError: No module named 'saga'`; `full` no cambia el error.
- `game/src/` no existe físicamente en B; 0 `.py`; solo está `cache/`.
- A es un RPA-3.0 con 7 516 entradas: 1 453 `.rpy`, 1 490 `.rpyc`, etc.;
  el SDK 8.4.1 solo extrae 12 cadenas de `renpy/common`.
- Único SDK instalado: `renpy-sdk-bin 8.4.1.25072401-1` en `/opt`.
- Hashes A/B siguen idénticos.
- Se mantiene el bug del aviso de `.rpa` cuando solo se genera `common.rpy`.

### No probado

- Un SDK 8.5.2 u otra versión para A; no está instalado.
- Traducción completa con Argos.
- Inyección de B (sin unidades).
- Memoria máxima (`/usr/bin/time` no está instalado).
- GUI y calidad subjetiva.

---

## Fase 7.2 — SDK nuevo ✅ (solo medición)

- `~/sdks/renpy-8.5.3-sdk`: **Ren'Py 8.5.3.26051504**, posterior al motor
  de A (8.5.2.26010301); `/opt/renpy-sdk` sigue intacto en 8.4.1.
- A full con 8.4.1: 12 unidades `string`, 2 warnings, 1.899 s, código 0.
- A scripts con 8.5.3: 12 unidades `string`, 1 warning, 2.559 s, código 0.
- A full con 8.5.3: 12 unidades `string`, 1 warning, 1.660 s, código 0.
- B scripts con 8.5.3: 0 unidades, código 1, 0.645 s, mismo
  `ModuleNotFoundError: No module named 'saga'`.
- A sigue siendo solo `renpy/common`; no hay contenido real ni unidades
  suficientes para `real_stats`/Argos.
- Hashes A/B idénticos a la Fase 7.

### No probado

- Contenido real de A/B; el SDK no lo extrae.
- `real_stats`/Argos sobre contenido real (no hay unidades reales).
- Inyección de B (sin unidades) y traducción completa con Argos.
- Memoria máxima (`/usr/bin/time` no está instalado).

---

## Fase 7.3 — Aviso de extracción parcial ✅

- `archives.py` detecta `.rpa` + unidades solo de `renpy/common` (o sin
  origen `game/`) y `extractor.py` añade el aviso en español.
- Tests: con `.rpa`/common → aviso; con `.rpa` y script del juego → sin aviso;
  sin `.rpa`/common → sin aviso.
- A real: extract código 0, 12 unidades, 3 warnings, 1.894 s; hashes A/B
  idénticos.
- `pytest -q -ra`: **264 passed, 1 skipped** (benchmark).
- `git diff --stat -- src`: solo `archives.py` y `extractor.py`.

### No probado

- El aviso con otros formatos de archivo o juegos distintos de A.
- Extracción del contenido real de `.rpa`; sigue fuera del MVP.
- `real_stats`/Argos sobre contenido real; no hay unidades del juego.
- Memoria máxima (`/usr/bin/time` no está instalado) y calidad subjetiva.

---

## Fase 8 — Norika's Case ⛔ (detenida: extracción parcial)

- Reconocimiento: `detect` = `renpy 0.95`; 1 `.rpy` y 23 `.rpyc` fuera de
  `tl/`; 0 `.rpa`; `tl/` con `english` y `None` (sin `spanish`); 3.6 GB.
- Motor 8.3.2.24090902 (anterior al SDK 8.5.3.26051504).
- Hash previo y posterior idénticos: 5 007 archivos, 3 767 116 564 bytes,
  agregado `f06a770a...4ba5`.
- `extract` con SDK 8.5.3: código 0, **316 unidades** (`string`), 2 warnings,
  **3.063 s**, workspace 11 MB.
- Las 316 unidades son solo `renpy/common`; **0** de `game/`. Generó solo
  `tl/spanish/common.rpy`.
- Causa: `renpy translate` (`translate_list_files`) solo escanea `.rpy`,
  `.rpym` y `_ren.py`, y omite `tl/`; el juego solo trae `.rpyc`.
- Por la regla de parada no se ejecutaron stats, round-trip, Argos, traducción
  ni inyección.
- No se cambió `src/` ni `tests/`.

### No probado (por la parada)

- Estadísticas de placeholders y round-trip sobre texto real.
- Muestra Argos y traducción completa.
- `inject`, lint sobre copia y carga del juego.
- Memoria máxima y calidad subjetiva.

---

## Fase 8.1 — texto real de tl/english ✅ (solo medición)

- `tl/english`: 18 `.rpy`, 3 650 962 bytes; 17 con BOM.
- Estructura: 14 067 bloques de diálogo y 761 pares `old`/`new`.
- `serialize(parse(t)) == t`: 0 fallos en 18/18; round-trip con centinela:
  14 821 entradas, 0 solapamientos, 0 fallos; 14 warnings (12 opacos +
  2 “línea activa sin cadena”).
- Unidades extraídas: **14 821** (`dialogue` 14 065, `string` 756); faltan 7
  (5 cadenas por cabecera indentada y 2 diálogos por `nvl clear`).
- Placeholders: 8.3 % con placeholder, 0.4 % adyacentes reales (56 unidades,
  62 tokens fusionados), 0 fallos `mask`/`unmask`; longitudes 1/50/132/437;
  164 con `*`; 64.3 % con speaker; 47 speakers.
- Construcciones revisadas (`{=…}`, `[var!q]`, `[var!t]`, `[a[0]]`,
  `%(x)s`, `{#…}`, `{vspace=…}`, `{image=…}`): todas las encontradas se
  restauran intactas; ninguna rompe el enmascarado.
- Argos (muestra 600, semilla 42): 0 ERROR, 0 stray, 50 respaldos (todos en
  unidades con placeholder), 63.73 s, 9.41 u/s; estimación 1 574 s (~26 min).
- Parseo completo: 0.374 s, RSS ~31.8 MB.
- Hash del juego idéntico al de la Fase 8 (`f06a770a…`).

### No probado

- Traducción completa con Argos (sin confirmación).
- Inyección/lint sobre el juego a partir de `tl/english` (no hay proyecto con
  estas unidades).
- Corrección de los 7 casos no extraídos; no se toca código en esta fase.

---

## Fase 8.2 — Parser: cabeceras indentadas y sentencias intermedias ✅

- Bug 1 corregido: `_HEADER_RE` admite indentación; un `translate …:` con
  espacios iniciales ya se reconoce y el round-trip conserva la indentación.
- Bug 2 corregido: si entre el comentario y la línea activa hay una sentencia
  sin cadena (`nvl clear`, `$ …`), se conserva y se empareja el comentario con
  la siguiente línea activa que tenga cadena; sin unidad ni warning de pérdida.
- Tests nuevos: 2 parametrizados por bug + 1 combinado; 25 tests del parser.
- `pytest -q -ra`: **268 passed, 2 skipped** (sdk sin env; benchmark).
- `pip install -e ".[dev]"` y `compileall -q src tests`: código 0.
- Verificación real en `tl/english`: 18/18 archivos, 0 fallos de round-trip,
  **0 warnings**, **14 828 unidades** (14 067 diálogo + 761 cadenas),
  0 solapamientos y 0 fallos de centinela; 0 fallos `mask`/`unmask`.
- Solo cambia `tl_parser.py` en `src/`; `core/`, `engines/`, `providers/` y el
  resto de `plugins/` intactos.
- Hash del juego idéntico (`f06a770a…`).

### No probado

- Otros formatos de archivo de traducción fuera de `tl/english` de este juego.
- Comportamiento con cabeceras indentadas dentro de cadenas multilínea.
- Inyección/lint y traducción completa sobre estas unidades.

---

## Fase 8.3 — translate sobre .rpyc ✅ (solo medición)

- Lectura del SDK: `translate_list_files()` solo devuelve `.rpy`/`.rpym`/
  `_ren.py` y excluye `.rpyc` y el contenido de `.rpa`; `write_translates()`
  solo recorre los archivos de esa lista. `write_strings()` es independiente y
  por eso sí genera `common.rpy`.
- Pruebas en `/tmp/opencode`:
  - (a) Norika sin `tl/`: 0 bloques de diálogo; 1 bloque `strings:` (316
    `old`/`new`); solo `common.rpy`.
  - (b) Norika con `tl/english`: idéntico; `common.rpy` byte-idéntico.
  - (c) fixture compilado y sin `.rpy`: 0 diálogo; solo `common.rpy`.
  - (c+) fixture con `.rpy`: 13 bloques de diálogo y 4 de cadenas.
- Conclusión: `translate` **no** genera diálogo desde `.rpyc`; es un límite
  del SDK, no de Norika. `tl/english` no cambia el resultado.
- `common.rpy` con el mismo SHA-256 en las cuatro pruebas.
- Test con `LINGUAFORGE_TEST_GAME=Norika`: **1 failed, 268 passed, 1 skipped**;
  el fallo es `assert not (real/"game"/"tl").exists()` porque el juego ya trae
  `tl/english` y `tl/None`. La comprobación de hash `before == after` pasó; el
  original no se modificó.
- Hash del juego idéntico (`f06a770a…`).

### No probado

- Otros SDK de Ren'Py.
- Generación de diálogo desde `.rpyc` con parches o herramientas externas.
- Inyección/lint y traducción completa sobre estas unidades.

---

## Fase 8.4 — aviso para juegos compilados, test corregido y README ✅ (cierre del MVP)

- `archives.py`: nuevo `find_compiled_scripts` (`.rpyc` fuera de `tl/`) y
  `partial_extraction_warnings` ampliado: emite si hay `.rpa` o `.rpyc` fuera
  de `tl/` y ninguna unidad tiene origen `game/` (incluye 0 unidades). Firma
  sin cambios; `extractor.py` intacto.
- Texto del aviso actualizado para citar la causa real: `translate` solo lee
  `.rpy` en claro y no procesa `.rpyc` ni `.rpa`.
- Tests: 5 casos nuevos del aviso (texto propio) + comprobación del README en
  `test_docs.py`; `test_real_game_is_read_only` corregido para comparar el
  hash de `game/tl/` antes y después (válido con y sin `tl/`).
- README: sección «Alcance de esta versión» con la declaración exacta,
  subsección «Juegos probados» con tabla de conteos/estado y alcance de
  plataforma limitado a Arch Linux.
- Verificación: `pip install` y `compileall` código 0; `pytest` con
  `LINGUAFORGE_TEST_GAME` y `RENPY_SDK` → **275 passed, 1 skipped**; sin
  variables → **274 passed, 2 skipped**; `extract` en `prueba_norika84` → 316
  unidades, 3 warnings (incluido el nuevo), 2.841 s; hash del juego idéntico.
- `git diff --stat -- src`: solo `archives.py`; `core/`, `engines/`,
  `providers/` y `extractor.py` vacíos.

### Estado final del MVP

- **Cerrado:** fixture propio con flujo completo `extract → translate →
  inject → lint` y SDK real; tres juegos reales medidos y documentados; aviso
  honesto para juegos compilados; parser, placeholders y Argos validados con
  14 828 unidades reales de `tl/english` (0 fallos de round-trip, 0 ERROR en
  una muestra de 600).
- **Deudas abiertas:** `.rpa`/`.rpyc` no soportados (sin desempaquetado ni
  descompilación); Summertime Saga falla en el SDK (`No module named 'saga'`);
  DEEP_VAULT y Norika solo aportan cadenas del motor en el flujo normal; el
  flujo completo con un juego comercial no se ha probado; la traducción
  completa con Argos de Norika no se ejecutó (solo estimación); memoria máxima,
  GUI, calidad subjetiva y otros SDK no probados; alcance Arch Linux.

### No probado

- El flujo completo con un juego comercial real.
- La traducción completa con Argos de las 14 828 unidades.
- Memoria máxima (`/usr/bin/time` no está instalado).
- GUI y calidad subjetiva.

---

## Fase 9 — Bloom Again ✅ (solo medición)

- Reconocimiento: 14 `.rpy` y 14 `.rpyc` fuera de `tl/`, 0 `.rpa`,
  `tl/` solo con `None`, 1.6 GB; motor 8.3.4.24120703 y SDK 8.5.3.26051504.
- Hash previo y posterior:
  `4ba6c7ad80fca9c34d2305608a5ce75a5c7f6b8b3b38f31fb40e7acf173a36fd`
  (4 824 archivos, 1 684 768 481 bytes), idéntico.
- `extract`: 7 025 unidades (`dialogue=6 607`, `string=418`), 1 warning de
  fuente, 2.020 s, workspace 4.4 MB; 9 archivos generados.
- Placeholders: 13.2 % con placeholder; 0.9 % con adyacentes reales
  (64 unidades, 121 grupos); 1 700 etiquetas, 21 interpolaciones, 6 `%`;
  longitudes 1/48/135/307; 43 con `*`; 5 614 con speaker (39 distintos);
  `mask`/`unmask` sin fallos. Construcciones revisadas: todas intactas.
- Parser: 9 archivos, 0 fallos de round-trip, 0 warnings, BOM 9/9.
- `translate --chain glossary,tm,manual --offline`: 0 targets, 10.740 s.
- Muestra Argos (300 + 300, semilla 42): 0 ERROR, 0 stray, 22 respaldos (todos
  con placeholder), 20.50 s, 29.27 u/s, estimación 240.02 s (~4 min). No se
  ejecutó la traducción completa.
- Inyección: `--dry-run` 9 archivos; copia temporal con
  `build_game_copy(mode="scripts")` + `inject` → 9 archivos y `tl/spanish/`
  con 9 archivos; hash del original intacto.
- `lint`: código 0; 0 errores y 2 296 mensajes idénticos (2 067 de imagen)
  con y sin `tl/spanish` (modo `scripts` sin imágenes); `tl/spanish` no
  añade avisos.
- Memoria: RSS 35 268 KB (estadísticas), 54 296 KB (glosario/TM),
  1 200 796 KB (muestra Argos).
- Solo se modificaron `docs/DECISIONS.md` y `docs/PROGRESS.md`.

### No probado

- Traducción completa con Argos (falta confirmación explícita).
- Inyección con targets reales (la muestra no se persistió).
- Prueba de arranque/GUI y calidad subjetiva.
- Otros SDK.

---

## Fase 9.1 — traducción completa e inyección real ✅

- El proyecto partía de 7 025 unidades `pending` y 0 targets.
- Traducción completa `glossary,tm,argos,manual --offline`: **7 025 mt**, 67
  respaldos por segmentos, 0 errores, 0 residuos; **233.383 s**, 30.10 u/s,
  RSS máximo 1 302 636 KB.
- Idempotencia: segunda pasada 0.082 s, 0 lotes/0 unidades de Argos y
  `units.json` con el mismo hash.
- Reanudación: copia con `pending`; `--force` interrumpido a los 4.7 s dejó
  64 mt/6 961 pending; el relanzamiento tardó 221.5 s y terminó con 7 025 mt,
  0 ids perdidos, 0 extra y 0 targets previos modificados.
- Integridad: 0 fallos de multiconjunto de placeholders, 0 targets vacíos,
  0 `*` de más; ratio 0.231/1.000/1.311/7.250; 495 `target == source`
  (281 solo placeholders, 25 nombres propios, 189 otros).
- Revisión: CSV/PO reimportados sin cambios (0/7 025/0); 20 filas modificadas
  → 20 actualizadas, 20 `reviewed`; TM con 20 `human` y 6 550 `machine`; una
  nueva pasada no sobrescribe las revisadas.
- Inyección real en copia: 9 archivos; 7 025 esperadas/7 025 entradas, 0
  missing, 0 mismatch, 0 fallos de round-trip; 20 marcadores `reviewed`
  presentes; hash del original intacto.
- `lint`: código 0 en las copias inyectada, base y con idioma por defecto;
  2 296 mensajes (2 067 de imagen), 0 prefijos `error:`/`warning:` y 0
  menciones a `tl/spanish`; idénticos.
- `--set-default-language`: 10 `.rpy`, `zz_linguaforge_lang.rpy` con
  `define config.default_language = "spanish"`, aceptado por `lint`.
- Corrección de la Fase 9: el «74 avisos» era parcial; el total real es 2 296
  mensajes (2 067 de imagen).
- Tamaños finales: `units.json` 3 278 808 bytes, `tm.sqlite` 2 412 544 bytes,
  proyecto 12 MB.
- Solo se modificaron `docs/DECISIONS.md` y `docs/PROGRESS.md`.

### No probado

- Arranque/GUI con una copia `full` (solo se describió el comando).
- Calidad subjetiva de la traducción.
- Otros SDK.

---

## Fase 9.2 — inyección en copia jugable ✅

- Copia `~/proyectos/bloom_jugable` verificada: `game/` existe, **sin**
  `game/tl/spanish/` y con lanzador `BloomAgain.sh` (ejecutable).
- Hash del original antes y después:
  `4ba6c7ad80fca9c34d2305608a5ce75a5c7f6b8b3b38f31fb40e7acf173a36fd`
  (4 824 archivos, 1 684 768 481 bytes), **idéntico**.
- Inyección directa con el plugin desde `scratch/` (sin `linguaforge inject`),
  usando las unidades y el workspace del proyecto, con
  `set_default_language=True`:
  - `dry_run=True` reportó **10 archivos** (9 generados +
    `zz_linguaforge_lang.rpy`).
  - Inyección real: **10 archivos**, sin backup; `game/tl/spanish/` con
    **10 `.rpy`**.
- Re-parseo de los 10 archivos: **7 025 entradas**, 0 fallos de
  decodificación, **0 missing**, **0 mismatch** frente a `units.json`;
  los 20 marcadores `reviewed` presentes; round-trip de identidad y de
  targets con **0 fallos**.
- `zz_linguaforge_lang.rpy` existe y contiene
  `define config.default_language = "spanish"`.
- `renpy.sh ~/proyectos/bloom_jugable lint` con SDK 8.5.3: **código 0**;
  **43 mensajes** de lint, **0 de imagen**, **0** con prefijo
  `error:`/`warning:`, **0** menciones a `tl/spanish`.
- Lanzador: **`BloomAgain.sh`**. Comando:
  `cd ~/proyectos/bloom_jugable && ./BloomAgain.sh`.
- No se abrió la GUI. Solo se modificó `docs/PROGRESS.md` en esta fase.

### No probado

- Arranque visual/GUI y calidad subjetiva.

---

## Fase 10.0 — lanzador gráfico e instalador de modelos ✅

- Archivos nuevos: `scripts/install_models.sh`, `scripts/linguaforge_gui.sh`,
  `scripts/lib/langs.sh`, `tests/test_scripts.py`, `docs/CREDITS_MODELS.md`.
- Dependencias: `zenity 4.2.2`, `python3 3.14.10`, `jq 1.8.2` y
  `shellcheck 0.11.0`. `doctor` no lista `opus_mt`; OPUS-MT queda como
  «no disponible (requiere Fase 10.1)».
- `install_models.sh --dry-run --model all`: código 0, plan con ambos
  repositorios, licencia CC-BY-4.0, espacio libre y tamaño `desconocido` sin
  red; no crea directorio ni log. La descarga real no se ejecutó.
- Flujo `--headless` con SDK falso sobre el fixture: **334 unidades `mt`**,
  `jugar_es.sh` con `RENPY_LANGUAGE=spanish` y `exec ./game.sh`; progreso
  monótono; hash del juego original intacto.
- Cancelación + reanudación: SIGINT dejó **64 mt / 270 pending**; la
  reanudación terminó las 334 sin modificar los targets previos.
- Flujo interactivo con zenity falso: selecciona juego/SDK/idioma/motor,
  muestra el resumen y cancela sin crear la copia.
- `bash -n` y `shellcheck -x`: **0 errores**.
- `pytest -q -ra`: **285 passed, 2 skipped** (sdk del juego real sin
  `LINGUAFORGE_TEST_GAME` y benchmark).
- No se modificó `src/`; `git diff --stat -- src` vacío.

### No probado

- GUI real con zenity en pantalla.
- Descarga real de modelos OPUS-MT y prueba de humo real.
- Modelo `opus-mt-tc-big-en-es` descargado.
- Plataformas fuera de Arch Linux.

---

## Fase 10.0b — UX de selección de carpetas ✅

- Instrucciones previas en `zenity --info` y en terminal para juego y SDK.
- Carpeta inicial: última válida, `$HOME/proyectos` o `$HOME`.
- Alternativa «Escribir la ruta a mano» y confirmación con detección.
- Autocorrección de rutas dentro de `game/` con confirmación.
- Errores no fatales con reintento (máx. 3); `launcher.conf` inválido se
  descarta y se vuelve a preguntar; el conf guarda `GAME=` y `SDK=`.
- Test zenity falso: `.../game/tl/None` → autocorrección; misma carpeta
  juego/SDK → error y reintento; SDK recordado inválido descartado; sin copia;
  hash del original intacto.
- `pytest -q -ra`: **285 passed, 2 skipped**; `shellcheck` 0; `src` sin
  cambios.

### No probado

- Título visual real del selector de zenity (se abrió y se cerró por timeout).
- GUI real completa en pantalla.

---

## Fase 10.0c — Corrección del motor en zenity ✅

- La GUI real devolvía `TRUE` en el radiolist porque `--print-column=1` lee la
  columna de selección. Corregido a `--print-column=2` (Motor).
- Añadido error específico para `TRUE`/`FALSE`/vacío y reintento.
- Test zenity falso verifica `--print-column=2` en la línea del radiolist.
- `pytest -q -ra`: **285 passed, 2 skipped**; `shellcheck` 0.
- `src` sin cambios.

---

## Fase 10.1 — Proveedor OPUS-MT ✅

- Proveedor `opus_mt` en `src/linguaforge/providers/opus_mt_provider.py`:
  CTranslate2+SentencePiece perezosos, config validada, `</s>` obligatorio,
  `target_token` opcional, errores por unidad, confianza 0.5.
- Modelo base real instalado; big no instalado. `doctor` lista
  `opus_mt(api 1)`.
- 17 tests del proveedor, incluido el real de 20 frases:
  **0.0686 s total / 0.0034 s por frase** tras warm-up.
- GUI: fila OPUS-MT disponible con el modelo base; oferta de instalación para
  big; test con zenity falso; E2E headless con `opus_base`.
- Installer: smoke test con `</s>`, falla vacío/idéntico y guarda
  `target_token` null/token.
- `pytest -q -ra`: **305 passed, 2 skipped**; no hubo skips `opus`.
- `pip install -e ".[dev,opus]"`, `compileall` y `shellcheck`: código 0.
- `src` solo cambia `opus_mt_provider.py` (nuevo) y `pipeline.py` (2 líneas).

### No probado

- Modelo `opus-mt-tc-big-en-es` (no instalado): descarga y traducción reales.
- Recorrido visual completo de la GUI real.
- Calidad subjetiva más allá de las 20 frases de prueba.

---

## Fase 10.2 — Soporte para .rpa ✅

- `rpa_extractor.py` (stdlib): RPA-3.0/2.0, índice zlib+pickle, XOR de
  offsets/longitudes con la clave, unpickler restringido y protección de rutas.
- Extractor: rama RPA-only (`<2` `.rpy`/`.rpyc` sueltos), desempaqueta en
  `workspace/game_unpacked/`, ejecuta el SDK allí, copia `tl/spanish`, limpia
  y avisa de la extracción.
- Inyector: escribe `game/tl/spanish/` junto al `.rpa`; nunca toca el `.rpa`.
  Test de prioridad física con marcador `PHYSICAL_MARKER` vs `RPA_MARKER`.
- Fixture `renpy_rpa_game`: 6 828 bytes, 7 entradas, RPA-3.0, clave
  `0xDEADBEEF`, SHA-256 `759931c8…1a2177`.
- Flujo CLI completo: 334 unidades, extract con aviso, translate
  `opus_mt,manual` → 334 `mt` con `provider="opus_mt"`, inject 4 archivos;
  `.rpa` intacto; `game_unpacked` limpio.
- `pytest -q -ra`: **312 passed, 2 skipped**; `compileall` 0.
- No se tocaron `providers/` ni `core/translation_memory.py`.

### No probado

- Flujo completo sobre DEEP_VAULT real (solo índice leído: 7 516 entradas).
- OPUS-MT big.
- GUI real completa.

---

## Fase 10.3 — Deduplicación de strings en el inyector ✅

- Reproducido el error de Ren'Py con el mismo `old` en `a.rpy` y `b.rpy`:
  `A translation for "..." already exists`.
- El inyector separa diálogo/strings; elimina los bloques `strings:` de los
  archivos de origen y crea `zz_linguaforge_strings.rpy` con pares únicos
  (mayor confianza; empate: primera).
- Archivo consolidado UTF-8 sin BOM; `old` crudo y `new` escapado.
- Test unitario: 3 strings (2 iguales + 1 distinto) → 2 pares únicos; sin
  strings en los archivos de diálogo.
- Integración con SDK real: `lint` sin `already exists`, código 0; 13
  diálogos, 1 menú, 2 imágenes y 1 pantalla.
- Flujo RPA actualizado a 5 archivos inyectados (4 + `zz`).
- `pytest -q -ra`: **314 passed, 2 skipped**; OPUS-MT en verde.
- No se tocaron `providers/` ni `core/translation_memory.py`.

### No probado

- El juego comercial DEEP_VAULT completo con este cambio (solo el fixture).
- GUI real completa.

---

## Fase 10.4 — Erradicación de duplicados de strings ✅

- `_strip_strings_blocks()` usa las cabeceras/límites del parser y reconstruye
  cada archivo solo con bloques de diálogo; elimina `strings:`, `old` y `new`
  completos.
- Validación previa a publicar: cualquier `.rpy` de diálogo con
  `translate ... strings:` u `old` lanza `InjectionError` y no se escribe nada.
- Tests: archivo mixto, archivo anidado `jeny_quest_0_1_19.rpy`, validación
  con cabecera malformada, integración con SDK real.
- `pytest -q -ra`: **316 passed, 2 skipped**; RPA y OPUS-MT en verde.
- `grep` del archivo anidado inyectado: `NOT_FOUND` para `strings:`/`old`;
  el bloque de diálogo se conserva y el string está en el consolidado.
- No se tocaron `providers/` ni `core/translation_memory.py`.

### No probado

- Flujo completo sobre DEEP_VAULT real; se usó un fixture con su estructura.
- GUI real completa.

---

## Fase 10.5 — Soporte ru→es y colisiones con el .rpa ✅

- `OpusMtProvider` selecciona `base`/`big` (en→es) o `ru` (ru→es) según el par
  y `variant = auto`; `supports()` ya no está fijado a en→es.
- `install_models.sh --model ru` instala `opus-mt-ru-es` con smoke test en
  ruso; `all` incluye las tres variantes.
- El inyector detecta `tl/spanish/` dentro del `.rpa` y publica un idioma
  aislado `tl/spanish_lf/`; reescribe las cabeceras y fuerza
  `RENPY_LANGUAGE` en `init -1700` con `game/zz_linguaforge_language.rpy`.
  Así se evitan las colisiones con la traducción empaquetada (1767
  `already exists` en el `lint` real) y se usan nuestros `new` en lugar de
  los `new` vacíos del `.rpa`.
- DEEP_VAULT real: 27 745 unidades traducidas (27 739 MT, 6 avisos de
  placeholders), 567 archivos inyectados (566 en `tl/spanish_lf/` + forzador),
  1727 pares de strings, `lint` código 0 y **0** duplicados.
- Arranque real: menú y botones de interfaz en español (`Atrás`, `Pases`,
  `Guardar`, `Opciones`), sin `traceback.txt`.
- Original intacto (hash `e6d6a148…c3a5`).

---

## Fase 10.6 — Flag game-path en inject ✅

- `inject --game-path <ruta>` inyecta en esa carpeta en lugar del `game_path`
  del proyecto, sin tocar `core/`: se asigna temporalmente
  `project.config.project.game_path` y se restaura al terminar.
- Validación previa: existe, contiene `game/`, `detect` reconoce el motor y
  coincide con el del proyecto cuando está fijado. Fallo → código 2.
- Si la ruta es la misma que el original del proyecto, avisa y pide
  confirmación; `--yes` la omite. Rechazo → código 2, original intacto. Como
  el proyecto no guarda un hash de origen, ninguna escritura sobre el original
  puede ser silenciosa.
- `--dry-run` lista `destino:` y cada `archivo:` sin escribir.
- GUI sin cambios: ya crea el proyecto sobre la copia (`init "$COPY"`).
- Tests nuevos: copia + hash intacto, ruta inválida, motor no reconocido,
  confirmación del original y dry-run.
- `pytest -q -ra`: **330 passed, 2 skipped**; `compileall` 0.
- Log real sobre copia del fixture: 5 archivos inyectados, hash del original
  idéntico antes/después.

---

## Fase 10.7 — Errores reales en la GUI ✅

- Diagnóstico en los logs de Stormside y Summertime Saga: `init` creaba
  `units.json` vacío; `extract` fallaba con «El SDK falló con código 1»; la
  segunda pasada reanudaba solo porque existía `units.json`; `$?` tras `!`
  mostraba «Error 0: Éxito».
- `RESUME` exige copia completa, `linguaforge.toml`, `units.json` con ≥1
  unidad y `tl_generated/<idioma>/`; si el proyecto está incompleto se
  pregunta si reiniciarlo.
- Logs en `${XDG_STATE_HOME:-$HOME/.local/state}/linguaforge/logs/` y copia a
  `$PROJECT/logs/` al terminar; ya no se crea el proyecto antes del `init`.
- Códigos de salida reales por etapa; `handle_error` nunca acepta 0.
- 0 unidades tras `extract`: parada con código 7, avisos del log y mensaje
  específico para `No module named` («el SDK no pudo cargar este juego»).
- Cancelaciones: «Cancelado por el usuario» y código 130; `progress_stop` ya
  no silencia stderr.
- Tests nuevos: solo logs, proyecto incompleto, 0 unidades, fallo con `tee`,
  cancelación del SDK. `pytest -q -ra`: **335 passed, 2 skipped**;
  `shellcheck` limpio; `git diff --stat -- src` vacío.

---

## Fase 10.7b — Reinicio seguro ✅

- El reinicio borraba `workspace/`, `linguaforge.toml`, `units.json`,
  `tm.sqlite` y `glossary.csv`, conservando `logs/`.
- Antes de reiniciar se detectan unidades con `target`/`reviewed` y entradas
  `human` en la TM. Con trabajo: en interactivo pregunta y crea
  `<proyecto>.bak-AAAAMMDD-HHMMSS`; en headless aborta con código 8 salvo
  `LF_FORCE_RESET=1` (que también hace copia).
- Sin trabajo (`units: []`): reinicio directo, sin pregunta ni copia.
- Tests nuevos: unidad revisada bloquea, fuerza con copia, TM humana bloquea,
  proyecto vacío reinicia sin copia, interactivo pregunta y respalda.
- `pytest -q -ra`: **340 passed, 2 skipped**; `shellcheck` limpio;
  `git diff --stat -- src` vacío.

---

## Fase 10.8 — Ventana única Tkinter ✅

- Nuevo frontal Tk (`scripts/lf_gui_tk.py`) y lógica pura
  (`scripts/lib/lf_gui_core.py`), sin dependencias externas.
- La ventana lanza `linguaforge_gui.sh --headless` con
  `start_new_session=True`, lee la salida en un hilo y actualiza con
  `after()`; no reimplementa el pipeline.
- Banderas nuevas: `--wizard` (zenity), `--list-pairs` y `--list-engines`.
  Sin banderas se usa Tk si hay `tkinter` y entorno gráfico; si no, asistente.
- Secciones, validación ✔/✘, ayuda «!», confirmación con ruta/tamaño,
  estado con barra/ETA/detalles, cancelar con SIGINT, cierre con confirmación,
  éxito con Abrir juego/carpeta, error real y reintento con código 8.
- Configuración `GAME`, `SDK`, `PAIR`, `ENGINE` validada antes de guardar.
- Tests de core e integración sin ventana; humo Tk omitido por falta de
  `xvfb-run`. `pytest -q -ra`: **349 passed, 3 skipped**; shellcheck limpio;
  `git diff --stat -- src` vacío.
- No probado: ventana real en pantalla, KDE/GNOME/Wayland, instalación real
  desde el botón y diálogos nativos.

---

## Fase 10.9 — Causa real de errores y etiquetas portables ✅

- Diagnosticado: `--verbose` era global y no incluía el stdout del SDK;
  Summertime Saga escribe `ModuleNotFoundError: No module named 'saga'` en
  stdout.
- La extracción usa un envoltorio temporal de `renpy.sh` con `tee`, guarda
  hasta 20 líneas técnicas filtradas y añade el mensaje exacto de módulos
  propios con el nombre del módulo.
- El diálogo Tk de error incluye scroll, motivo y abre «Mostrar detalles».
- `PROGRESS` ya no se duplica en el log.
- Etiquetas sin `→`, `·` ni `—`: `Inglés a Español`, `OPUS-MT base -
  instalado`, `Etapa 3 de 5 - traduciendo`.
- Comprobación real headless con Summertime: código 1, mensaje con `(saga)`,
  log filtrado y 0 `PROGRESS` duplicados.
- `pytest -q -ra`: **354 passed, 3 skipped**; shellcheck limpio;
  `git diff --stat -- src` vacío.
- No probado: ventana Tk real, KDE/GNOME/Wayland y diálogos nativos.

---

## Fase 10.10 — Salida del SDK en el error ✅

- `sdk.run` ahora combina stdout y stderr filtrados (máximo 20 líneas) en la
  excepción, conservando `El SDK falló con código N.` y el `exit_code`.
- Si detecta `No module named '<x>'`, añade la explicación de módulos propios
  y versión incompatible.
- Reproducción real con Summertime Saga: el error ya incluye
  `ModuleNotFoundError: No module named 'saga'` y la explicación, sin texto
  del juego.
- Tests nuevos para stdout, stderr, ambos y límite de líneas.
- `pytest -q -ra`: **358 passed, 3 skipped**.
- El envoltorio de la GUI ya no es necesario para la causa; se deja como está
  y se anota en DECISIONS.

---

## Fase 10.11 — Fallar rápido con juegos no compatibles ✅

- La extracción usa el juego original y la copia ligera del workspace; la
  copia completa se crea solo después de traducir y se inyecta con
  `--game-path`.
- Si falla antes de la copia, no queda nada fuera del proyecto. Si falla
  después, se elimina solo la copia creada por esta ejecución, con
  comprobación de ruta.
- Código 9 «Juego no compatible» para `No module named`; cabecera específica,
  explicación primero y un detalle filtrado deduplicado.
- Se eliminó el envoltorio de `renpy.sh`; el error detallado ya viene de
  `sdk.run`.
- Summertime Saga real: código 9, sin copia, sin `Full traceback`, 0
  `PROGRESS` duplicados.
- Flujo correcto con copia completa y hash del original intacto.
- `pytest -q -ra`: **358 passed, 3 skipped**; shellcheck limpio;
  `git diff --stat -- src` vacío.
- No probado: ventana Tk real, KDE/GNOME/Wayland y fallo real de disco.

---

## Fase 10.12 — doctor-game: informe de estructura ✅

- Nuevo `linguaforge doctor-game <ruta> [--json] [--sdk]`, solo lectura,
  con código 2 para rutas inválidas y código 0 para cualquier informe.
- Informe de raíz/candidatas, scripts sueltos, `.rpa/.rpi`, traducciones,
  código propio/imports, configuración, codificación, fuentes y versión del
  motor; veredicto con soporte actual.
- Hallazgos: `_archive_has_language` solo mira `game/*.rpa` de primer nivel;
  `partial_extraction_warnings` da falso positivo con carpeta `data/`.
- Tabla real: BloomAgain directo, DEEP_VAULT rpa_con_rpy, Summertime
  rpa_solo_rpyc, Stormside módulos propios, Norika directo.
- Stormside: log con `ModuleNotFoundError: No module named 'saga'`.
- Tests sintéticos, determinismo JSON, árbol intacto y ruta inválida.
- `pytest -q -ra`: **366 passed, 3 skipped**; shellcheck limpio.
- No probado: RPA-1 real, `.rpi` no estándar y validación visual.

---

## Fase 10.13 — Verificar doctor y arreglos de .rpa anidado y avisos ✅

- Norika: 1 `.rpy` trivial (`WITHBLINK`) + 23 `.rpyc` (22 sin hermano), sin
  `.rpa`; el doctor pasa de `directo` a `solo_rpyc` (parcial).
- Stormside: extract nuevo en proyecto temporal falla con
  `box_wrap ... not given a value`; el `saga` anterior era de Summertime.
- `game/rpatool.py` reconocido como herramienta conocida y ya no activa
  `modulos_propios_sospechosos` por sí solo.
- `_archive_has_language` busca `.rpa` recursivamente.
- `partial_extraction_warnings` usa la carpeta de scripts real (`data/`).
- Nota en el informe: los imports dentro de `.rpyc`/`.rpa` no son visibles.
- Corregidos README/test_docs y el claim de prioridad física del `tl/`.
- `pytest -q -ra`: **368 passed, 3 skipped**; shellcheck limpio.
- No probado: Stormside con otro SDK, RPA-1 real y validación visual.

---

## Fase 10.14 — Selección de SDK por versión de motor ✅

- Diagnóstico: Stormside usa Ren'Py 7.5.3 y el SDK instalado es 8.5.3; con una
  copia ligera del motor propio, `lint` carga `Phone.rpy` sin `box_wrap`.
  Conclusión (a): el desajuste explica el fallo.
- `discover_sdks`, `recommend_sdk` y detección de `version_tuple`; elección por
  serie mayor.menor y aviso si no coincide.
- `extract` usa el SDK recomendado cuando conoce la versión; `--sdk` explícito
  se respeta. Mensaje de fallo con URL y comando de extracción de la serie.
- Motor propio opt-in (`--game-engine` / casilla Tk), siempre sobre copia
  temporal y eliminado al terminar; Stormside extrajo 40 780 unidades.
- `doctor-game` muestra SDK recomendado; Tk también.
- `pytest -q -ra`: **375 passed, 3 skipped**; shellcheck limpio.
- No probado: SDK 7.5.3 real, flujo completo con motor propio, ventana Tk real,
  juego completo (7,4 GB) no copiado.

---

## Fase 10.15 — Espacio libre y Stormside con muestra ✅

- Comprobación de espacio antes de copiar: juego + 10 % + proyecto frente al
  destino; código 10 «Espacio insuficiente» y cabecera propia en Tk.
- Tests con `LF_FAKE_FREE_KB`: sin espacio no crea copia ni inyecta; con
  espacio completa el flujo.
- Stormside con motor propio: 40 780 unidades extraídas; muestra de 300
  unidades por archivo; OPUS-MT base 3,059 s, 98,1 u/s, RSS 321 MiB; estimación
  ~6 min 56 s para el total.
- Inyección en copia ligera `/tmp`: 98 archivos. Lint motor propio: código 0,
  21 446 recursos ausentes, 118 pantallas, 0 parseos, 7 marcadores alterados
  en la muestra.
- Sin cambios en `src/`; no se encontró bug.
- `pytest -q -ra`: **377 passed, 3 skipped**; shellcheck limpio.
- Limpieza verificada de `/tmp/opencode/f1015_*`.
- No probado: abrir el juego en pantalla, flujo completo de 40 780 unidades y
  lint con todos los recursos.

---

## Fase 10.16 — Unidades largas y marcadores en Stormside ✅

- Stormside: 40 780 unidades; solo 2 >512 tokens (619 y 3 060), ambas
  `string`, sin saltos de línea y con 41/4 etiquetas. DEEP no tiene ninguna.
- La unidad larga contaminaba el lote: 32 pendientes antes; con aislamiento,
  1 pendiente y 999/1 000 traducidas.
- Marcadores: 0 alteraciones en unidades traducidas de Stormside y DEEP con
  análisis que respeta `[[`/`{{`; las 7 previas eran pendientes.
- Lint antes/después: 118 screen parameter y 21 446 not loadable en ambos;
  0 parse. Los 118 ya existían antes.
- Fix: OPUS-MT aísla >512 tokens y las deja pendientes con nota; no se toca
  el enmascarado ni DEEP/Bloom.
- `pytest -q -ra`: **378 passed, 3 skipped**; shellcheck limpio.
- Limpieza verificada de `/tmp/opencode/f1016_*`.
- No probado: flujo completo de 40 780, abrir el juego, lint con recursos.

---

## Fase 11.0 — Banco de calidad a ciegas ✅

- `bench_blind.py`: muestra 100 unidades estratificada por tipo, longitud y
  archivo, con ≥10 marcadores; traducción directa Argos/OPUS sin TM/glosario.
- CSV con A/B barajados y key JSON separada; no contiene nombres de motor.
- `bench_score.py`: valida 0/1/2 por columna, calcula media, % y códigos
  PH/NOM/LIT/GEN/REG/OMI/ING/OTR; no revela la clave si faltan puntajes.
- Generación en seco: BloomAgain 7 025 candidatas / 38 marcadores; Stormside
  40 776 / 37. Ambos con Argos + OPUS base; big no instalado.
- Salidas en `/tmp/opencode/f110_{bloom,storm}/bench/`.
- `pytest -q -ra`: **383 passed, 3 skipped**; shellcheck limpio.
- No probado: puntuación humana real, OPUS big, hojas de cálculo externas.

---

## Fase 12.0 — Extracción de juegos solo .rpyc ✅

- Diagnóstico: el SDK `translate` ignora `.rpyc`; el motor sí los carga. AST
  de Norika: 13 478 `Say` (13 477 con ID), 116 `Menu`.
- Ruta elegida A: copia ligera + script temporal `init python` que vuelca
  `Say`; sin decompilador. Ruta B (lector RPC2 propio) descartada por riesgo.
- Extractor adicional solo para `solo_rpyc`/`rpa_solo_rpyc`, con IDs Ren'Py y
  `tl_generated/.../rpyc_dump.rpy`; menús avisados y no extraídos.
- Norika real: 13 793 unidades (316 strings + 13 477 diálogos).
- Tests: fake AST, inyección, SDK real compilado; `pytest`: **386 passed,
  3 skipped**; shellcheck limpio.
- Sin cambios de comportamiento para Bloom/DEEP/Stormside.
- No probado: traducción completa, menús, `rpa_solo_rpyc` sin módulo propio,
  abrir en pantalla.

---

## Fase 12.1 — Validar traducción de juegos solo .rpyc y menús ✅

- Norika: 300 diálogos estratificados; 299/300 (99,7 %) resuelven a una
  traducción distinta con el idioma español activo; 1 queda igual al original,
  0 perdidos/errores. Un `Say` sin identificador queda fuera (13 477 con ID).
- Lint antes/después: 13 478 diálogos, 116 menús, 0 parse; después añade 13 477
  bloques españoles, sin avisos nuevos.
- Menús: captions extraídos como strings (198 únicos); evidencia SDK de
  `translate spanish strings:`; inyección en `zz_linguaforge_strings.rpy`.
- Pantallas SL2: no expuestas de forma estable; no implementadas y documentado.
- Tabla corregida: Stormside soportado con `--game-engine`.
- `pytest -q -ra`: **386 passed, 3 skipped**; shellcheck limpio.
- No probado: traducción completa, pantallas, Summertime sin módulo propio,
  abrir el juego.

---

## Fase 13.0 — Diagnóstico de estrategias de extracción 🛑

- DDLC (270 MB): `singleton` en `game/python-packages`; SDK 8.5.3 falla por
  `singleton`. Motor propio en copia ligera carga 10 821 `Say`/14 `Menu`,
  pero **0 `Say` con `identifier`**; no se puede inyectar.
- Summertime: `saga` dentro de `game/lib.rpa`; `--game-engine` falla con
  `No module named 'saga'`, 0 unidades.
- Tabla: Bloom/DEEP/Norika por SDK; Stormside por motor propio; DDLC y
  Summertime sin estrategia viable.
- Se detiene en Parte A; no se implementa cadena automática, tolerant imports
  ni reintentos.
- `pytest -q -ra`: **386 passed, 3 skipped**; shellcheck limpio.
- No probado: lector `.rpyc`, imports de relleno, abrir juegos.

---

## Fase 13.1 — DDLC, copia ligera y cadena de estrategias ✅

- DDLC: `Translate` 10 821, todos con `identifier`; `Say.identifier` 0. La
  copia ligera ahora incluye `.py`/`python-packages`; SDK recomendado extrae
  **11 163 unidades** (10 821 diálogos + 26 menús + 316 strings).
- Summertime: stub `saga`/`saga.pref` en copia; AST 37 260 Say (37 253 IDs);
  extracción tolerante real 37 842 unidades (37 164 diálogos, 678 strings).
- Cadena extract: SDK → motor del juego en copia → error 9 con estrategias.
- `--tolerant-imports` crea stubs solo en la copia, los informa y avisa de
  posible parcialidad.
- DDLC muestra 300: 300/300 IDs resuelven a traducción con motor propio.
- `pytest -q -ra`: **390 passed, 3 skipped**; shellcheck limpio.
- No probado: flujo completo de ambos juegos, lint con assets, abrir pantalla.

---

## Fase 13.2 — Extracción tolerante en la ventana, DDLC completo y glifos ✅

- DDLC completo: 11 163 unidades traducidas con OPUS-MT base en 133,5 s y
  442,2 MB de pico. Inyección en copia ligera; 10 821 diálogos, 10 013
  resuelven distinto (92,5 %), 808 quedan igual por salida idéntica del
  proveedor, 0 sin texto y 0 errores. Sin pendientes ni placeholders alterados.
- Glifos: inventario con `fc-query` y lector `cmap` propio; `doctor-game`
  avisa de las fuentes que no cubren `á é í ó ú ü ñ ¿ ¡ Á É Í Ó Ú Ü Ñ`,
  incluidas las de `.rpa`. No se modifican fuentes.
- Summertime: 37 842 unidades, coherente con 362 `.rpyc`; `doctor-game` no da
  estimación numérica. Extracción en 7,1 s / 180,7 MB.
- Ventana: botón «Reintentar con extracción tolerante» solo tras código 9 por
  módulos propios, nunca automático; estado «Extracción tolerante: puede ser
  parcial» y resumen de módulos sustituidos.
- `pytest -q -ra`: **399 passed, 3 skipped**; shellcheck limpio.
- No probado: clic real del botón sin `xvfb-run`, flujo completo de
  Summertime, lint con assets, abrir juegos en pantalla.

---

## Fase 13.3 — Compatibilidad de motores antiguos y respaldo de fuentes ✅

- `renpy.pure` no lo provoca la inyección: DDLC 6.99 y Stormside 7.5 pasan lint
  sin inyectar y después de inyectar. El fallo de 13.2 era del script de
  diagnóstico que cambiaba el idioma en `init 999`.
- Los archivos generados solo usan `translate`, `old`, `new`, `define` e
  `init 1500 python`; no hay API inexistente.
- `FontGroup` existe en 6.99/7.5/8.3/8.5; `DejaVuSans.ttf` cubre todo el
  español en los cuatro.
- Nuevo `zz_linguaforge_fonts.rpy`: envuelve fuentes problemáticas en uso,
  con la original para el resto y DejaVu para los glifos que faltan; aplica a
  estilos y `Character`, alias en 8.3+ y avisos de estilo/limitación.
- Verificado en DDLC (`yuri_text_3` y `console_text`), Norika (alias de
  `Zametka`) y Stormside (`Dev`, `TeleSys`) con sus motores propios.
- `pytest -q -ra`: **408 passed, 3 skipped**; shellcheck limpio.
- No probado: aspecto visual en pantalla, `{font=...}` problemático en < 8.3,
  flujo completo de Summertime.

---

## Fase 13.4 — Diagnóstico de cadenas de pantalla en juegos solo `.rpyc` 🛑

- `scanstrings.scan()` trabaja sobre archivos `.rpy/.rpym/_ren.py`, no sobre el
  AST de pantallas. En `.rpyc`-only solo quedan los `.rpy` de `renpy/common`.
- DDLC: 190 cadenas escaneadas (118 ya cubiertas, 72 nuevas de common),
  48 captions adicionales ya cubiertas, 43 pantallas con 0 cadenas.
- Norika: 382 escaneadas (299 cubiertas, 83 nuevas de common), 289 captions ya
  cubiertas, 139 pantallas con 0 cadenas.
- `UserStatement.translation_strings`: 0 en ambos. `translate strings`
  funciona, pero no hay cadenas de pantalla que inyectar.
- Se detiene tras A; no se toca `src/`, no hay informe nuevo en `doctor-game`.
- `pytest -q -ra`: **408 passed, 3 skipped**; shellcheck limpio.

---

## Fase 13.5 — Diagnóstico de pantallas SL2 por AST 🛑

- A.1: el motor sí traduce literales de pantalla sin `_()`: `Text.set_text` →
  `substitutions.substitute` → `translate_string`. Verificado en 6.99, 7.5 y
  8.5 con fixture sintético.
- A.2: `SLScreen`/`SLDisplayable`/`SLIf`/`SLFor` existen en 6.99–8.5, pero el
  árbol SL2 ya no está en `renpy.ast.Screen` al extraer: `children` vacío y
  luego `None`; `const_ast`/`not_const_ast` también vacíos.
- Nodos `Screen`: DDLC 43, Norika 139, Bloom 79, Stormside 224, DEEP 240;
  literales de pantalla recuperados: 0.
- Se detiene tras A; no se toca `src/` ni se añade cobertura a `doctor-game`.
- `pytest -q -ra`: **408 passed, 3 skipped**; shellcheck limpio.

---

## Fase 13.6 — Diagnóstico de captura de pantallas SL2 🛑

- `SLScreen.children` se rellena al parsear, pero en `init 999`/`init -1000`
  ya está vacío; tras preparar la pantalla pasa a `None`.
- Ganchos en `Screen.execute`/`define` no ven hijos; `analyze_screen` no se
  ejecuta en `lint`.
- Re-parseo de `.rpy` con `renpy.parser.parse` no devolvió nodos `Screen`
  utilizables en la prueba.
- Nodos `Screen`: DDLC 43, Norika 139, Bloom 79, Stormside 224, DEEP 240;
  literales recuperados: 0.
- Se detiene tras A; no se toca `src/` ni se añade cobertura a `doctor-game`.
- `pytest -q -ra`: **408 passed, 3 skipped**; shellcheck limpio.

---

## Fase 14.0 — Modo de captura de textos sin traducir ✅

- Envoltorio de `renpy.translation.translate_string` (+ alias `exports`) en
  6.99, 7.5, 8.3 y 8.5; devuelve siempre el valor original y captura sin
  alterar la partida.
- `inject --capture` escribe `zz_linguaforge_capture.rpy` solo en la copia;
  JSON en `game/zz_linguaforge_capture.json`, con volcado atómico y callbacks.
- `harvest` filtra vacíos, números, etiquetas, duplicados, `old`/`new` y `tl`;
  añade unidades `string` con origen `capture` y las traduce.
- Ventana: casilla «Modo de captura» y botón «Importar captura»; flujo
  headless `LF_CAPTURE=1`.
- Validado en DDLC 6.99 y Stormside 7.5: 1 captura → 1 nueva → 1 traducida;
  segunda pasada traducida; lint antes/después 0.
- `pytest -q -ra`: **416 passed, 3 skipped**; shellcheck limpio.
- No probado: partida visual completa, textos generados por código/imágenes,
  botón GUI bajo `xvfb`.

---

## Fase 14.1 — Verificación final no bloqueante ✅

- Causa del fallo de Summertime: `run_stage 95` llamaba a `handle_error` antes
  de `KEEP_COPY=1`; `cleanup` borraba la copia y no se creaba `jugar_es.sh`.
- Ahora la copia se conserva desde que termina la inyección; el lint final se
  clasifica: módulos/assets/tolerante → «Terminado con avisos» (código 0 +
  `WARN`), parseo inyectado → error real.
- La ventana muestra «Terminado con avisos» y ofrece abrir el juego.
- Tests con SDK falso para módulo faltante y parseo inyectado.
- `pytest -q -ra`: **418 passed, 3 skipped**; shellcheck limpio.
- No probado: Summertime real con todos los assets; estado visual Tk con
  `xvfb`.

---

## Fase 14.2 — Escape correcto y validación estática de cadenas ✅

- Causa: `_quote_old` no escapaba saltos de línea; Summertime tenía 1 unidad
  `string` con `\n`, que rompía la línea 979 de `zz_linguaforge_strings.rpy`.
- Escritor único `quote_renpy_literal`: escapa `\`, `"`, `\n`, `\r`, `\t` y
  controles C0; salida idéntica para texto sin controles.
- Validación estática siempre: literal de una línea, parejas, `old` sin
  duplicados e ida y vuelta contra la unidad. Error código 6 sin texto.
- Reparación con `inject --game-path <copia> --yes --overwrite` sin recopiar.
- DDLC completo y Norika completo: lint 0; Summertime: 678/678 literales
  válidos.
- `pytest -q -ra`: **433 passed, 3 skipped**; shellcheck limpio.
- No probado: reparar la copia real de Summertime y arrancarla con assets.

---

## Fase 14.4 — Importación de capturas segura ✅

- Captura DDLC: 1 950 leídas; 1 446 ya traducidas, 77 ya extraídas, 94
  mensajes de imagen, 20 números/fechas, 44 duplicadas, 6 etiquetas, 3
  probables español, 3 símbolos; 254 nuevas (238 palabras sueltas, 16 UI).
- `harvest`: normalización de comillas/etiquetas, filtros por categoría,
  `--dry-run`, `--include-uncertain` y búsqueda automática de la captura.
- `{#month}`/`{#weekday}`: 12/7 unidades; November y Wednesday vacíos; la
  inyección restaura el nombre español.
- Copia DDLC: los cuatro `.rpa` coinciden en nombre y tamaño con el original;
  no hay archivo de imagen perdido en la copia.
- `pytest -q -ra`: **438 passed, 4 skipped**; shellcheck limpio.
- No probado: partida visual completa, resolución de etiquetas de imagen,
  botón GUI bajo `xvfb`.

---

## Fase 14.6 — Retirada de captura previa al inyectar ✅

- `inject` sin `--capture` retira `.rpy`, `.rpyc` y `.json` de una captura
  previa solo si el `.rpy` lleva la cabecera de LinguaForge.
- Una copia con archivos ajenos con el mismo nombre los conserva.
- `--dry-run` informa sin borrar; `--capture` conserva.
- La ventana queda limpia cuando la casilla está desmarcada.
- `pytest -q -ra`: **442 passed, 4 skipped**; shellcheck limpio.
- No probado: ciclo completo sobre la copia real de DDLC.

---

## Fase 15.0 — Cierre del flujo en Linux ✅

- Corregida la 14.5 no commiteada: `src/linguaforge/__main__.py` permite
  `python -m linguaforge`; la GUI usa `harvest` y `inject` a través del mismo
  intérprete/paquete.
- GUI: localiza proyecto/captura, muestra leídas/nuevas, ofrece reinyectar sin
  captura y deja la copia limpia.
- `harvest` avisa de captura vacía o ausente y muestra rutas probadas.
- Captura entre sesiones: ya fusiona el JSON previo (`_lf_capture_load`).
- Errores de proyecto inexistente o sin `linguaforge.toml` con sugerencia.
- Nuevo `docs/LIMITACIONES.md`.
- `pytest -q -ra`: **447 passed, 4 skipped**; benchmark ejecutado aparte.
- No probado: ventana real bajo `xvfb`, instalación de OPUS big, juego real
  para `LINGUAFORGE_TEST_GAME`.

---

## Fase 16.0 — Port a Windows portable ✅ (material preparado)

- Auditoría POSIX completa en `port windows/AUDITORIA.md`; hallazgos altos:
  shell/zenity, symlinks, `renpy.exe` sin stdout, `.sh`/chmod, cancelación.
- Nueva `src/linguaforge/platform.py` e integración en proyectos, SDK,
  comando del motor, copias sin symlinks y materialización del motor.
- Carpeta `port windows`: LEEME, auditoría, spec PyInstaller, build PowerShell,
  workflow, launchers `.bat`, modelos y checklist de pruebas Windows.
- Tests de plataforma en Linux; suite **456 passed, 4 skipped**; shellcheck
  limpio.
- El port no está validado: no se ejecutó nada en Windows.

---

## Fase 16.1 — Cierre de lagunas del port ✅

- Cancelación GUI a `platform.cancel_process()`; Linux conserva 130.
- `lf_gui_core`/`lf_gui_tk` usan `platform` para proyectos, SDK, config y
  backend `.py`.
- `entrypoint.py --gui` usa `launchers/gui_backend.py`: misma ventana Tk sin
  bash/zenity; códigos 7/8/9/10/130 a través del CLI.
- `install_models.py` sustituye curl/jq/bash; build Windows y docs lo
  referencian.
- `jugar_es.bat` con `RENPY_LANGUAGE=spanish` y `%~dp0`.
- `AUDITORIA.md` con tabla de cierre; pendiente lo que requiere Windows.
- Suite **496 passed, 4 skipped**; shellcheck limpio.
- No verificado: ejecución real en Windows, SmartScreen, Tkinter, SDK
  Windows, `renpy.exe`, rutas >260.

---

## Fase 16.2 — Respaldos fuera de game y regresión ✅

- Respaldos en `<copia>/linguaforge_backups`; marcador propio; antiguos
  `game/tl/*.bak-*` movidos fuera, no borrados.
- Verificación de duplicados con mensaje claro; 126 documentado como fallo de
  ejecución del componente SDK.
- Regresión Linux: único cambio intencionado es la ubicación del respaldo;
  SDK/workspace/GUI mantienen comportamiento. Suite **496 passed, 4 skipped**.

---

## Fase 16.3 — DDLC y archivos de datos del init ✅

- `poemwords.txt` está en `scripts.rpa`; la extracción de `.rpa` ahora incluye
  datos pequeños.
- `build_game_copy` copia `.txt/.json/.csv/.ini/.dat/...` sueltos.
- IOError de archivo ausente clasificado y con fallback de estrategia/mensaje
  «archivo de datos ausente».
- DDLC con motor propio: 142 unidades, sin error de `poemwords.txt`.
- Suite **496 passed, 4 skipped**; shellcheck limpio.

---

## Fase 16.4 — Regresión de extracción DDLC ✅

- Causa: volcado AST incompatible con Python 2.7 (`open(encoding)`, JSON
  texto) y filtro de origen `/game/`; el motor 6.99 solo daba 142 strings.
- `_DUMP_SCRIPT` es Python 2/3; acepta captions unicode y normaliza orígenes.
- Unión motor + AST con deduplicación: **10 989** unidades (10 821 diálogo,
  168 strings) frente a 142 antes; referencia 11 163 (diferencia de common).
- Guardia del 80 % para no sobrescribir unidades traducidas; código 8.
- GUI/CLI muestran estrategia y tipos.
- Test real de DDLC y suite **496 passed, 4 skipped**; shellcheck limpio.
- Summertime/Stormside/Norika reejecutados: 37 842 / 40 780 / 13 991, iguales.

---

## Fase 16.5 — Archivos empaquetados: RPA-1/2/3 y escritor ✅

- Lector RPA-1/2/3 con fallback de índice sin compresión para archivos
  antiguos; RPA-3 conserva XOR.
- Escritor atómico RPA-2/3 y `rewrite_archive` para copias, sin tocar el
  archivo fuente.
- Formatos personalizados no estándar se rechazan con error seguro.
- Suite **496 passed, 4 skipped**; shellcheck limpio.
- No probado: juego real RPA-1 y cifrados personalizados.

---

## Fase 16.6 — Extracción tolerante automática ✅

- Los fallos por módulos propios reintentan automáticamente con tolerante en
  la estrategia actual; si funciona se informa de posible parcialidad.
- Si falla, sigue la cadena normal y solo entonces termina en 9.
- La etiqueta de estrategia distingue «SDK recomendado (tolerante)»,
  «SDK explícito (tolerante)» y «motor del juego (tolerante)».
- Test de tres intentos (SDK falla, tolerante reintenta y funciona).
- Summertime sin `--tolerant-imports`: 37 842 unidades, estrategia
  `SDK recomendado (tolerante)`; antes era error de juego no compatible.
- Con `--game-engine` Summertime sigue fallando por `saga`; la tolerante no
  aplica a ese motor.
- Suite **496 passed, 4 skipped**; shellcheck limpio.

---

## Fase 16.7 — Extracción profunda y texto dinámico ✅

- El volcado AST recoge `_()` de código y pantallas, texto literal de
  `text`/`textbutton`/`label`, cadenas de datos leídos por el juego
  (`poemwords.txt`, CSV, textos) y `config.name`.
- `zz_linguaforge_ui.rpy` traduce en tiempo de ejecución cualquier `Text`
  cuya cadena esté en el diccionario, aunque el juego no use `_()`.
- DDLC 6.99: **11 272** unidades (10 821 diálogo + 451 strings), frente a
  10 989 antes; cubre 389 de las 596 cadenas de la captura de referencia.
- Summertime: 38 060 (37 164 + 896). Norika: 14 182 (13 477 + 705).
  Stormside sigue en 40 780 (scripts `.rpy` dentro de `.rpa`).
- Límites: texto incrustado en imágenes, cadenas dinámicas fuera del
  diccionario y minijuegos con formatos propios.
- Suite **496 passed, 4 skipped**; shellcheck limpio.

---

## Fase 16.8 — Juegos con idioma base distinto del fuente ✅

- Si el texto base es cirílico y existe `tl/<source_lang>`, la extracción usa
  esa traducción (por ejemplo `tl/english`) como fuente y omite lo que no
  tenga inglés.
- `--publish-language` y `--alias-language` publican el español en un código
  aislado y redirigen el botón del idioma fuente.
- DEEP_VAULT 69: 27 470 unidades desde inglés, 25 804 diálogos + 1 666
  strings; en ejecución 25 801 nodos con texto y 1 666 cadenas.
- Wrapper de la GUI usa el idioma forzado real.
- Suite **496 passed, 4 skipped**; shellcheck limpio.

---

## Fase 16.9 — Claves de cadenas y menús multiidioma ✅

- Las cadenas conservan la clave base rusa para `old`; el inglés se guarda en
  `mt_source` y solo se usa como entrada de traducción.
- Se añadieron las cadenas que solo existían en `tl/english`.
- DEEP_VAULT: 27 756 unidades; 1 952 cadenas con 1 467 claves cirílicas; los
  menús y botones ya encuentran la traducción.
- Progreso conservado: 25 804 diálogos y 1 710 cadenas; 242 cadenas nuevas.
- Suite **496 passed, 4 skipped**; shellcheck limpio.

---

## Fase 16.10 — Juegos Windows con .exe ✅

- El motor del juego copia el `.exe` y lo ejecuta con Wine si no hay `.sh`.
- Sin Wine, el CLI cae al SDK de Ren'Py en vez de abortar.
- La GUI genera `jugar_es.sh` (Wine) y `jugar_es.bat` (Windows).
- GentleFall 0.0: 686 unidades (276 diálogo + 410 cadenas), lint correcto.
- Suite **496 passed, 4 skipped**; shellcheck limpio.

---

## Fase 16.11 — Calidad: contexto de escena, UI y OPUS big ✅

- Ventana de contexto (2 líneas antes + siguiente) para proveedores LLM.
- Extracción de literales de `ui.*`, `renpy.*` y `Text(...)`.
- `--opus-variant big` y la GUI eligen realmente OPUS-MT big.
- Aviso de unidades que parecen seguir en inglés.
- Suite **496 passed, 4 skipped**; shellcheck limpio.

---

## Fase 16.12 — Traducción experimental de imágenes ✅

- `linguaforge images scan/apply`: OCR con Tesseract, traducción y re-render
  solo en copias, con respaldo.
- Solo se aplican etiquetas únicas de fondo plano; logos/menús compuestos se
  omiten.
- GentleFall: 503 imágenes, 5 con texto; 0 modificadas por seguridad.
- Prueba sintética `START` → `INICIO` correcta.
- Suite **496 passed, 4 skipped**; shellcheck limpio.

---

## Fase 16.13 — Imágenes en la UI (beta) y revisión del frontal ✅

- Casilla “Traducir texto de imágenes (beta)” en la ventana Tk.
- El flujo ejecuta scan/apply sobre la copia y no falla si las imágenes no se
  pueden procesar.
- Opciones y botón de captura bloqueados durante la ejecución.
- No se pudo validar visualmente sin Xvfb; sí la lógica, sintaxis y headless.
- Suite **496 passed, 4 skipped**; shellcheck limpio.

---

## Fase 16.14 — Extracción tolerante reforzada ✅

- Los módulos de relleno ahora sobrescriben módulos rotos/parciales en la
  copia temporal.
- Summertime extraído correctamente: 38 065 unidades.
- Prueba de regresión con módulo roto.
- Suite **496 passed, 4 skipped**; shellcheck limpio.

---

## Cierre de Summertime ✅

- Extracción con el motor del juego y tolerante reforzada: **38 065**
  unidades (37 164 diálogo + 901 strings).
- Traducción con OPUS-MT big: 38 063 con destino; 2 líneas que son solo
  un espacio quedan pendientes y no afectan al juego.
- Copia creada e inyectada; wrapper `jugar_es.sh`/`jugar_es.bat`.
- Lint con el motor del juego: **0**; 37 164 bloques de diálogo traducidos.
- Sonda de ejecución: preferencia `spanish`, 37 162 nodos con texto y 901
  cadenas cargadas.
- El original no se tocó.

---

## Fase 16.15 — RPA-1 e imágenes empaquetadas ✅

- `doctor-game` reconoce y cuenta RPA-1.
- `images scan --include-rpa` y `images apply` funcionan con imágenes dentro
  de RPA mediante override físico en la copia.
- Pruebas de informe RPA-1 e imagen empaquetada.
- Suite **496 passed, 4 skipped**; shellcheck limpio.

---

## Fase 16.16 — Hablante llamado `old` ✅

- La validación ya no confunde un personaje `old` con un bloque strings.
- Prueba de regresión e inyección de Eternum sin falso error.
- Suite **496 passed, 4 skipped**.

---

## Fase 16.17 — Perfiles de rendimiento ✅

- Perfil Por defecto/Bajo/Medio/Alto/GPU en la UI, con Por defecto
  preseleccionado.
- OPUS-MT usa hilos/lote según el perfil; GPU cae a CPU si falta CUDA.
- Medición con 1 000 diálogos de Summertime.
- Suite **496 passed, 4 skipped**; shellcheck limpio.

---

## Fase 16.18 — Checkpoints y TM por lote ✅

- TM solo por unidades nuevas y commit único por lote.
- `units.json` como máximo cada ~1,5 s, con guardado final.
- Medición: 17,5 / 13,2 / 15,6 / 18,2 s para 1 000 diálogos.
- Suite **496 passed, 4 skipped**; shellcheck limpio.

---

## Fase 16.19 — Deduplicación, lotes adaptativos y multiproceso ✅

- Diálogos repetidos del mismo hablante/contexto se traducen una vez y se
  reparten; el JSON conserva todas las unidades.
- Lotes adaptativos por caracteres en perfiles no predeterminados.
- Multiproceso probado con 1/2/4 procesos: no mejora en este equipo, no se
  activa por defecto.
- Suite **496 passed, 4 skipped**; shellcheck limpio.

---

## Fase 16.20 — Windows portable construido ✅

- Carpeta `LinguaForge-Windows-Portable` con GUI y CLI `.exe`, modelos OPUS,
  SDK de Ren'Py y lanzadores.
- PyInstaller bajo Wine; datos, entry points y tkinter corregidos.
- Backend Windows completo y UTF-8.
- Verificado bajo Wine: GUI, extracción, traducción, inyección y flujo completo.
- Pendiente: Windows nativo, SmartScreen, GPU y Tesseract.
- Suite **496 passed, 4 skipped**; shellcheck limpio.

---

## Fase 16.21 — Correcciones del portable Windows ✅

- Inyección Windows aislada si ya existe el idioma, evitando el bloqueo.
- UTF-8 en GUI y listas; acentos correctos.
- Progreso real de traducción y latido de publicación.
- GUI y backend probados bajo Wine; captura visual de la ventana.
- Suite **496 passed, 4 skipped**; shellcheck limpio.

---

## Fase 16.22 — WinError 193 y fallback del motor ✅

- `sdk.run` convierte `OSError` en error controlado.
- WinError 193 y motores no nativos caen al SDK incluido.
- DDLC en Windows/Wine: 11 465 unidades mediante fallback.
- Suite **496 passed, 4 skipped**; shellcheck limpio.

---

## Fase 16.23 — WinError 5 y guardado concurrente ✅

- Reintentos de reemplazo atómico en Windows.
- Backend de progreso tolerante a lecturas concurrentes.
- DDLC Windows/Wine: 11 465 unidades traducidas e inyectadas sin WinError 5.
- Suite **496 passed, 4 skipped**; shellcheck limpio.

---

## Fase 16.24 — Lanzador Linux y OpenGL en Wine ✅

- Confirmado que el error GL afecta también al DDLC original bajo Wine.
- Copias multiplataforma generan `jugar_es.sh` y reparan permisos.
- «Abrir juego» usa el binario Linux bajo Wine; en Windows usa el `.bat`.
- DDLC: menú en español y 11 465 unidades.
- Suite **498 passed, 4 skipped**; shellcheck limpio.

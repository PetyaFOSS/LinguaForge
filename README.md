<div align="center">

# LinguaForge

**Localización de videojuegos Ren'Py: extrae, traduce, revisa e inyecta sin tocar el juego original.**

[![MIT License](https://img.shields.io/badge/licencia-MIT-22c55e.svg)](LICENSE)
[![Python 3.11–3.13](https://img.shields.io/badge/Python-3.11%E2%80%933.13-3776ab.svg)](https://www.python.org/)
[![Linux y Windows](https://img.shields.io/badge/plataforma-Linux%20%7C%20Windows-0ea5e9.svg)](#descargas)
[![Tests](https://img.shields.io/badge/tests-pytest-8b5cf6.svg)](#pruebas)
[![Release](https://img.shields.io/badge/release-v0.2.2-2563eb.svg)](https://github.com/PetyaFOSS/LinguaForge/releases)

[Descargas](#descargas) · [Inicio rápido](#inicio-rápido) · [Características](#características) · [CLI](#línea-de-comandos) · [Arquitectura](#arquitectura) · [Plugins](#cómo-crear-un-plugin-de-motor)

</div>

---

LinguaForge es una herramienta de escritorio y línea de comandos para localizar videojuegos de **Ren'Py**. Trabaja sobre una **copia de trabajo**, por lo que el juego original nunca se modifica. Su cadena de proveedores es enchufable: glosario, memoria de traducción (TM), Argos Translate, OPUS-MT, Apertium, Ollama, LibreTranslate o proveedores propios, con un paso final de revisión manual.

El objetivo es hacer que una traducción completa sea **segura, repetible y revisable**: los marcadores de Ren'Py se preservan siempre, las traducciones se pueden interrumpir y reanudar, y el proyecto conserva el trabajo ya revisado aunque se vuelva a extraer.

## Descargas

Las versiones listas para usar están en **[GitHub Releases](https://github.com/PetyaFOSS/LinguaForge/releases)**:

| Plataforma | Archivo | Qué incluye |
|---|---|---|
| **Windows** | `LinguaForge-Windows-Portable.zip` | Aplicación portable con `LinguaForge.exe`, `LinguaForgeCLI.exe`, interfaz Tk, modelos OPUS-MT y SDK de Ren'Py. No requiere instalación. |
| **Linux** | `LinguaForge-Linux.zip` | Código fuente, lanzadores, documentación y pruebas para instalar con Python 3.11–3.13. |

> **Windows:** descomprime el ZIP y ejecuta `LinguaForge.exe` o `Iniciar-LinguaForge.bat`. La primera vez se crean `config/`, `proyectos/` y `data/` junto al ejecutable.

## Características

### Extracción

- Detecta juegos Ren'Py con `.rpy` y `.rpyc`, sueltos o dentro de archivos `.rpa`.
- Lee **RPA-1, RPA-2, RPA-3 y variantes** (RPA-3.2, RPA-4, ALT-1.0, cabeceras personalizadas e índices comprimidos o sin comprimir).
- Extrae diálogo, cadenas `_()`, menús, pantallas SL2 y cadenas de datos que el juego lee en tiempo de ejecución.
- Extrae también literales de pantalla `.rpy` sin `_()` (`text`, `textbutton`, `label`, `tooltip`, `alt`).
- Para juegos compilados usa el motor/AST de Ren'Py, incluyendo `.rpa` que solo contienen `.rpyc`, y ofrece extracción tolerante cuando el juego depende de módulos propios.
- En juegos multiidioma con base rusa y traducción inglesa incluida (`tl/english` en `.rpy` o `.rpyc`), usa la traducción inglesa como texto fuente para traducir al español.
- Guarda `units.json` de forma atómica y avisa de posibles extracciones parciales.

### Traducción

- Cadena configurable con fallback: `glossary → tm → argos/opus_mt → manual`.
- **Glosario** en CSV, JSON y TBX, con prioridad, `case_sensitive`, `whole_word` y entradas `dnt`.
- **Memoria de traducción SQLite** con WAL, búsqueda exacta/difusa, importación/exportación CSV y TMX y soporte para `human`/`machine`.
- **TM y glosario compartidos** entre proyectos, opcionales, para reutilizar trabajo entre juegos y actualizaciones.
- **Argos Translate** y **OPUS-MT** (CTranslate2) en local; proveedores opcionales por red con `--offline`.
- Pares de la GUI: **Inglés → Español** y **Ruso → Español**. Si el texto pendiente es mayoritariamente ruso, se detecta automáticamente y se usa el modelo `ru→es` aunque el proyecto se haya creado con el par inglés.
- Protección de placeholders `{tags}`, `[variables]`, `%s`, `%d`, `{{`, `[[`, `%%` y `\n`; validación de multiconjunto y respaldo por segmentos.
- Lotes con checkpoint, reanudación, perfiles de rendimiento (`Por defecto`, `Bajo`, `Medio`, `Alto`, `GPU`) y detección de textos sospechosos.
- La reextracción **conserva traducciones previas** cuyo identificador y texto de origen no han cambiado.

### Revisión e inyección

- **Revisión integrada en la ventana Tk**: búsqueda, filtros por estado, edición y guardado como `reviewed` + TM humana.
- Exportación/importación de revisión en **CSV** y **PO** compatible con Poedit.
- Inyección segura en `game/tl/<idioma>/`: escritura en workspace, respaldo fuera de `game/`, publicación atómica, limpieza de `strings` duplicados y validación estática independiente del SDK.
- `--dry-run`, `--overwrite`, `--set-default-language`, alias de idioma para juegos multiidioma y retirada de capturas previas.
- El idioma de destino se fuerza de forma robusta al arrancar (entorno, configuración y protección ante scripts del juego que intenten volver a inglés o al idioma base).
- Respaldo de glifos por carácter con `FontGroup` cuando una fuente no cubre el español.

### Herramientas adicionales

- **Modo captura** (`--capture` + `harvest`): registra textos que el juego muestra sin traducir y los incorpora al proyecto.
- **Traducción de imágenes (beta)**: OCR con Tesseract y re-render seguro de etiquetas con fondo plano.
- **`doctor` y `doctor-game`**: diagnóstico del entorno y de la estructura de un juego antes de extraer.
- **Lanzador gráfico Tk** para Linux y Windows, con modo `--headless` para automatización.
- **Plugins**: motores y proveedores se registran por entry points o carpeta local.

## Inicio rápido

### Windows portable

1. Descarga y descomprime `LinguaForge-Windows-Portable.zip` en una ruta corta, por ejemplo `C:\LinguaForge`.
2. Ejecuta `LinguaForge.exe` o `Iniciar-LinguaForge.bat`.
3. Selecciona la carpeta del juego (la que contiene `game\`), el SDK incluido, el par de idioma y el motor OPUS-MT.
4. Pulsa **EMPEZAR**. Al terminar, la copia jugable y `jugar_es.bat` quedan listos.

Modelos y SDK ya viajan dentro de la carpeta portable. No se necesita instalar Python, Ren'Py ni permisos de administrador.

### Linux

Requisitos: Python 3.11–3.13 y Git. Se recomienda `uv`.

```bash
git clone https://github.com/PetyaFOSS/LinguaForge.git
cd LinguaForge
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -e ".[dev]"

./LinguaForge.sh
```

Para instalar los extras de traducción:

```bash
uv pip install -e ".[dev,argos,opus,images]"
./scripts/install_models.sh --model base --yes
# opcional para juegos en ruso: --model ru
```

Sin `uv`, usa `python3.12 -m venv .venv` y `pip install -e ".[dev]"`.

### Flujo por línea de comandos

```bash
GAME=/ruta/al/juego
PROJECT=/ruta/al/proyecto
SDK=/ruta/al/renpy-sdk

linguaforge init "$GAME" --project "$PROJECT"
linguaforge extract --project "$PROJECT" --sdk "$SDK"
linguaforge translate --project "$PROJECT" --chain glossary,tm,argos,manual
linguaforge review export --project "$PROJECT" --format csv > revision.csv
linguaforge review import --project "$PROJECT" revision.csv
linguaforge inject --project "$PROJECT"
```

La inyección crea `game/tl/spanish/`. Si el destino ya existía, guarda el respaldo en `<juego>/linguaforge_backups/` salvo que se indique `--overwrite`.

## Proveedores

| Proveedor | Red | GPU | Estado |
|---|---|---|---|
| `glossary` | No | No | Local; coincidencia exacta y protección de términos en frase |
| `tm` | No | No | Local; SQLite con exacta/difusa y preferencia por `human` |
| `manual` | No | No | Local; revisión, CSV/PO y TM humana |
| `argos` | No | No | Local; requiere `argostranslate` y paquete en→es |
| `opus_mt` | No | Opcional | Local; CTranslate2 + SentencePiece; modelos OPUS-MT base, big (en→es) y ru→es; elige el modelo según el idioma fuente |
| `apertium` | No | No | CLI externo opcional |
| `ollama` | Sí | Opcional | HTTP local compatible con Ollama |
| `libretranslate` | Sí | No | HTTP; servidor opcional |
| `cloud` | Sí | No | Stub genérico documentado; sin servicio incluido |

Los proveedores de red nunca se usan con `--offline`. Los reintentos de red son 3 con espera de 1 s, 2 s y 4 s.

## Línea de comandos

```text
linguaforge detect <ruta>
linguaforge init <ruta_juego> --project <dir> [--src en|ru] [--tgt es]
linguaforge extract --project <dir> [--sdk <ruta>]
linguaforge translate --project <dir> [--chain ...] [--force] [--offline] [--shared]
linguaforge review export --project <dir> --format csv|po
linguaforge review import --project <dir> <archivo> [--shared]
linguaforge inject --project <dir> [--game-path <copia>] [--overwrite] [--set-default-language] [--dry-run]
linguaforge glossary import|export <archivo> --project <dir> [--shared]
linguaforge tm import|export <archivo> --project <dir> [--shared]
linguaforge models install argos --src en --tgt es
linguaforge doctor
linguaforge doctor-game <ruta> [--json] [--sdk <ruta>]
```

Códigos de salida: `0` correcto, `1` error general, `2` argumentos inválidos, `3` SDK no encontrado, `4` motor no reconocido, `5` proveedor no disponible, `6` placeholders/inyección inválidos, `7` extracción sin unidades, `8` reinicio bloqueado para no perder trabajo, `9` juego incompatible, `10` espacio insuficiente y `130` cancelado.

## Configuración

`linguaforge init` crea `linguaforge.toml` en el proyecto:

```toml
[project]
name = "mi-juego"
engine = "auto"
source_lang = "en"
target_lang = "es"
game_path = "/ruta/al/juego"

[engine.renpy]
sdk_path = ""

[chain]
order = ["glossary", "tm", "argos", "manual"]
fuzzy_threshold = 0.85
batch_size = 32
max_workers = 1
shared = false

[providers.argos]
enabled = true

[providers.ollama]
enabled = false
host = "http://127.0.0.1:11434"
model = ""
```

Para activar la memoria y el glosario compartidos: casilla de la GUI, `--shared` en la CLI, `LF_SHARED=1` o `shared = true` en `[chain]`. Los datos se guardan en la carpeta de datos de la aplicación (`data/shared/` en Windows portable).

## Rendimiento

- `Por defecto` conserva el comportamiento clásico; `Bajo`, `Medio`, `Alto` y `GPU` ajustan hilos, lotes y dispositivo para OPUS-MT.
- Guardado atómico de `units.json` como máximo cada ~1,5 s y TM por lote único.
- Deduplicación de diálogos idénticos del mismo hablante y contexto.
- Lotes adaptativos por caracteres en perfiles distintos de `Por defecto`.
- La TM difusa limita candidatos por longitud y número máximo (`chain.fuzzy_max_candidates`, 2000 por defecto).

Consulta [docs/PERFORMANCE.md](docs/PERFORMANCE.md) para las mediciones y perfiles.

## Arquitectura

```text
src/linguaforge/
├── cli.py                 # Subcomandos y códigos de salida
├── platform.py            # Portabilidad Linux/Windows y rutas
├── core/                  # Núcleo agnóstico de motor
│   ├── models.py          # TranslationUnit, UnitStatus, resultados
│   ├── config.py          # linguaforge.toml
│   ├── placeholders.py    # mask/unmask/validate de marcadores
│   ├── glossary.py        # CSV/JSON/TBX
│   ├── translation_memory.py
│   ├── provider_chain.py  # Fallback, lotes, reintentos y respaldo
│   ├── pipeline.py        # extract/translate/review/inject
│   ├── project.py         # units.json, TM, glosario y workspace
│   └── plugin_loader.py
├── engines/base.py        # Interfaz EnginePlugin
├── plugins/renpy/         # Detector, SDK, parser, extractor, injector, RPA...
├── providers/             # Glosario, TM, Argos, OPUS-MT, Ollama...
└── data/                  # Glosario semilla empaquetado
scripts/                   # Lanzadores, GUI Tk y utilidades
tests/                     # Suite pytest con fixtures y pruebas reales de SDK
"port windows"/            # Material del port y backend Windows
```

El núcleo no importa nada de `plugins/` ni menciona Ren'Py; la integración con motores vive en `plugins/renpy/`.

## Cómo crear un plugin de motor

Los motores implementan `EnginePlugin` y se registran mediante el entry point `linguaforge.engines` o colocando un archivo en la carpeta de plugins del usuario (`~/.config/linguaforge/plugins/` en Linux, `%APPDATA%\linguaforge\plugins\` en Windows).

<!-- plugin-example:start -->
```python
from pathlib import Path

from linguaforge.core.models import (
    DetectionResult,
    ExtractionResult,
    InjectionReport,
    TranslationUnit,
)
from linguaforge.engines.base import EnginePlugin


class ExampleEngine(EnginePlugin):
    id = "example"
    name = "Example engine"
    version = "1.0.0"
    api_version = 1

    def detect(self, path: Path) -> DetectionResult:
        game = path / "game"
        if game.is_dir():
            return DetectionResult(engine_id="example", confidence=0.95)
        return DetectionResult(engine_id=None, confidence=0.0)

    def extract(self, path, workspace, opts):
        return ExtractionResult(
            units=[TranslationUnit(id="demo#0", source="Hello")]
        )

    def inject(self, path, units, workspace, opts):
        return InjectionReport(written_files=[])
```
<!-- plugin-example:end -->

El ejemplo se ejecuta en `tests/test_docs.py`.

## Pruebas

```bash
pytest -q -ra
pytest --run-benchmark -s tests/test_tm_benchmark.py
shellcheck -x scripts/*.sh scripts/lib/*.sh
```

- Los tests `sdk` usan el SDK de Ren'Py si está disponible (`RENPY_SDK` o `--sdk`).
- Los tests `argos` y `opus` se omiten si faltan sus modelos o dependencias.
- Los benchmarks solo se ejecutan con `--run-benchmark`.
- Las pruebas no necesitan red: los proveedores HTTP se prueban con servidores falsos.
- En Windows el flujo portable se validó bajo Wine; la validación en un Windows nativo queda pendiente.

## Limitaciones

Consulta [docs/LIMITACIONES.md](docs/LIMITACIONES.md). Resumen:

- Los `.rpyc` no se descompilan a `.rpy`: se leen con el motor/AST; los scripts que el motor no puede cargar pueden quedar como extracción parcial.
- La traducción es automática o asistida; puede requerir revisión editorial.
- El texto dentro de imágenes es experimental y limitado a etiquetas con fondo plano.
- Las cadenas construidas dinámicamente fuera del diccionario y los textos en vídeos no se traducen automáticamente.
- La validación del port Windows se hizo bajo Wine, no en un Windows nativo.

## Créditos y licencia

- Licencia **MIT**: consulta [LICENSE](LICENSE).
- Créditos de la referencia de diseño y terceros: [CREDITS.md](CREDITS.md).
- Modelos y atribuciones: [docs/CREDITS_MODELS.md](docs/CREDITS_MODELS.md).

Hecho para facilitar la localización de juegos Ren'Py en español sin comprometer los archivos originales.

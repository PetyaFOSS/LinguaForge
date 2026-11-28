# LinguaForge

Núcleo modular de localización de videojuegos. El MVP traduce juegos de
**Ren'Py con scripts `.rpy` en claro de inglés a español**; `core/` es
agnóstico de motor y todo lo específico de Ren'Py vive en `plugins/renpy/`.
Añadir motores, formatos o idiomas nuevos debe hacerse con plugins, sin
modificar el núcleo.

## Alcance de esta versión

LinguaForge MVP funciona con juegos Ren'Py que tengan archivos `.rpy` en claro y con archivos `.rpa` RPA-2/3 que contengan `.rpy`. Los `.rpa` se desempaquetan e inyectan; los `.rpyc` no se descompilan, por lo que un juego solo-`.rpyc` queda en extracción parcial.

### Juegos probados

| juego | formato | resultado | estado |
|---|---|---|---|
| Fixture propio (`tests/fixtures/renpy_sample_game`) | `.rpy` en claro | flujo completo `extract → translate → inject → lint` con SDK real | compatible |
| DEEP_VAULT 0.7.7 | `.rpa` | extract, translate e inject reales en Fase 10.5 | compatible |
| Summertime Saga 21.0.0-wip.8194 | `.rpa` solo `.rpyc` | `doctor-game`: `rpa_solo_rpyc` | parcial |
| Stormside 0.23.1.4 | `.rpa` con `.rpy` | el SDK falla al cargar: `box_wrap` sin valor | no compatible |
| Norika's Case 1.1 | `.rpyc` | extracción parcial: 316 cadenas del motor | parcial |

La validación con texto real cubre el parser, los placeholders y Argos: sobre
`tl/english` de Norika's Case se procesaron 14 828 unidades con 0 fallos de
round-trip y 0 ERROR en una muestra de 600. El flujo completo
`extract → translate → inject` se probó con DEEP_VAULT en la Fase 10.5.

## Qué es y qué no es

**Es** una herramienta de línea de comandos con:

- extracción de textos de un juego de Ren'Py con scripts `.rpy` en claro
  mediante su SDK;
- cadena enchufable glosario → TM → traducción automática → manual;
- revisión humana en CSV/PO, memoria de traducción SQLite e inyección segura
  (con respaldo) en `game/tl/<idioma>/`;
- proveedores offline y opcionales de red, con `--offline` para bloquear los
  segundos.

**No es** un descompilador de `.rpyc`, un desempaquetador general de
cualquier formato ni un traductor universal. Los `.rpa` RPA-2/3 con `.rpy`
sí se extraen; los `.rpyc` no se descompilan. En este MVP solo hay un
motor (Ren'Py), un par principal en→es y ningún proveedor cloud real
integrado. El alcance probado es Arch Linux.

## Requisitos

- Python **>=3.11,<3.14**. El mínimo es 3.11 por `tomllib`; el máximo evita
  problemas con dependencias opcionales de Argos.
- Arch Linux (alcance probado).
- Para extraer/inyectar, el SDK de Ren'Py y un juego con `game/`.

## Instalación

Con [uv](https://docs.astral.sh/uv/) (recomendado si tu Python del sistema es
3.14 o más nuevo):

```bash
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -e ".[dev]"
```

Con `pip` y un Python 3.11–3.13:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Si tu distribución no tiene 3.12, instálalo con `uv python install 3.12`,
`pyenv install 3.12` o el gestor de paquetes del sistema.

Extras opcionales:

- `[argos]`: Argos Translate y sus dependencias.
- `[apertium]`, `[ollama]`, `[libretranslate]`, `[cloud]`: sin dependencias
  Python; activan proveedores que usan CLI/HTTP estándar.
- `[dev]`: pytest.

## Flujo de uso (ejecutado sobre una copia del fixture)

El ejemplo usa el fixture propio, que tiene scripts `.rpy` en claro; es el
único flujo completo verificado de extremo a extremo con el SDK real.

Variables usadas en el ejemplo:

```bash
GAME=/ruta/al/juego
PROJECT=/ruta/al/proyecto
SDK=/ruta/al/renpy-sdk
```

Los seis comandos son:

```bash
linguaforge init "$GAME" --project "$PROJECT"
linguaforge extract --project "$PROJECT" --sdk "$SDK"
linguaforge translate --project "$PROJECT" --chain glossary,tm,argos,manual
linguaforge review export --project "$PROJECT" --format csv > review.csv
linguaforge review import --project "$PROJECT" review.csv
linguaforge inject --project "$PROJECT"
```

Salidas reales de la ejecución sobre una copia del fixture (SDK 8.4.1.25072401
y Argos 1.11.0 reales; no se modificó el fixture original):

```text
# init
proyecto: /tmp/opencode/readme_demo/proyecto

# extract
aviso: Verifica que la fuente del juego incluya ñ, á, é, í, ó, ú, ¿, ¡
unidades: 334

# translate
2026-11-24 21:49:27 WARNING: Language en package default expects mwt, which has been added
unidades: 334; con target: 334

# review export > review.csv
# review.csv: cabecera y 334 filas; primeras filas:
# id,status,speaker,source,target,notes
# strings#62416ad77b,mt,,Click to play the video.,Haga clic para reproducir el vídeo.,
# strings#d08572f3d0,mt,,Self-voicing disabled.,Discapacitado autovoicante.,

# review import
actualizadas: 0; sin cambios: 334; desconocidas: 0

# inject
archivos: 4
```

`init` crea `linguaforge.toml`, `units.json`, `tm.sqlite`, `glossary.csv` y
`workspace/`. `inject` crea `game/tl/spanish/` con los cuatro archivos
generados por el SDK. Si el destino existía, crea un respaldo
`tl/spanish.bak-YYYYmmdd-HHMMSS/` salvo `--overwrite`.

Para revisar de verdad, edita el `target` de una o más filas de `review.csv`
antes de `review import`; las filas modificadas pasan a `REVIEWED` y se
guardan en la TM como `human`.

## Proveedores

| id | Red | GPU | Estado de verificación |
|---|---|---|---|
| `glossary` | No | No | Probado real (tests y E2E) |
| `tm` | No | No | Probado real (SQLite, tests y E2E) |
| `manual` | No | No | Probado real (CSV/PO y TM) |
| `argos` | No | No | Probado real con `argostranslate` 1.11.0 y en→es |
| `ollama` | Sí | Opcional | Solo dobles locales; el servidor real no tenía modelos |
| `apertium` | No | No | Solo dobles; el binario no está instalado |
| `libretranslate` | Sí | No | Solo dobles HTTP; no hay servidor local |
| `cloud` | Sí | No | Stub genérico documentado; no hay servicio real |

La cadena por defecto es `glossary,tm,argos,manual`. Los proveedores de red
nunca se usan con `--offline`.

## Rendimiento

### Argos

> Argos es ligero y corre en CPU, pero no es instantáneo. Para juegos
> grandes, usa `--chain glossary,tm,manual` y revisa por lotes, o considera
> Ollama si tienes hardware. El checkpoint por lote permite interrumpir y
> reanudar `translate`.

### Memoria de traducción

Mediciones reales del proyecto (Fase 4.2, S3 de novela visual, mezcla de
consultas b/c; y Fase 4.3 con tope):

| TM / escenario | media por consulta |
|---|---:|
| S3, 1 000 entradas | 1.58 ms |
| S3, 5 000 entradas | 6.59 ms |
| S3, 20 000 entradas | 19.16 ms |
| S3, 50 000 entradas | 43.93 ms |
| Benchmark S3 20 000 con tope 2000 | 9.76 ms |
| Benchmark S3 20 000 sin tope | 17.04 ms |
| Peor caso S2 20 000, clase a, tope 2000 | 463.46 ms (p95 1221.62 ms) |

El parámetro `chain.fuzzy_max_candidates` (por defecto **2000**; `0` = sin
tope) limita los candidatos fuzzy por longitud y longitud más cercana. Es
especialmente importante con TMX grandes de terceros: una TM de decenas de
miles de entradas puede hacer que una búsqueda difusa sin tope sea muy lenta.
El benchmark legado de 50 000 entradas y 100 consultas no relacionadas del
mismo vocabulario quedó en 1372 ms/consulta; no es el caso típico del perfil
S3, pero muestra el peor extremo.

## Tests

```bash
pytest -q
```

- Los tests `sdk` se omiten si no se localiza el SDK. Actívalos con
  `RENPY_SDK=/ruta/al/sdk` al ejecutar pytest (la CLI acepta además `--sdk`).
- Los tests `argos` se omiten si falta `argostranslate` o el paquete en→es.
  Instálalos con `pip install -e ".[argos]"` y
  `linguaforge models install argos --src en --tgt es`.
- El benchmark se omite por defecto. Actívalo con
  `pytest --run-benchmark -s tests/test_tm_benchmark.py`.

No se necesita red para `pytest -q`: los proveedores de red se prueban con
servidores HTTP falsos.

## Seguridad

- Las claves API se leen **solo** de variables de entorno; `api_key_env`
  contiene el nombre de la variable, nunca la clave. No se guardan en el
  proyecto, TM, unidades, logs, `repr` ni errores.
- `--offline` aborta con código 5 si la cadena incluye un proveedor de red.
- La única acción de red explícita de la CLI es
  `linguaforge models install argos`; además, los proveedores de red
  (`ollama`, `libretranslate`, `cloud`) hacen peticiones a sus hosts.
- La inyección escribe solo en `game/tl/<idioma>/` y respalda el destino.

## Cómo escribir un plugin de motor

Un plugin implementa `EnginePlugin` y se registra por entry point
(`linguaforge.engines`) o se coloca en
`~/.config/linguaforge/plugins/`.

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

El ejemplo se ejecuta en `tests/test_docs.py`. Un motor real añade su parser,
extractor e injector, pero la interfaz y el registro son los mismos.

## Limitaciones conocidas

- El alcance probado es Arch Linux.
- El juego de prueba real usa motor 8.5.2 y el SDK probado es 8.4.1; se emite
  un aviso si el SDK es más antiguo que el motor.
- Los `.rpa` RPA-2/3 con `.rpy` se desempaquetan; los `.rpyc` no se descompilan y un juego solo-`.rpyc` produce extracción parcial.
- Verifica que la fuente del juego incluya `ñ, á, é, í, ó, ú, ¿, ¡`.
- El glosario no flexiona género/número en español; revisa esos casos a mano.
- Ollama, Apertium y LibreTranslate no se probaron contra modelos/binarios/
  servidores reales en este entorno; cloud es un stub.
- El benchmark de TM con distribuciones adversas puede superar 50 ms; el tope
  es una cota de trabajo, no una garantía universal.

## Licencia

MIT. Ver `LICENSE` y `CREDITS.md`.

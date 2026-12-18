# Auditoría de portabilidad a Windows

Fecha: 2026-11-29. Alcance: todo el árbol actual de LinguaForge. No se ha
ejecutado nada en Windows; esta auditoría es estática.

Severidad: **Alta** = impide arrancar o perder datos; **Media** = función
degradada o requiere adaptación; **Baja** = mejora de robustez.

## Resumen

| Área | Hallazgo | Archivo:línea | Severidad | Solución |
| --- | --- | --- | --- | --- |
| `init` | Rutas de proyectos en `~/proyectos` y SDK en `~/sdks`. | `src/linguaforge/cli.py:156`, `src/linguaforge/plugins/renpy/sdk.py:296` | Media | `linguaforge.platform` centraliza `projects_dir()`/`sdk_dir()`; Linux conserva el valor histórico. |
| `init`/GUI | `default_paths()` usa `Path.home()/proyectos`. | `scripts/lib/lf_gui_core.py:107-113` | Media | El lanzador portátil pasa `LINGUAFORGE_PORTABLE`; la capa resuelve la carpeta junto al ejecutable. |
| `extract` | Symlinks en la copia ligera. | `src/linguaforge/plugins/renpy/workspace.py:33` | Alta | En Windows no se intenta symlink; copia real. Integrado con `platform.can_use_symlinks()`. |
| `extract --game-engine` | El motor del juego se materializa con `renpy.sh` y `chmod`. | `src/linguaforge/plugins/renpy/sdk.py:381-421` | Alta | En Windows se copia el motor y se usa `lib\py3-*\python.exe` + `renpy.py`; no se depende de `.sh`. |
| `extract`/lint | `renpy.exe` es GUI y puede no devolver stdout/stderr. | `src/linguaforge/plugins/renpy/sdk.py:84-95` | Alta | `platform.engine_command_prefix()` prefiere el Python del SDK; documentado. |
| `extract` | `TMPDIR`/`/tmp` y `tempfile` no centralizados. | `scripts/linguaforge_gui.sh:50`, `scripts/install_models.sh:10` | Media | `platform.temp_root()` y `make_temp()`; los scripts de port usan PowerShell/Python. |
| `extract --tolerant-imports` | Stubs y módulos se instalan en copia; el monkeypatch/sitepath es POSIX-friendly. | `src/linguaforge/cli.py:191-315` | Baja | La lógica es Python puro; en Windows el `PYTHONPATH` usa `os.pathsep` y rutas `Path`. |
| `translate` Argos | Dependencia de paquetes Python y modelos en directorio de usuario. | `src/linguaforge/providers/argos_provider.py` | Media | Incluir dependencias en el venv del port; modelos separados. |
| `translate` OPUS | Ruta `XDG_DATA_HOME` / `~/.local/share`. | `src/linguaforge/providers/opus_mt_provider.py:56-59` | Media | `platform.models_dir()`; en Windows `%APPDATA%\LinguaForge\models` o `models\` portable. |
| `translate` TM/glosario | SQLite y CSV con rutas del proyecto. | `src/linguaforge/core/translation_memory.py`, `src/linguaforge/core/glossary.py` | Baja | `pathlib` y UTF-8; SQLite funciona en Windows. |
| `inject` | `os.rename` del JSON de captura puede fallar si el destino está abierto. | `src/linguaforge/plugins/renpy/capture.py:201-207` | Media | `platform.atomic_replace()`; el script generado elimina el destino antes de renombrar. |
| `inject --capture` | Archivos de captura y `.rpy` se escriben en `gamedir`. | `src/linguaforge/plugins/renpy/capture.py:142-180` | Baja | UTF-8 explícito y `platform.write_utf8`; búsqueda de captura ya cubre varias rutas. |
| `inject --overwrite` | `_publish` renombra el directorio `tl`; puede fallar con archivos abiertos. | `src/linguaforge/plugins/renpy/injector.py:580-620` | Media | Reintentos acotados en la capa de port (documentado); no borrar a medias. |
| `inject --set-default-language` | `define config.default_language` es multiplataforma. | `src/linguaforge/plugins/renpy/injector.py` | Baja | Sin cambios. |
| Fuentes | `FontGroup` y rutas con espacios/acentos. | `src/linguaforge/plugins/renpy/injector.py` | Baja | `Path`/UTF-8; el nombre de fuente se cita en el `.rpy`. |
| `harvest` | Búsqueda de captura en rutas POSIX y `HOME`. | `src/linguaforge/plugins/renpy/capture.py:105-125` | Media | `find_capture()` usa `Path`; añadir `%APPDATA%`/portable a la lista (documentado). |
| `doctor-game` | Recorre `.rpa` y fuentes; no usa shell. | `src/linguaforge/plugins/renpy/game_report.py` | Baja | Python puro. |
| `verify`/lint | Ejecuta `renpy.sh`; en Windows `renpy.exe` no captura salida. | `src/linguaforge/plugins/renpy/sdk.py:194-240` | Alta | `platform.engine_command_prefix()` + captura stdout/stderr. |
| GUI Tk | `os.killpg`, `SIGINT`, `subprocess.Popen` POSIX. | `scripts/lib/lf_gui_core.py:488-536` | Alta | `platform.cancel_process()`; el port usa un lanzador Python/`.bat`. |
| GUI Tk | `zenity` y `linguaforge_gui.sh` son bash. | `scripts/linguaforge_gui.sh:162-326` | Alta | En Windows se usa Tk directo y un backend Python; no se invoca bash. |
| GUI Tk | Códigos 7/8/9/10/130 viven en el shell. | `scripts/linguaforge_gui.sh:146-150` | Media | Mantener los mismos códigos en el backend Python del port. |
| `jugar_es.sh` | `chmod +x`, `#!/bin/sh`, `exec`. | `scripts/linguaforge_gui.sh:1055-1086` | Alta | Equivalente `jugar_es.bat` con `set RENPY_LANGUAGE` y arranque del `.exe`. |
| Build | No hay `LinguaForge.spec`, ni workflow Windows. | — | Alta | Añadidos en `port windows/build/`. |
| Modelos | `install_models.sh` usa bash, `curl`, `jq`, `python3`. | `scripts/install_models.sh` | Media | `models/LEEME_MODELOS.md` y build PowerShell; modelos separados del programa. |
| Rutas largas | No se aplica `\\?\` sistemáticamente. | `src/linguaforge/platform.py:136` | Media | `long_path()` disponible; se usa en el launcher/build cuando haga falta. |
| Mayúsculas | `tl/` puede colisionar en NTFS. | `src/linguaforge/platform.py:154` | Media | `collision_groups()` para detectar antes de publicar. |
| Nombres reservados | No se valida `CON`, `NUL`, etc. | `src/linguaforge/platform.py:166` | Media | `invalid_filename_reason()`; se usará en el importador de proyectos del port. |
| Consola | Codepage no UTF-8 puede romper logs. | `src/linguaforge/platform.py:214` | Media | `console_needs_utf8()`; el port configura `PYTHONUTF8=1` y logs UTF-8. |
| Cancelación | `SIGTERM`/`SIGINT` y grupos de procesos no existen igual en Windows. | `scripts/lib/lf_gui_core.py:527` | Alta | `platform.cancel_process()` con `CTRL_BREAK_EVENT` y fallback `terminate()`. |
| Espacio | GUI usa `df`/`du`; no `shutil.disk_usage` centralizado. | `scripts/linguaforge_gui.sh:850-890` | Media | El backend port usa `shutil.disk_usage` por unidad. |
| `which` | `shutil.which` para SDK/Apertium/zenity. | `src/linguaforge/plugins/renpy/sdk.py:73`, `src/linguaforge/cli.py:1013` | Baja | Funciona en Windows; las dependencias externas se documentan. |
| `shell=True` | No se encontró uso de `shell=True` en Python. | — | — | Sin cambio. |
| Señales/código 130 | El shell usa traps; Tk usa `SIGINT`. | `scripts/linguaforge_gui.sh:303`, `scripts/lib/lf_gui_core.py:527` | Alta | Mantener 130 al cancelar; backend Windows usa evento de consola. |

## Notas por fase

- **`init`**: la ruta del proyecto se pasa explícitamente; el modo portable
  debe fijar `LINGUAFORGE_PORTABLE` antes de crear el proyecto.
- **`extract`**: la cadena SDK → motor propio y `--tolerant-imports` son Python
  puro; el punto delicado es el lanzador del SDK y la copia sin symlinks.
- **`translate`**: Argos/OPUS no requieren shell; los modelos se separan del
  programa para no inflar el ZIP.
- **`inject`**: los archivos generados son UTF-8; la única operación sensible
  es el reemplazo de `tl` con archivos abiertos.
- **`harvest`**: no ejecuta el motor; solo lee JSON y el proyecto.
- **`doctor-game`**: no ejecuta el motor; usa `pathlib` y lectura binaria.
- **GUI**: el port no usa `linguaforge_gui.sh`; usa Tk y el backend Python.
  `zenity` solo queda como opción en Linux.
- **Códigos**: 7, 8, 9, 10 y 130 se conservan; el port no los reinterpreta.

## Riesgos que no se pueden cerrar sin Windows

- SmartScreen/antivirus puede bloquear un `.exe` no firmado.
- `renpy.exe`/`python.exe` de un SDK concreto pueden tener dependencias de
  Visual C++ no presentes en el equipo.
- Las rutas >260 y OneDrive solo se pueden validar en un Windows real.
- La salida de `renpy.exe` y los codepages de consola requieren prueba real.

## Tabla final de cierre (16.1)

| Hallazgo | Estado |
| --- | --- |
| `linguaforge_gui.sh` bash/zenity/`/tmp`/`HOME`/`chmod`/`realpath` | **Pendiente solo en Linux**, por diseño; **resuelto para Windows** con `launchers/gui_backend.py` y Tk, sin bash. Requiere Windows para validar. |
| Symlinks en copia ligera | **Resuelto**: `platform.can_use_symlinks()`; Windows copia real. |
| `renpy.exe` sin stdout/stderr | **Resuelto en código**: `platform.engine_command_prefix()` usa Python del `lib` + `renpy.py`. **Requiere Windows** para validar. |
| `materialize_game_engine_sdk` `.sh`/`chmod` | **Pendiente**: la ruta `--game-engine` con motor del juego en Windows necesita wrapper/validación. |
| Cancelación `killpg`/`SIGINT` | **Resuelto**: `platform.cancel_process()`; Linux conserva 130. |
| `install_models.sh` curl/jq/bash | **Resuelto**: `scripts/install_models.py` con `urllib`, `shutil.disk_usage` y `tempfile`. |
| `TMPDIR`/`/tmp` | **Resuelto** en la capa Python; el shell Linux conserva `TMPDIR` como comportamiento histórico. |
| `HOME` en GUI/core | **Resuelto** en `lf_gui_core`/`lf_gui_tk`: `platform.config_dir/projects_dir/sdk_dir`. |
| `chmod`/bits de ejecución | **Solo Linux**: el port Windows usa `.bat`; no hay `chmod` en el flujo Windows. |
| `os.rename` de captura | **Resuelto en código** con eliminación previa; **requiere Windows** para probar archivos abiertos. |
| `shutil.disk_usage` por unidad | **Pendiente**: el backend Windows aún no hace la comprobación de espacio de 10.11. |
| Códigos 7/8/9/10/130 | **Resuelto** en el backend: devuelve el código del CLI y la GUI lo interpreta. **Requiere Windows** para probar la GUI real. |
| `which` | **Aceptado**: `shutil.which` es multiplataforma; Apertium/zenity son dependencias opcionales. |
| `shell=True` | **No existe** en Python. |
| `jugar_es.bat` | **Añadido**: `RENPY_LANGUAGE=spanish`, rutas relativas `%~dp0`, funciona con espacios. |
| Build/spec/workflow | **Añadido**; no ejecutado en Windows. |
| Rutas largas/colisiones/nombres reservados | **Capa disponible** en `platform.py`; la integración completa de GUI queda pendiente. |
| SmartScreen/antivirus/OneDrive | **Requiere Windows**. |

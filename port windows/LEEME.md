# LinguaForge para Windows — carpeta portable

Esta carpeta contiene el material para producir una distribución **portable**
de LinguaForge para Windows. No incluye binarios ni modelos: se construyen en
una máquina Windows o en CI. En Linux no cambia nada del flujo actual.

## Contenido

- `AUDITORIA.md`: dependencias POSIX y plan de adaptación.
- `build/LinguaForge.spec`: receta PyInstaller en modo carpeta.
- `build/build_windows.ps1`: crea el venv, instala versiones fijadas, ejecuta
  PyInstaller, descarga el SDK de Ren'Py de Windows y verifica su SHA-256.
- `build/.github/workflows/windows.yml`: workflow para `windows-latest`.
- `launchers/LinguaForge.bat`: lanzador de respaldo.
- `launchers/jugar_es.bat`: equivalente de `jugar_es.sh`.
- `launchers/entrypoint.py`: entrada única para CLI y GUI.
- `launchers/gui_backend.py`: backend Python de la misma ventana Tk, sin bash
  ni zenity; implementa `--list-pairs`, `--list-engines` y el contrato
  `PROGRESS`/`RESULT`/`ERROR`.
- `models/LEEME_MODELOS.md`: modelos que van aparte y tamaño esperado.
- `PRUEBAS_WINDOWS.md`: lista de comprobación manual.

## Construcción (en Windows)

```powershell
cd "port windows"
powershell -ExecutionPolicy Bypass -File build\build_windows.ps1
```

El resultado queda en `build\dist\LinguaForge\` y un `.zip`. No se necesita
instalador ni permisos de administrador. El programa vive en una carpeta; los
datos y proyectos van junto a ella si se puede escribir, o en
`%APPDATA%\LinguaForge` si no.

## Uso

```bat
LinguaForge.bat --help
LinguaForge.bat init "C:\Juegos\Mi Juego" --project "%~dp0proyectos\Mi Juego"
LinguaForge.bat extract --project "%~dp0proyectos\Mi Juego"
```

Para jugar una copia traducida, usa `jugar_es.bat` dentro de la copia o el
lanzador que genere el flujo.

## Límites

La validación real de Windows está pendiente: este entorno es Linux y no hay
Windows ni `xvfb`. La GUI Tk y el lanzador del SDK deben probarse en un
Windows 10/11 real. Ver `docs/LIMITACIONES.md` y `PRUEBAS_WINDOWS.md`.

## Por qué no se duplica el código

El port se construye **desde el repositorio** (`pyproject.toml`, `src/`,
`scripts/`). Duplicar el código en esta carpeta crearía dos versiones que se
desincronizan; el `.spec` y los scripts apuntan al árbol principal. Esta
carpeta solo añade lo específico de Windows.

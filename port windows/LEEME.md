# LinguaForge para Windows — material del port

Esta carpeta contiene el material para producir una distribución **portable**
de LinguaForge para Windows. El código de la aplicación vive en el resto del
repositorio (`src/`, `scripts/`, `pyproject.toml`); aquí solo está lo
específico de Windows.

## Contenido

- `build/LinguaForge.spec`: receta PyInstaller en modo carpeta.
- `build/build_windows.ps1`: crea el entorno virtual, instala versiones
  fijadas, ejecuta PyInstaller, descarga el SDK de Ren'Py de Windows y verifica
  su SHA-256.
- `build/.github/workflows/windows.yml`: workflow para `windows-latest`.
- `launchers/LinguaForge.bat`: lanzador de respaldo.
- `launchers/jugar_es.bat`: lanzador equivalente a `jugar_es.sh`.
- `launchers/entrypoint.py`: entrada única para CLI y GUI.
- `launchers/gui_backend.py`: backend Python de la ventana Tk, sin bash ni
  zenity; implementa `--list-pairs`, `--list-engines` y el contrato
  `PROGRESS`/`RESULT`/`ERROR`.
- `models/LEEME_MODELOS.md`: modelos que se distribuyen aparte del repo.

## Construcción (en Windows)

```powershell
cd "port windows"
powershell -ExecutionPolicy Bypass -File build\build_windows.ps1
```

El resultado queda en `build\dist\LinguaForge\` y un `.zip`. No se necesita
instalador ni permisos de administrador. El programa vive en una carpeta; los
datos y proyectos van junto a ella si se puede escribir, o en
`%APPDATA%\LinguaForge` si no. Los modelos OPUS-MT se copian después en
`models\opus-mt\`; consulta `models\LEEME_MODELOS.md`.

## Uso

```bat
LinguaForge.bat --help
LinguaForge.bat init "C:\Juegos\Mi Juego" --project "%~dp0proyectos\Mi Juego"
LinguaForge.bat extract --project "%~dp0proyectos\Mi Juego"
```

Para jugar una copia traducida, usa `jugar_es.bat` dentro de la copia o el
lanzador que genere el flujo.

## Validación

La versión portable con `LinguaForge.exe` y `LinguaForgeCLI.exe` se ha probado
bajo Wine: ayuda, `doctor`, GUI en modo smoke y flujo completo
`extract → translate → inject`. La validación en un Windows 10/11 nativo
(SmartScreen, antivirus, OneDrive, rutas largas y Tkinter con DPI real) queda
pendiente. Consulta `docs/LIMITACIONES.md`.

## Por qué no se duplica el código

El port se construye **desde el repositorio** (`pyproject.toml`, `src/`,
`scripts/`). Duplicar el código en esta carpeta crearía dos versiones que se
desincronizan; el `.spec` y los scripts apuntan al árbol principal. Esta
carpeta solo añade lo específico de Windows.

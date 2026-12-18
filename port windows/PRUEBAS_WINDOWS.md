# Pruebas manuales en Windows

Estado: **pendiente de ejecutar en un Windows real**. Estos pasos no se han
validado en este entorno Linux.

## Preparación

1. Descomprime `LinguaForge-windows.zip` en una ruta con espacios y acentos,
   por ejemplo `C:\Usuarios\Nombre\Mis Juegos\LinguaForge`.
2. Comprueba que no hace falta instalar Python, .NET ni ningún runtime.
3. Abre PowerShell y ejecuta:

```powershell
.\launchers\LinguaForge.bat --help
.\launchers\LinguaForge.bat models install argos
```

Resultado esperado: ayuda con los subcomandos y el modelo Argos instalado en
`models\` o `%APPDATA%\LinguaForge\models`.

## Juego de ejemplo

Usa una copia de un juego Ren'Py de prueba; nunca el original.

```powershell
.\launchers\LinguaForge.bat init "C:\Juegos\Muestra" --project ".\proyectos\Muestra"
.\launchers\LinguaForge.bat extract --project ".\proyectos\Muestra"
.\launchers\LinguaForge.bat translate --project ".\proyectos\Muestra" --chain glossary,tm,argos,manual
.\launchers\LinguaForge.bat inject --project ".\proyectos\Muestra" --game-path "C:\Juegos\Muestra_copia"
```

Comprueba: `init` no toca el original; `extract` crea unidades; `translate`
termina; `inject` crea `tl\spanish` en la copia; el juego abre con
`jugar_es.bat`.

## Captura

```powershell
.\launchers\LinguaForge.bat inject --project ".\proyectos\Muestra" --game-path "C:\Juegos\Muestra_copia" --capture
```

Juega la copia, abre menús y poemario, cierra. Debe existir
`C:\Juegos\Muestra_copia\game\zz_linguaforge_capture.json`.

```powershell
.\launchers\LinguaForge.bat harvest ".\proyectos\Muestra" --dry-run
.\launchers\LinguaForge.bat harvest ".\proyectos\Muestra"
.\launchers\LinguaForge.bat inject --project ".\proyectos\Muestra" --game-path "C:\Juegos\Muestra_copia" --overwrite
```

Resultado esperado: el segundo `inject`, sin `--capture`, retira la captura y
deja la copia limpia.

## SDK y motor

- Prueba con un juego que tenga `renpy.exe` y con otro que solo tenga
  `renpy/` + `lib/`.
- Comprueba que `extract --game-engine` usa el Python del SDK y devuelve
  stdout/stderr (no se queda en una ventana sin salida).
- Si falla, revisa `logs\` y prueba `--sdk` con la carpeta del SDK.

## Rutas y bloqueos

- Ruta con espacios y acentos.
- Proyecto en OneDrive.
- Ruta de más de 260 caracteres.
- Juego abierto mientras se inyecta: debe dar un mensaje claro y no dejar
  archivos a medias.
- Antivirus/SmartScreen: el ZIP es una carpeta portable, no un instalador;
  si Windows bloquea el `.exe`, usa «Más información → Ejecutar de todas
  formas» solo tras verificar la suma del ZIP.

## GUI

El port incluye Tkinter y `launchers/gui_backend.py` (sin bash). Prueba
`launchers\entrypoint.py --gui` o `LinguaForge.exe --gui`. La validación visual
de la ventana y del diálogo de importación de captura está pendiente.

## Códigos

Comprueba que 7, 8, 9, 10 y 130 mantienen su significado, y que la
verificación final no concluyente termina como «Terminado con avisos» sin
borrar la copia.

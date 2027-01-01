# Limitaciones conocidas

Este documento describe lo que LinguaForge **no garantiza** hoy. No es una
lista de funciones futuras ni una promesa de cobertura.

## Cobertura de interfaz

- La extracción combina diálogo, menús, literales `_()` del código Python,
  pantallas SL2 y datos que el juego lee (`poemwords.txt`, textos, CSV).
- La inyección añade `zz_linguaforge_ui.rpy`, que traduce en tiempo de
  ejecución cualquier `Text` cuya cadena esté en el diccionario, aunque el
  juego no la haya envuelto en `_()`. Esto cubre botones, pantallas y
  palabras de minijuegos creadas por código.
- El **modo de captura** deja de ser necesario para menús, pantallas,
  poemarios y textos de datos; sigue disponible como red de seguridad.
- El texto dentro de imágenes, vídeos o assets gráficos no se puede traducir.
- Las cadenas construidas dinámicamente que no estén en el diccionario
  (nombres concatenados, fechas formateadas, variables) siguen en el idioma
  original. El parche solo aplica coincidencias exactas.
- Un minijuego que use un formato de datos no soportado o lógica propia
  puede requerir una regla específica o captura.

## Fuentes

- Algunas fuentes decorativas del juego no cubren todos los caracteres
  españoles. El respaldo por `FontGroup` usa `DejaVuSans.ttf`, pero el aspecto
  del texto que use una fuente sin glifos puede cambiar.
- No se sustituyen ni se modifican los archivos de fuente originales.

## Motores y validación

- La validación automática se ha hecho en Linux, con los motores Ren'Py
  6.99, 7.5, 8.3 y 8.5 disponibles en este entorno. No se garantiza el mismo
  resultado en otras distribuciones, arquitecturas o versiones del motor.
- Los tests automáticos no abren una ventana real: no hay `xvfb-run` instalado.
  Las comprobaciones visuales de menús, poemario, guardado y fuentes quedan
  pendientes de una sesión gráfica.
- El lint del SDK es una comprobación de parseo, no una prueba de que el juego
  se pueda jugar de principio a fin. Un lint no concluyente se trata como
  «Terminado con avisos» cuando la inyección ya terminó.
- Los mensajes `Image '…' not found.` pueden venir de etiquetas de imagen del
  propio juego; no implican que falte un `.rpa` en la copia.

## Calidad de traducción

- Argos y OPUS-MT son traducción automática. No hay una evaluación con
  puntuación humana, revisión editorial ni garantía de naturalidad.
- El modo de captura y `harvest` filtran ruido, pero pueden omitir cadenas
  dudosas o importar alguna interfaz que no se había traducido antes.

## Seguridad de archivos

- Los juegos originales se tratan como solo lectura. La inyección y las
  pruebas se hacen sobre copias; el modo de captura escribe únicamente en la
  copia jugable.
- La limpieza de capturas solo borra archivos con la cabecera de LinguaForge.
  Un archivo ajeno con el mismo nombre se conserva.


## Windows

- Los juegos empaquetados solo para Windows (`.exe`, `lib/py3-windows-*`) se
  pueden extraer con su motor mediante **Wine** o, si no está, con el SDK de
  Ren'Py. La GUI genera `jugar_es.sh` (Wine) y `jugar_es.bat` (Windows).
- El port portable de Windows incluye `LinguaForge.exe` y
  `LinguaForgeCLI.exe`; su flujo completo se ha verificado bajo Wine.
- La validación en un Windows nativo (SmartScreen, antivirus, OneDrive, rutas
  >260 y Tkinter con DPI real) queda pendiente fuera del entorno de pruebas.


## Juegos multiidioma con base no inglesa

- Si el juego trae su texto base en ruso (u otro idioma) y una traducción
  inglesa en `tl/english` (en `.rpy` o `.rpyc`), LinguaForge usa esa
  traducción como fuente.
- Si el texto pendiente es mayoritariamente ruso y no hay traducción inglesa,
  LinguaForge detecta el idioma y usa automáticamente el modelo OPUS-MT
  `ru→es`; también puede seleccionarse el par **Ruso → Español** en la GUI.
- Las líneas que no tengan texto en el idioma fuente se quedan en el idioma
  base.
- Para que el español aparezca en el selector del juego se publica como
  `english_lf` y se redirige el botón inglés con `--alias-language english`.
  Si el menú usa botones propios que no pasan por `Language`/`SetVariable`,
  el alias puede no interceptarlo, aunque el juego arranca en español.


## Claves de cadenas en juegos con base no inglesa

- Las cadenas se inyectan con la clave del idioma base (`old`) y el español
  como `new`; el texto inglés solo se usa como entrada de traducción
  (`mt_source`). Así los menús y botones que llaman a `_()` con el texto base
  encuentran la traducción.
- Las cadenas que solo existen en la traducción de origen se añaden también.
- Las líneas sin texto en el idioma fuente siguen mostrando el idioma base.


## Calidad de traducción y contexto

- Argos y OPUS-MT traducen oraciones completas, pero no usan memoria de
  escena. Para eso hay que usar un proveedor LLM (Ollama), que recibe las dos
  líneas anteriores, la siguiente, el hablante y la escena.
- Las traducciones automáticas pueden dejar frases mejorables o algún resto
  en inglés; el aviso de calidad indica cuántas revisar.
- El texto incrustado en imágenes y las cadenas dinámicas fuera del
  diccionario siguen necesitando revisión manual o captura.


## Imágenes

- La traducción de imágenes es experimental y se ejecuta antes de jugar, no
  durante la partida.
- Solo se reemplazan etiquetas únicas con fondo plano y alta confianza; los
  logos, menús compuestos y CGs se omiten para no dañar el arte.
- Las imágenes dentro de `.rpa` se pueden escanear con `--include-rpa`; el
  modo es más lento porque extrae temporalmente las imágenes. Sin ese flag
  solo se leen las imágenes sueltas de `game/`.
- El texto artístico puede requerir inpainting o edición manual.


## UI e imágenes

- La casilla de imágenes es beta y está desactivada por defecto.
- No se ha podido abrir una ventana real en este entorno sin `xvfb-run`; la
  validación visual de la UI queda pendiente.
- Si Tesseract o Pillow faltan, el flujo avisa y continúa con el juego; no
  cancela la traducción.

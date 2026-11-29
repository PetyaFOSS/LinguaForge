# Limitaciones conocidas

Este documento describe lo que LinguaForge **no garantiza** hoy. No es una
lista de funciones futuras ni una promesa de cobertura.

## Cobertura de interfaz

- La extracción de diálogo y menús es la vía principal. Los literales de
  pantallas SL2 no se extraen del AST de un juego solo `.rpyc`; para ellos se
  usa el **modo de captura**, que solo ve textos que pasan por el motor.
- La captura depende de que el jugador abra las pantallas y menús. Una cadena
  que nunca se muestra, o que se construye por código sin pasar por
  `translate_string`, no aparece.
- El texto dentro de imágenes, vídeos o assets gráficos no se puede traducir.
- Los argumentos no literales y el texto generado dinámicamente pueden quedar
  fuera de la captura y de la extracción.

## Fuentes

- Algunas fuentes del juego no cubren todos los caracteres españoles
  (`y3.ttf`, `F25_Bank_Printer.ttf`, `Zametka_Parletter.otf`, etc.). El
  respaldo por `FontGroup` usa `DejaVuSans.ttf`, pero el aspecto del texto que
  use una fuente sin glifos puede cambiar.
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

- El port a Windows **no está validado**. Solo se ha preparado la capa de
  portabilidad, la documentación y los scripts de construcción en Linux.
- No se ha probado `renpy.exe`, el Python interno del SDK, SmartScreen,
  antivirus, OneDrive, rutas >260, Tkinter en Windows ni la GUI.
- El ZIP portable y la carpeta `port windows` son material de construcción;
  no se ha generado ni ejecutado un binario Windows en este entorno.

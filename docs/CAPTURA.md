# Modo de captura de textos sin traducir

La captura sirve para juegos con pantallas cuyos literales no se pueden
extraer del AST (por ejemplo, juegos solo `.rpyc`). LinguaForge instala un
envoltorio en la **copia jugable** que anota los textos que el motor intenta
mostrar sin traducción. Después se importan y se traducen offline.

## 1. Crear la copia con captura

Desde la terminal:

```bash
linguaforge translate --project /ruta/proyecto --offline
linguaforge inject --project /ruta/proyecto --game-path /ruta/copia --capture
```

El modo está apagado por defecto. En la ventana, activa
«Modo de captura (guarda textos sin traducir mientras juegas)» antes de
empezar; el flujo headless recibe `LF_CAPTURE=1`.

No se modifica el juego original: el archivo se escribe en la copia, en
`game/zz_linguaforge_capture.json`, y el envoltorio en
`game/zz_linguaforge_capture.rpy`.

## 2. Jugar y abrir los menús

Juega la copia y abre las pantallas que quieras cubrir: menús, preferencias,
galería, diálogos con textos de interfaz, etc. El envoltorio no cambia lo que
se muestra; solo guarda los textos que pasan por `translate_string`. El
volcado es periódico y también al salir.

## 3. Importar la captura

```bash
linguaforge harvest /ruta/proyecto --offline
```

`harvest` busca la captura en la copia y en las rutas habituales
(`<juego>/game`, `<copia>/game`, `<copia>/game/saves`, el proyecto, etc.). Si
no la encuentra, muestra todas las rutas probadas. También puedes indicarla:

```bash
linguaforge harvest /ruta/proyecto \
  --from /ruta/copia/game/zz_linguaforge_capture.json \
  --offline
```

Para ver qué haría sin escribir nada:

```bash
linguaforge harvest /ruta/proyecto --dry-run
```

El comando:

- normaliza comillas exteriores, espacios y etiquetas antes de comparar;
- descarta vacíos, solo etiquetas, números/contadores/fechas, mensajes
  `Image '…' not found.`, cadenas ya extraídas o ya traducidas, texto
  probablemente español y texto glitch/símbolos;
- conserva `[var]` y `{tag}`;
- añade las restantes como unidades `string` con origen `capture`;
- las traduce con la cadena de proveedores del proyecto;
- informa de leídas, filtradas por categoría, nuevas y traducidas.

Si quieres incluir las cadenas dudosas (probable español o glitch), usa
`--include-uncertain`.

En la ventana, el botón «Importar captura» ejecuta este paso para el proyecto
y la copia actuales, muestra leídas/nuevas y ofrece reinyectar sin captura
para dejar la copia limpia.

## 4. Volver a inyectar

```bash
linguaforge inject --project /ruta/proyecto --game-path /ruta/copia
```

Las cadenas nuevas se publican en `game/tl/<idioma>/zz_linguaforge_strings.rpy`
junto con las demás. No se duplica un `old` ya presente.

Si no pasas `--capture` y la copia tiene una captura anterior de LinguaForge,
`inject` retira `zz_linguaforge_capture.rpy`, `.rpyc` y `.json` para dejar la
copia limpia. Solo lo hace si el `.rpy` lleva la cabecera de LinguaForge; un
archivo ajeno con el mismo nombre se conserva. Con `--dry-run` solo informa
de lo que retiraría.

## 5. Repetir

Puedes jugar otra vez con la captura activa; el archivo se fusiona con el
anterior. Importar dos veces la misma captura no duplica unidades.

## Limitaciones

No se capturan textos que:

- se construyen por código sin pasar por `translate_string`/`substitute`;
- están dentro de imágenes;
- son argumentos no literales que el juego no llega a evaluar como texto.

El modo de captura no sustituye a la extracción de diálogo ni de menús.

# Golden de traducción Ren'Py

- **SDK:** Ren'Py 8.4.1.25072401
- **Generado el:** 2026-11-24
- **Origen:** `tests/fixtures/renpy_sample_game/game/`
- **Comando exacto** (sobre una copia temporal del fixture, nunca sobre el fixture):

  ```sh
  rm -rf /tmp/opencode/golden_build
  cp -a tests/fixtures/renpy_sample_game /tmp/opencode/golden_build
  SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy \
    /opt/renpy-sdk/renpy.sh /tmp/opencode/golden_build translate spanish --empty
  ```

- **Opciones usadas:** `--empty` (los `new` se generan vacíos; no se editaron
  a mano).
- **Archivos producidos:** `script.rpy`, `common.rpy`, `options.rpy`,
  `screens.rpy`.
- **Nota:** el SDK escribe estos `.rpy` con BOM UTF-8. Se conserva para que
  `serialize(parse(texto)) == texto` sea byte a byte.

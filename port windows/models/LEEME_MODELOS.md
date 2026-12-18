# Modelos de traducción para Windows

Los modelos **no** se incluyen en el repositorio ni en el ZIP de LinguaForge.
Se descargan en la máquina Windows o se copian desde una instalación Linux.

## Estructura

```text
models/
  opus-mt/
    en-es/
      model.bin
      config.json
      source.spm
      target.spm
  argos/
    en_es/            (paquete instalado por argostranslate)
```

La ruta se puede fijar con `[engine.renpy]`/proveedor o con la variable de
entorno que use el proveedor. El port usa `models\` junto al ejecutable si es
escribible; si no, `%APPDATA%\LinguaForge\models`.

## Tamaños orientativos

- OPUS-MT base en→es: cientos de MB.
- OPUS-MT big: aproximadamente 1–2 GB.
- Argos en→es: cientos de MB, según el paquete.

## Descarga

En Windows, el script `build_windows.ps1` solo construye el programa; los
modelos se instalan aparte:

```powershell
python scripts\install_models.py --model base
# o coloca el modelo OPUS-MT convertido en models\opus-mt\en-es
```

No se descarga nada durante la fase de auditoría/construcción desde Linux.

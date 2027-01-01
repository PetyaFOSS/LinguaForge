# Modelos de traducción para Windows

Los pesos de los modelos **no** se guardan en el repositorio Git. La versión
portable publicada en GitHub Releases sí los incluye ya instalados en
`models\opus-mt\`; si construyes el port desde el código, puedes descargarlos o
copiarlos desde una instalación Linux.

## Estructura

```text
models/
  opus-mt/
    opus-mt-en-es/          modelo base en→es
    opus-mt-tc-big-en-es/   modelo big en→es
    opus-mt-ru-es/          modelo ruso→español
```

Cada carpeta contiene los archivos de CTranslate2 y SentencePiece
(`model.bin`, `config.json`, `source.spm`, `target.spm`, etc.).

## Tamaños orientativos

- `opus-mt-en-es` (base): unos 80 MB.
- `opus-mt-tc-big-en-es` (big): unos 230 MB.
- `opus-mt-ru-es`: unos 80 MB.

La ruta se puede fijar con la configuración del proveedor o con la variable de
entorno correspondiente. El port usa `models\` junto al ejecutable si es
escribible; si no, `%APPDATA%\LinguaForge\models`.

## Descarga y licencia

Los modelos provienen de Helsinki-NLP / OPUS-MT y se publican bajo licencia
CC-BY-4.0:

- <https://huggingface.co/Helsinki-NLP/opus-mt-en-es>
- <https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-en-es>
- <https://huggingface.co/Helsinki-NLP/opus-mt-ru-es>

Consulta `docs/CREDITS_MODELS.md` para la atribución completa. El instalador
para Linux está en `scripts/install_models.sh` y `scripts/install_models.py`.

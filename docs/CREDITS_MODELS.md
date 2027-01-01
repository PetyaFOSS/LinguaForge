# Créditos de modelos

## OPUS-MT (Helsinki-NLP)

LinguaForge puede instalar modelos OPUS-MT para el par en→es:

- `Helsinki-NLP/opus-mt-en-es` (base).
- `Helsinki-NLP/opus-mt-tc-big-en-es` (big, opcional y más pesado).
- `Helsinki-NLP/opus-mt-ru-es` (ruso→español).

- **Licencia:** CC-BY-4.0.
- **Autoría:** Helsinki-NLP / proyecto OPUS-MT.
- **Repositorios:**
  - <https://huggingface.co/Helsinki-NLP/opus-mt-en-es>
  - <https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-en-es>

### Atribución

Los modelos se descargan desde Hugging Face y se convierten localmente a
CTranslate2 int8 con `ct2-transformers-converter`. El repositorio Git no
incluye los pesos; la versión portable de Windows publicada en GitHub Releases
los redistribuye con esta atribución y bajo la licencia CC-BY-4.0.

### Model card del modelo big

Consultada el **2026-11-25**:

- `language: en, es`
- `source language(s): eng`
- `target language(s): spa`
- No menciona ningún token de idioma destino (`>>…<<`).

Conclusión: según la model card, `opus-mt-tc-big-en-es` **no requiere** un token
de idioma destino para traducir en→es. El instalador, si no puede leer la
tarjeta o no lo determina, prueba la prueba de humo sin token y, si falla, con
`>>es<<`; el resultado se guarda en `model_info.json`.

### Modelo ruso→español

- `Helsinki-NLP/opus-mt-ru-es` (variante `ru`, instalable con
  `scripts/install_models.sh --model ru`).
- **Licencia:** CC-BY-4.0.
- **Autoría:** Helsinki-NLP / proyecto OPUS-MT.
- **Repositorio:** <https://huggingface.co/Helsinki-NLP/opus-mt-ru-es>
- La prueba de humo del instalador usa una frase en ruso y verifica que la
  salida no quede vacía ni sea idéntica a la entrada. `model_info.json`
  guarda `target_token: null` cuando el modelo no requiere token.

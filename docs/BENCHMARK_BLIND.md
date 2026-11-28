# Banco de calidad a ciegas

Procedimiento para comparar motores en→es sin que el revisor sepa qué motor
generó cada traducción.

## 1. Generar

```bash
python scripts/bench_blind.py \
  --units /ruta/proyecto/units.json \
  --game BloomAgain \
  --n 100 \
  --seed 20261128 \
  --engines argos,opus_base
```

- La muestra es estratificada por tipo (`dialogue`/`string`), tramo de
  longitud (corta/media/larga ≤512 tokens) y archivo de `origin`.
- Incluye al menos 10 unidades con marcadores (`[x]`, `{tag}`, `%s`, `[[`,
  `{{`) si existen.
- Excluye unidades con `target` previo, vacías o de más de 512 tokens.
- Traduce **directamente con cada proveedor**, sin glosario ni TM.
- `opus_big` solo se ofrece si el modelo está instalado; el informe lo indica.

Salida en `<proyecto>/bench/`:

- `bench_<juego>_blind.csv`: `id,tipo,origen_texto,A,B,puntaje,errores`
  (o A,B,C si hay tres motores). Las columnas de traducción están barajadas
  por unidad; no contienen el nombre del motor.
- `bench_<juego>_key.json`: clave separada con motores, versiones, semilla y
  el orden A/B/C de cada unidad.

## 2. Puntuar

Edita el CSV:

- `puntaje`: un valor 0/1/2 **por columna**, separado por `;`.
  Ejemplo con dos motores: `2;1`.
- `errores`: códigos por columna separados por `;`; dentro de cada columna,
  varios códigos con comas. Ejemplo: `PH,GEN;OMI`.
- Códigos: `PH` marcadores, `NOM` nombres propios, `LIT` literal, `GEN`
  género/concordancia, `REG` registro, `OMI` omisión, `ING` quedó en inglés,
  `OTR` otros.

```bash
python scripts/bench_score.py \
  --csv /ruta/proyecto/bench/bench_BloomAgain_blind.csv \
  --key /ruta/proyecto/bench/bench_BloomAgain_key.json
```

Añade `--json` para la salida estructurada. El cálculo falla si falta algún
puntaje, si no hay uno por columna o si algún valor no es 0/1/2. La clave no se
revela hasta que todos los puntajes son válidos.

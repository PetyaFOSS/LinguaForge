# Líneas base de regresión

Estos conteos son el mínimo que debe conservar cada proyecto. No se imprimen
textos de juego, solo recuentos.

| Proyecto | Unidades | Diálogo | Strings | Notas |
| --- | ---: | ---: | ---: | --- |
| DDLC | 11 272 | 10 821 | 451 | motor 6.99, captura retirada |
| DEEP_VAULT 69 | 27 756 | 25 804 | 1 952 | fuente `tl/english`, alias `english_lf` |
| GentleFall | 686 | 276 | 410 | juego Windows con Wine/SDK |
| Summertime | 38 065 | 37 164 | 901 | OPUS-MT big, copia inyectada |

## Comprobación rápida

```bash
python3 - <<'PY'
import json
from pathlib import Path

expected = {
    "linguaforge_DDLC-1_1_1-pc": 11272,
    "linguaforge_DEEP_VAULT_69-0_7_7-pc": 27756,
    "linguaforge_GentleFall-0_0-win": 686,
    "linguaforge_summertimesaga-21_0_0-wip_8194-pc": 38065,
}
base = Path.home() / "proyectos"
for name, minimum in expected.items():
    path = base / name / "units.json"
    units = json.loads(path.read_text(encoding="utf-8"))["units"]
    print(name, len(units), "OK" if len(units) >= minimum else "REGRESIÓN")
PY
```

## Reglas

- No reextraer un proyecto con trabajo sin respaldo.
- No bajar de estos conteos sin justificar el motivo.
- Tras cualquier cambio: suite, shellcheck y lint de una copia.
- Los originales siempre son de solo lectura.

# Rendimiento de traducción

La traducción local puede ajustarse con el perfil de la UI:

```text
Por defecto | Bajo | Medio | Alto | GPU
```

`Por defecto` queda preseleccionado y conserva el comportamiento histórico.

| Perfil | Hilos | Lote | Uso |
| --- | --- | --- | --- |
| Por defecto | auto | 32 | uso normal |
| Bajo | 1 | 8 | equipos lentos o segundo plano |
| Medio | mitad de núcleos | 32 | mejor equilibrio |
| Alto | núcleos − 1 | 64 | equipos potentes |
| GPU | CUDA | 64 | requiere cuBLAS/cuDNN |

## Medición

Muestra de 1 000 diálogos de Summertime con OPUS-MT big, proyecto temporal,
sin modificar el proyecto real:

| Perfil | Tiempo |
| --- | ---: |
| Por defecto | 17,5 s |
| Medio | 13,2 s |
| Alto | 15,6 s |
| GPU | 18,2 s (sin CUDA; cayó a CPU) |

La GPU no acelera en este equipo porque falta `libcublas.so.12`. En una
máquina con CUDA completo puede ser mucho más rápida.

## Checkpoints

La traducción guarda `units.json` como máximo cada ~1,5 s, no tras cada lote
de 32. La TM se actualiza solo con las unidades nuevas de cada lote y con un
commit por lote. Antes se reescribía todo el JSON y se recorrían todas las
unidades en cada lote, lo que era O(n²).

## Argos

Argos traduce unidad por unidad y no usa lotes; para velocidad conviene
OPUS-MT. El perfil no cambia el comportamiento interno de Argos.

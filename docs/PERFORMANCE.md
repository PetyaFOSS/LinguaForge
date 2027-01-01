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

Muestra de 1 000 diálogos de un juego de prueba con OPUS-MT big, proyecto
temporal, sin modificar el proyecto real:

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


## Lotes adaptativos

Con un perfil distinto de `Por defecto`, los lotes se cortan también por
cantidad de caracteres, no solo por número de unidades. Una línea muy larga
no obliga a procesar un lote entero con relleno excesivo.

## Deduplicación

Se agrupan diálogos con el mismo texto, hablante y contexto anterior. El
proveedor traduce el representante y el resultado se copia a los duplicados.
No se agrupan hablantes distintos. Las cadenas de interfaz ya compartían id
por hash.

En una prueba con duplicados reales, el proveedor recibió una sola llamada
por línea repetida. El `units.json` conserva todas las unidades.

## Multiproceso: prueba real

Se dividió la misma muestra de 1 000 diálogos en proyectos temporales y se
ejecutaron procesos en paralelo. Tiempos de pared:

| Procesos | Perfil | Tiempo |
| ---: | --- | ---: |
| 1 | Medio | 14 s |
| 2 | Medio | 16 s |
| 4 | Medio | 228 s |
| 2 | Bajo | 40 s |
| 4 | Bajo | 24 s |

En este equipo el multiproceso **no mejora** el tiempo: compite por CPU,
memoria y carga de modelos. Por eso no se activa por defecto ni se integra
todavía; queda como experimento documentado.

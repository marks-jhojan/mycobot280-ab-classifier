# Datos de la práctica

- `piezas_entrenamiento.csv`: 240 observaciones independientes, 120 de A y 120
  de B. Solo este archivo se divide en Train (180) y Test (60).
- `pruebas_nuevas.csv`: diez casos externos a ese archivo para demostrar el
  sistema una vez congelado el modelo. No se agregan al entrenamiento.

Las observaciones son sintéticas. Se generaron con una semilla fija (20261020),
dos distribuciones bidimensionales y variación en las dimensiones; no son
mediciones del laboratorio. No hay una regla de umbral que deban programar.

| Columna | Significado | Uso |
|---|---|---|
| id_pieza | Identificador de observación | Registro; excluir de X |
| ancho_mm | Dimensión horizontal, en mm | Primera característica |
| largo_mm | Dimensión vertical, en mm | Segunda característica |
| tipo / tipo_real | Tipo A o B | Respuesta conocida |

Mantener una orientación de medición fija: no ordenar las dimensiones por tamaño.
El nodo admite valores finitos de 10 a 60 mm en ambas características. La
clasificación puede equivocarse, sobre todo donde se solapan las distribuciones.
El rechazo fuera de rango es una condición programada; no es aprendizaje del modelo.

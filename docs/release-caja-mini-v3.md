# Release caja mini v3 — Chalkin Sense

Caja imprimible para la **PCB mini rev 1.0** y la **célula YZC-516C**, validada en el
modelo con la PCB y la célula reales. Fecha: 2026-11-29. Tag: `hw-caja-mini-v3`.

## Qué incluye

- **5 piezas impresas**: base, tapa, cuna, botón deslizante y brida.
- **STL ya orientados** para imprimir sin soportes (cara de impresión en Z=0, centrados).
- **STEP** de las 5 piezas montadas (`chalkin_mini_enclosure.step`) y conjunto completo con
  PCB, célula, tornillos, batería y cable (`chalkin_mini_assembly.step`).
- **Fuente paramétrica** de SolidCraft (`chalkin_mini_caja.sc`).
- **README** con dimensiones, montaje, impresión y verificación.
- **ZIP de impresión** (`chalkin_caja_mini_v3_impresion.zip`): los 5 STL, el README y los
  renders de referencia.

La electrónica (PCB mini, célula, batería) no forma parte de esta release: solo se enlaza
como referencia en el assembly.

## Impresión

- PETG o PLA, boquilla 0,4 mm, capa 0,2 mm, 3 perímetros, 15–20 % de relleno.
- **Sin soportes**. Los STL ya van orientados:
  - Base: fondo en la cama (logo vertical en la pared frontal).
  - Tapa: exterior en la cama; pestaña y postes hacia arriba (9,2 mm).
  - Cuna: placa en la cama; pestañas arriba.
  - Botón: palanca en la cama; vástago y púas hacia arriba (9,2 mm).
  - Brida: plana en la cama (0,65 mm).
- Brim recomendado en la base y en la cuna.
- La ventana de LEDs son 3 ranuras de 1,2 mm con barras de 1,0 mm; no hace falta limarlas.
  El rebaje interior de 1 mm hace que la ventana tenga 1,2 mm de espesor.

## Tornillería y materiales

| Unión | Tornillo | Cant. |
|---|---|---|
| Tapa + PCB + base | **M2.5 × 16** avellanado 90°, autotaladrante | 3 |
| Base + cuna | **M3 × 8** cabeza botón, autotaladrante | 3 |
| Cáncamos | M12 × 1,75 (los de la célula) | 2 |

- Batería de referencia: **30 × 20 × 6 mm** (máx. 30 × 20 × 6).
- Fijador de roscas para los cáncamos.
- **Roscas modeladas en la base**: M2.5 en los tres apoyos de la PCB (5,5 mm) y M3 en los
  tres bosses de la cuna (6 mm). Para que salgan limpias, capa de **0,12–0,16 mm**; con
  0,2 mm las M2.5 salen justas y el tornillo autotaladrante las repasa.

## Montaje

1. **Cuna al cáncamo trasero**: su pestaña de 3 mm queda prensada entre la brida y la célula.
   Aprieta a tope con fijador. El cáncamo delantero **no toca la cuna**: apriétalo también a
   tope contra la célula (si la rosca hace tope antes, pon un separador metálico de ~3,4 mm).
2. Cuna + base: 3 × M3×8 desde abajo.
3. Batería sobre el suelo; cables hacia la derecha, entre las guías.
4. PCB sobre los 3 apoyos; J2 (batería) y X1 (célula). El cable de célula entra por la
   ventana del frente-izquierda.
5. Botón en la ranura de la tapa desde arriba; **brida alrededor del vástago por debajo**,
   apoyada en la horquilla. Comprueba que desliza y que no sale.
6. Tapa: 3 × M2.5×16.

## Notas de precisión

- La cuna se sujeta de **un solo cáncamo**: el tirón va célula → cáncamo → anclaje, sin pasar
  por el plástico, y no hay puente térmico entre cáncamos.
- **Cuelga del cáncamo que lleva la cuna**; del otro se tira. Así el peso de la caja no pasa
  por la célula. El apoyo delantero es un tope lateral, no soporta el peso en vertical.
- Calibra con la brida montada; revisa el par de los cáncamos al día siguiente (el plástico
  asienta una vez). El margen del apriete es 10–100 veces el par que ejerce la caja.

## Archivos

- `hardware/mechanical/caja_mini_v3/chalkin_mini_base.stl`
- `hardware/mechanical/caja_mini_v3/chalkin_mini_lid.stl`
- `hardware/mechanical/caja_mini_v3/chalkin_mini_cradle.stl`
- `hardware/mechanical/caja_mini_v3/chalkin_mini_slider.stl`
- `hardware/mechanical/caja_mini_v3/chalkin_mini_clip.stl`
- `hardware/mechanical/caja_mini_v3/chalkin_mini_enclosure.step`
- `hardware/mechanical/caja_mini_v3/chalkin_mini_assembly.step`
- `hardware/mechanical/caja_mini_v3/chalkin_mini_caja.sc`
- `hardware/mechanical/caja_mini_v3/chalkin_caja_mini_v3_impresion.zip`
- `hardware/mechanical/caja_mini_v3/README.md`

## Verificación

- Los 5 STL son manifold y se imprimen sin soportes.
- Sin solapes en el conjunto: PCB real, célula real, tornillos y cable comprobados.
- La célula apoya en la cuna; la pestaña trasera va prensada y la delantera queda libre.
- Botón: la horquilla abraza el pitorro del MSK12C02 con 0,25 mm por lado; la brida retiene
  el botón con 0,1 mm de juego.
- La horquilla del botón es un **bloque en U** (4,6 × 1,6 × 4,7 mm, ranura pasante de 1,8 mm,
  paredes de 1,4 mm y R0,4 en las esquinas interiores): no son dos patitas sueltas, así que
  aguanta mucho mejor el montaje y el uso.

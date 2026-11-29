# Caja Chalkin Sense Mini — v3 (2026-11-28)

Conjunto imprimible de 5 piezas para la **PCB mini rev1.0** y la **célula YZC-516C**.
Esta versión corrige la disposición de la iteración anterior:

- **PCB girada 180° y desplazada al fondo** de la caja, con **X1 a la izquierda, al lado de
  la salida del cable de la célula**.
- **Interruptor accionado por un botón deslizante en la tapa**: una pieza que abraza el
  pitorro del MSK12C02 desde arriba y se desliza 1,6 mm; un clip impreso por debajo de la
  tapa la retiene para que no pueda salir. Ya no hay ventana de dedo en la pared trasera.
- **Salida del cable de célula al frente-izquierda**, justo debajo de X1: recorrido corto
  (~30 mm) en vez de cruzar toda la caja.
- **Más altura de batería**: 6,5 mm libres (antes 5,5), en una zona abierta de 32 × 23 mm.
  Se quitó el reborde extruido que sobraba.
- **Paso dedicado para el cable de batería**: dos guías en el suelo hasta J2.
- La PCB ya **no queda atrapada**: los postes que la sujetan van en la tapa y salen con
  ella, así que se puede levantar para cambiar la batería.
- La **célula real** (cuerpo + cáncamos del STEP) está en el assembly y en el `.sc`, con los
  cáncamos desplazados 1,3 mm hacia fuera para que entren las pestañas. Sirve para comprobar
  el paso del cable.
- La pestaña de la tapa lleva una **escotadura en el frente-izquierda** para que el cable de
  célula pase por delante de la PCB.
- **Ventana de LEDs en la tapa**: sobre los LEDs hay **tres ranuras de 1,2 mm** (barras de
  1,0 mm) que dejan ver los indicadores desde arriba. La tapa lleva por dentro un rebaje de
  1 mm (invisible) para que la ventana tenga solo 1,2 mm de espesor y brille más en ángulo.
- **Nombre CHALKIN / SENSE** en la pared frontal, en relieve de 0,6 mm, con letras de 4,5 mm.
  Al lado va **grabado el logo de la PCB** (el disco con la “C” de tiza): disco de Ø7,5 mm
  rebajado 0,5 mm y la “C” a ras. La base se imprime con el fondo en la cama, así que esa
  pared sale vertical y el texto y el grabado se imprimen limpios.

Sustituye a la v2, que se descartó.

## Archivos

| Archivo | Qué es |
|---|---|
| `chalkin_mini_base.stl` | Base/carcasa con el nombre y el logo grabado. **Ya orientada** (fondo en la cama). |
| `chalkin_mini_lid.stl` | Tapa. **Ya orientada** (exterior en la cama, pestaña y postes arriba). |
| `chalkin_mini_cradle.stl` | Cuna de la célula. **Ya orientada** (placa en la cama, pestañas arriba). |
| `chalkin_mini_slider.stl` | Botón deslizante del interruptor. **Ya orientada** (palanca en la cama, horquilla arriba). |
| `chalkin_mini_clip.stl` | Clip de retención del botón, va debajo de la tapa. **Ya orientada** (plana). |
| `chalkin_mini_enclosure.step` | Las 5 piezas impresas montadas. |
| `chalkin_mini_assembly.step` | Conjunto completo: 5 piezas + **PCB real** + **célula real** + 6 tornillos + batería y cable de referencia. |
| `chalkin_mini_caja.sc` | Fuente paramétrica en SolidCraft. Incluye PCB, célula, tornillos, batería, cable, materiales y el historial del despiece. |
| `exploded.png` | Render del despiece con materiales. |
| `preview_*.png` | Vistas de los STL ya orientados para imprimir. |

Los STL llevan la cara de impresión en Z=0 y están centrados en XY. La célula, los tornillos,
la batería y el cable son **referencia**: no salen en los STL ni en `chalkin_mini_enclosure.step`.
La célula sale de `../loadcell_YZC516C.step`.

## Disposición

Mirando la caja desde arriba, con la célula debajo:

```
              fondo (+Y)
        ┌──────────────────┐
        │   [botón ⟷]      │  botón deslizante en la tapa
        │            [J2]  │  conector batería, fondo-derecha
        │ [X1]             │  conector célula, frente-izquierda
        │  cable ↖         │  el cable entra por la ventana del suelo
        │        [PCB]     │
        └──────────────────┘
              frente (−Y)
```

- **USB-C**: pared **derecha**.
- **Interruptor**: **botón deslizante en la tapa** (fondo-derecha), sobre el MSK12C02; el
  clip de retención va por debajo de la tapa. La pared trasera ya no lleva ventana.
- **X1 (célula)**: frente-izquierda, pegado a la salida del cable de la célula.
- **J2 (batería)**: fondo-derecha, cerca de la zona de batería.
- **Cable de célula**: ventana de 12 × 10,3 mm en el suelo, **frente-izquierda**.
- **Célula**: cuerpo real + cáncamos; el cable sale por el pasacables **izquierdo**.
- **Logo**: pared **frontal**: el nombre “CHALKIN” sobre “SENSE” en relieve de 0,6 mm y, a su
  izquierda, el logo de la PCB grabado (disco Ø7,5 mm rebajado 0,5 mm).
- **Batería**: zona abierta en el centro, sin reborde.

## Dimensiones

- **Base**: 68 × 58 × 17 mm (Z=3 a Z=20). Pared 2,2 mm, suelo 2,0 mm.
- **Tapa**: 68 × 58 × 2,2 mm; pestaña de 3,8 mm y **3 postes de PCB** de 6,95 mm.
  Total sobre la célula: **22,2 mm** (41,25 mm con la célula).
- **PCB**: 59,5 × 34 × 1,6 mm, a Z=11,5–13,0, **girada 180°** y centrada en Y=+3.
- **Batería**: zona abierta de 32 × 23 mm, **6,5 mm** de altura libre; referencia 30 × 20 × 6 mm.
- **Cuna**: placa 68 × 58 × 3 mm. Se sujeta de **un solo cáncamo** (el trasero, +Y): su
  pestaña de 3 mm va prensada entre la brida y la célula. El extremo delantero **no lleva
  pestaña**: el brazo apoya en la cara superior de la célula y el cáncamo delantero no toca
  la cuna (≥ 3,9 mm). Así se puede **apretar el cáncamo delantero a tope** contra la célula
  (o contra un separador metálico si la rosca hace tope), sin dejar nada flojo. Sin nervio de
  centrado (`Cell rib`). El plástico no puentea la célula ni se lleva parte del tirón.
- **Célula**: 50,8 × 76,2 × 19,05 mm; cuerpo real del STEP; los dos cáncamos están
  desplazados 1,3 mm hacia fuera para que las pestañas de 3 mm entren entre célula y arandela.
- **Logo**: nombre en dos líneas de 4,5 mm de altura, centradas en la cara plana frontal
  (52 mm entre los radios R8), en relieve de 0,6 mm. A su izquierda, el **logo de la PCB**:
  disco de Ø7,5 mm grabado 0,5 mm de profundidad y la “C” de tiza a ras de la pared. La
  geometría de la “C” sale del polígono del footprint `LOGO_user` de la PCB mini.
- **Botón**: 11 × 6 × 1,8 mm, con canto redondeado de 0,6 mm; sobresale 1,0 mm de la tapa y
  se desliza 1,6 mm (recorrido del MSK12C02) en un rebaje de 13 × 6,4 × 0,8 mm.
  La horquilla es un **bloque en U** (4,6 × 1,6 × 4,7 mm, ranura de 1,8 mm, paredes de 1,4 mm,
  esquinas interiores con R0,4) que baja hasta 13,97 mm y abraza el pitorro (1,3 mm) con
  0,25 mm por cada lado. Es mucho más robusta que dos patitas sueltas.
- **Clip**: 8 × 6,5 × 0,65 mm, una brida plana con una ranura en U de 3,2 mm. Se coloca
  alrededor del vástago y queda **entre la cara interior de la tapa y el puente de la
  horquilla**; como es más grande que la ranura de la tapa, el botón no puede salir hacia
  arriba. Se pone y se quita sin herramientas.
- **Ventana de LEDs**: 3 ranuras de 1,2 × 6 mm sobre los dos LEDs derechos (X = 7,25…13,25;
  Y = −13,8…−8,2) y 3 de 1,2 × 3 mm sobre el trasero (X = 0,25…3,25; Y = 14,66…20,26), con
  barras de 1,0 mm. Rebaje interior de 1 mm: la ventana queda con 1,2 mm de espesor.

## Cable de la célula

1. Sale del **lado izquierdo de la célula**, por el pasacables a media altura.
2. Baja por el hueco entre la célula y la pared izquierda, bajo el ala de la cuna.
3. Sube por la **ventana de 12 × 10,3 mm del suelo en el frente-izquierda** (X = −31,8…−19,8;
   Y = −23,5…−13,2; repetida en base y cuna). El borde izquierdo de la ventana queda a ras
   de la cara **interior** de la pared, así que **no corta el borde exterior** de la caja:
   es un agujero limpio en el suelo, con los 2,2 mm del pie de la pared intactos. El borde
   inferior de la base lleva un chaflán de 1 mm. La ventana es ancha para que pase el
   conector XH 4P girándolo.
4. Dentro, el cable va **por delante de la PCB**, en el canal delantero, y se enchufa a
   **X1 desde delante**. La pestaña de la tapa tiene una **escotadura en el frente-izquierda**
   (X = −28…−8) para dejarlo pasar. No pasa por debajo de la PCB.

Comprobado con la célula real: el cuerpo apoya en la cuna, la pestaña trasera va prensada y
el cáncamo delantero no toca la cuna; el cable pasa con **0,65 mm a la base** y **1,15 mm a
la tapa**, sin solapes con la PCB.

El cable de batería sale por el **lado derecho** de la zona de batería (ya sin reborde),
pasa entre las dos **guías** del suelo y sube a **J2** en el fondo-derecha.

## Interruptor

El MSK12C02 es un deslizante lateral: el pitorro sale hacia la pared trasera y se mueve
**1,6 mm en horizontal**. En vez de meter el dedo por una ventana, la tapa lleva un **botón
deslizante** encima del interruptor:

- El botón es una palanca de **11 × 6 mm** que sobresale 1,0 mm de la tapa. Por debajo lleva
  un **vástago simple** de 3,0 × 1,6 mm y una **horquilla en U** (un bloque de 4,6 × 1,6 ×
  4,7 mm con una ranura pasante de 1,8 mm y paredes de 1,4 mm) que baja hasta 13,97 mm y
  abraza el pitorro por sus dos lados (1,3 mm de ancho, 0,25 mm de holgura por lado). Las
  esquinas interiores de la ranura llevan R0,4. Al deslizar el botón, las paredes empujan el
  pitorro en los dos sentidos. Es mucho más robusta que dos patitas sueltas.
- El vástago pasa por una ranura de 6,4 × 2,6 mm.
- La retención es una **brida plana** de 8 × 6,5 × 0,65 mm con una ranura en U de 3,2 mm.
  Se mete alrededor del vástago, por debajo de la tapa, y queda apoyada en el **puente de la
  horquilla** (4,6 × 2,2 mm). La tapa la empuja hacia abajo y el puente hacia arriba: como la
  brida es más grande que la ranura de la tapa, el botón no puede salir. Le quedan 0,1 mm de
  juego vertical.
- La tapa queda **limpia por fuera**: solo se ve el botón; la brida va oculta dentro y se
  pone o se quita sin herramientas.

## Batería

- La batería va **sobre el suelo** de la base, en una zona abierta de **32 × 23 mm** con
  **6,5 mm** hasta la PCB. No hay reborde: se quitó el rectángulo extruido que sobraba.
- La PCB, encima, la retiene; conviene poner una **espuma fina** entre batería y PCB para
  que no se mueva. Las dos guías del suelo canalizan los cables hacia J2.
- Referencia: **30 × 20 × 6 mm** (LiPo 1S, conector JST-PH). Una 402030 de 4 mm queda
  holgada; una 502030 de 5 mm también.
- **Máximo 30 × 20 × 6 mm**. Una 503040/603040 de 40 mm de largo no cabe.
- Para cambiarla: quita la tapa (3 tornillos). Los postes salen con la tapa; la PCB queda
  libre, se desenchufa J2 y se levanta.

## Tornillería

| Unión | Tornillo | Cant. |
|---|---|---|
| Tapa + PCB + base | **M2.5 × 16** avellanado 90°, autotaladrante | 3 |
| Base + cuna | **M3 × 8** cabeza botón, autotaladrante | 3 |
| Cáncamos | M12 × 1,75 existentes | 2 |

Los 6 tornillos y la célula están modelados en el `.sc` y en el assembly para el despiece;
no se imprimen. En el assembly los cáncamos van 1,3 mm hacia fuera para que entren las
pestañas.

**Las roscas están modeladas en el plástico** (perfil métrico ISO, rosca interior):

- **M2.5** en los tres apoyos de la PCB de la base, 5,5 mm de profundidad.
- **M3** en los tres bosses de la cuna de la base, 6 mm de profundidad.

Los tornillos del assembly son cilindros de referencia (sin rosca), así que la comprobación
de interferencias muestra un solape pequeño en los flancos de la rosca: es normal, una rosca
real tiene juego (6H/6g). Los taladros de paso (tapa 3 mm, cuna 3,4 mm) son mayores que el
nominal para que el tornillo entre sin roscar en ellos.

> Para que las roscas salgan limpias, imprime con **capa de 0,12–0,16 mm**. Con 0,2 mm las
> M2.5 salen justas; el tornillo autotaladrante repasa la rosca al entrar.

## Montaje

1. Cuna a la célula por el **cáncamo trasero**: su pestaña de 3 mm queda prensada entre la
   brida y la célula. **Aprieta a tope** ese cáncamo (con fijador de roscas). El delantero no
   toca la cuna: apriétalo también a tope contra la célula (si la rosca hace tope antes, pon
   un separador metálico de ~3,4 mm). El brazo delantero de la cuna apoya en la cara superior
   de la célula.
2. Cuna + base: 3 × M3×8 desde abajo.
3. Batería sobre el suelo de la base; cables hacia la derecha, entre las guías.
4. PCB sobre los 3 apoyos; enchufa J2 (batería) y X1 (célula). El cable de célula entra
   por la ventana del frente-izquierda.
5. Botón: mételo en la ranura de la tapa desde arriba y **mete la brida alrededor del
   vástago** por debajo de la tapa, apoyada en la horquilla. Comprueba que desliza y que no
   sale.
6. Tapa: 3 × M2.5×16. Los postes de la tapa apoyan en la PCB; al desatornillar salen con
   la tapa. La horquilla del botón abraza el pitorro al bajar la tapa.

**Orientación de uso**: cuelga del **cáncamo que lleva la cuna** (el trasero); del otro se
tira. Así el peso de la caja va brida → cáncamo → anclaje y **no pasa por la célula**. El
apoyo delantero es un tope lateral, no soporta el peso en vertical. Aprieta los dos cáncamos
a tope y con fijador de roscas; revisa el par al día siguiente (el plástico asienta una vez).
El par que aguanta la cuna es 10–100 veces mayor que el que ejerce la caja, así que no se
pandea ni gira.

**BOOT/EN**: sin agujeros en la tapa (a petición). Se quita la tapa y quedan accesibles.

## Despiece

![Despiece](exploded.png)

De arriba a abajo: 3 × **M2.5×16**, **botón** deslizante, **tapa**, **clip** de retención,
**PCB**, **batería** de referencia, **base** (con el nombre y el logo), **cuna**, **célula**
con sus dos cáncamos y, debajo, 3 × **M3×8**. La célula va separada de la cuna para que se
vea, y el clip se muestra sacado por delante para que no quede oculto bajo la tapa. El cable
de célula se omite en el render para no tapar la PCB. El despiece está hecho moviendo los
cuerpos en el historial del `.sc`; el render está guardado en `exploded.png`.

## Renders

![Cerrado](render_cerrado.png)

Cerrada, con la célula montada: botón, ventana de LEDs y nombre en la pared frontal.

![Sin tapa](render_sin_tapa.png)

Sin tapa: la PCB montada en la base.

![Sin tapa ni PCB](render_sin_tapa_sin_pcb.png)

Sin tapa ni PCB: zona de batería, postes de la PCB y guías del cable.

![Detalle del nombre](detalle_nombre.png)

Detalle del nombre “C CHALKIN / SENSE” y del logo grabado en la pared frontal.

![Detalle de la ventana](detalle_ventana.png)

Detalle de la ventana de LEDs: tres ranuras de 1,2 mm con barras de 1,0 mm.

## Vídeo

Promo de 30 s renderizada con los STL de montaje: [`docs/promo`](../../../docs/promo/)
(Three.js + ffmpeg, con el guion, los assets y un `render.sh` para regenerarla).
El resultado está en el release
[`hw-caja-mini-v3`](https://github.com/mariorht/chalkin_sense/releases/tag/hw-caja-mini-v3).

## Materiales del render

- Base: gris oscuro (con el logo del mismo material); tapa: gris claro; cuna: naranja;
  **botón: naranja**; clip: gris oscuro; célula: azul; cáncamos y tornillos: acero; batería:
  azul; cable: negro. La PCB conserva el verde del STEP.
- Son materiales de apariencia del `.sc` y del render; no afectan a los STL ni al STEP de
  las piezas impresas.

## Impresión

- PETG o PLA, boquilla 0,4 mm, capa 0,2 mm, 3 perímetros, 15–20 % de relleno.
- **Sin soportes**. STL ya orientados:
  - Base: fondo en la cama.
  - Tapa: exterior en la cama; pestaña y postes hacia arriba (9,2 mm).
  - Cuna: placa en la cama; pestañas arriba.
  - Botón: palanca en la cama; vástago y horquilla hacia arriba (9,2 mm).
  - Clip: plano en la cama (0,65 mm).
- Brim recomendado en la cuna y en la base.
- La ventana del USB deja un puente de 9,4 mm. Si sale con flecos, lima suave.
- La tapa lleva una **escotadura en la pestaña del frente-izquierda** para el cable; no
  necesita soportes.
- El **nombre CHALKIN / SENSE** va en la pared frontal, en relieve de 0,6 mm. Como la base se
  imprime con el fondo en la cama, esa pared queda vertical y las letras no necesitan
  soportes; el texto se extruye 0,8 mm desde 0,2 mm dentro de la pared para que funda bien.
- El **logo** va grabado en la misma pared: un disco de Ø7,5 mm rebajado 0,5 mm deja la “C”
  a ras. La pared mide 2,2 mm, así que quedan 1,7 mm de material. Tampoco necesita soportes.
- La **ventana de LEDs** son tres ranuras pasantes de 1,2 mm con barras de 1,0 mm; la tapa se
  imprime con el exterior en la cama, así que las ranuras salen en las primeras capas sin
  soportes. El rebaje interior de 1 mm (cara de arriba al imprimir) tampoco necesita soportes.
- No hay reborde de bandeja de batería: el suelo queda plano y solo tiene las dos guías
  del cable y los apoyos de la PCB.

## Verificación

- Interferencias contra el STEP real de la PCB: **sin solapes**. Mínimos: 0,3 mm del
  ESP32 al poste H3, 0,8 mm del USB a la pestaña, 1,1 mm de X1 a la tapa, 1,3 mm de J2 a
  la tapa.
- Botón/interruptor: la horquilla abraza el pitorro con 0,25 mm por lado y 0,1 mm de juego
  vertical; sin solapes con la carcasa del MSK12C02, con la tapa ni con la PCB.
- Ventana de LEDs: 3 ranuras pasantes de 1,2 mm con barras de 1,0 mm sobre cada grupo
  (2+1), sin solapes con nada; rebaje interior de 1 mm para dejar 1,2 mm de espesor.
- Clip/tapa: la brida queda entre la cara interior de la tapa y el puente de la horquilla,
  con 0,05 mm por arriba y por abajo (0,1 mm de juego del botón). Es más grande que la ranura
  (8 × 6,5 frente a 6,4 × 2,6), así que retiene el botón.
- PCB apoyada en las 3 torretas inferiores y sujeta por los 3 postes de la tapa
  (0,04 mm de holgura sobre la cara superior).
- Batería 30 × 20 × 6: 0,5 mm bajo la PCB, en la zona abierta de 32 × 23; sin reborde.
- La cuna ya no lleva el `Cell rib` (nervio de centrado): se quitó. Se sujeta **solo del
  cáncamo trasero** (pestaña prensada). El extremo delantero no lleva pestaña: el cáncamo
  delantero queda libre (≥ 3,9 mm hasta la cuna) y el brazo apoya en la cara superior de la
  célula.
- Célula/cuna: pestaña trasera en contacto (prensada) y brazo delantero apoyado en la cara
  superior; el cáncamo delantero no toca la cuna. Sin solapes. El cable de célula pasa con
  0,65 mm a la base y 1,15 mm a la tapa, y sin solapes con la PCB.
- Logo: nombre en relieve de 0,6 mm (4,5 mm de alto) y disco de Ø7,5 mm grabado 0,5 mm con
  la “C” a ras; la base sigue siendo un solo cuerpo cerrado, manifold, y el STL se puede
  imprimir con el fondo en la cama.
- Cada pieza impresa es un sólido cerrado; el STL de la base se comprobó y se corrigieron
  tres cosas: una unión no-manifold de las guías de cable, la ventana del cable (que antes
  llegaba al borde exterior y dejaba una muesca rara) y el reborde extruido de la bandeja,
  que se quitó por innecesario. La ventana es ahora un agujero interior limpio y el borde
  inferior tiene chaflán de 1 mm.

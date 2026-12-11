# Caja del CSMS Hub

Caja imprimible para la perfboard de 7×9 cm, con el mismo estilo y la misma tornillería que la caja de la Fenocam: M3 DIN912 roscando directo en el plástico, sin tuercas ni insertos.

![Caja](vista_caja.png)

| Pieza | Archivo | Notas |
|---|---|---|
| Base | `3mf/base.3mf`, `stl/base.stl` | Con la pared frontal grabada (wordmark) y el fondo grabado (glider y «CSMS HUB v1») |
| Tapa | `3mf/tapa.3mf`, `stl/tapa.stl` | Ya viene boca abajo para imprimir sin soportes |
| Contraplaca OLED | `3mf/contraplaca.3mf`, `stl/contraplaca.stl` | Los 4 M3×8 de la OLED entran desde fuera y roscan aquí |

Los 3MF traen los grabados como pieza aparte (`Textos_logos`), para imprimirlos en otro color. Imprime en PETG: el 7805 calienta.

## Características

- **Medidas:** 106 × 96 × 45 mm, más las orejas de los tornillos de la tapa (M3×10).
- **Placa:** apoya en 6 soportes y la sujetan 4 pilares de la tapa. No usa los agujeros de la perfboard.
- **Pared trasera:** jack DC de 11 mm, USB-C y panal de ventilación junto al disipador. Lado izquierdo: 23 mm libres para el jack y sus cables, con panal de entrada de aire.
- **Tapa:**
  - ventana de la OLED, con contraplaca;
  - **hueco con faldón sobre los 16 conectores**, numerado (1, 4, 8, 12, 16), y 4 ranuras para amarrar los cables;
  - ventilación sobre los reguladores y el ícono de Phytolearning.

## Regenerar

1. `python3 gen_placa.py`: crea `placa.scad` con los volúmenes de la placa poblada, desde `../kicad/hub_7x9/layout.json`.
2. En `caja_hub.scad`:
   - elige `parte = "base"`, `"tapa"` o `"contraplaca"` y exporta el STL;
   - las partes `"choque_*"` deben salir **vacías**: comprueban que la caja no toque la placa, la OLED ni el jack.
3. `python3 hacer_3mf.py`: empaqueta los 3MF con los grabados como pieza aparte (ver su encabezado).

**Antes de imprimirla toda**, imprime la contraplaca para probar cómo rosca el M3 (`m3_piloto`) y cómo calza la OLED. Mide también el disipador ya montado: la caja reserva 29 mm sobre la placa.

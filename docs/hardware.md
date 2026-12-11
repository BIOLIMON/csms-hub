# Hardware

Perfboard de 7×9 cm (24×30 agujeros, paso 2,54 mm), con los módulos montados en headers hembra. Las coordenadas se dan como (columna, fila) vistas desde arriba, desde la esquina superior izquierda. La fila 1 es el borde del jack y el USB.

![Vista superior](../kicad/hub_7x9/render_top.png)

## Lista de materiales

Todo sale de MechatronicStore.

| Ref. | Pieza | Cant. | Código | Notas |
|---|---|---|---|---|
| U2 | ESP32-C3 Super Mini | 1 | GS3-10 | En header hembra. Antena débil: ver [WiFi](#wifi-y-antena) |
| U4 | Módulo ADS1115 (morado) | 1 | GC1-6V2 | Dirección 0x48 (ADDR a GND) |
| U5 | Módulo CD74HC4067 | 1 | GO1-6 | EN fijo a GND |
| — | OLED 128×64 I²C 0,96" SSD1315 | 1 | D-111 | En la tapa, con cable a J2 |
| U1 | LM7805 + disipador TO-220 15×10×25 | 1 + 1 | GB1-1, GE1-8 | Solo él lleva disipador |
| U3 | LM317T | 1 | GA2-2 | 3,33 V con R1 = 120 Ω y R2 = 200 Ω |
| D1 | 1N4007 | 1 | GF3-10 | Protección de polaridad a la entrada |
| D2 | 1N4007 | 1 | GF3-10 | Separa el 5 V del 7805 del USB del ESP32. **Banda hacia la fila 3** |
| R1 | 120 Ω | 1 | GF3-13 | Parada |
| R2 | 200 Ω | 1 | (resistencias ¼ W) | Parada |
| R3 | **10 Ω** | 1 | (resistencias ¼ W) | Filtro del 5 V de los sensores. Ver el error de [R3](#problemas-encontrados) |
| R10–R25 | 1 kΩ | 16 | (resistencias ¼ W) | En serie, una por canal. En 5 bandas: café-negro-negro-café-café |
| C1 | 47 µF 50 V (o 10 µF 25 V) | 1 | — | Entrada del 7805 |
| C2, C5, C6, C10–C25 | 100 nF cerámico | 19 | GF17V24 | C10–C25 van bajo el 4067, uno por canal |
| C3 | 10 µF 25 V | 1 | GF2-7 | En ADJ del LM317. + a ADJ (12,8) |
| C4 | 470 µF 50 V | 1 | GF6-4 | Filtro del 5 V de los sensores. Diámetro máx. 12,5 mm |
| J1 | Bornera 2 pines 5,08 mm | 1 | GC2-1 (KF301-2) | Entrada de 9 V, cableada al jack de la caja |
| — | Jack DC metálico 2,1×5,5 mm | 1 | GC3-8 | Montaje de 11 mm, en la pared trasera de la caja |
| — | Fuente 9 V 1 A | 1 | X1-2 | Centro positivo |
| J2 | Header macho 1×4 | 1 | — | OLED: SDA, SCL, GND, 3V3 |
| J10–J25 | Par JST XH 3 pines (cola soldada a la placa) | 16 | C-208 | Señal en col. 22, 5 V en 23, GND en 24 |
| — | Cable apantallado 5 hilos 24 AWG | — | G-334 | Malla a GND solo en el hub |
| — | Sensores capacitivos v1.2 | 16 | GL3-9 | Conector PH2.0. Revisar TLC555 y regulador 662K |
| — | Perfboard 90×70 mm, headers hembra | 1 + ~50 pines | C-323 | |

## Alimentación

```
9 V ─▶ J1 ─▶ D1 1N4007 ─▶ VIN (C1) ─┬─▶ U1 7805 (C2) ─▶ 5V_D ─┬─▶ D2 ─▶ pin 5V del ESP32 (≈4,2 V)
                                     │                          └─▶ R3 10 Ω ─▶ 5V_A (C4 470 µF, C6) ─▶ 16 sensores
                                     └─▶ U3 LM317 (R1 120, R2 200, C3 10 µF en ADJ) ─▶ 3V3_A (C5) ─▶ ADS1115, CD74HC4067

GND_P (potencia) y GND_A (analógica) se unen en un solo punto: el cable (3,14)→(9,8).
```

- **Rama digital:** el ESP32 genera su propio 3,3 V, que solo alimenta la OLED. Los picos del WiFi (~350 mA) quedan en esta rama.
- **Rama de los sensores:** cada sensor trae su regulador. El filtro de 10 Ω + 470 µF corta en ~34 Hz y aísla los picos del WiFi. Con 16 sensores (~80 mA) caen ~0,8 V en R3, y los sensores quedan en ~4,2 V.
- **Rama analógica de precisión:** el LM317 alimenta solo al ADS y al mux, con 10 µF en ADJ para rechazar el ripple. Consume ~10 mA de su propio divisor, que es la carga mínima que necesita.
- **D2:** el USB y el 9 V pueden ir conectados a la vez. El ESP32 recibe ~4,2 V por D2 y ~5 V por USB, y ninguna fuente empuja corriente hacia la otra. Con solo USB, el lado analógico queda sin energía. Es lo esperado: el firmware deja S0–S3 en bajo hasta que el ADS responde.

## Cadena analógica

```
sensor ─▶ J (col. 22) ─▶ 1 kΩ ─▶ nodo CHMx ─┬─ 100 nF a GND_A ─▶ Cx del 4067 ─▶ SIG ─▶ A0 del ADS1115
                                             (filtro RC, corte ~1,6 kHz, antes del mux)
```

- Los filtros van **antes** del mux. Así el mux siempre conmuta entre nodos ya filtrados y estables.
- El ADS1115 usa una escala de ±4,096 V (125 µV por cuenta). El límite real es su VDD de 3,33 V.
- **La salida del sensor tiene alta impedancia** (cientos de kΩ). Por eso el firmware espera 80 ms tras cambiar de canal y no toca el bus I²C mientras el ADS convierte. Ver la [bitácora](bitacora.md).

## Layout

El layout se genera por script ([`kicad/gen_hub_7x9.py`](../kicad/gen_hub_7x9.py)), que corre con el Python de KiCad. El script define módulos, piezas, zonas prohibidas, cables y pistas de estaño, y verifica:

- piezas altas bajo los módulos (máx. 9,5 mm bajo un módulo en header hembra);
- choques entre cuerpos de piezas y con las tiras de los headers;
- el disipador y los cables que aterrizan bajo un módulo;
- que todo quede dentro de la placa.

Después, el DRC de KiCad revisa cortos. Las conexiones de los cables aislados aparecen como «sin conectar», porque KiCad no las cuenta como cobre. Es lo esperado.

```sh
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 kicad/gen_hub_7x9.py
```

| Archivo | Para qué |
|---|---|
| [`hub_7x9.kicad_pcb`](../kicad/hub_7x9/hub_7x9.kicad_pcb) | Abrir en KiCad (3D, mover a mano). Estaño = B.Cu, cables = User.1 |
| [`vista_inferior_soldar.svg`](../kicad/hub_7x9/vista_inferior_soldar.svg) | Cara de soldadura espejada, para seguir las pistas al soldar |
| [`vista_superior.svg`](../kicad/hub_7x9/vista_superior.svg) | Cara de componentes con cables |
| [`detalle_D2.png`](../kicad/hub_7x9/detalle_D2.png) | La modificación de D2 bajo el ESP32 |
| [`layout.json`](../kicad/hub_7x9/layout.json) | Datos del layout (los usa la caja para revisar choques) |

### Puntos delicados al soldar

- **D2:** va acostado bajo el ESP32, en (21,3)–(21,6), con la banda en (21,3). Suéldalo antes que los headers del ESP32. Lleva estaño (21,3)–(23,3) al pin 5V y (21,6)–(21,11), y el cable de 5 V llega a (21,11).
- **4067:** la fila corta (GND…SIG) queda frente a C4–C11, en la columna 11, filas 18–25. Lo comprobé sobre la foto del módulo.
- **C3 y C4** son electrolíticos: el + va a ADJ (12,8) y a 5V_A (8,12).
- Hay agujeros vecinos con redes distintas. Revisa con continuidad las columnas 3–6 bajo el ADS, la columna 10 (llegada de S0–S3) y las tres columnas de los conectores.
- Orden recomendado: estaño y piezas bajas, luego D2 y los cerámicos bajo el 4067, después los headers hembra, reguladores y electrolíticos, y al final los cables.

## Pruebas antes de energizar

1. **Sin nada conectado, mide resistencia:** VIN–GND (2,9)/(2,11), 5V_D–GND (8,3) y 3V3_A–GND (13,3). Ninguna debe pitar como corto.
2. **D2 en modo diodo:** con la punta roja en (21,6) y la negra en (21,3) debe marcar 0,5–0,7 V, y al revés nada.
3. **Solo con 9 V**, mide contra GND:

| Punto | Debe dar |
|---|---|
| (8,3) | ~5 V |
| (8,12) 5V_A | ~4,2–4,9 V |
| (13,3) 3V3_A | ~3,3 V |
| Pin 5V del ESP32 | ~4,2–4,4 V |

4. **Con un sensor conectado:** VCC–GND en el sensor debe dar ~4,9 V. Si da ~1,5 V, revisa R3.

## Problemas encontrados

| Síntoma | Causa | Solución |
|---|---|---|
| Todos los sensores daban ~0,43 V fijos y no reaccionaban al agua | **R3 era de 10 kΩ** (café-negro-negro-rojo-café) en vez de 10 Ω. El sensor recibía 1,46 V | Cambiar R3 por 10 Ω |
| El bus I²C fallaba y S1 no se podía leer | La OLED estaba conectada en el orden de J2. La OLED trae GND, VCC, SCL, SDA | Cruzar los cables por nombre |
| Con solo USB, las lecturas flotaban | Es lo esperado: D2 deja el lado analógico sin energía | Conectar el 9 V |
| Un conector vacío marca 0,3–1 V | La entrada flota sobre su condensador de 100 nF | Por ahora, declarar los canales con `csms.py canales`. Pendiente la detección automática |

## WiFi y antena

El Super Mini tiene una antena chip desadaptada. En el laboratorio, la red WiFi llega a −85 dBm:

- con la potencia a 8,5 dBm (el ajuste típico para esta placa) o a 19,5 dBm, el saludo con el punto de acceso no se completaba;
- **con 13 dBm conectó**.

La potencia se cambia con `potencia <dBm>` por USB y queda guardada. El firmware rehace la conexión si pasa 1 minuto sin red.

Las redes WPA2-Empresa (p. ej., eduroam) no están soportadas.

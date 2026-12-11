# CSMS Hub

[![Hardware: CERN-OHL-S-2.0](https://img.shields.io/badge/hardware-CERN--OHL--S--2.0-2a5530)](LICENSES/CERN-OHL-S-2.0.txt)
[![Software: GPL-3.0-or-later](https://img.shields.io/badge/software-GPL--3.0--or--later-215561)](LICENSES/GPL-3.0-or-later.txt)
[![Docs: CC BY-SA 4.0](https://img.shields.io/badge/docs-CC%20BY--SA%204.0-7a4512)](LICENSES/CC-BY-SA-4.0.txt)
[![REUSE 3.3](https://img.shields.io/badge/REUSE-3.3-53346f)](https://reuse.software)

Hub de **16 sensores capacitivos de humedad de suelo** (v1.2) para experimentos del PGR Lab. Un ESP32-C3 Super Mini recorre los sensores con un multiplexor analógico CD74HC4067 hacia un ADC ADS1115 de 16 bits. Muestra un resumen en una OLED y envía cada minuto los datos al servidor del laboratorio, donde quedan en un panel web (`/fenocam/suelo`).

El objetivo principal del diseño es **medir con el menor ruido posible**. Por eso:
- la alimentación analógica está separada de la digital;
- cada canal tiene un filtro RC;
- las tierras se unen en un solo punto;
- el ADS convierte sin tráfico digital en el bus.

**Estado (10 dic 2026):** prototipo armado en perfboard de 7×9 cm, firmware 1.1.0 funcionando y registro en el servidor en marcha.

- **Probado:** con un sensor en S1, 2211 mV en aire y 1292 mV en agua, con ~0,2 mV de repetibilidad entre barridos.
- **Pendiente:** detectar automáticamente conectores sin sensor y calibrar a % de humedad. Ver los [issues](https://github.com/BIOLIMON/csms-hub/issues).

![Render 3D de la placa](kicad/hub_7x9/render_3d.png)

## Estructura

| Carpeta | Contenido |
|---|---|
| [`docs/`](docs/) | [Hardware y lista de materiales](docs/hardware.md), [registro en el servidor](docs/servidor.md) y [bitácora del desarrollo](docs/bitacora.md) |
| [`kicad/`](kicad/) | Generador del layout de la perfboard (`gen_hub_7x9.py`) y la placa resultante en KiCad, con renders y vistas para soldar |
| [`firmware/`](firmware/) | Firmware Arduino del ESP32-C3: medición, OLED, USB y envío al servidor. Ver su [README](firmware/README.md) |
| [`tools/`](tools/) | `csms.py`: configura por USB la red WiFi, el token, el servidor y los canales del hub |
| [`caja/`](caja/) | Caja imprimible en 3D (OpenSCAD) con STL y 3MF listos. Ver su [README](caja/README.md) |

El lado servidor (tabla `suelo`, API y panel) vive en el proyecto **Sensores fenocam**, porque se integró a su mismo servicio en el servidor del laboratorio. Está documentado en [docs/servidor.md](docs/servidor.md).

## Arquitectura

```
Adaptador 9 V ─▶ 1N4007 ─┬─▶ 7805 ─▶ 5V_D ─▶ D2 (1N4007) ─▶ ESP32-C3 (5V)      ← USB del PC también, sin chocar
                         │            └─▶ R3 10 Ω + 470 µF ─▶ 5V_A ─▶ 16 sensores
                         └─▶ LM317 (120/200 Ω, 10 µF en ADJ) ─▶ 3V3_A ─▶ ADS1115 + CD74HC4067

16 sensores ─▶ 1 kΩ + 100 nF por canal ─▶ CD74HC4067 (S0–S3 = GPIO 5,6,7,10) ─▶ ADS1115 A0 ─I²C─▶ ESP32-C3
                                                                                  OLED 0x3C ─┘ (SDA 4, SCL 3)
ESP32-C3 ─WiFi─▶ POST /fenocam/api/suelo/ingest (servidor) ─▶ SQLite ─▶ panel /fenocam/suelo
```

## Uso rápido

```sh
# Firmware
cd firmware/csms_hub
arduino-cli compile -b esp32:esp32:esp32c3:CDCOnBoot=cdc --output-dir build .
arduino-cli upload  -b esp32:esp32:esp32c3:CDCOnBoot=cdc -p /dev/cu.usbmodemXXXX --input-dir build .
cd ../..

# Configuración por USB (el token y la contraseña nunca se muestran)
python3 tools/csms.py wifi              # pide SSID y contraseña
python3 tools/csms.py config --ssh ALIAS # servidor donde instalar el token (alias de ~/.ssh/config)
python3 tools/csms.py servidor http://TU_SERVIDOR/fenocam/api/suelo/ingest
python3 tools/csms.py token             # crea el token y lo instala en el servidor y en el hub
python3 tools/csms.py canales 1-4,7     # conectores con sensor
python3 tools/csms.py estado            # red, servidor y envíos pendientes
```

Requisitos: `arduino-cli` con el core `esp32:esp32@3.3.12` y la librería `U8g2@2.36.19`; Python 3.9+, solo con la biblioteca estándar.

Para la placa hace falta KiCad 10, con el Python que trae, y para la caja OpenSCAD 2021.01.

## Resultados clave

| Prueba | Resultado |
|---|---|
| Sensor v1.2 en aire / en agua destilada | 2211 mV / 1292 mV, unos 920 mV de rango |
| Repetibilidad entre barridos (sensor en aire) | ~0,2 mV |
| Consultar el ADS cada 4 ms mientras convierte | Baja la lectura ~130 mV (6 %) por la alta impedancia del sensor. Por eso se mide sin tráfico |
| WiFi encendido, punto de acceso a 19,5 dBm con tráfico continuo | Sin efecto medible sobre la lectura |
| WiFi del laboratorio (−85 dBm) | Conecta con la potencia limitada a 13 dBm (antena débil del Super Mini) |

## Hoja de ruta

Los pendientes y mejoras se siguen en los [issues del repositorio](https://github.com/BIOLIMON/csms-hub/issues).

## Licencias

Hardware abierto y software libre. Detalle en [LICENSE.md](LICENSE.md).

| Contenido | Licencia |
|---|---|
| Placa y caja | CERN-OHL-S-2.0 |
| Firmware, herramientas y scripts | GPL-3.0-or-later |
| Documentación e imágenes | CC BY-SA 4.0 |
| Logos de Phytolearning / PGR Lab | No libres: todos los derechos reservados |

El repositorio cumple la especificación [REUSE 3.3](https://reuse.software). Para verificarlo: `reuse lint`.

Source Location (CERN-OHL-S): https://github.com/BIOLIMON/csms-hub

## Créditos

© 2026 Nicolás Müller · Plant Genome Regulation Lab · Universidad Andrés Bello · Núcleo Milenio PhytoLearning. Desarrollado con ayuda de Claude (Anthropic).

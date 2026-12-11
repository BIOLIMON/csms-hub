# Licencias

El CSMS Hub es **hardware abierto y software libre**. Cada tipo de contenido tiene su licencia:

| Contenido | Licencia | Texto |
|---|---|---|
| **Hardware:** layout de la placa (`kicad/`) y caja (`caja/caja_hub.scad`, STL, 3MF) | **CERN Open Hardware Licence v2 – Strongly Reciprocal** (`CERN-OHL-S-2.0`) | [LICENSES/CERN-OHL-S-2.0.txt](LICENSES/CERN-OHL-S-2.0.txt) |
| **Software:** firmware (`firmware/`), herramientas (`tools/`) y scripts generadores (`kicad/gen_hub_7x9.py`, `caja/*.py`) | **GNU GPL v3 o posterior** (`GPL-3.0-or-later`) | [LICENSES/GPL-3.0-or-later.txt](LICENSES/GPL-3.0-or-later.txt) |
| **Documentación:** README, `docs/`, renders e imágenes | **Creative Commons BY-SA 4.0** (`CC-BY-SA-4.0`) | [LICENSES/CC-BY-SA-4.0.txt](LICENSES/CC-BY-SA-4.0.txt) |
| Archivos de configuración (`.gitignore`, `REUSE.toml`) | Dominio público (`CC0-1.0`) | [LICENSES/CC0-1.0.txt](LICENSES/CC0-1.0.txt) |
| **Logos de Phytolearning / PGR Lab** (`caja/logos/`) | **No libres: todos los derechos reservados** | [LICENSES/LicenseRef-PGRLab-Marcas.txt](LICENSES/LicenseRef-PGRLab-Marcas.txt) |

Copyright © 2026 Nicolás Müller, PGR Lab (Universidad Andrés Bello).

El repositorio sigue la especificación [REUSE](https://reuse.software). Cada archivo de código lleva su licencia en un encabezado `SPDX-License-Identifier`, y los demás están declarados en [`REUSE.toml`](REUSE.toml).

## Qué significa en la práctica

- **Puedes** usar, estudiar, modificar, fabricar y vender el hub y su firmware.
- **Si distribuyes** una versión modificada, de la placa, la caja o el firmware:
  - debes publicar sus fuentes bajo la misma licencia;
  - debes mantener los avisos de copyright y de licencia;
  - debes indicar qué cambiaste.
- **CERN-OHL-S** pide además que el producto fabricado indique dónde están sus fuentes (*Source Location*):

  > Source Location: https://github.com/BIOLIMON/csms-hub

- **Los logos** se incluyen solo para reproducir la caja original. En una versión derivada, desactívalos (`logos_on = false` en `caja/caja_hub.scad`) o reemplázalos. Los STL y 3MF de `caja/` los traen grabados.

## Dependencias de terceros

No se incluyen en el repositorio y conservan sus propias licencias, compatibles con GPL-3.0:

- core Arduino-ESP32: LGPL-2.1;
- U8g2: BSD-2-Clause;
- KiCad y sus bibliotecas de footprints: GPL / CC-BY-SA con excepción;
- OpenSCAD: GPL-2.0+.

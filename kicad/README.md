# Layout de la perfboard

`gen_hub_7x9.py` genera `hub_7x9/hub_7x9.kicad_pcb` (perfboard de 7×9 cm, 24×30 agujeros) y verifica el armado físico. Corre con el Python de KiCad 10:

```sh
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 gen_hub_7x9.py
/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli pcb drc --format json --severity-all -o hub_7x9/drc.json hub_7x9/hub_7x9.kicad_pcb
```

En el script, `MODULES`, `PARTS`, `KEEPOUTS`, `WIRES` (cables aislados, capa User.1) y `TIN` (pistas de estaño, B.Cu) describen la placa en coordenadas (columna, fila). Más detalles, puntos delicados y pruebas en [docs/hardware.md](../docs/hardware.md).

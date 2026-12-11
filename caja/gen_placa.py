# SPDX-FileCopyrightText: 2026 Nicolás Müller, PGR Lab (Universidad Andrés Bello)
# SPDX-License-Identifier: GPL-3.0-or-later
"""Genera placa.scad (volúmenes de la placa poblada) desde ../kicad/hub_7x9/layout.json"""
import json, os
H = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(H, "..", "kicad", "hub_7x9", "layout.json")))
P, X0, Y0 = 2.54, (70 - 23 * 2.54) / 2, (90 - 29 * 2.54) / 2
OVR = {"C4": 21}           # 470 uF 50V comprado: mas alto que el dibujado
o = ["// Generado por gen_placa.py - no editar. Origen: esquina inferior izquierda, cara superior en z=0",
     "module placa_poblada(){"]
def cube(name, b, z0, z1, col):
    x0, x1 = X0 + (b[0] - 1) * P, X0 + (b[2] - 1) * P
    y0, y1 = 90 - (Y0 + (b[3] - 1) * P), 90 - (Y0 + (b[1] - 1) * P)
    o.append('color("%s") translate([%.2f,%.2f,%.2f]) cube([%.2f,%.2f,%.2f]); // %s' %
             (col, x0, y0, z0, x1 - x0, y1 - y0, z1 - z0, name))
o.append('color("#2e7d4f") translate([0,0,-1.6]) cube([70,90,1.6]);')
for p in d["parts"]:
    h = OVR.get(p["ref"], p["h"])
    cube(p["ref"], p["box"], 0, h, {"R": "#d8b98a", "C": "#3b5a8c", "J": "#222222", "U": "#333333", "D": "#222222"}[p["ref"][0]])
for m in d["modules"]:
    cube(m["ref"], m["body"], 11, 16, {"U4": "#6a2c91", "U5": "#1c5fa8"}.get(m["ref"], "#1a1a1a"))
for k in d["keepouts"]:
    cube(k["name"], k["box"], 3, 29, "#b8bcc0")
# boca USB-C del ESP32: sobresale 1.2 mm del modulo
cube("USB", [20 - 1.77, 1.35 - .48, 20 + 1.77, 4], 12, 15.2, "#c8c8c8")
# zona de cables y soldaduras bajo la placa
o.append('color("#999999") translate([4.9,4.9,-4.6]) cube([60.2,80.2,3]);')
o.append("}")
open(os.path.join(H, "placa.scad"), "w").write("\n".join(o) + "\n")

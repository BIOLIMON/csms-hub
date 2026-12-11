# SPDX-FileCopyrightText: 2026 Nicolás Müller, PGR Lab (Universidad Andrés Bello)
# SPDX-License-Identifier: GPL-3.0-or-later
# Genera el layout del hub de sensores en perfboard 7x9 cm (24x30 agujeros) como .kicad_pcb
# Ejecutar con el Python de KiCad:
#   /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 gen_hub_7x9.py
import json, math, os, sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "hub_7x9", "hub_7x9.kicad_pcb")
FPLIB = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"

P = 2.54
NX, NY = 24, 30
BW, BH = 70.0, 90.0
X0 = (BW - (NX - 1) * P) / 2
Y0 = (BH - (NY - 1) * P) / 2


def mm(v):
    return pcbnew.FromMM(v)


def hole(c, r):
    return X0 + (c - 1) * P, Y0 + (r - 1) * P


def V(c, r):
    x, y = hole(c, r)
    return pcbnew.VECTOR2I(mm(x), mm(y))


# ---------------------------------------------------------------- datos del diseño
# Módulos (cuerpo elevado sobre headers hembra). body = (c1, r1, c2, r2) en unidades de grilla
MODULES = {
    "U2": dict(name="ESP32-C3 Super Mini", body=(16.46, 1.35, 23.54, 10.6),
               pins=[((17, 3 + i), n) for i, n in enumerate(["S0", "S1", "S2", "", "", "S3", "", ""])] +
                    [((23, 3 + i), n) for i, n in enumerate(["5V_E", "GND_P", "3V3_D", "SDA", "SCL", "", "", ""])],
               labels=["GPIO5", "GPIO6", "GPIO7", "GPIO8", "GPIO9", "GPIO10", "GPIO20", "GPIO21",
                       "5V", "GND", "3V3", "GPIO4", "GPIO3", "GPIO2", "GPIO1", "GPIO0"]),
    "U4": dict(name="ADS1115", body=(1.63, 17.99, 8.63, 29.01),
               pins=[((8, 19 + i), n) for i, n in enumerate(["3V3_A", "GND_A", "SCL", "SDA", "GND_A", "", "SIG", "", "", ""])],
               labels=["VDD", "GND", "SCL", "SDA", "ADDR", "ALRT", "A0", "A1", "A2", "A3"]),
    "U5": dict(name="CD74HC4067", body=(10.46, 13.5, 17.54, 29.5),
               pins=[((11, 18 + i), n) for i, n in enumerate(["GND_A", "3V3_A", "GND_A", "S0", "S1", "S2", "S3", "SIG"])] +
                    [((17, 14 + i), "CHM%d" % i) for i in range(16)],
               labels=["GND", "VCC", "EN", "S0", "S1", "S2", "S3", "SIG"] + ["C%d" % i for i in range(16)]),
}

# Componentes de librería: ref, lib, fp, valor, [(c,r,net) por pad en orden], altura mm
PARTS = [
    ("J1", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "9V in",
     [(2, 9, "VRAW"), (2, 11, "GND_P")], 10),
    ("D1", "Diode_THT", "D_DO-41_SOD81_P7.62mm_Horizontal", "1N4007", [(4, 6, "VIN"), (1, 6, "VRAW")], 3),
    ("C1", "Capacitor_THT", "CP_Radial_D6.3mm_P2.50mm", "47uF 50V", [(6, 7, "VIN"), (6, 8, "GND_P")], 11),
    # D2 separa el 7805 del 5V del ESP32 (USB): acostado bajo el modulo, catodo (banda) hacia el ESP32
    ("D2", "Diode_THT", "D_DO-41_SOD81_P7.62mm_Horizontal", "1N4007", [(21, 3, "5V_E"), (21, 6, "5V_D")], 3),
    ("U1", "Package_TO_SOT_THT", "TO-220-3_Vertical", "7805", [(6, 3, "VIN"), (7, 3, "GND_P"), (8, 3, "5V_D")], 20),
    ("C2", "Capacitor_THT", "C_Disc_D5.0mm_W2.5mm_P2.50mm", "100nF", [(8, 5, "5V_D"), (7, 5, "GND_P")], 6),
    ("U3", "Package_TO_SOT_THT", "TO-220-3_Vertical", "LM317", [(12, 3, "ADJ"), (13, 3, "3V3_A"), (14, 3, "VIN")], 20),
    ("R1", "Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P2.54mm_Vertical", "120", [(12, 5, "ADJ"), (13, 5, "3V3_A")], 10),
    ("R2", "Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P2.54mm_Vertical", "200", [(11, 6, "GND_P"), (12, 6, "ADJ")], 10),
    ("C3", "Capacitor_THT", "CP_Radial_D5.0mm_P2.50mm", "10uF", [(12, 8, "ADJ"), (11, 8, "GND_P")], 11),
    ("R3", "Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "10", [(5, 10, "5V_D"), (8, 10, "5V_A")], 3),
    ("C4", "Capacitor_THT", "CP_Radial_D8.0mm_P5.00mm", "470uF 16V", [(8, 12, "5V_A"), (8, 14, "GND_A")], 12.5),
    ("C5", "Capacitor_THT", "C_Disc_D5.0mm_W2.5mm_P2.50mm", "100nF", [(10, 19, "3V3_A"), (10, 18, "GND_A")], 6),
    ("C6", "Capacitor_THT", "C_Disc_D5.0mm_W2.5mm_P2.50mm", "100nF", [(23, 12, "5V_A"), (24, 12, "GND_A")], 6),
    ("J2", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "OLED",
     [(4, 16, "SDA"), (5, 16, "SCL"), (6, 16, "GND_A"), (7, 16, "3V3_D")], 9),
]
for i in range(16):
    r = 14 + i
    PARTS.append(("C%d" % (10 + i), "Capacitor_THT", "C_Disc_D5.0mm_W2.5mm_P2.50mm", "100nF",
                  [(15, r, "CHM%d" % i), (14, r, "GND_A")], 6))
    PARTS.append(("R%d" % (10 + i), "Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "1k",
                  [(18, r, "CHM%d" % i), (21, r, "CHS%d" % i)], 3))
    PARTS.append(("J%d" % (10 + i), "Connector_PinHeader_2.54mm", "PinHeader_1x03_P2.54mm_Vertical", "S%d" % (i + 1),
                  [(22, r, "CHS%d" % i), (23, r, "5V_A"), (24, r, "GND_A")], 9))

# Zona prohibida del disipador del 7805 (aleta hacia el borde superior)
KEEPOUTS = {"HS1 disipador U1": ((7 - 2.99, 3 - 4.33, 7 + 2.99, 3 + 0.39), 25)}

# Cables aislados (cara superior): (c1,r1,c2,r2,net)
WIRES = [
    (9, 4, 21, 11, "5V_D"), (10, 4, 5, 11, "5V_D"), (9, 10, 22, 12, "5V_A"), (13, 7, 9, 19, "3V3_A"),
    (24, 4, 10, 8, "GND_P"), (3, 14, 9, 8, "GND_A", "GND_P"), (24, 5, 7, 17, "3V3_D"),
    (24, 6, 4, 17, "SDA"), (24, 7, 5, 17, "SCL"),
    (16, 3, 10, 21, "S0"), (16, 4, 10, 22, "S1"), (16, 5, 10, 23, "S2"), (16, 8, 10, 24, "S3"),
]

# Pistas de estaño cara inferior: (c1,r1,c2,r2,net)
TIN = [
    (5, 2, 14, 2, "VIN"), (5, 2, 5, 6, "VIN"), (4, 6, 6, 6, "VIN"), (6, 6, 6, 7, "VIN"), (6, 3, 6, 2, "VIN"), (14, 3, 14, 2, "VIN"),
    (2, 9, 1, 9, "VRAW"), (1, 9, 1, 6, "VRAW"),
    (3, 8, 11, 8, "GND_P"), (2, 11, 3, 11, "GND_P"), (3, 11, 3, 8, "GND_P"), 
    (7, 3, 7, 8, "GND_P"), (11, 6, 11, 8, "GND_P"),
    (8, 3, 8, 5, "5V_D"), (8, 4, 10, 4, "5V_D"), (5, 10, 5, 11, "5V_D"),
    (12, 3, 12, 8, "ADJ"), (13, 3, 13, 7, "3V3_A"), (8, 19, 11, 19, "3V3_A"),
    (8, 10, 9, 10, "5V_A"), (8, 10, 8, 12, "5V_A"), (22, 12, 23, 12, "5V_A"), (23, 12, 23, 29, "5V_A"),
    (3, 14, 14, 14, "GND_A"), (3, 14, 3, 23, "GND_A"), (6, 14, 6, 20, "GND_A"), (8, 20, 6, 20, "GND_A"),
    (8, 23, 3, 23, "GND_A"), (10, 18, 14, 18, "GND_A"), (11, 20, 12, 20, "GND_A"), (12, 20, 12, 18, "GND_A"),
    (14, 14, 14, 30, "GND_A"), (14, 30, 24, 30, "GND_A"), (24, 12, 24, 30, "GND_A"),
    (8, 21, 5, 21, "SCL"), (5, 21, 5, 16, "SCL"), (8, 22, 4, 22, "SDA"), (4, 22, 4, 16, "SDA"),
    (8, 25, 11, 25, "SIG"), (7, 16, 7, 17, "3V3_D"),
    (11, 21, 10, 21, "S0"), (11, 22, 10, 22, "S1"), (11, 23, 10, 23, "S2"), (11, 24, 10, 24, "S3"),
    (16, 3, 17, 3, "S0"), (16, 4, 17, 4, "S1"), (16, 5, 17, 5, "S2"), (16, 8, 17, 8, "S3"),
    (21, 3, 23, 3, "5V_E"), (21, 6, 21, 11, "5V_D"), (23, 4, 24, 4, "GND_P"), (23, 5, 24, 5, "3V3_D"), (23, 6, 24, 6, "SDA"), (23, 7, 24, 7, "SCL"),
]
for i in range(16):
    r = 14 + i
    TIN += [(15, r, 18, r, "CHM%d" % i), (21, r, 22, r, "CHS%d" % i)]

# ---------------------------------------------------------------- construcción
board = pcbnew.BOARD()
ds = board.GetDesignSettings()
ds.m_TrackMinWidth = mm(0.2)
nets = {}


def net(name):
    if not name:
        return None
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        nets[name] = n
    return nets[name]


def seg(layer, x1, y1, x2, y2, w=0.12, parent=None):
    s = pcbnew.PCB_SHAPE(parent or board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetLayer(layer)
    s.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
    s.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
    s.SetWidth(mm(w))
    (parent or board).Add(s)
    return s


def rect(layer, x1, y1, x2, y2, w=0.12, parent=None):
    for a in [(x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)]:
        seg(layer, *a, w=w, parent=parent)


def text(layer, s, x, y, size=1.0, parent=None):
    t = pcbnew.PCB_TEXT(parent or board)
    t.SetText(s)
    t.SetLayer(layer)
    t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(size * 0.15))
    (parent or board).Add(t)


# borde y grilla de agujeros (referencia visual)
rect(pcbnew.Edge_Cuts, 0, 0, BW, BH, w=0.1)
for c in range(1, NX + 1):
    for r in range(1, NY + 1):
        x, y = hole(c, r)
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_CIRCLE)
        s.SetLayer(pcbnew.Dwgs_User)
        s.SetCenter(pcbnew.VECTOR2I(mm(x), mm(y)))
        s.SetEnd(pcbnew.VECTOR2I(mm(x + 0.5), mm(y)))
        s.SetWidth(mm(0.05))
        board.Add(s)
for c in range(1, NX + 1, 1):
    if c == 1 or c % 5 == 0:
        x, y = hole(c, 1)
        text(pcbnew.Dwgs_User, str(c), x, y - 3.2, 1.0)
for r in range(1, NY + 1):
    if r == 1 or r % 5 == 0:
        x, y = hole(1, r)
        text(pcbnew.Dwgs_User, str(r), x - 3.2, y, 1.0)


def make_pad(fp, num, x, y, netname):
    p = pcbnew.PAD(fp)
    p.SetNumber(str(num))
    p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
    p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
    p.SetSize(pcbnew.VECTOR2I(mm(1.7), mm(1.7)))
    p.SetDrillSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0)))
    p.SetLayerSet(pcbnew.PAD.PTHMask())
    fp.Add(p)
    p.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    if netname:
        p.SetNet(net(netname))
    return p



MODEL_DIR = os.path.join(HERE, "hub_7x9", "3d")
COLORS = {"U2": (0.08, 0.08, 0.1), "U4": (0.45, 0.2, 0.6), "U5": (0.1, 0.35, 0.7)}


def wrl_box(f, cx, cy, cz, sx, sy, sz, rgb):
    f.write("Transform { translation %.3f %.3f %.3f children [ Shape { appearance Appearance { material Material { diffuseColor %.2f %.2f %.2f } } geometry Box { size %.3f %.3f %.3f } } ] }\n"
            % (cx, cy, cz, rgb[0], rgb[1], rgb[2], sx, sy, sz))


def attach_model(fp, path):
    m = pcbnew.FP_3DMODEL()
    m.m_Filename = path
    fp.Add3DModel(m)

# módulos personalizados
os.makedirs(MODEL_DIR, exist_ok=True)
for ref, m in MODULES.items():
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference(ref)
    fp.SetValue(m["name"])
    board.Add(fp)
    fp.SetPosition(V(0, 0))
    for i, ((c, r), n) in enumerate(m["pins"]):
        x, y = hole(c, r)
        make_pad(fp, i + 1, x, y, n)
    c1, r1, c2, r2 = m["body"]
    xa, ya = hole(c1, r1)
    xb, yb = hole(c2, r2)
    rect(pcbnew.F_Fab, xa, ya, xb, yb, w=0.15, parent=fp)
    rect(pcbnew.F_SilkS, xa, ya, xb, yb, w=0.15, parent=fp)
    # courtyard = solo las tiras de header (el cuerpo va elevado)
    cols = {}
    for (c, r), n in m["pins"]:
        cols.setdefault(c, []).append(r)
    for c, rs in cols.items():
        xa, ya = hole(c - 0.5, min(rs) - 0.5)
        xb, yb = hole(c + 0.5, max(rs) + 0.5)
        rect(pcbnew.F_CrtYd, xa, ya, xb, yb, w=0.05, parent=fp)
    xm, ym = hole((c1 + c2) / 2, (r1 + r2) / 2)
    fp.Reference().SetPosition(pcbnew.VECTOR2I(mm(xm), mm(ym)))
    fp.Reference().SetLayer(pcbnew.F_Fab)
    fp.Value().SetPosition(pcbnew.VECTOR2I(mm(xm), mm(ym + 1.5)))
    fp.Value().SetLayer(pcbnew.F_Fab)
    # volumen 3D: headers hembra 8.5 mm + PCB del módulo encima (unidades VRML de KiCad = 2.54 mm = 1 agujero)
    wp = os.path.join(MODEL_DIR, ref + ".wrl")
    with open(wp, "w") as f:
        f.write("#VRML V2.0 utf8\n")
        z = 11.0 / P
        wrl_box(f, (c1 + c2) / 2, -(r1 + r2) / 2, z + 0.8 / P, c2 - c1, r2 - r1, 1.6 / P, COLORS[ref])
        for c, rs in cols.items():
            wrl_box(f, c, -(min(rs) + max(rs)) / 2, 8.5 / P / 2, 0.98, max(rs) - min(rs) + 0.98, 8.5 / P, (0.05, 0.05, 0.05))
    attach_model(fp, "${KIPRJMOD}/3d/" + os.path.basename(wp))  # ruta relativa al proyecto

# componentes de librería, orientados para que cada pad caiga en su agujero
problems = []
for ref, lib, name, val, pads, h in PARTS:
    fp = pcbnew.FootprintLoad(os.path.join(FPLIB, lib + ".pretty"), name)
    if fp is None:
        sys.exit("No encontré " + lib + ":" + name)
    fp.SetReference(ref)
    fp.SetValue(val)
    board.Add(fp)
    best = None
    for ang in (0, 90, 180, 270):
        fp.SetOrientationDegrees(ang)
        fp.SetPosition(V(0, 0))
        p1 = [p for p in fp.Pads() if p.GetNumber() == "1"][0].GetPosition()
        ax, ay = hole(pads[0][0], pads[0][1])
        fp.SetPosition(pcbnew.VECTOR2I(mm(ax) - p1.x + fp.GetPosition().x, mm(ay) - p1.y + fp.GetPosition().y))
        err = 0
        for i, (c, r, n) in enumerate(pads):
            pp = [p for p in fp.Pads() if p.GetNumber() == str(i + 1)][0].GetPosition()
            x, y = hole(c, r)
            err = max(err, math.hypot(pcbnew.ToMM(pp.x) - x, pcbnew.ToMM(pp.y) - y))
        if best is None or err < best[0]:
            best = (err, ang)
    fp.SetOrientationDegrees(best[1])
    fp.SetPosition(V(0, 0))
    p1 = [p for p in fp.Pads() if p.GetNumber() == "1"][0].GetPosition()
    ax, ay = hole(pads[0][0], pads[0][1])
    fp.SetPosition(pcbnew.VECTOR2I(mm(ax) - p1.x + fp.GetPosition().x, mm(ay) - p1.y + fp.GetPosition().y))
    if best[0] > 0.6:
        problems.append("%s: los pads no calzan con la grilla (error %.2f mm)" % (ref, best[0]))
    for i, (c, r, n) in enumerate(pads):
        for p in fp.Pads():
            if p.GetNumber() == str(i + 1):
                p.SetNet(net(n))
    fp.Reference().SetLayer(pcbnew.F_Fab)

# zona del disipador
for name, ((c1, r1, c2, r2), h) in KEEPOUTS.items():
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference("HS1")
    fp.SetValue("Disipador 15x10x25")
    board.Add(fp)
    fp.SetPosition(V(0, 0))
    wp = os.path.join(MODEL_DIR, "HS1.wrl")
    with open(wp, "w") as f:
        f.write("#VRML V2.0 utf8\n")
        wrl_box(f, (c1 + c2) / 2, -(r1 + r2) / 2, (3 + 12.5) / P, c2 - c1, (r2 - r1) * 0.55, 25 / P, (0.75, 0.76, 0.78))
    attach_model(fp, "${KIPRJMOD}/3d/" + os.path.basename(wp))  # ruta relativa al proyecto
    xa, ya = hole(c1, r1)
    xb, yb = hole(c2, r2)
    rect(pcbnew.F_Fab, xa, ya, xb, yb, w=0.15, parent=fp)

# pistas de estaño
for c1, r1, c2, r2, n in TIN:
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(V(c1, r1))
    t.SetEnd(V(c2, r2))
    t.SetWidth(mm(0.9))
    t.SetLayer(pcbnew.B_Cu)
    t.SetNet(net(n))
    board.Add(t)

# puntos de llegada de cables: pad propio para que el DRC vea la red
occupied = {}
for ref, m in MODULES.items():
    for (c, r), n in m["pins"]:
        occupied[(c, r)] = ref
for ref, lib, name, val, pads, h in PARTS:
    for c, r, n in pads:
        occupied[(c, r)] = ref
wcount = 0
for wdef in WIRES:
    c1, r1, c2, r2, n = wdef[:5]
    n2 = wdef[5] if len(wdef) > 5 else n
    for (c, r, n) in ((c1, r1, n), (c2, r2, n2)):
        if (c, r) in occupied:
            problems.append("Cable %s cae en el agujero (%d,%d) ocupado por %s" % (n, c, r, occupied[(c, r)]))
            continue
        wcount += 1
        fp = pcbnew.FOOTPRINT(board)
        fp.SetReference("W%d" % wcount)
        fp.SetValue(n)
        board.Add(fp)
        x, y = hole(c, r)
        make_pad(fp, 1, x, y, n)
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
        occupied[(c, r)] = "W%d" % wcount
    xa, ya = hole(c1, r1)
    xb, yb = hole(c2, r2)
    seg(pcbnew.User_1, xa, ya, xb, yb, w=0.5)

# ---------------------------------------------------------------- chequeo físico propio
def bbox_grid(fp):
    xs, ys = [], []
    for it in fp.GraphicalItems():
        if it.GetLayer() == pcbnew.F_Fab and isinstance(it, pcbnew.PCB_SHAPE):
            bb = it.GetBoundingBox()
            xs += [pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetRight())]
            ys += [pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetBottom())]
    x1, y1, x2, y2 = min(xs), min(ys), max(xs), max(ys)
    return ((x1 - X0) / P + 1, (y1 - Y0) / P + 1, (x2 - X0) / P + 1, (y2 - Y0) / P + 1)


def inter(a, b, m=0.0):
    return a[0] < b[2] - m and b[0] < a[2] - m and a[1] < b[3] - m and b[1] < a[3] - m


board.BuildConnectivity()
for fp in board.GetFootprints():
    fp.BuildCourtyardCaches()
heights = {p[0]: p[5] for p in PARTS}
boxes = {}
for fp in board.GetFootprints():
    ref = fp.GetReference()
    if ref in heights:
        boxes[ref] = bbox_grid(fp)
for name, ((c1, r1, c2, r2), h) in KEEPOUTS.items():
    boxes["HS1"] = (c1, r1, c2, r2)
    heights["HS1"] = h

MODULE_CLEAR = 9.5  # mm libres bajo un módulo montado en header hembra
for mref, m in MODULES.items():
    for ref, bb in boxes.items():
        if heights[ref] > MODULE_CLEAR and inter(bb, m["body"], 0.05):
            problems.append("%s (%.0f mm de alto) queda bajo el cuerpo de %s" % (ref, heights[ref], m["name"]))
mods = list(MODULES.items())
for i in range(len(mods)):
    for j in range(i + 1, len(mods)):
        if inter(mods[i][1]["body"], mods[j][1]["body"]):
            problems.append("Los módulos %s y %s se solapan" % (mods[i][1]["name"], mods[j][1]["name"]))
# cuerpos de piezas que se tocan entre sí (tolerancia 0.15 mm)
refs = sorted(boxes)
for i in range(len(refs)):
    for j in range(i + 1, len(refs)):
        a, b = refs[i], refs[j]
        if "HS1" in (a, b) or {a, b} == {"HS1", "U1"}:
            continue
        if inter(boxes[a], boxes[b], 0.06):
            problems.append("Se tocan %s y %s" % (a, b))
# headers hembra de los módulos contra piezas
for mref, m in MODULES.items():
    cols = {}
    for (c, r), n in m["pins"]:
        cols.setdefault(c, []).append(r)
    for c, rs in cols.items():
        strip = (c - 0.49, min(rs) - 0.5, c + 0.49, max(rs) + 0.5)
        for ref, bb in boxes.items():
            if inter(bb, strip, 0.02):
                problems.append("%s toca el header de %s" % (ref, m["name"]))
# el disipador contra el resto
for ref, bb in boxes.items():
    if ref != "HS1" and ref != "U1" and inter(bb, boxes["HS1"], 0.05):
        problems.append("%s choca con el disipador de U1" % ref)
# puntos de cable bajo módulos o bajo piezas altas
for wdef in WIRES:
    c1, r1, c2, r2, n = wdef[:5]
    for (c, r) in ((c1, r1), (c2, r2)):
        pt = (c - 0.01, r - 0.01, c + 0.01, r + 0.01)
        for mref, m in MODULES.items():
            if inter(pt, m["body"]):
                problems.append("Cable %s llega a (%d,%d), bajo %s" % (n, c, r, m["name"]))
        for ref, bb in boxes.items():
            if heights[ref] > 8 and inter(pt, (bb[0] + 0.1, bb[1] + 0.1, bb[2] - 0.1, bb[3] - 0.1)):
                problems.append("Cable %s llega a (%d,%d), bajo %s" % (n, c, r, ref))
# todo dentro de la placa
for ref, bb in list(boxes.items()) + [(k, m["body"]) for k, m in MODULES.items()]:
    x1, y1 = hole(bb[0], bb[1])
    x2, y2 = hole(bb[2], bb[3])
    if x1 < 0 or y1 < 0 or x2 > BW or y2 > BH:
        problems.append("%s se sale de la placa" % ref)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
board.Save(OUT)

# datos para la vista interactiva
data = dict(nx=NX, ny=NY,
            modules=[dict(ref=k, name=m["name"], body=m["body"],
                          pins=[dict(c=c, r=r, net=n, label=m["labels"][i]) for i, ((c, r), n) in enumerate(m["pins"])])
                     for k, m in MODULES.items()],
            parts=[dict(ref=p[0], value=p[3], pads=[dict(c=c, r=r, net=n) for c, r, n in p[4]], box=boxes[p[0]], h=p[5])
                   for p in PARTS],
            keepouts=[dict(name=k, box=v[0]) for k, v in KEEPOUTS.items()],
            tin=TIN, wires=[list(w) for w in WIRES])
with open(os.path.join(HERE, "hub_7x9", "layout.json"), "w") as f:
    json.dump(data, f)

print("Guardado:", OUT)
print("Problemas físicos:", len(problems))
for p in problems:
    print("  -", p)

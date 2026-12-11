#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Nicolás Müller, PGR Lab (Universidad Andrés Bello)
# SPDX-License-Identifier: GPL-3.0-or-later
"""Empaqueta STL en un 3MF multiparte (un objeto con varias piezas).

Cada pieza queda como parte separada del mismo objeto, así en Bambu Studio,
PrusaSlicer u OrcaSlicer se le puede asignar otro filamento/color.

Uso:  python3 hacer_3mf.py salida.3mf "Nombre objeto" pieza1.stl:Nombre1 pieza2.stl:Nombre2 ...
"""
import struct
import sys
import zipfile
from xml.sax.saxutils import escape


def leer_stl(ruta):
    with open(ruta, "rb") as f:
        datos = f.read()
    tris = []
    if datos[:5] == b"solid" and b"facet" in datos[:300]:
        vs = []
        for linea in datos.decode("ascii", "replace").splitlines():
            linea = linea.strip()
            if linea.startswith("vertex"):
                vs.append(tuple(float(x) for x in linea.split()[1:4]))
                if len(vs) == 3:
                    tris.append(vs)
                    vs = []
    else:
        n = struct.unpack("<I", datos[80:84])[0]
        for i in range(n):
            o = 84 + i * 50
            v = struct.unpack("<12f", datos[o:o + 48])
            tris.append([v[3:6], v[6:9], v[9:12]])
    return tris


def malla_xml(tris):
    idx, verts, caras = {}, [], []
    for t in tris:
        ids = []
        for v in t:
            k = (round(v[0], 5), round(v[1], 5), round(v[2], 5))
            if k not in idx:
                idx[k] = len(verts)
                verts.append(k)
            ids.append(idx[k])
        if len(set(ids)) == 3:
            caras.append(ids)
    out = ["<mesh><vertices>"]
    out += ['<vertex x="%g" y="%g" z="%g"/>' % v for v in verts]
    out.append("</vertices><triangles>")
    out += ['<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(c) for c in caras]
    out.append("</triangles></mesh>")
    return "".join(out), len(caras)


def main():
    salida, nombre_obj, piezas = sys.argv[1], sys.argv[2], sys.argv[3:]
    objetos, comps = [], []
    for i, p in enumerate(piezas, start=1):
        ruta, nombre = p.split(":", 1)
        xml, n = malla_xml(leer_stl(ruta))
        if n == 0:
            print("  (vacía, se omite) %s" % ruta)
            continue
        objetos.append('<object id="%d" name="%s" type="model">%s</object>' % (i, escape(nombre), xml))
        comps.append('<component objectid="%d"/>' % i)
        print("  %-12s %7d triángulos  <- %s" % (nombre, n, ruta))
    raiz = len(piezas) + 1
    modelo = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<model unit="millimeter" xml:lang="es" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
        '<metadata name="Title">%s</metadata><resources>%s'
        '<object id="%d" name="%s" type="model"><components>%s</components></object>'
        '</resources><build><item objectid="%d"/></build></model>'
        % (escape(nombre_obj), "".join(objetos), raiz, escape(nombre_obj), "".join(comps), raiz)
    )
    tipos = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
        "</Types>"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
        "</Relationships>"
    )
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", tipos)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", modelo)
    print("-> %s" % salida)


if __name__ == "__main__":
    main()

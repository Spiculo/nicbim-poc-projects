"""Repairs the outlines of a NicBim IFC export (root finding F43).

    tools/nbkit/run tools/render/ifcfix.py model.ifc [fixed.ifc]

Some rooms and floors are exported with two corners less than 0.2 mm apart. IfcOpenShell then rejects the whole shape
("Failed to process shape") and a program that walks the model with an iterator never sees the element. repair() drops the
second corner of such a pair. Prints how many outlines it changed and which products still have no shape."""
import collections
import math
import sys

import ifcopenshell
import ifcopenshell.geom


def _clean(pts, near):
    out = []
    for p in pts:
        if not out or math.dist(p, out[-1]) > near:
            out.append(p)
    while len(out) > 1 and math.dist(out[0], out[-1]) <= near:
        out.pop()
    return out


def repair(f, near=0.5):
    """near: in the units of the file (millimetres in a NicBim export). Returns the number of outlines changed."""
    n = 0
    curves = [p.OuterCurve for p in f.by_type("IfcArbitraryClosedProfileDef")]
    curves += [c for p in f.by_type("IfcArbitraryProfileDefWithVoids") for c in p.InnerCurves]
    for c in {c.id(): c for c in curves}.values():
        if c.is_a("IfcIndexedPolyCurve") and not c.Segments:
            pts = [tuple(p) for p in c.Points.CoordList]
            q = _clean(pts, near)
            closed = math.dist(pts[0], pts[-1]) < 1e-6
            if len(q) >= 3 and len(q) != len(pts) - closed:
                c.Points = f.create_entity("IfcCartesianPointList2D", CoordList=[*q, q[0]])
                n += 1
        elif c.is_a("IfcPolyline"):
            q = _clean([tuple(p.Coordinates) for p in c.Points], near)
            if len(q) >= 3 and len(q) < len(c.Points) - 1:
                P = [f.create_entity("IfcCartesianPoint", Coordinates=p) for p in q]
                c.Points = [*P, P[0]]
                n += 1
    return n


def lost(f):
    s = ifcopenshell.geom.settings()
    s.set("use-world-coords", True)
    keep = [e for e in f.by_type("IfcProduct") if e.Representation and not e.is_a("IfcOpeningElement") and not e.is_a("IfcAnnotation") and not e.is_a("IfcGrid")]
    it = ifcopenshell.geom.iterator(s, f, 6, include=keep)
    seen, ok = set(), it.initialize()
    while ok:
        seen.add(it.get().id)
        ok = it.next()
    return collections.Counter(e.is_a() for e in keep if e.id() not in seen)


if __name__ == "__main__":
    m = ifcopenshell.open(sys.argv[1])
    before = lost(m)
    n = repair(m)
    print(sys.argv[1].split("/")[-1], "without a shape:", dict(before), "| outlines repaired:", n, "| still without:", dict(lost(m)))
    if len(sys.argv) > 2:
        m.write(sys.argv[2])

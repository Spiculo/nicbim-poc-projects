"""Doors and windows that overlap in one wall, and elements that have no shape (finding F53).

    pixi run python tools/audit/openings.py model.ifczip [...]

Two openings overlap when their boxes, measured along the wall and in height, share more than 50 mm both ways.
An element with the status DEMOLISH does not count: a new door may stand where an old window goes away.
For each pair: the wall, the names, and the shared width and height in metres."""
import pathlib
import sys
import tempfile
import zipfile

import ifcopenshell
import ifcopenshell.util.element as E
import ifcopenshell.util.placement as pl
import ifcopenshell.util.unit as un


def load(f):
    f = pathlib.Path(f)
    if f.suffix != ".ifczip":
        return ifcopenshell.open(str(f))
    with tempfile.TemporaryDirectory() as d, zipfile.ZipFile(f) as z:
        return ifcopenshell.open(z.extract(z.namelist()[0], d))


def boxes(wall, k):
    """(opening filler, along the wall from, to, height from, to) for each opening of the wall."""
    import numpy as np
    inv = np.linalg.inv(pl.get_local_placement(wall.ObjectPlacement))
    for r in wall.HasOpenings:
        o = r.RelatedOpeningElement
        fill = [x.RelatedBuildingElement for x in o.HasFillings]
        if not fill:
            continue
        e = fill[0]
        if any("DEMOLISH" in (p.get("Status") or ()) for p in E.get_psets(e, psets_only=True).values()):
            continue
        w, h = (e.OverallWidth or 0) * k, (e.OverallHeight or 0) * k
        m = inv @ pl.get_local_placement(e.ObjectPlacement)
        x0, x1 = m[0, 3] * k, m[0, 3] * k + m[0, 0] * w
        z = m[2, 3] * k
        yield e, min(x0, x1), max(x0, x1), z, z + h


def clashes(model):
    k = un.calculate_unit_scale(model)
    for wall in model.by_type("IfcWall"):
        b = list(boxes(wall, k))
        for i, p in enumerate(b):
            for q in b[i + 1:]:
                w, h = min(p[2], q[2]) - max(p[1], q[1]), min(p[4], q[4]) - max(p[3], q[3])
                if w > .05 and h > .05:
                    yield wall, p[0], q[0], w, h


def bare(model):
    """Elements that should have a shape and have none. A stair or a ramp has its shape in its parts."""
    return [e for e in model.by_type("IfcElement") if not e.Representation and not e.IsDecomposedBy and e.is_a() not in ("IfcStair", "IfcRamp", "IfcElementAssembly")]


if __name__ == "__main__":
    for f in sys.argv[1:]:
        m = load(f)
        found = list(clashes(m))
        print(f"== {pathlib.Path(f).stem}: {len(m.by_type('IfcDoor')) + len(m.by_type('IfcWindow'))} doors and windows, {len(found)} pairs overlap, {len(bare(m))} elements without a shape")
        for wall, a, c, w, h in found[:40]:
            print(f"   {wall.Name}: {a.Name} + {c.Name}, {w:.2f} x {h:.2f} m")

"""nbkit: build the POC projects with NicBim's own agent tools (decision P21).

Every change goes through the same tools an AI agent or the app uses (kimbim.agent tools and the
bridge), so the projects test NicBim, not a private shortcut. Each milestone is a task in "direct"
mode: finishing it saves one NicBim version, authored "claude (agent)". Design options are NicBim
options (git branches in the project's own repository).

Run project scripts with tools/nbkit/run, which puts NicBim and this folder on the Python path.
"""
from __future__ import annotations

import contextlib
import json
import math
import os
import pathlib
import subprocess
import time
import sys

from kimbim import app_bridge as B
from kimbim import settings as S
from kimbim import sheets as SH
from kimbim import versioning as V
from kimbim.agent.catalogue import call_tool
from kimbim.agent.session import Session

ROOT = pathlib.Path(__file__).resolve().parents[2]  # the monorepo
ENTOURAGE = ROOT / "standards" / "entourage"
WORK = pathlib.Path(os.environ.get("POC_WORK", pathlib.Path.home() / "nicbim-projects"))
FONTS = ROOT / "standards" / "fonts"
CLIENT = "claude"


class ToolError(RuntimeError):
    pass


# ---------------------------------------------------------------- geometry helpers

def rect(x0, y0, x1, y1):
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]


def box(cx, cy, w, d):
    return rect(cx - w / 2, cy - d / 2, cx + w / 2, cy + d / 2)


def arc(cx, cy, r, a0, a1, n):
    return [[cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / (n - 1))),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / (n - 1)))] for i in range(n)]


def along(a, b, t):
    return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]


def dist(a, b):
    return math.hypot(b[0] - a[0], b[1] - a[1])


def rotate(points, angle, cx=0.0, cy=0.0):
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return [[cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c] for x, y in points]


# ---------------------------------------------------------------- the project

DRAWING_TIMEOUT = float(os.environ.get("DRAWING_TIMEOUT", 900))  # seconds per drawing
PLACE_TIMEOUT = 900  # seconds per drawing when it goes on a sheet


class Studio:
    """One NicBim project folder (outside the monorepo, decision P13) driven through the agent tools."""

    def __init__(self, slug: str, title: str):
        self.slug = slug
        self.title = title
        self.folder = WORK / slug
        self.out = ROOT / "projects" / slug / "outputs"
        self.session: Session | None = None
        self.log: list[str] = []

    # -- lifecycle

    def open(self, fresh: bool = False) -> "Studio":
        if fresh and self.folder.exists():
            raise ToolError(f"{self.folder} exists; remove it by hand to rebuild from scratch")
        if not self.folder.exists():
            self.folder.parent.mkdir(parents=True, exist_ok=True)
            done = subprocess.run([sys.executable, "-m", "kimbim", "project", "new", str(self.folder)],
                                  capture_output=True, text=True)
            if done.returncode != 0:
                raise ToolError(done.stderr or done.stdout)
        self.session = Session.open(str(self.folder), client=CLIENT)
        if os.environ.get("NO_ROOM_REFIT"):              # every room of the model is traced again after each deletion: minutes per
            from kimbim import rooms                       # edit in a tower (root finding F41). A bulk edit can do without.
            if rooms._refit in B.AFTER_ACTION:
                B.AFTER_ACTION.remove(rooms._refit)
        self._load_entourage()
        task = (self.t("task.status") or {}).get("task") or {}
        if task.get("status") == "open":  # left open by a run that failed: its changes are not kept
            self.t("task.abandon")
        if S.current().get("agent_changes") != "direct":  # the architect's setting, set by the script's owner
            S.set_project_settings(json.dumps({"agent_changes": "direct"}))
            self.session.save()
            V.save_version("Project setup: agent changes go straight into the model (POC build)")
        return self

    def _load_entourage(self) -> None:
        """The CC0 entourage library (standards/entourage, decision P27) as NicBim's office library."""
        from kimbim import library as L

        self.catalogue = json.loads((ENTOURAGE / "catalogue.json").read_text()) if (ENTOURAGE / "catalogue.json").exists() else {}
        files = sorted({str(ENTOURAGE / e["file"]) for e in self.catalogue.values()})
        L.load_office("", files)

    def ent(self, asset: str) -> str:
        e = self.catalogue[asset]
        return f"ifc:{ENTOURAGE / e['file']}::{e['guid']}"

    def close(self) -> None:
        if self.session is not None:
            self.session.close()
            self.session = None

    def __enter__(self):
        return self.open()

    def __exit__(self, *exc):
        self.close()

    # -- tools

    def _keep_shapes(self, guids):
        """Elements can share one shape in the file, and NicBim deletes that shape with the first of them (finding F53).
        So the ones that go let go of a shared shape first."""
        f, todo, go = B._model, [], {}
        for g in guids if isinstance(guids, list) else []:
            try:
                todo.append(f.by_guid(g))
            except RuntimeError:
                pass
        while todo:
            e = todo.pop()
            if e.id() in go:
                continue
            go[e.id()] = e
            todo += [r.RelatedOpeningElement for r in getattr(e, "HasOpenings", None) or ()]
            todo += [r.RelatedBuildingElement for r in getattr(e, "HasFillings", None) or ()]
            todo += [r.RelatingOpeningElement for r in getattr(e, "FillsVoids", None) or ()]
            todo += [x for r in getattr(e, "IsDecomposedBy", None) or () for x in r.RelatedObjects]
        shared = [e for e in go.values() if getattr(e, "Representation", None) and len(f.get_inverse(e.Representation)) > 1]

        def action():
            for e in shared:
                e.Representation = None
            return len(shared), [], []
        if shared:
            B._run(action)

    def t(self, tool: str, /, **args):
        if tool == "elements.delete":
            self._keep_shapes(args.get("elements"))
        r = call_tool(self.session, tool, args, client=CLIENT)
        if not r.get("ok"):
            raise ToolError(f"{tool}: {json.dumps(r.get('error'))[:900]}\nargs: {json.dumps(args)[:600]}")
        return r.get("result", r)

    def bridge(self, fn: str, *args):
        out = json.loads(getattr(B, fn)(*args))
        if isinstance(out, dict) and out.get("ok") is False:
            raise ToolError(f"{fn}: {out.get('error')}")
        return out

    @contextlib.contextmanager
    def milestone(self, title: str, summary: str):
        """One task in direct mode: one NicBim version when it ends."""
        self.t("task.start", title=title, mode="direct")
        try:
            yield self
        except BaseException:
            self.t("task.abandon")
            raise
        r = self.t("task.finish", summary=summary)
        counts = (r.get("changes") or {}).get("counts", {})
        self.log.append(f"{title}: {r.get('version', '')[:10]} {counts}")
        print(f"[{self.slug}] {title}: version {r.get('version', '')[:10]} {counts}", flush=True)

    @contextlib.contextmanager
    def option(self, name: str, base: str = "main"):
        """Work in a design option (a NicBim branch) made from `base`'s latest version; back to `base` after.
        Options are made with the versioning functions, not the write tools, so no task opens for them."""
        state = json.loads(V.options())
        if state.get("current") != base:
            self._switch(base)
        if name in state.get("options", []):
            self._switch(name)
        else:
            r = json.loads(V.create_option(name))
            if not r.get("ok"):
                raise ToolError(f"create option {name}: {r.get('error')}")
        try:
            yield self
        except BaseException:
            V.discard_changes()  # what a failed milestone left behind; the error is the one to report
            self._switch(base)
            raise
        self._switch(base)

    def _switch(self, name: str) -> None:
        r = json.loads(V.switch_option(name))
        if not r.get("ok", True) or r.get("error"):
            raise ToolError(f"switch to {name}: {r.get('error')}")

    def tag(self, name: str, message: str = "") -> None:
        """A NicBim milestone (a git tag) on the current version."""
        self.t("versions.milestone_create", name=name, message=message)

    # -- project data

    def info(self, **fields):
        self.bridge("set_project_info", json.dumps(fields))

    def settings(self, **changes):
        r = json.loads(S.set_project_settings(json.dumps(changes)))
        if not r.get("ok"):
            raise ToolError(f"settings: {r.get('error')}")

    def levels(self, spec):
        """[(name, elevation)]: the project's first level becomes the first one, the others are added."""
        existing = self.t("levels.list")["levels"]
        if existing and existing[0]["name"] != spec[0][0] and spec[0][0] not in {lv["name"] for lv in existing}:
            self.t("levels.edit", level=existing[0]["name"], name=spec[0][0], elevation=spec[0][1])
        names = {lv["name"] for lv in self.t("levels.list")["levels"]}
        for name, elevation in spec[1:]:
            if name not in names:
                self.t("levels.add", name=name, elevation=elevation)
        return {lv["name"]: lv["guid"] for lv in self.t("levels.list")["levels"]}

    def levels_by_name(self):
        if not getattr(self, "_levels", None):
            self._levels = {lv["name"]: lv["guid"] for lv in self.t("levels.list")["levels"]}
        return self._levels

    # -- identity

    def identity(self, ident: dict):
        """Fonts (kept with the project), a pen set and a presentation purpose, surfaces, materials and
        composites, room colours. `ident` comes from the project's identity.json."""
        for family, styles in ident["fonts"]["files"].items():
            for style in styles:
                path = FONTS / family / f"{family.replace(' ', '')}-{style}.ttf"
                self.t("fonts.add", path=str(path))
        self.t("fonts.set", roles=ident["fonts"]["roles"])
        # Stored tables replace the built-in ones (graphics.effective), so write whole tables.
        tables = self.t("graphics.tables")["tables"]
        pen_sets, purposes = tables["pen_sets"], tables["purposes"]
        base = pen_sets[ident["pens"].get("base", "Presentation")]
        pens = json.loads(json.dumps(base["pens"]))
        for n, (colour, weight) in ident["pens"]["roles"].items():
            pens[str(n)] = {**pens.get(str(n), {}), "color": colour, "weight": weight}
        name = ident["pens"]["name"]
        pen_sets[name] = {"pens": pens}
        for spec in [ident["purpose"], *ident.get("extra_purposes", [])]:
            purposes[spec["name"]] = {"pen_set": spec.get("pen_set", name),
                                      "visibility": spec.get("visibility", "Everything"),
                                      "overrides": "None", "layers": None,
                                      "renovation": spec.get("renovation", "Everything")}
        self.t("project.set_settings", changes={"pen_sets": pen_sets, "purposes": purposes,
                                                "purpose": ident["purpose"]["name"]})
        self.materials(ident)
        if ident.get("sun"):
            self.t("project.set_settings", changes={"sun": ident["sun"]})
        if ident.get("room_colors"):
            self.t("project.set_settings", changes={"room_colors": {"field": "name", "entries": ident["room_colors"],
                                                                     "default": ""}})

    def materials(self, ident: dict):
        """The surfaces, materials and composites of an identity: updates what exists, creates the rest."""
        mats = json.loads(json.dumps(ident.get("materials", {})))
        if mats:  # update what exists (by key), create the rest
            state = self.bridge("materials_state")
            for group in ("surfaces", "materials", "composites"):
                keys = {e["name"]: e["key"] for e in state.get(group, [])}
                for item in mats.get(group, []):
                    if item["name"] in keys:
                        item["key"] = keys[item["name"]]
            self.bridge("apply_materials", json.dumps(mats))

    # -- modelling

    def wall(self, level, a, b, height=3.0, type=None, join=True):
        args = dict(level=level, start=list(a), end=list(b), height=height, join=join)
        if type:
            args["type"] = type
        return self.t("create.wall", **args)["guids"][0]

    def walls(self, level, points, height=3.0, type=None, closed=True, join=True):
        pts = [list(p) for p in points]
        pairs = list(zip(pts, pts[1:] + ([pts[0]] if closed else [])))
        return [self.wall(level, a, b, height, type, join) for a, b in pairs if dist(a, b) > 0.01]

    def slab(self, level, points, type=None, offset=None):
        args = dict(level=level, points=[list(p) for p in points])
        if type:
            args["type"] = type
        if offset is not None:
            args["offset"] = offset
        return self.t("create.slab", **args)["guids"][0]

    def column(self, level, at, height, type=None, rotation=0):
        args = dict(level=level, at=list(at), height=height, rotation=rotation)
        if type:
            args["type"] = type
        return self.t("create.column", **args)["guids"][0]

    def beam(self, level, a, b, top, type=None):
        args = dict(level=level, start=list(a), end=list(b), top=top)
        if type:
            args["type"] = type
        return self.t("create.beam", **args)["guids"][0]

    def curtain(self, level, a, b, height, spacing=1.5, **kw):
        return self.t("create.curtain_wall", level=level, start=list(a), end=list(b), height=height,
                      spacing=spacing, **kw)["guids"][0]

    def opening(self, kind, wall, along_, width, height, sill=None, type=None):
        args = dict(kind=kind, wall=wall, along=along_, width=width, height=height)
        if sill is not None:
            args["sill"] = sill
        if type:
            args["type"] = type
        return self.t("create.opening", **args)["guids"][0]

    def roof(self, level, points, kind="flat", **kw):
        return self.t("create.roof", level=level, points=[list(p) for p in points], kind=kind, **kw)["guids"][0]

    def place(self, obj, level, at, angle=0, **params):
        if obj.startswith("ifc:"):  # an office IFC type: objects.place takes only .nicobj objects (finding)
            storey = self.levels_by_name()[level]
            r = self.bridge("place_object", storey, obj, "{}", float(at[0]), float(at[1]),
                            math.radians(angle), "", "")
            return r["guid"]
        args = dict(object=obj, level=level, at=list(at), angle=angle)
        if params:
            args["parameters"] = params
        return self.t("objects.place", **args)["guids"][0]

    def trees(self, level, points, height=8.0, width=6.0, trunk=None, surface="Foliage"):
        params = {"height": f"{height}m", "width": f"{width}m"}
        if trunk is not None:
            params["trunk"] = f"{trunk}m"
        made = [self.place("tree", level, p, **params) for p in points]
        self.surface(made, surface)
        return made

    def people(self, level, points, surface="People"):
        made = [self.place("person", level, p, angle=(i * 47) % 360) for i, p in enumerate(points)]
        self.surface(made, surface)
        return made

    def surface(self, elements, surface, side="All faces"):
        if elements:
            self.t("elements.set_surface", elements=elements, side=side, surface=surface)

    def material(self, elements, material, kind="material"):
        if elements:
            self.t("materials.assign", elements=list(elements), material=material, kind=kind)

    def status(self, elements, status):
        if elements:
            self.t("elements.set_status", elements=elements, status=status)

    def find(self, **query):
        """GlobalIds of the elements a find object matches (all pages)."""
        out, cursor = [], ""
        while True:
            args = {"elements": query, "limit": 1000}
            if cursor:
                args["cursor"] = cursor
            try:
                r = self.t("elements.find", **args)
            except ToolError as ex:
                if "not_found" in str(ex) or "nothing" in str(ex).lower():
                    return out
                raise
            out += [e["guid"] for e in r.get("items", [])]
            cursor = r.get("next_cursor") or ""
            if not cursor:
                return out

    def room(self, level, at, name):
        return self.t("create.room", level=level, at=list(at), name=name)

    def text(self, level, at, text, size=3.5):
        return self.t("annotation.add", level=level, kind="text", points=[list(at)], text=text, size=size)

    # -- site (decision P28)

    def georeference(self, site: dict, zero: float) -> None:
        a = site["anchor"]
        self.bridge("set_georeferencing", json.dumps({
            "eastings": a["eastings"], "northings": a["northings"], "height": zero, "rotation": 0.0, "scale": 1.0,
            "true_north": a.get("true_north", 0.0), "crs_name": "EPSG:32721",
            "crs_description": "WGS 84 / UTM zone 21S", "geodetic_datum": "WGS84", "vertical_datum": "EGM2008",
            "map_projection": "UTM", "map_zone": "21S"}))

    def terrain(self, level: str, points, name: str = "Terrain") -> str:
        r = self.t("terrain.create", level=level, points=points, name=name)
        return r.get("guid") or (r.get("guids") or [None])[0]

    def mesh(self, level: str, path, name: str, surface: str | None = None, layer: str | None = None, **at) -> str:
        r = self.bridge("import_mesh", str(path), self.levels_by_name()[level], json.dumps({"name": name, **at}))
        guid = r["guid"]
        if surface:
            self.surface([guid], surface)
        if layer:
            self.t("elements.set_layer", elements=[guid], layer=layer)
        return guid

    def ground(self, x: float, y: float) -> float:
        """The context ground height (metres above the project zero) at a point; 0 before context()."""
        g = getattr(self, "_grid", None)
        if not g:
            return 0.0
        xs, z, step = g["xs"], g["z"], g["step"]
        n = len(xs)
        fx = min(max((x - xs[0]) / step, 0), n - 1.001)
        fy = min(max((y - xs[0]) / step, 0), n - 1.001)
        i, j = int(fx), int(fy)
        u, v = fx - i, fy - j
        return (z[j][i] * (1 - u) * (1 - v) + z[j][i + 1] * u * (1 - v) + z[j + 1][i] * (1 - u) * v
                + z[j + 1][i + 1] * u * v)

    def eye(self, x: float, y: float, height: float = 1.6) -> list:
        return [x, y, round(self.ground(x, y) + height, 2)]

    def load_grid(self, folder) -> None:
        self._grid = json.loads((pathlib.Path(folder) / "terrain.json").read_text())["grid"]

    def place_at(self, asset: str, level: str, x: float, y: float, z: float = 0.0, angle: float = 0.0) -> str:
        """An entourage asset (standards/entourage) at a point, raised to `z` (metres above the level)."""
        guid = self.place(self.ent(asset), level, [x, y], angle=angle)
        if abs(z) > 0.005:
            self.t("elements.move", elements=[guid], dz=round(z, 3))
        return guid

    def context(self, folder, level: str = "Ground", layer: str = "C-CONTEXT", meshes=None, surfaces=None):
        """The generated context (tools/geo/context.py): terrain, the bay, meshes. Returns the GlobalIds."""
        folder = pathlib.Path(folder)
        made = {}
        surfaces = {"buildings": "Context", "roads": "Asphalt", "sidewalks": "Street paving", "squares": "Square paving",
                    "green": "Grass", "beach": "Sand", "rails": "Ballast", **(surfaces or {})}
        try:
            self.t("layers.create", name=layer)
        except ToolError:
            pass
        terrain = json.loads((folder / "terrain.json").read_text())
        self._grid = terrain["grid"]
        if terrain.get("water"):  # the bay at sea level: a 1.5 m slab whose top is 0.00 above sea
            state = self.bridge("materials_state")
            if "Sea 1500" not in {c["name"] for c in state.get("composites", [])}:
                mats = {m["name"] for m in state.get("materials", [])}
                srf = {x["name"] for x in state.get("surfaces", [])}
                spec = {"composites": [{"name": "Sea 1500", "type": "IfcSlabType",
                                        "layers": [{"material": "Sea water", "thickness": 1.5, "core": True}]}]}
                if "Sea water" not in mats:
                    spec["materials"] = [{"name": "Sea water", "category": "Other", "pattern": "Empty",
                                          "surface": "Bay" if "Bay" in srf else ""}]
                self.bridge("apply_materials", json.dumps(spec))
            made["water"] = [self.slab(level, p, type="Sea 1500", offset=round(-terrain["zero"] + 0.02, 3))
                             for p in terrain["water"]]
            self.t("elements.set_layer", elements=made["water"], layer=layer)
        for name in meshes or ("buildings", "roads", "sidewalks", "squares", "green", "beach", "rails"):
            path = folder / f"{name}.obj"
            if path.exists() and path.stat().st_size > 200:
                made[name] = self.mesh(level, path, f"Context {name}", surfaces.get(name), layer)
        return made

    # -- documentation

    def drawings(self):
        return {d["name"]: d for d in self.t("drawings.list")["drawings"]}

    def section(self, name, line, direction="left", scale=None, depth=None):
        before = set(self.drawings())
        self.t("drawings.create", kind="section", line=[list(p) for p in line], direction=direction)
        new = [n for n in self.drawings() if n not in before]
        self.t("drawings.rename", drawing=new[0], name=name)
        if scale:
            self.t("drawings.set_scale", drawing=name, scale=scale)
        if depth is not None:
            self.t("drawings.set_view", drawing=name, depth=depth)
        return name

    def elevation(self, name, line, direction="left", scale=None, depth=None):
        before = set(self.drawings())
        self.t("drawings.create", kind="elevation", line=[list(p) for p in line], direction=direction)
        new = [n for n in self.drawings() if n not in before]
        self.t("drawings.rename", drawing=new[0], name=name)
        if scale:
            self.t("drawings.set_scale", drawing=name, scale=scale)
        if depth is not None:
            self.t("drawings.set_view", drawing=name, depth=depth)
        return name

    def axo(self, name, look):
        before = set(self.drawings())
        self.t("drawings.create", kind="3d", direction=list(look), name=name)
        new = [n for n in self.drawings() if n not in before]
        return new[0] if new else name

    def hide_in(self, drawings, guids):
        for name in drawings:
            if guids:
                self.t("drawings.hide", drawing=name, elements=list(guids))

    def crop_world(self, drawing, corners, margin=8.0, annotations=True):
        """Crop a drawing to the box round world points [x, y, z] (metres), plus a margin in paper mm."""
        from kimbim import drawgen as G
        from kimbim import drawings as DR

        guid = self.drawings()[drawing]["guid"]
        self.t("drawings.set_view", drawing=drawing, crop=[0, 0, 0, 0])
        DR.set_drawing_timeout(DRAWING_TIMEOUT)
        for attempt in range(3):  # the drawing worker can stop on a heavy drawing; a new one usually succeeds
            t0 = time.time()
            raw = DR.raw_drawing(guid)
            print(f"[{self.slug}] {drawing}: {'ok' if raw.get('ok') else raw.get('error')} in {time.time() - t0:.0f} s",
                  flush=True)
            if raw.get("ok"):
                break
        to_paper = G.paper_mapping(raw["svg"]) if raw.get("ok") else None
        if to_paper is None:
            raise ToolError(f"no paper mapping for {drawing}")
        pts = [to_paper(*c) for c in corners]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        crop = [min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin]
        self.t("drawings.set_view", drawing=drawing, crop=crop)
        if annotations:
            self.t("drawings.annotation_crop", drawing=drawing, crop=crop)
        return crop

    def sheet(self, number, title, paper="A3", purpose=None, background=None):
        sheets = {s["number"]: s for s in self.t("sheets.list")["sheets"]}
        if number not in sheets:
            made = self.t("sheets.create", title=title, paper=paper)["number"]
            self.t("sheets.update", sheet=made, number=number, title=title, paper=paper,
                   **({"background": background} if background else {}))
        if purpose:
            self.t("sheets.set_purpose", sheet=number, purpose=purpose)
        return number

    def put(self, sheet, drawing, at, scale):
        placed = {v["drawing"] for sh in self.t("sheets.list")["sheets"] if sh["number"] == sheet for v in sh["views"]}
        if self.drawings()[drawing]["guid"] in placed:
            self.t("sheets.set_drawing", sheet=sheet, drawing=drawing, at=list(at), scale=scale)
        else:
            from kimbim import drawings as DR
            DR.set_drawing_timeout(PLACE_TIMEOUT)  # placing generates the cropped drawing again
            for attempt in range(3):  # the drawing worker can stop on a heavy drawing; a new one usually succeeds
                try:
                    self.t("sheets.place_drawing", sheet=sheet, drawing=drawing, at=list(at), scale=scale)
                    break
                except ToolError:
                    if attempt == 2:
                        raise

    def title_block(self, sheet, **fields):
        self.t("sheets.set_title_block", sheet=sheet, fields=fields)

    # -- outputs

    def snapshot(self, out, **args):
        out = pathlib.Path(out)
        out.parent.mkdir(parents=True, exist_ok=True)
        return self.t("snapshot.take", out=str(out), **args)

    def export_sheet(self, number, out):
        out = pathlib.Path(out)
        out.parent.mkdir(parents=True, exist_ok=True)
        return self.t("sheets.export", sheet=number, format="pdf", out=str(out))

    def export_drawing(self, name, out, fmt="svg"):
        out = pathlib.Path(out)
        out.parent.mkdir(parents=True, exist_ok=True)
        return self.t("drawings.export", drawing=name, format=fmt, out=str(out))

    def export_ifc(self, out):
        out = pathlib.Path(out)
        out.parent.mkdir(parents=True, exist_ok=True)
        from kimbim import documents as D

        r = json.loads(D.export_ifc(str(out)))
        if not r.get("ok"):
            raise ToolError(f"export_ifc: {r.get('error')}")
        return r

    def schedule(self, name):
        return self.t("schedules.get", schedule=name)

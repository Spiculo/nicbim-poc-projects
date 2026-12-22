"""Path-traced renders of a project, from its NicBim IFC export (decision P34).

    pixi run python tools/render/render.py projects/<slug> [view ...]

Reads projects/<slug>/render.json (the views, the sun and the release) and the release's IFC. Each IFC is turned into a
scene once (extract.py, in the NicBim environment) and kept beside the release in _work/. BLENDER, SAMPLES and SCALE
(1 is A3 at 150 dpi) override the defaults, so the same command makes quick drafts here and final pictures on a GPU
server.

render.json: release, ifc, angle, sun [azimuth, elevation], sky, views, and optional surfaces, clear, trees,
street_trees, sizes; "scenes" adds more IFC files with their own views (design options).
"""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = pathlib.Path(__file__).resolve().parent
ASSETS = pathlib.Path(os.environ.get("POC_DOWNLOADS", pathlib.Path.home() / "poc-downloads")) / "render"
BLENDER = os.environ.get("BLENDER") or str(pathlib.Path.home() / "poc-downloads/blender/Blender.app/Contents/MacOS/Blender")
CATALOGUE = ROOT / "standards" / "entourage" / "catalogue.json"


def scene_of(ifczip: pathlib.Path, work: pathlib.Path) -> pathlib.Path:
    out = work / f"{ifczip.stem}.npz"
    if out.exists() and out.stat().st_mtime > max(ifczip.stat().st_mtime, (HERE / "extract.py").stat().st_mtime):
        return out
    src = ifczip
    if ifczip.suffix == ".ifczip":
        with zipfile.ZipFile(ifczip) as z:
            name = next(n for n in z.namelist() if n.endswith(".ifc"))
            src = work / pathlib.Path(name).name
            src.write_bytes(z.read(name))
    subprocess.run([str(ROOT / "tools/nbkit/run"), str(HERE / "extract.py"), str(src), str(out), str(CATALOGUE)], check=True)
    if src != ifczip:
        src.unlink()
    return out


def main() -> None:
    project = pathlib.Path(sys.argv[1]).resolve()
    only = sys.argv[2:]
    cfg = json.loads((project / "render.json").read_text())
    release = project / "outputs" / os.environ.get("RELEASE", cfg["release"])
    work = release / "_work"
    work.mkdir(parents=True, exist_ok=True)
    scale = float(os.environ.get("SCALE", cfg.get("scale", 1)))
    for part in [cfg, *cfg.get("scenes", [])]:
        views = {k: v for k, v in part["views"].items() if not only or k in only}
        if not views:
            continue
        for v in views.values():
            if v.get("size"):
                v["size"] = [round(s * scale) for s in v["size"]]
        base = {k: v for k, v in cfg.items() if k not in ("views", "scenes", "release", "scale")}
        job = {**base, **{k: v for k, v in part.items() if k not in ("scenes", "release", "scale")}, "views": views,
               "scene": str(scene_of(release / "ifc" / part["ifc"], work)), "context": str(project / "site" / "context"),
               "assets": str(ASSETS), "out": str(release / "renders"), "size": [round(2480 * scale), round(1754 * scale)],
               "samples": int(os.environ.get("SAMPLES", cfg.get("samples", 160))),
               "sizes": {k: v["size"] for k, v in json.loads(CATALOGUE.read_text()).items()}}
        path = work / f"render-{pathlib.Path(part['ifc']).stem}.json"
        path.write_text(json.dumps(job))
        run = subprocess.Popen([BLENDER, "-b", "-noaudio", "--factory-startup", "-P", str(HERE / "scene.py"), "--", str(path)],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        bad = False
        for line in run.stdout:
            if line.startswith(("RENDER", "SCENE", "device", "model", "city", "far", "buildings", "haze", "street", "asset", "downlights", "grass", "Traceback",
                                "  File", "Error")) or "Error" in line or bad:
                print(line.rstrip(), flush=True)
                bad = bad or line.startswith("Traceback")
        if run.wait() or bad:
            raise SystemExit("render failed")


if __name__ == "__main__":
    main()

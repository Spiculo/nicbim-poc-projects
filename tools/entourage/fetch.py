"""Download the entourage sources listed in sources.json (decision P27).

Usage: pixi run python -I tools/entourage/fetch.py DOWNLOAD_DIR

Every source keeps its licence and author in DOWNLOAD_DIR/<id>/source.json. Only CC0 sources are used:
a Poly Pizza page that does not say "Public Domain (CC0)" is skipped.
"""
import json
import pathlib
import re
import sys
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
UA = {"User-Agent": "nicbim-poc-projects/1.0 (entourage fetch)"}


def get(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()


def polypizza(model_id: str) -> dict:
    page = get(f"https://poly.pizza/m/{model_id}").decode("utf-8", "replace")
    glb = re.search(r"https://static\.poly\.pizza/[0-9a-f-]+\.glb", page)
    title = re.search(r'"Title":"([^"]*)"', page)
    author = re.search(r'"Creator":\{"Username":"([^"]*)"', page)
    licence = "CC0-1.0" if "Public Domain (CC0)" in page else "other"
    return {"url": glb.group(0) if glb else "", "title": title.group(1) if title else model_id,
            "author": author.group(1) if author else "", "licence": licence,
            "page": f"https://poly.pizza/m/{model_id}"}


def polyhaven(asset: str) -> dict:
    files = json.loads(get(f"https://api.polyhaven.com/files/{asset}"))
    info = json.loads(get(f"https://api.polyhaven.com/info/{asset}"))
    gltf = files["gltf"]["1k"]["gltf"]
    return {"url": gltf["url"], "includes": {k: v["url"] for k, v in gltf.get("include", {}).items()},
            "title": info.get("name", asset), "author": ", ".join(info.get("authors", {})),
            "licence": "CC0-1.0", "page": f"https://polyhaven.com/a/{asset}"}


def kenney(path: str) -> dict:
    kit = path.split("/")[0]
    base = "https://raw.githubusercontent.com/shorepine/kenney/main/3d"
    includes = {}
    if kit in ("car", "watercraft", "train", "mini-market", "city-commercial", "mini-characters"):
        includes["Textures/colormap.png"] = f"{base}/{kit}/Textures/colormap.png"  # the kit's shared colour atlas
    return {"url": f"{base}/{path}", "includes": includes, "title": path,
            "author": "Kenney (kenney.nl)", "licence": "CC0-1.0", "page": f"https://kenney.nl/assets/{kit}-kit"}


def main(out: pathlib.Path) -> None:
    sources = json.loads((HERE / "sources.json").read_text())
    for sid, spec in sources.items():
        folder = out / sid
        meta = folder / "source.json"
        if meta.exists():
            continue
        try:
            if spec["from"] == "polypizza":
                info = polypizza(spec["id"])
            elif spec["from"] == "polyhaven":
                info = polyhaven(spec["id"])
            else:
                info = kenney(spec["id"])
        except Exception as ex:  # noqa: BLE001 - a dead link skips one source, not the run
            print("skip", sid, ex)
            continue
        if info["licence"] != "CC0-1.0" or not info["url"]:
            print("skip", sid, "licence", info["licence"])
            continue
        folder.mkdir(parents=True, exist_ok=True)
        name = info["url"].rsplit("/", 1)[1]
        (folder / name).write_bytes(get(info["url"]))
        for rel, url in info.get("includes", {}).items():
            target = folder / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(get(url))
        info["file"] = name
        meta.write_text(json.dumps(info, indent=2))
        print("ok", sid, info["title"], "|", info["author"])


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]))

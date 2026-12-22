"""Download the renderer's CC0 assets from Poly Haven: textures, plants, furniture and skies (all CC0).

    python3 -I tools/render/assets.py

They go to ~/poc-downloads/render (POC_DOWNLOADS overrides the folder), not into the repository. Each file is checked
against the MD5 the Poly Haven API gives.
"""
import concurrent.futures as cf
import hashlib
import json
import os
import pathlib
import urllib.request

OUT = pathlib.Path(os.environ.get("POC_DOWNLOADS", pathlib.Path.home() / "poc-downloads")) / "render"
API = "https://api.polyhaven.com/files/"
TEXTURES = ["granite_tile_04", "granite_tile_03", "large_grey_tiles", "square_concrete_pavers", "concrete_pavers_02",
            "rectangular_paving", "cobblestone_pavement", "asphalt_02", "clean_asphalt", "grass_ground", "leafy_grass",
            "sparse_grass", "concrete_wall_008", "concrete_floor_02", "concrete_wall_004", "brushed_concrete",
            "white_plaster_02", "white_stucco", "plastered_wall_04", "yellow_plaster", "brick_wall_006", "red_brick",
            "brick_wall_10", "factory_brick", "wood_floor_deck", "oak_wood_planks", "wood_floor", "weathered_planks",
            "herringbone_parquet", "coast_sand_01", "damp_beach_sand", "marble_01", "terrazzo_tiles", "gravel_stones",
            "corrugated_iron_02", "clay_roof_tiles_02", "roof_slates_02", "fabric_pattern_07", "rubber_tiles",
            "gravel_concrete_03", "bark_platanus", "palm_tree_bark", "rock_wall_10", "granite_wall", "long_white_tiles"]
MODELS = {"jacaranda_tree": "1k", "tree_small_02": "1k", "shrub_02": "1k", "shrub_03": "1k",
          "shrub_04": "1k", "fern_02": "1k", "grass_bermuda_01": "1k", "potted_plant_01": "1k", "potted_plant_04": "1k",
          "pachira_aquatica_01": "1k", "searsia_lucida": "1k", "coast_rocks_02": "1k", "ArmChair_01": "1k",
          "mid_century_lounge_chair": "1k", "modern_arm_chair_01": "1k", "sofa_02": "1k", "sofa_03": "1k",
          "dining_chair_02": "1k", "WoodenTable_01": "1k", "round_wooden_table_01": "1k", "wooden_table_02": "1k",
          "coffee_table_round_01": "1k", "modern_coffee_table_01": "1k", "metal_stool_02": "1k", "bar_chair_round_01": "1k",
          "outdoor_table_chair_set_01": "1k", "SchoolChair_01": "1k", "SchoolDesk_01": "1k", "wooden_bookshelf_worn": "1k",
          "book_encyclopedia_set_01": "1k", "modern_ceiling_lamp_01": "1k", "hanging_industrial_lamp": "1k",
          "Ottoman_01": "1k", "side_table_01": "1k", "wooden_picnic_table": "1k", "folding_wooden_stool": "1k",
          "vintage_day_bed": "1k", "GothicBed_01": "1k", "metal_trash_can": "1k"}
SKIES = {"kloofendal_48d_partly_cloudy_puresky": "4k", "qwantani_afternoon_puresky": "4k", "evening_road_01_puresky": "4k"}


def get(url, path, md5=None):
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "asset-fetch/1.0"})
    data = urllib.request.urlopen(req, timeout=180).read()
    if md5 and hashlib.md5(data).hexdigest() != md5:
        raise OSError(f"checksum: {url}")
    path.write_bytes(data)


def files(name):
    req = urllib.request.Request(API + name, headers={"User-Agent": "asset-fetch/1.0"})
    return json.loads(urllib.request.urlopen(req, timeout=60).read())


def texture(name):
    d = files(name)
    for key, short in (("Diffuse", "diff"), ("nor_gl", "nor"), ("Rough", "rough")):
        if key in d:
            f = d[key]["2k"]["jpg"]
            get(f["url"], OUT / "textures" / f"{name}_{short}.jpg", f["md5"])
    return name


def model(name, res):
    d = files(name)["blend"][res]["blend"]
    get(d["url"], OUT / "models" / name / f"{name}.blend", d["md5"])
    for rel, f in d.get("include", {}).items():
        get(f["url"], OUT / "models" / name / rel, f["md5"])
    return name


def sky(name, res):
    d = files(name)["hdri"][res]["hdr"]
    get(d["url"], OUT / "skies" / f"{name}.hdr", d["md5"])
    return name


if __name__ == "__main__":
    jobs = [(texture, (t,)) for t in TEXTURES] + [(model, a) for a in MODELS.items()] + [(sky, a) for a in SKIES.items()]
    with cf.ThreadPoolExecutor(8) as pool:
        runs = {pool.submit(f, *a): a[0] for f, a in jobs}
        for r in cf.as_completed(runs):
            try:
                r.result()
            except Exception as ex:  # noqa: BLE001 - one missing asset must not stop the others
                print("missing", runs[r], str(ex)[:100])
    print("done", sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file()) // 1_000_000, "MB")

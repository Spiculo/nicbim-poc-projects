"""Path-traced renders of a NicBim model, in Blender (Cycles). Run by tools/render/render.py:

    Blender -b --factory-startup -P tools/render/scene.py -- job.json

The model stays the source: every wall, slab, window and object comes from the project's IFC export (extract.py). This
script gives it real materials (by the name of its NicBim surface), sun and sky, the measured city round it, and swaps
the light entourage types for better ones (PROXIES). It never shows people (decision P34).

job.json: scene (npz from extract.py), context (site/context), out, sun [azimuth, elevation], sky, angle (the design
grid's rotation in degrees), size, samples, views {name: {eye, target, fov, interior, exposure, cut, hide, only,
shift, lights}}, trees (asset per tag), surfaces (extra rules).
"""
import json
import math
import pathlib
import random
import sys
import time

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import kit  # noqa: E402

JOB = json.loads(pathlib.Path(sys.argv[sys.argv.index("--") + 1]).read_text())
ASSETS = pathlib.Path(JOB["assets"])
ROT = Matrix.Rotation(-math.radians(JOB.get("angle", 0.0)), 4, "Z")      # the design grid lies along the world axes
rnd = random.Random(7)


# ---------------------------------------------------------------- set-up

def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "METAL", "HIP"):       # the same script runs on a GPU server
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
        except TypeError:
            continue
        found = [d for d in prefs.devices if d.type == kind]
        if found:
            for d in prefs.devices:
                d.use = d.type == kind
            s.cycles.device = "GPU"
            print("device", kind, [d.name for d in found], flush=True)
            break
    c = s.cycles
    c.samples = JOB.get("samples", 128)
    c.use_adaptive_sampling = True
    c.adaptive_threshold = JOB.get("noise", 0.03)
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 8, 4, 4, 6, 24
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 6.0
    s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y = JOB["size"]
    s.render.image_settings.file_format = "JPEG"
    s.render.image_settings.quality = 93
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.view_settings.use_white_balance = True
    s.view_settings.white_balance_temperature = JOB.get("kelvin", 7200)
    return s


# ---------------------------------------------------------------- materials

IMAGES = {}


def image(name, colour=True):
    path = ASSETS / "textures" / f"{name}.jpg"
    if not path.exists():
        return None
    if path not in IMAGES:
        im = bpy.data.images.load(str(path))
        if not colour:
            im.colorspace_settings.name = "Non-Color"
        IMAGES[path] = im
        if colour:                                        # its mean colour, to tint it to the model's own colour
            px = np.empty(len(im.pixels), np.float32)
            im.pixels.foreach_get(px)
            im["mean"] = [float(v) for v in px.reshape(-1, 4)[::97, :3].mean(0)]
    return IMAGES[path]


def srgb(c):
    return tuple((v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in c)


def principled(name, colour, rough=.6, metal=0.0, coat=0.0, emit=0.0, spec=.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*colour[:3], 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Specular IOR Level"].default_value = spec
    if emit:
        b.inputs["Emission Color"].default_value = (*colour[:3], 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def textured(name, tex, size, colour=None, tint=1.0, bump=.6, rough=None, uv=False):
    """A surface with a photographed texture, `size` metres across, laid by box projection on world positions.
    With a colour, the texture keeps its grain and takes the model's own colour."""
    m = principled(name, colour or (.5, .5, .5), .7 if rough is None else rough)
    nt = m.node_tree
    N, L, b = nt.nodes, nt.links, nt.nodes["Principled BSDF"]
    diff = image(f"{tex}_diff")
    if diff is None:
        return m
    geo = N.new("ShaderNodeNewGeometry")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / size,) * 3
    L.new(geo.outputs["Position"], mp.inputs["Vector"])

    def tx(im):
        t = N.new("ShaderNodeTexImage")
        t.image, t.projection, t.projection_blend = im, "BOX", .05
        L.new(mp.outputs["Vector"], t.inputs["Vector"])
        return t
    d = tx(diff)
    if colour is not None and tint > 0:
        mean = [max(.02, v) for v in diff["mean"]]
        mean = srgb(mean)
        k = N.new("ShaderNodeMix")
        k.data_type, k.blend_type = "RGBA", "MULTIPLY"
        k.inputs["Factor"].default_value = 1
        k.inputs["B"].default_value = (*[(1 - tint) + tint * min(4.0, c / v) for c, v in zip(colour, mean)], 1)
        k.clamp_result = False
        L.new(d.outputs["Color"], k.inputs["A"])
        # large soft patches: no real surface has one flat colour
        noise = N.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = .35
        noise.inputs["Detail"].default_value = 5
        L.new(geo.outputs["Position"], noise.inputs["Vector"])
        ramp = N.new("ShaderNodeMapRange")
        ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = .90, 1.08
        L.new(noise.outputs["Fac"], ramp.inputs["Value"])
        q = N.new("ShaderNodeMix")
        q.data_type, q.blend_type = "RGBA", "MULTIPLY"
        q.inputs["Factor"].default_value = 1
        L.new(k.outputs["Result"], q.inputs["A"])
        L.new(ramp.outputs["Result"], q.inputs["B"])
        L.new(q.outputs["Result"], b.inputs["Base Color"])
    else:
        L.new(d.outputs["Color"], b.inputs["Base Color"])
    r = image(f"{tex}_rough", False)
    if r and rough is None:
        L.new(tx(r).outputs["Color"], b.inputs["Roughness"])
    if bump:                                              # box projection has no tangents: bump from the brightness
        bw, bp = N.new("ShaderNodeRGBToBW"), N.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = .008
        L.new(d.outputs["Color"], bw.inputs["Color"])
        L.new(bw.outputs["Val"], bp.inputs["Height"])
        L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def glass(name, tint=(.93, .97, .96), reflect=1.0):
    """Thin window glass: clear for light and shadows, reflecting more at a low angle. No refraction, so it is fast."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.remove(N["Principled BSDF"])
    fr, tr, gl, mx = (N.new("ShaderNodeFresnel"), N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeBsdfGlossy"),
                      N.new("ShaderNodeMixShader"))
    # from behind a face the node takes the pane for a solid block of glass and mirrors everything past 43 degrees: turn it back
    geo, turn = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeMath")
    turn.operation = "MULTIPLY_ADD"
    turn.inputs[1].default_value, turn.inputs[2].default_value = 1 / 1.45 - 1.45, 1.45
    L.new(geo.outputs["Backfacing"], turn.inputs[0])
    L.new(turn.outputs[0], fr.inputs["IOR"])
    tr.inputs["Color"].default_value = (*tint, 1)
    gl.inputs["Roughness"].default_value = .01
    gl.inputs["Color"].default_value = (reflect,) * 3 + (1,)
    L.new(fr.outputs["Fac"], mx.inputs[0])
    L.new(tr.outputs[0], mx.inputs[1])
    L.new(gl.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N["Material Output"].inputs["Surface"])
    return m


def water(name, colour, wave=1.0, strength=.25):
    m = principled(name, colour, .04, spec=.7)
    N, L, b = m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]
    geo, bp = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeBump")
    a, c, add = N.new("ShaderNodeTexNoise"), N.new("ShaderNodeTexNoise"), N.new("ShaderNodeMath")
    a.inputs["Scale"].default_value, c.inputs["Scale"].default_value = .45 / wave, 3.2 / wave
    a.inputs["Detail"].default_value = c.inputs["Detail"].default_value = 4
    for t in (a, c):
        L.new(geo.outputs["Position"], t.inputs["Vector"])
    add.inputs[1].default_value = .3
    add.operation = "MULTIPLY_ADD"
    L.new(c.outputs["Fac"], add.inputs[0])
    L.new(a.outputs["Fac"], add.inputs[2])
    L.new(add.outputs[0], bp.inputs["Height"])
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = strength, .12
    L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def leafy(name, colour, rough=.55, var=.35):
    """Leaves: light passes through them, and every plant has a slightly different green."""
    m = principled(name, colour, rough, spec=.3)
    N, L, b = m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]
    info, hsv = N.new("ShaderNodeObjectInfo"), N.new("ShaderNodeHueSaturation")
    rng = N.new("ShaderNodeMapRange")
    rng.inputs["To Min"].default_value, rng.inputs["To Max"].default_value = 1 - var, 1 + var * .6
    L.new(info.outputs["Random"], rng.inputs["Value"])
    L.new(rng.outputs["Result"], hsv.inputs["Value"])
    hsv.inputs["Color"].default_value = (*colour, 1)
    L.new(hsv.outputs["Color"], b.inputs["Base Color"])
    tl, mx = N.new("ShaderNodeBsdfTranslucent"), N.new("ShaderNodeMixShader")
    L.new(hsv.outputs["Color"], tl.inputs["Color"])
    mx.inputs[0].default_value = .35
    L.new(b.outputs[0], mx.inputs[1])
    L.new(tl.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N["Material Output"].inputs["Surface"])
    return m


# NicBim surface name -> how it is rendered: (words, texture, size in metres, keeps the model's colour 0-1, bump, roughness)
RULES = [
    (("granite paving", "pale granite", "square paving"), "granite_tile_04", 2.4, .85, .3, None),
    (("warm paving", "street paving", "platform stone"), "square_concrete_pavers", 2.0, .8, .5, None),
    (("lime stone", "stucco"), "plastered_wall_04", 3.0, 1.0, .2, .85),
    (("granite wall", "old stone", "stone wall"), "granite_wall", 3.0, .9, .3, None),
    (("fountain stone", "stone", "granite"), "granite_tile_03", 1.8, .95, .15, None),
    (("marble",), "marble_01", 2.0, .7, 0, .18),
    (("terrazzo",), "terrazzo_tiles", 1.6, .8, 0, .25),
    (("slate",), "roof_slates_02", 2.0, .8, .6, None),
    (("roof tiles",), "clay_roof_tiles_02", 2.0, .7, .8, None),
    (("exposed concrete", "light concrete", "concrete", "screed", "block"), "concrete_wall_008", 3.0, .85, .25, None),
    (("brick",), "brick_wall_006", 1.8, .7, .8, None),
    (("lime render", "stucco", "plaster", "render", "faded ochre", "gypsum", "paint", "generic", "sun yellow", "sunset",
      "neptune blue", "cover blue", "night blue", "ceibo red", "boom yellow", "river mist", "salvo ochre"),
     "plastered_wall_04", 3.0, 1.0, .12, .75),
    (("oak", "parquet"), "oak_wood_planks", 1.6, .55, .15, .45),
    (("timber deck", "weathered timber"), "wood_floor_deck", 1.8, .6, .7, None),
    (("timber",), "oak_wood_planks", 1.8, .65, .2, .5),
    (("lawn", "grass", "planting", "garden green", "ground cover", "palm green"), "leafy_grass", 3.0, 0, .8, .95),
    (("ground", "soil"), "sparse_grass", 4.0, 0, .8, .95),
    (("asphalt",), "asphalt_02", 3.5, .3, .5, None),
    (("ballast", "gabion", "gravel"), "gravel_stones", 2.0, .4, 1.0, None),
    (("reeds",), "damp_beach_sand", 3.0, 1.0, .4, .45),    # the mud between the reeds
    (("wet sand",), "damp_beach_sand", 3.0, .6, .4, None),
    (("sand",), "coast_sand_01", 3.0, .6, .5, None),
    (("rubber", "court", "play surface"), "rubber_tiles", 1.5, 1.0, .15, .85),
    (("ceramic", "tile", "porcelain"), "long_white_tiles", 1.2, 1.0, .2, .2),
    (("fabric", "canvas", "linen", "awning"), "fabric_pattern_07", .5, 1.0, .3, .9),
]
METALS = ("steel", "iron", "zinc", "aluminium", "bronze", "grille", "metal")
MATS = {}


def material(key):
    if key in MATS:
        return MATS[key]
    name, rgb, tr = key.split("|")
    c = srgb([float(v) for v in rgb.split(",")])
    n = name.lower()
    tr = float(tr)
    extra = JOB.get("surfaces", {}).get(name)
    if extra:
        m = principled(name, srgb(extra["colour"]) if "colour" in extra else c, extra.get("rough", .6), extra.get("metal", 0)) \
            if "texture" not in extra else textured(name, extra["texture"], extra.get("size", 2),
                                                    srgb(extra["colour"]) if "colour" in extra else c, extra.get("tint", .8),
                                                    extra.get("bump", .3), extra.get("rough"))
    elif n == "ceiling white":
        m = principled(name, (.84, .83, .81), .95, spec=.2)
    elif "water" in n or n == "bay" or n == "sea":
        m = water(name, (.085, .072, .045) if n == "bay" or "sea" in n else (.02, .10, .11), 2.5 if n == "bay" else .35,
                  .35 if n == "bay" else .10)
    elif "glass" in n or tr > .35:
        m = glass(name, (.55, .62, .62) if "tint" in n else (.92, .97, .95))
    elif any(w in n for w in METALS):
        bronze = "bronze" in n
        raw = "bronze" in n or "zinc" in n or "alumin" in n
        m = principled(name, (.13, .10, .06) if bronze else c, .38 if raw else .42, .9 if raw else .15)
    elif n.startswith("#"):
        m = principled(name, c, .55)
    else:
        for words, tex, size, tint, bump, rough in RULES:
            if any(w in n for w in words):
                if n == "reeds":
                    c = (.050, .052, .028)
                elif "planting" in n:                       # ground cover: darker than a lawn
                    c, tint = (.045, .080, .022), 1.0
                elif tex == "leafy_grass":                  # the photographed grass is dry: a watered lawn, the colour of the blades
                    c, tint = (.082, .130, .032), 1.0
                m = textured(name, tex, size, c, tint, bump, rough)
                if tex == "leafy_grass":  # leaves do not mirror the sky at a low angle
                    m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.0
                break
        else:
            m = principled(name, c, .7)
    if n == "ground":                                     # the terrain, under and beyond the streets
        if JOB.get("ground"):                             # a paved place: no soil where a coarse terrain cuts through a street
            m = textured(name, JOB["ground"], 5.0, None, 0, .5)
        photo(m)
    MATS[key] = m
    return m


def kit_materials():
    P = principled
    M = {
        "palm trunk": textured("palm trunk", "palm_tree_bark", 1.0, (.20, .16, .12), .6, 1.0), "palm stem": P("palm stem", (.16, .18, .05), .6),
        "palm leaf": leafy("palm leaf", (.055, .105, .028)), "palm dry": P("palm dry", (.26, .18, .09), .8),
        "car glass": P("car glass", (.012, .014, .016), .05, spec=.8), "tyre": P("tyre", (.012, .012, .012), .8),
        "rim": P("rim", (.55, .55, .56), .3, .9), "headlight": P("headlight", (.8, .8, .8), .1, coat=1),
        "tail light": P("tail light", (.32, .01, .01), .2, coat=1), "lamp metal": P("lamp metal", (.035, .037, .037), .45, .4),
        "lamp light": P("lamp light", (1.0, .80, .55), .4, emit=1.2), "bench wood": textured("bench wood", "wood_floor_deck", 1.2, (.30, .17, .08), .8, .3),
        "chair metal": P("chair metal", (.05, .05, .05), .4, .5), "chair wood": textured("chair wood", "oak_wood_planks", 1.4, (.42, .27, .14), .85, .1, .45),
        "chair paint": P("chair paint", srgb((.36, .52, .45)), .5), "table top": textured("table top", "oak_wood_planks", 1.6, (.50, .35, .20), .8, .1, .4),
        "table white": P("table white", (.75, .74, .71), .35), "sofa cloth": textured("sofa cloth", "fabric_pattern_07", .35, (.33, .31, .28), 1, .4, .95),
        "sofa cloth 2": textured("sofa cloth 2", "fabric_pattern_07", .35, (.10, .16, .16), 1, .4, .95),
        "bed wood": textured("bed wood", "oak_wood_planks", 1.4, (.36, .23, .12), .85, .1, .5), "linen": textured("linen", "fabric_pattern_07", .4, (.78, .76, .72), 1, .25, .95),
        "throw": textured("throw", "fabric_pattern_07", .3, (.30, .24, .17), 1, .5, .95), "cabinet": P("cabinet", (.62, .60, .55), .45),
        "counter": P("counter", (.20, .19, .18), .25), "canvas": textured("canvas", "fabric_pattern_07", .4, (.74, .68, .56), 1, .15, .9),
        "grass blade": leafy("grass blade", (.095, .16, .035), .6, .3), "reed": leafy("reed", (.20, .22, .08), .7),
        "porcelain": P("porcelain", (.80, .80, .79), .12, coat=.5),
    }
    for k, c in enumerate([(.30, .05, .04), (.05, .12, .22), (.50, .42, .28), (.08, .16, .10), (.62, .58, .50), (.09, .08, .08)]):
        M[f"book {k}"] = P(f"book {k}", c, .7)
    for k, c in enumerate([(.62, .62, .62), (.30, .31, .32), (.03, .03, .035), (.78, .78, .77), (.22, .03, .03), (.05, .09, .17)]):
        M[f"paint {k}"] = P(f"paint {k}", c, .3, .35, coat=1)
    M["paint taxi"] = P("paint taxi", (.80, .80, .78), .3, .1, coat=1)
    return M


# ---------------------------------------------------------------- objects

def collection(name, hidden=False):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def link(me, matrix, col, name=None):
    o = bpy.data.objects.new(name or me.name, me)
    o.matrix_world = matrix
    col.objects.link(o)
    return o


ASSET = {}


def asset(name):
    """A Poly Haven model as one mesh, standing on z = 0, centred; returns (mesh, size)."""
    if name in ASSET:
        return ASSET[name]
    path = ASSETS / "models" / name / f"{name}.blend"
    if not path.exists():
        ASSET[name] = None
        return None
    with bpy.data.libraries.load(str(path)) as (src, dst):
        dst.objects = list(src.objects)
    tmp = collection(f"load {name}")
    obs = [o for o in dst.objects if o is not None and o.type == "MESH"]
    lod = [o for o in obs if "LOD0" in o.name] or [o for o in obs if "LOD" not in o.name] or obs
    if name in ("jacaranda_tree", "island_tree_02", "tree_small_02", "searsia_lucida") or len(lod) > 1 and name.startswith(("shrub", "grass", "fern", "coast")):
        lod = sorted(lod, key=lambda o: -len(o.data.vertices))[:1] if name.startswith(("shrub", "grass", "fern", "coast")) else lod
    for o in lod:
        tmp.objects.link(o)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    import bmesh
    bm = bmesh.new()
    mats, idx = [], {}
    for o in lod:
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        me.transform(o.matrix_world)
        base = {}
        for k, m in enumerate(o.data.materials):
            if m not in idx:
                idx[m] = len(mats)
                mats.append(m)
            base[k] = idx[m]
        ids = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get("material_index", ids)
        me.polygons.foreach_set("material_index", np.array([base.get(int(i), 0) for i in range(max(ids.max(initial=0) + 1, 1))], np.int32)[ids])
        bm.from_mesh(me)
        ev.to_mesh_clear()
    out = bpy.data.meshes.new(name)
    bm.to_mesh(out)
    bm.free()
    for m in mats:
        out.materials.append(m)
    co = np.empty(len(out.vertices) * 3, np.float32)
    out.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    lo, hi = co.min(0), co.max(0)
    co -= np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]], np.float32)
    if name.endswith(("tree", "tree_02", "small_02")):    # a tree stands on its trunk, not on its crown's middle
        low = co[co[:, 2] < .04 * (hi[2] - lo[2])]
        co[:, :2] -= low[:, :2].mean(0)
        tall = float(hi[2] - lo[2])
        co[:, 2] -= .022 * tall                          # the foot of the trunk is in the ground
    out.vertices.foreach_set("co", co.ravel())
    out.update()
    for o in lod:
        tmp.objects.unlink(o)
    bpy.context.scene.collection.children.unlink(tmp)
    ASSET[name] = (out, hi - lo)
    print("asset", name, [round(float(v), 2) for v in hi - lo], len(out.polygons), "faces", flush=True)
    return ASSET[name]


def proxies(M):
    """Entourage tag -> list of (mesh, scale vector or None, extra turn in degrees)."""
    P = {}

    def ph(name, height, turn=0.0, lift=0.0):
        a = asset(name)
        if a is None:
            return None
        k = height / float(a[1][2])
        return (a[0], Vector((k, k, k)), turn)

    def one(*items):
        return [i for i in items if i]
    trees = JOB.get("trees", {})
    size = JOB["sizes"]
    for tag, spec in {"plane_tree_1": ("jacaranda_tree", 11), "plane_tree_2": ("tree_small_02", 10), "plane_tree_3": ("jacaranda_tree", 12.5),
                      "jacaranda_1": ("jacaranda_tree", 8.6), "jacaranda_2": ("jacaranda_tree", 7.8), "ceibo_1": ("tree_small_02", 6.2),
                      "ceibo_2": ("tree_small_02", 5.6), "ash_1": ("tree_small_02", 9), "ash_2": ("jacaranda_tree", 8.4),
                      "ash_3": ("tree_small_02", 9.8), "young_tree": ("tree_small_02", 5.0), "poplar": ("jacaranda_tree", 12),
                      "pine_1": ("jacaranda_tree", 11), "pine_2": ("tree_small_02", 10), "pine_3": ("jacaranda_tree", 10.5),
                      "bush_round": ("shrub_03", 1.2), "bush_flowers": ("shrub_02", 1.1), "bush_large": ("shrub_04", 1.6),
                      "potted_plant": ("pachira_aquatica_01", 1.25), "flowers_2": ("fern_02", .5), "grass_tuft": ("shrub_03", .55)}.items():
        name, h = trees.get(tag, spec)
        P[tag] = one(ph(name, h))
    palms = {"palm_tall": (14.5, 2.1, 46, .17, .35), "palm_1": (9.5, 3.6, 78, .33, .45), "palm_2": (8.0, 3.4, 74, .33, .45)}
    for tag, (h, fr, n, tk, st) in palms.items():
        P[tag] = [(kit.palm(f"{tag} {k}", M, h * (.92 + .08 * k), fr, n, 11 + k, tk, st), None, 0) for k in range(3)]
    paints = [M[f"paint {k}"] for k in range(6)]
    for tag, kind in {"sedan": "sedan", "suv": "suv", "hatchback_sports": "hatch", "suv_luxury": "suv", "van": "van", "delivery": "van", "truck": "van"}.items():
        P[tag] = [(kit.car(f"{tag} {k}", M, p, kind), None, 0) for k, p in enumerate(paints[:5] if kind != "van" else paints[3:4])]
    P["taxi"] = [(kit.car("taxi", M, M["paint taxi"], "sedan"), None, 0)]
    P["street_lamp_01"] = P["street_lamp_02"] = P["column_lamp"] = [(kit.lamp("lamp", M), None, 0)]
    P["park_bench"] = P["park_benchcushion"] = [(kit.bench("seat", M, 1.5), None, 0)]
    P["painted_wooden_bench"] = P["timber_bench"] = [(kit.bench("bench", M, 1.8), None, 0)]
    P["chair"] = [(kit.chair("chair", M), None, 0)]
    P["chairCushion"] = [(kit.chair("chair cushion", M, "sofa cloth 2"), None, 0)]
    P["chairModernCushion"] = [(kit.chair("chair paint", M, "chair paint", True), None, 0)]
    P["chairDesk"] = [(kit.chair("chair desk", M, "sofa cloth 2", True, .92), None, 0)]
    P["table"] = [(kit.table("table", M, 1.8, .9), None, 0)]
    P["tableCross"] = [(kit.table("table long", M, 2.2, .95), None, 0)]
    P["tableRound"] = [(kit.table("table round", M, .8, .8, .74, True, "table white"), None, 0)]
    P["tableCoffee"] = [(kit.table("table coffee", M, 1.1, .6, .38), None, 0)]
    P["sideTable"] = [(kit.table("table side", M, .55, .4, .5), None, 0)]
    P["desk"] = [(kit.desk("desk", M, 1.4, .7), None, 0)]
    P["loungeSofa"] = [(kit.sofa("sofa", M, 2.1, .88), None, 0)]
    P["loungeSofaLong"] = P["loungeSofaCorner"] = [(kit.sofa("sofa long", M, 2.6, .95), None, 0)]
    P["loungeDesignSofa"] = [(kit.sofa("sofa 2", M, 2.0, .82, "sofa cloth 2"), None, 0)]
    P["loungeChair"] = [(kit.sofa("armchair", M, .86, .80, "sofa cloth 2"), None, 0)]
    P["loungeDesignChair"] = [(kit.sofa("armchair 2", M, .84, .80), None, 0)]
    P["bedDouble"] = [(kit.bed("bed", M, 1.6, 2.05), None, 0)]
    P["bedSingle"] = [(kit.bed("bed single", M, .95, 2.0), None, 0)]
    P["bookcaseOpen"] = [(kit.shelf(f"bookcase {k}", M, .9, .32, 2.0, True, 3 + k), None, 0) for k in range(3)]
    P["wooden_bookshelf_worn"] = [(kit.shelf(f"library shelf {k}", M, 1.38, .36, 2.1, True, 9 + k), None, 0) for k in range(3)]
    P["steel_frame_shelves_01"] = [(kit.shelf("stores shelf", M, 1.0, .45, 2.0, False), None, 0)]
    P["bookcaseClosedWide"] = [(kit.cabinet("wide cabinet", M, 2.0, .55, 2.0, 4, "cabinet"), None, 0)]
    P["kitchenCabinet"] = P["kitchenSink"] = [(kit.cabinet("base unit", M, .6, .6, .9, 1), None, 0)]
    P["kitchenBar"] = [(kit.cabinet("kitchen island", M, 1.8, .85, .92, 3), None, 0)]
    P["cabinetTelevision"] = [(kit.cabinet("low cabinet", M, 1.6, .45, .5, 3, "table top"), None, 0)]
    P["stoolBar"] = [(kit.stool("stool", M), None, 0)]
    P["detail_parasol_a"] = P["detail_parasol_b"] = [(kit.parasol("parasol", M), None, 0)]
    P["reeds"] = [(kit.reeds(f"reeds {k}", M, k), None, 0) for k in range(3)]
    # the library's rule: at angle 0 an object has its back to +y; these kit parts are drawn with their back to -y
    for tag in ("chair", "chairCushion", "chairModernCushion", "chairDesk", "loungeSofa", "loungeSofaLong", "loungeSofaCorner",
                "loungeDesignSofa", "loungeChair", "loungeDesignChair", "bookcaseOpen", "wooden_bookshelf_worn", "steel_frame_shelves_01",
                "bookcaseClosedWide", "kitchenCabinet", "kitchenSink", "kitchenBar", "cabinetTelevision", "park_bench", "park_benchcushion",
                "painted_wooden_bench", "timber_bench"):
        if tag in P:
            P[tag] = [(m, s, 180) for m, s, _ in P[tag]]
    for tag, turn in JOB.get("turns", {}).items():
        if tag in P:
            P[tag] = [(m, s, turn) for m, s, _ in P[tag]]
    assert size is not None
    return {k: v for k, v in P.items() if v}


def box_mesh(boxes):
    v, f = [], []
    for (x0, y0, z0, x1, y1, z1) in boxes:
        n = len(v)
        v += [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        for a, b, c, d in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            f += [(n + a, n + b, n + c), (n + a, n + c, n + d)]
    return v, f


def joinery(v, ids, mats, cls, name):
    """A window or a glazed door drawn as a joiner makes it: a frame, leaves of about 0.8 m, a transom over tall ones.
    NicBim draws one fixed pane, and closes some frames completely (finding F38), so both are drawn again from the size."""
    lo, hi = v.min(0), v.max(0)
    w, h = float(hi[0] - lo[0]), float(hi[2] - lo[2])
    solid = [i for i in ids.tolist() if "glass" not in mats[i].lower()]
    frame = max(set(solid), key=solid.count) if solid else int(ids[0])
    pane = next((i for i, m in enumerate(mats) if m.lower().startswith("clear glass|")), None)
    if pane is None:
        mats.append("Clear glass|0.85,0.92,0.90|0.60")
        pane = len(mats) - 1
    door = cls == "IfcDoor"
    ym = float(lo[1] + hi[1]) / 2 if door or hi[1] - lo[1] < .3 else float(lo[1]) + .09
    fr, sash = (.055, .07) if w > .7 else (.04, .045)
    x0, x1, z0, z1 = float(lo[0]), float(hi[0]), float(lo[2]), float(hi[2])
    B = [(x0, ym - .05, z0, x0 + fr, ym + .05, z1), (x1 - fr, ym - .05, z0, x1, ym + .05, z1), (x0, ym - .05, z1 - fr, x1, ym + .05, z1)]
    if not door:
        B.append((x0, ym - .05, z0, x1, ym + .05, z0 + fr))
    G = []
    n = 1 if w < 1.0 else max(2, round((w - 2 * fr) / .85))
    if not door and w > 2.4:
        n = max(2, round(w / 1.35))
    top = z1 - fr
    head = z0 + (2.15 if door else min(.76 * h, 2.4)) if h > 2.35 else top
    if head < top - .25:
        B.append((x0 + fr, ym - .045, head, x1 - fr, ym + .045, head + .06))
    base = z0 + (0 if door else fr)
    step = (w - 2 * fr) / n
    for k in range(n):
        a, b = x0 + fr + k * step, x0 + fr + (k + 1) * step
        low = sash * (2.4 if door or h > 2.35 else 1)
        B += [(a, ym - .03, base, a + sash, ym + .03, head), (b - sash, ym - .03, base, b, ym + .03, head),
              (a, ym - .03, base, b, ym + .03, base + low), (a, ym - .03, head - sash, b, ym + .03, head)]
        G.append((a + sash, ym - .006, base + low, b - sash, ym + .006, head - sash))
        if head < top - .25:
            B += [(a, ym - .03, head + .06, a + .04, ym + .03, top), (b - .04, ym - .03, head + .06, b, ym + .03, top),
                  (a, ym - .03, top - .04, b, ym + .03, top)]
            G.append((a + .04, ym - .006, head + .06, b - .04, ym + .006, top - .04))
    vb, fb = box_mesh(B)
    vg, fg = box_mesh(G)
    fg = [tuple(i + len(vb) for i in t) for t in fg]
    return np.array(vb + vg, np.float32), np.array(fb + fg, np.int32), np.array([frame] * len(fb) + [pane] * len(fg), np.int32)


BEDS = []                                                 # and of the planted beds, for low plants
LAWN = []                                                 # world triangles of the lawns, for grass near a camera
PORCELAIN = {"toilet", "bathroomSink", "shower", "bathtub", "washer"}


def model(M):
    """The IFC elements. Returns [(object, info)] so views can cut or hide."""
    z = np.load(JOB["scene"])
    info = json.loads(str(z["info"]))
    mats = json.loads(str(z["materials"]))
    P = proxies(M)
    V, F, MI, vo, fo = z["v"], z["f"], z["m"], z["vo"], z["fo"]
    col, items, shared = collection("model"), [], {}
    names = [m.split("|")[0].lower() for m in mats]
    for k, (mi, matrix, inf) in enumerate(zip(z["mesh"], z["matrix"], info)):
        guid, cls, name, storey, status, tag, typ, face = inf
        if name.startswith("Context ") or status.upper() == "DEMOLISH" and not JOB.get("demolished"):
            continue
        w = ROT @ Matrix(matrix.tolist())
        if tag in P:
            me, scale, turn = P[tag][k % len(P[tag])]
            size = JOB["sizes"].get(tag)
            loc = w.to_translation()
            q = w.to_3x3().normalized().to_4x4()
            m = Matrix.Translation(loc) @ q @ Matrix.Rotation(math.radians(turn), 4, "Z")
            if scale:
                m = m @ Matrix.Diagonal((*scale, 1))
            if tag.startswith(("plane", "jaca", "ceibo", "ash", "pine", "poplar", "young", "bush")):
                r = random.Random(k)
                m = m @ Matrix.Rotation(r.uniform(0, 6.28), 4, "Z") @ Matrix.Scale(r.uniform(.88, 1.10), 4)
            assert size is None or True
            items.append((link(me, m, col, f"{tag} {k}"), inf))
            continue
        a, b, c, d = vo[mi], vo[mi + 1], fo[mi], fo[mi + 1]
        ids, vl, fl = MI[c:d], V[a:b], F[c:d]
        if not tag and (cls == "IfcWindow" or cls == "IfcDoor" and name.startswith(tuple(JOB.get("glazed", ["-"])))):
            vl, fl, ids = joinery(vl, ids, mats, cls, name)
            names = [m.split("|")[0].lower() for m in mats]
        if cls == "IfcWall" and typ.startswith("Glass wall") and .9 < float(np.ptp(vl[:, 2])) < 1.35:      # a glass balustrade has a hand rail
            lo, hi, key = vl.min(0), vl.max(0), "Rail steel|0.16,0.16,0.16|0"
            if key not in mats:
                mats.append(key)
            vb, fb = box_mesh([(float(lo[0]), float(lo[1]) - .01, float(hi[2]), float(hi[0]), float(hi[1]) + .01, float(hi[2]) + .04)])
            fl = np.concatenate([fl, np.array(fb, fl.dtype) + len(vl)])
            vl, ids = np.concatenate([vl, np.array(vb, vl.dtype)]), np.concatenate([ids, np.full(len(fb), mats.index(key), ids.dtype)])
            names = [m.split("|")[0].lower() for m in mats]
        if tag:                                          # an entourage type kept as it is: one mesh, many places
            if mi not in shared:
                shared[mi] = build(name, vl, fl, ids, mats, M["porcelain"] if tag in PORCELAIN else None)
            items.append((link(shared[mi], w, col, name), inf))
            continue
        v = vl @ np.array(w.to_3x3().transposed(), np.float32) + np.array(w.to_translation(), np.float32)
        own = face or PARTS.get(cls) if all(names[i] in ("defaultmaterial", cls.lower()) for i in set(ids.tolist())) else face
        roof = [i for i in set(ids.tolist()) if "slate" in names[i] or names[i] == "zinc"]
        if roof and not own:                             # the underside of a roof is boarded, not slated
            t = v[fl]
            n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
            under = np.isin(ids, roof) & (n[:, 2] < -.3)
            if under.any():
                key = JOB.get("roof_lining", "Oak roof boards|0.74,0.62,0.46|0.00")
                if key not in mats:
                    mats.append(key)
                    names.append(key.split("|")[0].lower())
                ids = np.where(under, mats.index(key), ids).astype(np.int32)
        me = build(name or cls, v, fl, ids, mats, material(own) if own else None)
        items.append((link(me, Matrix(), col, name or cls), inf))
        if any("lawn" in names[i] or names[i] in ("grass", "garden green") for i in set(ids.tolist())) and not name.startswith("Context"):
            keep = np.array(["lawn" in names[i] or names[i] in ("grass", "garden green") for i in range(len(names))])[ids]
            t = v[fl[keep]]
            n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            LAWN.append(t[n[:, 2] > 1e-6])
        if any("planting" in names[i] for i in set(ids.tolist())) and not name.startswith("Context"):
            t = v[fl[np.array(["planting" in q for q in names])[ids]]]
            n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            BEDS.append(t[n[:, 2] > 1e-6])
    print("model", len(items), "objects", flush=True)
    return items


# parts NicBim gives no surface: stairs and ramps in pale stone, rails in dark steel
PARTS = {"IfcRailing": "Rail steel|0.16,0.16,0.16|0", "IfcStairFlight": "Stair concrete|0.66,0.63,0.58|0",
         "IfcRampFlight": "Stair concrete|0.66,0.63,0.58|0", "IfcSlab": "Stair concrete|0.66,0.63,0.58|0",
         "IfcStair": "Stair concrete|0.66,0.63,0.58|0", "IfcRamp": "Stair concrete|0.66,0.63,0.58|0",
         "IfcMember": "Frame steel|0.20,0.20,0.20|0", "IfcPlate": "Clear glass|0.8,0.9,0.9|0.6"}


def build(name, v, f, ids, mats, one=None):
    me = bpy.data.meshes.new(name or "mesh")
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", np.ascontiguousarray(v, np.float32).ravel())
    me.loops.add(len(f) * 3)
    me.loops.foreach_set("vertex_index", np.ascontiguousarray(f, np.int32).ravel())
    me.polygons.add(len(f))
    me.polygons.foreach_set("loop_start", np.arange(0, len(f) * 3, 3, dtype=np.int32))
    used = sorted(set(ids.tolist()))
    slot = {u: k for k, u in enumerate(used)}
    if one:
        me.materials.append(one)
    else:
        for u in used:
            me.materials.append(material(mats[u]))
        me.polygons.foreach_set("material_index", np.array([slot[i] for i in ids.tolist()], np.int32))
    me.update(calc_edges=True)
    me.set_sharp_from_angle(angle=math.radians(28))       # flat faces stay flat: glass does not bend its reflections
    return me


# ---------------------------------------------------------------- the city

def facade_material():
    """City walls: plaster in Montevideo's tones with rows of windows. The window grid follows the wall (UV in metres);
    each building has its own colour, bay width and window size."""
    m = principled("City wall", (.6, .6, .6), .85)
    N, L, b = m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]

    def math_(op, a, c=None, d=None):
        n = N.new("ShaderNodeMath")
        n.operation = op
        for i, x in enumerate((a, c, d)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                L.new(x, n.inputs[i])
        return n.outputs[0]
    uv, tint, look = N.new("ShaderNodeUVMap"), N.new("ShaderNodeAttribute"), N.new("ShaderNodeAttribute")
    tint.attribute_name, look.attribute_name = "tint", "look"
    sep, lk = N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeSeparateColor")
    L.new(uv.outputs["UV"], sep.inputs[0])
    L.new(look.outputs["Color"], lk.inputs[0])
    r1, r2, r3 = lk.outputs[0], lk.outputs[1], lk.outputs[2]
    bay = math_("MULTIPLY_ADD", r1, 2.4, 2.5)
    fu, fv = math_("DIVIDE", sep.outputs[0], bay), math_("DIVIDE", sep.outputs[1], 3.15)
    cu, cv = math_("FRACT", fu), math_("FRACT", fv)
    shop = math_("LESS_THAN", sep.outputs[1], 3.3)        # the ground floor has wider, higher openings
    half = math_("MAXIMUM", math_("MULTIPLY_ADD", r2, .13, .13), math_("MULTIPLY", shop, .36))
    du = math_("ABSOLUTE", math_("SUBTRACT", cu, .5))
    hole = math_("MULTIPLY", math_("LESS_THAN", du, half),
                 math_("MULTIPLY", math_("GREATER_THAN", cv, math_("MULTIPLY", r3, .28)), math_("LESS_THAN", cv, .80)))
    frame = math_("MULTIPLY", hole, math_("GREATER_THAN", math_("ABSOLUTE", math_("SUBTRACT", du, math_("MULTIPLY", half, .02))), .012))
    sill = math_("MULTIPLY", math_("LESS_THAN", cv, .035), math_("GREATER_THAN", r2, .45))
    cell, wn = N.new("ShaderNodeCombineXYZ"), N.new("ShaderNodeTexWhiteNoise")
    L.new(math_("FLOOR", fu), cell.inputs[0])
    L.new(math_("FLOOR", fv), cell.inputs[1])
    L.new(r1, cell.inputs[2])
    L.new(cell.outputs[0], wn.inputs["Vector"])
    pane = N.new("ShaderNodeMix")                         # some windows with blinds, most dark
    pane.data_type = "RGBA"
    pane.inputs["A"].default_value, pane.inputs["B"].default_value = (.024, .028, .030, 1), (.22, .20, .17, 1)
    L.new(math_("GREATER_THAN", wn.outputs["Value"], .66), pane.inputs["Factor"])
    geo, noise, dirt = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeTexNoise"), N.new("ShaderNodeMix")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = .22, 8
    L.new(geo.outputs["Position"], noise.inputs["Vector"])
    rng = N.new("ShaderNodeMapRange")
    rng.inputs["From Min"].default_value, rng.inputs["From Max"].default_value = .3, .7
    rng.inputs["To Min"].default_value, rng.inputs["To Max"].default_value = .72, 1.08
    L.new(noise.outputs["Fac"], rng.inputs["Value"])
    dirt.data_type, dirt.blend_type = "RGBA", "MULTIPLY"
    dirt.inputs["Factor"].default_value = 1
    L.new(tint.outputs["Color"], dirt.inputs["A"])
    L.new(rng.outputs["Result"], dirt.inputs["B"])
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    L.new(hole, mix.inputs["Factor"])
    L.new(dirt.outputs["Result"], mix.inputs["A"])
    L.new(pane.outputs["Result"], mix.inputs["B"])
    L.new(mix.outputs["Result"], b.inputs["Base Color"])
    L.new(math_("SUBTRACT", .85, math_("MULTIPLY", hole, .77)), b.inputs["Roughness"])
    bp = N.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = .9, .16
    L.new(math_("ADD", math_("SUBTRACT", 1.0, frame), math_("MULTIPLY", sill, .6)), bp.inputs["Height"])
    L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def plain_material(name, tex, size, lo, hi):
    """Party walls and roofs: the building's own tone, darker and stained."""
    m = textured(name, tex, size, (.5, .5, .5), 1.0, .3, .9)
    N, L, b = m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]
    src = b.inputs["Base Color"].links[0].from_socket
    a, k = N.new("ShaderNodeAttribute"), N.new("ShaderNodeMix")
    a.attribute_name = "tint"
    k.data_type, k.blend_type = "RGBA", "MULTIPLY"
    k.inputs["Factor"].default_value = 1
    g = N.new("ShaderNodeMix")
    g.data_type = "RGBA"
    g.inputs["Factor"].default_value = lo
    g.inputs["B"].default_value = (hi, hi, hi, 1)
    L.new(a.outputs["Color"], g.inputs["A"])
    L.new(src, k.inputs["A"])
    L.new(g.outputs["Result"], k.inputs["B"])
    gain = N.new("ShaderNodeMix")
    gain.data_type, gain.blend_type = "RGBA", "MULTIPLY"
    gain.inputs["Factor"].default_value = 1
    gain.inputs["B"].default_value = (1.8, 1.8, 1.8, 1)
    gain.clamp_result = False
    L.new(k.outputs["Result"], gain.inputs["A"])
    L.new(gain.outputs["Result"], b.inputs["Base Color"])
    return m


ORTHO = []                                                # the switches that turn the aerial photograph on for a view


def photo(m, always=False, tall=None, file="ortho"):
    """Lay the aerial photograph (IDEuy, site/context/ortho.jpg or far.jpg) over a material: always, or only in aerial views."""
    folder = pathlib.Path(JOB["context"])
    if not (folder / f"{file}.jpg").exists():
        return m
    if file not in IMAGES:
        IMAGES[file] = bpy.data.images.load(str(folder / f"{file}.jpg"))
    R = json.loads((folder / f"{file}.json").read_text())["extent"][2]
    N, L, b = m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]
    geo, mp, t, k, hs = (N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeMapping"), N.new("ShaderNodeTexImage"), N.new("ShaderNodeMix"),
                         N.new("ShaderNodeHueSaturation"))
    t.image, t.extension = IMAGES[file], "EXTEND"
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(JOB.get("angle", 0.0)))
    mp.inputs["Scale"].default_value = (1 / (2 * R),) * 3
    mp.inputs["Location"].default_value = (.5, .5, 0)
    L.new(geo.outputs["Position"], mp.inputs["Vector"])
    L.new(mp.outputs["Vector"], t.inputs["Vector"])
    hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value = 1.05, 1.12
    L.new(t.outputs["Color"], hs.inputs["Color"])
    k.data_type = "RGBA"
    k.inputs["Factor"].default_value = 1.0 if always else 0.0
    old = b.inputs["Base Color"]
    if old.links:
        L.new(old.links[0].from_socket, k.inputs["A"])
    else:
        k.inputs["A"].default_value = old.default_value
    L.new(hs.outputs["Color"], k.inputs["B"])
    L.new(k.outputs["Result"], old)
    if tall:                                              # the photograph leans away on high roofs: not there
        a = N.new("ShaderNodeAttribute")
        a.attribute_name = tall
        L.new(a.outputs["Fac"], k.inputs["Factor"])
    elif not always:
        ORTHO.append(k.inputs["Factor"])
    return m


def streets():
    """The streets, sidewalks, squares and gardens round the site (site/context/*.obj), and the ground under them."""
    folder = pathlib.Path(JOB["context"])
    kinds = {"roads": ("asphalt_02", 5.0, None, 0, .5), "sidewalks": ("square_concrete_pavers", 1.6, (.36, .34, .31), .8, .5),
             "squares": ("square_concrete_pavers", 2.0, (.40, .37, .33), .8, .5), "green": ("leafy_grass", 3.0, (.105, .135, .045), .8, .8),
             "beach": ("coast_sand_01", 3.0, None, 0, .5), "rails": ("gravel_stones", 2.0, (.22, .19, .16), .6, 1.0)}
    col = collection("ground")
    for name, (tex, size, colour, tint, bump) in kinds.items():
        path = folder / f"{name}.obj"
        if not path.exists() or name in JOB.get("no_streets", []):
            continue
        v, f = [], []
        for line in path.read_text().splitlines():
            if line.startswith("v "):
                v.append([float(x) for x in line.split()[1:4]])
            elif line.startswith("f "):
                f.append([int(x) - 1 for x in line.split()[1:4]])
        if not f:
            continue
        v = np.array(v, np.float32) @ np.array(ROT.to_3x3().transposed(), np.float32)
        v[:, 2] += JOB.get("street_lift", 0)                # on a coarse terrain the ground cuts through wide roads
        f = np.array(f, np.int32)
        _, same = np.unique(np.round(v, 3), axis=0, return_inverse=True)      # the sheets do not share corners
        same = same.ravel()
        e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
        q = np.sort(same[e], axis=1)
        _, first, count = np.unique(q, axis=0, return_index=True, return_counts=True)
        rim = e[first[count == 1]]                          # edges with one triangle: give the sheet a side into the ground
        n = len(v)
        low = v[rim].reshape(-1, 3) - np.array((0, 0, .6 + JOB.get("street_lift", 0)), np.float32)
        k = n + 2 * np.arange(len(rim))
        side = np.concatenate([np.c_[rim[:, 0], k, rim[:, 1]], np.c_[rim[:, 1], k, k + 1]]).astype(np.int32)
        v = np.concatenate([v, low]).astype(np.float32)
        key, kerb = f"Street {name}|0.5,0.5,0.5|0", f"Street edge {name}|0.5,0.5,0.5|0"
        MATS[key] = photo(textured(f"Street {name}", tex, size, colour, tint, bump))
        MATS[kerb] = principled(f"Street edge {name}", (.30, .29, .27), .85)
        me = build(f"Street {name}", v, np.concatenate([f, side]), np.r_[np.zeros(len(f), np.int32), np.ones(len(side), np.int32)], [key, kerb])
        link(me, Matrix(), col)


TONES = [(.50, .43, .32), (.54, .49, .40), (.40, .37, .32), (.58, .54, .47), (.48, .37, .24), (.34, .31, .28), (.52, .45, .35),
         (.44, .30, .21), (.60, .56, .50), (.31, .29, .27), (.50, .42, .28), (.30, .16, .10), (.42, .39, .34)]


def city(file="buildings"):
    """The buildings round the site: the measured ones, or the simpler blocks beyond them (file "far", tools/geo/far.py)."""
    path = pathlib.Path(JOB["context"]) / f"{file}.npz"
    if not path.exists():
        return
    z, far = np.load(path), file == "far"
    v = z["v"] @ np.array(ROT.to_3x3().transposed(), np.float32)
    n = len(v) // 3
    me = bpy.data.meshes.new("Far city" if far else "City")
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", np.ascontiguousarray(v, np.float32).ravel())
    me.loops.add(n * 3)
    me.loops.foreach_set("vertex_index", np.arange(n * 3, dtype=np.int32))
    me.polygons.add(n)
    me.polygons.foreach_set("loop_start", np.arange(0, n * 3, 3, dtype=np.int32))
    for k, name in enumerate(("City roof", "City wall", "City party wall")):
        m = None if far and k == 0 else bpy.data.materials.get(name)
        if m is None:
            m = photo(principled("Far roof", (.4, .38, .35), .9), True, file="far") if far and k == 0 else \
                photo(plain_material(name, "gravel_concrete_03", 5.0, .75, .42), tall="low") if k == 0 else \
                facade_material() if k == 1 else plain_material(name, "concrete_wall_004", 5.0, .25, .5)
        me.materials.append(m)
    me.polygons.foreach_set("material_index", z["kind"].astype(np.int32))
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", z["uv"].astype(np.float32).ravel())
    own = np.repeat(z["owner"], 3)
    g = np.random.default_rng(5)
    count = int(z["owner"].max()) + 1
    tones = np.array(TONES)[g.integers(0, len(TONES), count)] * g.uniform(.85, 1.1, (count, 1))
    look = g.random((count, 3))
    zz = v[:, 2].reshape(-1, 3).mean(1)
    base = np.full(count, 1e9)
    np.minimum.at(base, z["owner"], zz)
    low = np.repeat((zz - base[z["owner"]] < 38).astype(np.float32), 3)
    at = me.color_attributes.new(name="low", type="FLOAT_COLOR", domain="CORNER")
    at.data.foreach_set("color", np.repeat(low[:, None], 4, 1).ravel())
    for name, table in (("tint", tones), ("look", look)):
        at = me.color_attributes.new(name=name, type="FLOAT_COLOR", domain="CORNER")
        at.data.foreach_set("color", np.c_[table[own], np.ones(len(own))].astype(np.float32).ravel())
    me.update(calc_edges=True)
    col = collection("far" if far else "city")
    link(me, Matrix(), col)
    print(file, n, "faces", flush=True)
    if far:                                               # and the ground and the water, as far as the horizon
        turned = lambda p: (np.asarray(p, np.float32) @ np.array(ROT.to_3x3().transposed(), np.float32)).astype(np.float32)      # noqa: E731
        MATS["Far ground|0,0,0|0"] = photo(principled("Far ground", (.3, .3, .25), .9, spec=.2), True, file="far")
        MATS["Far water|0,0,0|0"] = water("Far water", (.085, .072, .045), 4.0, .3)
        g = z["ground_f"]
        link(build("Far ground", turned(z["ground_v"]), g, np.zeros(len(g), np.int32), ["Far ground|0,0,0|0"]), Matrix(), col)
        w, h = 30000.0, float(z["water"]) - .12           # just below the near water, where there is some
        link(build("Far water", turned([(-w, -w, h), (w, -w, h), (w, w, h), (-w, w, h)]), np.array([(0, 1, 2), (0, 2, 3)], np.int32),
                   np.zeros(2, np.int32), ["Far water|0,0,0|0"]), Matrix(), col)


def trees(M):
    """The measured street and garden trees (site/context/placements.json) and parked cars, when the job asks."""
    place = json.loads((pathlib.Path(JOB["context"]) / "placements.json").read_text())
    col = collection("street")
    skip = [([ROT @ Vector((*p, 0)) for p in poly]) for poly in JOB.get("clear", [])]

    def inside(p, poly):
        c, j = False, len(poly) - 1
        for i in range(len(poly)):
            a, b = poly[i], poly[j]
            if (a.y > p.y) != (b.y > p.y) and p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x:
                c = not c
            j = i
        return c
    cars = collection("cars")
    kinds = [a for a in (asset(n) for n in JOB.get("street_trees", ["tree_small_02", "jacaranda_tree"])) if a]
    n = 0
    for k, t in enumerate(place["trees"]):
        if len(t) < 4:
            continue
        p = ROT @ Vector(t[:3])
        if any(inside(p, s) for s in skip):
            continue
        r = random.Random(k)
        me, size = kinds[r.randrange(len(kinds))]
        h = min(max(t[3] * 1.05, 4.5), 16)
        q = h / float(size[2])
        w = q * min(1.0, 9.0 / (float(max(size[0], size[1])) * q))      # the crown does not grow into the houses
        link(me, Matrix.Translation(p) @ Matrix.Rotation(r.uniform(0, 6.28), 4, "Z") @ Matrix.Diagonal((w, w, q, 1)), col)
        n += 1
    if JOB.get("cars", True):
        kinds = [kit.car(f"parked {k}", M, M[f"paint {k % 6}"], v) for k, v in enumerate(["hatch", "sedan", "suv", "hatch", "sedan", "suv"])]
        for k, (x, y, z, a) in enumerate(place["cars"]):
            p = ROT @ Vector((x, y, z + .02))
            if any(inside(p, s) for s in skip):
                continue
            link(kinds[k % 6], Matrix.Translation(p) @ Matrix.Rotation(math.radians(a - 90 - JOB.get("angle", 0)), 4, "Z"), cars)
    print("street trees", n, flush=True)


# ---------------------------------------------------------------- light and views

def light():
    s = bpy.context.scene
    w = bpy.data.worlds.new("World")
    s.world = w
    w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    az, el = JOB["sun"]
    az_g = math.radians(az + JOB.get("angle", 0.0))       # the compass turned with the design grid
    d = Vector((math.sin(az_g) * math.cos(math.radians(el)), math.cos(az_g) * math.cos(math.radians(el)), math.sin(math.radians(el))))
    sky = ASSETS / "skies" / f"{JOB.get('sky', 'qwantani_afternoon_puresky')}.hdr"
    env, tc, mp, bg = (N.new("ShaderNodeTexEnvironment"), N.new("ShaderNodeTexCoord"), N.new("ShaderNodeMapping"), N["Background"])
    env.image = bpy.data.images.load(str(sky))
    px = np.empty(len(env.image.pixels), np.float32)
    env.image.pixels.foreach_get(px)
    wd, ht = env.image.size
    lum = px.reshape(ht, wd, 4)[:, :, :3].sum(2)
    r, c = np.unravel_index(np.argmax(lum), lum.shape)    # turn the sky so its sun is behind our sun
    sky_az = math.pi - 2 * math.pi * (c + .5) / wd        # direction angle of that column, from +x
    want = math.atan2(d.y, d.x)
    mp.inputs["Rotation"].default_value = (0, 0, sky_az - want + math.pi)
    L.new(tc.outputs["Generated"], mp.inputs["Vector"])
    L.new(mp.outputs["Vector"], env.inputs["Vector"])
    cap = N.new("ShaderNodeMix")                          # the sun is a lamp of its own: take it out of the picture
    cap.data_type, cap.blend_type = "RGBA", "DARKEN"
    cap.inputs["Factor"].default_value = 1
    cap.inputs["B"].default_value = (6, 6, 6, 1)
    L.new(env.outputs["Color"], cap.inputs["A"])
    L.new(cap.outputs["Result"], bg.inputs["Color"])
    lp, any_, sw, back, mix = (N.new("ShaderNodeLightPath"), N.new("ShaderNodeMath"), N.new("ShaderNodeMath"), N.new("ShaderNodeBackground"), N.new("ShaderNodeMixShader"))
    any_.operation, sw.operation, sw.name, back.name = "MAXIMUM", "MULTIPLY", "Backdrop on", "Backdrop"
    L.new(lp.outputs["Is Camera Ray"], any_.inputs[0])
    L.new(lp.outputs["Is Transmission Ray"], any_.inputs[1])
    L.new(any_.outputs[0], sw.inputs[0])
    sw.inputs[1].default_value = 0.0
    L.new(sw.outputs[0], mix.inputs["Fac"])
    L.new(bg.outputs[0], mix.inputs[1])
    L.new(back.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], N["World Output"].inputs["Surface"])
    med = float(np.median(lum[ht // 2:])) / 3
    bg.inputs["Strength"].default_value = JOB.get("sky_light", 1.25) / max(med, 1e-3) * .55
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = JOB.get("sun_light", 4.8)
    sun.angle = math.radians(.6)
    warm = max(0.0, min(1.0, (40 - el) / 40))
    sun.color = (1.0, .96 - .16 * warm, .90 - .32 * warm)
    o = bpy.data.objects.new("Sun", sun)
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    s.collection.objects.link(o)


def haze():
    """The air between the camera and what it sees: far things take the colour of the sky at the horizon behind them, so the
    city fades out and does not end at an edge (decision P39). It is a mix at the end of every material, by the distance to
    the camera: no volume, so it adds no noise and almost no time. shoot() sets its strength for each view."""
    world = bpy.context.scene.world.node_tree.nodes
    env0 = next(n for n in world if n.type == "TEX_ENVIRONMENT")
    turn = next(n for n in world if n.type == "MAPPING").inputs["Rotation"].default_value
    g = bpy.data.node_groups.new("Haze", "ShaderNodeTree")
    g.interface.new_socket("Shader", in_out="INPUT", socket_type="NodeSocketShader")
    g.interface.new_socket("Solid", in_out="INPUT", socket_type="NodeSocketFloat").default_value = 1.0
    g.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
    N, L = g.nodes, g.links

    def do(op, a, b=None):
        n = N.new("ShaderNodeMath")
        n.operation = op
        for i, x in enumerate((a, b)):
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            elif x is not None:
                L.new(x, n.inputs[i])
        return n
    inp, out, cam, geo, lp = (N.new(q) for q in ("NodeGroupInput", "NodeGroupOutput", "ShaderNodeCameraData", "ShaderNodeNewGeometry", "ShaderNodeLightPath"))
    clear = do("SUBTRACT", cam.outputs["View Distance"], 60.0)
    clear.name = "Clear"
    far = do("DIVIDE", do("MAXIMUM", clear.outputs[0], 0.0).outputs[0], 1400.0)
    far.name = "Reach"
    thick = do("SUBTRACT", 1.0, do("EXPONENT", do("MULTIPLY", do("POWER", far.outputs[0], 2.0).outputs[0], -1.0).outputs[0]).outputs[0])
    seen = do("MAXIMUM", lp.outputs["Is Camera Ray"], lp.outputs["Is Glossy Ray"])
    on = do("MULTIPLY", seen.outputs[0], 1.0)
    on.name = "On"
    fac = do("MULTIPLY", do("MULTIPLY", thick.outputs[0], on.outputs[0]).outputs[0], inp.outputs[1])      # a clear place in a leaf or a pane has no air of its own
    sep, com, norm, mp, env, cap, em, mix = (N.new(q) for q in ("ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ", "ShaderNodeVectorMath", "ShaderNodeMapping", "ShaderNodeTexEnvironment",
                                                               "ShaderNodeMix", "ShaderNodeEmission", "ShaderNodeMixShader"))
    L.new(geo.outputs["Incoming"], sep.inputs[0])         # the direction seen, laid on the horizon
    L.new(do("MULTIPLY", sep.outputs[0], -1.0).outputs[0], com.inputs[0])
    L.new(do("MULTIPLY", sep.outputs[1], -1.0).outputs[0], com.inputs[1])
    norm.operation = "NORMALIZE"
    L.new(com.outputs[0], norm.inputs[0])
    up = N.new("ShaderNodeVectorMath")
    up.operation = "ADD"
    up.inputs[1].default_value = (0, 0, .035)
    L.new(norm.outputs[0], up.inputs[0])
    mp.inputs["Rotation"].default_value = turn
    L.new(up.outputs[0], mp.inputs["Vector"])
    L.new(mp.outputs["Vector"], env.inputs["Vector"])
    env.image = env0.image
    cap.data_type, cap.blend_type = "RGBA", "DARKEN"
    cap.inputs["Factor"].default_value, cap.inputs["B"].default_value = 1, (6, 6, 6, 1)
    L.new(env.outputs["Color"], cap.inputs["A"])
    L.new(cap.outputs["Result"], em.inputs["Color"])
    em.inputs["Strength"].default_value = world["Background"].inputs["Strength"].default_value
    L.new(fac.outputs[0], mix.inputs["Fac"])
    L.new(inp.outputs[0], mix.inputs[1])
    L.new(em.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs[0])
    n = 0
    for m in bpy.data.materials:
        if not m.use_nodes or m.node_tree is None:
            continue
        o = m.node_tree.get_output_node("CYCLES")
        if o is None or not o.inputs["Surface"].links:
            continue
        h = m.node_tree.nodes.new("ShaderNodeGroup")
        h.node_tree = g
        m.node_tree.links.new(o.inputs["Surface"].links[0].from_socket, h.inputs[0])
        m.node_tree.links.new(h.outputs[0], o.inputs["Surface"])
        body = next((q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED" and q.inputs["Alpha"].links), None)
        if body:
            m.node_tree.links.new(body.inputs["Alpha"].links[0].from_socket, h.inputs[1])
        elif any(q.type == "BSDF_TRANSPARENT" for q in m.node_tree.nodes):
            h.inputs[1].default_value = .12
        m.cycles.emission_sampling = "NONE" if "light" not in m.name.lower() else "AUTO"      # the air is not a lamp
        n += 1
    print("haze on", n, "materials", flush=True)


def room_lamps():
    """The lamps of the rooms (extract.py), as soft lights that the camera does not see."""
    z = np.load(JOB["scene"])
    pts = z["lamps"] if "lamps" in z.files else []
    if not len(pts) or not JOB.get("room_light", 90):
        return
    lamp = bpy.data.lights.new("Room", "AREA")
    lamp.shape, lamp.size, lamp.energy, lamp.color, lamp.spread = "SQUARE", 1.2, JOB.get("room_light", 90), JOB.get("lamp", (1, .90, .77)), math.radians(160)
    col = collection("lamps")
    for p in pts:
        o = bpy.data.objects.new("Room", lamp)
        o.location = ROT @ Vector([float(q) for q in p])
        o.visible_camera = o.visible_glossy = False
        col.objects.link(o)
    print("model lamps", len(pts), flush=True)


def inside_lights(v, eye, target, col, M):
    """Downlights on the ceilings a view sees: a room has its own light, as in use."""
    s, dg = bpy.context.scene, bpy.context.evaluated_depsgraph_get()
    n, step = 0, v.get("light_step", 2.4)
    d = (target - eye)
    reach = min(max(d.length * 1.3, 6), 22)
    e0 = Vector((eye.x, eye.y, eye.z))
    disc = bpy.data.lights.new("Downlight", "AREA")
    disc.shape, disc.size, disc.energy, disc.color, disc.spread = "DISK", .22, v.get("lights", 26), JOB.get("lamp", (1, .90, .77)), math.radians(150)
    wash = bpy.data.lights.new("Ceiling wash", "AREA")
    wash.shape, wash.size, wash.energy, wash.color = "DISK", 1.6, v.get("lights", 26) * .9, JOB.get("lamp", (1, .90, .77))
    ring = kit.Shape()
    ring.tube([(0, 0, -.012), (0, 0, 0)], [.10, .105], M["lamp light"], 24)
    me = ring.mesh("downlight")
    for i in range(int(-reach / step), int(reach / step) + 1):
        for j in range(int(-reach / step), int(reach / step) + 1):
            p = Vector((round(e0.x / step) * step + i * step, round(e0.y / step) * step + j * step, e0.z))
            to = p - e0
            if to.length > reach:
                continue
            if to.length > 16:                            # far places only when seen; near ones also behind walls and glass
                hit = s.ray_cast(dg, e0, to.normalized(), distance=to.length)
                if hit[0] and not any(m and ("glass" in m.name.lower()) for m in (hit[4].data.materials if hit[4] and hit[4].type == "MESH" else [])):
                    continue
            up = s.ray_cast(dg, p, Vector((0, 0, 1)), distance=6.5)
            if not up[0] or up[2].z > -.8:
                continue
            at = up[1] - Vector((0, 0, .03))
            o = bpy.data.objects.new("Downlight", disc)
            o.location = at
            col.objects.link(o)
            if (i + j) % 2 == 0:                          # and a soft light on the ceiling itself, as from pendant lamps
                w = bpy.data.objects.new("Ceiling wash", wash)
                w.location, w.rotation_euler = up[1] - Vector((0, 0, min(1.2, (up[1] - p).length * .6))), (math.pi, 0, 0)
                w.visible_camera = w.visible_glossy = w.visible_transmission = False
                col.objects.link(w)
            link(me, Matrix.Translation(up[1] - Vector((0, 0, .002))), col)
            n += 1
    print("downlights", n, flush=True)


def turf(eye, target, col, M):
    """Real blades of grass on the lawns near the camera, and low plants in the planted beds."""
    if eye.z > 30:
        return
    if LAWN:
        scatter(LAWN, [kit.grass_clump(f"grass {k}", M, k) for k in range(5)], eye, target, col, M, 130, 14, 26000, 9)
    if BEDS:
        low = [kit.grass_clump(f"bed {k}", M, 20 + k, blades=60, h=(.34, .50, .26, .62, .40)[k], r=(.16, .20, .20, .14, .22)[k], w=.005) for k in range(5)]
        scatter(BEDS, low, eye, target, col, M, 9, 60, 14000, 30)


def scatter(faces, clumps, eye, target, col, M, density, far, most, near):
    t = np.concatenate(faces)
    if not len(t):
        return
    g = np.random.default_rng(3)
    d = np.array((target - eye).normalized())[:2]
    area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2
    p = area / area.sum()
    total = min(int(area.sum() * density), 1_500_000)
    k = g.choice(len(t), total, p=p)
    a, b = g.random(total), g.random(total)
    f = a + b > 1
    a[f], b[f] = 1 - a[f], 1 - b[f]
    q = t[k, 0] + (t[k, 1] - t[k, 0]) * a[:, None] + (t[k, 2] - t[k, 0]) * b[:, None]
    r = q[:, :2] - np.array(eye)[:2]
    dist = np.linalg.norm(r, axis=1)
    keep = (dist < far) & ((r @ d) / np.maximum(dist, .01) > .45) & (g.random(total) < np.clip(near / np.maximum(dist, 1), 0, 1) ** 1.3)
    q = q[keep][:most]
    if not len(q):
        return
    for me, pts in zip(clumps, np.array_split(q, len(clumps))):      # one mesh per clump, instanced: light for the GPU
        base = bpy.data.meshes.new("turf")
        s_, vs, fs = .012, [], []
        for x, y, z in pts:
            an, sc = g.random() * 6.283, s_ * (0.7 + .6 * g.random())
            c0, s0 = math.cos(an) * sc, math.sin(an) * sc
            n = len(vs)
            vs += [(x + c0, y + s0, z), (x - s0, y + c0, z), (x - c0, y - s0, z), (x + s0, y - c0, z)]
            fs.append((n, n + 1, n + 2, n + 3))
        base.from_pydata(vs, [], fs)
        host = link(base, Matrix(), col, "turf")
        host.instance_type = "FACES"
        host.use_instance_faces_scale = True
        host.instance_faces_scale = 1 / (s_ * math.sqrt(2))
        host.show_instancer_for_render = False
        blade = bpy.data.objects.new("blade", me)
        col.objects.link(blade)
        blade.parent = host
    print("grass clumps", len(q), flush=True)


SOLID = {"IfcWall", "IfcWallStandardCase", "IfcSlab", "IfcColumn", "IfcBeam", "IfcMember", "IfcRoof", "IfcStairFlight", "IfcStair", "IfcRampFlight",
         "IfcFooting", "IfcCovering", "IfcRamp", "IfcPlate", "IfcBuildingElementProxy"}


def flat(name, colour):
    """A colour that light does not change: the filled faces of a cut."""
    m = bpy.data.materials.get(name)
    if m is None:
        m = principled(name, srgb(colour), 1.0, spec=0.0)
    return m


def slice_model(v, items, col):
    """Cut the model with a plane, as an architect's plan or section: what is on the side of the normal goes away, and the
    faces of the cut are filled with one dark colour. v["slice"]: p (a point), n (the normal), colour, soil (the bottom of
    the ground in a section), voids ([[from, to, z0, z1], ...] along the section where there is no ground)."""
    import bmesh
    c = v["slice"]
    p, n = ROT @ Vector(c["p"]), (ROT.to_3x3() @ Vector(c["n"])).normalized()
    dark, earth = flat("Cut face", c.get("colour", (.16, .16, .16))), flat("Cut ground", c.get("ground", (.42, .38, .33)))
    line, done = [], 0
    for o, inf in items:
        if o.hide_render or o.type != "MESH":
            continue
        d = [(o.matrix_world @ Vector(q) - p).dot(n) for q in o.bound_box]
        if max(d) <= .001:
            continue
        cls = inf[1]
        if min(d) >= -.001 or cls not in SOLID and cls not in ("IfcGeographicElement", "IfcDoor", "IfcWindow", "IfcCurtainWall", "IfcRailing") and min(d) > -.4:
            o.hide_render = True
            continue
        if cls not in SOLID and cls not in ("IfcGeographicElement", "IfcDoor", "IfcWindow", "IfcCurtainWall", "IfcRailing") or len(o.data.polygons) > 400000:
            continue
        if cls == "IfcGeographicElement" and max(o.dimensions.x, o.dimensions.y) < 60:
            continue                                      # a tree or a plant, not the terrain
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.transform(o.matrix_world)
        if cls == "IfcGeographicElement" and abs(n.z) > .5:      # in a plan the terrain lies clear of the floors above it
            bmesh.ops.translate(bm, verts=bm.verts[:], vec=(0, 0, -.25))
        r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=.0004, plane_co=p, plane_no=n, clear_outer=True)
        edges = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
        if cls == "IfcGeographicElement":
            line += [(e.verts[0].co.copy(), e.verts[1].co.copy()) for e in edges]
        elif edges and cls in SOLID:
            bmesh.ops.remove_doubles(bm, verts=list({w for e in edges for w in e.verts}), dist=.0008)
            edges = [e for e in bm.edges if all(abs((w.co - p).dot(n)) < .002 for w in e.verts)]
            try:
                f = bmesh.ops.triangle_fill(bm, edges=edges, use_beauty=True, normal=n)
                k = len(o.data.materials)
                for q in f["geom"]:
                    if isinstance(q, bmesh.types.BMFace):
                        q.material_index = k
            except (RuntimeError, ValueError):
                pass
        me = bpy.data.meshes.new("cut")
        bm.to_mesh(me)
        bm.free()
        for m in o.data.materials:                        # an open pane bends light badly: a flat tint reads better
            me.materials.append(flat("Cut glass", (.62, .74, .78)) if m and "glass" in m.name.lower() and cls != "IfcGeographicElement" else m)
        me.materials.append(dark)
        link(me, Matrix(), col, "cut")
        o.hide_render = True
        done += 1
    for g in ("street", "cars"):
        for o in bpy.data.collections[g].objects if g in bpy.data.collections else ():
            o.hide_render = (o.matrix_world.translation - p).dot(n) > 0
    if line and "soil" in c:                              # the ground under a section, in upright strips
        t = Vector((0, 0, 1)).cross(n).normalized()
        cuts = sorted((min((a - p).dot(t), (b - p).dot(t)), max((a - p).dot(t), (b - p).dot(t)), *((a, b) if (a - p).dot(t) < (b - p).dot(t) else (b, a))) for a, b in line)
        V, F = [], []
        x, end, step, k = cuts[0][0], max(q[1] for q in cuts), .2, 0
        while x < end:
            hit = [q for q in cuts if q[0] <= x <= q[1] and q[1] - q[0] > 1e-4]
            if hit:
                z = max(q[2].z + (q[3].z - q[2].z) * (x - q[0]) / (q[1] - q[0]) for q in hit)
                parts = [(c["soil"], z)]
                for a, b, z0, z1 in c.get("voids", []):
                    if a <= x <= b:
                        parts = [w for lo, hi in parts for w in ((lo, min(hi, z0)), (max(lo, z1), hi)) if w[1] - w[0] > .02]
                for lo, hi in parts:
                    q0 = p + t * (x - step / 2) - n * .01
                    q1 = p + t * (x + step / 2) - n * .01
                    i = len(V)
                    V += [(q0.x, q0.y, lo), (q1.x, q1.y, lo), (q1.x, q1.y, hi), (q0.x, q0.y, hi)]
                    F.append((i, i + 1, i + 2, i + 3))
            x += step
        me = bpy.data.meshes.new("soil")
        me.from_pydata(V, [], F)
        me.materials.append(earth)
        link(me, Matrix(), col, "soil")
    print("street cut", done, "elements", flush=True)


def shoot(name, v, items, M, scene):
    out = pathlib.Path(JOB["out"]) / f"{name}.jpg"
    col = collection(f"view {name}")
    eye, target = ROT @ Vector(v["eye"]), ROT @ Vector(v["target"])
    cut, hide, only = v.get("cut"), set(v.get("hide", [])), v.get("only")
    for o, inf in items:
        guid, cls, nm, storey, status, tag, typ, face = inf
        off = storey in hide or cls in hide or tag in hide or nm in hide
        if only:
            off = off or storey not in only or nm.startswith("Context") or cls == "IfcGeographicElement" and not (v.get("plants") and tag)
        if cut is not None and not off:
            lo = min((o.matrix_world @ Vector(c)).z for c in o.bound_box)
            off = lo > cut - .02
        o.hide_render = off
    if v.get("within"):                                   # only what stands in this polygon (world metres)
        poly = [ROT @ Vector((*p, 0)) for p in v["within"]]
        sides = list(zip(poly, poly[1:] + poly[:1]))
        for o, inf in items:
            c = sum(((o.matrix_world @ Vector(q)) for q in o.bound_box), Vector()) / 8
            if not o.hide_render and any((q - p).cross(c - p).z < 0 for p, q in sides):
                o.hide_render = True
    lifted = []                                           # v["explode"]: metres that a storey, or an element name, is lifted
    for o, inf in items if v.get("explode") else ():
        dz = v["explode"].get(inf[2], v["explode"].get(inf[3], 0))
        if dz and not o.hide_render:
            o.location.z += dz
            lifted.append((o, dz))
    high = v.get("photo", eye.z > 16 and not v.get("interior"))
    for sw in ORTHO:
        sw.default_value = 1.0 if high else 0.0
    for c in bpy.data.collections:
        if c.name == "far":
            c.hide_render = bool(only or v.get("no_city") or v.get("slice") or v.get("ortho")) or "far" in v.get("without", ())
        if c.name in ("city", "street", "cars", "ground"):
            c.hide_render = bool(only) or bool(v.get("no_city")) or c.name == "cars" and high or c.name in v.get("without", ())
    air = bpy.data.node_groups.get("Haze")
    if air is not None:                                   # v["haze"] or the job's: 0 none, 1 a clear day, 2 twice as thick
        k = 0.0 if v.get("ortho") or v.get("slice") or only else float(v.get("haze", JOB.get("haze", 1.0)))
        air.nodes["On"].inputs[1].default_value = float(k > 0)
        air.nodes["Reach"].inputs[1].default_value = 1400.0 / max(k, .01)
        air.nodes["Clear"].inputs[1].default_value = v.get("clear_to", max(60.0, min(900.0, 1.15 * (target - eye).length)))      # the project itself stays clear
    W = scene.world.node_tree.nodes
    W["Backdrop on"].inputs[1].default_value = 1.0 if v.get("slice") else 0.0
    if v.get("slice"):
        W["Backdrop"].inputs["Color"].default_value = (*srgb(v["slice"].get("sky", (.80, .84, .86))), 1)
        slice_model(v, items, col)
    lamp = bpy.data.objects.get("Sun")
    if lamp is not None:
        az, el = v.get("sun", JOB["sun"])
        az = math.radians(az + JOB.get("angle", 0.0))
        lamp.rotation_euler = Vector((math.sin(az) * math.cos(math.radians(el)), math.cos(az) * math.cos(math.radians(el)), math.sin(math.radians(el)))).to_track_quat("Z", "Y").to_euler()
    if v.get("slice") and not v.get("only"):              # a soft light from the viewer's side, without shadows, so cut rooms read
        soft = bpy.data.lights.new("Front", "SUN")
        soft.energy, soft.use_shadow = v.get("front", 1.6), False
        q = bpy.data.objects.new("Front", soft)
        aim = (target - eye).normalized()                 # from the side: straight on, every pane would mirror it
        side = aim.cross(Vector((0, 0, 1))) if abs(aim.z) < .9 else Vector((1, 0, 0))
        q.rotation_euler = (aim + side * .55 + Vector((0, 0, -.35)) * (abs(aim.z) < .9)).to_track_quat("-Z", "Y").to_euler()
        col.objects.link(q)
    for c in bpy.data.collections:                        # in a section, the city in front does not shade the cut
        if c.name in ("city", "ground"):
            for q in c.objects:
                q.visible_shadow = not v.get("slice")
    cam = bpy.data.cameras.new(name)
    o = bpy.data.objects.new(name, cam)
    o.location = eye
    look = target - eye
    if v.get("ortho"):                                    # v["ortho"]: the width of the picture in metres
        cam.type, cam.ortho_scale = "ORTHO", v["ortho"]
        cam.sensor_fit = "HORIZONTAL"
        o.rotation_euler = (0, 0, math.radians(v.get("turn", 0))) if abs(look.x) + abs(look.y) < 1e-3 and look.z < 0 else look.to_track_quat("-Z", "Y").to_euler()
    elif abs(look.z) / look.length < .30 and not v.get("tilt"):       # keep the verticals upright: a shift lens
        flat = Vector((look.x, look.y, 0))
        o.rotation_euler = flat.to_track_quat("-Z", "Y").to_euler()
        cam.angle = math.radians(v.get("fov", 55))
        cam.shift_y = look.z / flat.length / (2 * math.tan(cam.angle / 2))
    else:
        o.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
        cam.angle = math.radians(v.get("fov", 55))
    cam.clip_start, cam.clip_end = .05, 60000
    if v.get("clip"):                                     # a section view: nothing nearer than this is drawn
        cam.clip_start = v["clip"]
    scene.collection.objects.link(o)
    scene.camera = o
    scene.render.film_transparent = bool(v.get("transparent"))
    if v.get("transparent"):
        out = out.with_suffix(".png")
        scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGBA"
    else:
        scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "JPEG", "RGB"
    scene.render.resolution_x, scene.render.resolution_y = v.get("size", JOB["size"])
    scene.view_settings.white_balance_temperature = v.get("kelvin", JOB.get("kelvin", 7200) - (2300 if v.get("interior") else 0))
    bpy.context.view_layer.update()
    if v.get("interior"):
        inside_lights(v, eye, target, col, M)
    if not v.get("ortho") and not v.get("no_turf"):
        turf(eye, target, col, M)
    # a small first picture sets the exposure, as a camera does
    rx, ry, sp, dn = scene.render.resolution_x, scene.render.resolution_y, scene.cycles.samples, scene.cycles.use_denoising
    scene.view_settings.exposure = 0
    if "exposure" in v:
        ev = v["exposure"]
    else:
        scene.render.resolution_x, scene.render.resolution_y, scene.cycles.samples = 192, max(8, round(192 * ry / rx)), 24
        keep = (scene.render.image_settings.file_format, scene.render.image_settings.color_mode)
        scene.render.image_settings.file_format = "OPEN_EXR"
        probe = pathlib.Path(JOB["out"]) / f".probe-{name}.exr"
        scene.render.filepath = str(probe)
        scene.render.image_settings.color_mode, scene.render.film_transparent = "RGBA", not v.get("interior")
        far = bpy.data.collections.get("far")
        shown = far is not None and not far.hide_render
        if shown:                                         # meter the place and its surroundings, not the haze behind them
            far.hide_render = True
        bpy.ops.render.render(write_still=True)
        if shown:
            far.hide_render = False
        scene.render.film_transparent = bool(v.get("transparent"))
        im = bpy.data.images.load(str(probe))
        px = np.empty(len(im.pixels), np.float32)
        im.pixels.foreach_get(px)
        px = px.reshape(-1, 4)
        lum = px[:, :3] @ np.array([.2126, .7152, .0722], np.float32)
        if not v.get("interior") and (px[:, 3] > .5).sum() > 400:      # meter the place, not the sky behind it
            lum = lum[px[:, 3] > .5]
        bpy.data.images.remove(im)
        probe.unlink(missing_ok=True)
        key = float(np.exp(np.mean(np.log(np.clip(lum, 1e-3, 40)))))
        hi = float(np.percentile(lum, 92))
        ev = max(-3.5, min(5.0, .6 * math.log2(.20 / key) + .4 * math.log2(.62 / max(hi, 1e-3)))) + v.get("ev", 0)
        scene.render.image_settings.file_format, scene.render.image_settings.color_mode = keep
    scene.render.resolution_x, scene.render.resolution_y, scene.cycles.samples, scene.cycles.use_denoising = rx, ry, sp, dn
    scene.cycles.samples = v.get("samples", sp)
    scene.view_settings.exposure = ev
    scene.render.filepath = str(out)
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"RENDER {name} {rx}x{ry} ev {ev:+.2f} {time.time() - t:.0f} s", flush=True)
    bpy.context.scene.collection.children.unlink(col)
    scene.collection.objects.unlink(o)
    for q, dz in lifted:
        q.location.z -= dz
    scene.cycles.samples = sp


def main():
    t = time.time()
    scene = setup()
    M = kit_materials()
    items = model(M)
    if JOB.get("city", True):
        city()
        streets()
        trees(M)
        if JOB.get("far", True):
            city("far")
    light()
    haze()
    room_lamps()
    print(f"SCENE {time.time() - t:.0f} s", flush=True)
    pathlib.Path(JOB["out"]).mkdir(parents=True, exist_ok=True)
    for name, v in JOB["views"].items():
        shoot(name, v, items, M, scene)


assert Euler
main()

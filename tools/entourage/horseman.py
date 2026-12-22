"""A bronze rider on a walking horse, for the Artigas monument: our own shape, made from Blender metaballs.

    <blender> -b --python tools/entourage/horseman.py -- out.obj [height_m]

The figure looks to +x, stands on z = 0 and is centred on the origin. It is a likeness in outline only: a horse with one
fore leg raised and a rider sitting upright. It is not a copy of Zanelli's sculpture."""
import math
import sys

import bpy
from mathutils import Vector

out, height = sys.argv[sys.argv.index("--") + 1], float((sys.argv[sys.argv.index("--") + 2:] or ["6.8"])[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
mb = bpy.data.metaballs.new("m")
mb.resolution, mb.threshold = .045, .35
ob = bpy.data.objects.new("m", mb)
bpy.context.scene.collection.objects.link(ob)


def ball(p, r, s=(1, 1, 1)):
    e = mb.elements.new(type="ELLIPSOID")
    e.co, e.radius, e.stiffness = p, r * 1.75, 2.2
    e.size_x, e.size_y, e.size_z = s


def limb(a, b, ra, rb, n=None):
    a, b = Vector(a), Vector(b)
    n = n or max(2, int((b - a).length / (min(ra, rb) * .62)))
    for i in range(n + 1):
        t = i / n
        ball(a.lerp(b, t), ra + (rb - ra) * t)


def path(*pts):
    for (a, ra), (b, rb) in zip(pts, pts[1:]):
        limb(a, b, ra, rb)


# the horse, about 2.5 long and 1.6 at the withers
path(((-.78, 0, 1.27), .28), ((-.35, 0, 1.22), .27), ((.15, 0, 1.19), .285), ((.60, 0, 1.26), .28))
ball((-.86, 0, 1.33), .30)
ball((.66, 0, 1.38), .26)
path(((.68, 0, 1.42), .25), ((.92, 0, 1.72), .19), ((1.07, 0, 1.98), .145), ((1.12, 0, 2.10), .13))        # neck
path(((1.12, 0, 2.10), .13), ((1.30, 0, 1.96), .115), ((1.47, 0, 1.78), .078), ((1.52, 0, 1.72), .07))        # head
for y in (-.06, .06):
    limb((1.09, y, 2.18), (1.08, y * 1.2, 2.31), .042, .02)
for k in range(7):                                                                                             # mane
    t = k / 6
    ball((.70 + .36 * t, .02, 1.70 + .52 * t), .07)
path(((-1.10, 0, 1.42), .09), ((-1.27, 0, 1.22), .10), ((-1.32, 0, .90), .10), ((-1.27, 0, .55), .055))      # tail
for y, dx in ((-.17, -.16), (.17, .20)):                                                                       # hind legs
    path(((-.84, y, 1.12), .20), ((-.70 + dx * .5, y, .86), .125), ((-.92 + dx, y, .52), .07), ((-.84 + dx, y, .14), .052), ((-.79 + dx, y, .05), .075))
path(((.58, -.16, 1.05), .16), ((.60, -.16, .68), .085), ((.58, -.16, .36), .058), ((.57, -.16, .12), .05), ((.61, -.16, .05), .07))
path(((.60, .16, 1.05), .16), ((.92, .16, .92), .085), ((.90, .16, .62), .055), ((.76, .16, .46), .05), ((.72, .16, .42), .065))
# the rider
path(((.02, 0, 1.52), .20), ((.04, 0, 1.75), .185), ((.05, 0, 1.98), .20), ((.05, 0, 2.12), .17), ((.06, 0, 2.27), .08))
ball((.08, 0, 2.43), .125, (1, .85, 1.15))
for y in (-1, 1):
    path(((.05, .17 * y, 1.48), .13), ((.34, .33 * y, 1.33), .11), ((.30, .37 * y, .98), .075), ((.24, .37 * y, .78), .06), ((.40, .38 * y, .74), .05))
path(((.04, .20, 2.10), .085), ((.02, .32, 1.86), .065), ((.28, .22, 1.70), .05), ((.42, .10, 1.72), .05))       # the hand with the reins
path(((.04, -.20, 2.10), .085), ((-.06, -.34, 1.88), .068), ((.02, -.42, 1.62), .055), ((.06, -.42, 1.56), .055))
path(((-.16, 0, 2.02), .12), ((-.30, 0, 1.74), .13), ((-.42, 0, 1.52), .12))                                     # the poncho behind
bpy.context.view_layer.update()
me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
ob2 = bpy.data.objects.new("horseman", me)
bpy.context.scene.collection.objects.link(ob2)
d = ob2.modifiers.new("d", "DECIMATE")
d.ratio = min(1.0, 9000 / max(1, len(me.polygons)))
bpy.context.view_layer.update()
me = bpy.data.meshes.new_from_object(ob2.evaluated_get(bpy.context.evaluated_depsgraph_get()))
me.calc_loop_triangles()
z0, z1 = min(v.co.z for v in me.vertices), max(v.co.z for v in me.vertices)
k = height / (z1 - z0)
with open(out, "w") as f:
    for v in me.vertices:
        f.write(f"v {(v.co.x - .1) * k:.3f} {v.co.y * k:.3f} {(v.co.z - z0) * k:.3f}\n")
    for t in me.loop_triangles:
        f.write("f {} {} {}\n".format(*(i + 1 for i in t.vertices)))
print("horseman", len(me.vertices), len(me.loop_triangles), "scale", round(k, 2))
if len(sys.argv) and out.endswith("test.obj"):                                                                    # a quick look
    ob.hide_render = True
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    o3 = bpy.data.objects.new("x", me); ob2.hide_render = True; bpy.context.scene.collection.objects.link(o3)
    sc = bpy.context.scene; sc.render.engine = "BLENDER_WORKBENCH"; sc.render.resolution_x, sc.render.resolution_y = 900, 700
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = (2.2, -6.2, 1.9); cam.rotation_euler = (Vector((0, 0, 1.2)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = out.replace(".obj", ".png"); bpy.ops.render.render(write_still=True)

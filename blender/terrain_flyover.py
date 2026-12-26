# A stylised 3D map shot: the camera starts straight down on a route over hills, then tilts into a low
# chase as markers travel the route to the summit. Good for "the journey" moments in a promo.
#
#   blender -b --python blender/terrain_flyover.py -- out/frames [config.json]
#   ffmpeg -framerate 30 -i out/frames/f_%04d.png -c:v libx264 -pix_fmt yuv420p -crf 14 flyover.mp4
#   STILL=60 blender -b --python ... renders one frame to check the look first.
#
# Config (all optional): {"size": [1920,1080], "seconds": 5.6, "fps": 30, "markers": 4,
#   "colors": {"low": "#4E6670", "mid": "#8FAE92", "high": "#B9C4A4", "peak": "#E9E2D0", "road": "#2C3238",
#              "route": "#FF8540", "marker": "#FF8540", "sky_low": "#F7C495", "sky_high": "#8FB0D6", "sun": "#FFD9B0"},
#   "samples": 24}
# Eevee with the Standard view transform, so brand colours come out as given (Filmic would wash them out).
import json
import math
import os
import sys

import bmesh
import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["frames"]
out = os.path.abspath(argv[0])
cfg = json.load(open(argv[1])) if len(argv) > 1 else {}
COL = {"low": "#4E6670", "mid": "#8FAE92", "high": "#B9C4A4", "peak": "#E9E2D0", "road": "#2C3238", "route": "#FF8540",
       "marker": "#FF8540", "sky_low": "#F7C495", "sky_high": "#8FB0D6", "sun": "#FFD9B0", **cfg.get("colors", {})}
W, H = cfg.get("size", [1920, 1080])
FPS = cfg.get("fps", 30)
FRAMES = max(round(cfg.get("seconds", 5.6) * FPS), 1)
MARKERS = cfg.get("markers", 4)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, FRAMES
sc.render.resolution_x, sc.render.resolution_y = W, H
try:
    sc.render.engine = "BLENDER_EEVEE"
except TypeError:  # its name in Blender 4.2 to 4.5
    sc.render.engine = "BLENDER_EEVEE_NEXT"
sc.render.image_settings.file_format = "PNG"
sc.view_settings.view_transform = "Standard"
sc.render.filepath = out + "/f_"
try:
    sc.eevee.taa_render_samples = cfg.get("samples", 24)
except Exception:
    pass


def lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)


def material(name, color, emit=0.0, rough=0.5):
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    b = mt.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(color)
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = lin(color)
        b.inputs["Emission Strength"].default_value = emit
    return mt


# ---------- terrain: a peak, two ridges and rolling ground rising toward it ----------
SUMMIT = (0.0, 46.0)


def height(x, y):
    sx, sy = SUMMIT
    peak = 11.0 * math.exp(-(((x - sx) ** 2) / 520 + ((y - sy) ** 2) / 420))
    ridge = 3.0 * math.exp(-(((x + 18) ** 2) / 140)) * (0.5 + 0.5 * math.sin(y * 0.09))
    ridge2 = 2.6 * math.exp(-(((x - 20) ** 2) / 160)) * (0.5 + 0.5 * math.cos(y * 0.07 + 1))
    rolls = 0.9 * math.sin(0.17 * x + 0.4) * math.cos(0.13 * y) + 0.45 * math.sin(0.41 * x + 1.3) * math.sin(0.37 * y + 0.2)
    return peak + ridge + ridge2 + rolls + 0.06 * (y + 30)


N, X0, X1, Y0, Y1 = 190, -55.0, 55.0, -75.0, 85.0
verts = [(X0 + (X1 - X0) * i / N, Y0 + (Y1 - Y0) * j / N, 0) for j in range(N + 1) for i in range(N + 1)]
verts = [(x, y, height(x, y)) for x, y, _ in verts]
faces = [(j * (N + 1) + i, j * (N + 1) + i + 1, j * (N + 1) + i + N + 2, j * (N + 1) + i + N + 1) for j in range(N) for i in range(N)]
me = bpy.data.meshes.new("terrain")
me.from_pydata(verts, [], faces)
me.update()
for p in me.polygons:
    p.use_smooth = True
terrain = bpy.data.objects.new("terrain", me)
sc.collection.objects.link(terrain)

m = bpy.data.materials.new("terrain")  # colour by height: valley -> slopes -> pale summit
m.use_nodes = True
nt = m.node_tree
bsdf = nt.nodes["Principled BSDF"]
bsdf.inputs["Roughness"].default_value = 0.9
geo, sep, mr, ramp = (nt.nodes.new(t) for t in ("ShaderNodeNewGeometry", "ShaderNodeSeparateXYZ", "ShaderNodeMapRange", "ShaderNodeValToRGB"))
mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.0, 16.0
cr = ramp.color_ramp
cr.elements[0].position, cr.elements[0].color = 0.0, lin(COL["low"])
cr.elements[1].position, cr.elements[1].color = 0.45, lin(COL["mid"])
cr.elements.new(0.8).color = lin(COL["high"])
cr.elements.new(1.0).color = lin(COL["peak"])
nt.links.new(geo.outputs["Position"], sep.inputs[0])
nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
terrain.data.materials.append(m)


# ---------- the route: a switchback from the valley to the summit ----------
def route_xy(t):
    return 7.5 * math.sin(t * math.pi * 4.2) * (1 - 0.55 * t), -24 + t * (SUMMIT[1] - 2 + 24)


path = [route_xy(k / 900) for k in range(901)]
cum = [0.0]
for k in range(1, len(path)):
    cum.append(cum[-1] + math.dist(path[k], path[k - 1]))
TOTAL = cum[-1]


def at_dist(d):
    d = max(0.0, min(TOTAL, d))
    lo, hi = 0, len(cum) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        lo, hi = (mid, hi) if cum[mid] < d else (lo, mid)
    f = 0 if cum[hi] == cum[lo] else (d - cum[lo]) / (cum[hi] - cum[lo])
    return path[lo][0] + (path[hi][0] - path[lo][0]) * f, path[lo][1] + (path[hi][1] - path[lo][1]) * f


def ribbon(name, half, lift, mat, step=3):
    bm, prev = bmesh.new(), None
    for k in range(0, len(path), step):
        x, y = path[k]
        x2, y2 = path[min(k + 1, len(path) - 1)]
        x1, y1 = path[max(k - 1, 0)]
        L = math.hypot(x2 - x1, y2 - y1) or 1
        nx, ny = -(y2 - y1) / L, (x2 - x1) / L
        a, b = (x + nx * half, y + ny * half), (x - nx * half, y - ny * half)
        va, vb = bm.verts.new((*a, height(*a) + lift)), bm.verts.new((*b, height(*b) + lift))
        if prev:
            bm.faces.new((prev[0], prev[1], vb, va))
        prev = (va, vb)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    o = bpy.data.objects.new(name, mesh)
    sc.collection.objects.link(o)
    o.data.materials.append(mat)


ribbon("road", 0.75, 0.06, material("road", COL["road"], rough=0.7))
ribbon("route", 0.28, 0.09, material("route", COL["route"], emit=0.6, rough=0.7))

# ---------- markers: map pins that travel the route in a line ----------
pin_mat, face_mat, ink = material("pin", COL["marker"], 0.35, 0.4), material("face", "#FFFFFF", 0.15, 0.4), material("ink", "#111417")


def make_pin(i, s=1.25):
    root = bpy.data.objects.new(f"pin{i}", None)
    sc.collection.objects.link(root)
    parts = []
    bpy.ops.mesh.primitive_cone_add(radius1=0.42 * s, depth=1.3 * s, location=(0, 0, 0.65 * s), rotation=(math.pi, 0, 0))
    parts.append((bpy.context.object, pin_mat))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.62 * s, location=(0, 0, 1.55 * s))
    parts.append((bpy.context.object, pin_mat))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.36 * s, location=(0, 0, 1.92 * s))
    face = bpy.context.object
    face.scale = (1, 1, 0.55)
    parts.append((face, face_mat))
    for o, mt in parts:
        o.data.materials.append(mt)
        o.parent = root
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.shade_smooth()
    return root


def sstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


START, END, GAP = 10.0, TOTAL - 6.0, 3.4
pins = [make_pin(i) for i in range(MARKERS)]
positions = {}
for f in range(1, FRAMES + 1):
    k = sstep((f - 1) / max(FRAMES - 1, 1))
    pos = [at_dist(START - i * GAP + (END - START) * k) for i in range(MARKERS)]
    positions[f] = pos
    for p, (x, y) in zip(pins, pos):
        p.location = (x, y, height(x, y) + 0.05)
        p.keyframe_insert("location", frame=f)

# a flag at the summit
fx, fy = at_dist(TOTAL)
fz = height(fx, fy)
bpy.ops.mesh.primitive_cylinder_add(radius=0.09, depth=4.2, location=(fx, fy, fz + 2.1))
bpy.context.object.data.materials.append(ink)
bpy.ops.mesh.primitive_plane_add(size=1, location=(fx + 0.9, fy, fz + 3.6), rotation=(math.pi / 2, 0, 0))
bpy.context.object.scale = (1.8, 1.1, 1)
bpy.context.object.data.materials.append(pin_mat)

# ---------- sky: a warm horizon into blue; a low sun ----------
world = bpy.data.worlds.new("sky")
sc.world = world
world.use_nodes = True
wn = world.node_tree
tc, wsep, wramp = wn.nodes.new("ShaderNodeTexCoord"), wn.nodes.new("ShaderNodeSeparateXYZ"), wn.nodes.new("ShaderNodeValToRGB")
wr = wramp.color_ramp
wr.elements[0].position, wr.elements[0].color = 0.0, lin(COL["sky_low"])
wr.elements[1].position, wr.elements[1].color = (0.32 if H > W else 0.16), lin(COL["sky_high"])
wn.links.new(tc.outputs["Generated"], wsep.inputs[0])
wn.links.new(wsep.outputs["Z"], wramp.inputs["Fac"])
wn.links.new(wramp.outputs["Color"], wn.nodes["Background"].inputs[0])
sun = bpy.data.lights.new("sun", "SUN")
sun.energy, sun.color, sun.angle = 4.0, lin(COL["sun"])[:3], math.radians(3)
so = bpy.data.objects.new("sun", sun)
sc.collection.objects.link(so)
so.rotation_euler = (math.radians(72), 0, math.radians(-125))

# ---------- camera: top-down map, tilting into a high chase that looks toward the summit ----------
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.clip_end = 1000
cam.data.lens = 28 if H > W else 22
target = bpy.data.objects.new("target", None)
sc.collection.objects.link(target)
trk = cam.constraints.new("TRACK_TO")
trk.target, trk.up_axis, trk.track_axis = target, "UP_Y", "TRACK_NEGATIVE_Z"


def mix(a, b, t):
    return a + (b - a) * sstep(t)


TILT = max(round(FRAMES * 0.24), 2)
for f in range(1, FRAMES + 1, 2):
    pts = positions[f]
    cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    cz = height(cx, cy)
    late = sstep((f - FRAMES * 0.6) / (FRAMES * 0.4))
    target.location = (mix(cx, SUMMIT[0], late * 0.5), mix(cy, SUMMIT[1], late * 0.6),
                       mix(cz, height(*SUMMIT) * 0.85, late * 0.6) + (0 if H > W else 2.5) * min(1.0, f / FRAMES * 2))
    target.keyframe_insert("location", frame=f)
    x0, y0 = positions[1][0]
    top = (x0, y0 - 0.5, height(x0, y0) + 42)
    high = (cx + 8.0, cy - 24.0, cz + 18.0 - 6.0 * late)
    cam.location = tuple(mix(top[i], high[i], (f - 1) / (TILT - 1)) for i in range(3))
    cam.keyframe_insert("location", frame=f)

os.makedirs(out, exist_ok=True)
if os.environ.get("STILL"):
    sc.frame_set(int(os.environ["STILL"]))
    sc.render.filepath = f"{out}/still_{os.environ['STILL']}.png"
    bpy.ops.render.render(write_still=True)
else:
    bpy.ops.render.render(animation=True)

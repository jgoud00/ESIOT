"""Draws the pump installation and saves viewer/assets/pump.glb. Illustration only, not to scale.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup --python scripts/build_pump_model.py
"""
import math
from pathlib import Path

import bpy
from mathutils import Vector

OUT = Path(__file__).resolve().parents[1] / "viewer/assets/pump.glb"
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
X = (0, math.pi / 2, 0)  # turns a cylinder to lie along x


def material(name, colour, alpha=1.):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    s = m.node_tree.nodes["Principled BSDF"]
    s.inputs["Base Color"].default_value = (*colour, 1)
    s.inputs["Alpha"].default_value = alpha
    s.inputs["Roughness"].default_value = .5
    if alpha < 1:
        m.surface_render_method = "BLENDED"
    return m


STEEL, DARK, BLUE, PIPE, RED, WATER, GLASS, FLOOR, WHITE, COPPER = (material(*a) for a in (
    ("steel", (.62, .65, .68)), ("dark", (.10, .11, .13)), ("blue", (.05, .20, .48)), ("pipe", (.33, .40, .46)), ("red", (.70, .08, .06)), ("water", (.10, .42, .80), .6),
    ("glass", (.70, .78, .82), .22), ("floor", (.46, .45, .42)), ("white", (.85, .86, .87)), ("copper", (.75, .38, .18))))


def put(name, mat, smooth=False):
    o = bpy.context.object
    o.name = o.data.name = name
    o.data.materials.append(mat)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if smooth:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
    return o


def box(name, at, size, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at)
    bpy.context.object.scale = size
    return put(name, mat)


def rod(name, at, r, length, mat, turn=(0, 0, 0), sides=40):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=length, location=at, rotation=turn, vertices=sides)
    return put(name, mat, True)


def ring(name, at, big, small, mat, turn=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(location=at, major_radius=big, minor_radius=small, rotation=turn, major_segments=40, minor_segments=12)
    return put(name, mat, True)


def join(name, parts):
    """One object whose origin is that of the first part."""
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    parts[0].name = parts[0].data.name = name
    return parts[0]


def pipe(name, points, r, mat):
    parts = []
    for a, b in zip(points, points[1:]):
        a, b = Vector(a), Vector(b)
        parts.append(rod(name, (a + b) / 2, r, (b - a).length, mat, (b - a).to_track_quat("Z", "Y").to_euler(), 28))
    for p in points[1:-1]:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r * 1.02, location=p, segments=28, ring_count=14)
        parts.append(put(name, mat, True))
    return join(name, parts)


# The floor stops beside the sump
box("floor", (1.35, 0, -.06), (4.3, 2.2, .12), FLOOR)
box("plinth", (.85, 0, .06), (2.1, .8, .12), WHITE)

# Sump, with water that is scaled from its bottom
walls = [box("sump", (-1.9, y, -.55), (1.7, .04, 1.5), GLASS) for y in (-.75, .75)] + [box("sump", (x, 0, -.55), (.04, 1.5, 1.5), GLASS) for x in (-2.75, -1.05)]
join("sump", walls)
box("sump_bottom", (-1.9, 0, -1.33), (1.78, 1.58, .06), FLOOR)
w = box("water", (-1.9, 0, -.8), (1.64, 1.44, 1), WATER)
for v in w.data.vertices:
    v.co.z += .5
w.location.z = -1.3

# Pump, suction and delivery
pipe("suction_pipe", [(-1.9, 0, -1.1), (-1.9, 0, .5), (-.12, 0, .5)], .075, PIPE)
rod("strainer", (-1.9, 0, -1.14), .12, .16, DARK)
rod("casing", (0, 0, .5), .36, .22, BLUE, X)
rod("casing_flange", (.13, 0, .5), .40, .05, BLUE, X)
rod("outlet_flange", (0, 0, .93), .13, .05, BLUE)
pipe("delivery_pipe", [(0, 0, .80), (0, 0, 2.05), (2.55, 0, 2.05), (2.55, 0, 1.80)], .065, PIPE)
rod("valve_body", (0, 0, 1.38), .12, .24, COPPER)
rod("valve_stem", (0, -.18, 1.38), .02, .22, STEEL, (math.pi / 2, 0, 0))
ring("valve_wheel", (0, -.30, 1.38), .13, .018, RED, (math.pi / 2, 0, 0))

# Shaft with coupling bolts, so that turning is visible. Its origin lies on the axis
s = [rod("shaft", (.40, 0, .5), .045, .60, STEEL, X), rod("shaft", (.40, 0, .5), .13, .13, STEEL, X)]
s += [rod("shaft", (.40, .10 * math.cos(a), .5 + .10 * math.sin(a)), .022, .17, RED if k == 0 else DARK, X, 12) for k, a in enumerate(math.radians(90 * n) for n in range(4))]
join("shaft", s)

# Motor
rod("motor", (1.18, 0, .5), .30, .95, BLUE, X)
fins = [box("motor_fins", (1.18, .315 * math.cos(a), .5 + .315 * math.sin(a)), (.80, .05, .05), BLUE) for a in (math.radians(20 * n + 10) for n in range(18))]
join("motor_fins", fins)
rod("fan_cover", (1.71, 0, .5), .31, .14, DARK, X)
box("motor_foot", (1.18, 0, .16), (.60, .56, .10), BLUE)
box("terminal_box", (1.18, 0, .87), (.28, .24, .15), DARK)

# Starter panel. The bridge of the contactor moves along x
box("panel", (2.75, .30, .62), (.07, .95, 1.0), WHITE)
box("panel_post", (2.75, .30, .06), (.10, .12, .24), DARK)
join("contacts_fixed", [box("contacts_fixed", (2.68, y, z), (.09, .10, .14), COPPER) for y in (.05, .30, .55) for z in (.48, .80)])
join("contact_bridge", [box("contact_bridge", (2.61, .30, .64), (.03, .70, .06), DARK)] + [box("contact_bridge", (2.625, y, .64), (.02, .08, .44), COPPER) for y in (.05, .30, .55)])
pipe("cable", [(2.72, .30, .15), (2.40, .30, .03), (1.45, .30, .14), (1.30, .10, .84)], .02, DARK)

# One drop, copied by the viewer
bpy.ops.mesh.primitive_uv_sphere_add(radius=.05, location=(0, 0, 0), segments=12, ring_count=8)
put("drop", WATER, True)

OUT.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(OUT), export_format="GLB", export_yup=True, export_apply=True, export_texcoords=False, export_animations=False)
print("saved", OUT, OUT.stat().st_size)

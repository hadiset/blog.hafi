"""Hero asset for hadiset.com: isometric low-poly composition.

A laptop on a platform, floating UI cards and geometric shapes, in Catppuccin
Mocha navy tones with blue and peach (orange) accents.

Run headless from the repo root:

    blender --background --factory-startup --python 3d/scripts/hero.py

or inside a live Blender (e.g. through MCP):

    exec(open("3d/scripts/hero.py").read(), {"__name__": "__main__", "__file__": "<abs path>"})

Everything is built in a dedicated scene named "hero"; other scenes in the open
file are left alone. Re-running clears and rebuilds only that scene.

Output:
    3d/renders/hero.png       preview on a solid background (not deployed)
    public/models/hero.glb    final model, served at /models/hero.glb

Object names are stable so the site can animate them:
    hero_card_*   floating cards (bob them)
    hero_shape_*  floating shapes (spin/bob them)
"""

import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

NAME = "hero"
PREFIX = "hero_"
ROOT = Path(__file__).resolve().parents[2]
RENDER = ROOT / "3d" / "renders" / f"{NAME}.png"
MODEL = ROOT / "public" / "models" / f"{NAME}.glb"


# --------------------------------------------------------------------------- palette


def hex_color(value):
    """Catppuccin hex (sRGB) -> linear RGBA, which is what Blender colors expect."""
    srgb = [int(value.lstrip("#")[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
    return (*lin, 1.0)


# Catppuccin Mocha, see docs/design-guide.md.
CRUST = "#11111b"
MANTLE = "#181825"
BASE = "#1e1e2e"
SURFACE0 = "#313244"
SURFACE1 = "#45475a"
OVERLAY0 = "#6c7086"
TEXT = "#cdd6f4"
BLUE = "#89b4fa"
SAPPHIRE = "#74c7ec"
PEACH = "#fab387"


# --------------------------------------------------------------------------- scene


def get_scene():
    """Return an empty "hero" scene, without touching any other scene."""
    scene = bpy.data.scenes.get(NAME) or bpy.data.scenes.new(NAME)
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for block in list(coll):
            if block.name.startswith(PREFIX) and block.users == 0:
                coll.remove(block)
    return scene


def socket(node, identifier):
    return next(s for s in node.inputs if s.identifier == identifier)


_materials = {}


def mat(color, rough=0.6, emit=0.0):
    key = (color, rough, emit)
    if key in _materials:
        return _materials[key]
    m = bpy.data.materials.new(f"{PREFIX}{color.lstrip('#')}{'_glow' if emit else ''}")
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    socket(bsdf, "Base Color").default_value = hex_color(color)
    socket(bsdf, "Roughness").default_value = rough
    if emit:
        socket(bsdf, "Emission Color").default_value = hex_color(color)
        socket(bsdf, "Emission Strength").default_value = emit
    _materials[key] = m
    return m


class Builder:
    def __init__(self, scene):
        self.scene = scene

    def link(self, obj, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
        self.scene.collection.objects.link(obj)
        obj.location = loc
        obj.rotation_euler = [math.radians(a) for a in rot]
        if parent:
            obj.parent = parent
        return obj

    def group(self, name, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
        empty = bpy.data.objects.new(PREFIX + name, None)
        empty.empty_display_size = 0.2
        return self.link(empty, parent, loc, rot)

    def mesh(self, name, bm, material, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
        me = bpy.data.meshes.new(PREFIX + name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(material)
        return self.link(bpy.data.objects.new(PREFIX + name, me), parent, loc, rot)


# --------------------------------------------------------------------------- geometry


def box(size, center=(0, 0, 0), bevel=0.0, segments=2, bevel_axis=None, bm=None):
    """Axis-aligned box. bevel_axis="y" rounds only edges parallel to Y (card corners)."""
    bm = bm or bmesh.new()
    geom = bmesh.ops.create_cube(bm, size=1.0)
    verts = geom["verts"]
    sx, sy, sz = size
    for v in verts:
        v.co = Vector((v.co.x * sx + center[0], v.co.y * sy + center[1], v.co.z * sz + center[2]))
    if bevel:
        edges = {e for v in verts for e in v.link_edges}
        if bevel_axis:
            i = "xyz".index(bevel_axis)
            edges = {e for e in edges if abs((e.verts[1].co - e.verts[0].co)[i]) > 1e-6}
        bmesh.ops.bevel(
            bm, geom=list(edges), offset=bevel, offset_type="OFFSET",
            segments=segments, profile=0.5, affect="EDGES",
        )
    return bm


def disc(radius, depth, center, segments=16, bm=None):
    """Cylinder whose axis is Y (faces the front of a card)."""
    bm = bm or bmesh.new()
    geom = bmesh.ops.create_cone(
        bm, cap_ends=True, segments=segments, radius1=radius, radius2=radius, depth=depth,
        matrix=Matrix.Translation(center) @ Matrix.Rotation(math.radians(90), 4, "X"),
    )
    return bm


def icosphere(radius, subdivisions=1):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=radius)
    return bm


def cone(radius, depth, segments=4):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, segments=segments, radius1=radius, radius2=0, depth=depth,
        matrix=Matrix.Translation((0, 0, depth / 2)),
    )
    return bm


def torus(major, minor, major_seg=16, minor_seg=8):
    bm = bmesh.new()
    rings = []
    for i in range(major_seg):
        a = 2 * math.pi * i / major_seg
        ring = []
        for j in range(minor_seg):
            b = 2 * math.pi * j / minor_seg
            r = major + minor * math.cos(b)
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), minor * math.sin(b))))
        rings.append(ring)
    for i in range(major_seg):
        for j in range(minor_seg):
            a, b = rings[i], rings[(i + 1) % major_seg]
            bm.faces.new((a[j], b[j], b[(j + 1) % minor_seg], a[(j + 1) % minor_seg]))
    return bm


# Isometric helpers. The camera looks from the front-right (+X, -Y, +Z), so on screen
# "right" is the world direction (1, 1) and "towards the viewer" is (1, -1).
R = Vector((1, 1, 0)).normalized()
F = Vector((1, -1, 0)).normalized()
FACE = 45  # Z rotation that turns an object's -Y front towards the camera


def place(right, front, z):
    p = R * right + F * front
    return (p.x, p.y, z)


# --------------------------------------------------------------------------- model


def build_platform(b):
    b.mesh("platform", box((4.6, 4.6, 0.3), (0, 0, -0.15), bevel=0.05), mat(BASE, 0.8))
    b.mesh("platform_top", box((3.9, 3.9, 0.04), (0, 0, 0.02), bevel=0.015), mat(SURFACE0, 0.8))
    # Peach accent strip along the front edges.
    b.mesh("platform_edge", box((4.62, 0.05, 0.05), (0, -2.3, -0.06)), mat(PEACH, 0.5, 0.6),
           rot=(0, 0, 0))
    b.mesh("platform_edge_r", box((0.05, 4.62, 0.05), (2.3, 0, -0.06)), mat(PEACH, 0.5, 0.6))


def build_laptop(b):
    w, d, t = 1.8, 1.2, 0.07
    top = 0.04
    lap = b.group("laptop", loc=place(-0.15, 0.1, top), rot=(0, 0, FACE - 18))

    b.mesh("laptop_base", box((w, d, t), (0, 0, t / 2), bevel=0.025), mat(SURFACE1, 0.5), lap)
    b.mesh("laptop_deck", box((w - 0.2, 0.62, 0.01), (0, 0.17, t)), mat(CRUST, 0.7), lap)

    keys = bmesh.new()
    cols, rows, k, gap = 13, 4, 0.09, 0.025
    x0 = -(cols * k + (cols - 1) * gap) / 2 + k / 2
    for r in range(rows):
        for c in range(cols):
            box((k, k, 0.018), (x0 + c * (k + gap), 0.39 - r * (k + gap), t + 0.012), bm=keys)
    b.mesh("laptop_keys", keys, mat(SURFACE0, 0.6), lap)
    b.mesh("laptop_trackpad", box((0.55, 0.3, 0.008), (0, -0.34, t)), mat(SURFACE0, 0.4), lap)

    # Lid hinged at the back edge, tilted back 15 degrees.
    lid_h = 1.15
    lid = b.group("laptop_lid", lap, loc=(0, d / 2 - 0.03, t), rot=(-15, 0, 0))
    b.mesh("laptop_lid_shell", box((w, 0.05, lid_h), (0, 0.025, lid_h / 2), bevel=0.025),
           mat(SURFACE1, 0.5), lid)
    b.mesh("laptop_screen", box((w - 0.12, 0.01, lid_h - 0.12), (0, -0.002, lid_h / 2)),
           mat(CRUST, 0.3, 0.2), lid)

    # Code lines on the screen, grouped by color: (indent, length, color) per row.
    rows_spec = [
        (0, 0.45, PEACH), (0, 0.9, BLUE), (1, 0.7, TEXT), (1, 0.5, SAPPHIRE),
        (2, 0.8, BLUE), (2, 0.35, PEACH), (1, 0.6, TEXT), (0, 0.3, BLUE),
        (0, 0.75, SAPPHIRE), (1, 0.55, PEACH),
    ]
    by_color = {}
    left = -(w - 0.12) / 2 + 0.1
    for i, (indent, length, color) in enumerate(rows_spec):
        z = lid_h - 0.16 - i * 0.085
        x = left + indent * 0.12 + length / 2
        box((length, 0.01, 0.035), (x, -0.009, z), bm=by_color.setdefault(color, bmesh.new()))
    for color, bm in by_color.items():
        b.mesh(f"laptop_code_{color.lstrip('#')}", bm, mat(color, 0.4, 2.0), lid)


def card_body(b, name, w, h, loc, rot_extra=0.0):
    g = b.group(f"card_{name}", loc=loc, rot=(0, 0, FACE + rot_extra))
    b.mesh(f"card_{name}_body", box((w, 0.05, h), bevel=0.07, segments=3, bevel_axis="y"),
           mat(SURFACE0, 0.55), g)
    return g


def build_cards(b):
    fy = -0.03  # front face of a card body

    # Bar chart card (screen left).
    w, h = 1.1, 0.8
    g = card_body(b, "chart", w, h, place(-1.75, -0.2, 1.55), -12)
    b.mesh("card_chart_title", box((0.4, 0.015, 0.05), (-w / 2 + 0.3, fy, h / 2 - 0.13)),
           mat(OVERLAY0, 0.6), g)
    bars_blue, bars_peach = bmesh.new(), bmesh.new()
    heights = [0.22, 0.34, 0.28, 0.46, 0.38]
    for i, bh in enumerate(heights):
        x = -w / 2 + 0.2 + i * 0.17
        target = bars_peach if i == 3 else bars_blue
        box((0.1, 0.03, bh), (x, fy - 0.01, -h / 2 + 0.1 + bh / 2), bm=target)
    b.mesh("card_chart_bars", bars_blue, mat(BLUE, 0.4, 0.4), g)
    b.mesh("card_chart_peak", bars_peach, mat(PEACH, 0.4, 0.6), g)

    # Profile card (screen right, high).
    w, h = 1.0, 0.7
    g = card_body(b, "profile", w, h, place(1.55, -0.5, 1.9), 10)
    b.mesh("card_profile_avatar", disc(0.14, 0.03, (-w / 2 + 0.24, fy - 0.01, 0.08)),
           mat(PEACH, 0.4, 0.5), g)
    b.mesh("card_profile_name", box((0.4, 0.015, 0.055), (0.12, fy, 0.14)), mat(TEXT, 0.5), g)
    b.mesh("card_profile_role", box((0.3, 0.015, 0.04), (0.07, fy, 0.02)), mat(OVERLAY0, 0.6), g)
    b.mesh("card_profile_button",
           box((0.5, 0.03, 0.12), (0, fy - 0.01, -h / 2 + 0.14), bevel=0.05, segments=3,
               bevel_axis="y"),
           mat(BLUE, 0.4, 0.4), g)

    # Small notification card (screen right, low, closer to the viewer).
    w, h = 0.9, 0.36
    g = card_body(b, "notify", w, h, place(1.85, 0.5, 0.85), -8)
    b.mesh("card_notify_icon",
           box((0.18, 0.03, 0.18), (-w / 2 + 0.17, fy - 0.01, 0), bevel=0.04, segments=2,
               bevel_axis="y"),
           mat(PEACH, 0.4, 0.6), g)
    b.mesh("card_notify_line1", box((0.48, 0.015, 0.045), (0.12, fy, 0.05)), mat(TEXT, 0.5), g)
    b.mesh("card_notify_line2", box((0.32, 0.015, 0.035), (0.04, fy, -0.05)), mat(OVERLAY0, 0.6), g)


def build_shapes(b):
    b.mesh("shape_ico", icosphere(0.26), mat(PEACH, 0.45, 0.15), loc=place(-0.9, -1.3, 2.3))
    b.mesh("shape_torus", torus(0.28, 0.08), mat(BLUE, 0.4, 0.1), loc=place(0.6, -1.2, 2.5),
           rot=(60, 15, 20))
    b.mesh("shape_gem", icosphere(0.13, 0), mat(SAPPHIRE, 0.4, 0.2), loc=place(2.35, -0.3, 1.6))
    # Shapes resting on the platform.
    b.mesh("shape_pyramid", cone(0.32, 0.5), mat(BLUE, 0.5), loc=place(-1.75, 0.5, 0.04),
           rot=(0, 0, 20))
    b.mesh("shape_cube_a", box((0.38, 0.38, 0.38), (0, 0, 0.19), bevel=0.02),
           mat(SURFACE1, 0.6), loc=place(-0.9, 1.6, 0.04), rot=(0, 0, 25))
    b.mesh("shape_cube_b", box((0.22, 0.22, 0.22), (0, 0, 0.11), bevel=0.015),
           mat(PEACH, 0.5, 0.3), loc=place(-0.9, 1.6, 0.42), rot=(0, 0, 60))
    b.mesh("shape_cylinder", disc(0.2, 0.12, (0, 0, 0)), mat(SAPPHIRE, 0.5),
           loc=place(1.3, 1.4, 0.1), rot=(90, 0, 0))


# --------------------------------------------------------------------------- preview


def setup_preview(b):
    scene = b.scene
    world = bpy.data.worlds.get(PREFIX + "world") or bpy.data.worlds.new(PREFIX + "world")
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    socket(bg, "Color").default_value = hex_color(MANTLE)
    socket(bg, "Strength").default_value = 1.0
    scene.world = world

    cam_data = bpy.data.cameras.new(PREFIX + "camera")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 7.4
    target = Vector((0, 0, 0.55))
    cam = b.link(bpy.data.objects.new(PREFIX + "camera", cam_data),
                 loc=target + Vector((1, -1, 1)) * 20, rot=(54.736, 0, 45))
    scene.camera = cam

    sun = bpy.data.lights.new(PREFIX + "sun", "SUN")
    sun.energy = 3.0
    b.link(bpy.data.objects.new(PREFIX + "sun", sun), rot=(40, 10, -20))
    fill = bpy.data.lights.new(PREFIX + "fill", "AREA")
    fill.energy = 300
    fill.size = 4
    fill.color = hex_color(BLUE)[:3]
    b.link(bpy.data.objects.new(PREFIX + "fill", fill), loc=(4, -4, 3), rot=(60, 0, 45))

    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    try:
        scene.render.engine = next((e for e in engines if "EEVEE" in e), engines[0])
    except TypeError:
        pass
    try:
        scene.view_settings.view_transform = "Standard"
    except TypeError:
        pass
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(RENDER)


def in_scene(scene, fn):
    """Run an operator with `scene` as the context scene, live or headless."""
    window = bpy.context.window
    if window:
        previous = window.scene
        window.scene = scene
        try:
            return fn()
        finally:
            window.scene = previous
    with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
        return fn()


def triangle_count(scene):
    deps = bpy.context.evaluated_depsgraph_get()
    total = 0
    for obj in scene.objects:
        if obj.type == "MESH":
            ev = obj.evaluated_get(deps)
            mesh = ev.to_mesh()
            mesh.calc_loop_triangles()
            total += len(mesh.loop_triangles)
            ev.to_mesh_clear()
    return total


def render(scene, path=RENDER, transparent=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(path)
    scene.render.film_transparent = transparent
    scene.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    in_scene(scene, lambda: bpy.ops.render.render(write_still=True, scene=scene.name))


def export_glb(scene):
    layer = scene.view_layers[0]
    for obj in scene.objects:
        obj.select_set(obj.type in {"MESH", "EMPTY"}, view_layer=layer)
    MODEL.parent.mkdir(parents=True, exist_ok=True)
    in_scene(scene, lambda: bpy.ops.export_scene.gltf(
        filepath=str(MODEL),
        export_format="GLB",
        use_selection=True,
        use_active_scene=True,  # default exports every scene in the file
        export_apply=True,  # bake modifiers
        export_yup=True,  # glTF convention: +Y up
    ))


def main(do_render=True, do_export=True):
    _materials.clear()
    scene = get_scene()
    b = Builder(scene)
    build_platform(b)
    build_laptop(b)
    build_cards(b)
    build_shapes(b)
    setup_preview(b)
    tris = triangle_count(scene)
    if do_render:
        render(scene)
    if do_export:
        export_glb(scene)
    print(f"render: {RENDER}\nmodel:  {MODEL}\ntris:   {tris}"
          + ("  (OVER 50k BUDGET)" if tris > 50_000 else ""))


if __name__ == "__main__":
    main()

import os
import math
import bpy
import bmesh
from mathutils import Vector, Euler

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")
os.makedirs(OUT_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_material(name, color, roughness=0.35, metallic=0.0, alpha=1.0, emission=None):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        if "Roughness" in bsdf.inputs:
            bsdf.inputs["Roughness"].default_value = roughness
        if "Metallic" in bsdf.inputs:
            bsdf.inputs["Metallic"].default_value = metallic
        if "Alpha" in bsdf.inputs:
            bsdf.inputs["Alpha"].default_value = alpha
        if emission and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = 0.35
    if alpha < 1.0:
        mat.blend_method = "BLEND"
    return mat


def smooth_and_subsurf(obj, levels=2):
    for poly in obj.data.polygons:
        poly.use_smooth = True
    mod = obj.modifiers.new(name="Subsurf", type="SUBSURF")
    mod.levels = levels
    mod.render_levels = levels


def add_eye(parent, x, y, z, radius=0.065):
    white_mat = make_material("EyeWhite", (0.98, 0.98, 0.99), roughness=0.15)
    pupil_mat = make_material("EyePupil", (0.04, 0.06, 0.1), roughness=0.1)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=radius, location=(x, z, -y))
    ew = bpy.context.active_object
    ew.data.materials.append(white_mat)
    ew.parent = parent

    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=10, radius=radius * 0.56, location=(x * 1.12, z + radius * 0.55, -y - radius * 0.15))
    ep = bpy.context.active_object
    ep.data.materials.append(pupil_mat)
    ep.parent = parent


def export_glb(root_obj, filename):
    bpy.ops.object.select_all(action="DESELECT")
    root_obj.select_set(True)
    for child in root_obj.children_recursive:
        child.select_set(True)
    filepath = os.path.join(OUT_DIR, filename)
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
    )
    print("Exported:", filepath)


def create_curve_tube(name, points, radii, mat, parent):
    curve_data = bpy.data.curves.new(name=name, type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.resolution_u = 10
    spline = curve_data.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for i, (pt, rad) in enumerate(zip(points, radii)):
        bp = spline.bezier_points[i]
        bp.co = pt
        bp.radius = rad
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    curve_data.bevel_depth = 1.0
    curve_data.bevel_resolution = 4
    obj = bpy.data.objects.new(name, curve_data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    obj.parent = parent
    return obj


# Note on coordinate system:
# With export_yup=True, Blender (X, Y, Z) -> glTF (X, Z, -Y).
# So in Blender:
#   X = left/right
#   Y = backward(+Y) / forward(-Y)  -> so forward nose is -Y, tail is +Y!
#   Z = up(+Z) / down(-Z)


def build_fish(filename, body_color, fin_color, length_scale=1.55, width_scale=0.72, height_scale=0.85, striped=False, sword=False, puffer=False):
    clear_scene()
    root = bpy.data.objects.new("Root", None)
    bpy.context.collection.objects.link(root)

    body_mat = make_material("BodyMat", body_color, roughness=0.28)
    fin_mat = make_material("FinMat", fin_color, roughness=0.38)

    # Sculpted Fish Body
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18, radius=0.36)
    body = bpy.context.active_object
    body.scale = (width_scale, length_scale, height_scale)
    bpy.ops.object.transform_apply(scale=True)

    # Taper tail (+Y) and shape snout (-Y)
    bm = bmesh.new()
    bm.from_mesh(body.data)
    for v in bm.verts:
        t = v.co.y / (0.36 * length_scale)
        if t > 0:
            # Taper toward tail
            factor = max(0.22, 1.0 - 0.72 * (t ** 1.3))
            v.co.x *= factor
            v.co.z *= factor * 1.05
        else:
            # Gentle snout taper
            factor = max(0.35, 1.0 - 0.45 * (abs(t) ** 1.5))
            v.co.x *= factor
            v.co.z *= factor
    bm.to_mesh(body.data)
    bm.free()

    smooth_and_subsurf(body, levels=1)
    body.data.materials.append(body_mat)
    body.parent = root

    if striped:
        stripe_mat = make_material("StripeMat", (0.98, 0.98, 0.99), roughness=0.25)
        for y_pos, r in [(-0.22, 0.25), (0.02, 0.31), (0.24, 0.22)]:
            bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=0.09, location=(0, y_pos, 0), rotation=(math.pi / 2, 0, 0))
            st = bpy.context.active_object
            st.scale = (width_scale * 1.04, 1.0, height_scale * 1.02)
            st.data.materials.append(stripe_mat)
            st.parent = root

    if sword:
        bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.055, radius2=0.005, depth=0.72, location=(0, -0.78, 0.02), rotation=(math.pi / 2, 0, 0))
        sw = bpy.context.active_object
        sw.data.materials.append(fin_mat)
        sw.parent = root

    if puffer:
        for i in range(18):
            phi = math.acos(1 - 2 * (i + 0.5) / 18)
            theta = math.pi * (1 + math.sqrt(5)) * i
            sx = math.sin(phi) * math.cos(theta)
            sy = math.sin(phi) * math.sin(theta)
            sz = math.cos(phi)
            if sy < -0.65:
                continue
            pos = Vector((sx * 0.34 * width_scale, sy * 0.34 * length_scale, sz * 0.34 * height_scale))
            rot = pos.normalized().to_track_quat("Z", "Y").to_euler()
            bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.038, radius2=0.003, depth=0.14, location=pos, rotation=rot)
            sp = bpy.context.active_object
            sp.data.materials.append(fin_mat)
            sp.parent = root

    # Forked Tail Fin (+Y)
    tail_y = 0.36 * length_scale * 0.88
    bpy.ops.mesh.primitive_cube_add(size=0.3)
    tail = bpy.context.active_object
    tail.scale = (0.1, 1.1, 1.2)
    bpy.ops.object.transform_apply(scale=True)
    bm = bmesh.new()
    bm.from_mesh(tail.data)
    for v in bm.verts:
        if v.co.y > 0:
            v.co.z *= 1.85
            if abs(v.co.z) < 0.08:
                v.co.y *= 0.45
    bm.to_mesh(tail.data)
    bm.free()
    tail.location = (0, tail_y + 0.14, 0)
    smooth_and_subsurf(tail, levels=1)
    tail.data.materials.append(fin_mat)
    tail.parent = root

    # Dorsal Fin (+Z)
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.14, radius2=0.01, depth=0.36, location=(0, 0.06, 0.32 * height_scale), rotation=(-0.35, 0, 0))
    dorsal = bpy.context.active_object
    dorsal.scale = (0.28, 1.3, 1.0)
    dorsal.data.materials.append(fin_mat)
    dorsal.parent = root

    # Pectoral Fins (+/- X)
    for side in (-1, 1):
        bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.11, radius2=0.01, depth=0.28, location=(side * 0.28 * width_scale, -0.05, -0.04), rotation=(0.3, 0, side * -1.15))
        fin = bpy.context.active_object
        fin.scale = (0.35, 1.1, 1.0)
        fin.data.materials.append(fin_mat)
        fin.parent = root

    # Eyes (-Y is forward in Blender, so eye Z in add_eye maps to -Y)
    eye_y = -0.36 * length_scale * 0.58
    eye_x = 0.28 * width_scale
    for side in (-1, 1):
        add_eye(root, side * eye_x, -eye_y, 0.08 * height_scale, radius=0.065)

    export_glb(root, filename)


def build_octopus():
    clear_scene()
    root = bpy.data.objects.new("Root", None)
    bpy.context.collection.objects.link(root)

    main_mat = make_material("OctoMain", (0.62, 0.25, 0.92), roughness=0.32)
    sucker_mat = make_material("OctoSucker", (0.92, 0.82, 0.99), roughness=0.4)

    # Bulbous sculpted mantle/head
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18, radius=0.34, location=(0, 0.06, 0.16))
    head = bpy.context.active_object
    head.scale = (0.95, 1.12, 1.08)
    smooth_and_subsurf(head, levels=1)
    head.data.materials.append(main_mat)
    head.parent = root

    # 8 curved tapered Bezier tentacles
    for i in range(8):
        ang = (i / 8.0) * math.pi * 2.0
        ca, sa = math.cos(ang), math.sin(ang)
        pts = [
            (ca * 0.18, sa * 0.18, -0.02),
            (ca * 0.38, sa * 0.38, -0.08),
            (ca * 0.58 + sa * 0.1, sa * 0.58 - ca * 0.1, -0.02),
            (ca * 0.78 - sa * 0.08, sa * 0.78 + ca * 0.08, 0.06),
        ]
        radii = [0.068, 0.048, 0.028, 0.008]
        create_curve_tube(f"Tentacle_{i}", pts, radii, main_mat, root)

        # Sucker bumps underneath
        for s in range(1, 3):
            p = pts[s]
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.024, location=(p[0], p[1], p[2] - 0.04))
            sk = bpy.context.active_object
            sk.data.materials.append(sucker_mat)
            sk.parent = root

    for side in (-1, 1):
        add_eye(root, side * 0.17, 0.22, 0.16, radius=0.068)

    export_glb(root, "octopus.glb")


def build_squid():
    clear_scene()
    root = bpy.data.objects.new("Root", None)
    bpy.context.collection.objects.link(root)

    main_mat = make_material("SquidMain", (0.95, 0.22, 0.36), roughness=0.28)
    fin_mat = make_material("SquidFin", (0.99, 0.65, 0.72), roughness=0.35)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.24, location=(0, 0.18, 0))
    mantle = bpy.context.active_object
    mantle.scale = (0.88, 2.05, 0.78)
    smooth_and_subsurf(mantle, levels=1)
    mantle.data.materials.append(main_mat)
    mantle.parent = root

    for side in (-1, 1):
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.2, radius2=0.01, depth=0.36, location=(side * 0.1, 0.45, 0.02), rotation=(0, 0, side * -1.2))
        fin = bpy.context.active_object
        fin.scale = (0.25, 1.0, 1.0)
        fin.data.materials.append(fin_mat)
        fin.parent = root

    for i in range(8):
        ang = (i / 8.0) * math.pi * 2.0
        is_long = i in (1, 5)
        length = 0.62 if is_long else 0.38
        ca, sa = math.cos(ang) * 0.1, math.sin(ang) * 0.08
        pts = [
            (ca, -0.22, sa),
            (ca * 1.4, -0.22 - length * 0.5, sa * 1.4 - 0.03),
            (ca * 1.8, -0.22 - length, sa * 1.8),
        ]
        radii = [0.028, 0.018, 0.006 if not is_long else 0.024]
        create_curve_tube(f"SquidArm_{i}", pts, radii, fin_mat, root)

    for side in (-1, 1):
        add_eye(root, side * 0.16, 0.22, 0.06, radius=0.062)

    export_glb(root, "squid.glb")


def build_starfish():
    clear_scene()
    root = bpy.data.objects.new("Root", None)
    bpy.context.collection.objects.link(root)

    main_mat = make_material("StarMain", (0.98, 0.42, 0.52), roughness=0.45)
    dot_mat = make_material("StarDots", (0.99, 0.88, 0.3), roughness=0.35)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.22)
    center = bpy.context.active_object
    center.scale = (1.0, 1.0, 0.42)
    smooth_and_subsurf(center, levels=1)
    center.data.materials.append(main_mat)
    center.parent = root

    for i in range(5):
        ang = (i / 5.0) * math.pi * 2.0
        ca, sa = math.sin(ang), math.cos(ang)
        pts = [
            (ca * 0.1, sa * 0.1, 0.01),
            (ca * 0.32, sa * 0.32, 0.0),
            (ca * 0.56, sa * 0.56, -0.01),
        ]
        create_curve_tube(f"Arm_{i}", pts, [0.12, 0.075, 0.02], main_mat, root)
        for d in (0.18, 0.34):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.028, location=(ca * d, sa * d, 0.08))
            dot = bpy.context.active_object
            dot.data.materials.append(dot_mat)
            dot.parent = root

    for side in (-1, 1):
        add_eye(root, side * 0.09, 0.06, 0.09, radius=0.05)

    export_glb(root, "starfish.glb")


def build_jellyfish():
    clear_scene()
    root = bpy.data.objects.new("Root", None)
    bpy.context.collection.objects.link(root)

    bell_mat = make_material("JellyBell", (0.96, 0.45, 0.78), roughness=0.15, alpha=0.72, emission=(0.95, 0.4, 0.8))
    core_mat = make_material("JellyCore", (0.78, 0.52, 0.99), roughness=0.2, emission=(0.8, 0.5, 1.0))

    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=0.38, location=(0, 0, 0.08))
    bell = bpy.context.active_object
    bm = bmesh.new()
    bm.from_mesh(bell.data)
    for v in bm.verts:
        if v.co.z < -0.04:
            v.co.z = -0.04 + (v.co.z + 0.04) * 0.15
    bm.to_mesh(bell.data)
    bm.free()
    smooth_and_subsurf(bell, levels=1)
    bell.data.materials.append(bell_mat)
    bell.parent = root

    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.18, location=(0, 0, 0.1))
    core = bpy.context.active_object
    core.data.materials.append(core_mat)
    core.parent = root

    for i in range(8):
        ang = (i / 8.0) * math.pi * 2.0
        ca, sa = math.cos(ang) * 0.2, math.sin(ang) * 0.2
        pts = [
            (ca, sa, 0.0),
            (ca * 1.15, sa * 1.15 + 0.22, -0.05),
            (ca * 0.9, sa * 0.9 + 0.48, -0.02),
            (ca * 1.1, sa * 1.1 + 0.72, -0.06),
        ]
        create_curve_tube(f"JellyTent_{i}", pts, [0.022, 0.016, 0.012, 0.005], core_mat, root)

    export_glb(root, "jellyfish.glb")


if __name__ == "__main__":
    build_fish("fish_gold.glb", (1.0, 0.62, 0.11), (1.0, 0.82, 0.4))
    build_fish("fish_clown.glb", (0.98, 0.45, 0.09), (0.98, 0.98, 0.99), striped=True)
    build_fish("fish_blue.glb", (0.05, 0.65, 0.91), (0.99, 0.94, 0.54))
    build_fish("fish_pink.glb", (0.96, 0.45, 0.71), (0.98, 0.81, 0.91))
    build_fish("fish_green.glb", (0.06, 0.73, 0.51), (0.65, 0.95, 0.82))
    build_fish("fish_purple.glb", (0.55, 0.36, 0.96), (0.87, 0.84, 0.99))
    build_fish("fish_king.glb", (0.94, 0.27, 0.27), (0.99, 0.88, 0.28))
    build_fish("puffer.glb", (0.98, 0.8, 0.08), (0.99, 0.97, 0.76), length_scale=1.08, width_scale=1.02, height_scale=0.95, puffer=True)
    build_fish("swordfish.glb", (0.23, 0.51, 0.96), (0.73, 0.9, 0.99), length_scale=1.72, width_scale=0.68, height_scale=0.68, sword=True)
    build_octopus()
    build_squid()
    build_starfish()
    build_jellyfish()
    print("ALL_MODELS_GENERATED")

import os
import math
import bpy
import bmesh
from mathutils import Vector
import numpy as np

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")
os.makedirs(OUT_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_material(name, color, roughness=0.28, metallic=0.0, alpha=1.0, emission=None, coat=0.4):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        if "Roughness" in bsdf.inputs:
            bsdf.inputs["Roughness"].default_value = roughness
        if "Metallic" in bsdf.inputs:
            bsdf.inputs["Metallic"].default_value = metallic
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = coat
        if "Alpha" in bsdf.inputs:
            bsdf.inputs["Alpha"].default_value = alpha
        if emission and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = 0.4
    if alpha < 1.0:
        mat.blend_method = "BLEND"
    return mat


def set_smooth_subsurf(obj, levels=2):
    for poly in obj.data.polygons:
        poly.use_smooth = True
    mod = obj.modifiers.new(name="Subsurf", type="SUBSURF")
    mod.levels = levels
    mod.render_levels = levels


def add_eye(parent, x, y, z, radius=0.055):
    """Add a realistic glossy eye at Blender (x, y, z) where -Y is forward."""
    # Gerçek balık gözü: beyaz yok, altın-gümüş iris ve büyük siyah göz bebeği
    white_mat = make_material("EyeIris", (0.62, 0.48, 0.18), roughness=0.18, metallic=0.35, coat=1.0)
    pupil_mat = make_material("EyePupil", (0.02, 0.03, 0.05), roughness=0.05, coat=1.0)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=radius, location=(x, y, z))
    ew = bpy.context.active_object
    ew.scale = (0.75, 1.0, 1.0)
    ew.data.materials.append(white_mat)
    ew.parent = parent

    side_sign = 1.0 if x >= 0 else -1.0
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=14,
        ring_count=10,
        radius=radius * 0.66,
        location=(x + side_sign * radius * 0.36, y - radius * 0.12, z + radius * 0.04),
    )
    ep = bpy.context.active_object
    ep.data.materials.append(pupil_mat)
    ep.parent = parent


def make_swept_fin(name, profile_pts, thickness=0.035, mat=None, parent=None, location=(0, 0, 0), rotation=(0, 0, 0)):
    """Create a smooth organic fin from a 2D (Y, Z) profile with tapered thickness."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    n = len(profile_pts)
    front_verts = []
    back_verts = []

    for i, (py, pz, thick_factor) in enumerate(profile_pts):
        t = thickness * thick_factor
        v_r = bm.verts.new((t, py, pz))
        v_l = bm.verts.new((-t, py, pz))
        front_verts.append(v_r)
        back_verts.append(v_l)

    # Center spine for smooth organic volume
    bm.faces.new(front_verts)
    bm.faces.new(list(reversed(back_verts)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([front_verts[i], front_verts[j], back_verts[j], back_verts[i]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj.location = location
    obj.rotation_euler = rotation
    set_smooth_subsurf(obj, levels=2)
    if mat:
        obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def create_curve_tube(name, points, radii, mat, parent, res=12):
    curve_data = bpy.data.curves.new(name=name, type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.resolution_u = res
    spline = curve_data.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for i, (pt, rad) in enumerate(zip(points, radii)):
        bp = spline.bezier_points[i]
        bp.co = pt
        bp.radius = rad
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    curve_data.bevel_depth = 1.0
    curve_data.bevel_resolution = 5
    obj = bpy.data.objects.new(name, curve_data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    obj.parent = parent
    return obj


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


def srgb(linear):
    linear = np.clip(linear, 0.0, 1.0)
    return np.where(linear <= 0.0031308, linear * 12.92, 1.055 * np.power(linear, 1 / 2.4) - 0.055)


def skin_pattern(filename):
    if "whale_shark" in filename:
        return "whale_shark"
    for key in ("shark", "tuna", "anchovy", "neon", "butterfly", "clown", "puffer", "sword"):
        if key in filename:
            return key
    return "scaled"


def paint_skin(color, pattern, size=(512, 256)):
    """Balık derisini piksel piksel çizer: koyu sırt, gümüşi karın, pullar, yan çizgi ve solungaç."""
    w, h = size
    u = (np.arange(w) + 0.5) / w
    v = (np.arange(h) + 0.5) / h
    U, V = np.meshgrid(u, v)
    up = np.sin(U * 2 * np.pi)  # 1 sırt, -1 karın
    base = np.array(color, dtype=np.float64)
    rng = np.random.default_rng(sum(ord(c) for c in pattern))

    def mix(a, b, t):
        return a + (b - a) * t[..., None]

    def smooth(e0, e1, x):
        t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
        return t * t * (3 - 2 * t)

    silver = np.array([0.80, 0.82, 0.80])
    back_strength = {"shark": 0.55, "tuna": 0.65, "whale_shark": 0.45, "anchovy": 0.6}.get(pattern, 0.5)
    belly_strength = {"shark": 0.85, "tuna": 0.8, "anchovy": 0.75, "clown": 0.2, "butterfly": 0.25, "puffer": 0.6}.get(pattern, 0.5)
    back = base * (1 - back_strength)
    if pattern == "tuna":
        back = np.array([0.03, 0.06, 0.16])
    belly = base + (silver - base) * belly_strength
    if pattern in ("shark", "whale_shark", "puffer"):
        belly = np.array([0.86, 0.87, 0.86])

    img = np.broadcast_to(base, (h, w, 3)).copy()
    img = mix(img, back, smooth(0.05, 0.95, up))
    img = mix(img, belly, smooth(0.0, -0.75, up))

    shade = np.ones((h, w))
    body = smooth(0.08, 0.2, V) * (1 - smooth(0.85, 0.97, V))
    if pattern not in ("shark", "whale_shark"):
        # Hilal biçimli, sıra sıra kaydırılmış pullar
        rows = U * 90.0
        row_index = np.floor(rows)
        cols = V * 55.0 + 0.5 * (row_index % 2)
        fx = cols - np.floor(cols)
        fy = rows - row_index - 0.5
        r = np.sqrt(fx * fx + fy * fy * 1.4)
        edge = np.exp(-((r - 0.82) / 0.09) ** 2)
        shade *= 1 - 0.20 * edge * body
        shade *= 1 + 0.07 * (1 - np.clip(r, 0, 1)) * body

    # Yan çizgi
    lateral = np.abs(up - 0.2 - 0.06 * np.sin(V * np.pi))
    shade *= 1 - 0.28 * np.exp(-(lateral / 0.03) ** 2) * smooth(0.22, 0.3, V) * (1 - smooth(0.85, 0.92, V))
    # Solungaç kapağı çizgisi
    gill = np.abs(V - 0.25 - 0.03 * up * up)
    shade *= 1 - 0.2 * np.exp(-(gill / 0.012) ** 2) * (1 - smooth(0.45, 0.75, np.abs(up)))

    if pattern == "whale_shark":
        rows = U * 36.0
        row_index = np.floor(rows)
        cols = V * 26.0 + 0.5 * (row_index % 2)
        d = np.hypot(cols - np.floor(cols) - 0.5, rows - row_index - 0.5)
        spots = (1 - smooth(0.12, 0.2, d)) * smooth(-0.35, 0.0, up) * smooth(0.12, 0.2, V)
        img = mix(img, np.array([0.88, 0.9, 0.92]), spots)
    if pattern == "neon":
        band = np.exp(-((up - 0.25) / 0.12) ** 2) * smooth(0.2, 0.3, V)
        img = mix(img, np.array([0.05, 0.75, 1.0]), band)
        red = smooth(0.1, -0.35, up) * smooth(0.45, 0.6, V)
        img = mix(img, np.array([0.85, 0.08, 0.10]), red)

    # İnce benekler ve doğal renk dalgalanması
    speckle = (rng.random((h, w)) < 0.012) * smooth(-0.2, 0.6, up)
    shade *= 1 - 0.25 * speckle
    shade *= 1 + (rng.random((h, w)) - 0.5) * 0.05

    img = srgb(img * shade[..., None])
    rgba = np.concatenate([img, np.ones((h, w, 1))], axis=2)
    return rgba


def make_skin_material(name, color, pattern):
    w, h = 512, 256
    image = bpy.data.images.new(f"{name}_{pattern}_skin", width=w, height=h, alpha=False)
    image.pixels.foreach_set(paint_skin(color, pattern, (w, h)).astype(np.float32).ravel())
    image.file_format = "PNG"
    image.pack()

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.32
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.5
    return mat


def build_lofted_fish_body(name, length, width, height, mat, parent):
    """Build a realistic sculpted fish body using lofted elliptical cross-sections."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    # Cross sections from snout (-Y) to tail peduncle (+Y)
    # (y_norm, rx_scale, rz_scale, z_offset)
    sections = [
        (-0.50, 0.14, 0.16, -0.02),
        (-0.42, 0.52, 0.48, -0.01),
        (-0.28, 0.85, 0.82, 0.01),
        (-0.10, 1.00, 1.00, 0.02),
        (0.10, 0.88, 0.90, 0.01),
        (0.28, 0.56, 0.62, 0.00),
        (0.42, 0.24, 0.34, 0.00),
        (0.50, 0.14, 0.24, 0.00),
    ]
    ring_segs = 20
    rings = []

    for y_n, rx_s, rz_s, z_off in sections:
        y = y_n * length
        rx = rx_s * width * 0.5
        rz = rz_s * height * 0.5
        ring = []
        for s in range(ring_segs):
            ang = (s / ring_segs) * math.pi * 2.0
            vx = math.cos(ang) * rx
            # Slight fuller belly, sleeker dorsal ridge
            vz = math.sin(ang) * rz + z_off
            if vz > 0:
                vz *= 0.92
            ring.append(bm.verts.new((vx, y, vz)))
        rings.append(ring)

    # Cap snout and tail
    snout_tip = bm.verts.new((0, -0.53 * length, -0.02))
    tail_tip = bm.verts.new((0, 0.53 * length, 0.0))
    for s in range(ring_segs):
        ns = (s + 1) % ring_segs
        bm.faces.new([snout_tip, rings[0][ns], rings[0][s]])
        bm.faces.new([tail_tip, rings[-1][s], rings[-1][ns]])

    for r in range(len(rings) - 1):
        for s in range(ring_segs):
            ns = (s + 1) % ring_segs
            bm.faces.new([rings[r][s], rings[r][ns], rings[r + 1][ns], rings[r + 1][s]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # UV: u gövdenin çevresi (açı), v burundan kuyruğa uzunluk. Deri dokusu bu düzene göre çizilir.
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for face in bm.faces:
        us = []
        for loop in face.loops:
            co = loop.vert.co
            v = min(1.0, max(0.0, co.y / (length * 1.06) + 0.5))
            if abs(co.x) < 1e-6 and abs(co.z) < 0.05 and abs(abs(co.y) - 0.53 * length) < 1e-4:
                u = None  # burun/kuyruk ucu: komşuların ortalaması
            else:
                u = (math.atan2(co.z, co.x) / (2 * math.pi)) % 1.0
            us.append([loop, u, v])
        known = [u for _, u, _ in us if u is not None]
        # Dikiş (u=0/1) üzerinden geçen yüzlerde değerleri aynı tarafa topla
        if known and max(known) - min(known) > 0.5:
            for item in us:
                if item[1] is not None and item[1] < 0.5:
                    item[1] += 1.0
            known = [u for _, u, _ in us if u is not None]
        for loop, u, v in us:
            loop[uv_layer].uv = ((sum(known) / len(known)) if u is None else u, v)
    bm.to_mesh(mesh)
    bm.free()

    set_smooth_subsurf(obj, levels=1)
    obj.data.materials.append(mat)
    obj.parent = parent
    return obj


def build_fish(filename, body_color, fin_color, length=1.18, width=0.44, height=0.56, striped=False, sword=False, puffer=False):
    clear_scene()
    root = bpy.data.objects.new("Root", None)
    bpy.context.collection.objects.link(root)

    body_mat = make_skin_material("BodyMat", body_color, skin_pattern(filename))
    fin_mat = make_material("FinMat", fin_color, roughness=0.32, alpha=0.8, coat=0.3)

    build_lofted_fish_body("FishBody", length, width, height, body_mat, root)

    if striped:
        stripe_mat = make_material("StripeMat", (0.98, 0.98, 0.99), roughness=0.22, coat=0.6)
        for y_pos, rx, rz in [(-0.24 * length, 0.88, 0.84), (0.0 * length, 1.01, 1.01), (0.24 * length, 0.62, 0.68)]:
            bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.5, depth=0.075, location=(0, y_pos, 0.01), rotation=(math.pi / 2, 0, 0))
            st = bpy.context.active_object
            st.scale = (width * rx * 1.03, height * rz * 1.02, 1.0)
            st.data.materials.append(stripe_mat)
            st.parent = root

    if sword:
        sword_mat = make_material("SwordMat", (0.18, 0.36, 0.72), roughness=0.2, coat=0.8)
        bpy.ops.mesh.primitive_cone_add(vertices=18, radius1=0.048, radius2=0.004, depth=0.72, location=(0, -length * 0.5 - 0.32, -0.01), rotation=(math.pi / 2, 0, 0))
        sw = bpy.context.active_object
        sw.data.materials.append(sword_mat)
        sw.parent = root

    if puffer:
        for i in range(20):
            phi = math.acos(1 - 2 * (i + 0.5) / 20)
            theta = math.pi * (1 + math.sqrt(5)) * i
            sx = math.sin(phi) * math.cos(theta)
            sy = math.sin(phi) * math.sin(theta)
            sz = math.cos(phi)
            if sy < -0.55:
                continue
            pos = Vector((sx * width * 0.46, sy * length * 0.45, sz * height * 0.44))
            rot = pos.normalized().to_track_quat("Z", "Y").to_euler()
            bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.032, radius2=0.002, depth=0.12, location=pos, rotation=rot)
            sp = bpy.context.active_object
            sp.data.materials.append(fin_mat)
            sp.parent = root

    # Swept Crescent Caudal Tail Fin (+Y)
    tail_profile = [
        (0.0, 0.07, 1.0),
        (0.18, 0.24, 0.45),
        (0.34, 0.30, 0.18),
        (0.22, 0.0, 0.25),
        (0.34, -0.30, 0.18),
        (0.18, -0.24, 0.45),
        (0.0, -0.07, 1.0),
    ]
    make_swept_fin("TailFin", tail_profile, thickness=0.028, mat=fin_mat, parent=root, location=(0, length * 0.47, 0))

    # Swept Dorsal Fin (+Z)
    dorsal_profile = [
        (-0.14 * length, 0.0, 1.0),
        (-0.02 * length, 0.24 * height * 1.6, 0.3),
        (0.24 * length, 0.20 * height * 1.5, 0.2),
        (0.26 * length, -0.02, 0.7),
    ]
    make_swept_fin("DorsalFin", dorsal_profile, thickness=0.022, mat=fin_mat, parent=root, location=(0, 0.02, height * 0.41))

    # Swept Pectoral Side Fins (+/- X)
    for side in (-1, 1):
        pec_profile = [
            (0.0, 0.04, 1.0),
            (0.14, 0.08, 0.4),
            (0.24, -0.04, 0.2),
            (0.10, -0.10, 0.5),
        ]
        make_swept_fin(
            f"PecFin_{side}",
            pec_profile,
            thickness=0.018,
            mat=fin_mat,
            parent=root,
            location=(side * width * 0.41, -0.08 * length, -0.05 * height),
            rotation=(0.15, side * 0.55, side * -0.45),
        )

    # Expressive Eyes properly placed on head (-Y is forward)
    eye_y = -length * 0.30
    eye_x = width * 0.36
    eye_z = height * 0.14
    for side in (-1, 1):
        add_eye(root, side * eye_x, eye_y, eye_z, radius=0.055)

    export_glb(root, filename)


def build_octopus():
    clear_scene()
    root = bpy.data.objects.new("Root", None)
    bpy.context.collection.objects.link(root)

    main_mat = make_material("OctoMain", (0.58, 0.22, 0.88), roughness=0.25, coat=0.55)
    sucker_mat = make_material("OctoSucker", (0.94, 0.84, 0.99), roughness=0.35)

    # Smooth pear-shaped mantle tilted back
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18, radius=0.34, location=(0, 0.12, 0.22))
    head = bpy.context.active_object
    head.scale = (0.92, 1.15, 1.05)
    head.rotation_euler = (-0.25, 0, 0)
    set_smooth_subsurf(head, levels=1)
    head.data.materials.append(main_mat)
    head.parent = root

    # Neck / face base
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, radius=0.24, location=(0, -0.04, 0.08))
    face = bpy.context.active_object
    face.data.materials.append(main_mat)
    face.parent = root

    # 8 graceful S-curved tapered tentacles with suction cups
    for i in range(8):
        ang = (i / 8.0) * math.pi * 2.0 + 0.2
        ca, sa = math.cos(ang), math.sin(ang)
        perp_x, perp_y = -sa, ca
        pts = [
            (ca * 0.16, sa * 0.16, 0.02),
            (ca * 0.36 + perp_x * 0.06, sa * 0.36 + perp_y * 0.06, -0.06),
            (ca * 0.62 - perp_x * 0.08, sa * 0.62 - perp_y * 0.08, -0.02),
            (ca * 0.86 + perp_x * 0.06, sa * 0.86 + perp_y * 0.06, 0.10),
        ]
        radii = [0.072, 0.052, 0.028, 0.007]
        create_curve_tube(f"Tentacle_{i}", pts, radii, main_mat, root)

        for s_idx, t_pt in enumerate(pts[1:3]):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.024 - s_idx * 0.005, location=(t_pt[0], t_pt[1], t_pt[2] - 0.038))
            sk = bpy.context.active_object
            sk.data.materials.append(sucker_mat)
            sk.parent = root

    # Eyes on front (-Y) of face
    for side in (-1, 1):
        add_eye(root, side * 0.15, -0.22, 0.15, radius=0.062)

    export_glb(root, "octopus.glb")


def build_squid():
    clear_scene()
    root = bpy.data.objects.new("Root", None)
    bpy.context.collection.objects.link(root)

    main_mat = make_material("SquidMain", (0.92, 0.2, 0.34), roughness=0.22, coat=0.6)
    fin_mat = make_material("SquidFin", (0.99, 0.62, 0.70), roughness=0.3, alpha=0.92)

    # Streamlined torpedo mantle (+Y is back tip)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.23, location=(0, 0.22, 0))
    mantle = bpy.context.active_object
    mantle.scale = (0.86, 2.2, 0.78)
    set_smooth_subsurf(mantle, levels=1)
    mantle.data.materials.append(main_mat)
    mantle.parent = root

    # Flat arrow/diamond lateral fins at rear (+Y)
    for side in (-1, 1):
        fin_prof = [
            (0.0, 0.0, 1.0),
            (0.22, 0.26, 0.35),
            (0.36, 0.0, 0.15),
            (0.18, -0.14, 0.5),
        ]
        make_swept_fin(
            f"SquidFin_{side}",
            fin_prof,
            thickness=0.015,
            mat=fin_mat,
            parent=root,
            location=(side * 0.04, 0.36, 0.02),
            rotation=(0, math.pi / 2, side * 0.15),
        )

    # Head & collar (-Y)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=0.16, location=(0, -0.22, 0))
    head = bpy.context.active_object
    head.scale = (0.95, 1.15, 0.9)
    head.data.materials.append(main_mat)
    head.parent = root

    # 8 arms + 2 longer feeding tentacles extending forward (-Y)
    for i in range(8):
        ang = (i / 8.0) * math.pi * 2.0
        is_long = i in (1, 5)
        length = 0.64 if is_long else 0.38
        cx, cz = math.cos(ang) * 0.09, math.sin(ang) * 0.07
        pts = [
            (cx, -0.28, cz),
            (cx * 1.4, -0.28 - length * 0.5, cz * 1.4 - 0.03),
            (cx * 1.7, -0.28 - length, cz * 1.7 + 0.02),
        ]
        radii = [0.026, 0.016, 0.022 if is_long else 0.005]
        create_curve_tube(f"SquidArm_{i}", pts, radii, fin_mat, root)

    for side in (-1, 1):
        add_eye(root, side * 0.14, -0.24, 0.06, radius=0.055)

    export_glb(root, "squid.glb")


def build_starfish():
    clear_scene()
    root = bpy.data.objects.new("Root", None)
    bpy.context.collection.objects.link(root)

    main_mat = make_material("StarMain", (0.96, 0.38, 0.45), roughness=0.42, coat=0.25)
    dot_mat = make_material("StarDots", (0.99, 0.86, 0.34), roughness=0.35)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=0.22)
    center = bpy.context.active_object
    center.scale = (1.0, 1.0, 0.44)
    set_smooth_subsurf(center, levels=1)
    center.data.materials.append(main_mat)
    center.parent = root

    for i in range(5):
        ang = (i / 5.0) * math.pi * 2.0
        ca, sa = math.sin(ang), math.cos(ang)
        pts = [
            (ca * 0.09, sa * 0.09, 0.02),
            (ca * 0.32, sa * 0.32, 0.01),
            (ca * 0.56, sa * 0.56, -0.02),
        ]
        create_curve_tube(f"Arm_{i}", pts, [0.125, 0.072, 0.015], main_mat, root)
        for d in (0.17, 0.30, 0.42):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.024, location=(ca * d, sa * d, 0.075))
            dot = bpy.context.active_object
            dot.data.materials.append(dot_mat)
            dot.parent = root

    for side in (-1, 1):
        add_eye(root, side * 0.08, -0.06, 0.09, radius=0.045)

    export_glb(root, "starfish.glb")


def build_jellyfish():
    clear_scene()
    root = bpy.data.objects.new("Root", None)
    bpy.context.collection.objects.link(root)

    bell_mat = make_material("JellyBell", (0.96, 0.48, 0.82), roughness=0.1, alpha=0.68, emission=(0.95, 0.42, 0.82), coat=0.9)
    core_mat = make_material("JellyCore", (0.76, 0.48, 0.99), roughness=0.2, emission=(0.78, 0.5, 1.0))

    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=0.38, location=(0, 0, 0.08))
    bell = bpy.context.active_object
    bm = bmesh.new()
    bm.from_mesh(bell.data)
    for v in bm.verts:
        if v.co.z < -0.04:
            v.co.z = -0.04 + (v.co.z + 0.04) * 0.14
    bm.to_mesh(bell.data)
    bm.free()
    set_smooth_subsurf(bell, levels=1)
    bell.data.materials.append(bell_mat)
    bell.parent = root

    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.17, location=(0, 0, 0.1))
    core = bpy.context.active_object
    core.data.materials.append(core_mat)
    core.parent = root

    for i in range(8):
        ang = (i / 8.0) * math.pi * 2.0
        ca, sa = math.cos(ang) * 0.19, math.sin(ang) * 0.19
        pts = [
            (ca, sa, 0.0),
            (ca * 1.15, sa * 1.15 + 0.24, -0.06),
            (ca * 0.85, sa * 0.85 + 0.50, -0.02),
            (ca * 1.1, sa * 1.1 + 0.76, -0.07),
        ]
        create_curve_tube(f"JellyTent_{i}", pts, [0.022, 0.015, 0.01, 0.004], core_mat, root)

    export_glb(root, "jellyfish.glb")




def build_rod():
    clear_scene()
    root = bpy.data.objects.new("Root", None)
    bpy.context.collection.objects.link(root)

    cork_mat = make_material("CorkMat", (0.76, 0.56, 0.34), roughness=0.75, coat=0.05)
    grip_mat = make_material("GripMat", (0.85, 0.18, 0.18), roughness=0.4, coat=0.3)
    metal_mat = make_material("MetalMat", (0.78, 0.82, 0.86), roughness=0.2, metallic=0.85, coat=0.7)
    dark_metal_mat = make_material("DarkMetalMat", (0.15, 0.18, 0.22), roughness=0.28, metallic=0.75)
    rod_mat = make_material("RodCarbonMat", (0.14, 0.28, 0.42), roughness=0.22, metallic=0.25, coat=0.8)
    tip_mat = make_material("RodTipMat", (0.98, 0.45, 0.15), roughness=0.25, coat=0.7)

    # Ergonomik mantar + kırmızı tutma sapı (Blender Y/Z: sap -Y/+Z yönünde eğik değil, dikey +Z ekseninde kurulup Three.js'te yatırılacak)
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.075, depth=0.45, location=(0, 0, -0.22))
    cork = bpy.context.active_object
    cork.data.materials.append(cork_mat)
    cork.parent = root

    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.082, depth=0.35, location=(0, 0, 0.16))
    grip = bpy.context.active_object
    grip.data.materials.append(grip_mat)
    grip.parent = root

    # Olta makarası (Spinning Reel)
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.11, depth=0.16, location=(0, -0.14, 0.24), rotation=(math.pi / 2, 0, 0))
    spool = bpy.context.active_object
    spool.data.materials.append(metal_mat)
    spool.parent = root

    bpy.ops.mesh.primitive_cube_add(size=0.12, location=(0, -0.07, 0.22))
    arm = bpy.context.active_object
    arm.scale = (0.4, 1.1, 0.7)
    arm.data.materials.append(dark_metal_mat)
    arm.parent = root

    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.018, depth=0.18, location=(0.11, -0.08, 0.22), rotation=(0, math.pi / 2, 0))
    crank = bpy.context.active_object
    crank.data.materials.append(metal_mat)
    crank.parent = root

    # 5 hiyerarşik esnek kamış parçası + misina halkaları
    parent_node = root
    seg_count = 5
    seg_len = 0.72
    for i in range(seg_count):
        pivot = bpy.data.objects.new(f"RodSeg_{i}", None)
        bpy.context.collection.objects.link(pivot)
        pivot.parent = parent_node
        pivot.location = (0, 0, 0.32 if i == 0 else seg_len)

        r_bot = 0.056 - i * 0.009
        r_top = 0.056 - (i + 1) * 0.009
        bpy.ops.mesh.primitive_cone_add(
            vertices=16,
            radius1=r_bot,
            radius2=max(0.012, r_top),
            depth=seg_len,
            location=(0, 0, seg_len * 0.5),
        )
        seg_mesh = bpy.context.active_object
        seg_mesh.data.materials.append(tip_mat if i == seg_count - 1 else rod_mat)
        seg_mesh.parent = pivot

        # Misina kılavuz halkası
        ring_r = 0.045 - i * 0.006
        bpy.ops.mesh.primitive_torus_add(
            major_radius=ring_r,
            minor_radius=0.008,
            location=(0, -(r_top + ring_r + 0.01), seg_len * 0.92),
            rotation=(0, math.pi / 2, 0),
        )
        guide = bpy.context.active_object
        guide.data.materials.append(metal_mat)
        guide.parent = pivot

        parent_node = pivot

    tip_node = bpy.data.objects.new("RodTip", None)
    bpy.context.collection.objects.link(tip_node)
    tip_node.parent = parent_node
    tip_node.location = (0, 0, seg_len)

    export_glb(root, "rod.glb")

if __name__ == "__main__":
    build_fish("fish_gold.glb", (1.0, 0.56, 0.08), (1.0, 0.82, 0.35), length=1.12, width=0.42, height=0.52)
    build_fish("fish_clown.glb", (0.98, 0.40, 0.06), (0.98, 0.98, 0.99), length=1.08, width=0.42, height=0.52, striped=True)
    build_fish("fish_blue.glb", (0.04, 0.62, 0.92), (0.99, 0.92, 0.45), length=1.15, width=0.40, height=0.54)
    build_fish("fish_pink.glb", (0.96, 0.42, 0.70), (0.99, 0.82, 0.92), length=1.12, width=0.42, height=0.52)
    build_fish("fish_green.glb", (0.06, 0.72, 0.48), (0.65, 0.96, 0.82), length=1.22, width=0.42, height=0.52)
    build_fish("fish_purple.glb", (0.52, 0.32, 0.96), (0.88, 0.84, 0.99), length=1.24, width=0.44, height=0.56)
    build_fish("fish_king.glb", (0.92, 0.20, 0.22), (0.99, 0.86, 0.24), length=1.32, width=0.48, height=0.60)
    build_fish("puffer.glb", (0.98, 0.78, 0.08), (0.99, 0.96, 0.72), length=0.88, width=0.56, height=0.54, puffer=True)
    build_fish("swordfish.glb", (0.18, 0.48, 0.94), (0.72, 0.88, 0.99), length=1.35, width=0.34, height=0.46, sword=True)
    build_octopus()
    build_squid()
    build_starfish()
    build_jellyfish()
    build_fish("fish_neon.glb", (0.04, 0.85, 0.96), (0.98, 0.25, 0.35), length=0.92, width=0.34, height=0.40)
    build_fish("fish_anchovy.glb", (0.68, 0.78, 0.88), (0.88, 0.94, 0.98), length=0.95, width=0.28, height=0.34)
    build_fish("fish_butterfly.glb", (0.99, 0.86, 0.14), (0.14, 0.14, 0.18), length=0.96, width=0.32, height=0.68, striped=True)
    build_fish("fish_tuna.glb", (0.12, 0.28, 0.56), (0.85, 0.90, 0.95), length=1.38, width=0.48, height=0.58)
    build_fish("shark.glb", (0.38, 0.46, 0.54), (0.78, 0.84, 0.88), length=1.48, width=0.46, height=0.56)
    build_fish("whale_shark.glb", (0.10, 0.32, 0.58), (0.92, 0.96, 1.0), length=1.55, width=0.58, height=0.54)
    build_rod()
    print("ALL_REALISTIC_MODELS_GENERATED")

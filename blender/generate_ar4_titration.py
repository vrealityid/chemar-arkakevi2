"""ChemAR v2 — Scientifically Audited Blender Generator for AR 4 (Titration + Single Mechanism).

Key v2 Chemical Corrections (Audited via PubChem CID 6450 & RDKit MMFF94s):
1. Conical Erlenmeyer Flask (real titration glassware) with volume-conserving rising liquid as 7 drops fall.
2. Scientifically accurate SIGMOIDAL Bromothymol Blue (BTB) titration curve (HNO3 + NaOH):
   - Drops 1–4 (f0..315, pH ~1.0 -> 2.0): remains 100% pure acidic YELLOW (pH << 6.0).
   - Drop 5 approaching equivalence (f316..360, pH 6.0 -> 7.0): smooth 8-step sigmoidal Yellow -> Green transition.
   - Equivalence hold (f360..480, pH ~7.0): Equivalence GREEN (HIn- : In2- = 1:1).
   - Drop 6 & 7 (f484..528, pH > 7.6): sharp 6-step sigmoidal Green -> Blue transition -> Excess Base BLUE (In2-).
3. Real RDKit MMFF94s 3D Bromothymol Blue (HIn- yellow & In2- blue) loaded directly from btb_rdkit_coords.json:
   - True 3-ring sulfonephthalein with ortho-sulfonate on 3rd phenyl ring, Br substituents, valid carbon valency = 4!
   - True CPK atom colors (black C, red O, yellow S, dark-red Br, white H) + translucent yellow/blue pi-electron conjugation cloud.
4. Unified covalent/Shannon ionic radii basis: Na+ (CPK Violet) and OH- maintain CONSTANT 1:1 scale inside burette & flask;
   transferred H+ radius STRICTLY < H_cov; symmetric resonance NO3- (3 equal bonds + resonance ring).
5. Single-molecule mechanism (336 frames = 21.0 s @ 16 fps): H3O+ + OH- -> 2 H2O (proton transfer) + unbonded Na+ & NO3- spectators.
"""

import json
import math
import os
import random
import struct
import sys
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from chem_palette import (
    MOLYMOD,
    SIM_FPS,
    add_erlenmeyer_liquid,
    add_erlenmeyer_shell,
    atom_radius,
    patch_usdz_transparency,
)

ROOT_DIR = os.path.dirname(SCRIPT_DIR)
OUT_DIR = os.path.join(ROOT_DIR, "public", "models")
os.makedirs(OUT_DIR, exist_ok=True)

FPS = SIM_FPS
FRAME_END = 672  # 42.0 seconds @ 16 fps
SCALE_MAIN = 0.0086

with open(os.path.join(SCRIPT_DIR, "btb_rdkit_coords.json"), "r", encoding="utf-8") as _f:
    BTB_RDKIT = json.load(_f)


# ---------------------------------------------------------------------------
# Exact Reference Geometries (Angstroms)
# ---------------------------------------------------------------------------
def coords_h2o_ang():
    d = 0.958
    half = math.radians(104.5 * 0.5)
    return {
        "O": (0.0, 0.0, 0.0),
        "H1": (d * math.sin(half), 0.0, d * math.cos(half)),
        "H2": (-d * math.sin(half), 0.0, d * math.cos(half)),
    }


def coords_h3o_ang():
    d = 0.976
    cos_a = math.cos(math.radians(113.0))
    cos_theta = math.sqrt((2.0 * cos_a + 1.0) / 3.0)
    sin_theta = math.sqrt(1.0 - cos_theta * cos_theta)
    r_xy = d * sin_theta
    z_h = -d * cos_theta
    pts = {"O": (0.0, 0.0, 0.0)}
    for k in range(3):
        ang = k * (2.0 * math.pi / 3.0)
        pts[f"H{k+1}"] = (r_xy * math.cos(ang), r_xy * math.sin(ang), z_h)
    return pts


def coords_oh_ang():
    return {"O": (0.0, 0.0, 0.0), "H": (0.964, 0.0, 0.0)}


def coords_no3_ang():
    d = 1.240
    pts = {"N": (0.0, 0.0, 0.0)}
    for k in range(3):
        ang = k * (2.0 * math.pi / 3.0)
        pts[f"O{k+1}"] = (d * math.cos(ang), d * math.sin(ang), 0.0)
    return pts


# ---------------------------------------------------------------------------
# Blender Helpers
# ---------------------------------------------------------------------------
def reset_scene(frame_end: int) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.frame_start = 0
    scene.frame_end = frame_end
    scene.frame_set(0)
    scene.world = bpy.data.worlds.new("World")


def make_material(name: str, rgba, roughness=0.32, metallic=0.0, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (rgba[0], rgba[1], rgba[2], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Alpha"].default_value = rgba[3]
    if rgba[3] < 0.999 and hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    if emission is not None and emission_strength > 0.0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def assign_mat(obj, mat):
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat


def shade_smooth(obj):
    for poly in obj.data.polygons:
        poly.use_smooth = True


def add_empty(name, location=(0.0, 0.0, 0.0), parent=None):
    empty = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(empty)
    empty.location = location
    if parent is not None:
        empty.parent = parent
    return empty


def add_sphere(name, radius, location, mat, parent=None, segments=14, rings=8):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=radius, location=location)
    obj = bpy.context.active_object
    obj.name = name
    shade_smooth(obj)
    assign_mat(obj, mat)
    if parent is not None:
        obj.parent = parent
    return obj


def add_cylinder(name, radius, depth, location, mat, parent=None, vertices=20, rotation=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=location, rotation=rotation)
    obj = bpy.context.active_object
    obj.name = name
    shade_smooth(obj)
    assign_mat(obj, mat)
    if parent is not None:
        obj.parent = parent
    return obj


def add_box(name, size_xyz, location, mat, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size_xyz
    bpy.ops.object.transform_apply(scale=True)
    assign_mat(obj, mat)
    if parent is not None:
        obj.parent = parent
    return obj


def add_bond(name, p1, p2, radius, mat, parent):
    v1, v2 = Vector(p1), Vector(p2)
    diff = v2 - v1
    dist = diff.length
    if dist < 1e-6:
        return None
    mid = (v1 + v2) * 0.5
    rot = diff.to_track_quat("Z", "Y").to_euler()
    return add_cylinder(name, radius, dist, tuple(mid), mat, parent=parent, vertices=8, rotation=tuple(rot))


def add_double_bond(name, p1, p2, radius, offset, mat, parent):
    v1, v2 = Vector(p1), Vector(p2)
    diff = v2 - v1
    if diff.length < 1e-6:
        return
    perp = diff.orthogonal().normalized() * offset
    add_bond(f"{name}_A", tuple(v1 + perp), tuple(v2 + perp), radius, mat, parent)
    add_bond(f"{name}_B", tuple(v1 - perp), tuple(v2 - perp), radius, mat, parent)


def key_loc(obj, frame: int, loc):
    obj.location = loc
    obj.keyframe_insert(data_path="location", frame=frame)


def key_scale(obj, frame: int, scale):
    obj.scale = scale
    obj.keyframe_insert(data_path="scale", frame=frame)


def key_rot(obj, frame: int, rot):
    obj.rotation_euler = rot
    obj.keyframe_insert(data_path="rotation_euler", frame=frame)


def set_constant_interpolation(obj):
    if obj.animation_data and obj.animation_data.action:
        act = obj.animation_data.action
        fcurves = getattr(act, "fcurves", None)
        if fcurves is None and hasattr(act, "layers"):
            fcurves = [fc for lyr in act.layers for st in lyr.strips for cb in st.channelbags for fc in cb.fcurves]
        for fc in fcurves or []:
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"


def merge_glb_animations(glb_path: str) -> None:
    with open(glb_path, "rb") as f:
        data = f.read()
    magic, version, _ = struct.unpack_from("<III", data, 0)
    if magic != 0x46546C67 or version != 2:
        return
    json_len, json_type = struct.unpack_from("<II", data, 12)
    if json_type != 0x4E4F534A:
        return
    json_end = 20 + json_len
    gltf = json.loads(data[20:json_end].decode("utf-8"))
    anims = gltf.get("animations", [])
    if len(anims) > 1:
        samplers, channels = [], []
        for a in anims:
            off = len(samplers)
            samplers.extend(a.get("samplers", []))
            for ch in a.get("channels", []):
                c = dict(ch)
                c["sampler"] = ch["sampler"] + off
                channels.append(c)
        gltf["animations"] = [{"name": "MainAnimation", "samplers": samplers, "channels": channels}]
        new_json = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
        new_json += b" " * ((4 - len(new_json) % 4) % 4)
        rest = data[json_end:]
        header = struct.pack("<IIIII", magic, version, 12 + 8 + len(new_json) + len(rest), len(new_json), json_type)
        with open(glb_path, "wb") as f:
            f.write(header + new_json + rest)


def export_both(base_name: str) -> None:
    glb_path = os.path.join(OUT_DIR, f"{base_name}.glb")
    usdz_path = os.path.join(OUT_DIR, f"{base_name}.usdz")

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_animations=True,
        export_animation_mode="SCENE",
        export_bake_animation=True,
        export_materials="EXPORT",
        export_normals=True,
    )
    merge_glb_animations(glb_path)
    print(f"[EXPORTED GLB] {glb_path} ({os.path.getsize(glb_path)} bytes)")

    bpy.ops.wm.usd_export(
        filepath=usdz_path,
        selected_objects_only=False,
        export_animation=True,
        export_materials=True,
        generate_preview_surface=True,
        export_normals=True,
        triangulate_meshes=True,
        convert_orientation=True,
        export_global_forward_selection="NEGATIVE_Z",
        export_global_up_selection="Y",
        meters_per_unit=1.0,
        usdz_downscale_size="KEEP",
    )
    patched = patch_usdz_transparency(usdz_path)
    print(f"[EXPORTED USDZ] {usdz_path} ({os.path.getsize(usdz_path)} bytes) | transparent_mats={len(patched)}")


def build_ar4_mats():
    return {
        "base": make_material("LabBase", (0.14, 0.17, 0.21, 1.0), roughness=0.55, metallic=0.1),
        "stand_metal": make_material("StandMetal", (0.55, 0.60, 0.65, 1.0), roughness=0.25, metallic=0.85),
        "glass": make_material("ErlenmeyerGlass", (0.85, 0.94, 1.0, 0.11), roughness=0.08, metallic=0.0),
        "water": make_material("WaterSolution", (0.62, 0.86, 0.99, 0.06), roughness=0.06),
        "strong_badge": make_material("StrongAccent", (0.90, 0.28, 0.22, 1.0), roughness=0.35),
        "H_cov": make_material("Atom_H_Covalent", MOLYMOD["H_cov"], roughness=0.24),
        "N": make_material("Atom_N", MOLYMOD["N"], roughness=0.24),
        "O": make_material("Atom_O", MOLYMOD["O"], roughness=0.24),
        "C": make_material("Atom_C", MOLYMOD["C"], roughness=0.30),
        "S": make_material("Atom_S", MOLYMOD["S"], roughness=0.28),
        "Br": make_material("Atom_Br", MOLYMOD["Br"], roughness=0.28),
        "H_plus": make_material("Ion_H_Plus", MOLYMOD["H_plus"], roughness=0.16, emission=MOLYMOD["H_plus"][:3], emission_strength=2.0),
        "Na_plus": make_material("Ion_Na_Plus", MOLYMOD["Na_plus"], roughness=0.26, metallic=0.20),
        "OH_minus": make_material("Ion_OH_Minus", MOLYMOD["O"], roughness=0.24),
        "bond": make_material("ChemBond", MOLYMOD["Bond"], roughness=0.32),
        "bond_double": make_material("ChemBondDouble", MOLYMOD["Bond_Double"], roughness=0.24, metallic=0.25),
        "resonance": make_material("ResonanceRing", (0.38, 0.68, 1.0, 0.48), roughness=0.2, emission=(0.30, 0.62, 1.0), emission_strength=0.65),
        "flash": make_material("Ion_Flash", (1.0, 0.95, 0.55, 1.0), roughness=0.1, emission=(1.0, 0.92, 0.45), emission_strength=5.0),
        "btb_yellow": make_material("BTB_Yellow", (0.98, 0.82, 0.08, 0.22), roughness=0.08),
        "btb_green": make_material("BTB_Green", (0.10, 0.78, 0.36, 0.22), roughness=0.08),
        "btb_blue": make_material("BTB_Blue", (0.08, 0.44, 0.96, 0.22), roughness=0.08),
        # Translucent pi-electron conjugation halos preserving true CPK atom colors underneath!
        "pi_yellow": make_material("PiCloud_Yellow", (0.98, 0.82, 0.08, 0.24), roughness=0.18, emission=(0.95, 0.78, 0.08), emission_strength=0.75),
        "pi_blue": make_material("PiCloud_Blue", (0.10, 0.50, 0.98, 0.28), roughness=0.18, emission=(0.10, 0.46, 0.98), emission_strength=0.95),
    }


# ---------------------------------------------------------------------------
# Molecular Species Builders (Unified Covalent/Ionic Radii, True Resonance)
# ---------------------------------------------------------------------------
def build_molecule_h2o(name, loc, mats, parent, scale):
    root = add_empty(name, loc, parent=parent)
    pts = coords_h2o_ang()
    o_xyz = tuple(c * scale for c in pts["O"])
    h1_xyz = tuple(c * scale for c in pts["H1"])
    h2_xyz = tuple(c * scale for c in pts["H2"])
    add_sphere(f"{name}_O", atom_radius("O", scale), o_xyz, mats["O"], parent=root, segments=12, rings=8)
    add_sphere(f"{name}_H1", atom_radius("H", scale), h1_xyz, mats["H_cov"], parent=root, segments=10, rings=6)
    add_sphere(f"{name}_H2", atom_radius("H", scale), h2_xyz, mats["H_cov"], parent=root, segments=10, rings=6)
    b_rad = 0.11 * scale
    add_bond(f"{name}_B1", o_xyz, h1_xyz, b_rad, mats["bond"], root)
    add_bond(f"{name}_B2", o_xyz, h2_xyz, b_rad, mats["bond"], root)
    return root


def build_molecule_h3o(name, loc, mats, parent, scale):
    root = add_empty(name, loc, parent=parent)
    pts = coords_h3o_ang()
    o_xyz = tuple(c * scale for c in pts["O"])
    add_sphere(f"{name}_O", atom_radius("O", scale), o_xyz, mats["O"], parent=root, segments=12, rings=8)
    b_rad = 0.11 * scale
    for k in range(1, 4):
        h_xyz = tuple(c * scale for c in pts[f"H{k}"])
        h_mat = mats["H_plus"] if k == 3 else mats["H_cov"]
        add_sphere(f"{name}_H{k}", atom_radius("H", scale), h_xyz, h_mat, parent=root, segments=10, rings=6)
        add_bond(f"{name}_B{k}", o_xyz, h_xyz, b_rad, mats["bond"], root)
    return root


def build_molecule_oh(name, loc, mats, parent, scale):
    root = add_empty(name, loc, parent=parent)
    pts = coords_oh_ang()
    o_xyz = tuple(c * scale for c in pts["O"])
    h_xyz = tuple(c * scale for c in pts["H"])
    add_sphere(f"{name}_O", atom_radius("O", scale), o_xyz, mats["OH_minus"], parent=root, segments=12, rings=8)
    add_sphere(f"{name}_H", atom_radius("H", scale), h_xyz, mats["H_cov"], parent=root, segments=10, rings=6)
    add_bond(f"{name}_B", o_xyz, h_xyz, 0.11 * scale, mats["bond"], root)
    return root


def build_molecule_no3(name, loc, mats, parent, scale):
    """Symmetric D3h NO3- (3 equal N-O bonds + resonance ring — no double-counting!)."""
    root = add_empty(name, loc, parent=parent)
    pts = coords_no3_ang()
    n_xyz = tuple(c * scale for c in pts["N"])
    add_sphere(f"{name}_N", atom_radius("N", scale), n_xyz, mats["N"], parent=root, segments=12, rings=8)
    b_rad = 0.11 * scale
    for k in range(1, 4):
        o_xyz = tuple(c * scale for c in pts[f"O{k}"])
        add_sphere(f"{name}_O{k}", atom_radius("O", scale), o_xyz, mats["O"], parent=root, segments=12, rings=8)
        add_bond(f"{name}_B{k}", n_xyz, o_xyz, b_rad, mats["bond"], root)
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.68 * scale,
        minor_radius=0.055 * scale,
        major_segments=24,
        minor_segments=8,
        location=(0.0, 0.0, 0.0),
    )
    ring = bpy.context.active_object
    ring.name = f"{name}_Resonance"
    shade_smooth(ring)
    assign_mat(ring, mats["resonance"])
    ring.parent = root
    return root


def build_molecule_btb_rdkit(name, loc, mats, parent, scale, deprotonated: bool):
    """Real RDKit MMFF94s 3D Bromothymol Blue (HIn- yellow vs In2- blue) with true CPK colors + pi-conjugation halo."""
    root = add_empty(name, loc, parent=parent)
    spec = BTB_RDKIT["btb_blue" if deprotonated else "btb_yellow"]
    el_mats = {"C": mats["C"], "O": mats["O"], "S": mats["S"], "Br": mats["Br"], "H": mats["H_cov"]}

    scaled_pts = []
    for idx, atom in enumerate(spec["atoms"]):
        el = atom["el"]
        xyz = tuple(c * scale for c in atom["xyz"])
        scaled_pts.append(xyz)
        r = atom_radius(el, scale, mult=0.46)
        add_sphere(f"{name}_A{idx}_{el}", r, xyz, el_mats.get(el, mats["C"]), parent=root, segments=8, rings=6)

    b_rad = 0.095 * scale
    for b_idx, (a1, a2, bt) in enumerate(spec["bonds"]):
        p1, p2 = scaled_pts[a1], scaled_pts[a2]
        if bt == 2:
            add_double_bond(f"{name}_DB{b_idx}", p1, p2, 0.068 * scale, 0.088 * scale, mats["bond_double"], root)
        else:
            add_bond(f"{name}_B{b_idx}", p1, p2, b_rad, mats["bond"], root)

    # Translucent pi-electron conjugation cloud around the chromophore showing yellow (HIn-) vs blue (In2-) absorption shift!
    cloud_mat = mats["pi_blue"] if deprotonated else mats["pi_yellow"]
    cloud = add_sphere(f"{name}_PiCloud", 4.8 * scale, (0.0, 0.0, 0.0), cloud_mat, parent=root, segments=16, rings=10)
    cloud.scale = (1.12, 0.92, 0.62)
    return root


# ---------------------------------------------------------------------------
# Main AR 4 Titration Scene Builder (Erlenmeyer + Sigmoidal BTB + RDKit BTB)
# ---------------------------------------------------------------------------
def build_ar4_main_scene() -> None:
    reset_scene(FRAME_END)
    mats = build_ar4_mats()
    root = add_empty("AR4_Root", (0.0, 0.0, 0.0))

    # Stand & Burette Apparatus (widened slightly so Na+ & OH- fit at TRUE 1:1 scale — ZERO size jump!)
    add_box("TitrationBase", (0.28, 0.24, 0.012), (0.0, 0.0, 0.006), mats["base"], parent=root)
    add_cylinder("StandRod", 0.006, 0.43, (-0.112, -0.02, 0.227), mats["stand_metal"], parent=root)
    add_cylinder("ClampArm", 0.004, 0.110, (-0.058, -0.01, 0.315), mats["stand_metal"], parent=root, rotation=(0.0, math.pi * 0.5, 0.15))

    burette_x = 0.0
    burette_r = 0.025
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=burette_r, depth=0.175, end_fill_type="NOTHING", location=(burette_x, 0.0, 0.314))
    bwall = bpy.context.active_object
    bwall.name = "BuretteGlass"
    shade_smooth(bwall)
    assign_mat(bwall, mats["glass"])
    bwall.parent = root
    bpy.ops.mesh.primitive_torus_add(major_radius=burette_r, minor_radius=0.0018, major_segments=28, minor_segments=8, location=(burette_x, 0.0, 0.4015))
    brim = bpy.context.active_object
    brim.name = "BuretteRim"
    shade_smooth(brim)
    assign_mat(brim, mats["glass"])
    brim.parent = root

    add_cylinder("BuretteTip", 0.0045, 0.032, (burette_x, 0.0, 0.210), mats["glass"], parent=root, vertices=16)
    stopcock = add_cylinder("Stopcock", 0.0060, 0.034, (burette_x, 0.0, 0.222), mats["strong_badge"], parent=root, rotation=(math.pi * 0.5, 0.0, 0.0))
    # Rotate stopcock OPEN (vertical) during Stage B & Stage D drops, CLOSED (horizontal) during Stage A, C, and final hold!
    for f_sc, rot_sc in [
        (0, (math.pi * 0.5, 0.0, 0.0)), (150, (math.pi * 0.5, 0.0, 0.0)),
        (156, (0.0, 0.0, 0.0)), (318, (0.0, 0.0, 0.0)),
        (324, (math.pi * 0.5, 0.0, 0.0)), (462, (math.pi * 0.5, 0.0, 0.0)),
        (468, (0.0, 0.0, 0.0)), (522, (0.0, 0.0, 0.0)),
        (528, (math.pi * 0.5, 0.0, 0.0)), (FRAME_END, (math.pi * 0.5, 0.0, 0.0)),
    ]:
        key_rot(stopcock, f_sc, rot_sc)

    # Burette NaOH liquid column draining smoothly across 7 drops (8 -> 3 -> 1)
    z_bot = 0.230
    col_h0 = 0.156
    naoh_col = add_cylinder("NaOH_Column", burette_r - 0.0025, col_h0, (burette_x, 0.0, z_bot + col_h0 * 0.5), mats["water"], parent=root, vertices=24)

    drop_frames = [172, 208, 244, 280, 316, 484, 520]
    key_scale(naoh_col, 0, (1.0, 1.0, 1.0))
    key_loc(naoh_col, 0, (burette_x, 0.0, z_bot + col_h0 * 0.5))
    for d_idx, fd in enumerate(drop_frames):
        prev_frac = (8 - d_idx) / 8.0
        next_frac = (8 - (d_idx + 1)) / 8.0
        prev_h = col_h0 * prev_frac
        next_h = col_h0 * next_frac
        key_scale(naoh_col, fd - 16, (1.0, 1.0, prev_frac))
        key_loc(naoh_col, fd - 16, (burette_x, 0.0, z_bot + prev_h * 0.5))
        key_scale(naoh_col, fd, (1.0, 1.0, next_frac))
        key_loc(naoh_col, fd, (burette_x, 0.0, z_bot + next_h * 0.5))
    final_frac = 1.0 / 8.0
    key_scale(naoh_col, FRAME_END, (1.0, 1.0, final_frac))
    key_loc(naoh_col, FRAME_END, (burette_x, 0.0, z_bot + col_h0 * final_frac * 0.5))

    # True Conical Erlenmeyer Flask (standard analytical chemistry titration vessel!)
    flask_base_z = 0.012
    flask_bot_r = 0.104
    flask_neck_r = 0.044
    flask_body_h = 0.132
    flask_neck_h = 0.040
    add_erlenmeyer_shell(bpy, "ErlenmeyerFlask", 0.0, 0.0, flask_base_z, flask_bot_r, flask_neck_r, flask_body_h, flask_neck_h, mats["glass"], parent=root)

    # SIGMOIDAL BTB COLOR TRANSITION + VOLUME-CONSERVING RISING LIQUID LEVEL!
    # Analytical chemistry accuracy for strong acid (HNO3) + strong base (NaOH):
    # - Drops 1..4 (f0..315, pH ~1.0 -> 2.0): 100% pure acidic YELLOW (pH << 6.0)!
    # - Drop 5 nearing equivalence (f316..360, pH 6.0 -> 7.0): 8-step sigmoidal Yellow -> Green!
    # - Equivalence hold (f360..484, pH ~7.0): Equivalence GREEN!
    # - Drops 6 & 7 (f484..528, pH > 7.6): 6-step sharp sigmoidal Green -> Blue!
    # - Final excess base (f528..672): BLUE!
    base_liq_h = 0.094
    c_yellow = (0.98, 0.82, 0.08)
    c_green = (0.10, 0.78, 0.36)
    c_blue = (0.08, 0.44, 0.96)

    def _lerp_rgb(c1, c2, u: float):
        return (c1[0] + (c2[0] - c1[0]) * u, c1[1] + (c2[1] - c1[1]) * u, c1[2] + (c2[2] - c1[2]) * u)

    def _liq_z_scale_at(frame: int) -> float:
        drops_in = sum(1 for fd in drop_frames if frame >= fd)
        return 0.90 + 0.022 * drops_in  # smoothly rises 0.90 -> 1.054 as 7 drops enter!

    # Split Yellow into 5 volume steps matching drops 0..4, then sigmoidal Yellow->Green, Green, Green->Blue, Blue
    grad_steps = [
        (0, 172, "Solution_Yellow_0", "BTB_Yellow", c_yellow),
        (172, 208, "Solution_Yellow_1", "BTB_Yellow", c_yellow),
        (208, 244, "Solution_Yellow_2", "BTB_Yellow", c_yellow),
        (244, 280, "Solution_Yellow_3", "BTB_Yellow", c_yellow),
        (280, 316, "Solution_Yellow_4", "BTB_Yellow", c_yellow),
    ]
    # Sigmoidal Yellow -> Green right around Drop 5 (f316..360, 8 steps of 5.5f)
    for k in range(1, 9):
        # S-curve weighting for steep sigmoidal pH jump
        t_lin = k / 9.0
        u = t_lin * t_lin * (3.0 - 2.0 * t_lin)
        f0 = 316 + int((k - 1) * 44 / 8)
        f1 = 316 + int(k * 44 / 8)
        grad_steps.append((f0, f1, f"Solution_Grad_{k:02d}", f"BTB_Grad_{k:02d}", _lerp_rgb(c_yellow, c_green, u)))
    # Equivalence Green hold (f360..484)
    grad_steps.append((360, 484, "Solution_Green", "BTB_Green", c_green))
    # Sharp sigmoidal Green -> Blue after Drop 6 enters (f484..528, 6 steps)
    for k in range(1, 7):
        t_lin = k / 7.0
        u = t_lin * t_lin * (3.0 - 2.0 * t_lin)
        f0 = 484 + int((k - 1) * 44 / 6)
        f1 = 484 + int(k * 44 / 6)
        grad_steps.append((f0, f1, f"Solution_Grad_{10 + k:02d}", f"BTB_Grad_{10 + k:02d}", _lerp_rgb(c_green, c_blue, u)))
    # Final excess-base Blue (f528..FRAME_END)
    grad_steps.append((528, FRAME_END + 1, "Solution_Blue", "BTB_Blue", c_blue))

    for f_start, f_end, node_name, mat_name, rgb in grad_steps:
        if mat_name == "BTB_Yellow":
            g_mat = mats["btb_yellow"]
        elif mat_name == "BTB_Green":
            g_mat = mats["btb_green"]
        elif mat_name == "BTB_Blue":
            g_mat = mats["btb_blue"]
        else:
            g_mat = make_material(mat_name, (rgb[0], rgb[1], rgb[2], 0.22), roughness=0.08)

        liq_h_step = base_liq_h * _liq_z_scale_at(f_start)
        liq_obj = add_erlenmeyer_liquid(
            bpy, node_name, 0.0, 0.0, flask_base_z, flask_bot_r, flask_neck_r, flask_body_h, liq_h_step, g_mat, parent=root, vertices=28
        )
        if f_start == 0:
            key_scale(liq_obj, 0, (1.0, 1.0, 1.0))
            key_scale(liq_obj, f_end, (0.0001, 0.0001, 0.0001))
            key_scale(liq_obj, FRAME_END, (0.0001, 0.0001, 0.0001))
        elif f_end > FRAME_END:
            key_scale(liq_obj, 0, (0.0001, 0.0001, 0.0001))
            key_scale(liq_obj, f_start, (1.0, 1.0, 1.0))
            key_scale(liq_obj, FRAME_END, (1.0, 1.0, 1.0))
        else:
            key_scale(liq_obj, 0, (0.0001, 0.0001, 0.0001))
            key_scale(liq_obj, f_start, (1.0, 1.0, 1.0))
            key_scale(liq_obj, f_end, (0.0001, 0.0001, 0.0001))
            key_scale(liq_obj, FRAME_END, (0.0001, 0.0001, 0.0001))
        set_constant_interpolation(liq_obj)

    # Falling NaOH droplets from burette tip (z=0.194) into Erlenmeyer neck/liquid (z=0.105)
    drop_visual = add_sphere("NaOH_Drop_Visual", 0.0046, (0.0, 0.0, 0.192), mats["water"], parent=root, segments=10, rings=6)
    key_scale(drop_visual, 0, (0.001, 0.001, 0.001))
    for fd in drop_frames:
        key_scale(drop_visual, fd - 17, (0.001, 0.001, 0.001))
        key_loc(drop_visual, fd - 16, (0.0, 0.0, 0.192))
        key_scale(drop_visual, fd - 14, (1.0, 1.0, 1.0))
        key_loc(drop_visual, fd - 1, (0.0, 0.0, 0.104))
        key_scale(drop_visual, fd - 1, (1.0, 1.0, 1.0))
        key_scale(drop_visual, fd + 1, (0.001, 0.001, 0.001))
    key_scale(drop_visual, FRAME_END, (0.001, 0.001, 0.001))

    def key_brownian(obj, base_xyz, f_start, f_end, step, rng: random.Random, amp=0.004):
        bx, by, bz = base_xyz
        for f in range(f_start, f_end + 1, step):
            # Stay cleanly inside the conical Erlenmeyer liquid wall!
            nz = max(0.025, min(0.094, bz + rng.uniform(-amp * 0.6, amp * 0.6)))
            max_r = max(0.032, (flask_bot_r + (flask_neck_r - flask_bot_r) * ((nz - flask_base_z) / flask_body_h)) - 0.022)
            nx = max(-max_r, min(max_r, bx + rng.uniform(-amp, amp)))
            ny = max(-max_r, min(max_r, by + rng.uniform(-amp, amp)))
            key_loc(obj, f, (nx, ny, nz))
            key_rot(obj, f, (rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35)))

    # 1) 5 NO3- spectator ions (symmetric resonance, staying cleanly inside conical flask)
    no3_bases = [
        (-0.056, -0.034, 0.032),
        ( 0.056, -0.034, 0.042),
        (-0.046,  0.038, 0.068),
        ( 0.046,  0.036, 0.074),
        ( 0.000, -0.054, 0.052),
    ]
    for i, b_xyz in enumerate(no3_bases):
        no3 = build_molecule_no3(f"TitrSpect_NO3_{i}", b_xyz, mats, root, SCALE_MAIN)
        key_brownian(no3, b_xyz, 0, FRAME_END, 32, random.Random(600 + i), amp=0.004)

    # 2) 5 H3O+ neutralized one-by-one -> 10 H2O (proton radius STRICTLY < H_cov!)
    h3o_bases = [
        (-0.032,  0.020, 0.034),
        ( 0.032,  0.020, 0.042),
        (-0.028, -0.030, 0.060),
        ( 0.028, -0.028, 0.066),
        ( 0.000,  0.036, 0.078),
    ]
    react_frames = [196, 232, 268, 304, 340]
    h2o_spread_targets = [
        (-0.050,  0.008, 0.030), (-0.016,  0.042, 0.038),
        ( 0.048,  0.006, 0.034), ( 0.016,  0.042, 0.048),
        (-0.044, -0.014, 0.058), (-0.014, -0.044, 0.070),
        ( 0.044, -0.014, 0.062), ( 0.016, -0.042, 0.074),
        (-0.024,  0.040, 0.078), ( 0.024,  0.038, 0.082),
    ]

    r_hp_main = atom_radius("H_plus", SCALE_MAIN)
    for i, h_base in enumerate(h3o_bases):
        rng_h = random.Random(700 + i)
        f_react = react_frames[i]
        f_depart = f_react - 14
        # H3O+ and OH- approach closely before proton transfer (meet midpoint -> zero long-range jump!)
        oh_meet = (h_base[0] * 0.62, h_base[1] * 0.62, min(0.088, h_base[2] + 0.012))
        h3o_meet = (h_base[0] * 0.78, h_base[1] * 0.78, h_base[2] + 0.004)

        h3o = build_molecule_h3o(f"Titr_H_{i}", h_base, mats, root, SCALE_MAIN)
        key_brownian(h3o, h_base, 0, max(0, f_react - 26), 26, rng_h, amp=0.004)
        key_loc(h3o, f_depart - 1, h3o_meet)
        # ZERO 4-H DUPLICATION: H3O+ converts to H2O_0 the EXACT frame (f_depart) that the orange proton departs!
        key_scale(h3o, 0, (1.0, 1.0, 1.0))
        key_scale(h3o, f_depart - 1, (1.0, 1.0, 1.0))
        key_scale(h3o, f_depart, (0.001, 0.001, 0.001))
        key_scale(h3o, FRAME_END, (0.001, 0.001, 0.001))

        proton = add_sphere(f"Titr_Proton_{i}", r_hp_main, h3o_meet, mats["H_plus"], parent=root, segments=10, rings=6)
        key_scale(proton, 0, (0.001, 0.001, 0.001))
        key_scale(proton, f_depart - 1, (0.001, 0.001, 0.001))
        key_scale(proton, f_depart, (1.0, 1.0, 1.0))
        key_loc(proton, f_depart, h3o_meet)
        key_loc(proton, f_react - 1, oh_meet)
        key_scale(proton, f_react - 1, (1.0, 1.0, 1.0))
        key_scale(proton, f_react, (0.001, 0.001, 0.001))
        key_scale(proton, FRAME_END, (0.001, 0.001, 0.001))

        flash = add_sphere(f"Titr_Flash_{i}", 0.0085, oh_meet, mats["flash"], parent=root, segments=10, rings=6)
        key_scale(flash, 0, (0.001, 0.001, 0.001))
        key_scale(flash, f_react - 1, (0.001, 0.001, 0.001))
        key_scale(flash, f_react + 3, (1.40, 1.40, 1.40))
        key_scale(flash, f_react + 10, (0.001, 0.001, 0.001))
        key_scale(flash, FRAME_END, (0.001, 0.001, 0.001))

        # H2O #0 forms immediately when H3O+ loses its H+ (f_depart); H2O #1 forms when OH- receives H+ (f_react)!
        w0 = build_molecule_h2o(f"Titr_H2O_{i * 2}", h3o_meet, mats, root, SCALE_MAIN)
        key_scale(w0, 0, (0.001, 0.001, 0.001))
        key_scale(w0, f_depart - 1, (0.001, 0.001, 0.001))
        key_scale(w0, f_depart, (1.0, 1.0, 1.0))
        key_loc(w0, f_depart, h3o_meet)
        key_loc(w0, f_react + 28, h2o_spread_targets[i * 2])
        key_brownian(w0, h2o_spread_targets[i * 2], f_react + 36, FRAME_END, 32, random.Random(800 + i * 2), amp=0.004)

        w1 = build_molecule_h2o(f"Titr_H2O_{i * 2 + 1}", oh_meet, mats, root, SCALE_MAIN)
        key_scale(w1, 0, (0.001, 0.001, 0.001))
        key_scale(w1, f_react - 1, (0.001, 0.001, 0.001))
        key_scale(w1, f_react, (1.0, 1.0, 1.0))
        key_loc(w1, f_react, oh_meet)
        key_loc(w1, f_react + 28, h2o_spread_targets[i * 2 + 1])
        key_brownian(w1, h2o_spread_targets[i * 2 + 1], f_react + 36, FRAME_END, 32, random.Random(801 + i * 2), amp=0.004)

    # 3) 8 Na+ (CPK Violet) & 8 OH- at CONSTANT 1:1 PHYSICAL SCALE inside burette AND flask!
    na_r = atom_radius("Na", SCALE_MAIN)
    na_targets = [
        (-0.058,  0.004, 0.042), ( 0.058,  0.006, 0.048),
        (-0.048, -0.024, 0.072), ( 0.048, -0.022, 0.076),
        (-0.012, -0.048, 0.032),
        (-0.028,  0.048, 0.038), ( 0.028, -0.048, 0.044),
    ]
    burette_slots = [
        ( 0.000,  0.000, 0.240),
        (-0.005,  0.005, 0.258),
        ( 0.005, -0.005, 0.276),
        (-0.005,  0.004, 0.295),
        ( 0.005,  0.005, 0.314),
        (-0.005, -0.005, 0.333),
        ( 0.005, -0.005, 0.352),
        (-0.005,  0.005, 0.371),
    ]

    for i in range(8):
        bx0, by0, bz0 = burette_slots[i]
        na = add_sphere(f"Titr_Na_{i}", na_r, (bx0 - 0.006, by0, bz0), mats["Na_plus"], parent=root, segments=14, rings=8)
        oh = build_molecule_oh(f"Titr_OH_{i}", (bx0 + 0.006, by0, bz0 + 0.003), mats, root, SCALE_MAIN)
        key_loc(na, 0, (bx0 - 0.006, by0, bz0))
        key_loc(oh, 0, (bx0 + 0.006, by0, bz0 + 0.003))

        preceding_drops = min(i, len(drop_frames))
        for d in range(preceding_drops):
            fd = drop_frames[d]
            rx0, ry0, rz0 = burette_slots[i - d]
            rx1, ry1, rz1 = burette_slots[i - d - 1]
            key_loc(na, fd - 16, (rx0 - 0.006, ry0, rz0))
            key_loc(oh, fd - 16, (rx0 + 0.006, ry0, rz0 + 0.003))
            key_loc(na, fd, (rx1 - 0.006, ry1, rz1))
            key_loc(oh, fd, (rx1 + 0.006, ry1, rz1 + 0.003))

        if i < 7:
            f_in = drop_frames[i]
            b_bot_x, b_bot_y, b_bot_z = burette_slots[0]
            key_loc(na, f_in - 16, (b_bot_x - 0.006, b_bot_y, b_bot_z))
            key_loc(oh, f_in - 16, (b_bot_x + 0.006, b_bot_y, b_bot_z + 0.003))
            key_loc(na, f_in - 8, (0.0, 0.0, 0.205))
            key_loc(oh, f_in - 8, (0.0, 0.0, 0.200))
            key_loc(na, f_in, (0.0, 0.0, 0.104))
            key_loc(oh, f_in, (0.0, 0.0, 0.104))

            na_xyz = na_targets[i]
            key_loc(na, f_in + 22, na_xyz)
            key_brownian(na, na_xyz, f_in + 30, FRAME_END, 32, random.Random(900 + i), amp=0.004)

            if i < 5:
                h_base = h3o_bases[i]
                oh_meet = (h_base[0] * 0.62, h_base[1] * 0.62, min(0.088, h_base[2] + 0.012))
                f_react = react_frames[i]
                key_loc(oh, f_react - 14, oh_meet)
                key_scale(oh, 0, (1.0, 1.0, 1.0))
                key_scale(oh, f_react - 1, (1.0, 1.0, 1.0))
                key_scale(oh, f_react, (0.001, 0.001, 0.001))
                key_scale(oh, FRAME_END, (0.001, 0.001, 0.001))
            else:
                oh_free_xyz = (-0.032, -0.040, 0.044) if i == 5 else (0.032, 0.036, 0.062)
                key_loc(oh, f_in + 24, oh_free_xyz)
                key_brownian(oh, oh_free_xyz, f_in + 32, FRAME_END, 32, random.Random(950 + i), amp=0.004)
        else:
            rx_end, ry_end, rz_end = burette_slots[0]
            key_loc(na, FRAME_END, (rx_end - 0.006, ry_end, rz_end))
            key_loc(oh, FRAME_END, (rx_end + 0.006, ry_end, rz_end + 0.002))

    # 4) CONSTANT 2 RDKit 3D Bromothymol Blue Indicator Molecules (STRICT MOLECULE CONSERVATION!):
    #    - Stage A & B (f0..359):   2 HIn- (yellow)   -> 100% HIn-
    #    - Stage C Eq (f360..523):  1 HIn- (yellow) + 1 In2- (blue) -> exact 1:1 ratio!
    #    - Stage D Base (f524..672): 2 In2- (blue)    -> 100% In2-!
    btb_scale = SCALE_MAIN * 0.38
    left_pos = (-0.025, 0.042, 0.086)
    right_pos = (0.025, 0.042, 0.086)

    # Left BTB molecule: HIn- (0..523) -> converts to In2- (524..672)
    hin_L = build_molecule_btb_rdkit("Titr_BTB_L_HIn", left_pos, mats, root, btb_scale, deprotonated=False)
    in_L = build_molecule_btb_rdkit("Titr_BTB_L_In", left_pos, mats, root, btb_scale, deprotonated=True)
    # Right BTB molecule: HIn- (0..359) -> converts to In2- at equivalence (360..672)
    hin_R = build_molecule_btb_rdkit("Titr_BTB_R_HIn", right_pos, mats, root, btb_scale, deprotonated=False)
    in_R = build_molecule_btb_rdkit("Titr_BTB_R_In", right_pos, mats, root, btb_scale, deprotonated=True)

    for obj, f_on, f_off in [
        (hin_L, 0, 524),
        (in_L, 524, FRAME_END + 1),
        (hin_R, 0, 360),
        (in_R, 360, FRAME_END + 1),
    ]:
        if f_on == 0:
            key_scale(obj, 0, (1.0, 1.0, 1.0))
            key_scale(obj, f_off - 1, (1.0, 1.0, 1.0))
            key_scale(obj, f_off, (0.001, 0.001, 0.001))
            key_scale(obj, FRAME_END, (0.001, 0.001, 0.001))
        else:
            key_scale(obj, 0, (0.001, 0.001, 0.001))
            key_scale(obj, f_on - 1, (0.001, 0.001, 0.001))
            key_scale(obj, f_on, (1.0, 1.0, 1.0))
            key_scale(obj, FRAME_END, (1.0, 1.0, 1.0))
        key_rot(obj, 0, (0.35, 0.0, 0.0))
        key_rot(obj, FRAME_END, (0.35, 0.60, 0.70))

    for tag_f, pos_f, f_sw in [("Eq", right_pos, 360), ("Base", left_pos, 524)]:
        ind_flash = add_sphere(f"Titr_Ind_Flash_{tag_f}", 0.0095, pos_f, mats["flash"], parent=root, segments=10, rings=6)
        key_scale(ind_flash, 0, (0.001, 0.001, 0.001))
        key_scale(ind_flash, f_sw - 2, (0.001, 0.001, 0.001))
        key_scale(ind_flash, f_sw + 2, (1.35, 1.35, 1.35))
        key_scale(ind_flash, f_sw + 9, (0.001, 0.001, 0.001))
        key_scale(ind_flash, FRAME_END, (0.001, 0.001, 0.001))

    export_both("ar4_titration_btb")


# ---------------------------------------------------------------------------
# Single-Molecule Titration Mechanism (336 frames = 21.0 s @ 16 fps)
# ---------------------------------------------------------------------------
def build_ar4_single_mechanism() -> None:
    FRAME_M = 336  # 21.0 s @ SIM_FPS (16 fps)
    reset_scene(FRAME_M)
    mats = build_ar4_mats()
    root = add_empty("AR4_Single_Root", (0.0, 0.0, 0.0))

    scale_m = 0.024
    stage_disc = make_material("StageDisc", (0.55, 0.80, 0.96, 0.16), roughness=0.2)
    add_cylinder("AqueousStage", 0.21, 0.006, (0.0, 0.0, 0.003), stage_disc, parent=root, vertices=48)

    # Row 1 (upper z=0.125): H3O+ + OH- -> ZERO 4-H DUPLICATION!
    #   f0..87: H3O+ (left) approaches OH- (right)
    #   f88: H3O+ immediately loses its orange H+ -> becomes H2O_1 (2 H) while the SOLE orange H+ flies across (f88..179)!
    #   f180: OH- accepts that orange H+ -> becomes H2O_2 (2 H); both separate cleanly!
    h3o = build_molecule_h3o("Mech_H3O", (-0.095, 0.0, 0.125), mats, root, scale_m)
    oh = build_molecule_oh("Mech_OH", (0.095, 0.0, 0.125), mats, root, scale_m)
    proton = add_sphere("Mech_Proton", atom_radius("H_plus", scale_m), (-0.048, 0.0, 0.125), mats["H_plus"], parent=root, segments=12, rings=8)
    flash = add_sphere("Mech_Flash", 0.015, (0.036, 0.0, 0.125), mats["flash"], parent=root, segments=12, rings=8)
    w1 = build_molecule_h2o("Mech_H2O_1", (-0.048, 0.0, 0.125), mats, root, scale_m)
    w2 = build_molecule_h2o("Mech_H2O_2", (0.048, 0.0, 0.125), mats, root, scale_m)

    key_loc(h3o, 0, (-0.095, 0.0, 0.125)); key_loc(h3o, 87, (-0.048, 0.0, 0.125))
    key_scale(h3o, 0, (1, 1, 1)); key_scale(h3o, 87, (1, 1, 1)); key_scale(h3o, 88, (0.001, 0.001, 0.001)); key_scale(h3o, FRAME_M, (0.001, 0.001, 0.001))

    key_loc(oh, 0, (0.095, 0.0, 0.125)); key_loc(oh, 88, (0.048, 0.0, 0.125)); key_loc(oh, 179, (0.048, 0.0, 0.125))
    key_scale(oh, 0, (1, 1, 1)); key_scale(oh, 179, (1, 1, 1)); key_scale(oh, 180, (0.001, 0.001, 0.001)); key_scale(oh, FRAME_M, (0.001, 0.001, 0.001))

    key_scale(proton, 0, (0.001, 0.001, 0.001)); key_scale(proton, 87, (0.001, 0.001, 0.001))
    key_scale(proton, 88, (1, 1, 1)); key_loc(proton, 88, (-0.032, 0.0, 0.125))
    key_loc(proton, 134, (0.0, 0.0, 0.140)); key_loc(proton, 179, (0.036, 0.0, 0.125))
    key_scale(proton, 179, (1, 1, 1)); key_scale(proton, 180, (0.001, 0.001, 0.001)); key_scale(proton, FRAME_M, (0.001, 0.001, 0.001))

    key_scale(flash, 0, (0.001, 0.001, 0.001)); key_scale(flash, 178, (0.001, 0.001, 0.001))
    key_scale(flash, 184, (1.3, 1.3, 1.3)); key_scale(flash, 196, (0.001, 0.001, 0.001)); key_scale(flash, FRAME_M, (0.001, 0.001, 0.001))

    # w1 appears at f=88 (exact instant H3O+ loses H+ -> strictly 4 H atoms total in row 1 at EVERY frame!)
    key_scale(w1, 0, (0.001, 0.001, 0.001)); key_scale(w1, 87, (0.001, 0.001, 0.001)); key_scale(w1, 88, (1, 1, 1))
    key_loc(w1, 88, (-0.048, 0.0, 0.125)); key_loc(w1, 180, (-0.056, 0.0, 0.125)); key_loc(w1, FRAME_M, (-0.090, 0.0, 0.132)); key_rot(w1, FRAME_M, (0.3, 0.5, 0.2))

    # w2 appears at f=180 (exact instant OH- accepts H+)
    key_scale(w2, 0, (0.001, 0.001, 0.001)); key_scale(w2, 179, (0.001, 0.001, 0.001)); key_scale(w2, 180, (1, 1, 1))
    key_loc(w2, 180, (0.048, 0.0, 0.125)); key_loc(w2, FRAME_M, (0.090, 0.0, 0.132)); key_rot(w2, FRAME_M, (-0.3, -0.5, 0.2))

    # Row 2 (lower z=0.052): 1 Na+ (CPK Violet) + 1 symmetric NO3- spectators (no bonding!)
    na_m = add_sphere("Mech_Na", atom_radius("Na", scale_m), (-0.085, 0.0, 0.052), mats["Na_plus"], parent=root, segments=14, rings=8)
    no3_m = build_molecule_no3("Mech_NO3", (0.085, 0.0, 0.052), mats, root, scale_m)

    key_loc(na_m, 0, (-0.085, 0.0, 0.052)); key_loc(na_m, 140, (-0.036, 0.0, 0.055)); key_loc(na_m, FRAME_M, (-0.082, 0.0, 0.052))
    key_loc(no3_m, 0, (0.085, 0.0, 0.052)); key_loc(no3_m, 140, (0.042, 0.0, 0.055)); key_loc(no3_m, FRAME_M, (0.082, 0.0, 0.052))
    key_rot(no3_m, 0, (0.15, 0.0, 0.0)); key_rot(no3_m, FRAME_M, (0.15, 0.85, 0.4))

    export_both("ar4_single_mechanism")


if __name__ == "__main__":
    build_ar4_main_scene()
    build_ar4_single_mechanism()
    print("CHEMAR V2: AR 4 TITRATION (ERLENMEYER + SIGMOIDAL BTB + RDKIT BTB) & SINGLE MECHANISM EXPORTED SUCCESSFULLY.")

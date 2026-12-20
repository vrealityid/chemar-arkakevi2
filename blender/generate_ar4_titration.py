"""ChemAR v2.1 — Client-Revised Blender Generator for AR 4 (Titration + Single Mechanism).

Key Revisions Implemented:
1. ZERO 3D Bromothymol Blue indicator molecules inside the flask; BTB indicator is shown purely via smooth sigmoidal
   liquid color transition (Yellow -> Green -> Blue) + volume-conserving rising liquid level in the Erlenmeyer flask.
2. Unified diameter ratios (H_cov = 3.0): H+ = 0.5 (momentary transfer), H = 3.0, O = 6.4, N = 6.9, Na+ = 9.9.
3. ZERO orange H anywhere: all 3 H on [H3O]+ are WHITE (3.0) with 3D square brackets [ ] + '+' badge.
4. Matte silver-grey doff Na+ (with '+' badge); [OH]- with 3D brackets + '-'; [NO3]- with 3D brackets + '-'.
5. Burette Na+ and [OH]- ions move freely (Brownian drift + rotation) inside the draining liquid column (zero NaOH molecules).
6. Neutralization orientation: red O of [OH]- directly contacts a white H of [H3O]+ -> immediately forms 2 neutral H2O.
7. Single-molecule mechanism switched vertically by origin:
   - Left column (HNO3):  Top = [H3O]+,  Bottom = [NO3]-
   - Right column (NaOH): Top = [OH]-,   Bottom = Na+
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
    add_ion_bracket_3d,
    add_monoatomic_badge_3d,
    atom_radius,
    patch_usdz_transparency,
)

ROOT_DIR = os.path.dirname(SCRIPT_DIR)
OUT_DIR = os.path.join(ROOT_DIR, "public", "models")
os.makedirs(OUT_DIR, exist_ok=True)

FPS = SIM_FPS
FRAME_END = 672  # 42.0 seconds @ 16 fps
SCALE_MAIN = 0.0080


# ---------------------------------------------------------------------------
# Exact Reference Geometries (Angstroms, Upright XZ Facing Camera)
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
    """Upright C3v pyramidal H3O+ with H1 pointing straight along +X (ready to meet O of OH- from +X!)."""
    d = 0.976
    cos_113 = math.cos(math.radians(113.0))
    cos_beta = math.sqrt((cos_113 + 0.5) / 1.5)
    sin_beta = math.sqrt(1.0 - cos_beta * cos_beta)
    pts = {"O": (0.0, 0.0, 0.0)}
    for k, phi in enumerate((0.0, 120.0, 240.0), start=1):
        rad = math.radians(phi)
        pts[f"H{k}"] = (d * sin_beta * math.cos(rad), d * cos_beta, d * sin_beta * math.sin(rad))
    return pts


def coords_oh_ang():
    """OH-: red O at origin (facing -X toward H3O+'s H1!), white H at +X."""
    return {"O": (0.0, 0.0, 0.0), "H": (0.964, 0.0, 0.0)}


def coords_no3_ang():
    """Upright D3h planar NO3- in XZ plane for crisp front viewing & square bracket framing."""
    d = 1.240
    pts = {"N": (0.0, 0.0, 0.0)}
    for k, deg in enumerate((90.0, 210.0, 330.0), start=1):
        ang = math.radians(deg)
        pts[f"O{k}"] = (d * math.cos(ang), 0.0, d * math.sin(ang))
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
    return add_cylinder(name, radius, dist, tuple(mid), mat, parent=parent, vertices=10, rotation=tuple(rot))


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
        # Client-revised CPK palette: ALL H WHITE, matte silver doff Na+
        "H_cov": make_material("Atom_H_Covalent", MOLYMOD["H_cov"], roughness=0.24),
        "H_plus": make_material("Ion_H_Plus", MOLYMOD["H_plus"], roughness=0.20, emission=(0.96, 0.98, 1.0), emission_strength=0.45),
        "N": make_material("Atom_N", MOLYMOD["N"], roughness=0.24),
        "O": make_material("Atom_O", MOLYMOD["O"], roughness=0.24),
        "Na_plus": make_material("Ion_Na_Plus", MOLYMOD["Na_plus"], roughness=0.82, metallic=0.06),
        "OH_minus": make_material("Ion_OH_Minus", MOLYMOD["O"], roughness=0.24),
        "bond": make_material("ChemBond", MOLYMOD["Bond"], roughness=0.32),
        "resonance": make_material("ResonanceRing", (0.38, 0.68, 1.0, 0.48), roughness=0.2, emission=(0.30, 0.62, 1.0), emission_strength=0.55),
        "bracket_dark": make_material("IonBracket", MOLYMOD["Bracket"], roughness=0.45),
        "badge_bg": make_material("ChargeBadgeBg", MOLYMOD["BadgeBg"], roughness=0.42),
        "badge_fg": make_material("ChargeBadgeFg", MOLYMOD["BadgeFg"], roughness=0.18, emission=(0.98, 0.99, 1.0), emission_strength=0.50),
        "btb_yellow": make_material("BTB_Yellow", (0.98, 0.82, 0.08, 0.22), roughness=0.08),
        "btb_green": make_material("BTB_Green", (0.10, 0.78, 0.36, 0.22), roughness=0.08),
        "btb_blue": make_material("BTB_Blue", (0.08, 0.44, 0.96, 0.22), roughness=0.08),
    }


# ---------------------------------------------------------------------------
# Molecular & Charged Ion Builders (With 3D Brackets & Charge Badges!)
# ---------------------------------------------------------------------------
def build_molecule_h2o(name, loc, mats, parent, scale):
    """Neutral H2O (bent 104.5 deg, NO brackets/badges)."""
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


def build_molecule_h3o(name, loc, mats, parent, scale, badge_scale: float = 0.85):
    """[H3O]+ ion: red O + 3 WHITE H (3.0) + 3D square brackets [ ] + '+' badge!"""
    root = add_empty(name, loc, parent=parent)
    pts = coords_h3o_ang()
    o_xyz = tuple(c * scale for c in pts["O"])
    add_sphere(f"{name}_O", atom_radius("O", scale), o_xyz, mats["O"], parent=root, segments=12, rings=8)
    b_rad = 0.11 * scale
    for k in range(1, 4):
        h_xyz = tuple(c * scale for c in pts[f"H{k}"])
        add_sphere(f"{name}_H{k}", atom_radius("H", scale), h_xyz, mats["H_cov"], parent=root, segments=10, rings=6)
        add_bond(f"{name}_B{k}", o_xyz, h_xyz, b_rad, mats["bond"], root)
    add_ion_bracket_3d(
        bpy,
        f"{name}_Brk",
        half_w=1.35 * scale,
        half_h=1.28 * scale,
        charge_str="+",
        bracket_mat=mats["bracket_dark"],
        badge_bg_mat=mats["badge_bg"],
        badge_fg_mat=mats["badge_fg"],
        parent=root,
        badge_scale=badge_scale,
    )
    return root


def build_molecule_oh(name, loc, mats, parent, scale, badge_scale: float = 0.85):
    """[OH]- ion: red O at origin (facing -X) + white H (+X) + 3D square brackets [ ] + '-' badge!"""
    root = add_empty(name, loc, parent=parent)
    pts = coords_oh_ang()
    o_xyz = tuple(c * scale for c in pts["O"])
    h_xyz = tuple(c * scale for c in pts["H"])
    add_sphere(f"{name}_O", atom_radius("O", scale), o_xyz, mats["OH_minus"], parent=root, segments=12, rings=8)
    add_sphere(f"{name}_H", atom_radius("H", scale), h_xyz, mats["H_cov"], parent=root, segments=10, rings=6)
    add_bond(f"{name}_B", o_xyz, h_xyz, 0.11 * scale, mats["bond"], root)
    add_ion_bracket_3d(
        bpy,
        f"{name}_Brk",
        half_w=1.08 * scale,
        half_h=0.88 * scale,
        charge_str="-",
        bracket_mat=mats["bracket_dark"],
        badge_bg_mat=mats["badge_bg"],
        badge_fg_mat=mats["badge_fg"],
        parent=root,
        center=(0.42 * scale, 0.0, 0.0),
        badge_scale=badge_scale,
    )
    return root


def build_molecule_no3(name, loc, mats, parent, scale, badge_scale: float = 0.85):
    """[NO3]- symmetric D3h planar ion + 3D square brackets [ ] + '-' badge!"""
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
        major_segments=20,
        minor_segments=8,
        location=(0.0, 0.0, 0.0),
        rotation=(math.pi * 0.5, 0.0, 0.0),
    )
    ring = bpy.context.active_object
    ring.name = f"{name}_Resonance"
    shade_smooth(ring)
    assign_mat(ring, mats["resonance"])
    ring.parent = root
    add_ion_bracket_3d(
        bpy,
        f"{name}_Brk",
        half_w=1.78 * scale,
        half_h=1.68 * scale,
        charge_str="-",
        bracket_mat=mats["bracket_dark"],
        badge_bg_mat=mats["badge_bg"],
        badge_fg_mat=mats["badge_fg"],
        parent=root,
        badge_scale=badge_scale,
    )
    return root


def build_ion_na(name, loc, mats, parent, scale, badge_scale: float = 0.85):
    """Matte silver-grey doff Na+ sphere (9.9 ratio) + '+' badge (NO brackets)."""
    root = add_empty(name, loc, parent=parent)
    r_na = atom_radius("Na", scale)
    add_sphere(f"{name}_Sphere", r_na, (0.0, 0.0, 0.0), mats["Na_plus"], parent=root, segments=14, rings=8)
    add_monoatomic_badge_3d(
        bpy,
        f"{name}_Badge",
        sphere_r=r_na,
        charge_str="+",
        badge_bg_mat=mats["badge_bg"],
        badge_fg_mat=mats["badge_fg"],
        parent=root,
        badge_scale=badge_scale,
    )
    return root


def build_momentary_h_plus(name, loc, mats, parent, scale, badge_scale: float = 0.78):
    """Momentary H+ proton (0.5 white sphere + '+' badge) shown strictly at contact transfer midpoint."""
    root = add_empty(name, loc, parent=parent)
    r_hp = atom_radius("H_plus", scale)
    add_sphere(f"{name}_Sphere", r_hp, (0.0, 0.0, 0.0), mats["H_plus"], parent=root, segments=10, rings=6)
    add_monoatomic_badge_3d(
        bpy,
        f"{name}_Badge",
        sphere_r=max(r_hp * 2.2, 0.25 * scale),
        charge_str="+",
        badge_bg_mat=mats["badge_bg"],
        badge_fg_mat=mats["badge_fg"],
        parent=root,
        badge_scale=badge_scale,
    )
    return root


# ---------------------------------------------------------------------------
# Main AR 4 Titration Scene Builder (NO 3D BTB Molecules, Free-Moving Burette Ions!)
# ---------------------------------------------------------------------------
def build_ar4_main_scene() -> None:
    reset_scene(FRAME_END)
    mats = build_ar4_mats()
    root = add_empty("AR4_Root", (0.0, 0.0, 0.0))

    add_box("TitrationBase", (0.28, 0.24, 0.012), (0.0, 0.0, 0.006), mats["base"], parent=root)
    add_cylinder("StandRod", 0.006, 0.43, (-0.112, -0.02, 0.227), mats["stand_metal"], parent=root)
    add_cylinder("ClampArm", 0.004, 0.110, (-0.058, -0.01, 0.315), mats["stand_metal"], parent=root, rotation=(0.0, math.pi * 0.5, 0.15))

    burette_x = 0.0
    burette_r = 0.028
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=burette_r, depth=0.178, end_fill_type="NOTHING", location=(burette_x, 0.0, 0.316))
    bwall = bpy.context.active_object
    bwall.name = "BuretteGlass"
    shade_smooth(bwall)
    assign_mat(bwall, mats["glass"])
    bwall.parent = root
    bpy.ops.mesh.primitive_torus_add(major_radius=burette_r, minor_radius=0.0018, major_segments=28, minor_segments=8, location=(burette_x, 0.0, 0.405))
    brim = bpy.context.active_object
    brim.name = "BuretteRim"
    shade_smooth(brim)
    assign_mat(brim, mats["glass"])
    brim.parent = root

    add_cylinder("BuretteTip", 0.0045, 0.032, (burette_x, 0.0, 0.210), mats["glass"], parent=root, vertices=16)
    stopcock = add_cylinder("Stopcock", 0.0060, 0.036, (burette_x, 0.0, 0.222), mats["strong_badge"], parent=root, rotation=(math.pi * 0.5, 0.0, 0.0))
    for f_sc, rot_sc in [
        (0, (math.pi * 0.5, 0.0, 0.0)), (150, (math.pi * 0.5, 0.0, 0.0)),
        (156, (0.0, 0.0, 0.0)), (318, (0.0, 0.0, 0.0)),
        (324, (math.pi * 0.5, 0.0, 0.0)), (462, (math.pi * 0.5, 0.0, 0.0)),
        (468, (0.0, 0.0, 0.0)), (522, (0.0, 0.0, 0.0)),
        (528, (math.pi * 0.5, 0.0, 0.0)), (FRAME_END, (math.pi * 0.5, 0.0, 0.0)),
    ]:
        key_rot(stopcock, f_sc, rot_sc)

    z_bot = 0.230
    col_h0 = 0.158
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

    # Conical Erlenmeyer Flask
    flask_base_z = 0.012
    flask_bot_r = 0.104
    flask_neck_r = 0.044
    flask_body_h = 0.132
    flask_neck_h = 0.040
    add_erlenmeyer_shell(bpy, "ErlenmeyerFlask", 0.0, 0.0, flask_base_z, flask_bot_r, flask_neck_r, flask_body_h, flask_neck_h, mats["glass"], parent=root)

    # Sigmoidal BTB Liquid Color Transition (Indicator shown strictly via liquid color, NO 3D BTB molecules!)
    base_liq_h = 0.094
    c_yellow = (0.98, 0.82, 0.08)
    c_green = (0.10, 0.78, 0.36)
    c_blue = (0.08, 0.44, 0.96)

    def _lerp_rgb(c1, c2, u: float):
        return (c1[0] + (c2[0] - c1[0]) * u, c1[1] + (c2[1] - c1[1]) * u, c1[2] + (c2[2] - c1[2]) * u)

    def _liq_z_scale_at(frame: int) -> float:
        drops_in = sum(1 for fd in drop_frames if frame >= fd)
        return 0.90 + 0.022 * drops_in

    grad_steps = [
        (0, 172, "Solution_Yellow_0", "BTB_Yellow", c_yellow),
        (172, 208, "Solution_Yellow_1", "BTB_Yellow", c_yellow),
        (208, 244, "Solution_Yellow_2", "BTB_Yellow", c_yellow),
        (244, 280, "Solution_Yellow_3", "BTB_Yellow", c_yellow),
        (280, 316, "Solution_Yellow_4", "BTB_Yellow", c_yellow),
    ]
    for k in range(1, 9):
        t_lin = k / 9.0
        u = t_lin * t_lin * (3.0 - 2.0 * t_lin)
        f0 = 316 + int((k - 1) * 44 / 8)
        f1 = 316 + int(k * 44 / 8)
        grad_steps.append((f0, f1, f"Solution_Grad_{k:02d}", f"BTB_Grad_{k:02d}", _lerp_rgb(c_yellow, c_green, u)))
    grad_steps.append((360, 484, "Solution_Green", "BTB_Green", c_green))
    for k in range(1, 7):
        t_lin = k / 7.0
        u = t_lin * t_lin * (3.0 - 2.0 * t_lin)
        f0 = 484 + int((k - 1) * 44 / 6)
        f1 = 484 + int(k * 44 / 6)
        grad_steps.append((f0, f1, f"Solution_Grad_{10 + k:02d}", f"BTB_Grad_{10 + k:02d}", _lerp_rgb(c_green, c_blue, u)))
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

    # Falling NaOH droplets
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

    def key_brownian_flask(obj, base_xyz, f_start, f_end, step, rng: random.Random, amp=0.006):
        bx, by, bz = base_xyz
        for f in range(f_start, f_end + 1, step):
            nz = max(0.025, min(0.092, bz + rng.uniform(-amp * 0.65, amp * 0.65)))
            max_r = max(0.032, (flask_bot_r + (flask_neck_r - flask_bot_r) * ((nz - flask_base_z) / flask_body_h)) - 0.024)
            nx = max(-max_r, min(max_r, bx + rng.uniform(-amp, amp)))
            ny = max(-max_r, min(max_r, by + rng.uniform(-amp, amp)))
            key_loc(obj, f, (nx, ny, nz))
            key_rot(obj, f, (rng.uniform(-0.22, 0.22), rng.uniform(-0.22, 0.22), rng.uniform(-0.22, 0.22)))

    # 1) 5 [NO3]- spectator ions moving freely inside flask
    no3_bases = [
        (-0.056, -0.034, 0.032),
        ( 0.056, -0.034, 0.042),
        (-0.046,  0.036, 0.068),
        ( 0.046,  0.034, 0.074),
        ( 0.000, -0.052, 0.052),
    ]
    for i, b_xyz in enumerate(no3_bases):
        no3 = build_molecule_no3(f"TitrSpect_NO3_{i}", b_xyz, mats, root, SCALE_MAIN, badge_scale=0.75)
        key_brownian_flask(no3, b_xyz, 0, FRAME_END, 24, random.Random(600 + i), amp=0.007)

    # 2) 5 [H3O]+ neutralized one-by-one when O of [OH]- touches H of [H3O]+ -> immediately 2 neutral H2O!
    h3o_bases = [
        (-0.032,  0.020, 0.034),
        ( 0.032,  0.020, 0.042),
        (-0.028, -0.030, 0.060),
        ( 0.028, -0.028, 0.066),
        ( 0.000,  0.034, 0.076),
    ]
    react_frames = [196, 232, 268, 304, 340]
    h2o_spread_targets = [
        (-0.050,  0.008, 0.030), (-0.016,  0.042, 0.038),
        ( 0.048,  0.006, 0.034), ( 0.016,  0.042, 0.048),
        (-0.044, -0.014, 0.058), (-0.014, -0.044, 0.070),
        ( 0.044, -0.014, 0.062), ( 0.016, -0.042, 0.074),
        (-0.024,  0.040, 0.078), ( 0.024,  0.038, 0.082),
    ]

    # Exact contact offset: H1 of [H3O]+ is at +X ~ 0.94*SCALE_MAIN; O of [OH]- is at origin (0,0,0) -> contact at dx = 1.65*SCALE_MAIN!
    contact_dx = 1.65 * SCALE_MAIN
    for i, h_base in enumerate(h3o_bases):
        rng_h = random.Random(700 + i)
        f_react = react_frames[i]
        f_contact = f_react - 5
        h3o_meet = (h_base[0] * 0.72, h_base[1] * 0.72, h_base[2] + 0.004)
        oh_meet = (h3o_meet[0] + contact_dx, h3o_meet[1], h3o_meet[2])
        mid_pt = (h3o_meet[0] + contact_dx * 0.5, h3o_meet[1], h3o_meet[2])

        h3o = build_molecule_h3o(f"Titr_H_{i}", h_base, mats, root, SCALE_MAIN, badge_scale=0.75)
        key_brownian_flask(h3o, h_base, 0, max(0, f_react - 24), 24, rng_h, amp=0.006)
        key_loc(h3o, f_contact, h3o_meet)
        key_rot(h3o, f_contact, (0.0, 0.0, 0.0))
        key_loc(h3o, f_react - 2, h3o_meet)
        key_scale(h3o, 0, (1.0, 1.0, 1.0))
        key_scale(h3o, f_react - 3, (1.0, 1.0, 1.0))
        key_scale(h3o, f_react - 2, (0.001, 0.001, 0.001))
        key_scale(h3o, FRAME_END, (0.001, 0.001, 0.001))

        # Momentary 0.5 white H+ right at O(OH-)...H(H3O+) contact for 2 frames (zero orange, zero yellow flash!)
        proton = build_momentary_h_plus(f"Titr_Proton_{i}", mid_pt, mats, root, SCALE_MAIN, badge_scale=0.68)
        key_scale(proton, 0, (0.001, 0.001, 0.001))
        key_scale(proton, f_react - 3, (0.001, 0.001, 0.001))
        key_scale(proton, f_react - 2, (1.0, 1.0, 1.0))
        key_scale(proton, f_react - 1, (1.0, 1.0, 1.0))
        key_scale(proton, f_react, (0.001, 0.001, 0.001))
        key_scale(proton, FRAME_END, (0.001, 0.001, 0.001))

        # Immediately becomes 2 neutral H2O molecules moving freely!
        w0 = build_molecule_h2o(f"Titr_H2O_{i * 2}", h3o_meet, mats, root, SCALE_MAIN)
        key_scale(w0, 0, (0.001, 0.001, 0.001))
        key_scale(w0, f_react - 1, (0.001, 0.001, 0.001))
        key_scale(w0, f_react, (1.0, 1.0, 1.0))
        key_loc(w0, f_react, h3o_meet)
        key_loc(w0, f_react + 24, h2o_spread_targets[i * 2])
        key_brownian_flask(w0, h2o_spread_targets[i * 2], f_react + 32, FRAME_END, 26, random.Random(800 + i * 2), amp=0.006)

        w1 = build_molecule_h2o(f"Titr_H2O_{i * 2 + 1}", oh_meet, mats, root, SCALE_MAIN)
        key_scale(w1, 0, (0.001, 0.001, 0.001))
        key_scale(w1, f_react - 1, (0.001, 0.001, 0.001))
        key_scale(w1, f_react, (1.0, 1.0, 1.0))
        key_loc(w1, f_react, oh_meet)
        key_loc(w1, f_react + 24, h2o_spread_targets[i * 2 + 1])
        key_brownian_flask(w1, h2o_spread_targets[i * 2 + 1], f_react + 32, FRAME_END, 26, random.Random(801 + i * 2), amp=0.006)

    # 3) 8 Na+ (silver doff + '+') & 8 [OH]- (bracket + '-') MOVING FREELY inside burette & draining smoothly!
    na_targets = [
        (-0.058,  0.004, 0.042), ( 0.058,  0.006, 0.048),
        (-0.048, -0.024, 0.072), ( 0.048, -0.022, 0.076),
        (-0.012, -0.048, 0.032),
        (-0.028,  0.048, 0.038), ( 0.028, -0.048, 0.044),
    ]
    burette_z_levels = [0.242 + r * 0.019 for r in range(8)]

    def burette_rank_z(ion_idx: int, frame: int) -> float:
        # Smoothly drain rank downward across earlier drops
        rank = float(ion_idx)
        for d in range(min(ion_idx, len(drop_frames))):
            fd = drop_frames[d]
            if frame >= fd:
                rank -= 1.0
            elif frame > fd - 16:
                rank -= (frame - (fd - 16)) / 16.0
        r_lo = max(0, min(7, int(math.floor(rank))))
        r_hi = max(0, min(7, int(math.ceil(rank))))
        frac = rank - r_lo
        return burette_z_levels[r_lo] * (1.0 - frac) + burette_z_levels[r_hi] * frac

    for i in range(8):
        rng_b = random.Random(300 + i)
        z0 = burette_z_levels[i]
        na = build_ion_na(f"Titr_Na_{i}", (-0.008, 0.0, z0), mats, root, SCALE_MAIN, badge_scale=0.72)
        oh = build_molecule_oh(f"Titr_OH_{i}", (0.007, 0.0, z0 + 0.003), mats, root, SCALE_MAIN, badge_scale=0.72)

        # Free Brownian motion inside burette until ion exits through stopcock (or FRAME_END for #7)
        f_exit_start = (drop_frames[i] - 16) if i < 7 else FRAME_END
        for f in range(0, f_exit_start + 1, 16):
            zc = burette_rank_z(i, f)
            ang = f * 0.08 + i * 1.4
            na_x = max(-0.013, min(0.013, -0.006 * math.cos(ang) + rng_b.uniform(-0.004, 0.004)))
            na_y = max(-0.013, min(0.013, 0.006 * math.sin(ang * 1.1) + rng_b.uniform(-0.004, 0.004)))
            oh_x = max(-0.012, min(0.012, 0.006 * math.cos(ang + 2.5) + rng_b.uniform(-0.004, 0.004)))
            oh_y = max(-0.012, min(0.012, -0.006 * math.sin(ang * 0.9) + rng_b.uniform(-0.004, 0.004)))
            key_loc(na, f, (na_x, na_y, zc + rng_b.uniform(-0.003, 0.003)))
            key_loc(oh, f, (oh_x, oh_y, zc + rng_b.uniform(-0.003, 0.003)))
            key_rot(oh, f, (rng_b.uniform(-0.28, 0.28), rng_b.uniform(-0.28, 0.28), rng_b.uniform(-0.28, 0.28)))

        if i < 7:
            f_in = drop_frames[i]
            key_loc(na, f_in - 8, (0.0, 0.0, 0.205))
            key_loc(oh, f_in - 8, (0.0, 0.0, 0.200))
            key_loc(na, f_in, (0.0, 0.0, 0.104))
            key_loc(oh, f_in, (0.0, 0.0, 0.104))

            na_xyz = na_targets[i]
            key_loc(na, f_in + 22, na_xyz)
            key_brownian_flask(na, na_xyz, f_in + 30, FRAME_END, 26, random.Random(900 + i), amp=0.006)

            if i < 5:
                h_base = h3o_bases[i]
                h3o_meet = (h_base[0] * 0.72, h_base[1] * 0.72, h_base[2] + 0.004)
                oh_meet = (h3o_meet[0] + contact_dx, h3o_meet[1], h3o_meet[2])
                f_react = react_frames[i]
                # Orient [OH]- upright (rot=0) so red O faces -X directly onto H1 of [H3O]+!
                key_loc(oh, f_react - 5, oh_meet)
                key_rot(oh, f_react - 5, (0.0, 0.0, 0.0))
                key_loc(oh, f_react - 2, oh_meet)
                key_scale(oh, 0, (1.0, 1.0, 1.0))
                key_scale(oh, f_react - 3, (1.0, 1.0, 1.0))
                key_scale(oh, f_react - 2, (0.001, 0.001, 0.001))
                key_scale(oh, FRAME_END, (0.001, 0.001, 0.001))
            else:
                oh_free_xyz = (-0.032, -0.040, 0.044) if i == 5 else (0.032, 0.036, 0.062)
                key_loc(oh, f_in + 24, oh_free_xyz)
                key_brownian_flask(oh, oh_free_xyz, f_in + 32, FRAME_END, 26, random.Random(950 + i), amp=0.006)

    export_both("ar4_titration_btb")


# ---------------------------------------------------------------------------
# Single-Molecule Titration Mechanism (336 frames = 21.0 s @ 16 fps)
#   Switched vertical pairs by origin substance:
#     Left column  (HNO3): Top = [H3O]+, Bottom = [NO3]-
#     Right column (NaOH): Top = [OH]-,  Bottom = Na+
# ---------------------------------------------------------------------------
def build_ar4_single_mechanism() -> None:
    FRAME_M = 336  # 21.0 s @ SIM_FPS (16 fps)
    reset_scene(FRAME_M)
    mats = build_ar4_mats()
    root = add_empty("AR4_Single_Root", (0.0, 0.0, 0.0))

    scale_m = 0.022
    stage_disc = make_material("StageDisc", (0.55, 0.80, 0.96, 0.16), roughness=0.2)
    add_cylinder("AqueousStage", 0.21, 0.006, (0.0, 0.0, 0.003), stage_disc, parent=root, vertices=48)

    # Row 1 (upper z=0.134): [H3O]+ (left, HNO3) + [OH]- (right, NaOH) -> O of [OH]- touches H of [H3O]+ -> 2 H2O!
    z_top = 0.134
    contact_dx = 1.72 * scale_m
    x_h3o_contact = -contact_dx * 0.5
    x_oh_contact = contact_dx * 0.5

    h3o = build_molecule_h3o("Mech_H3O", (-0.092, 0.0, z_top), mats, root, scale_m, badge_scale=0.88)
    oh = build_molecule_oh("Mech_OH", (0.092, 0.0, z_top), mats, root, scale_m, badge_scale=0.88)
    forming_bond = add_bond(
        "Mech_FormBond",
        (x_h3o_contact + 0.92 * scale_m, 0.0, z_top),
        (x_oh_contact, 0.0, z_top),
        0.10 * scale_m,
        mats["bond"],
        parent=root,
    )
    proton = build_momentary_h_plus("Mech_Proton", (0.0, 0.0, z_top), mats, root, scale_m, badge_scale=0.82)
    w1 = build_molecule_h2o("Mech_H2O_1", (x_h3o_contact, 0.0, z_top), mats, root, scale_m)
    w2 = build_molecule_h2o("Mech_H2O_2", (x_oh_contact, 0.0, z_top), mats, root, scale_m)

    # 0..92: approach | 92..128: contact ("menempel", O of OH- touches H of H3O+) | 128..152: momentary 0.5 H+ | 153..336: 2 H2O separate
    key_loc(h3o, 0, (-0.092, 0.0, z_top)); key_loc(h3o, 92, (x_h3o_contact, 0.0, z_top)); key_loc(h3o, 128, (x_h3o_contact, 0.0, z_top))
    key_scale(h3o, 0, (1, 1, 1)); key_scale(h3o, 127, (1, 1, 1)); key_scale(h3o, 128, (0.001, 0.001, 0.001)); key_scale(h3o, FRAME_M, (0.001, 0.001, 0.001))

    key_loc(oh, 0, (0.092, 0.0, z_top)); key_loc(oh, 92, (x_oh_contact, 0.0, z_top)); key_loc(oh, 152, (x_oh_contact, 0.0, z_top))
    key_scale(oh, 0, (1, 1, 1)); key_scale(oh, 151, (1, 1, 1)); key_scale(oh, 152, (0.001, 0.001, 0.001)); key_scale(oh, FRAME_M, (0.001, 0.001, 0.001))

    key_scale(forming_bond, 0, (0.001, 0.001, 0.001)); key_scale(forming_bond, 91, (0.001, 0.001, 0.001))
    key_scale(forming_bond, 108, (1, 1, 1)); key_scale(forming_bond, 151, (1, 1, 1))
    key_scale(forming_bond, 152, (0.001, 0.001, 0.001)); key_scale(forming_bond, FRAME_M, (0.001, 0.001, 0.001))

    key_scale(proton, 0, (0.001, 0.001, 0.001)); key_scale(proton, 127, (0.001, 0.001, 0.001))
    key_scale(proton, 128, (1, 1, 1)); key_scale(proton, 151, (1, 1, 1))
    key_scale(proton, 152, (0.001, 0.001, 0.001)); key_scale(proton, FRAME_M, (0.001, 0.001, 0.001))

    # Immediately forms 2 neutral H2O molecules with gentle free drift
    key_scale(w1, 0, (0.001, 0.001, 0.001)); key_scale(w1, 127, (0.001, 0.001, 0.001)); key_scale(w1, 128, (1, 1, 1))
    key_loc(w1, 128, (x_h3o_contact, 0.0, z_top)); key_loc(w1, 160, (x_h3o_contact - 0.012, 0.0, z_top)); key_loc(w1, FRAME_M, (-0.088, 0.008, z_top + 0.008))
    key_rot(w1, 152, (0.0, 0.0, 0.0)); key_rot(w1, FRAME_M, (0.25, 0.42, 0.18))

    key_scale(w2, 0, (0.001, 0.001, 0.001)); key_scale(w2, 151, (0.001, 0.001, 0.001)); key_scale(w2, 152, (1, 1, 1))
    key_loc(w2, 152, (x_oh_contact, 0.0, z_top)); key_loc(w2, FRAME_M, (0.088, -0.008, z_top + 0.008))
    key_rot(w2, 152, (0.0, 0.0, 0.0)); key_rot(w2, FRAME_M, (-0.25, -0.42, 0.18))

    # Row 2 (lower z=0.054) SWITCHED to match vertical origin pairs:
    #   Left  = [NO3]- (paired vertically below [H3O]+ from HNO3!)
    #   Right = Na+    (paired vertically below [OH]-  from NaOH!)
    z_bot_row = 0.054
    no3_m = build_molecule_no3("Mech_NO3", (-0.088, 0.0, z_bot_row), mats, root, scale_m * 0.92, badge_scale=0.88)
    na_m = build_ion_na("Mech_Na", (0.088, 0.0, z_bot_row), mats, root, scale_m, badge_scale=0.88)

    # Free-moving spectator drift (never bond)
    for f in range(0, FRAME_M + 1, 28):
        u = f / FRAME_M
        key_loc(no3_m, f, (-0.088 + 0.040 * math.sin(u * math.pi), 0.010 * math.sin(u * math.pi * 2.0), z_bot_row + 0.006 * math.cos(u * math.pi * 2.0)))
        key_rot(no3_m, f, (0.10 * math.sin(u * math.pi * 2.0), 0.25 * math.sin(u * math.pi), 0.15 * math.cos(u * math.pi)))
        key_loc(na_m, f, (0.088 - 0.040 * math.sin(u * math.pi), -0.010 * math.sin(u * math.pi * 2.0), z_bot_row - 0.005 * math.cos(u * math.pi * 2.0)))

    export_both("ar4_single_mechanism")


if __name__ == "__main__":
    build_ar4_main_scene()
    build_ar4_single_mechanism()
    print("CHEMAR V2.1: AR 4 TITRATION (NO 3D BTB, FREE BURETTE IONS) & SWITCHED SINGLE MECHANISM EXPORTED.")

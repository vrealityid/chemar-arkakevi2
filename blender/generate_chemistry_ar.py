"""ChemAR v2.2 — Continuous-Rig Blender Generator for AR 1, AR 2, and AR 3.

Eliminates all jarring 1-frame mesh swaps, 2-frame blinks, and rigid rail motion:
- Every proton-transfer pair uses PERMANENT atom spheres + dynamic elastic unit bonds
  (O_donor—H stretches & thins smoothly while H—O_acceptor forms & thickens).
- Bonded water hydrogens (H1, H2) smoothly flex from H2O (104.5 deg) into [H3O]+ (113 deg)
  on the exact same plane without disappearing or teleporting.
- Acid oxygens smoothly relax from HNO3/CH3COOH into symmetric [NO3]- / [CH3COO]- while
  3D square brackets & badges emerge smoothly (~0.6s ease) after bond cleavage.
- Transferring H smoothly dips 3.0 -> 0.5 -> 3.0 at the bridge midpoint while staying white
  (zero orange H anywhere), with a smooth '+' badge only during release midpoint.
- AR 3 hydrating H2O molecules are already present in solution and swim inward around matte
  silver-grey doff Ca2+ with red O facing Ca2+.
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
    add_ion_bracket_3d,
    add_monoatomic_badge_3d,
    add_open_beaker_shell,
    add_round_test_tube,
    atom_radius,
    create_unit_bond,
    key_dynamic_bond,
    patch_usdz_transparency,
    smoothstep,
)

ROOT_DIR = os.path.dirname(SCRIPT_DIR)
OUT_DIR = os.path.join(ROOT_DIR, "public", "models")
os.makedirs(OUT_DIR, exist_ok=True)

FPS = SIM_FPS


# ---------------------------------------------------------------------------
# Exact Reference Geometries (Angstroms) — Water & Hydronium Aligned!
# ---------------------------------------------------------------------------
def coords_h2o_ang():
    """H2O: O-H = 0.958 A, H-O-H = 104.5 deg (O at origin, lone pairs toward -X, H1/H2 toward +X)."""
    d = 0.958
    half = math.radians(104.5 * 0.5)
    return {
        "O": Vector((0.0, 0.0, 0.0)),
        "H1": Vector((d * math.cos(half), 0.0, d * math.sin(half))),
        "H2": Vector((d * math.cos(half), 0.0, -d * math.sin(half))),
    }


def coords_h3o_ang():
    """H3O+: O-H = 0.976 A, H-O-H = 113.0 deg (C3v).
    H1 & H2 match the +X/+Z and +X/-Z quadrants of H2O so H1/H2 flex smoothly 104.5 -> 113 deg!
    H3 is the incoming proton arriving from -X (phi = 180 deg).
    """
    d = 0.976
    cos_113 = math.cos(math.radians(113.0))
    cos_beta = math.sqrt((cos_113 + 0.5) / 1.5)
    sin_beta = math.sqrt(1.0 - cos_beta * cos_beta)
    pts = [
        Vector((d * sin_beta * math.cos(math.radians(phi)), d * cos_beta, d * sin_beta * math.sin(math.radians(phi))))
        for phi in (60.0, 300.0, 180.0)
    ]
    return {"O": Vector((0.0, 0.0, 0.0)), "H1": pts[0], "H2": pts[1], "H3": pts[2], "H": pts}


def coords_hno3_ang():
    o_oh = Vector((1.406, 0.0, 0.0))
    a_t = math.radians(115.0)
    o_t1 = Vector((1.211 * math.cos(a_t), 0.0, 1.211 * math.sin(a_t)))
    o_t2 = Vector((1.211 * math.cos(-a_t), 0.0, 1.211 * math.sin(-a_t)))
    a_h = math.radians(180.0 - 102.2)
    h_acid = o_oh + Vector((0.964 * math.cos(a_h), 0.0, 0.964 * math.sin(a_h)))
    return {"N": Vector((0.0, 0.0, 0.0)), "O_oh": o_oh, "O_t1": o_t1, "O_t2": o_t2, "H": h_acid}


def coords_no3_ang():
    d = 1.240
    return {
        "N": Vector((0.0, 0.0, 0.0)),
        "O_oh": Vector((d, 0.0, 0.0)),
        "O_t1": Vector((d * math.cos(math.radians(120.0)), 0.0, d * math.sin(math.radians(120.0)))),
        "O_t2": Vector((d * math.cos(math.radians(-120.0)), 0.0, d * math.sin(math.radians(-120.0)))),
        "O": [Vector((d * math.cos(math.radians(a)), 0.0, d * math.sin(math.radians(a)))) for a in (0.0, 120.0, 240.0)],
    }


def coords_ch3cooh_ang():
    c_me = Vector((-1.493, 0.0, 0.0))
    c_cb = Vector((0.0, 0.0, 0.0))
    a_dbl = math.radians(180.0 - 126.56)
    o_dbl = Vector((1.219 * math.cos(a_dbl), 0.0, 1.219 * math.sin(a_dbl)))
    a_hyd = math.radians(-(180.0 - 112.42))
    o_hyd = Vector((1.346 * math.cos(a_hyd), 0.0, 1.346 * math.sin(a_hyd)))
    a_oh = math.radians(112.42 - 104.1)
    h_acid = o_hyd + Vector((0.980 * math.cos(a_oh), 0.0, 0.980 * math.sin(a_oh)))
    d_ch = 1.093
    ux = -1.0 / 3.0
    r_yz = math.sqrt(8.0) / 3.0
    h_me = [
        c_me + Vector((d_ch * ux, d_ch * r_yz * math.sin(math.radians(phi)), d_ch * r_yz * math.cos(math.radians(phi))))
        for phi in (0.0, 120.0, 240.0)
    ]
    return {"C_me": c_me, "C_cb": c_cb, "O_dbl": o_dbl, "O_hyd": o_hyd, "H_acid": h_acid, "H_me": h_me}


def coords_ch3coo_ang():
    c_me = Vector((-1.500, 0.0, 0.0))
    c_cb = Vector((0.0, 0.0, 0.0))
    half = math.radians(124.0 * 0.5)
    o1 = Vector((1.260 * math.cos(half), 0.0, 1.260 * math.sin(half)))
    o2 = Vector((1.260 * math.cos(half), 0.0, -1.260 * math.sin(half)))
    d_ch = 1.093
    ux = -1.0 / 3.0
    r_yz = math.sqrt(8.0) / 3.0
    h_me = [
        c_me + Vector((d_ch * ux, d_ch * r_yz * math.sin(math.radians(phi)), d_ch * r_yz * math.cos(math.radians(phi))))
        for phi in (0.0, 120.0, 240.0)
    ]
    return {"C_me": c_me, "C_cb": c_cb, "O1": o1, "O2": o2, "H_me": h_me}


def coords_co3_ang():
    d = 1.284
    return {
        "C": Vector((0.0, 0.0, 0.0)),
        "O": [Vector((d * math.cos(math.radians(a)), 0.0, d * math.sin(math.radians(a)))) for a in (90.0, 210.0, 330.0)],
    }


def coords_co2_ang():
    return {"C": Vector((0.0, 0.0, 0.0)), "O1": Vector((-1.163, 0.0, 0.0)), "O2": Vector((1.163, 0.0, 0.0))}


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


def make_material(name: str, rgba, roughness=0.35, metallic=0.0, emission=None, emission_strength=0.0):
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


def add_empty(name: str, location=(0.0, 0.0, 0.0), parent=None):
    empty = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(empty)
    empty.location = location
    if parent is not None:
        empty.parent = parent
    return empty


def add_sphere(name: str, radius: float, location, mat, parent=None, segments=14, rings=8):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=radius, location=location)
    obj = bpy.context.active_object
    obj.name = name
    shade_smooth(obj)
    assign_mat(obj, mat)
    if parent is not None:
        obj.parent = parent
    return obj


def add_cylinder(name: str, radius: float, depth: float, location, mat, parent=None, vertices=20, rotation=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=location, rotation=rotation)
    obj = bpy.context.active_object
    obj.name = name
    shade_smooth(obj)
    assign_mat(obj, mat)
    if parent is not None:
        obj.parent = parent
    return obj


def add_box(name: str, size_xyz, location, mat, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size_xyz
    bpy.ops.object.transform_apply(scale=True)
    assign_mat(obj, mat)
    if parent is not None:
        obj.parent = parent
    return obj


def add_bond(name, p1, p2, radius: float, mat, parent):
    v1, v2 = Vector(p1), Vector(p2)
    diff = v2 - v1
    dist = diff.length
    if dist < 1e-6:
        return None
    mid = (v1 + v2) * 0.5
    rot = diff.to_track_quat("Z", "Y").to_euler()
    return add_cylinder(name, radius, dist, tuple(mid), mat, parent=parent, vertices=10, rotation=tuple(rot))


def add_double_bond(name, p1, p2, radius: float, offset: float, mat, parent, normal_hint=None):
    v1, v2 = Vector(p1), Vector(p2)
    diff = v2 - v1
    if diff.length < 1e-6:
        return
    if normal_hint is not None:
        perp = diff.cross(Vector(normal_hint))
        if perp.length < 1e-5:
            perp = diff.orthogonal()
    else:
        perp = diff.orthogonal()
    perp = perp.normalized() * offset
    add_bond(f"{name}_A", tuple(v1 + perp), tuple(v2 + perp), radius, mat, parent)
    add_bond(f"{name}_B", tuple(v1 - perp), tuple(v2 - perp), radius, mat, parent)


def add_resonance_ring(name: str, major_r: float, minor_r: float, mat, parent, location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major_r,
        minor_radius=minor_r,
        major_segments=20,
        minor_segments=8,
        location=location,
        rotation=rotation,
    )
    ring = bpy.context.active_object
    ring.name = name
    shade_smooth(ring)
    assign_mat(ring, mat)
    ring.parent = parent
    return ring


def key_loc(obj, frame: int, loc):
    obj.location = loc
    obj.keyframe_insert(data_path="location", frame=frame)


def key_scale(obj, frame: int, scale):
    obj.scale = scale
    obj.keyframe_insert(data_path="scale", frame=frame)


def key_rot(obj, frame: int, rot):
    obj.rotation_euler = rot
    obj.keyframe_insert(data_path="rotation_euler", frame=frame)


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
        for anim in anims:
            offset = len(samplers)
            samplers.extend(anim.get("samplers", []))
            for ch in anim.get("channels", []):
                c = dict(ch)
                c["sampler"] = ch["sampler"] + offset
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


def build_common_mats():
    return {
        "base": make_material("LabBase", (0.14, 0.17, 0.21, 1.0), roughness=0.55, metallic=0.1),
        "stand_metal": make_material("StandMetal", (0.55, 0.60, 0.65, 1.0), roughness=0.25, metallic=0.85),
        "wire": make_material("WireCopper", (0.18, 0.20, 0.23, 1.0), roughness=0.5),
        "electrode": make_material("ElectrodeCarbon", (0.12, 0.12, 0.14, 1.0), roughness=0.45, metallic=0.3),
        "glass": make_material("LabGlass", (0.85, 0.94, 1.0, 0.11), roughness=0.08, metallic=0.0),
        "water": make_material("WaterSolution", (0.62, 0.86, 0.99, 0.06), roughness=0.06),
        "bulb_off": make_material("BulbOff", (0.75, 0.78, 0.80, 0.16), roughness=0.14),
        "bulb_bright": make_material("BulbBright", (1.0, 0.88, 0.24, 1.0), roughness=0.1, emission=(1.0, 0.85, 0.18), emission_strength=8.5),
        "bulb_dim": make_material("BulbDim", (1.0, 0.56, 0.14, 0.92), roughness=0.22, emission=(1.0, 0.52, 0.12), emission_strength=1.4),
        "battery_body": make_material("BatteryBody", (0.12, 0.36, 0.42, 1.0), roughness=0.32, metallic=0.25),
        "battery_pos": make_material("BatteryCapPos", (0.90, 0.24, 0.18, 1.0), roughness=0.25, metallic=0.35),
        "battery_neg": make_material("BatteryCapNeg", (0.20, 0.46, 0.88, 1.0), roughness=0.25, metallic=0.45),
        "switch_base": make_material("SwitchBase", (0.22, 0.26, 0.32, 1.0), roughness=0.45, metallic=0.20),
        "switch_on": make_material("SwitchOn", (0.12, 0.68, 0.46, 1.0), roughness=0.30, metallic=0.15),
        "switch_off": make_material("SwitchOff", (0.86, 0.26, 0.24, 1.0), roughness=0.30, metallic=0.15),
        "H": make_material("Atom_H", MOLYMOD["H_cov"], roughness=0.25),
        "H_plus": make_material("Ion_H_Plus", MOLYMOD["H_plus"], roughness=0.20, emission=(0.96, 0.98, 1.0), emission_strength=0.35),
        "N": make_material("Atom_N", MOLYMOD["N"], roughness=0.24),
        "O": make_material("Atom_O", MOLYMOD["O"], roughness=0.24),
        "C": make_material("Atom_C", MOLYMOD["C"], roughness=0.30),
        "Ca2_plus": make_material("Ion_Ca2_Plus", MOLYMOD["Ca2_plus"], roughness=0.82, metallic=0.06),
        "bond": make_material("ChemBond", MOLYMOD["Bond"], roughness=0.32),
        "bond_double": make_material("ChemBondDouble", MOLYMOD["Bond_Double"], roughness=0.24, metallic=0.25),
        "resonance": make_material("ResonanceRing", (0.38, 0.68, 1.0, 0.48), roughness=0.2, emission=(0.30, 0.62, 1.0), emission_strength=0.55),
        "bracket_dark": make_material("IonBracket", MOLYMOD["Bracket"], roughness=0.45),
        "badge_bg": make_material("ChargeBadgeBg", MOLYMOD["BadgeBg"], roughness=0.42),
        "badge_fg": make_material("ChargeBadgeFg", MOLYMOD["BadgeFg"], roughness=0.18, emission=(0.98, 0.99, 1.0), emission_strength=0.50),
        "solvent_o": make_material("SolventO", (0.88, 0.20, 0.20, 0.34), roughness=0.22),
        "solvent_h": make_material("SolventH", (0.95, 0.96, 0.98, 0.34), roughness=0.22),
        "solvent_bond": make_material("SolventBond", (0.84, 0.86, 0.89, 0.30), roughness=0.25),
        "caco3": make_material("Solid_CaCO3", (0.93, 0.92, 0.88, 1.0), roughness=0.75),
        "co2_bubble": make_material("CO2_Bubble", (0.88, 0.97, 1.0, 0.38), roughness=0.08),
        "strong_badge": make_material("StrongAccent", (0.90, 0.28, 0.22, 1.0), roughness=0.35),
        "weak_badge": make_material("WeakAccent", (0.15, 0.68, 0.52, 1.0), roughness=0.35),
    }


# ---------------------------------------------------------------------------
# Static & Continuous Molecular Builders
# ---------------------------------------------------------------------------
def build_h2o_bent(prefix: str, loc, mats: dict, parent, ang_scale: float, solvent: bool = False):
    g = add_empty(prefix, loc, parent=parent)
    pts = coords_h2o_ang()
    m_o = mats["solvent_o"] if solvent else mats["O"]
    m_h = mats["solvent_h"] if solvent else mats["H"]
    m_b = mats["solvent_bond"] if solvent else mats["bond"]
    r_o = atom_radius("O", ang_scale)
    r_h = atom_radius("H", ang_scale)
    r_b = 0.11 * ang_scale
    h1 = tuple(pts["H1"] * ang_scale)
    h2 = tuple(pts["H2"] * ang_scale)
    add_sphere(f"{prefix}_O", r_o, (0.0, 0.0, 0.0), m_o, parent=g, segments=12, rings=8)
    add_sphere(f"{prefix}_H1", r_h, h1, m_h, parent=g, segments=10, rings=6)
    add_sphere(f"{prefix}_H2", r_h, h2, m_h, parent=g, segments=10, rings=6)
    add_bond(f"{prefix}_B1", (0.0, 0.0, 0.0), h1, r_b, m_b, parent=g)
    add_bond(f"{prefix}_B2", (0.0, 0.0, 0.0), h2, r_b, m_b, parent=g)
    return g


def build_co2_linear(prefix: str, loc, mats: dict, parent, ang_scale: float):
    g = add_empty(prefix, loc, parent=parent)
    pts = coords_co2_ang()
    o1 = tuple(pts["O1"] * ang_scale)
    o2 = tuple(pts["O2"] * ang_scale)
    add_sphere(f"{prefix}_C", atom_radius("C", ang_scale), (0.0, 0.0, 0.0), mats["C"], parent=g, segments=12, rings=8)
    add_sphere(f"{prefix}_O1", atom_radius("O", ang_scale), o1, mats["O"], parent=g, segments=12, rings=8)
    add_sphere(f"{prefix}_O2", atom_radius("O", ang_scale), o2, mats["O"], parent=g, segments=12, rings=8)
    add_double_bond(f"{prefix}_DB1", (0.0, 0.0, 0.0), o1, 0.075 * ang_scale, 0.095 * ang_scale, mats["bond_double"], g, normal_hint=(0, 1, 0))
    add_double_bond(f"{prefix}_DB2", (0.0, 0.0, 0.0), o2, 0.075 * ang_scale, 0.095 * ang_scale, mats["bond_double"], g, normal_hint=(0, 1, 0))
    return g


def build_no3_resonance(prefix: str, loc, mats: dict, parent, ang_scale: float, plane: str = "XZ", with_bracket: bool = True, badge_scale: float = 1.0):
    g = add_empty(prefix, loc, parent=parent)
    pts = coords_no3_ang()
    add_sphere(f"{prefix}_N", atom_radius("N", ang_scale), (0.0, 0.0, 0.0), mats["N"], parent=g, segments=12, rings=8)
    r_o = atom_radius("O", ang_scale)
    r_b = 0.11 * ang_scale
    for j, oc in enumerate(pts["O"]):
        pos = Vector((oc.x, oc.z, 0.0)) * ang_scale if plane == "XY" else oc * ang_scale
        add_sphere(f"{prefix}_O_{j}", r_o, tuple(pos), mats["O"], parent=g, segments=12, rings=8)
        add_bond(f"{prefix}_B_{j}", (0.0, 0.0, 0.0), tuple(pos), r_b, mats["bond"], parent=g)
    rot_ring = (0.0, 0.0, 0.0) if plane == "XY" else (math.pi * 0.5, 0.0, 0.0)
    add_resonance_ring(f"{prefix}_Res", 0.68 * ang_scale, 0.055 * ang_scale, mats["resonance"], g, rotation=rot_ring)
    if with_bracket:
        add_ion_bracket_3d(
            bpy, f"{prefix}_Brk", half_w=1.80 * ang_scale, half_h=1.65 * ang_scale,
            charge_str="-", bracket_mat=mats["bracket_dark"], badge_bg_mat=mats["badge_bg"],
            badge_fg_mat=mats["badge_fg"], parent=g, plane=plane, badge_scale=badge_scale,
        )
    return g


def build_ch3coo_resonance(prefix: str, loc, mats: dict, parent, ang_scale: float, with_bracket: bool = True, badge_scale: float = 1.0):
    g = add_empty(prefix, loc, parent=parent)
    pts = coords_ch3coo_ang()
    c_me = tuple(pts["C_me"] * ang_scale)
    c_cb = tuple(pts["C_cb"] * ang_scale)
    o1 = tuple(pts["O1"] * ang_scale)
    o2 = tuple(pts["O2"] * ang_scale)
    r_c = atom_radius("C", ang_scale)
    r_o = atom_radius("O", ang_scale)
    r_h = atom_radius("H", ang_scale)
    r_b = 0.11 * ang_scale

    add_sphere(f"{prefix}_Cme", r_c, c_me, mats["C"], parent=g, segments=10, rings=6)
    add_sphere(f"{prefix}_Ccb", r_c, c_cb, mats["C"], parent=g, segments=10, rings=6)
    add_bond(f"{prefix}_CC", c_me, c_cb, r_b, mats["bond"], parent=g)
    for j, hp in enumerate(pts["H_me"]):
        h_xyz = tuple(hp * ang_scale)
        add_sphere(f"{prefix}_Hm_{j}", r_h, h_xyz, mats["H"], parent=g, segments=8, rings=6)
        add_bond(f"{prefix}_CH_{j}", c_me, h_xyz, r_b * 0.85, mats["bond"], parent=g)
    add_sphere(f"{prefix}_O1", r_o, o1, mats["O"], parent=g, segments=10, rings=6)
    add_sphere(f"{prefix}_O2", r_o, o2, mats["O"], parent=g, segments=10, rings=6)
    add_bond(f"{prefix}_CO1", c_cb, o1, r_b, mats["bond"], parent=g)
    add_bond(f"{prefix}_CO2", c_cb, o2, r_b, mats["bond"], parent=g)
    add_resonance_ring(
        f"{prefix}_Res", 0.52 * ang_scale, 0.05 * ang_scale, mats["resonance"], g,
        location=(0.45 * ang_scale, 0.0, 0.0), rotation=(math.pi * 0.5, 0.0, 0.0),
    )
    if with_bracket:
        add_ion_bracket_3d(
            bpy, f"{prefix}_Brk", half_w=2.15 * ang_scale, half_h=1.62 * ang_scale,
            charge_str="-", bracket_mat=mats["bracket_dark"], badge_bg_mat=mats["badge_bg"],
            badge_fg_mat=mats["badge_fg"], parent=g, center=(-0.35 * ang_scale, 0.0, 0.0), badge_scale=badge_scale,
        )
    return g


def build_intact_ch3cooh_static(prefix: str, loc, mats: dict, parent, ang_scale: float):
    g = add_empty(prefix, loc, parent=parent)
    pts = coords_ch3cooh_ang()
    c_me = tuple(pts["C_me"] * ang_scale)
    c_cb = tuple(pts["C_cb"] * ang_scale)
    o_dbl = tuple(pts["O_dbl"] * ang_scale)
    o_hyd = tuple(pts["O_hyd"] * ang_scale)
    h_ac = tuple(pts["H_acid"] * ang_scale)
    r_c = atom_radius("C", ang_scale)
    r_o = atom_radius("O", ang_scale)
    r_h = atom_radius("H", ang_scale)
    r_b = 0.11 * ang_scale

    add_sphere(f"{prefix}_Cme", r_c, c_me, mats["C"], parent=g, segments=10, rings=6)
    add_sphere(f"{prefix}_Ccb", r_c, c_cb, mats["C"], parent=g, segments=10, rings=6)
    add_bond(f"{prefix}_CC", c_me, c_cb, r_b, mats["bond"], parent=g)
    for j, hp in enumerate(pts["H_me"]):
        h_xyz = tuple(hp * ang_scale)
        add_sphere(f"{prefix}_Hm_{j}", r_h, h_xyz, mats["H"], parent=g, segments=8, rings=6)
        add_bond(f"{prefix}_CH_{j}", c_me, h_xyz, r_b * 0.85, mats["bond"], parent=g)
    add_sphere(f"{prefix}_Odbl", r_o, o_dbl, mats["O"], parent=g, segments=10, rings=6)
    add_sphere(f"{prefix}_Ohyd", r_o, o_hyd, mats["O"], parent=g, segments=10, rings=6)
    add_double_bond(f"{prefix}_C_Odbl", c_cb, o_dbl, 0.075 * ang_scale, 0.095 * ang_scale, mats["bond_double"], g, normal_hint=(0, 1, 0))
    add_bond(f"{prefix}_C_Ohyd", c_cb, o_hyd, r_b, mats["bond"], parent=g)
    add_sphere(f"{prefix}_Hacid", r_h, h_ac, mats["H"], parent=g, segments=8, rings=6)
    add_bond(f"{prefix}_OH", o_hyd, h_ac, r_b * 0.9, mats["bond"], parent=g)
    return g


# ---------------------------------------------------------------------------
# Continuous Acid + Water Rig (ZERO Mesh Swaps, Smooth VSEPR Morph + Elastic Bonds!)
# ---------------------------------------------------------------------------
class ContinuousAcidWaterRig:
    """Permanent atom rig for Acid + H2O <-> [ConjBase]- + [H3O]+ with continuous bond/angle/size morphing."""

    def __init__(self, prefix: str, is_strong: bool, mats: dict, parent, ang_scale: float, badge_scale: float = 0.92, high_detail: bool = True):
        self.prefix = prefix
        self.is_strong = is_strong
        self.ang_scale = ang_scale
        self.root = add_empty(f"{prefix}_Rig", (0.0, 0.0, 0.0), parent=parent)

        seg_lg, rng_lg = (14, 10) if high_detail else (10, 6)
        seg_sm, rng_sm = (12, 8) if high_detail else (8, 6)
        r_o = atom_radius("O", ang_scale)
        r_h = atom_radius("H", ang_scale)
        r_b = 0.11 * ang_scale

        # 1) Permanent Acid / Conjugate Base group (morphs smoothly in place!)
        self.acid_grp = add_empty(f"{prefix}_Acid", (0.0, 0.0, 0.0), parent=self.root)
        if is_strong:
            pts_i = coords_hno3_ang()
            pts_c = coords_no3_ang()
            self.o_donor_i = pts_i["O_oh"] * ang_scale
            self.o_donor_c = pts_c["O_oh"] * ang_scale
            self.o_t1_i = pts_i["O_t1"] * ang_scale
            self.o_t1_c = pts_c["O_t1"] * ang_scale
            self.o_t2_i = pts_i["O_t2"] * ang_scale
            self.o_t2_c = pts_c["O_t2"] * ang_scale
            self.h_local_i = pts_i["H"] * ang_scale

            add_sphere(f"{prefix}_N", atom_radius("N", ang_scale), (0.0, 0.0, 0.0), mats["N"], parent=self.acid_grp, segments=seg_lg, rings=rng_lg)
            self.o_donor = add_sphere(f"{prefix}_Odon", r_o, tuple(self.o_donor_i), mats["O"], parent=self.acid_grp, segments=seg_lg, rings=rng_lg)
            self.o_t1 = add_sphere(f"{prefix}_Ot1", r_o, tuple(self.o_t1_i), mats["O"], parent=self.acid_grp, segments=seg_lg, rings=rng_lg)
            self.o_t2 = add_sphere(f"{prefix}_Ot2", r_o, tuple(self.o_t2_i), mats["O"], parent=self.acid_grp, segments=seg_lg, rings=rng_lg)
            self.b_don = create_unit_bond(bpy, f"{prefix}_Bdon", r_b, mats["bond"], parent=self.acid_grp)
            self.b_t1 = create_unit_bond(bpy, f"{prefix}_Bt1", r_b * 1.12, mats["bond_double"], parent=self.acid_grp)
            self.b_t2 = create_unit_bond(bpy, f"{prefix}_Bt2", r_b, mats["bond"], parent=self.acid_grp)
            self.res_ring = add_resonance_ring(f"{prefix}_Res", 0.68 * ang_scale, 0.055 * ang_scale, mats["resonance"], self.acid_grp, rotation=(math.pi * 0.5, 0.0, 0.0))
            self.acid_brk = add_ion_bracket_3d(
                bpy, f"{prefix}_AcidBrk", half_w=1.80 * ang_scale, half_h=1.65 * ang_scale,
                charge_str="-", bracket_mat=mats["bracket_dark"], badge_bg_mat=mats["badge_bg"],
                badge_fg_mat=mats["badge_fg"], parent=self.acid_grp, badge_scale=badge_scale,
            )
        else:
            pts_i = coords_ch3cooh_ang()
            pts_c = coords_ch3coo_ang()
            self.c_cb_pos = pts_i["C_cb"] * ang_scale
            self.o_dbl_i = pts_i["O_dbl"] * ang_scale
            self.o_dbl_c = pts_c["O1"] * ang_scale
            self.o_donor_i = pts_i["O_hyd"] * ang_scale
            self.o_donor_c = pts_c["O2"] * ang_scale
            self.h_local_i = pts_i["H_acid"] * ang_scale

            c_me = tuple(pts_i["C_me"] * ang_scale)
            c_cb = tuple(self.c_cb_pos)
            r_c = atom_radius("C", ang_scale)
            add_sphere(f"{prefix}_Cme", r_c, c_me, mats["C"], parent=self.acid_grp, segments=seg_lg, rings=rng_lg)
            add_sphere(f"{prefix}_Ccb", r_c, c_cb, mats["C"], parent=self.acid_grp, segments=seg_lg, rings=rng_lg)
            add_bond(f"{prefix}_CC", c_me, c_cb, r_b, mats["bond"], parent=self.acid_grp)
            for j, hp in enumerate(pts_i["H_me"]):
                h_xyz = tuple(hp * ang_scale)
                add_sphere(f"{prefix}_Hm_{j}", r_h, h_xyz, mats["H"], parent=self.acid_grp, segments=seg_sm, rings=rng_sm)
                add_bond(f"{prefix}_CH_{j}", c_me, h_xyz, r_b * 0.85, mats["bond"], parent=self.acid_grp)

            self.o_dbl = add_sphere(f"{prefix}_Odbl", r_o, tuple(self.o_dbl_i), mats["O"], parent=self.acid_grp, segments=seg_lg, rings=rng_lg)
            self.o_donor = add_sphere(f"{prefix}_Odon", r_o, tuple(self.o_donor_i), mats["O"], parent=self.acid_grp, segments=seg_lg, rings=rng_lg)
            self.b_dbl = create_unit_bond(bpy, f"{prefix}_Bdbl", r_b * 1.12, mats["bond_double"], parent=self.acid_grp)
            self.b_don = create_unit_bond(bpy, f"{prefix}_Bdon", r_b, mats["bond"], parent=self.acid_grp)
            self.res_ring = add_resonance_ring(
                f"{prefix}_Res", 0.52 * ang_scale, 0.05 * ang_scale, mats["resonance"], self.acid_grp,
                location=(0.45 * ang_scale, 0.0, 0.0), rotation=(math.pi * 0.5, 0.0, 0.0),
            )
            self.acid_brk = add_ion_bracket_3d(
                bpy, f"{prefix}_AcidBrk", half_w=2.15 * ang_scale, half_h=1.62 * ang_scale,
                charge_str="-", bracket_mat=mats["bracket_dark"], badge_bg_mat=mats["badge_bg"],
                badge_fg_mat=mats["badge_fg"], parent=self.acid_grp, center=(-0.35 * ang_scale, 0.0, 0.0), badge_scale=badge_scale,
            )

        self.res_ring.scale = (0.001, 0.001, 0.001)
        self.acid_brk.scale = (0.001, 0.001, 0.001)

        # 2) Permanent Water / Hydronium group (H1, H2 flex smoothly 104.5 -> 113 deg!)
        self.wat_grp = add_empty(f"{prefix}_Water", (0.0, 0.0, 0.0), parent=self.root)
        w_pts = coords_h2o_ang()
        h3o_pts = coords_h3o_ang()
        self.w_h1_i = w_pts["H1"] * ang_scale
        self.w_h2_i = w_pts["H2"] * ang_scale
        self.w_h1_c = h3o_pts["H1"] * ang_scale
        self.w_h2_c = h3o_pts["H2"] * ang_scale
        self.w_h3_c = h3o_pts["H3"] * ang_scale

        add_sphere(f"{prefix}_WatO", r_o, (0.0, 0.0, 0.0), mats["O"], parent=self.wat_grp, segments=seg_lg, rings=rng_lg)
        self.w_h1 = add_sphere(f"{prefix}_WatH1", r_h, tuple(self.w_h1_i), mats["H"], parent=self.wat_grp, segments=seg_sm, rings=rng_sm)
        self.w_h2 = add_sphere(f"{prefix}_WatH2", r_h, tuple(self.w_h2_i), mats["H"], parent=self.wat_grp, segments=seg_sm, rings=rng_sm)
        self.w_b1 = create_unit_bond(bpy, f"{prefix}_WatB1", r_b, mats["bond"], parent=self.wat_grp)
        self.w_b2 = create_unit_bond(bpy, f"{prefix}_WatB2", r_b, mats["bond"], parent=self.wat_grp)
        self.wat_brk = add_ion_bracket_3d(
            bpy, f"{prefix}_WatBrk", half_w=1.35 * ang_scale, half_h=1.22 * ang_scale,
            charge_str="+", bracket_mat=mats["bracket_dark"], badge_bg_mat=mats["badge_bg"],
            badge_fg_mat=mats["badge_fg"], parent=self.wat_grp, badge_scale=badge_scale,
        )
        self.wat_brk.scale = (0.001, 0.001, 0.001)

        # 3) Single permanent transferring proton + sibling '+' badge + two dynamic bridge bonds in root space!
        self.h_root = add_empty(f"{prefix}_ProtonGrp", (0.0, 0.0, 0.0), parent=self.root)
        self.h_sphere = add_sphere(f"{prefix}_TransferH", r_h, (0.0, 0.0, 0.0), mats["H_plus"], parent=self.h_root, segments=seg_sm, rings=rng_sm)
        self.h_badge = add_monoatomic_badge_3d(
            bpy, f"{prefix}_ProtonBadge", sphere_r=0.25 * ang_scale, charge_str="+",
            badge_bg_mat=mats["badge_bg"], badge_fg_mat=mats["badge_fg"], parent=self.h_root, badge_scale=badge_scale * 0.85,
        )
        self.h_badge.scale = (0.001, 0.001, 0.001)
        self.bond_old = create_unit_bond(bpy, f"{prefix}_BondOld", r_b * 0.92, mats["bond"], parent=self.root)
        self.bond_new = create_unit_bond(bpy, f"{prefix}_BondNew", r_b * 0.92, mats["bond"], parent=self.root)

        self._prev_eulers = {}

    def key_state(
        self,
        frame: int,
        acid_loc: Vector,
        acid_rot: tuple[float, float, float],
        wat_loc: Vector,
        wat_rot: tuple[float, float, float],
        ion_frac: float,
        h_frac: float,
        old_bond_th: float,
        new_bond_th: float,
        h_scale: float,
        h_badge_sc: float,
        brk_sc: float,
    ):
        """Keyframe the entire continuous state of the pair at `frame` with zero pops!"""
        from mathutils import Euler

        p = smoothstep(ion_frac)
        key_loc(self.acid_grp, frame, tuple(acid_loc))
        key_rot(self.acid_grp, frame, acid_rot)
        key_loc(self.wat_grp, frame, tuple(wat_loc))
        key_rot(self.wat_grp, frame, wat_rot)

        # Acid internal relaxation + donor O world position
        if self.is_strong:
            od_l = self.o_donor_i.lerp(self.o_donor_c, p)
            ot1_l = self.o_t1_i.lerp(self.o_t1_c, p)
            ot2_l = self.o_t2_i.lerp(self.o_t2_c, p)
            key_loc(self.o_donor, frame, tuple(od_l))
            key_loc(self.o_t1, frame, tuple(ot1_l))
            key_loc(self.o_t2, frame, tuple(ot2_l))
            self._prev_eulers["bdon"] = key_dynamic_bond(self.b_don, frame, (0, 0, 0), od_l, 1.0, self._prev_eulers.get("bdon"))
            self._prev_eulers["bt1"] = key_dynamic_bond(self.b_t1, frame, (0, 0, 0), ot1_l, 1.0, self._prev_eulers.get("bt1"))
            self._prev_eulers["bt2"] = key_dynamic_bond(self.b_t2, frame, (0, 0, 0), ot2_l, 1.0, self._prev_eulers.get("bt2"))
        else:
            od_l = self.o_donor_i.lerp(self.o_donor_c, p)
            odbl_l = self.o_dbl_i.lerp(self.o_dbl_c, p)
            key_loc(self.o_donor, frame, tuple(od_l))
            key_loc(self.o_dbl, frame, tuple(odbl_l))
            self._prev_eulers["bdon"] = key_dynamic_bond(self.b_don, frame, self.c_cb_pos, od_l, 1.0, self._prev_eulers.get("bdon"))
            self._prev_eulers["bdbl"] = key_dynamic_bond(self.b_dbl, frame, self.c_cb_pos, odbl_l, 1.0, self._prev_eulers.get("bdbl"))

        # Water VSEPR relaxation (104.5 <-> 113 deg)
        wh1_l = self.w_h1_i.lerp(self.w_h1_c, p)
        wh2_l = self.w_h2_i.lerp(self.w_h2_c, p)
        key_loc(self.w_h1, frame, tuple(wh1_l))
        key_loc(self.w_h2, frame, tuple(wh2_l))
        self._prev_eulers["wb1"] = key_dynamic_bond(self.w_b1, frame, (0, 0, 0), wh1_l, 1.0, self._prev_eulers.get("wb1"))
        self._prev_eulers["wb2"] = key_dynamic_bond(self.w_b2, frame, (0, 0, 0), wh2_l, 1.0, self._prev_eulers.get("wb2"))

        # Smooth resonance ring & 3D brackets
        rs = max(0.001, p)
        bs = max(0.001, float(brk_sc))
        key_scale(self.res_ring, frame, (rs, rs, rs))
        key_scale(self.acid_brk, frame, (bs, bs, bs))
        key_scale(self.wat_brk, frame, (bs, bs, bs))

        # World coordinates of O_donor, H_acid_site, and H3O_site inside self.root
        m_acid = Euler(acid_rot, "XYZ").to_matrix()
        m_wat = Euler(wat_rot, "XYZ").to_matrix()
        o_don_world = acid_loc + m_acid @ od_l
        h_start_world = acid_loc + m_acid @ self.h_local_i
        h_end_world = wat_loc + m_wat @ self.w_h3_c
        h_world = h_start_world.lerp(h_end_world, smoothstep(h_frac))

        key_loc(self.h_root, frame, tuple(h_world))
        hs = max(0.001, float(h_scale))
        hbs = max(0.001, float(h_badge_sc))
        key_scale(self.h_sphere, frame, (hs, hs, hs))
        key_scale(self.h_badge, frame, (hbs, hbs, hbs))

        self._prev_eulers["bold"] = key_dynamic_bond(self.bond_old, frame, o_don_world, h_world, old_bond_th, self._prev_eulers.get("bold"))
        self._prev_eulers["bnew"] = key_dynamic_bond(self.bond_new, frame, h_world, wat_loc, new_bond_th, self._prev_eulers.get("bnew"))


def _eval_transfer_profile(u: float):
    """Given progress u in [0..1] for H2O contact -> H transfer -> release, return:
    (h_frac, old_bond_th, new_bond_th, h_scale, h_badge_sc, ion_frac, brk_sc).
    Smooth, zero-blink curve: H stays bonded until contact (u=0.25), bridge forms (0.10..0.45),
    old bond thins (0.25..0.52), H dips smoothly 1.0->0.167->1.0 around u=0.52, brackets emerge smoothly (0.68..1.0).
    """
    u = max(0.0, min(1.0, u))
    if u <= 0.25:
        h_frac = 0.0
    elif u >= 0.72:
        h_frac = 1.0
    else:
        h_frac = (u - 0.25) / 0.47

    if u <= 0.22:
        old_th = 1.0
    elif u >= 0.52:
        old_th = 0.001
    else:
        old_th = 1.0 - smoothstep((u - 0.22) / 0.30) * 0.999

    if u <= 0.12:
        new_th = 0.001
    elif u >= 0.62:
        new_th = 1.0
    else:
        new_th = 0.001 + smoothstep((u - 0.12) / 0.50) * 0.999

    # Smooth H size dip 3.0 -> 0.5 -> 3.0 across u = 0.34..0.72
    if 0.34 < u < 0.72:
        s_u = math.sin(math.pi * (u - 0.34) / 0.38)
        h_scale = 1.0 - 0.833 * (s_u ** 1.4)
        h_badge_sc = s_u ** 0.85
    else:
        h_scale = 1.0
        h_badge_sc = 0.001

    ion_frac = 0.0 if u < 0.36 else (1.0 if u > 0.76 else (u - 0.36) / 0.40)
    brk_sc = 0.001 if u < 0.66 else (1.0 if u > 0.95 else smoothstep((u - 0.66) / 0.29))
    return h_frac, old_th, new_th, h_scale, h_badge_sc, ion_frac, brk_sc


# ---------------------------------------------------------------------------
# SCENE 1: AR1 Strong & Weak Acid Ionization + Switch (OFF / ON)
# ---------------------------------------------------------------------------
def _build_ar1_scene(mode: str, base_name: str, switch_on: bool = True) -> None:
    is_both = mode == "both"
    FRAME_END_AR1 = 672 if is_both else 384
    reset_scene(FRAME_END_AR1)
    mats = build_common_mats()
    root = add_empty("AR1_Root", (0.0, 0.0, 0.0))

    base_w = 0.60 if is_both else 0.30
    add_box("BasePlatform", (base_w, 0.28, 0.012), (0.0, 0.0, 0.006), mats["base"], parent=root)

    base_z = 0.012
    beaker_r = 0.104
    beaker_h = 0.180
    A_SCALE_AR1 = 0.0080

    cap_pos_mat = make_material("ElectrodePosCap", (0.90, 0.22, 0.22, 1.0), roughness=0.3)
    cap_neg_mat = make_material("ElectrodeNegCap", (0.16, 0.45, 0.92, 1.0), roughness=0.3)

    def build_electrolyte_rig(prefix: str, cx: float, is_strong: bool, start_glow_f: int, schedule_events):
        add_box(f"{prefix}_Badge", (0.19, 0.014, 0.004), (cx, -0.114, 0.014), mats["strong_badge" if is_strong else "weak_badge"], parent=root)
        add_open_beaker_shell(bpy, prefix, cx, 0.0, base_z, beaker_r, beaker_h, mats["glass"], mats["water"], 0.80, parent=root)

        elec_dx = 0.076
        for side, dx, cap_mat in [("L", -elec_dx, cap_pos_mat), ("R", elec_dx, cap_neg_mat)]:
            add_cylinder(f"{prefix}_Electrode_{side}", 0.0045, 0.150, (cx + dx, 0.0, base_z + 0.106), mats["electrode"], parent=root)
            add_cylinder(f"{prefix}_ElectrodeCap_{side}", 0.0060, 0.012, (cx + dx, 0.0, base_z + 0.184), cap_mat, parent=root)
            add_cylinder(f"{prefix}_WireV_{side}", 0.002, 0.056, (cx + dx, 0.0, base_z + 0.215), mats["wire"], parent=root)

        add_cylinder(f"{prefix}_WireTopL", 0.002, elec_dx + 0.004, (cx - elec_dx * 0.5, 0.0, base_z + 0.243), mats["wire"], parent=root, rotation=(0.0, math.pi * 0.5, 0.0))
        add_cylinder(f"{prefix}_WireTopR1", 0.002, 0.028, (cx + 0.014, 0.0, base_z + 0.243), mats["wire"], parent=root, rotation=(0.0, math.pi * 0.5, 0.0))
        add_cylinder(f"{prefix}_WireTopR2", 0.002, 0.022, (cx + 0.065, 0.0, base_z + 0.243), mats["wire"], parent=root, rotation=(0.0, math.pi * 0.5, 0.0))

        sw_x = cx + 0.041
        sw_z = base_z + 0.243
        add_box(f"{prefix}_SwitchBase", (0.032, 0.012, 0.006), (sw_x, 0.0, sw_z - 0.003), mats["switch_base"], parent=root)
        add_cylinder(f"{prefix}_SwitchPostL", 0.0032, 0.008, (sw_x - 0.012, 0.0, sw_z + 0.002), mats["stand_metal"], parent=root)
        add_cylinder(f"{prefix}_SwitchPostR", 0.0032, 0.008, (sw_x + 0.012, 0.0, sw_z + 0.002), mats["stand_metal"], parent=root)
        sw_pivot = add_empty(f"{prefix}_SwitchPivot", (sw_x - 0.012, 0.0, sw_z + 0.004), parent=root)
        lever_mat = mats["switch_on"] if switch_on else mats["switch_off"]
        add_box(f"{prefix}_SwitchLever", (0.026, 0.004, 0.004), (0.013, 0.0, 0.0), lever_mat, parent=sw_pivot)
        add_sphere(f"{prefix}_SwitchKnob", 0.0045, (0.026, 0.0, 0.003), lever_mat, parent=sw_pivot, segments=10, rings=6)
        sw_pivot.rotation_euler = (0.0, 0.0 if switch_on else -math.radians(44.0), 0.0)

        add_cylinder(f"{prefix}_BatteryBody", 0.009, 0.028, (cx - 0.043, 0.0, base_z + 0.243), mats["battery_body"], parent=root, rotation=(0.0, math.pi * 0.5, 0.0))
        add_cylinder(f"{prefix}_BatteryCapPos", 0.0045, 0.005, (cx - 0.059, 0.0, base_z + 0.243), mats["battery_pos"], parent=root, rotation=(0.0, math.pi * 0.5, 0.0))
        add_cylinder(f"{prefix}_BatteryCapNeg", 0.0075, 0.004, (cx - 0.027, 0.0, base_z + 0.243), mats["battery_neg"], parent=root, rotation=(0.0, math.pi * 0.5, 0.0))

        add_cylinder(f"{prefix}_Socket", 0.011, 0.018, (cx, 0.0, base_z + 0.252), mats["stand_metal"], parent=root)
        add_sphere(f"{prefix}_BulbGlass", 0.022, (cx, 0.0, base_z + 0.276), mats["bulb_off"], parent=root)

        glow_mat = mats["bulb_bright"] if is_strong else mats["bulb_dim"]
        glow = add_sphere(f"{prefix}_BulbGlow", 0.018, (cx, 0.0, base_z + 0.276), glow_mat, parent=root)
        halo_mat = (
            make_material("BulbHaloBright", (1.0, 0.88, 0.30, 0.36), roughness=0.1, emission=(1.0, 0.84, 0.18), emission_strength=4.5)
            if is_strong
            else make_material("BulbHaloDim", (1.0, 0.58, 0.16, 0.15), roughness=0.22, emission=(0.98, 0.52, 0.12), emission_strength=0.65)
        )
        halo = add_sphere(f"{prefix}_BulbHalo", 0.036 if is_strong else 0.026, (cx, 0.0, base_z + 0.276), halo_mat, parent=root)

        def bulb_scale_for(pairs: int) -> float:
            if not switch_on or pairs <= 0:
                return 0.001
            if is_strong:
                return max(0.001, pairs / 8.0)
            return min(0.46, 0.26 + 0.06 * pairs)

        key_scale(glow, 0, (0.001, 0.001, 0.001))
        key_scale(halo, 0, (0.001, 0.001, 0.001))
        if not switch_on:
            key_scale(glow, FRAME_END_AR1, (0.001, 0.001, 0.001))
            key_scale(halo, FRAME_END_AR1, (0.001, 0.001, 0.001))
            return

        key_scale(glow, max(1, start_glow_f - 1), (0.001, 0.001, 0.001))
        key_scale(halo, max(1, start_glow_f - 1), (0.001, 0.001, 0.001))
        prev_pairs = 0
        for f_ev, new_pairs in schedule_events:
            prev_s = bulb_scale_for(prev_pairs)
            curr_s = bulb_scale_for(new_pairs)
            key_scale(glow, f_ev - 4, (prev_s, prev_s, prev_s))
            key_scale(halo, f_ev - 4, (prev_s, prev_s, prev_s))
            key_scale(glow, f_ev + 4, (curr_s, curr_s, curr_s))
            key_scale(halo, f_ev + 4, (curr_s, curr_s, curr_s))
            prev_pairs = new_pairs
        final_s = bulb_scale_for(prev_pairs)
        key_scale(glow, FRAME_END_AR1, (final_s, final_s, final_s))
        key_scale(halo, FRAME_END_AR1, (final_s, final_s, final_s))

    def add_background_waters(prefix: str, cx: float, seed_base: int):
        rng = random.Random(seed_base)
        water_spots = [(-0.048, 0.052, 0.032), (0.048, 0.050, 0.050), (0.0, -0.060, 0.072), (-0.046, -0.044, 0.112)]
        for w, (wx0, wy0, wz0) in enumerate(water_spots):
            wx, wy, wz = cx + wx0, wy0, base_z + wz0
            w_root = build_h2o_bent(f"{prefix}_SolventH2O_{w}", (wx, wy, wz), mats, root, A_SCALE_AR1, solvent=True)
            for f in range(0, FRAME_END_AR1 + 1, 32):
                ang = f * 0.04 + w * 1.7
                key_loc(w_root, f, (wx + 0.006 * math.cos(ang), wy + 0.006 * math.sin(ang * 1.1), max(base_z + 0.022, min(base_z + 0.130, wz + 0.005 * math.sin(ang)))))
                key_rot(w_root, f, (0.25 * math.sin(ang), 0.30 * math.cos(ang), 0.35 * math.sin(ang * 0.8)))

    def animate_ar1_continuous_pair(rig: ContinuousAcidWaterRig, rest_xyz, idx: int, f_start_tr: int, f_end_tr: int, f_rev_start=None, f_rev_end=None):
        """Animate smooth continuous floating + smooth contact-first proton transfer + smooth migration (or dispersal when OFF)."""
        rx, ry, rz = rest_xyz
        wat_rest_off = rig.h_local_i + Vector((2.65 * A_SCALE_AR1, 0.0, 0.0))
        wat_contact_off = rig.h_local_i - rig.w_h3_c + Vector((0.40 * A_SCALE_AR1, 0.0, 0.0))
        dx_local = rx - (rig.root.parent.location[0] if False else 0.0)
        # Beaker center x stored via offset from beaker center
        cx_beaker = rig._beaker_cx
        dx_rel = rx - cx_beaker

        step = 4
        for f in range(0, FRAME_END_AR1 + 1, step):
            # Organic continuous thermal drift around rest position
            drift = Vector((
                0.004 * math.sin(f * 0.045 + idx * 1.3),
                0.005 * math.cos(f * 0.040 + idx * 0.9),
                0.004 * math.sin(f * 0.036 + idx * 1.7),
            ))
            base_pos = Vector(rest_xyz) + drift

            if f < f_start_tr:
                # Before transfer: water drifts gently near acid, slowly approaching toward contact
                u_app = smoothstep((f - max(0, f_start_tr - 24)) / 24.0) if f >= f_start_tr - 24 else 0.0
                w_off = wat_rest_off.lerp(wat_contact_off, u_app) + Vector((0.002 * math.cos(f * 0.06 + idx), 0.003 * math.sin(f * 0.05 + idx), 0.0))
                a_rot = (0.08 * math.sin(f * 0.04 + idx), 0.08 * math.cos(f * 0.035 + idx), 0.06 * math.sin(f * 0.03 + idx))
                w_rot = (0.10 * math.cos(f * 0.045 + idx) * (1.0 - u_app), 0.08 * math.sin(f * 0.04 + idx) * (1.0 - u_app), 0.0)
                rig.key_state(f, base_pos, a_rot, base_pos + w_off, w_rot, 0.0, 0.0, 1.0, 0.001, 1.0, 0.001, 0.001)
            elif f <= f_end_tr:
                u = (f - f_start_tr) / max(1, f_end_tr - f_start_tr)
                h_frac, old_th, new_th, h_sc, hb_sc, ion_f, brk_sc = _eval_transfer_profile(u)
                sep_u = smoothstep(max(0.0, (u - 0.72) / 0.28))
                a_pos = base_pos + Vector((-0.010 * sep_u, 0.0, 0.0))
                w_pos = base_pos + wat_contact_off + Vector((0.010 * sep_u, 0.0, 0.0))
                tilt = 0.06 * math.sin(f * 0.04 + idx)
                rig.key_state(f, a_pos, (tilt, 0.0, 0.0), w_pos, (-tilt, 0.0, 0.0), ion_f, h_frac, old_th, new_th, h_sc, hb_sc, brk_sc)
            elif f_rev_start is not None and f >= f_rev_start and f_rev_end is not None and f <= f_rev_end:
                # Reverse transfer (CH3COO- + [H3O]+ -> CH3COOH + H2O)
                u_rev = 1.0 - (f - f_rev_start) / max(1, f_rev_end - f_rev_start)
                h_frac, old_th, new_th, h_sc, hb_sc, ion_f, brk_sc = _eval_transfer_profile(u_rev)
                sep_u = smoothstep(max(0.0, (u_rev - 0.72) / 0.28))
                a_pos = base_pos + Vector((-0.010 * sep_u, 0.0, 0.0))
                w_pos = base_pos + wat_contact_off + Vector((0.010 * sep_u, 0.0, 0.0))
                rig.key_state(f, a_pos, (0.0, 0.0, 0.0), w_pos, (0.0, 0.0, 0.0), ion_f, h_frac, old_th, new_th, h_sc, hb_sc, brk_sc)
            elif f_rev_end is not None and f > f_rev_end:
                # Re-formed neutral CH3COOH + H2O drifting gently apart
                u_sep = smoothstep(min(1.0, (f - f_rev_end) / 24.0))
                w_off = wat_contact_off.lerp(wat_rest_off, u_sep) + Vector((0.003 * math.cos(f * 0.05 + idx), 0.003 * math.sin(f * 0.04 + idx), 0.0))
                a_rot = (0.08 * math.sin(f * 0.04 + idx), 0.08 * math.cos(f * 0.035 + idx), 0.06 * math.sin(f * 0.03 + idx))
                rig.key_state(f, base_pos, a_rot, base_pos + w_off, (-a_rot[0], -a_rot[1], 0.0), 0.0, 0.0, 1.0, 0.001, 1.0, 0.001, 0.001)
            else:
                # Post-ionization: migrate toward electrodes if switch_on, else evenly dispersed Brownian motion!
                u_post = smoothstep(min(1.0, (f - f_end_tr) / 140.0))
                if switch_on and (f_rev_start is None):
                    target_an_x = cx_beaker - 0.052 + (idx % 3) * 0.006
                    target_cat_x = cx_beaker + 0.052 - (idx % 3) * 0.006
                    a_x = (rx - 0.010) + (target_an_x - (rx - 0.010)) * u_post + 0.004 * math.sin(f * 0.05 + idx)
                    w_x = (rx + wat_contact_off.x + 0.010) + (target_cat_x - (rx + wat_contact_off.x + 0.010)) * u_post + 0.004 * math.cos(f * 0.05 + idx)
                    a_pos = Vector((a_x, ry + 0.008 * math.sin(f * 0.07 + idx), rz + 0.006 * math.cos(f * 0.06 + idx)))
                    w_pos = Vector((w_x, ry - 0.008 * math.sin(f * 0.07 + idx), rz - 0.006 * math.cos(f * 0.06 + idx)))
                else:
                    ang = f * 0.05 + idx * 1.4
                    a_pos = base_pos + Vector((-0.012 + 0.008 * math.cos(ang), 0.008 * math.sin(ang), 0.005 * math.sin(ang * 0.8)))
                    w_pos = base_pos + wat_contact_off + Vector((0.012 + 0.008 * math.sin(ang), -0.008 * math.cos(ang), -0.005 * math.cos(ang * 0.8)))
                a_rot = (0.12 * math.sin(f * 0.04 + idx), 0.14 * math.cos(f * 0.035 + idx), 0.10 * math.sin(f * 0.03 + idx))
                w_rot = (-0.12 * math.sin(f * 0.04 + idx), -0.14 * math.cos(f * 0.035 + idx), 0.10 * math.cos(f * 0.03 + idx))
                rig.key_state(f, a_pos, a_rot, w_pos, w_rot, 1.0, 1.0, 0.001, 1.0, 1.0, 0.001, 1.0)

    spaced_offsets = [
        (-0.034, -0.036, 0.034), ( 0.020, -0.040, 0.048),
        (-0.038,  0.030, 0.060), ( 0.030,  0.028, 0.066),
        (-0.024, -0.008, 0.092), ( 0.026, -0.016, 0.098),
        (-0.016,  0.034, 0.114), ( 0.018,  0.014, 0.122),
    ]
    ION_GAP = 12

    if mode in ("hno3", "both"):
        cx_h = -0.155 if is_both else 0.0
        f_ion_base = 80 if is_both else 52
        strong_events = [(f_ion_base + i * ION_GAP, i + 1) for i in range(8)]
        build_electrolyte_rig("Strong", cx_h, True, f_ion_base, strong_events)
        add_background_waters("Strong", cx_h, seed_base=401)

        for i, (dx, dy, dz) in enumerate(spaced_offsets):
            rest_loc = (cx_h + dx, dy, base_z + dz)
            rig = ContinuousAcidWaterRig(f"Strong_{i}", True, mats, root, A_SCALE_AR1, badge_scale=0.82, high_detail=False)
            rig._beaker_cx = cx_h
            t_mid = f_ion_base + i * ION_GAP
            animate_ar1_continuous_pair(rig, rest_loc, i, t_mid - 20, t_mid + 12)

    if mode in ("ch3cooh", "both"):
        cx_w = 0.155 if is_both else 0.0
        if is_both:
            weak_events = [(392, 1), (404, 2), (496, 1), (540, 2), (596, 1), (632, 2)]
            ev_map = {1: (392, 496), 4: (404, 596), 6: (540, None)}
        else:
            weak_events = [(56, 1), (68, 2), (176, 1), (224, 2), (288, 1), (324, 2)]
            ev_map = {1: (56, 176), 4: (68, 288), 6: (224, None)}

        build_electrolyte_rig("Weak", cx_w, False, weak_events[0][0], weak_events)
        add_background_waters("Weak", cx_w, seed_base=501)

        for i, (dx, dy, dz) in enumerate(spaced_offsets):
            rest_loc = (cx_w + dx, dy, base_z + dz)
            if i in ev_map:
                f_on, f_off = ev_map[i]
                rig = ContinuousAcidWaterRig(f"Weak_{i}", False, mats, root, A_SCALE_AR1, badge_scale=0.82, high_detail=False)
                rig._beaker_cx = cx_w
                animate_ar1_continuous_pair(
                    rig, rest_loc, i, f_on - 20, f_on + 12,
                    f_rev_start=(f_off - 16) if f_off else None,
                    f_rev_end=(f_off + 12) if f_off else None,
                )
            else:
                # Intact un-ionized CH3COOH + floating H2O gently tumbling in solution
                mol = build_intact_ch3cooh_static(f"Weak_Intact_{i}", rest_loc, mats, root, A_SCALE_AR1)
                w_near = build_h2o_bent(f"Weak_NearH2O_{i}", (rest_loc[0] + 0.020, rest_loc[1], rest_loc[2]), mats, root, A_SCALE_AR1, solvent=False)
                for f in range(0, FRAME_END_AR1 + 1, 24):
                    ang = f * 0.045 + i * 1.3
                    key_loc(mol, f, (rest_loc[0] + 0.006 * math.cos(ang), rest_loc[1] + 0.005 * math.sin(ang), rest_loc[2] + 0.004 * math.sin(ang * 0.8)))
                    key_rot(mol, f, (0.14 * math.sin(ang), 0.16 * math.cos(ang), 0.12 * math.sin(ang * 0.7)))
                    key_loc(w_near, f, (rest_loc[0] + 0.022 + 0.006 * math.sin(ang), rest_loc[1] - 0.005 * math.cos(ang), rest_loc[2] - 0.004 * math.cos(ang * 0.9)))
                    key_rot(w_near, f, (-0.18 * math.sin(ang), 0.20 * math.cos(ang), 0.14 * math.sin(ang)))

    export_both(base_name)


# ---------------------------------------------------------------------------
# SCENE 2: AR2 Bronsted-Lowry Proton Transfer (Silky Continuous Morph, ZERO Blink!)
# ---------------------------------------------------------------------------
def _build_bronsted_proton_transfer(mode: str, base_name: str) -> None:
    FRAME_END = 384  # 24.0s @ 16fps
    reset_scene(FRAME_END)
    mats = build_common_mats()
    root = add_empty("AR2_Root", (0.0, 0.0, 0.0))

    A_SCALE = 0.028
    stage = make_material("StageDisc", (0.55, 0.80, 0.96, 0.16), roughness=0.2)
    add_cylinder("AqueousStage", 0.21, 0.006, (0.0, 0.0, 0.003), stage, parent=root, vertices=48)

    rig = ContinuousAcidWaterRig("AR2", is_strong=(mode == "hno3"), mats=mats, parent=root, ang_scale=A_SCALE, badge_scale=0.92, high_detail=True)

    acid_x_base = -0.055 if mode == "hno3" else -0.045
    h_world_c = Vector((acid_x_base, 0.0, 0.095)) + rig.h_local_i
    wat_contact_pos = h_world_c - rig.w_h3_c + Vector((0.64 * A_SCALE, 0.0, 0.0))
    wat_start_pos = Vector((0.128, 0.014, 0.106))

    step = 3  # Dense 3-frame sampling -> zero robotic linearity, 100% smooth curves!
    if mode == "hno3":
        # 0..108: Fluid organic approach (H2O swims in on gentle arc while HNO3 gently floats)
        # 108..204: Continuous 4-step contact-first proton transfer (no freeze, gentle floating throughout!)
        # 204..384: [NO3]- and [H3O]+ drift & rotate smoothly apart
        for f in range(0, FRAME_END + 1, step):
            # Subtle continuous ambient float so molecules NEVER freeze like statues
            amb_a = Vector((0.0, 0.004 * math.sin(f * 0.045), 0.003 * math.cos(f * 0.038)))
            amb_w = Vector((0.0, -0.004 * math.sin(f * 0.045), -0.003 * math.cos(f * 0.038)))

            if f <= 108:
                u = smoothstep(f / 108.0)
                a_pos = Vector((-0.095, -0.006, 0.098)).lerp(Vector((acid_x_base, 0.0, 0.095)), u) + amb_a
                arc_w = Vector((0.0, -0.012 * math.sin(u * math.pi), 0.010 * math.sin(u * math.pi)))
                w_pos = wat_start_pos.lerp(wat_contact_pos, u) + arc_w + amb_w
                a_rot = (0.14 * (1.0 - u), 0.10 * math.sin(f * 0.03) * (1.0 - u * 0.7), -0.10 * (1.0 - u))
                w_rot = (-0.18 * (1.0 - u), -0.12 * (1.0 - u), 0.14 * (1.0 - u))
                rig.key_state(f, a_pos, a_rot, w_pos, w_rot, 0.0, 0.0, 1.0, 0.001, 1.0, 0.001, 0.001)
            elif f <= 204:
                u = (f - 108) / 96.0
                h_frac, old_th, new_th, h_sc, hb_sc, ion_f, brk_sc = _eval_transfer_profile(u)
                sep_u = smoothstep(max(0.0, (u - 0.72) / 0.28))
                a_pos = Vector((acid_x_base - 0.014 * sep_u, 0.0, 0.095)) + amb_a
                w_pos = wat_contact_pos + Vector((0.014 * sep_u, 0.0, 0.0)) + amb_w
                tilt = 0.04 * math.sin(f * 0.04)
                rig.key_state(f, a_pos, (tilt, 0.0, 0.0), w_pos, (-tilt, 0.0, 0.0), ion_f, h_frac, old_th, new_th, h_sc, hb_sc, brk_sc)
            else:
                u = smoothstep((f - 204) / 140.0)
                a_pos = Vector((acid_x_base - 0.014, 0.0, 0.095)).lerp(Vector((-0.112, 0.008, 0.092)), u) + amb_a
                w_pos = (wat_contact_pos + Vector((0.014, 0.0, 0.0))).lerp(Vector((0.114, -0.008, 0.098)), u) + amb_w
                a_rot = (0.12 * u + 0.05 * math.sin(f * 0.04), 0.16 * u, 0.22 * u)
                w_rot = (-0.12 * u - 0.05 * math.sin(f * 0.04), -0.16 * u, -0.22 * u)
                rig.key_state(f, a_pos, a_rot, w_pos, w_rot, 1.0, 1.0, 0.001, 1.0, 1.0, 0.001, 1.0)
    else:
        # CH3COOH + H2O <=> [CH3COO]- + [H3O]+ (Forward + Reversible Backward Transfer, BOTH continuous!)
        for f in range(0, FRAME_END + 1, step):
            amb_a = Vector((0.0, 0.004 * math.sin(f * 0.045), 0.003 * math.cos(f * 0.038)))
            amb_w = Vector((0.0, -0.004 * math.sin(f * 0.045), -0.003 * math.cos(f * 0.038)))

            if f <= 84:
                u = smoothstep(f / 84.0)
                a_pos = Vector((-0.078, -0.006, 0.098)).lerp(Vector((acid_x_base, 0.0, 0.095)), u) + amb_a
                w_pos = wat_start_pos.lerp(wat_contact_pos, u) + Vector((0.0, -0.010 * math.sin(u * math.pi), 0.008 * math.sin(u * math.pi))) + amb_w
                a_rot = (0.12 * (1.0 - u), 0.08 * (1.0 - u), -0.08 * (1.0 - u))
                w_rot = (-0.16 * (1.0 - u), -0.10 * (1.0 - u), 0.12 * (1.0 - u))
                rig.key_state(f, a_pos, a_rot, w_pos, w_rot, 0.0, 0.0, 1.0, 0.001, 1.0, 0.001, 0.001)
            elif f <= 168:
                # Forward proton transfer (CH3COOH + H2O -> [CH3COO]- + [H3O]+)
                u = (f - 84) / 84.0
                h_frac, old_th, new_th, h_sc, hb_sc, ion_f, brk_sc = _eval_transfer_profile(u)
                sep_u = smoothstep(max(0.0, (u - 0.72) / 0.28))
                a_pos = Vector((acid_x_base - 0.012 * sep_u, 0.0, 0.095)) + amb_a
                w_pos = wat_contact_pos + Vector((0.012 * sep_u, 0.0, 0.0)) + amb_w
                rig.key_state(f, a_pos, (0.03 * math.sin(f * 0.04), 0.0, 0.0), w_pos, (-0.03 * math.sin(f * 0.04), 0.0, 0.0), ion_f, h_frac, old_th, new_th, h_sc, hb_sc, brk_sc)
            elif f <= 216:
                # Brief separation hold with smooth floating before reverse approach
                u = math.sin(math.pi * (f - 168) / 48.0)
                a_pos = Vector((acid_x_base - 0.012 - 0.026 * u, 0.0, 0.095)) + amb_a
                w_pos = wat_contact_pos + Vector((0.012 + 0.032 * u, 0.0, 0.0)) + amb_w
                a_rot = (0.08 * u, 0.08 * u, 0.10 * u)
                w_rot = (-0.08 * u, -0.08 * u, -0.10 * u)
                rig.key_state(f, a_pos, a_rot, w_pos, w_rot, 1.0, 1.0, 0.001, 1.0, 1.0, 0.001, 1.0)
            elif f <= 312:
                # Reverse proton transfer ([H3O]+ donates H+ back to [CH3COO]- -> CH3COOH + H2O!)
                u_rev = 1.0 - (f - 216) / 96.0
                h_frac, old_th, new_th, h_sc, hb_sc, ion_f, brk_sc = _eval_transfer_profile(u_rev)
                sep_u = smoothstep(max(0.0, (u_rev - 0.72) / 0.28))
                a_pos = Vector((acid_x_base - 0.012 * sep_u, 0.0, 0.095)) + amb_a
                w_pos = wat_contact_pos + Vector((0.012 * sep_u, 0.0, 0.0)) + amb_w
                rig.key_state(f, a_pos, (0.02 * math.sin(f * 0.04), 0.0, 0.0), w_pos, (-0.02 * math.sin(f * 0.04), 0.0, 0.0), ion_f, h_frac, old_th, new_th, h_sc, hb_sc, brk_sc)
            else:
                # Neutral CH3COOH + H2O gently drift back apart
                u = smoothstep((f - 312) / 72.0)
                a_pos = Vector((acid_x_base, 0.0, 0.095)).lerp(Vector((-0.078, -0.006, 0.098)), u) + amb_a
                w_pos = wat_contact_pos.lerp(wat_start_pos, u) + amb_w
                a_rot = (0.12 * u, 0.08 * u, -0.08 * u)
                w_rot = (-0.16 * u, -0.10 * u, 0.12 * u)
                rig.key_state(f, a_pos, a_rot, w_pos, w_rot, 0.0, 0.0, 1.0, 0.001, 1.0, 0.001, 0.001)

    export_both(base_name)


# ---------------------------------------------------------------------------
# SCENE 3: AR3 Acid + CaCO3 Reaction (Continuous Carbonate + Swimming H2O Hydration!)
# ---------------------------------------------------------------------------
def _build_ar3_scene(mode: str, base_name: str) -> None:
    is_both = mode == "both"
    FRAME_END = 384
    F_TRANS = 128
    reset_scene(FRAME_END)
    mats = build_common_mats()
    root = add_empty("AR3_Root", (0.0, 0.0, 0.0))

    # --- Phase 1: Macro U-Bottom Round Lab Test Tube(s) ---
    macro_root = add_empty("AR3_Macro_Root", (0.0, 0.0, 0.0), parent=root)
    rack_mat = make_material("RackWood", (0.58, 0.42, 0.28, 1.0), roughness=0.6)
    rack_w = 0.28 if is_both else 0.16
    post_x = 0.125 if is_both else 0.068
    add_box("RackBase", (rack_w, 0.10, 0.010), (0.0, 0.0, 0.005), rack_mat, parent=macro_root)
    add_box("RackTop", (rack_w, 0.09, 0.008), (0.0, 0.0, 0.115), rack_mat, parent=macro_root)
    for px in (-post_x, post_x):
        add_cylinder(f"RackPost_{px:.3f}", 0.006, 0.110, (px, 0.0, 0.060), rack_mat, parent=macro_root)

    tube_r = 0.028 if is_both else 0.030
    tube_h = 0.165

    def build_macro_tube(prefix: str, cx: float, is_strong: bool):
        badge_mat = mats["strong_badge"] if is_strong else mats["weak_badge"]
        add_box(f"{prefix}TubeBadge", (0.08, 0.012, 0.004), (cx, -0.048, 0.012), badge_mat, parent=macro_root)
        add_round_test_tube(bpy, f"{prefix}Tube", cx, 0.0, 0.012, tube_r, tube_h, mats["glass"], mats["water"], 0.68, parent=macro_root)

        pile = add_empty(f"{prefix}_CaCO3", (cx, 0.0, 0.190), parent=macro_root)
        offsets = [(-0.006, 0.004, 0.006), (0.006, -0.003, 0.007), (0.0, 0.004, 0.011), (-0.003, -0.005, 0.006)]
        for k, off in enumerate(offsets):
            add_sphere(f"{prefix}_Grain_{k}", 0.0062, off, mats["caco3"], parent=pile, segments=10, rings=6)
        key_loc(pile, 0, (cx, 0.0, 0.190))
        key_loc(pile, 22, (cx, 0.0, 0.018))
        key_loc(pile, F_TRANS, (cx, 0.0, 0.018))
        key_scale(pile, 0, (1.0, 1.0, 1.0))
        key_scale(pile, 28, (1.0, 1.0, 1.0))
        end_s = 0.50 if is_strong else 0.85
        key_scale(pile, F_TRANS, (end_s, end_s, end_s))

        count = 14 if is_strong else 5
        cycle_len = 16 if is_strong else 36
        for b in range(count):
            angle = (b * 2.399) % (2 * math.pi)
            rad = 0.004 + (b % 3) * 0.0042
            bx = cx + math.cos(angle) * rad
            by = math.sin(angle) * rad
            bub = add_sphere(f"{prefix}_CO2_{b}", 0.0036 + (b % 2) * 0.0013, (bx, by, 0.028), mats["co2_bubble"], parent=macro_root, segments=10, rings=6)
            t0 = 24 + (b * 4) % cycle_len
            key_scale(bub, 0, (0.001, 0.001, 0.001))
            key_loc(bub, 0, (bx, by, 0.028))
            t = t0
            while t < F_TRANS - 4:
                if t > 1:
                    key_scale(bub, t - 1, (0.001, 0.001, 0.001))
                key_scale(bub, t, (0.001, 0.001, 0.001))
                key_loc(bub, t, (bx, by, 0.028))
                key_scale(bub, t + 3, (1.0, 1.0, 1.0))
                key_loc(bub, t + cycle_len - 3, (bx, by, 0.126))
                key_scale(bub, t + cycle_len - 1, (1.15, 1.15, 1.15))
                key_scale(bub, t + cycle_len, (0.001, 0.001, 0.001))
                t += cycle_len

    if mode in ("hno3", "both"):
        build_macro_tube("Strong", -0.065 if is_both else 0.0, is_strong=True)
    if mode in ("ch3cooh", "both"):
        build_macro_tube("Weak", 0.065 if is_both else 0.0, is_strong=False)

    key_scale(macro_root, 0, (1.0, 1.0, 1.0))
    key_scale(macro_root, F_TRANS - 4, (1.0, 1.0, 1.0))
    key_scale(macro_root, F_TRANS + 4, (0.001, 0.001, 0.001))
    key_scale(macro_root, FRAME_END, (0.001, 0.001, 0.001))

    # --- Phase 2: Continuous Molecular Reaction & Swimming H2O Hydration ---
    mol_stage = add_empty("AR3_Molecular_Root", (0.0, 0.0, 0.0), parent=root)
    key_scale(mol_stage, 0, (0.001, 0.001, 0.001))
    key_scale(mol_stage, F_TRANS, (0.001, 0.001, 0.001))
    key_scale(mol_stage, F_TRANS + 8, (1.0, 1.0, 1.0))
    key_scale(mol_stage, FRAME_END, (1.0, 1.0, 1.0))

    bench_w = 0.66 if is_both else 0.40
    add_box("MolBench", (bench_w, 0.22, 0.008), (0.0, 0.0, 0.004), mats["base"], parent=mol_stage)
    add_cylinder("MolWaterSurface", 0.31 if is_both else 0.18, 0.0025, (0.0, 0.0, 0.215), mats["water"], parent=mol_stage, vertices=28)

    A_SCALE_AR3 = 0.0094
    R_CA = atom_radius("Ca", A_SCALE_AR3)
    R_C = atom_radius("C", A_SCALE_AR3)
    R_O = atom_radius("O", A_SCALE_AR3)
    R_H = atom_radius("H", A_SCALE_AR3)
    R_B = 0.11 * A_SCALE_AR3

    def build_ca2_ion(name_prefix: str, loc, parent):
        g = add_empty(name_prefix, loc, parent=parent)
        add_sphere(f"{name_prefix}_Sphere", R_CA, (0.0, 0.0, 0.0), mats["Ca2_plus"], parent=g, segments=12, rings=8)
        add_monoatomic_badge_3d(
            bpy, f"{name_prefix}_Badge", sphere_r=R_CA, charge_str="2+",
            badge_bg_mat=mats["badge_bg"], badge_fg_mat=mats["badge_fg"], parent=g, badge_scale=0.82,
        )
        return g

    def build_static_co3_ion(name_prefix: str, loc, parent):
        g = add_empty(name_prefix, loc, parent=parent)
        pts = coords_co3_ang()
        add_sphere(f"{name_prefix}_C", R_C, (0.0, 0.0, 0.0), mats["C"], parent=g, segments=10, rings=6)
        for k, oc in enumerate(pts["O"]):
            pos = tuple(oc * A_SCALE_AR3)
            add_sphere(f"{name_prefix}_O_{k}", R_O, pos, mats["O"], parent=g, segments=10, rings=6)
            add_bond(f"{name_prefix}_CB_{k}", (0.0, 0.0, 0.0), pos, R_B, mats["bond"], parent=g)
        add_resonance_ring(f"{name_prefix}_Res", 0.70 * A_SCALE_AR3, 0.055 * A_SCALE_AR3, mats["resonance"], g, rotation=(math.pi * 0.5, 0.0, 0.0))
        add_ion_bracket_3d(
            bpy, f"{name_prefix}_Brk", half_w=1.80 * A_SCALE_AR3, half_h=1.70 * A_SCALE_AR3,
            charge_str="2-", bracket_mat=mats["bracket_dark"], badge_bg_mat=mats["badge_bg"],
            badge_fg_mat=mats["badge_fg"], parent=g, badge_scale=0.80,
        )
        return g

    def build_molecular_reaction_lane(prefix: str, lane_x: float, is_strong: bool):
        lane = add_empty(f"MolLane_{prefix}", (lane_x, 0.0, 0.0), parent=mol_stage)
        badge_mat = mats["strong_badge"] if is_strong else mats["weak_badge"]
        add_box(f"{prefix}_MolBadge", (0.19, 0.012, 0.004), (0.0, -0.075, 0.010), badge_mat, parent=lane)

        pad_mat = make_material(f"{prefix}_CrystalPad", (0.28, 0.32, 0.36, 1.0), roughness=0.7)
        add_box(f"{prefix}_CrystalPad", (0.082, 0.068, 0.003), (0.0, 0.0, 0.0095), pad_mat, parent=lane)

        def add_dissolution_wave(
            w_tag: str,
            co3_pos: tuple[float, float, float],
            ca_pos: tuple[float, float, float],
            h3o_starts: list[tuple[float, float, float]],
            f_start: int,
            f_hco3: int,
            f_h2co3: int,
            f_split: int,
            phase_seed: float,
        ):
            # Permanent carbonate group that morphs [CO3]2- -> [HCO3]- -> H2CO3 -> splits to CO2 + H2O (ZERO pop!)
            co3_v = Vector(co3_pos)
            carb_grp = add_empty(f"{prefix}_{w_tag}_CarbGrp", co3_pos, parent=lane)
            pts_c = coords_co3_ang()
            o_locs = [oc * A_SCALE_AR3 for oc in pts_c["O"]]  # O[0] = top (+Z), O[1] = left-down, O[2] = right-down
            add_sphere(f"{prefix}_{w_tag}_C", R_C, (0.0, 0.0, 0.0), mats["C"], parent=carb_grp, segments=10, rings=6)
            o_objs = []
            for k, ov in enumerate(o_locs):
                o_objs.append(add_sphere(f"{prefix}_{w_tag}_O_{k}", R_O, tuple(ov), mats["O"], parent=carb_grp, segments=10, rings=6))
            b_o0 = create_unit_bond(bpy, f"{prefix}_{w_tag}_B0", R_B * 1.1, mats["bond_double"], parent=carb_grp)
            b_o1 = create_unit_bond(bpy, f"{prefix}_{w_tag}_B1", R_B, mats["bond"], parent=carb_grp)
            b_o2 = create_unit_bond(bpy, f"{prefix}_{w_tag}_B2", R_B, mats["bond"], parent=carb_grp)
            res_c = add_resonance_ring(f"{prefix}_{w_tag}_Res", 0.70 * A_SCALE_AR3, 0.055 * A_SCALE_AR3, mats["resonance"], carb_grp, rotation=(math.pi * 0.5, 0.0, 0.0))
            brk_2m = add_ion_bracket_3d(
                bpy, f"{prefix}_{w_tag}_Brk2M", half_w=1.80 * A_SCALE_AR3, half_h=1.70 * A_SCALE_AR3,
                charge_str="2-", bracket_mat=mats["bracket_dark"], badge_bg_mat=mats["badge_bg"],
                badge_fg_mat=mats["badge_fg"], parent=carb_grp, badge_scale=0.78,
            )
            brk_1m = add_ion_bracket_3d(
                bpy, f"{prefix}_{w_tag}_Brk1M", half_w=2.12 * A_SCALE_AR3, half_h=1.80 * A_SCALE_AR3,
                charge_str="-", bracket_mat=mats["bracket_dark"], badge_bg_mat=mats["badge_bg"],
                badge_fg_mat=mats["badge_fg"], parent=carb_grp, badge_scale=0.78,
            )
            brk_1m.scale = (0.001, 0.001, 0.001)

            # Two permanent attacking [H3O]+ ions that relax smoothly into H2O while transferring white H!
            # Attack #1 targets O[1] (left-down), Attack #2 targets O[2] (right-down)
            atk_targets = [o_locs[1], o_locs[2]]
            atk_frames = [(f_start, f_hco3), (f_hco3 - 6, f_h2co3)]
            atk_rigs = []
            for h_idx, ((sx, sy, sz), t_off, (fa, fh)) in enumerate(zip(h3o_starts, atk_targets, atk_frames)):
                w_grp = add_empty(f"{prefix}_{w_tag}_Atk_{h_idx}", (sx, sy, sz), parent=lane)
                h3o_p = coords_h3o_ang()
                h2o_p = coords_h2o_ang()
                add_sphere(f"{prefix}_{w_tag}_AtkO_{h_idx}", R_O, (0.0, 0.0, 0.0), mats["O"], parent=w_grp, segments=10, rings=6)
                wh1 = add_sphere(f"{prefix}_{w_tag}_AtkH1_{h_idx}", R_H, tuple(h3o_p["H1"] * A_SCALE_AR3), mats["H"], parent=w_grp, segments=8, rings=6)
                wh2 = add_sphere(f"{prefix}_{w_tag}_AtkH2_{h_idx}", R_H, tuple(h3o_p["H2"] * A_SCALE_AR3), mats["H"], parent=w_grp, segments=8, rings=6)
                wb1 = create_unit_bond(bpy, f"{prefix}_{w_tag}_AtkB1_{h_idx}", R_B, mats["bond"], parent=w_grp)
                wb2 = create_unit_bond(bpy, f"{prefix}_{w_tag}_AtkB2_{h_idx}", R_B, mats["bond"], parent=w_grp)
                w_brk = add_ion_bracket_3d(
                    bpy, f"{prefix}_{w_tag}_AtkBrk_{h_idx}", half_w=1.35 * A_SCALE_AR3, half_h=1.22 * A_SCALE_AR3,
                    charge_str="+", bracket_mat=mats["bracket_dark"], badge_bg_mat=mats["badge_bg"],
                    badge_fg_mat=mats["badge_fg"], parent=w_grp, badge_scale=0.72,
                )
                # Permanent transferring proton + bridge bonds in lane space
                hp_grp = add_empty(f"{prefix}_{w_tag}_HPGrp_{h_idx}", (sx, sy, sz), parent=lane)
                hp_sph = add_sphere(f"{prefix}_{w_tag}_HPSph_{h_idx}", R_H, (0.0, 0.0, 0.0), mats["H_plus"], parent=hp_grp, segments=8, rings=6)
                hp_bdg = add_monoatomic_badge_3d(
                    bpy, f"{prefix}_{w_tag}_HPBdg_{h_idx}", sphere_r=0.25 * A_SCALE_AR3, charge_str="+",
                    badge_bg_mat=mats["badge_bg"], badge_fg_mat=mats["badge_fg"], parent=hp_grp, badge_scale=0.66,
                )
                hp_bdg.scale = (0.001, 0.001, 0.001)
                b_from_w = create_unit_bond(bpy, f"{prefix}_{w_tag}_BFromW_{h_idx}", R_B * 0.9, mats["bond"], parent=lane)
                b_to_c = create_unit_bond(bpy, f"{prefix}_{w_tag}_BToC_{h_idx}", R_B * 0.9, mats["bond"], parent=lane)

                atk_rigs.append({
                    "start": Vector((sx, sy, sz)),
                    "t_off": t_off,
                    "fa": fa,
                    "fh": fh,
                    "w_grp": w_grp,
                    "wh1": wh1, "wh2": wh2, "wb1": wb1, "wb2": wb2,
                    "w_brk": w_brk,
                    "h3o_1": h3o_p["H1"] * A_SCALE_AR3,
                    "h3o_2": h3o_p["H2"] * A_SCALE_AR3,
                    "h3o_3": h3o_p["H3"] * A_SCALE_AR3,
                    "h2o_1": h2o_p["H1"] * A_SCALE_AR3,
                    "h2o_2": h2o_p["H2"] * A_SCALE_AR3,
                    "hp_grp": hp_grp, "hp_sph": hp_sph, "hp_bdg": hp_bdg,
                    "b_from_w": b_from_w, "b_to_c": b_to_c,
                    "prev": {},
                })

            # Permanent CO2 & H2O products emerging smoothly at f_split without 1-frame snap!
            lift_v = co3_v + Vector((0.0, 0.0, 0.022))
            co2_prod = build_co2_linear(f"{prefix}_{w_tag}_ProdCO2", tuple(lift_v), mats, lane, A_SCALE_AR3)
            h2o_prod = build_h2o_bent(f"{prefix}_{w_tag}_ProdH2O", tuple(lift_v), mats, lane, A_SCALE_AR3)

            prev_c = {}
            rise_span = 76 if is_strong else 108
            for f in range(F_TRANS, FRAME_END + 1, 4):
                # Carbonate lift toward H2CO3 -> split
                if f < f_hco3:
                    c_pos = co3_v
                elif f < f_split:
                    u_lift = smoothstep((f - f_hco3) / max(1, f_split - f_hco3))
                    c_pos = co3_v.lerp(lift_v, u_lift)
                else:
                    c_pos = lift_v

                if f < f_split:
                    key_loc(carb_grp, f, tuple(c_pos))
                    # Smooth transition out at split (6 frames) rather than 1-frame blink
                    u_out = smoothstep(max(0.0, (f - (f_split - 6)) / 6.0)) if f >= f_split - 6 else 0.0
                    c_sc = max(0.001, 1.0 - u_out * 0.999)
                    key_scale(carb_grp, f, (c_sc, c_sc, c_sc))
                else:
                    key_scale(carb_grp, f, (0.001, 0.001, 0.001))

                # Brackets & resonance transition smoothly: [CO3]2- (F_TRANS..f_hco3) -> [HCO3]- (f_hco3..f_h2co3) -> neutral H2CO3
                u_to_1 = smoothstep((f - (f_hco3 - 6)) / 8.0) if f >= f_hco3 - 6 else 0.0
                u_to_0 = smoothstep((f - (f_h2co3 - 6)) / 8.0) if f >= f_h2co3 - 6 else 0.0
                sc_2m = max(0.001, 1.0 - u_to_1 * 0.999)
                sc_1m = max(0.001, min(u_to_1, 1.0 - u_to_0 * 0.999))
                key_scale(res_c, f, (sc_2m, sc_2m, sc_2m))
                key_scale(brk_2m, f, (sc_2m, sc_2m, sc_2m))
                key_scale(brk_1m, f, (sc_1m, sc_1m, sc_1m))

                # Keep internal carbonate bonds locked to O[0..2]
                for b_obj, o_pt, bk in [(b_o0, o_locs[0], "b0"), (b_o1, o_locs[1], "b1"), (b_o2, o_locs[2], "b2")]:
                    prev_c[bk] = key_dynamic_bond(b_obj, f, (0, 0, 0), o_pt, 1.0, prev_c.get(bk))

                # Animate each attacking [H3O]+ -> proton bridge -> residual H2O
                for r_i, ar in enumerate(atk_rigs):
                    fa, fh = ar["fa"], ar["fh"]
                    sign_x = -1.0 if r_i == 0 else 1.0
                    contact_w = c_pos + ar["t_off"] + Vector((sign_x * 2.1 * A_SCALE_AR3, 0.0, 0.0))
                    h_attach_target = c_pos + ar["t_off"] + Vector((sign_x * 0.88 * A_SCALE_AR3, 0.0, -0.35 * A_SCALE_AR3))

                    if f < fa:
                        ang = f * 0.045 + r_i * 2.0 + phase_seed
                        w_pos = ar["start"] + Vector((0.007 * math.cos(ang), 0.006 * math.sin(ang), 0.005 * math.sin(ang * 0.8)))
                        key_loc(ar["w_grp"], f, tuple(w_pos))
                        key_scale(ar["w_brk"], f, (1.0, 1.0, 1.0))
                        key_loc(ar["wh1"], f, tuple(ar["h3o_1"]))
                        key_loc(ar["wh2"], f, tuple(ar["h3o_2"]))
                        ar["prev"]["b1"] = key_dynamic_bond(ar["wb1"], f, (0, 0, 0), ar["h3o_1"], 1.0, ar["prev"].get("b1"))
                        ar["prev"]["b2"] = key_dynamic_bond(ar["wb2"], f, (0, 0, 0), ar["h3o_2"], 1.0, ar["prev"].get("b2"))

                        hp_w = w_pos + ar["h3o_3"]
                        key_loc(ar["hp_grp"], f, tuple(hp_w))
                        key_scale(ar["hp_sph"], f, (1.0, 1.0, 1.0))
                        key_scale(ar["hp_bdg"], f, (0.001, 0.001, 0.001))
                        ar["prev"]["fw"] = key_dynamic_bond(ar["b_from_w"], f, w_pos, hp_w, 1.0, ar["prev"].get("fw"))
                        ar["prev"]["tc"] = key_dynamic_bond(ar["b_to_c"], f, hp_w, c_pos + ar["t_off"], 0.001, ar["prev"].get("tc"))
                    elif f <= fh + 8:
                        # Approach + continuous proton transfer onto carbonate oxygen!
                        span_a = max(1, (fh - fa) * 0.55)
                        u_app = smoothstep(min(1.0, (f - fa) / span_a))
                        u_tr = max(0.0, min(1.0, (f - (fa + span_a * 0.7)) / max(1.0, (fh + 8) - (fa + span_a * 0.7))))
                        w_pos = ar["start"].lerp(contact_w, u_app)
                        key_loc(ar["w_grp"], f, tuple(w_pos))

                        p_rel = smoothstep(u_tr)
                        h1_l = ar["h3o_1"].lerp(ar["h2o_1"], p_rel)
                        h2_l = ar["h3o_2"].lerp(ar["h2o_2"], p_rel)
                        key_loc(ar["wh1"], f, tuple(h1_l))
                        key_loc(ar["wh2"], f, tuple(h2_l))
                        ar["prev"]["b1"] = key_dynamic_bond(ar["wb1"], f, (0, 0, 0), h1_l, 1.0, ar["prev"].get("b1"))
                        ar["prev"]["b2"] = key_dynamic_bond(ar["wb2"], f, (0, 0, 0), h2_l, 1.0, ar["prev"].get("b2"))

                        brk_w = max(0.001, 1.0 - smoothstep(u_tr * 1.4))
                        key_scale(ar["w_brk"], f, (brk_w, brk_w, brk_w))

                        hp_start = w_pos + ar["h3o_3"]
                        hp_w = hp_start.lerp(h_attach_target, smoothstep(u_tr))
                        # Smooth dip 3.0 -> 0.5 -> 3.0 on H while crossing
                        if 0.15 < u_tr < 0.85:
                            su = math.sin(math.pi * (u_tr - 0.15) / 0.70)
                            hsc = 1.0 - 0.833 * (su ** 1.3)
                            hbsc = su ** 0.85
                        else:
                            hsc = 1.0
                            hbsc = 0.001
                        if f >= f_split - 4:
                            # Fade out with carb_grp as H2CO3 splits
                            fade = max(0.001, 1.0 - smoothstep((f - (f_split - 4)) / 5.0) * 0.999)
                            hsc *= fade
                            hbsc = 0.001

                        key_loc(ar["hp_grp"], f, tuple(hp_w))
                        key_scale(ar["hp_sph"], f, (max(0.001, hsc), max(0.001, hsc), max(0.001, hsc)))
                        key_scale(ar["hp_bdg"], f, (max(0.001, hbsc), max(0.001, hbsc), max(0.001, hbsc)))

                        th_old = max(0.001, 1.0 - smoothstep(max(0.0, (u_tr - 0.20) / 0.45)))
                        th_new = 0.001 if u_tr < 0.15 else min(1.0, smoothstep((u_tr - 0.15) / 0.55))
                        if f >= f_split - 4:
                            th_new *= max(0.001, 1.0 - smoothstep((f - (f_split - 4)) / 5.0) * 0.999)
                        ar["prev"]["fw"] = key_dynamic_bond(ar["b_from_w"], f, w_pos, hp_w, th_old, ar["prev"].get("fw"))
                        ar["prev"]["tc"] = key_dynamic_bond(ar["b_to_c"], f, hp_w, c_pos + ar["t_off"], th_new, ar["prev"].get("tc"))
                    else:
                        # Residual H2O drifts smoothly back into solution while attached H stays inside carb_grp until f_split
                        u_back = smoothstep(min(1.0, (f - (fh + 8)) / 40.0))
                        w_pos = contact_w.lerp(ar["start"] * 0.85, u_back) + Vector((0.0, 0.005 * math.sin(f * 0.05), 0.0))
                        key_loc(ar["w_grp"], f, tuple(w_pos))
                        key_scale(ar["w_brk"], f, (0.001, 0.001, 0.001))
                        key_loc(ar["wh1"], f, tuple(ar["h2o_1"]))
                        key_loc(ar["wh2"], f, tuple(ar["h2o_2"]))
                        ar["prev"]["b1"] = key_dynamic_bond(ar["wb1"], f, (0, 0, 0), ar["h2o_1"], 1.0, ar["prev"].get("b1"))
                        ar["prev"]["b2"] = key_dynamic_bond(ar["wb2"], f, (0, 0, 0), ar["h2o_2"], 1.0, ar["prev"].get("b2"))

                        if f < f_split:
                            hp_w = h_attach_target
                            fade = max(0.001, 1.0 - smoothstep((f - (f_split - 6)) / 6.0) * 0.999) if f >= f_split - 6 else 1.0
                            key_loc(ar["hp_grp"], f, tuple(hp_w))
                            key_scale(ar["hp_sph"], f, (fade, fade, fade))
                            key_scale(ar["hp_bdg"], f, (0.001, 0.001, 0.001))
                            ar["prev"]["fw"] = key_dynamic_bond(ar["b_from_w"], f, w_pos, hp_w, 0.001, ar["prev"].get("fw"))
                            ar["prev"]["tc"] = key_dynamic_bond(ar["b_to_c"], f, hp_w, c_pos + ar["t_off"], fade, ar["prev"].get("tc"))
                        else:
                            key_scale(ar["hp_sph"], f, (0.001, 0.001, 0.001))
                            key_scale(ar["hp_bdg"], f, (0.001, 0.001, 0.001))
                            ar["prev"]["fw"] = key_dynamic_bond(ar["b_from_w"], f, w_pos, h_attach_target, 0.001, ar["prev"].get("fw"))
                            ar["prev"]["tc"] = key_dynamic_bond(ar["b_to_c"], f, h_attach_target, c_pos + ar["t_off"], 0.001, ar["prev"].get("tc"))

                # Product CO2 & H2O emerge smoothly over 6 frames at f_split
                if f < f_split - 6:
                    key_scale(co2_prod, f, (0.001, 0.001, 0.001))
                    key_scale(h2o_prod, f, (0.001, 0.001, 0.001))
                else:
                    u_in = smoothstep(min(1.0, (f - (f_split - 6)) / 8.0))
                    sc_p = max(0.001, u_in)
                    key_scale(co2_prod, f, (sc_p, sc_p, sc_p))
                    key_scale(h2o_prod, f, (sc_p, sc_p, sc_p))
                    u_rise = min(1.0, max(0.0, (f - f_split) / rise_span))
                    drift = max(0.0, (f - (f_split + rise_span)) / max(1, FRAME_END - f_split))
                    key_loc(co2_prod, f, (
                        lift_v.x + 0.010 + 0.012 * math.sin(u_rise * math.pi * 2.0 + phase_seed),
                        lift_v.y - 0.006 + 0.008 * math.cos(u_rise * math.pi * 1.5 + phase_seed),
                        lift_v.z + 0.200 * u_rise + 0.016 * drift,
                    ))
                    key_rot(co2_prod, f, (0.2 + u_rise * 0.5, 0.3 + u_rise * 0.7, 0.4 + u_rise * 1.0))
                    u_w = smoothstep(min(1.0, max(0.0, (f - f_split) / max(1, FRAME_END - f_split))))
                    sign_x = 1.0 if int(phase_seed) % 2 == 0 else -1.0
                    key_loc(h2o_prod, f, (
                        lift_v.x - 0.010 - 0.024 * u_w * sign_x,
                        lift_v.y + 0.008 + 0.018 * math.sin(u_w * math.pi + phase_seed),
                        min(0.200, lift_v.z + 0.042 * u_w),
                    ))
                    key_rot(h2o_prod, f, (u_w * 0.8, u_w * 1.1, u_w * 0.6))

            # Ca2+ hydrated by 3 ALREADY-VISIBLE H2O molecules swimming smoothly in from solution (O facing Ca2+!)
            ca_obj = build_ca2_ion(f"{prefix}_{w_tag}_Ca2", ca_pos, lane)
            hydr_dist = R_CA + atom_radius("O", A_SCALE_AR3) * 1.45
            hydr_waters = []
            for k, deg in enumerate((35.0, 155.0, 275.0)):
                rad = math.radians(deg)
                target_off = Vector((hydr_dist * math.cos(rad), 0.0, hydr_dist * math.sin(rad)))
                # Start swimming in solution above/beside the crystal
                start_w = Vector((ca_pos[0] + 0.060 * math.cos(rad), 0.040 * math.sin(rad + phase_seed), 0.140 + 0.026 * math.sin(rad)))
                hw = build_h2o_bent(f"{prefix}_{w_tag}_HydrH2O_{k}", tuple(start_w), mats, lane, A_SCALE_AR3 * 0.85, solvent=False)
                hydr_waters.append((hw, start_w, target_off, rad))

            for f in range(F_TRANS, FRAME_END + 1, 8):
                if f <= f_h2co3:
                    ca_curr = Vector(ca_pos)
                elif f <= f_split:
                    u_det = smoothstep((f - f_h2co3) / max(1, f_split - f_h2co3))
                    ca_curr = Vector(ca_pos).lerp(Vector((ca_pos[0] * 1.45, ca_pos[1] * 1.35, ca_pos[2] + 0.032)), u_det)
                else:
                    u = (f - f_split) / max(1, FRAME_END - f_split)
                    ang_ca = u * math.pi * 1.8 + phase_seed
                    ca_curr = Vector((
                        ca_pos[0] * 1.25 + 0.038 * math.sin(ang_ca),
                        ca_pos[1] * 1.15 + 0.024 * math.cos(ang_ca * 0.9),
                        min(0.200, ca_pos[2] + 0.034 + 0.046 * min(1.0, u * 1.3) + 0.008 * math.sin(ang_ca * 1.3)),
                    ))
                key_loc(ca_obj, f, tuple(ca_curr))

                # Hydrating H2O molecules swim from solution directly to surround Ca2+ with O facing Ca2+!
                u_sw = smoothstep(max(0.0, min(1.0, (f - f_hco3) / max(1, f_split - f_hco3))))
                for hw, sw_pos, t_off, rad in hydr_waters:
                    ang_f = f * 0.04 + rad + phase_seed
                    amb = Vector((0.006 * math.cos(ang_f), 0.005 * math.sin(ang_f), 0.004 * math.sin(ang_f * 0.8))) * (1.0 - u_sw)
                    w_pos = (sw_pos + amb).lerp(ca_curr + t_off, u_sw)
                    key_loc(hw, f, tuple(w_pos))
                    # Smoothly rotate so local +X points outward -> red O at local (0,0,0) faces Ca2+!
                    key_rot(hw, f, (0.25 * math.sin(ang_f) * (1.0 - u_sw), -rad, 0.25 * math.cos(ang_f) * (1.0 - u_sw)))

        # 4-unit 2-layer Calcite Ionic Crystal
        u1_co3, u1_ca = ( 0.020,  0.016, 0.050), ( 0.020, -0.016, 0.050)
        u2_co3, u2_ca = (-0.020, -0.016, 0.050), (-0.020,  0.016, 0.050)
        u3_co3, u3_ca = ( 0.020, -0.016, 0.023), ( 0.020,  0.016, 0.023)
        u4_co3, u4_ca = (-0.020,  0.016, 0.023), (-0.020, -0.016, 0.023)

        if is_strong:
            add_dissolution_wave("Wave1", u1_co3, u1_ca, [(-0.057, 0.034, 0.129), (0.075, 0.013, 0.123)], 130, 148, 164, 178, 0.0)
            add_dissolution_wave("Wave2", u2_co3, u2_ca, [(-0.081, -0.031, 0.115), (0.029, -0.052, 0.140)], 166, 186, 202, 216, 1.5)
            add_dissolution_wave("Wave3", u3_co3, u3_ca, [(0.081, -0.039, 0.151), (-0.013, -0.060, 0.158)], 212, 232, 248, 262, 3.0)
            add_dissolution_wave("Wave4", u4_co3, u4_ca, [(-0.086, 0.042, 0.158), (0.060, 0.049, 0.165)], 258, 278, 294, 308, 4.5)
        else:
            add_dissolution_wave("Wave1", u1_co3, u1_ca, [(-0.073, 0.034, 0.143), (0.083, 0.013, 0.140)], 148, 206, 248, 278, 0.8)
            for tag_s, c_pos, ca_p in [("U2", u2_co3, u2_ca), ("U3", u3_co3, u3_ca), ("U4", u4_co3, u4_ca)]:
                build_static_co3_ion(f"{prefix}_{tag_s}_IntactCO3", c_pos, lane)
                build_ca2_ion(f"{prefix}_{tag_s}_IntactCa", ca_p, lane)

            # AR 3B: strictly 4 intact CH3COOH molecules
            intact_spots = [
                (-0.094, -0.034, 0.105),
                ( 0.091,  0.031, 0.140),
                (-0.055,  0.049, 0.158),
                ( 0.075, -0.044, 0.098),
            ]
            for m_i, (mx, my, mz) in enumerate(intact_spots):
                mol = build_intact_ch3cooh_static(f"{prefix}_IntactCH3COOH_{m_i}", (mx, my, mz), mats, lane, A_SCALE_AR3)
                for f in range(F_TRANS, FRAME_END + 1, 20):
                    ang = f * 0.035 + m_i * 1.5
                    key_loc(mol, f, (mx + 0.010 * math.cos(ang), my + 0.008 * math.sin(ang), min(0.195, mz + 0.007 * math.sin(ang * 0.8))))
                    key_rot(mol, f, (ang * 0.28, ang * 0.22, ang * 0.36))

        if is_strong:
            anion_bases = [
                (-0.096, 0.039, 0.087), (0.094, -0.036, 0.098), (0.057, 0.052, 0.158), (-0.073, -0.052, 0.154),
                (0.005, 0.062, 0.108), (-0.099, -0.013, 0.136), (0.096, 0.018, 0.143), (-0.029, -0.065, 0.091),
            ]
        else:
            anion_bases = [(-0.070, 0.039, 0.111), (0.070, -0.034, 0.126)]
        for a_i, (bx, by, bz) in enumerate(anion_bases):
            an = (
                build_no3_resonance(f"{prefix}_FreeNO3_{a_i}", (bx, by, bz), mats, lane, A_SCALE_AR3, plane="XZ", with_bracket=True, badge_scale=0.72)
                if is_strong
                else build_ch3coo_resonance(f"{prefix}_FreeAc_{a_i}", (bx, by, bz), mats, lane, A_SCALE_AR3, with_bracket=True, badge_scale=0.72)
            )
            for f in range(F_TRANS, FRAME_END + 1, 20):
                ang = f * 0.045 + a_i * 1.3
                key_loc(an, f, (
                    bx + 0.014 * math.cos(ang),
                    by + 0.012 * math.sin(ang * 1.15),
                    min(0.195, max(0.075, bz + 0.010 * math.sin(ang * 0.85))),
                ))
                key_rot(an, f, (ang * 0.22, ang * 0.18, ang * 0.30))

    if mode == "hno3":
        build_molecular_reaction_lane("HNO3", 0.0, is_strong=True)
    elif mode == "ch3cooh":
        build_molecular_reaction_lane("CH3COOH", 0.0, is_strong=False)
    else:
        build_molecular_reaction_lane("HNO3", -0.165, is_strong=True)
        build_molecular_reaction_lane("CH3COOH", 0.165, is_strong=False)

    export_both(base_name)


if __name__ == "__main__":
    if "--ar1-only" in sys.argv:
        _build_ar1_scene("hno3", "ar1_hno3", switch_on=True)
        _build_ar1_scene("hno3", "ar1_hno3_off", switch_on=False)
        _build_ar1_scene("ch3cooh", "ar1_ch3cooh", switch_on=True)
        _build_ar1_scene("ch3cooh", "ar1_ch3cooh_off", switch_on=False)
        _build_ar1_scene("both", "ar1_acid_dissociation", switch_on=True)
        _build_ar1_scene("both", "ar1_acid_dissociation_off", switch_on=False)
    elif "--ar2-only" in sys.argv:
        _build_bronsted_proton_transfer("hno3", "ar2_bronsted_lowry")
        _build_bronsted_proton_transfer("ch3cooh", "ar2_ch3cooh")
    elif "--ar3-only" in sys.argv:
        _build_ar3_scene("hno3", "ar3_hno3")
        _build_ar3_scene("ch3cooh", "ar3_ch3cooh")
        _build_ar3_scene("both", "ar3_caco3_reaction")
    else:
        _build_ar1_scene("hno3", "ar1_hno3", switch_on=True)
        _build_ar1_scene("hno3", "ar1_hno3_off", switch_on=False)
        _build_ar1_scene("ch3cooh", "ar1_ch3cooh", switch_on=True)
        _build_ar1_scene("ch3cooh", "ar1_ch3cooh_off", switch_on=False)
        _build_ar1_scene("both", "ar1_acid_dissociation", switch_on=True)
        _build_ar1_scene("both", "ar1_acid_dissociation_off", switch_on=False)
        _build_bronsted_proton_transfer("hno3", "ar2_bronsted_lowry")
        _build_bronsted_proton_transfer("ch3cooh", "ar2_ch3cooh")
        _build_ar3_scene("hno3", "ar3_hno3")
        _build_ar3_scene("ch3cooh", "ar3_ch3cooh")
        _build_ar3_scene("both", "ar3_caco3_reaction")
        print("CHEMAR V2.2: ALL AR1 (6), AR2 (2), AR3 (3) CONTINUOUS RIGS EXPORTED SUCCESSFULLY.")

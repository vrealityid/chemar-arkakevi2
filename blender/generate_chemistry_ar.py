"""ChemAR v2.1 — Client-Revised & Scientifically Audited Blender Generator for AR 1, AR 2, and AR 3.

Key Revisions Implemented:
- Unified diameter ratios (H_cov = 3.0 cm): H+ = 0.5, H = 3.0, O = 6.4, N = 6.9, C = 7.4, Ca2+ = 9.7, Na+ = 9.9.
- ZERO orange H atoms anywhere: all H atoms are white; momentary H+ during transfer shrinks to 0.5 + '+' badge.
- Matte silver-grey doff Ca2+ (with '2+' badge); 3D square brackets [ ... ] + single charge badge on all polyatomic ions
  ([H3O]+, [NO3]-, [CH3COO]-, [CO3]2-, [HCO3]-). Neutral molecules have no brackets or badges.
- AR 1: H+ never stands alone (always forms [H3O]+ via 4-step H2O approach -> contact -> release -> separate);
  3D circuit switch with OFF (evenly dispersed, proton transfer occurs, bulb OFF) and ON (electrode migration + bulb ON).
- AR 2A & 2B: Right-side H2O approaches acid (H stays covalently bonded until O of H2O touches H -> momentary 0.5 H+ ->
  [H3O]+ + [NO3]- / [CH3COO]-). AR 2B animates the same contact-first mechanism in both directions (<=>).
- AR 3A & 3B: [H3O]+ attacks [CO3]2- sequentially ([CO3]2- -> [HCO3]- -> H2CO3 -> CO2(g) + H2O);
  Ca2+ is hydrated & carried away by H2O with red O atoms facing Ca2+; AR 3B displays 4 intact CH3COOH molecules.

Run headlessly with Blender 5.2+:
  blender -b --python blender/generate_chemistry_ar.py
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
    patch_usdz_transparency,
)

ROOT_DIR = os.path.dirname(SCRIPT_DIR)
OUT_DIR = os.path.join(ROOT_DIR, "public", "models")
os.makedirs(OUT_DIR, exist_ok=True)

FPS = SIM_FPS


# ---------------------------------------------------------------------------
# Exact Literature / RDKit MMFF94s Reference Geometries (in Angstroms)
# ---------------------------------------------------------------------------
def coords_h2o_ang():
    """H2O: O-H = 0.958 A, H-O-H = 104.5 deg (bent, XZ plane facing +X)."""
    d = 0.958
    half = math.radians(104.5 * 0.5)
    return {
        "O": Vector((0.0, 0.0, 0.0)),
        "H1": Vector((d * math.cos(half), 0.0, d * math.sin(half))),
        "H2": Vector((d * math.cos(half), 0.0, -d * math.sin(half))),
    }


def coords_h3o_ang():
    """H3O+: O-H = 0.976 A, H-O-H = 113.0 deg (trigonal pyramidal, C3v)."""
    d = 0.976
    cos_113 = math.cos(math.radians(113.0))
    cos_beta = math.sqrt((cos_113 + 0.5) / 1.5)
    sin_beta = math.sqrt(1.0 - cos_beta * cos_beta)
    pts = [
        Vector((d * sin_beta * math.cos(math.radians(phi)), d * cos_beta, d * sin_beta * math.sin(math.radians(phi))))
        for phi in (60.0, 300.0, 180.0)
    ]
    return {"O": Vector((0.0, 0.0, 0.0)), "H": pts}


def coords_hno3_ang():
    """HNO3 gas-phase experimental diffraction geometry."""
    o_oh = Vector((1.406, 0.0, 0.0))
    a_t = math.radians(115.0)
    o_t1 = Vector((1.211 * math.cos(a_t), 0.0, 1.211 * math.sin(a_t)))
    o_t2 = Vector((1.211 * math.cos(-a_t), 0.0, 1.211 * math.sin(-a_t)))
    a_h = math.radians(180.0 - 102.2)
    h_acid = o_oh + Vector((0.964 * math.cos(a_h), 0.0, 0.964 * math.sin(a_h)))
    return {"N": Vector((0.0, 0.0, 0.0)), "O_oh": o_oh, "O_t1": o_t1, "O_t2": o_t2, "H": h_acid}


def coords_no3_ang():
    """NO3- symmetric D3h trigonal planar: N-O = 1.240 A, O-N-O = 120.0 deg."""
    d = 1.240
    return {
        "N": Vector((0.0, 0.0, 0.0)),
        "O": [Vector((d * math.cos(math.radians(a)), 0.0, d * math.sin(math.radians(a)))) for a in (0.0, 120.0, 240.0)],
    }


def coords_ch3cooh_ang():
    """CH3COOH exact RDKit MMFF94s geometry (PubChem CID 176)."""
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
    """CH3COO- symmetric C2v carboxylate resonance: C-O = 1.260 A, O-C-O = 124.0 deg."""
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
    """CO3^2- symmetric D3h trigonal planar (XZ plane upright for clear viewing): C-O = 1.284 A, 120 deg."""
    d = 1.284
    return {
        "C": Vector((0.0, 0.0, 0.0)),
        "O": [Vector((d * math.cos(math.radians(a)), 0.0, d * math.sin(math.radians(a)))) for a in (90.0, 210.0, 330.0)],
    }


def coords_co2_ang():
    """CO2 linear 180 deg: C=O = 1.163 A."""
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


def add_bond(name: str, p1, p2, radius: float, mat, parent):
    v1, v2 = Vector(p1), Vector(p2)
    diff = v2 - v1
    dist = diff.length
    if dist < 1e-6:
        return None
    mid = (v1 + v2) * 0.5
    rot = diff.to_track_quat("Z", "Y").to_euler()
    return add_cylinder(name, radius, dist, tuple(mid), mat, parent=parent, vertices=10, rotation=tuple(rot))


def add_double_bond(name: str, p1, p2, radius: float, offset: float, mat, parent, normal_hint=None):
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
        # Client-revised CPK palette (ZERO orange H; matte silver doff Ca2+)
        "H": make_material("Atom_H", MOLYMOD["H_cov"], roughness=0.25),
        "H_plus": make_material("Ion_H_Plus", MOLYMOD["H_plus"], roughness=0.20, emission=(0.96, 0.98, 1.0), emission_strength=0.45),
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
# Reusable Molecular & Ion Builders (With 3D Brackets & Charge Badges!)
# ---------------------------------------------------------------------------
def build_h2o_bent(prefix: str, loc, mats: dict, parent, ang_scale: float, solvent: bool = False):
    """Neutral H2O (104.5 deg, O at origin, H1/H2 pointing toward +X). No brackets/badges."""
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


def build_h3o_ion(prefix: str, loc, mats: dict, parent, ang_scale: float, with_bracket: bool = True, badge_scale: float = 1.0):
    """[H3O]+ ion: red O + 3 WHITE H (3.0 ratio) + 3D square brackets [ ] + '+' badge."""
    g = add_empty(prefix, loc, parent=parent)
    pts = coords_h3o_ang()
    r_o = atom_radius("O", ang_scale)
    r_h = atom_radius("H", ang_scale)
    r_b = 0.11 * ang_scale
    add_sphere(f"{prefix}_O", r_o, (0.0, 0.0, 0.0), mats["O"], parent=g, segments=12, rings=8)
    for k, hp in enumerate(pts["H"]):
        p = tuple(hp * ang_scale)
        add_sphere(f"{prefix}_H{k+1}", r_h, p, mats["H"], parent=g, segments=10, rings=6)
        add_bond(f"{prefix}_B{k+1}", (0.0, 0.0, 0.0), p, r_b, mats["bond"], parent=g)
    if with_bracket:
        add_ion_bracket_3d(
            bpy,
            f"{prefix}_Brk",
            half_w=1.35 * ang_scale,
            half_h=1.22 * ang_scale,
            charge_str="+",
            bracket_mat=mats["bracket_dark"],
            badge_bg_mat=mats["badge_bg"],
            badge_fg_mat=mats["badge_fg"],
            parent=g,
            badge_scale=badge_scale,
        )
    return g


def build_momentary_h_plus(prefix: str, loc, mats: dict, parent, ang_scale: float, badge_scale: float = 1.0):
    """Momentary H+ proton (0.5 white sphere + '+' badge) shown strictly at the release midpoint."""
    g = add_empty(prefix, loc, parent=parent)
    r_hp = atom_radius("H_plus", ang_scale)
    add_sphere(f"{prefix}_Sphere", r_hp, (0.0, 0.0, 0.0), mats["H_plus"], parent=g, segments=10, rings=6)
    add_monoatomic_badge_3d(
        bpy,
        f"{prefix}_Badge",
        sphere_r=max(r_hp * 2.2, 0.25 * ang_scale),
        charge_str="+",
        badge_bg_mat=mats["badge_bg"],
        badge_fg_mat=mats["badge_fg"],
        parent=g,
        badge_scale=badge_scale,
    )
    return g


def build_co2_linear(prefix: str, loc, mats: dict, parent, ang_scale: float):
    """Neutral CO2 linear 180 deg. No brackets/badges."""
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
    """[NO3]- symmetric D3h trigonal planar + 3D square brackets [ ] + '-' badge."""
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
            bpy,
            f"{prefix}_Brk",
            half_w=1.80 * ang_scale,
            half_h=1.65 * ang_scale,
            charge_str="-",
            bracket_mat=mats["bracket_dark"],
            badge_bg_mat=mats["badge_bg"],
            badge_fg_mat=mats["badge_fg"],
            parent=g,
            plane=plane,
            badge_scale=badge_scale,
        )
    return g


def build_ch3coo_resonance(prefix: str, loc, mats: dict, parent, ang_scale: float, with_bracket: bool = True, badge_scale: float = 1.0):
    """[CH3COO]- symmetric carboxylate resonance + 3D square brackets [ ] + '-' badge."""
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
        f"{prefix}_Res",
        0.52 * ang_scale,
        0.05 * ang_scale,
        mats["resonance"],
        g,
        location=(0.45 * ang_scale, 0.0, 0.0),
        rotation=(math.pi * 0.5, 0.0, 0.0),
    )
    if with_bracket:
        add_ion_bracket_3d(
            bpy,
            f"{prefix}_Brk",
            half_w=2.15 * ang_scale,
            half_h=1.62 * ang_scale,
            charge_str="-",
            bracket_mat=mats["bracket_dark"],
            badge_bg_mat=mats["badge_bg"],
            badge_fg_mat=mats["badge_fg"],
            parent=g,
            center=(-0.35 * ang_scale, 0.0, 0.0),
            badge_scale=badge_scale,
        )
    return g


def build_intact_hno3_static(prefix: str, loc, mats: dict, parent, ang_scale: float, include_h: bool = True):
    """Neutral intact HNO3 molecule (no brackets, no charge badge)."""
    g = add_empty(prefix, loc, parent=parent)
    pts = coords_hno3_ang()
    r_n = atom_radius("N", ang_scale)
    r_o = atom_radius("O", ang_scale)
    r_h = atom_radius("H", ang_scale)
    r_b = 0.11 * ang_scale
    o_oh = tuple(pts["O_oh"] * ang_scale)
    o_t1 = tuple(pts["O_t1"] * ang_scale)
    o_t2 = tuple(pts["O_t2"] * ang_scale)
    h_pos = tuple(pts["H"] * ang_scale)
    add_sphere(f"{prefix}_N", r_n, (0.0, 0.0, 0.0), mats["N"], parent=g, segments=12, rings=8)
    add_sphere(f"{prefix}_Ooh", r_o, o_oh, mats["O"], parent=g, segments=12, rings=8)
    add_sphere(f"{prefix}_Ot1", r_o, o_t1, mats["O"], parent=g, segments=12, rings=8)
    add_sphere(f"{prefix}_Ot2", r_o, o_t2, mats["O"], parent=g, segments=12, rings=8)
    add_bond(f"{prefix}_NOoh", (0.0, 0.0, 0.0), o_oh, r_b, mats["bond"], parent=g)
    add_double_bond(f"{prefix}_NOt1", (0.0, 0.0, 0.0), o_t1, 0.072 * ang_scale, 0.09 * ang_scale, mats["bond_double"], g, normal_hint=(0, 1, 0))
    add_bond(f"{prefix}_NOt2", (0.0, 0.0, 0.0), o_t2, r_b, mats["bond"], parent=g)
    oh_bond = add_bond(f"{prefix}_OH", o_oh, h_pos, r_b * 0.9, mats["bond"], parent=g)
    if include_h:
        add_sphere(f"{prefix}_H", r_h, h_pos, mats["H"], parent=g, segments=10, rings=6)
    return g, oh_bond


def build_intact_ch3cooh_static(prefix: str, loc, mats: dict, parent, ang_scale: float, include_h: bool = True):
    """Neutral intact CH3COOH molecule (no brackets, no charge badge)."""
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
    oh_bond = add_bond(f"{prefix}_OH", o_hyd, h_ac, r_b * 0.9, mats["bond"], parent=g)
    if include_h:
        add_sphere(f"{prefix}_Hacid", r_h, h_ac, mats["H"], parent=g, segments=8, rings=6)
    return g, oh_bond


def create_ar1_acid_water_pair(idx: int, prefix: str, is_strong: bool, loc, mats: dict, parent, ang_scale: float):
    """Build an acid + partner H2O pair for AR 1 supporting 4-step contact-first transfer into [H3O]+ + anion."""
    root = add_empty(f"{prefix}_Pair_{idx}", loc, parent=parent)
    if is_strong:
        pts = coords_hno3_ang()
        h_local = pts["H"] * ang_scale
        intact, _ = build_intact_hno3_static(f"{prefix}_Intact_{idx}", (0.0, 0.0, 0.0), mats, root, ang_scale, include_h=True)
        anion = build_no3_resonance(f"{prefix}_NO3_{idx}", (0.0, 0.0, 0.0), mats, root, ang_scale, plane="XZ", with_bracket=True, badge_scale=0.85)
    else:
        pts = coords_ch3cooh_ang()
        h_local = pts["H_acid"] * ang_scale
        intact, _ = build_intact_ch3cooh_static(f"{prefix}_Intact_{idx}", (0.0, 0.0, 0.0), mats, root, ang_scale, include_h=True)
        anion = build_ch3coo_resonance(f"{prefix}_Acetate_{idx}", (0.0, 0.0, 0.0), mats, root, ang_scale, with_bracket=True, badge_scale=0.85)

    # Partner H2O positioned to the right (+X) with red O facing left toward acidic H
    wat_rest = h_local + Vector((2.65 * ang_scale, 0.0, 0.0))
    wat_contact = h_local + Vector((1.05 * ang_scale, 0.0, 0.0))
    partner_h2o = build_h2o_bent(f"{prefix}_PartnerH2O_{idx}", tuple(wat_rest), mats, root, ang_scale, solvent=False)

    # Forming bridge bond between H and H2O oxygen during contact ("menempel dulu")
    forming_bond = add_bond(
        f"{prefix}_FormBond_{idx}",
        tuple(h_local),
        tuple(wat_contact),
        0.095 * ang_scale,
        mats["bond"],
        parent=root,
    )
    forming_bond.scale = (0.001, 0.001, 0.001)

    # Momentary H+ (0.5 white + '+') shown briefly at the release midpoint
    h_mid = (h_local + wat_contact) * 0.5
    h_plus = build_momentary_h_plus(f"{prefix}_HPlus_{idx}", tuple(h_mid), mats, root, ang_scale, badge_scale=0.75)
    h_plus.scale = (0.001, 0.001, 0.001)

    # Hydronium ion [H3O]+ (3 white H + 3D bracket + '+') — NEVER bare H+!
    h3o_ion = build_h3o_ion(f"{prefix}_H3O_{idx}", tuple(wat_contact), mats, root, ang_scale, with_bracket=True, badge_scale=0.85)
    h3o_ion.scale = (0.001, 0.001, 0.001)

    return root, intact, partner_h2o, forming_bond, h_plus, anion, h3o_ion, tuple(wat_rest), tuple(wat_contact)


# ---------------------------------------------------------------------------
# SCENE 1: AR1 Strong & Weak Acid Ionization + Electrolyte Switch (OFF / ON)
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
    A_SCALE_AR1 = 0.0086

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

        # Left wire + battery -> bulb socket -> right wire with physical 3D switch!
        add_cylinder(f"{prefix}_WireTopL", 0.002, elec_dx + 0.004, (cx - elec_dx * 0.5, 0.0, base_z + 0.243), mats["wire"], parent=root, rotation=(0.0, math.pi * 0.5, 0.0))
        add_cylinder(f"{prefix}_WireTopR1", 0.002, 0.028, (cx + 0.014, 0.0, base_z + 0.243), mats["wire"], parent=root, rotation=(0.0, math.pi * 0.5, 0.0))
        add_cylinder(f"{prefix}_WireTopR2", 0.002, 0.022, (cx + 0.065, 0.0, base_z + 0.243), mats["wire"], parent=root, rotation=(0.0, math.pi * 0.5, 0.0))

        # Physical 3D Knife Switch on top-right circuit wire (x = cx + 0.041)
        sw_x = cx + 0.041
        sw_z = base_z + 0.243
        add_box(f"{prefix}_SwitchBase", (0.032, 0.012, 0.006), (sw_x, 0.0, sw_z - 0.003), mats["switch_base"], parent=root)
        add_cylinder(f"{prefix}_SwitchPostL", 0.0032, 0.008, (sw_x - 0.012, 0.0, sw_z + 0.002), mats["stand_metal"], parent=root)
        add_cylinder(f"{prefix}_SwitchPostR", 0.0032, 0.008, (sw_x + 0.012, 0.0, sw_z + 0.002), mats["stand_metal"], parent=root)
        sw_pivot = add_empty(f"{prefix}_SwitchPivot", (sw_x - 0.012, 0.0, sw_z + 0.004), parent=root)
        lever_mat = mats["switch_on"] if switch_on else mats["switch_off"]
        add_box(f"{prefix}_SwitchLever", (0.026, 0.004, 0.004), (0.013, 0.0, 0.0), lever_mat, parent=sw_pivot)
        add_sphere(f"{prefix}_SwitchKnob", 0.0045, (0.026, 0.0, 0.003), lever_mat, parent=sw_pivot, segments=10, rings=6)
        # Closed (0 deg) when ON, Open (+42 deg around Y) when OFF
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
            key_scale(glow, f_ev - 1, (prev_s, prev_s, prev_s))
            key_scale(halo, f_ev - 1, (prev_s, prev_s, prev_s))
            key_scale(glow, f_ev, (curr_s, curr_s, curr_s))
            key_scale(halo, f_ev, (curr_s, curr_s, curr_s))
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
            for f in range(0, FRAME_END_AR1 + 1, 48):
                dx = rng.uniform(-0.005, 0.005)
                dy = rng.uniform(-0.005, 0.005)
                dz = rng.uniform(-0.004, 0.004)
                key_loc(w_root, f, (wx + dx, wy + dy, max(base_z + 0.022, min(base_z + 0.130, wz + dz))))
                key_rot(w_root, f, (rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35)))

    def key_contact_transfer(intact, partner_h2o, forming_bond, h_plus, anion, h3o_ion, wat_rest, wat_contact, f_ion: int, forward: bool = True):
        """4-step contact-first proton transfer: H2O approaches -> touches H -> momentary 0.5 H+ -> [H3O]+ + anion."""
        if forward:
            f_app = max(2, f_ion - 14)
            f_touch = max(4, f_ion - 5)
            f_rel = f_ion - 2
            # Before approach: intact + partner_h2o at rest
            key_loc(partner_h2o, f_app, wat_rest)
            key_loc(partner_h2o, f_touch, wat_contact)
            key_loc(partner_h2o, f_rel, wat_contact)

            key_scale(forming_bond, f_touch - 1, (0.001, 0.001, 0.001))
            key_scale(forming_bond, f_touch + 1, (1.0, 1.0, 1.0))
            key_scale(forming_bond, f_rel, (0.001, 0.001, 0.001))

            key_scale(intact, f_rel - 1, (1.0, 1.0, 1.0))
            key_scale(intact, f_rel, (0.001, 0.001, 0.001))
            key_scale(partner_h2o, f_rel - 1, (1.0, 1.0, 1.0))
            key_scale(partner_h2o, f_rel, (0.001, 0.001, 0.001))

            # Momentary H+ (0.5 white + '+') for 2 frames before [H3O]+ locks in
            key_scale(h_plus, f_rel - 1, (0.001, 0.001, 0.001))
            key_scale(h_plus, f_rel, (1.0, 1.0, 1.0))
            key_scale(h_plus, f_ion, (1.0, 1.0, 1.0))
            key_scale(h_plus, f_ion + 1, (0.001, 0.001, 0.001))

            key_scale(anion, f_rel - 1, (0.001, 0.001, 0.001))
            key_scale(anion, f_rel, (1.0, 1.0, 1.0))
            key_scale(h3o_ion, f_ion, (0.001, 0.001, 0.001))
            key_scale(h3o_ion, f_ion + 1, (1.0, 1.0, 1.0))
        else:
            # Reverse recombination (CH3COO- + H3O+ -> CH3COOH + H2O)
            f_touch = f_ion - 4
            key_scale(h3o_ion, f_touch, (1.0, 1.0, 1.0))
            key_scale(h3o_ion, f_touch + 1, (0.001, 0.001, 0.001))
            key_scale(h_plus, f_touch, (0.001, 0.001, 0.001))
            key_scale(h_plus, f_touch + 1, (1.0, 1.0, 1.0))
            key_scale(h_plus, f_ion - 1, (1.0, 1.0, 1.0))
            key_scale(h_plus, f_ion, (0.001, 0.001, 0.001))
            key_scale(anion, f_ion - 1, (1.0, 1.0, 1.0))
            key_scale(anion, f_ion, (0.001, 0.001, 0.001))
            key_scale(intact, f_ion - 1, (0.001, 0.001, 0.001))
            key_scale(intact, f_ion, (1.0, 1.0, 1.0))
            key_scale(partner_h2o, f_ion - 1, (0.001, 0.001, 0.001))
            key_scale(partner_h2o, f_ion, (1.0, 1.0, 1.0))
            key_loc(partner_h2o, f_ion, wat_contact)
            key_loc(partner_h2o, min(FRAME_END_AR1, f_ion + 12), wat_rest)

    # 8 well-spaced molecules per beaker (cleanly readable with 3D brackets & [H3O]+)
    spaced_offsets = [
        (-0.036, -0.038, 0.034), ( 0.022, -0.042, 0.048),
        (-0.040,  0.032, 0.060), ( 0.034,  0.030, 0.066),
        (-0.026, -0.008, 0.092), ( 0.028, -0.016, 0.098),
        (-0.016,  0.036, 0.114), ( 0.018,  0.014, 0.122),
    ]
    elec_spread_yz = [
        (-0.036, -0.006), (-0.016, 0.008), (0.024, -0.006), (0.038, 0.005),
        (-0.026, 0.010), (0.012, -0.010), (-0.012, -0.004), (0.022, 0.006),
    ]
    ION_GAP = 12
    SEP_FRAMES = 20

    if mode in ("hno3", "both"):
        cx_h = -0.155 if is_both else 0.0
        f_ion_base = 80 if is_both else 52
        strong_events = [(f_ion_base + i * ION_GAP, i + 1) for i in range(8)]
        build_electrolyte_rig("Strong", cx_h, True, f_ion_base, strong_events)
        add_background_waters("Strong", cx_h, seed_base=401)

        for i, (dx, dy, dz) in enumerate(spaced_offsets):
            rng = random.Random(100 + i)
            rest_loc = (cx_h + dx, dy, base_z + dz)
            mol_root, intact, p_h2o, f_bond, h_plus, no3_ion, h3o_ion, wat_rest, wat_contact = create_ar1_acid_water_pair(
                i, "Strong", True, rest_loc, mats, root, A_SCALE_AR1
            )
            # Evenly dispersed gentle Brownian drift from start
            key_loc(mol_root, 0, rest_loc)
            for f in range(24, FRAME_END_AR1 + 1, 32):
                key_loc(mol_root, f, (
                    rest_loc[0] + math.sin(f * 0.045 + i) * 0.005,
                    rest_loc[1] + math.cos(f * 0.040 + i) * 0.005,
                    rest_loc[2] + math.sin(f * 0.035 + i * 1.2) * 0.003,
                ))

            # Initial neutral state at frame 0
            key_scale(intact, 0, (1.0, 1.0, 1.0))
            key_scale(p_h2o, 0, (1.0, 1.0, 1.0))
            key_loc(p_h2o, 0, wat_rest)
            key_scale(f_bond, 0, (0.001, 0.001, 0.001))
            key_scale(h_plus, 0, (0.001, 0.001, 0.001))
            key_scale(no3_ion, 0, (0.001, 0.001, 0.001))
            key_scale(h3o_ion, 0, (0.001, 0.001, 0.001))

            t_ion = f_ion_base + i * ION_GAP
            key_contact_transfer(intact, p_h2o, f_bond, h_plus, no3_ion, h3o_ion, wat_rest, wat_contact, t_ion, forward=True)
            key_loc(no3_ion, 0, (0.0, 0.0, 0.0))
            key_loc(no3_ion, t_ion, (0.0, 0.0, 0.0))
            key_loc(h3o_ion, 0, wat_contact)
            key_loc(h3o_ion, t_ion + 1, wat_contact)

            if switch_on:
                # Switch ON: [NO3]- migrates toward left (+), [H3O]+ migrates toward right (-)
                target_y, target_dz = elec_spread_yz[i]
                no3_elec_x = -0.054 + (i % 3) * 0.006 - dx
                h3o_elec_x = 0.052 - (i % 3) * 0.006 - dx
                no3_local_y = target_y - dy
                h3o_local_y = -target_y - dy
                f_mig_start = t_ion + SEP_FRAMES
                f_mig_span = (300 if is_both else 230)
                for f in range(f_mig_start, FRAME_END_AR1 + 1, 24):
                    u = min(1.0, max(0.0, (f - f_mig_start) / max(24, f_mig_span - f_mig_start)))
                    wave_y = math.sin(f * 0.08 + i * 1.1) * 0.008
                    wave_z = math.cos(f * 0.065 + i * 0.9) * 0.006
                    key_loc(no3_ion, f, (no3_elec_x * u + math.sin(f * 0.05 + i) * 0.004, no3_local_y * u + wave_y, target_dz * u + wave_z))
                    key_loc(h3o_ion, f, (wat_contact[0] + (h3o_elec_x - wat_contact[0]) * u + math.cos(f * 0.05 + i) * 0.004, h3o_local_y * u - wave_y, -target_dz * u - wave_z))
            else:
                # Switch OFF: ions stay evenly dispersed in solution with random Brownian motion (NO electrode pull!)
                for f in range(t_ion + SEP_FRAMES, FRAME_END_AR1 + 1, 24):
                    ang = f * 0.055 + i * 1.7
                    key_loc(no3_ion, f, (-0.012 + 0.012 * math.cos(ang), 0.011 * math.sin(ang * 1.1), 0.008 * math.sin(ang * 0.8)))
                    key_loc(h3o_ion, f, (wat_contact[0] + 0.012 + 0.012 * math.sin(ang), -0.011 * math.cos(ang * 0.9), -0.008 * math.cos(ang * 0.7)))

    if mode in ("ch3cooh", "both"):
        cx_w = 0.155 if is_both else 0.0
        if is_both:
            weak_events = [(392, 1), (392 + ION_GAP, 2), (496, 1), (540, 2), (596, 1), (632, 2)]
            ev_map = {1: (392, 496, 632), 4: (392 + ION_GAP, 596, None), 6: (540, None, None)}
        else:
            weak_events = [(56, 1), (56 + ION_GAP, 2), (176, 1), (224, 2), (288, 1), (324, 2)]
            ev_map = {1: (56, 176, 324), 4: (56 + ION_GAP, 288, None), 6: (224, None, None)}

        build_electrolyte_rig("Weak", cx_w, False, weak_events[0][0], weak_events)
        add_background_waters("Weak", cx_w, seed_base=501)

        for i, (dx, dy, dz) in enumerate(spaced_offsets):
            rng = random.Random(200 + i)
            rest_loc = (cx_w + dx, dy, base_z + dz)
            mol_root, intact, p_h2o, f_bond, h_plus, acetate, h3o_ion, wat_rest, wat_contact = create_ar1_acid_water_pair(
                i, "Weak", False, rest_loc, mats, root, A_SCALE_AR1
            )
            key_loc(mol_root, 0, rest_loc)
            for f in range(24, FRAME_END_AR1 + 1, 28):
                key_loc(mol_root, f, (
                    rest_loc[0] + math.sin(f * 0.05 + i) * 0.006,
                    rest_loc[1] + math.cos(f * 0.045 + i) * 0.006,
                    rest_loc[2] + math.sin(f * 0.038 + i * 1.3) * 0.004,
                ))

            key_scale(intact, 0, (1.0, 1.0, 1.0))
            key_scale(p_h2o, 0, (1.0, 1.0, 1.0))
            key_loc(p_h2o, 0, wat_rest)
            key_scale(f_bond, 0, (0.001, 0.001, 0.001))
            key_scale(h_plus, 0, (0.001, 0.001, 0.001))
            key_scale(acetate, 0, (0.001, 0.001, 0.001))
            key_scale(h3o_ion, 0, (0.001, 0.001, 0.001))
            key_loc(acetate, 0, (0.0, 0.0, 0.0))
            key_loc(h3o_ion, 0, wat_contact)

            # Intact non-ionizing molecules keep gentle Brownian motion of their nearby H2O
            if i not in ev_map:
                for f in range(32, FRAME_END_AR1 + 1, 40):
                    key_loc(p_h2o, f, (wat_rest[0] + rng.uniform(-0.004, 0.004), wat_rest[1] + rng.uniform(-0.004, 0.004), wat_rest[2] + rng.uniform(-0.003, 0.003)))
                continue

            ac_elec_x = -0.052 - dx
            h3o_elec_x = 0.050 - dx

            def drift_pair(f_start, f_end, phase, will_recombine: bool):
                span_frac = 0.30 if (will_recombine or not switch_on) else 0.95
                for f in range(f_start, f_end + 1, 16):
                    prog = (f - f_start) / max(1, f_end - f_start)
                    wy = math.sin(f * 0.08 + phase) * 0.008
                    wz = math.cos(f * 0.07 + phase) * 0.006
                    if switch_on:
                        key_loc(acetate, f, (ac_elec_x * span_frac * (0.55 + 0.45 * prog), wy, wz))
                        key_loc(h3o_ion, f, (wat_contact[0] + (h3o_elec_x - wat_contact[0]) * span_frac * (0.55 + 0.45 * prog), -wy, -wz))
                    else:
                        key_loc(acetate, f, (-0.010 + math.cos(f * 0.06 + phase) * 0.009, wy, wz))
                        key_loc(h3o_ion, f, (wat_contact[0] + 0.010 + math.sin(f * 0.06 + phase) * 0.009, -wy, -wz))

            f_on1, f_off1, f_on2 = ev_map[i]
            key_contact_transfer(intact, p_h2o, f_bond, h_plus, acetate, h3o_ion, wat_rest, wat_contact, f_on1, forward=True)
            key_loc(acetate, f_on1, (0.0, 0.0, 0.0))
            key_loc(h3o_ion, f_on1 + 1, wat_contact)
            if f_off1 is not None:
                drift_pair(f_on1 + SEP_FRAMES, f_off1 - 16, float(i), will_recombine=True)
                key_loc(acetate, f_off1 - 5, (0.0, 0.0, 0.0))
                key_loc(h3o_ion, f_off1 - 5, wat_contact)
                key_contact_transfer(intact, p_h2o, f_bond, h_plus, acetate, h3o_ion, wat_rest, wat_contact, f_off1, forward=False)
                if f_on2 is not None:
                    key_contact_transfer(intact, p_h2o, f_bond, h_plus, acetate, h3o_ion, wat_rest, wat_contact, f_on2, forward=True)
                    key_loc(acetate, f_on2, (0.0, 0.0, 0.0))
                    key_loc(h3o_ion, f_on2 + 1, wat_contact)
                    drift_pair(f_on2 + SEP_FRAMES, FRAME_END_AR1, float(i) + 0.5, will_recombine=False)
            else:
                drift_pair(f_on1 + SEP_FRAMES, FRAME_END_AR1, float(i), will_recombine=False)

    export_both(base_name)


# ---------------------------------------------------------------------------
# SCENE 2: AR2 Bronsted-Lowry Proton Transfer (Contact-First, White H, 3D Brackets)
# ---------------------------------------------------------------------------
def _build_bronsted_proton_transfer(mode: str, base_name: str) -> None:
    """Right-side H2O moves toward acid; H stays in O-H bond until O of H2O touches H -> 0.5 H+ -> [H3O]+."""
    FRAME_END = 384  # 24.0s @ 16fps
    reset_scene(FRAME_END)
    mats = build_common_mats()
    root = add_empty("AR2_Root", (0.0, 0.0, 0.0))

    A_SCALE = 0.028
    R_H = atom_radius("H", A_SCALE)
    R_O = atom_radius("O", A_SCALE)
    R_BOND = 0.11 * A_SCALE

    stage = make_material("StageDisc", (0.55, 0.80, 0.96, 0.16), roughness=0.2)
    add_cylinder("AqueousStage", 0.21, 0.006, (0.0, 0.0, 0.003), stage, parent=root, vertices=48)

    # Acid stays on the left while RIGHT-SIDE H2O moves toward it!
    acid_x_base = -0.055 if mode == "hno3" else -0.045
    acid_root = add_empty("HNO3_Group" if mode == "hno3" else "CH3COOH_Group", (acid_x_base, 0.0, 0.095), parent=root)

    if mode == "hno3":
        pts = coords_hno3_ang()
        o_donor = pts["O_oh"] * A_SCALE
        h_acid_local = pts["H"] * A_SCALE
        intact_sub, oh_bond = build_intact_hno3_static("BL_Acid_Intact", (0.0, 0.0, 0.0), mats, acid_root, A_SCALE, include_h=False)
        conj_sub = build_no3_resonance("BL_NO3_Res", (0.0, 0.0, 0.0), mats, acid_root, A_SCALE, plane="XZ", with_bracket=True)
    else:
        pts = coords_ch3cooh_ang()
        o_donor = pts["O_hyd"] * A_SCALE
        h_acid_local = pts["H_acid"] * A_SCALE
        intact_sub, oh_bond = build_intact_ch3cooh_static("BL_Acid_Intact", (0.0, 0.0, 0.0), mats, acid_root, A_SCALE, include_h=False)
        conj_sub = build_ch3coo_resonance("BL_Acetate_Res", (0.0, 0.0, 0.0), mats, acid_root, A_SCALE, with_bracket=True)

    # Exact world positions so right-side H2O makes REAL physical contact with H before bond breaks!
    h_world_contact = Vector((acid_x_base, 0.0, 0.095)) + h_acid_local
    h3o_pts = [p * A_SCALE for p in coords_h3o_ang()["H"]]
    # When H2O contacts H, H aligns with h3o_pts[2] (the -X proton site on H3O+)!
    wat_contact_pos = h_world_contact - h3o_pts[2]
    wat_start_pos = Vector((0.125, 0.0, 0.095))
    wat_sep_pos = Vector((0.112, 0.0, 0.095))

    wat_root = add_empty("H2O_Group", tuple(wat_start_pos), parent=root)
    h2o_sub = build_h2o_bent("BL_H2O_Geom", (0.0, 0.0, 0.0), mats, wat_root, A_SCALE, solvent=False)
    h3o_sub = build_h3o_ion("BL_H3O_Geom", (0.0, 0.0, 0.0), mats, wat_root, A_SCALE, with_bracket=True)

    # Forming bridge bond between H and water O during contact ("menempel dulu")
    forming_bond = add_bond("BL_Forming_OH", tuple(h_world_contact), tuple(wat_contact_pos), R_BOND * 0.9, mats["bond"], parent=root)

    # Single proton entity: white 3.0 covalent H (stays bonded until contact!) -> white 0.5 H+ with '+' badge briefly!
    proton = add_empty("Proton_Transfer", tuple(h_world_contact), parent=root)
    p_cov = add_sphere("BL_Proton_Cov", R_H, (0.0, 0.0, 0.0), mats["H"], parent=proton, segments=12, rings=8)
    p_ion = build_momentary_h_plus("BL_Proton_Ion", (0.0, 0.0, 0.0), mats, proton, A_SCALE, badge_scale=0.85)

    if mode == "hno3":
        # 0..108: Right H2O approaches HNO3 (H stays bonded on HNO3, neutral!)
        # 108..148: Contact ("menempel dulu"): O of H2O touches H; old bond thins, new bond thickens
        # 148..178: Release ("lepas"): old bond breaks, H shrinks to 0.5 white + '+' briefly, then locks into [H3O]+ (H back to 3.0!)
        # 178..384: [NO3]- and [H3O]+ separate gently
        key_loc(acid_root, 0, (acid_x_base, 0.0, 0.095))
        key_loc(acid_root, 180, (acid_x_base, 0.0, 0.095))
        key_loc(acid_root, 310, (-0.105, 0.0, 0.095))
        key_loc(acid_root, FRAME_END, (-0.105, 0.0, 0.095))
        key_rot(acid_root, 0, (0.0, 0.0, 0.0))
        key_rot(acid_root, 185, (0.0, 0.0, 0.0))
        key_rot(acid_root, FRAME_END, (0.14, 0.0, 0.38))

        key_loc(wat_root, 0, tuple(wat_start_pos))
        key_loc(wat_root, 108, tuple(wat_contact_pos))
        key_loc(wat_root, 180, tuple(wat_contact_pos))
        key_loc(wat_root, 310, tuple(wat_sep_pos))
        key_loc(wat_root, FRAME_END, tuple(wat_sep_pos))
        key_rot(wat_root, 0, (0.0, 0.0, 0.0))
        key_rot(wat_root, 185, (0.0, 0.0, 0.0))
        key_rot(wat_root, FRAME_END, (-0.14, 0.0, -0.38))

        # Old O-H bond stays solid until f=116, thins across 116..148, vanishes at 149
        key_scale(oh_bond, 0, (1.0, 1.0, 1.0))
        key_scale(oh_bond, 116, (1.0, 1.0, 1.0))
        key_scale(oh_bond, 148, (0.35, 0.35, 1.0))
        key_scale(oh_bond, 149, (0.001, 0.001, 0.001))

        # Forming H...O_water bond grows during contact (108..148)
        key_scale(forming_bond, 0, (0.001, 0.001, 0.001))
        key_scale(forming_bond, 107, (0.001, 0.001, 0.001))
        key_scale(forming_bond, 120, (0.45, 0.45, 1.0))
        key_scale(forming_bond, 148, (1.0, 1.0, 1.0))
        key_scale(forming_bond, 178, (1.0, 1.0, 1.0))
        key_scale(forming_bond, 179, (0.001, 0.001, 0.001))
        key_scale(forming_bond, FRAME_END, (0.001, 0.001, 0.001))

        # Acid neutral intact -> [NO3]- strictly at f=149 (release)
        key_scale(intact_sub, 0, (1.0, 1.0, 1.0)); key_scale(intact_sub, 148, (1.0, 1.0, 1.0)); key_scale(intact_sub, 149, (0.001, 0.001, 0.001)); key_scale(intact_sub, FRAME_END, (0.001, 0.001, 0.001))
        key_scale(conj_sub, 0, (0.001, 0.001, 0.001)); key_scale(conj_sub, 148, (0.001, 0.001, 0.001)); key_scale(conj_sub, 149, (1.0, 1.0, 1.0)); key_scale(conj_sub, FRAME_END, (1.0, 1.0, 1.0))

        # H2O -> [H3O]+ at f=179 (H returns to 3.0 white inside [H3O]+)
        key_scale(h2o_sub, 0, (1.0, 1.0, 1.0)); key_scale(h2o_sub, 178, (1.0, 1.0, 1.0)); key_scale(h2o_sub, 179, (0.001, 0.001, 0.001)); key_scale(h2o_sub, FRAME_END, (0.001, 0.001, 0.001))
        key_scale(h3o_sub, 0, (0.001, 0.001, 0.001)); key_scale(h3o_sub, 178, (0.001, 0.001, 0.001)); key_scale(h3o_sub, 179, (1.0, 1.0, 1.0)); key_scale(h3o_sub, FRAME_END, (1.0, 1.0, 1.0))

        # Proton stays strictly at bond contact (no flying across empty space!): shrinks 3.0->0.5 at 149..178
        key_loc(proton, 0, tuple(h_world_contact))
        key_loc(proton, 148, tuple(h_world_contact))
        key_loc(proton, 164, tuple(h_world_contact.lerp(wat_contact_pos + h3o_pts[2], 0.5)))
        key_loc(proton, 179, tuple(wat_contact_pos + h3o_pts[2]))
        key_loc(proton, FRAME_END, tuple(wat_contact_pos + h3o_pts[2]))

        key_scale(p_cov, 0, (1.0, 1.0, 1.0)); key_scale(p_cov, 148, (1.0, 1.0, 1.0)); key_scale(p_cov, 149, (0.001, 0.001, 0.001)); key_scale(p_cov, FRAME_END, (0.001, 0.001, 0.001))
        key_scale(p_ion, 0, (0.001, 0.001, 0.001)); key_scale(p_ion, 148, (0.001, 0.001, 0.001)); key_scale(p_ion, 149, (1.0, 1.0, 1.0))
        key_scale(p_ion, 178, (1.0, 1.0, 1.0)); key_scale(p_ion, 179, (0.001, 0.001, 0.001)); key_scale(p_ion, FRAME_END, (0.001, 0.001, 0.001))
    else:
        # CH3COOH + H2O <=> [CH3COO]- + [H3O]+ (Contact-first in BOTH directions!)
        # 0..84: Right H2O approaches CH3COOH
        # 84..116: Forward contact -> 116..140: momentary 0.5 H+ -> 141..228: [CH3COO]- + [H3O]+ separate briefly
        # 228..268: [H3O]+ returns to contact [CH3COO]- -> 268..312: reverse contact & 0.5 H+ -> 313..384: neutral CH3COOH + H2O separate
        key_loc(acid_root, 0, (acid_x_base, 0.0, 0.095))
        key_loc(acid_root, 142, (acid_x_base, 0.0, 0.095))
        key_loc(acid_root, 196, (acid_x_base - 0.036, 0.0, 0.095))
        key_loc(acid_root, 268, (acid_x_base, 0.0, 0.095))
        key_loc(acid_root, 320, (acid_x_base, 0.0, 0.095))
        key_loc(acid_root, FRAME_END, (acid_x_base, 0.0, 0.095))

        key_loc(wat_root, 0, tuple(wat_start_pos))
        key_loc(wat_root, 84, tuple(wat_contact_pos))
        key_loc(wat_root, 142, tuple(wat_contact_pos))
        key_loc(wat_root, 196, (wat_contact_pos.x + 0.048, 0.0, 0.095))
        key_loc(wat_root, 268, tuple(wat_contact_pos))
        key_loc(wat_root, 318, tuple(wat_contact_pos))
        key_loc(wat_root, FRAME_END, tuple(wat_start_pos))

        # Intact CH3COOH (0..115, then reforms 313..384) vs [CH3COO]- (116..312)
        key_scale(intact_sub, 0, (1.0, 1.0, 1.0)); key_scale(intact_sub, 115, (1.0, 1.0, 1.0)); key_scale(intact_sub, 116, (0.001, 0.001, 0.001))
        key_scale(intact_sub, 312, (0.001, 0.001, 0.001)); key_scale(intact_sub, 313, (1.0, 1.0, 1.0)); key_scale(intact_sub, FRAME_END, (1.0, 1.0, 1.0))

        key_scale(conj_sub, 0, (0.001, 0.001, 0.001)); key_scale(conj_sub, 115, (0.001, 0.001, 0.001)); key_scale(conj_sub, 116, (1.0, 1.0, 1.0))
        key_scale(conj_sub, 312, (1.0, 1.0, 1.0)); key_scale(conj_sub, 313, (0.001, 0.001, 0.001)); key_scale(conj_sub, FRAME_END, (0.001, 0.001, 0.001))

        # H2O (0..140, reforms 288..384) vs [H3O]+ (141..287)
        key_scale(h2o_sub, 0, (1.0, 1.0, 1.0)); key_scale(h2o_sub, 140, (1.0, 1.0, 1.0)); key_scale(h2o_sub, 141, (0.001, 0.001, 0.001))
        key_scale(h2o_sub, 287, (0.001, 0.001, 0.001)); key_scale(h2o_sub, 288, (1.0, 1.0, 1.0)); key_scale(h2o_sub, FRAME_END, (1.0, 1.0, 1.0))

        key_scale(h3o_sub, 0, (0.001, 0.001, 0.001)); key_scale(h3o_sub, 140, (0.001, 0.001, 0.001)); key_scale(h3o_sub, 141, (1.0, 1.0, 1.0))
        key_scale(h3o_sub, 287, (1.0, 1.0, 1.0)); key_scale(h3o_sub, 288, (0.001, 0.001, 0.001)); key_scale(h3o_sub, FRAME_END, (0.001, 0.001, 0.001))

        # Forming bridge bond during both forward (84..140) & reverse (268..312) contacts
        key_scale(forming_bond, 0, (0.001, 0.001, 0.001))
        key_scale(forming_bond, 83, (0.001, 0.001, 0.001)); key_scale(forming_bond, 96, (1.0, 1.0, 1.0))
        key_scale(forming_bond, 140, (1.0, 1.0, 1.0)); key_scale(forming_bond, 141, (0.001, 0.001, 0.001))
        key_scale(forming_bond, 267, (0.001, 0.001, 0.001)); key_scale(forming_bond, 276, (1.0, 1.0, 1.0))
        key_scale(forming_bond, 312, (1.0, 1.0, 1.0)); key_scale(forming_bond, 313, (0.001, 0.001, 0.001))
        key_scale(forming_bond, FRAME_END, (0.001, 0.001, 0.001))

        key_loc(proton, 0, tuple(h_world_contact))
        key_loc(proton, FRAME_END, tuple(h_world_contact))

        key_scale(p_cov, 0, (1.0, 1.0, 1.0)); key_scale(p_cov, 115, (1.0, 1.0, 1.0)); key_scale(p_cov, 116, (0.001, 0.001, 0.001))
        key_scale(p_cov, 312, (0.001, 0.001, 0.001)); key_scale(p_cov, 313, (1.0, 1.0, 1.0)); key_scale(p_cov, FRAME_END, (1.0, 1.0, 1.0))

        key_scale(p_ion, 0, (0.001, 0.001, 0.001)); key_scale(p_ion, 115, (0.001, 0.001, 0.001)); key_scale(p_ion, 116, (1.0, 1.0, 1.0))
        key_scale(p_ion, 140, (1.0, 1.0, 1.0)); key_scale(p_ion, 141, (0.001, 0.001, 0.001))
        key_scale(p_ion, 287, (0.001, 0.001, 0.001)); key_scale(p_ion, 288, (1.0, 1.0, 1.0))
        key_scale(p_ion, 312, (1.0, 1.0, 1.0)); key_scale(p_ion, 313, (0.001, 0.001, 0.001)); key_scale(p_ion, FRAME_END, (0.001, 0.001, 0.001))

    export_both(base_name)


# ---------------------------------------------------------------------------
# SCENE 3: AR3 Acid + CaCO3 Reaction (HCO3- -> H2CO3 -> CO2 + H2O & H2O->Ca2+ Hydration)
# ---------------------------------------------------------------------------
def _build_ar3_scene(mode: str, base_name: str) -> None:
    is_both = mode == "both"
    FRAME_END = 384  # 24.0s @ 16fps
    F_TRANS = 128    # Macro -> Molecular transition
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

    # --- Phase 2: Molecular Dissolution (2-step [CO3]2- -> [HCO3]- -> H2CO3 -> CO2 + H2O & H2O-hydrated Ca2+) ---
    mol_stage = add_empty("AR3_Molecular_Root", (0.0, 0.0, 0.0), parent=root)
    key_scale(mol_stage, 0, (0.001, 0.001, 0.001))
    key_scale(mol_stage, F_TRANS, (0.001, 0.001, 0.001))
    key_scale(mol_stage, F_TRANS + 8, (1.0, 1.0, 1.0))
    key_scale(mol_stage, FRAME_END, (1.0, 1.0, 1.0))

    bench_w = 0.50 if is_both else 0.30
    add_box("MolBench", (bench_w, 0.18, 0.008), (0.0, 0.0, 0.004), mats["base"], parent=mol_stage)
    add_cylinder("MolWaterSurface", 0.23 if is_both else 0.13, 0.0025, (0.0, 0.0, 0.145), mats["water"], parent=mol_stage, vertices=28)

    A_SCALE_AR3 = 0.0112
    R_CA = atom_radius("Ca", A_SCALE_AR3)
    R_C = atom_radius("C", A_SCALE_AR3)
    R_O = atom_radius("O", A_SCALE_AR3)
    R_H = atom_radius("H", A_SCALE_AR3)
    R_B = 0.11 * A_SCALE_AR3

    def build_co3_ion(name_prefix: str, loc, parent):
        """[CO3]2- upright planar ion + 3D square brackets [ ] + '2-' badge."""
        g = add_empty(name_prefix, loc, parent=parent)
        pts = coords_co3_ang()
        add_sphere(f"{name_prefix}_C", R_C, (0.0, 0.0, 0.0), mats["C"], parent=g, segments=10, rings=6)
        for k, oc in enumerate(pts["O"]):
            pos = tuple(oc * A_SCALE_AR3)
            add_sphere(f"{name_prefix}_O_{k}", R_O, pos, mats["O"], parent=g, segments=10, rings=6)
            add_bond(f"{name_prefix}_CB_{k}", (0.0, 0.0, 0.0), pos, R_B, mats["bond"], parent=g)
        add_resonance_ring(f"{name_prefix}_Res", 0.70 * A_SCALE_AR3, 0.055 * A_SCALE_AR3, mats["resonance"], g, rotation=(math.pi * 0.5, 0.0, 0.0))
        add_ion_bracket_3d(
            bpy,
            f"{name_prefix}_Brk",
            half_w=1.80 * A_SCALE_AR3,
            half_h=1.70 * A_SCALE_AR3,
            charge_str="2-",
            bracket_mat=mats["bracket_dark"],
            badge_bg_mat=mats["badge_bg"],
            badge_fg_mat=mats["badge_fg"],
            parent=g,
            badge_scale=0.80,
        )
        return g

    def build_hco3_ion(name_prefix: str, loc, parent):
        """[HCO3]- intermediate ion (1 white H on O + brackets [ ] + '-' badge)."""
        g = add_empty(name_prefix, loc, parent=parent)
        pts = coords_co3_ang()
        add_sphere(f"{name_prefix}_C", R_C, (0.0, 0.0, 0.0), mats["C"], parent=g, segments=10, rings=6)
        o_list = [oc * A_SCALE_AR3 for oc in pts["O"]]
        for k, ov in enumerate(o_list):
            add_sphere(f"{name_prefix}_O_{k}", R_O, tuple(ov), mats["O"], parent=g, segments=10, rings=6)
            if k == 0:
                add_double_bond(f"{name_prefix}_CDB", (0.0, 0.0, 0.0), tuple(ov), 0.072 * A_SCALE_AR3, 0.085 * A_SCALE_AR3, mats["bond_double"], g, normal_hint=(0, 1, 0))
            else:
                add_bond(f"{name_prefix}_CB_{k}", (0.0, 0.0, 0.0), tuple(ov), R_B, mats["bond"], parent=g)
        # First proton attached to O[1]
        h1 = o_list[1] + Vector((-0.85 * A_SCALE_AR3, 0.0, -0.45 * A_SCALE_AR3))
        add_sphere(f"{name_prefix}_H1", R_H, tuple(h1), mats["H"], parent=g, segments=8, rings=6)
        add_bond(f"{name_prefix}_OH1", tuple(o_list[1]), tuple(h1), R_B * 0.9, mats["bond"], parent=g)
        add_ion_bracket_3d(
            bpy,
            f"{name_prefix}_Brk",
            half_w=2.15 * A_SCALE_AR3,
            half_h=1.80 * A_SCALE_AR3,
            charge_str="-",
            bracket_mat=mats["bracket_dark"],
            badge_bg_mat=mats["badge_bg"],
            badge_fg_mat=mats["badge_fg"],
            parent=g,
            badge_scale=0.80,
        )
        return g

    def build_h2co3_neutral(name_prefix: str, loc, parent):
        """Neutral H2CO3 intermediate (CPK colors: black C, red O, 2 WHITE H — no brackets/badges!)."""
        g = add_empty(name_prefix, loc, parent=parent)
        pts = coords_co3_ang()
        add_sphere(f"{name_prefix}_C", R_C, (0.0, 0.0, 0.0), mats["C"], parent=g, segments=10, rings=6)
        o_list = [oc * A_SCALE_AR3 for oc in pts["O"]]
        add_sphere(f"{name_prefix}_Odbl", R_O, tuple(o_list[0]), mats["O"], parent=g, segments=10, rings=6)
        add_double_bond(f"{name_prefix}_C_Odbl", (0.0, 0.0, 0.0), tuple(o_list[0]), 0.072 * A_SCALE_AR3, 0.088 * A_SCALE_AR3, mats["bond_double"], g, normal_hint=(0, 1, 0))
        h_offsets = [Vector((-0.85 * A_SCALE_AR3, 0.0, -0.45 * A_SCALE_AR3)), Vector((0.85 * A_SCALE_AR3, 0.0, -0.45 * A_SCALE_AR3))]
        for k, (ov, hoff) in enumerate(zip(o_list[1:], h_offsets)):
            hp = ov + hoff
            add_sphere(f"{name_prefix}_Oh_{k}", R_O, tuple(ov), mats["O"], parent=g, segments=10, rings=6)
            add_bond(f"{name_prefix}_COh_{k}", (0.0, 0.0, 0.0), tuple(ov), R_B, mats["bond"], parent=g)
            add_sphere(f"{name_prefix}_H_{k}", R_H, tuple(hp), mats["H"], parent=g, segments=8, rings=6)
            add_bond(f"{name_prefix}_OH_{k}", tuple(ov), tuple(hp), R_B * 0.9, mats["bond"], parent=g)
        return g

    def build_ca2_ion(name_prefix: str, loc, parent):
        """Matte silver-grey doff Ca2+ sphere + '2+' badge (without brackets)."""
        g = add_empty(name_prefix, loc, parent=parent)
        add_sphere(f"{name_prefix}_Sphere", R_CA, (0.0, 0.0, 0.0), mats["Ca2_plus"], parent=g, segments=12, rings=8)
        add_monoatomic_badge_3d(
            bpy,
            f"{name_prefix}_Badge",
            sphere_r=R_CA,
            charge_str="2+",
            badge_bg_mat=mats["badge_bg"],
            badge_fg_mat=mats["badge_fg"],
            parent=g,
            badge_scale=0.82,
        )
        return g

    def build_hydration_shell_h2o(name_prefix: str, parent):
        """3 H2O molecules arranged around origin with RED O facing INWARD toward Ca2+ and WHITE H pointing OUTWARD!"""
        shell = add_empty(f"{name_prefix}_HydrShell", (0.0, 0.0, 0.0), parent=parent)
        dist = R_CA + atom_radius("O", A_SCALE_AR3) * 1.45
        # In build_h2o_bent, O is at (0,0,0) and H1/H2 point along +X.
        # Placing H2O at radial direction (cos a, 0, sin a) and rotating around Y by (-a) points local +X outward -> O faces Ca2+!
        for k, deg in enumerate((30.0, 155.0, 275.0)):
            rad = math.radians(deg)
            pos = (dist * math.cos(rad), 0.0, dist * math.sin(rad))
            w = build_h2o_bent(f"{name_prefix}_HydrH2O_{k}", pos, mats, shell, A_SCALE_AR3 * 0.85, solvent=False)
            w.rotation_euler = (0.0, -rad, 0.0)
        return shell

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
            # 1) Crystal [CO3]2- -> [HCO3]- (at f_hco3) -> H2CO3 (at f_h2co3) -> CO2 + H2O (at f_split)
            surf_co3 = build_co3_ion(f"{prefix}_{w_tag}_CO3", co3_pos, lane)
            key_scale(surf_co3, F_TRANS, (1.0, 1.0, 1.0))
            key_scale(surf_co3, f_hco3 - 1, (1.0, 1.0, 1.0))
            key_scale(surf_co3, f_hco3, (0.001, 0.001, 0.001))
            key_scale(surf_co3, FRAME_END, (0.001, 0.001, 0.001))

            hco3 = build_hco3_ion(f"{prefix}_{w_tag}_HCO3", co3_pos, lane)
            key_scale(hco3, F_TRANS, (0.001, 0.001, 0.001))
            key_scale(hco3, f_hco3 - 1, (0.001, 0.001, 0.001))
            key_scale(hco3, f_hco3, (1.0, 1.0, 1.0))
            key_scale(hco3, f_h2co3 - 1, (1.0, 1.0, 1.0))
            key_scale(hco3, f_h2co3, (0.001, 0.001, 0.001))
            key_scale(hco3, FRAME_END, (0.001, 0.001, 0.001))

            lift_pos = (co3_pos[0], co3_pos[1], co3_pos[2] + 0.024)
            h2co3 = build_h2co3_neutral(f"{prefix}_{w_tag}_H2CO3", co3_pos, lane)
            key_scale(h2co3, F_TRANS, (0.001, 0.001, 0.001))
            key_scale(h2co3, f_h2co3 - 1, (0.001, 0.001, 0.001))
            key_scale(h2co3, f_h2co3, (1.0, 1.0, 1.0))
            key_scale(h2co3, f_split - 1, (1.0, 1.0, 1.0))
            key_scale(h2co3, f_split, (0.001, 0.001, 0.001))
            key_scale(h2co3, FRAME_END, (0.001, 0.001, 0.001))
            key_loc(h2co3, f_h2co3, co3_pos)
            key_loc(h2co3, f_split - 1, lift_pos)

            # 2) Two sequential [H3O]+ ions attacking the two oxygens of [CO3]2- -> [HCO3]- -> H2CO3, leaving H2O behind!
            target_frames = [(f_start, f_hco3, (-0.015, 0.0, 0.005)), (f_hco3 - 4, f_h2co3, (0.015, 0.0, 0.005))]
            for h_idx, ((sx, sy, sz), (fa, f_hit, off_o)) in enumerate(zip(h3o_starts, target_frames)):
                h3o_atk = build_h3o_ion(f"{prefix}_{w_tag}_AtkH3O_{h_idx}", (sx, sy, sz), mats, lane, A_SCALE_AR3, with_bracket=True, badge_scale=0.72)
                hit_pos = (co3_pos[0] + off_o[0], co3_pos[1], co3_pos[2] + off_o[2])
                key_loc(h3o_atk, F_TRANS, (sx, sy, sz))
                key_loc(h3o_atk, fa, (sx, sy, sz))
                key_loc(h3o_atk, f_hit - 3, hit_pos)
                key_scale(h3o_atk, F_TRANS, (1.0, 1.0, 1.0))
                key_scale(h3o_atk, f_hit - 3, (1.0, 1.0, 1.0))
                key_scale(h3o_atk, f_hit - 2, (0.001, 0.001, 0.001))
                key_scale(h3o_atk, FRAME_END, (0.001, 0.001, 0.001))

                # Momentary white H+ (0.5 + '+') between H3O+ and CO3 oxygen
                hp_mid = build_momentary_h_plus(f"{prefix}_{w_tag}_TmpH_{h_idx}", hit_pos, mats, lane, A_SCALE_AR3, badge_scale=0.68)
                key_scale(hp_mid, F_TRANS, (0.001, 0.001, 0.001))
                key_scale(hp_mid, f_hit - 3, (0.001, 0.001, 0.001))
                key_scale(hp_mid, f_hit - 2, (1.0, 1.0, 1.0))
                key_scale(hp_mid, f_hit - 1, (1.0, 1.0, 1.0))
                key_scale(hp_mid, f_hit, (0.001, 0.001, 0.001))
                key_scale(hp_mid, FRAME_END, (0.001, 0.001, 0.001))

                # Residual neutral H2O released from [H3O]+ after donating H+
                w_res = build_h2o_bent(f"{prefix}_{w_tag}_ResH2O_{h_idx}", hit_pos, mats, lane, A_SCALE_AR3 * 0.9, solvent=True)
                key_scale(w_res, F_TRANS, (0.001, 0.001, 0.001))
                key_scale(w_res, f_hit - 2, (0.001, 0.001, 0.001))
                key_scale(w_res, f_hit - 1, (1.0, 1.0, 1.0))
                key_loc(w_res, f_hit - 1, hit_pos)
                key_loc(w_res, min(FRAME_END, f_hit + 36), (sx * 0.85, sy * 0.85, min(0.130, sz)))

            # 3) Ca2+ hydrated and carried away by H2O (O facing Ca2+, NOT H3O+!)
            ca_obj = build_ca2_ion(f"{prefix}_{w_tag}_Ca2", ca_pos, lane)
            hydr_shell = build_hydration_shell_h2o(f"{prefix}_{w_tag}_CaHydr", ca_obj)
            # Hydration shell approaches & surrounds Ca2+ as carbonate departs (f_h2co3)
            key_scale(hydr_shell, F_TRANS, (0.001, 0.001, 0.001))
            key_scale(hydr_shell, f_hco3, (0.001, 0.001, 0.001))
            key_scale(hydr_shell, f_h2co3, (1.0, 1.0, 1.0))
            key_scale(hydr_shell, FRAME_END, (1.0, 1.0, 1.0))

            key_loc(ca_obj, F_TRANS, ca_pos)
            key_loc(ca_obj, f_h2co3, ca_pos)
            key_loc(ca_obj, f_split, (ca_pos[0] * 1.45, ca_pos[1] * 1.35, ca_pos[2] + 0.032))
            for f in range(f_split + 14, FRAME_END + 1, 24):
                u = (f - f_split) / max(1, FRAME_END - f_split)
                ang_ca = u * math.pi * 1.8 + phase_seed
                cx_f = ca_pos[0] * 1.25 + 0.040 * math.sin(ang_ca)
                cy_f = ca_pos[1] * 1.15 + 0.026 * math.cos(ang_ca * 0.9)
                cz_f = ca_pos[2] + 0.034 + 0.048 * min(1.0, u * 1.3) + 0.008 * math.sin(ang_ca * 1.3)
                key_loc(ca_obj, f, (cx_f, cy_f, min(0.128, cz_f)))

            # 4) Product H2O(l) & rising linear CO2(g) from H2CO3 decomposition
            h2o_start = (lift_pos[0] - 0.012, lift_pos[1] + 0.008, lift_pos[2])
            h2o_prod = build_h2o_bent(f"{prefix}_{w_tag}_ProdH2O", h2o_start, mats, lane, A_SCALE_AR3)
            key_scale(h2o_prod, F_TRANS, (0.001, 0.001, 0.001))
            key_scale(h2o_prod, f_split - 1, (0.001, 0.001, 0.001))
            key_scale(h2o_prod, f_split, (1.0, 1.0, 1.0))
            for f in range(f_split, FRAME_END + 1, 24):
                u = (f - f_split) / max(1, FRAME_END - f_split)
                sign_x = 1.0 if int(phase_seed) % 2 == 0 else -1.0
                key_loc(h2o_prod, f, (
                    h2o_start[0] - 0.024 * u * sign_x,
                    h2o_start[1] + 0.018 * math.sin(u * math.pi + phase_seed),
                    min(0.126, h2o_start[2] + 0.042 * u),
                ))

            co2_start = (lift_pos[0] + 0.010, lift_pos[1] - 0.006, lift_pos[2] + 0.004)
            co2_prod = build_co2_linear(f"{prefix}_{w_tag}_ProdCO2", co2_start, mats, lane, A_SCALE_AR3)
            key_scale(co2_prod, F_TRANS, (0.001, 0.001, 0.001))
            key_scale(co2_prod, f_split - 1, (0.001, 0.001, 0.001))
            key_scale(co2_prod, f_split, (1.0, 1.0, 1.0))
            rise_span = 76 if is_strong else 108
            for f in range(f_split, FRAME_END + 1, 16):
                u = min(1.0, (f - f_split) / rise_span)
                drift = max(0.0, (f - (f_split + rise_span)) / max(1, FRAME_END - f_split))
                key_loc(co2_prod, f, (
                    co2_start[0] + 0.012 * math.sin(u * math.pi * 2.0 + phase_seed),
                    co2_start[1] + 0.008 * math.cos(u * math.pi * 1.5 + phase_seed),
                    co2_start[2] + 0.132 * u + 0.016 * drift,
                ))
                key_rot(co2_prod, f, (0.2 + u * 0.5, 0.3 + u * 0.7, 0.4 + u * 1.0))

        # 4-unit 2-layer Calcite Ionic Crystal
        u1_co3, u1_ca = ( 0.020,  0.016, 0.050), ( 0.020, -0.016, 0.050)
        u2_co3, u2_ca = (-0.020, -0.016, 0.050), (-0.020,  0.016, 0.050)
        u3_co3, u3_ca = ( 0.020, -0.016, 0.023), ( 0.020,  0.016, 0.023)
        u4_co3, u4_ca = (-0.020,  0.016, 0.023), (-0.020, -0.016, 0.023)

        if is_strong:
            add_dissolution_wave("Wave1", u1_co3, u1_ca, [(-0.044, 0.026, 0.106), (0.058, 0.010, 0.102)], 130, 146, 160, 174, 0.0)
            add_dissolution_wave("Wave2", u2_co3, u2_ca, [(-0.062, -0.024, 0.098), (0.022, -0.040, 0.112)], 166, 184, 198, 214, 1.5)
            add_dissolution_wave("Wave3", u3_co3, u3_ca, [(0.062, -0.030, 0.118), (-0.010, -0.046, 0.122)], 212, 230, 244, 260, 3.0)
            add_dissolution_wave("Wave4", u4_co3, u4_ca, [(-0.066, 0.032, 0.122), (0.046, 0.038, 0.126)], 258, 276, 290, 306, 4.5)
        else:
            # AR 3B: 1 slow wave (1/4 eroded) + 3/4 intact crystal + EXACTLY 4 intact CH3COOH molecules!
            add_dissolution_wave("Wave1", u1_co3, u1_ca, [(-0.056, 0.026, 0.114), (0.064, 0.010, 0.112)], 148, 206, 248, 278, 0.8)
            for tag_s, c_pos, ca_p in [("U2", u2_co3, u2_ca), ("U3", u3_co3, u3_ca), ("U4", u4_co3, u4_ca)]:
                build_co3_ion(f"{prefix}_{tag_s}_IntactCO3", c_pos, lane)
                build_ca2_ion(f"{prefix}_{tag_s}_IntactCa", ca_p, lane)

            # Client revision: reduce CH3COOH molecules to 4 so scene is clean and uncluttered!
            intact_spots = [
                (-0.072, -0.026, 0.092),
                ( 0.070,  0.024, 0.112),
                (-0.042,  0.038, 0.122),
                ( 0.058, -0.034, 0.088),
            ]
            for m_i, (mx, my, mz) in enumerate(intact_spots):
                mol, _ = build_intact_ch3cooh_static(f"{prefix}_IntactCH3COOH_{m_i}", (mx, my, mz), mats, lane, A_SCALE_AR3, include_h=True)
                for f in range(F_TRANS, FRAME_END + 1, 28):
                    ang = f * 0.032 + m_i * 1.5
                    key_loc(mol, f, (mx + 0.010 * math.cos(ang), my + 0.008 * math.sin(ang), min(0.132, mz + 0.007 * math.sin(ang * 0.8))))
                    key_rot(mol, f, (ang * 0.30, ang * 0.22, ang * 0.40))

        # Free spectator anions ([NO3]- for HNO3 | [CH3COO]- for CH3COOH) WITH brackets & '-' badges!
        if is_strong:
            anion_bases = [
                (-0.074, 0.030, 0.082), (0.072, -0.028, 0.088), (0.044, 0.040, 0.122), (-0.056, -0.040, 0.120),
                (0.004, 0.048, 0.094), (-0.076, -0.010, 0.110), (0.074, 0.014, 0.114), (-0.022, -0.050, 0.084),
            ]
        else:
            anion_bases = [(-0.054, 0.030, 0.096), (0.054, -0.026, 0.104)]
        for a_i, (bx, by, bz) in enumerate(anion_bases):
            an = (
                build_no3_resonance(f"{prefix}_FreeNO3_{a_i}", (bx, by, bz), mats, lane, A_SCALE_AR3, plane="XZ", with_bracket=True, badge_scale=0.72)
                if is_strong
                else build_ch3coo_resonance(f"{prefix}_FreeAc_{a_i}", (bx, by, bz), mats, lane, A_SCALE_AR3, with_bracket=True, badge_scale=0.72)
            )
            for f in range(F_TRANS, FRAME_END + 1, 24):
                ang = f * 0.044 + a_i * 1.3
                key_loc(an, f, (
                    bx + 0.014 * math.cos(ang),
                    by + 0.012 * math.sin(ang * 1.15),
                    min(0.130, max(0.070, bz + 0.010 * math.sin(ang * 0.85))),
                ))
                key_rot(an, f, (ang * 0.25, ang * 0.20, ang * 0.35))

    if mode == "hno3":
        build_molecular_reaction_lane("HNO3", 0.0, is_strong=True)
    elif mode == "ch3cooh":
        build_molecular_reaction_lane("CH3COOH", 0.0, is_strong=False)
    else:
        build_molecular_reaction_lane("HNO3", -0.132, is_strong=True)
        build_molecular_reaction_lane("CH3COOH", 0.132, is_strong=False)

    export_both(base_name)


if __name__ == "__main__":
    if "--ar1-only" in sys.argv:
        _build_ar1_scene("hno3", "ar1_hno3", switch_on=True)
        _build_ar1_scene("hno3", "ar1_hno3_off", switch_on=False)
        _build_ar1_scene("ch3cooh", "ar1_ch3cooh", switch_on=True)
        _build_ar1_scene("ch3cooh", "ar1_ch3cooh_off", switch_on=False)
        _build_ar1_scene("both", "ar1_acid_dissociation", switch_on=True)
        _build_ar1_scene("both", "ar1_acid_dissociation_off", switch_on=False)
        print("CHEMAR V2.1: AR1 (6 VARIANTS ON/OFF WITH [H3O]+ & SWITCH) EXPORTED.")
    elif "--ar2-only" in sys.argv:
        _build_bronsted_proton_transfer("hno3", "ar2_bronsted_lowry")
        _build_bronsted_proton_transfer("ch3cooh", "ar2_ch3cooh")
        print("CHEMAR V2.1: AR2 (2 VARIANTS CONTACT-FIRST) EXPORTED.")
    elif "--ar3-only" in sys.argv:
        _build_ar3_scene("hno3", "ar3_hno3")
        _build_ar3_scene("ch3cooh", "ar3_ch3cooh")
        _build_ar3_scene("both", "ar3_caco3_reaction")
        print("CHEMAR V2.1: AR3 (3 VARIANTS WITH [HCO3]-, H2CO3, H2O->Ca2+ & 4 CH3COOH) EXPORTED.")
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
        print("CHEMAR V2.1: ALL AR1 (6), AR2 (2), AR3 (3) EXPORTED SUCCESSFULLY.")

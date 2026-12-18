"""ChemAR v2 — Scientifically Audited Blender Generator for AR 1, AR 2, and AR 3.

Key v2 Chemical Corrections (Audited via PubChem PUG-REST & RDKit MMFF94s/UFF):
- Unified covalent/Shannon ionic atomic radii basis across all species; H+ radius STRICTLY < H_cov.
- AR 1: Exact HNO3 (N-O-H = 102.2 deg, N-OH = 1.406 A, O-N-O = 130 deg) -> symmetric NO3- + resonance ring;
        Exact RDKit MMFF94s CH3COOH (C-C=O = 126.6 deg, C-O-H = 104.1 deg, tetrahedral CH3 109.5 deg, C=O double bond) -> symmetric CH3COO-;
        Solvent H2O at true 104.5 deg WITH covalent bonds and SAME atomic scale (semi-transparent so solute ions stay clear).
- AR 2: Exact RDKit CH3COOH & HNO3 geometries, symmetric resonance-delocalized conjugate bases, H+ < H_cov.
- AR 3: True U-bottom round test tubes (macro phase);
        Compact 3D calcite ionic crystal lattice for solid CaCO3(s) (2x2 base layer + reacting surface unit);
        Strict charge & acid-unit balance: 5 acid units on both sides (5 H+ + 5 NO3- vs 2 H+ + 2 CH3COO- + 3 CH3COOH, sum q = 0 everywhere).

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
    """HNO3 gas-phase experimental diffraction geometry:
    N-OH = 1.406 A, N-O(term) = 1.211 A, O_t-N-O_t = 130.0 deg, N-O-H = 102.2 deg (bent sp3 O).
    """
    o_oh = Vector((1.406, 0.0, 0.0))
    a_t = math.radians(115.0)
    o_t1 = Vector((1.211 * math.cos(a_t), 0.0, 1.211 * math.sin(a_t)))
    o_t2 = Vector((1.211 * math.cos(-a_t), 0.0, 1.211 * math.sin(-a_t)))
    # N-O-H = 102.2 deg -> angle from +X is (180 - 102.2) = 77.8 deg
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
    """CH3COOH exact RDKit MMFF94s geometry (PubChem CID 176):
    C-C = 1.493 A, C=O = 1.219 A (C-C=O = 126.56 deg), C-OH = 1.346 A (C-C-OH = 112.42 deg, O=C-OH = 121.02 deg),
    O-H = 0.980 A (C-O-H = 104.1 deg, syn conformer pointing toward +X), tetrahedral CH3 (109.47 deg, C-H = 1.093 A).
    """
    c_me = Vector((-1.493, 0.0, 0.0))
    c_cb = Vector((0.0, 0.0, 0.0))
    a_dbl = math.radians(180.0 - 126.56)  # +53.44 deg from +X
    o_dbl = Vector((1.219 * math.cos(a_dbl), 0.0, 1.219 * math.sin(a_dbl)))
    a_hyd = math.radians(-(180.0 - 112.42))  # -67.58 deg from +X
    o_hyd = Vector((1.346 * math.cos(a_hyd), 0.0, 1.346 * math.sin(a_hyd)))
    # Vector O_hyd -> C_cb is at +112.42 deg in XZ; rotating clockwise by 104.1 deg gives +8.32 deg in XZ
    a_oh = math.radians(112.42 - 104.1)
    h_acid = o_hyd + Vector((0.980 * math.cos(a_oh), 0.0, 0.980 * math.sin(a_oh)))
    # Exact tetrahedral methyl hydrogens around C_me with C_me->C_cb along +X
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
    """CO3^2- symmetric D3h trigonal planar (XY plane): C-O = 1.284 A, O-C-O = 120.0 deg."""
    d = 1.284
    return {
        "C": Vector((0.0, 0.0, 0.0)),
        "O": [Vector((d * math.cos(math.radians(a)), d * math.sin(math.radians(a)), 0.0)) for a in (0.0, 120.0, 240.0)],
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


def add_sphere(name: str, radius: float, location, mat, parent=None, segments=16, rings=10):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=radius, location=location)
    obj = bpy.context.active_object
    obj.name = name
    shade_smooth(obj)
    assign_mat(obj, mat)
    if parent is not None:
        obj.parent = parent
    return obj


def add_cylinder(name: str, radius: float, depth: float, location, mat, parent=None, vertices=24, rotation=(0.0, 0.0, 0.0)):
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
        major_segments=24,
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
        "flash": make_material("Ion_Flash", (1.0, 0.95, 0.55, 1.0), roughness=0.1, emission=(1.0, 0.92, 0.45), emission_strength=5.0),
        # Standard CPK / Molymod atom & ion palette
        "H": make_material("Atom_H", MOLYMOD["H_cov"], roughness=0.25),
        "H_plus": make_material("Ion_H_Plus", MOLYMOD["H_plus"], roughness=0.16, emission=MOLYMOD["H_plus"][:3], emission_strength=2.2),
        "N": make_material("Atom_N", MOLYMOD["N"], roughness=0.24),
        "O": make_material("Atom_O", MOLYMOD["O"], roughness=0.24),
        "C": make_material("Atom_C", MOLYMOD["C"], roughness=0.30),
        "Ca2_plus": make_material("Ion_Ca2_Plus", MOLYMOD["Ca2_plus"], roughness=0.22, metallic=0.72),
        "bond": make_material("ChemBond", MOLYMOD["Bond"], roughness=0.32),
        "bond_double": make_material("ChemBondDouble", MOLYMOD["Bond_Double"], roughness=0.24, metallic=0.25),
        "resonance": make_material("ResonanceRing", (0.38, 0.68, 1.0, 0.48), roughness=0.2, emission=(0.30, 0.62, 1.0), emission_strength=0.65),
        # Translucent full-scale solvent water (accurate size, low visual clutter)
        "solvent_o": make_material("SolventO", (0.88, 0.20, 0.20, 0.34), roughness=0.22),
        "solvent_h": make_material("SolventH", (0.95, 0.96, 0.98, 0.34), roughness=0.22),
        "solvent_bond": make_material("SolventBond", (0.84, 0.86, 0.89, 0.30), roughness=0.25),
        "caco3": make_material("Solid_CaCO3", (0.93, 0.92, 0.88, 1.0), roughness=0.75),
        "co2_bubble": make_material("CO2_Bubble", (0.88, 0.97, 1.0, 0.38), roughness=0.08),
        "strong_badge": make_material("StrongAccent", (0.90, 0.28, 0.22, 1.0), roughness=0.35),
        "weak_badge": make_material("WeakAccent", (0.15, 0.68, 0.52, 1.0), roughness=0.35),
    }


# ---------------------------------------------------------------------------
# Reusable Exact-Geometry Molecular Builders (Uniform Angstrom Scale)
# ---------------------------------------------------------------------------
def build_h2o_bent(prefix: str, loc, mats: dict, parent, ang_scale: float, solvent: bool = False):
    """Exact H2O: O-H = 0.958 A, H-O-H = 104.5 deg with covalent bonds."""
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
    """Exact CO2: C=O = 1.163 A, linear 180 deg with double bonds."""
    g = add_empty(prefix, loc, parent=parent)
    pts = coords_co2_ang()
    o1 = tuple(pts["O1"] * ang_scale)
    o2 = tuple(pts["O2"] * ang_scale)
    add_sphere(f"{prefix}_C", atom_radius("C", ang_scale), (0.0, 0.0, 0.0), mats["C"], parent=g, segments=14, rings=8)
    add_sphere(f"{prefix}_O1", atom_radius("O", ang_scale), o1, mats["O"], parent=g, segments=14, rings=8)
    add_sphere(f"{prefix}_O2", atom_radius("O", ang_scale), o2, mats["O"], parent=g, segments=14, rings=8)
    add_double_bond(f"{prefix}_DB1", (0.0, 0.0, 0.0), o1, 0.075 * ang_scale, 0.095 * ang_scale, mats["bond_double"], g, normal_hint=(0, 1, 0))
    add_double_bond(f"{prefix}_DB2", (0.0, 0.0, 0.0), o2, 0.075 * ang_scale, 0.095 * ang_scale, mats["bond_double"], g, normal_hint=(0, 1, 0))
    return g


def build_no3_resonance(prefix: str, loc, mats: dict, parent, ang_scale: float, plane: str = "XZ"):
    """Exact D3h NO3- (120 deg, N-O = 1.240 A) with 3 symmetric bonds + resonance ring."""
    g = add_empty(prefix, loc, parent=parent)
    pts = coords_no3_ang()
    add_sphere(f"{prefix}_N", atom_radius("N", ang_scale), (0.0, 0.0, 0.0), mats["N"], parent=g, segments=14, rings=8)
    r_o = atom_radius("O", ang_scale)
    r_b = 0.11 * ang_scale
    for j, oc in enumerate(pts["O"]):
        pos = Vector((oc.x, oc.z, 0.0)) * ang_scale if plane == "XY" else oc * ang_scale
        add_sphere(f"{prefix}_O_{j}", r_o, tuple(pos), mats["O"], parent=g, segments=14, rings=8)
        add_bond(f"{prefix}_B_{j}", (0.0, 0.0, 0.0), tuple(pos), r_b, mats["bond"], parent=g)
    rot_ring = (0.0, 0.0, 0.0) if plane == "XY" else (math.pi * 0.5, 0.0, 0.0)
    add_resonance_ring(f"{prefix}_Res", 0.68 * ang_scale, 0.055 * ang_scale, mats["resonance"], g, rotation=rot_ring)
    return g


def build_ch3coo_resonance(prefix: str, loc, mats: dict, parent, ang_scale: float):
    """Exact C2v CH3COO- (tetrahedral CH3 109.47 deg + symmetric resonance carboxylate 124 deg)."""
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

    add_sphere(f"{prefix}_Cme", r_c, c_me, mats["C"], parent=g, segments=12, rings=8)
    add_sphere(f"{prefix}_Ccb", r_c, c_cb, mats["C"], parent=g, segments=12, rings=8)
    add_bond(f"{prefix}_CC", c_me, c_cb, r_b, mats["bond"], parent=g)
    for j, hp in enumerate(pts["H_me"]):
        h_xyz = tuple(hp * ang_scale)
        add_sphere(f"{prefix}_Hm_{j}", r_h, h_xyz, mats["H"], parent=g, segments=10, rings=6)
        add_bond(f"{prefix}_CH_{j}", c_me, h_xyz, r_b * 0.85, mats["bond"], parent=g)
    add_sphere(f"{prefix}_O1", r_o, o1, mats["O"], parent=g, segments=12, rings=8)
    add_sphere(f"{prefix}_O2", r_o, o2, mats["O"], parent=g, segments=12, rings=8)
    add_bond(f"{prefix}_CO1", c_cb, o1, r_b, mats["bond"], parent=g)
    add_bond(f"{prefix}_CO2", c_cb, o2, r_b, mats["bond"], parent=g)
    # Delocalized carboxylate pi-bond indicator centered between C_cb, O1, O2
    add_resonance_ring(
        f"{prefix}_Res",
        0.52 * ang_scale,
        0.05 * ang_scale,
        mats["resonance"],
        g,
        location=(0.45 * ang_scale, 0.0, 0.0),
        rotation=(math.pi * 0.5, 0.0, 0.0),
    )
    return g


def build_intact_ch3cooh_static(prefix: str, loc, mats: dict, parent, ang_scale: float):
    """Exact RDKit MMFF94s intact CH3COOH with C=O double bond & bent C-O-H = 104.1 deg."""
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

    add_sphere(f"{prefix}_Cme", r_c, c_me, mats["C"], parent=g, segments=12, rings=8)
    add_sphere(f"{prefix}_Ccb", r_c, c_cb, mats["C"], parent=g, segments=12, rings=8)
    add_bond(f"{prefix}_CC", c_me, c_cb, r_b, mats["bond"], parent=g)
    for j, hp in enumerate(pts["H_me"]):
        h_xyz = tuple(hp * ang_scale)
        add_sphere(f"{prefix}_Hm_{j}", r_h, h_xyz, mats["H"], parent=g, segments=10, rings=6)
        add_bond(f"{prefix}_CH_{j}", c_me, h_xyz, r_b * 0.85, mats["bond"], parent=g)
    add_sphere(f"{prefix}_Odbl", r_o, o_dbl, mats["O"], parent=g, segments=12, rings=8)
    add_sphere(f"{prefix}_Ohyd", r_o, o_hyd, mats["O"], parent=g, segments=12, rings=8)
    add_double_bond(f"{prefix}_C_Odbl", c_cb, o_dbl, 0.075 * ang_scale, 0.095 * ang_scale, mats["bond_double"], g, normal_hint=(0, 1, 0))
    add_bond(f"{prefix}_C_Ohyd", c_cb, o_hyd, r_b, mats["bond"], parent=g)
    add_sphere(f"{prefix}_Hacid", r_h, h_ac, mats["H"], parent=g, segments=10, rings=6)
    add_bond(f"{prefix}_OH", o_hyd, h_ac, r_b * 0.9, mats["bond"], parent=g)
    return g


def create_dissociable_hno3(idx: int, prefix: str, loc, mats: dict, parent, ang_scale: float):
    """Exact HNO3 (bent N-O-H = 102.2 deg, N=O terminal) switching cleanly on ionization to symmetric NO3- + H+."""
    root = add_empty(f"{prefix}_HNO3_{idx}", loc, parent=parent)
    pts = coords_hno3_ang()
    r_n = atom_radius("N", ang_scale)
    r_o = atom_radius("O", ang_scale)
    r_h = atom_radius("H", ang_scale)
    r_hp = atom_radius("H_plus", ang_scale)
    r_b = 0.11 * ang_scale

    # Intact HNO3 mesh group
    intact = add_empty(f"{prefix}_Intact_{idx}", (0.0, 0.0, 0.0), parent=root)
    o_oh = tuple(pts["O_oh"] * ang_scale)
    o_t1 = tuple(pts["O_t1"] * ang_scale)
    o_t2 = tuple(pts["O_t2"] * ang_scale)
    h_pos = tuple(pts["H"] * ang_scale)
    add_sphere(f"{prefix}_iN_{idx}", r_n, (0.0, 0.0, 0.0), mats["N"], parent=intact, segments=12, rings=8)
    add_sphere(f"{prefix}_iOoh_{idx}", r_o, o_oh, mats["O"], parent=intact, segments=12, rings=8)
    add_sphere(f"{prefix}_iOt1_{idx}", r_o, o_t1, mats["O"], parent=intact, segments=12, rings=8)
    add_sphere(f"{prefix}_iOt2_{idx}", r_o, o_t2, mats["O"], parent=intact, segments=12, rings=8)
    add_bond(f"{prefix}_iNOoh_{idx}", (0.0, 0.0, 0.0), o_oh, r_b, mats["bond"], parent=intact)
    add_double_bond(f"{prefix}_iNOt1_{idx}", (0.0, 0.0, 0.0), o_t1, 0.072 * ang_scale, 0.09 * ang_scale, mats["bond_double"], intact, normal_hint=(0, 1, 0))
    add_bond(f"{prefix}_iNOt2_{idx}", (0.0, 0.0, 0.0), o_t2, r_b, mats["bond"], parent=intact)
    add_bond(f"{prefix}_iOH_{idx}", o_oh, h_pos, r_b * 0.9, mats["bond"], parent=intact)
    add_sphere(f"{prefix}_iH_{idx}", r_h, h_pos, mats["H"], parent=intact, segments=10, rings=6)

    # Dissociated symmetric NO3- ion + free H+ (strictly smaller than H_cov)
    no3_ion = build_no3_resonance(f"{prefix}_NO3_{idx}", (0.0, 0.0, 0.0), mats, root, ang_scale, plane="XZ")
    h_ion = add_empty(f"{prefix}_H_{idx}", h_pos, parent=root)
    add_sphere(f"{prefix}_Hsphere_{idx}", r_hp, (0.0, 0.0, 0.0), mats["H_plus"], parent=h_ion, segments=12, rings=8)
    flash = add_sphere(f"{prefix}_Flash_{idx}", 0.72 * ang_scale, h_pos, mats["flash"], parent=root, segments=10, rings=6)
    flash.scale = (0.001, 0.001, 0.001)

    return root, intact, no3_ion, h_ion, h_pos, flash


def create_dissociable_ch3cooh(idx: int, loc, mats: dict, parent, ang_scale: float):
    """Exact RDKit MMFF94s CH3COOH switching cleanly on ionization to symmetric CH3COO- + H+."""
    root = add_empty(f"Weak_CH3COOH_{idx}", loc, parent=parent)
    pts = coords_ch3cooh_ang()
    h_pos = tuple(pts["H_acid"] * ang_scale)
    r_hp = atom_radius("H_plus", ang_scale)

    intact = build_intact_ch3cooh_static(f"Weak_Intact_{idx}", (0.0, 0.0, 0.0), mats, root, ang_scale)
    acetate = build_ch3coo_resonance(f"Weak_Acetate_{idx}", (0.0, 0.0, 0.0), mats, root, ang_scale)
    h_ion = add_empty(f"Weak_H_{idx}", h_pos, parent=root)
    add_sphere(f"Weak_Hacid_{idx}", r_hp, (0.0, 0.0, 0.0), mats["H_plus"], parent=h_ion, segments=12, rings=8)
    flash = add_sphere(f"Weak_Flash_{idx}", 0.72 * ang_scale, h_pos, mats["flash"], parent=root, segments=10, rings=6)
    flash.scale = (0.001, 0.001, 0.001)

    return root, intact, acetate, h_ion, h_pos, flash


# ---------------------------------------------------------------------------
# SCENE 1: AR1 Strong & Weak Acid Dissociation (Audited v2)
# ---------------------------------------------------------------------------
def _build_ar1_scene(mode: str, base_name: str) -> None:
    is_both = mode == "both"
    FRAME_END_AR1 = 672 if is_both else 384
    reset_scene(FRAME_END_AR1)
    mats = build_common_mats()
    root = add_empty("AR1_Root", (0.0, 0.0, 0.0))

    base_w = 0.60 if is_both else 0.30
    add_box("BasePlatform", (base_w, 0.28, 0.012), (0.0, 0.0, 0.006), mats["base"], parent=root)

    base_z = 0.012
    beaker_r = 0.102
    beaker_h = 0.180
    # UNIFIED Angstrom scale across HNO3, CH3COOH, AND solvent H2O!
    A_SCALE_AR1 = 0.0102

    cap_pos_mat = make_material("ElectrodePosCap", (0.90, 0.22, 0.22, 1.0), roughness=0.3)
    cap_neg_mat = make_material("ElectrodeNegCap", (0.16, 0.45, 0.92, 1.0), roughness=0.3)

    def build_electrolyte_rig(prefix: str, cx: float, is_strong: bool, start_glow_f: int, schedule_events):
        add_box(f"{prefix}_Badge", (0.19, 0.014, 0.004), (cx, -0.114, 0.014), mats["strong_badge" if is_strong else "weak_badge"], parent=root)
        add_open_beaker_shell(bpy, prefix, cx, 0.0, base_z, beaker_r, beaker_h, mats["glass"], mats["water"], 0.80, parent=root)

        elec_dx = 0.074
        for side, dx, cap_mat in [("L", -elec_dx, cap_pos_mat), ("R", elec_dx, cap_neg_mat)]:
            add_cylinder(f"{prefix}_Electrode_{side}", 0.0045, 0.150, (cx + dx, 0.0, base_z + 0.106), mats["electrode"], parent=root)
            add_cylinder(f"{prefix}_ElectrodeCap_{side}", 0.0060, 0.012, (cx + dx, 0.0, base_z + 0.184), cap_mat, parent=root)
            add_cylinder(f"{prefix}_WireV_{side}", 0.002, 0.056, (cx + dx, 0.0, base_z + 0.215), mats["wire"], parent=root)

        add_cylinder(f"{prefix}_WireTop", 0.002, elec_dx * 2.0 + 0.004, (cx, 0.0, base_z + 0.243), mats["wire"], parent=root, rotation=(0.0, math.pi * 0.5, 0.0))
        add_cylinder(f"{prefix}_BatteryBody", 0.009, 0.028, (cx - 0.041, 0.0, base_z + 0.243), mats["battery_body"], parent=root, rotation=(0.0, math.pi * 0.5, 0.0))
        add_cylinder(f"{prefix}_BatteryCapPos", 0.0045, 0.005, (cx - 0.057, 0.0, base_z + 0.243), mats["battery_pos"], parent=root, rotation=(0.0, math.pi * 0.5, 0.0))
        add_cylinder(f"{prefix}_BatteryCapNeg", 0.0075, 0.004, (cx - 0.025, 0.0, base_z + 0.243), mats["battery_neg"], parent=root, rotation=(0.0, math.pi * 0.5, 0.0))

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
            if pairs <= 0:
                return 0.001
            if is_strong:
                return max(0.001, pairs / 10.0)
            # Clear realistic dim glow for weak acid (~20% conductivity contrast)
            return min(0.46, 0.26 + 0.06 * pairs)

        key_scale(glow, 0, (0.001, 0.001, 0.001))
        key_scale(halo, 0, (0.001, 0.001, 0.001))
        key_scale(glow, start_glow_f - 1, (0.001, 0.001, 0.001))
        key_scale(halo, start_glow_f - 1, (0.001, 0.001, 0.001))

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

    def add_solvent_waters(prefix: str, cx: float, seed_base: int):
        """Full-scale (exact A_SCALE_AR1, 104.5 deg with bonds) semi-transparent solvent H2O molecules."""
        rng = random.Random(seed_base)
        water_spots = [(-0.048, 0.058, 0.032), (0.048, 0.056, 0.048), (0.0, -0.066, 0.068), (-0.052, -0.046, 0.104), (0.050, -0.048, 0.118)]
        for w, (wx0, wy0, wz0) in enumerate(water_spots):
            wx, wy, wz = cx + wx0, wy0, base_z + wz0
            w_root = build_h2o_bent(f"{prefix}_H2O_{w}", (wx, wy, wz), mats, root, A_SCALE_AR1, solvent=True)
            for f in range(0, FRAME_END_AR1 + 1, 48):
                dx = rng.uniform(-0.005, 0.005)
                dy = rng.uniform(-0.005, 0.005)
                dz = rng.uniform(-0.004, 0.004)
                key_loc(w_root, f, (wx + dx, wy + dy, max(base_z + 0.022, min(base_z + 0.130, wz + dz))))
                key_rot(w_root, f, (rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35)))

    def animate_entry_and_brownian(mol_root, start_xyz, rest_xyz, rng: random.Random, f_enter_start: int, f_enter_end: int, f_ion_start: int):
        sx, sy, sz = start_xyz
        rx, ry, rz = rest_xyz
        if f_enter_start > 0:
            key_loc(mol_root, 0, start_xyz)
            key_loc(mol_root, f_enter_start, start_xyz)
        span = max(1, f_enter_end - f_enter_start)
        for f in range(f_enter_start, f_enter_end + 1, 6):
            u = (f - f_enter_start) / span
            eased = 1.0 - (1.0 - u) ** 3
            key_loc(mol_root, f, (sx + (rx - sx) * eased, sy + (ry - sy) * eased, sz + (rz - sz) * eased))
        for f in range(f_enter_end + 12, f_ion_start, 12):
            key_loc(mol_root, f, (rx + rng.uniform(-0.004, 0.004), ry + rng.uniform(-0.004, 0.004), rz + rng.uniform(-0.003, 0.003)))
            key_rot(mol_root, f, (rng.uniform(-0.14, 0.14), rng.uniform(-0.14, 0.14), rng.uniform(-0.14, 0.14)))
        key_loc(mol_root, f_ion_start, rest_xyz)
        key_rot(mol_root, f_ion_start, (0.0, 0.0, 0.0))

    def key_dissociation_state(intact_obj, anion_obj, h_ion, flash, frame_switch: int, ionized: bool):
        if frame_switch > 0:
            prev = not ionized
            key_scale(intact_obj, frame_switch - 1, (0.001, 0.001, 0.001) if prev else (1.0, 1.0, 1.0))
            key_scale(anion_obj, frame_switch - 1, (1.0, 1.0, 1.0) if prev else (0.001, 0.001, 0.001))
            key_scale(h_ion, frame_switch - 1, (1.0, 1.0, 1.0) if prev else (0.001, 0.001, 0.001))
        key_scale(intact_obj, frame_switch, (0.001, 0.001, 0.001) if ionized else (1.0, 1.0, 1.0))
        key_scale(anion_obj, frame_switch, (1.0, 1.0, 1.0) if ionized else (0.001, 0.001, 0.001))
        key_scale(h_ion, frame_switch, (1.0, 1.0, 1.0) if ionized else (0.001, 0.001, 0.001))
        if flash is not None and frame_switch > 0:
            key_scale(flash, frame_switch - 1, (0.001, 0.001, 0.001))
            key_scale(flash, frame_switch + 3, (1.45, 1.45, 1.45))
            key_scale(flash, frame_switch + 10, (0.001, 0.001, 0.001))

    spaced_offsets = [
        (-0.036, -0.042, 0.032), (0.004, -0.046, 0.048), (0.036, -0.032, 0.034),
        (-0.042,  0.032, 0.060), (0.000,  0.002, 0.072), (0.040,  0.034, 0.064),
        (-0.032, -0.008, 0.094), (0.028, -0.018, 0.098), (-0.012,  0.042, 0.114),
        (0.020,  0.018, 0.120),
    ]
    elec_spread_yz = [
        (-0.038, -0.006), (-0.018,  0.008), ( 0.022, -0.008), ( 0.040,  0.004), (-0.002,  0.012),
        ( 0.030, -0.004), (-0.030,  0.010), ( 0.012, -0.010), (-0.016, -0.004), ( 0.020,  0.006),
    ]

    IONIZATION_EVENT_GAP = 11
    IONIZATION_SEP_FRAMES = 20

    if mode in ("hno3", "both"):
        cx_h = -0.155 if is_both else 0.0
        f_ion_base = 120 if is_both else 88
        strong_events = [(f_ion_base + i * IONIZATION_EVENT_GAP, i + 1) for i in range(10)]
        build_electrolyte_rig("Strong", cx_h, True, f_ion_base, strong_events)
        add_solvent_waters("Strong", cx_h, seed_base=401)

        for i, (dx, dy, dz) in enumerate(spaced_offsets):
            rng = random.Random(100 + i)
            start_loc = (cx_h + dx * 0.60, dy * 0.60, base_z + 0.128 + (i % 3) * 0.004)
            rest_loc = (cx_h + dx, dy, base_z + dz)
            mol_root, intact, no3_ion, h_ion, h_start, flash = create_dissociable_hno3(i, "Strong", start_loc, mats, root, A_SCALE_AR1)

            f_enter_end = 72 if is_both else 56
            animate_entry_and_brownian(mol_root, start_loc, rest_loc, rng, 0, f_enter_end, f_ion_base)
            key_loc(mol_root, FRAME_END_AR1, rest_loc)

            t_ion = f_ion_base + i * IONIZATION_EVENT_GAP
            key_dissociation_state(intact, no3_ion, h_ion, flash, 0, ionized=False)
            key_dissociation_state(intact, no3_ion, h_ion, flash, t_ion, ionized=True)
            key_loc(no3_ion, 0, (0.0, 0.0, 0.0))
            key_loc(no3_ion, t_ion, (0.0, 0.0, 0.0))

            target_y, target_dz = elec_spread_yz[i]
            no3_sep_x = -0.044 - dx
            no3_elec_x = -0.056 + (i % 3) * 0.007 - dx
            no3_local_y = target_y - dy
            key_loc(no3_ion, t_ion + IONIZATION_SEP_FRAMES, (no3_sep_x * 0.75, no3_local_y * 0.5, target_dz * 0.5))

            key_loc(h_ion, 0, h_start)
            key_loc(h_ion, t_ion, h_start)
            h_sep_x = 0.044 - dx
            h_elec_x = 0.056 - (i % 3) * 0.007 - dx
            h_local_y = -target_y - dy
            key_loc(h_ion, t_ion + IONIZATION_SEP_FRAMES, (h_sep_x * 0.75, h_local_y * 0.5, -target_dz * 0.5))

            f_mig_start = 240 if is_both else 200
            f_mig_span = 336 if is_both else 260
            for f in range(f_mig_start, FRAME_END_AR1 + 1, 24):
                u = min(1.0, max(0.0, (f - (t_ion + IONIZATION_SEP_FRAMES)) / max(24, f_mig_span - (t_ion + IONIZATION_SEP_FRAMES))))
                extra_approach = max(0.0, (f - f_mig_span) / max(1, FRAME_END_AR1 - f_mig_span)) * 0.007
                wave_y = math.sin(f * 0.08 + i * 1.1) * 0.010
                wave_z = math.cos(f * 0.065 + i * 0.9) * 0.007
                nx = no3_sep_x * 0.75 + (no3_elec_x - no3_sep_x * 0.75) * u - extra_approach + math.sin(f * 0.05 + i) * 0.005
                hx = h_sep_x * 0.75 + (h_elec_x - h_sep_x * 0.75) * u + extra_approach + math.cos(f * 0.05 + i) * 0.005
                key_loc(no3_ion, f, (nx, no3_local_y * u + wave_y, target_dz * u + wave_z))
                key_rot(no3_ion, f, (math.sin(f * 0.045 + i * 1.3) * 0.65, math.cos(f * 0.038 + i) * 0.55, math.sin(f * 0.05 + i * 0.7) * 0.85))
                key_loc(h_ion, f, (hx, h_local_y * u - wave_y, -target_dz * u - wave_z))

    if mode in ("ch3cooh", "both"):
        cx_w = 0.155 if is_both else 0.0
        if is_both:
            weak_events = [(456, 1), (456 + IONIZATION_EVENT_GAP, 2), (552, 3), (576, 2), (608, 3), (630, 2), (650, 1), (658, 2)]
            f_enter_s, f_enter_e, f_ion_s = 336, 408, 456
            ev_map = {1: (456, 576, 658), 4: (456 + IONIZATION_EVENT_GAP, 630, None), 2: (552, 650, None), 7: (608, None, None)}
        else:
            weak_events = [(88, 1), (88 + IONIZATION_EVENT_GAP, 2), (192, 3), (220, 2), (258, 3), (288, 2), (318, 1), (332, 2)]
            f_enter_s, f_enter_e, f_ion_s = 0, 56, 88
            ev_map = {1: (88, 220, 332), 4: (88 + IONIZATION_EVENT_GAP, 288, None), 2: (192, 318, None), 7: (258, None, None)}

        build_electrolyte_rig("Weak", cx_w, False, weak_events[0][0], weak_events)
        add_solvent_waters("Weak", cx_w, seed_base=501)

        for i, (dx, dy, dz) in enumerate(spaced_offsets):
            rng = random.Random(200 + i)
            start_loc = (cx_w + dx * 0.60, dy * 0.60, base_z + 0.132 + (i % 3) * 0.004)
            rest_loc = (cx_w + dx, dy, base_z + dz)
            mol_root, intact, acetate, h_ion, h_weak_start, flash = create_dissociable_ch3cooh(i, start_loc, mats, root, A_SCALE_AR1)

            animate_entry_and_brownian(mol_root, start_loc, rest_loc, rng, f_enter_s, f_enter_e, f_ion_s)
            for f in range(f_ion_s + 24, FRAME_END_AR1 + 1, 24):
                key_loc(mol_root, f, (
                    rest_loc[0] + math.sin(f * 0.055 + i) * 0.004 + rng.uniform(-0.002, 0.002),
                    rest_loc[1] + math.cos(f * 0.048 + i) * 0.004 + rng.uniform(-0.002, 0.002),
                    rest_loc[2] + math.sin(f * 0.040 + i * 1.3) * 0.003,
                ))
                key_rot(mol_root, f, (math.sin(f * 0.04 + i) * 0.12, math.cos(f * 0.035 + i) * 0.12, math.sin(f * 0.03 + i) * 0.10))

            key_dissociation_state(intact, acetate, h_ion, flash, 0, ionized=False)
            key_loc(acetate, 0, (0.0, 0.0, 0.0))
            key_loc(h_ion, 0, h_weak_start)

            ac_elec_x = -0.052 - dx
            h_elec_x = 0.054 - dx

            def drift_pair(f_start, f_end, phase, will_recombine: bool = False):
                # Recombining equilibrium pairs stay within local bulk collision radius instead of teleporting back from opposite electrodes
                span_frac = 0.34 if will_recombine else 1.0
                for f in range(f_start, f_end + 1, 16):
                    prog = (f - f_start) / max(1, f_end - f_start)
                    wy = math.sin(f * 0.08 + phase) * 0.008
                    wz = math.cos(f * 0.07 + phase) * 0.006
                    eff_ac = ac_elec_x * span_frac * (0.60 + 0.40 * prog)
                    eff_h = h_elec_x * span_frac * (0.60 + 0.40 * prog)
                    key_loc(acetate, f, (eff_ac, wy, wz))
                    key_rot(acetate, f, (math.sin(f * 0.05 + phase) * 0.5, math.cos(f * 0.04 + phase) * 0.45, math.sin(f * 0.06 + phase) * 0.6))
                    key_loc(h_ion, f, (eff_h, -wy, -wz))

            if i in ev_map:
                f_on1, f_off1, f_on2 = ev_map[i]
                key_dissociation_state(intact, acetate, h_ion, flash, f_on1, ionized=True)
                key_loc(acetate, f_on1, (0.0, 0.0, 0.0))
                key_loc(h_ion, f_on1, h_weak_start)
                if f_off1 is not None:
                    drift_pair(f_on1 + IONIZATION_SEP_FRAMES, f_off1 - 18, float(i), will_recombine=True)
                    key_loc(acetate, f_off1 - 2, (0.0, 0.0, 0.0))
                    key_loc(h_ion, f_off1 - 2, h_weak_start)
                    key_dissociation_state(intact, acetate, h_ion, flash, f_off1, ionized=False)
                    if f_on2 is not None:
                        key_dissociation_state(intact, acetate, h_ion, flash, f_on2, ionized=True)
                        key_loc(acetate, f_on2, (0.0, 0.0, 0.0))
                        key_loc(h_ion, f_on2, h_weak_start)
                        drift_pair(f_on2 + IONIZATION_SEP_FRAMES, FRAME_END_AR1, float(i) + 0.5, will_recombine=False)
                else:
                    drift_pair(f_on1 + IONIZATION_SEP_FRAMES, FRAME_END_AR1, float(i), will_recombine=False)

    export_both(base_name)


# ---------------------------------------------------------------------------
# SCENE 2: AR2 Bronsted-Lowry Proton Transfer (Exact RDKit / Diffraction v2)
# ---------------------------------------------------------------------------
def _build_bronsted_proton_transfer(mode: str, base_name: str) -> None:
    FRAME_END = 384  # 24.0s @ 16fps
    reset_scene(FRAME_END)
    mats = build_common_mats()
    root = add_empty("AR2_Root", (0.0, 0.0, 0.0))

    A_SCALE = 0.030
    R_H = atom_radius("H", A_SCALE)
    R_HP = atom_radius("H_plus", A_SCALE)  # STRICTLY smaller than R_H!
    R_N = atom_radius("N", A_SCALE)
    R_O = atom_radius("O", A_SCALE)
    R_C = atom_radius("C", A_SCALE)
    R_BOND = 0.11 * A_SCALE

    stage = make_material("StageDisc", (0.55, 0.80, 0.96, 0.16), roughness=0.2)
    add_cylinder("AqueousStage", 0.21, 0.006, (0.0, 0.0, 0.003), stage, parent=root, vertices=48)

    acid_root = add_empty("HNO3_Group" if mode == "hno3" else "CH3COOH_Group", (-0.115, 0.0, 0.095), parent=root)

    # Separate intact-acid geometry (before H+ leaves) & symmetric resonance conjugate-base geometry (after H+ leaves)
    intact_sub = add_empty("BL_Acid_Intact", (0.0, 0.0, 0.0), parent=acid_root)
    conj_sub = add_empty("BL_ConjBase_Res", (0.0, 0.0, 0.0), parent=acid_root)

    if mode == "hno3":
        pts = coords_hno3_ang()
        o_oh = pts["O_oh"] * A_SCALE
        o_t1 = pts["O_t1"] * A_SCALE
        o_t2 = pts["O_t2"] * A_SCALE
        h_acid_local = pts["H"] * A_SCALE

        add_sphere("BL_N", R_N, (0.0, 0.0, 0.0), mats["N"], parent=intact_sub, segments=16, rings=10)
        add_sphere("BL_O_oh", R_O, tuple(o_oh), mats["O"], parent=intact_sub, segments=16, rings=10)
        add_sphere("BL_O_t1", R_O, tuple(o_t1), mats["O"], parent=intact_sub, segments=16, rings=10)
        add_sphere("BL_O_t2", R_O, tuple(o_t2), mats["O"], parent=intact_sub, segments=16, rings=10)
        add_bond("BL_Bond_NO_oh", (0.0, 0.0, 0.0), tuple(o_oh), R_BOND, mats["bond"], parent=intact_sub)
        add_double_bond("BL_NO_DB", (0.0, 0.0, 0.0), tuple(o_t1), R_BOND * 0.72, 0.095 * A_SCALE, mats["bond_double"], intact_sub, normal_hint=(0, 1, 0))
        add_bond("BL_Bond_NO_t2", (0.0, 0.0, 0.0), tuple(o_t2), R_BOND, mats["bond"], parent=intact_sub)
        add_bond("BL_HNO3_OH_Bond", tuple(o_oh), tuple(h_acid_local), R_BOND, mats["bond"], parent=intact_sub)

        # Symmetric D3h NO3- conjugate base after deprotonation
        build_no3_resonance("BL_NO3_Res", (0.0, 0.0, 0.0), mats, conj_sub, A_SCALE, plane="XZ")
    else:
        pts = coords_ch3cooh_ang()
        c_me = pts["C_me"] * A_SCALE
        c_cb = pts["C_cb"] * A_SCALE
        o_dbl = pts["O_dbl"] * A_SCALE
        o_hyd = pts["O_hyd"] * A_SCALE
        h_acid_local = pts["H_acid"] * A_SCALE

        add_sphere("BL_C_Methyl", R_C, tuple(c_me), mats["C"], parent=intact_sub, segments=16, rings=10)
        add_sphere("BL_C_Carboxyl", R_C, tuple(c_cb), mats["C"], parent=intact_sub, segments=16, rings=10)
        add_bond("BL_Bond_CC", tuple(c_me), tuple(c_cb), R_BOND, mats["bond"], parent=intact_sub)
        for j, hp in enumerate(pts["H_me"]):
            h_xyz = tuple(hp * A_SCALE)
            add_sphere(f"BL_H_Me_{j}", R_H, h_xyz, mats["H"], parent=intact_sub, segments=12, rings=8)
            add_bond(f"BL_CH_{j}", tuple(c_me), h_xyz, R_BOND * 0.85, mats["bond"], parent=intact_sub)
        add_sphere("BL_O_CarboxylDbl", R_O, tuple(o_dbl), mats["O"], parent=intact_sub, segments=16, rings=10)
        add_sphere("BL_O_Hydroxyl", R_O, tuple(o_hyd), mats["O"], parent=intact_sub, segments=16, rings=10)
        add_double_bond("BL_CO_DB", tuple(c_cb), tuple(o_dbl), R_BOND * 0.72, 0.095 * A_SCALE, mats["bond_double"], intact_sub, normal_hint=(0, 1, 0))
        add_bond("BL_CO_Single", tuple(c_cb), tuple(o_hyd), R_BOND, mats["bond"], parent=intact_sub)
        add_bond("BL_Acetic_OH_Bond", tuple(o_hyd), tuple(h_acid_local), R_BOND, mats["bond"], parent=intact_sub)

        # Symmetric C2v CH3COO- conjugate base after deprotonation
        build_ch3coo_resonance("BL_Acetate_Res", (0.0, 0.0, 0.0), mats, conj_sub, A_SCALE)

    # H2O / H3O+ (right) — aligned cleanly so the two existing H2O hydrogens open smoothly into the 113 deg pyramid!
    wat_root = add_empty("H2O_Group", (0.115, 0.0, 0.095), parent=root)
    add_sphere("BL_O_Water", R_O, (0.0, 0.0, 0.0), mats["O"], parent=wat_root, segments=16, rings=10)

    w_pts = coords_h2o_ang()
    h2o_sub = add_empty("BL_H2O_Geom", (0.0, 0.0, 0.0), parent=wat_root)
    for k, hkey in enumerate(("H1", "H2"), start=1):
        hp = tuple(w_pts[hkey] * A_SCALE)
        add_sphere(f"BL_H2O_H{k}", R_H, hp, mats["H"], parent=h2o_sub, segments=12, rings=8)
        add_bond(f"BL_H2O_B{k}", (0.0, 0.0, 0.0), hp, R_BOND, mats["bond"], parent=h2o_sub)

    # Exact C3v 113 deg H3O+ with pyramid apex along -Y (slight tilt toward viewer) and H1/H2 on +X, incoming H3 on -X!
    h3o_pts = [p * A_SCALE for p in coords_h3o_ang()["H"]]
    h3o_sub = add_empty("BL_H3O_Geom", (0.0, 0.0, 0.0), parent=wat_root)
    for k, hp in enumerate(h3o_pts):
        m_h = mats["H_plus"] if k == 2 else mats["H"]
        add_sphere(f"BL_H3O_H{k+1}", R_H, tuple(hp), m_h, parent=h3o_sub, segments=12, rings=8)
        add_bond(f"BL_H3O_B{k+1}", (0.0, 0.0, 0.0), tuple(hp), R_BOND, mats["bond"], parent=h3o_sub)

    # ZERO H-ATOM DUPLICATION: intact_sub does NOT hold its own covalent H sphere; p_cov IS the sole bonded H until f=104!
    proton = add_empty("Proton_H_Plus", (0.0, 0.0, 0.0), parent=root)
    p_cov = add_sphere("BL_Proton_Cov", R_H, (0.0, 0.0, 0.0), mats["H"], parent=proton, segments=12, rings=8)
    p_ion = add_sphere("BL_Proton_Ion", R_HP, (0.0, 0.0, 0.0), mats["H_plus"], parent=proton, segments=12, rings=8)
    flash = add_sphere("BL_Transfer_Flash", 0.020, (0.0, 0.0, 0.095), mats["flash"], parent=root, segments=12, rings=8)

    acid_x0, acid_xm = -0.115, -0.068
    wat_x0, wat_xm = 0.115, 0.068
    p_start = Vector((acid_x0, 0.0, 0.095)) + h_acid_local
    p_depart = Vector((acid_xm, 0.0, 0.095)) + h_acid_local
    p_arrive = Vector((wat_xm, 0.0, 0.095)) + h3o_pts[2]

    if mode == "hno3":
        # Strong acid HNO3 (-> irreversible complete forward proton transfer!)
        key_loc(acid_root, 0, (acid_x0, 0.0, 0.095))
        key_loc(acid_root, 104, (acid_xm, 0.0, 0.095))
        key_loc(acid_root, 216, (acid_xm, 0.0, 0.095))
        key_loc(acid_root, 310, (-0.110, 0.0, 0.095))
        key_loc(acid_root, FRAME_END, (-0.110, 0.0, 0.095))
        key_rot(acid_root, 0, (0.0, 0.0, 0.0))
        key_rot(acid_root, 220, (0.0, 0.0, 0.0))
        key_rot(acid_root, FRAME_END, (0.22, 0.0, 0.65))

        key_loc(wat_root, 0, (wat_x0, 0.0, 0.095))
        key_loc(wat_root, 104, (wat_xm, 0.0, 0.095))
        key_loc(wat_root, 216, (wat_xm, 0.0, 0.095))
        key_loc(wat_root, 310, (0.110, 0.0, 0.095))
        key_loc(wat_root, FRAME_END, (0.110, 0.0, 0.095))
        key_rot(wat_root, 0, (0.0, 0.0, 0.0))
        key_rot(wat_root, 220, (0.0, 0.0, 0.0))
        key_rot(wat_root, FRAME_END, (-0.22, 0.0, -0.65))

        # Exact simultaneous switch at f=104 (zero overlap / zero duplicate H!)
        key_scale(intact_sub, 0, (1.0, 1.0, 1.0)); key_scale(intact_sub, 103, (1.0, 1.0, 1.0)); key_scale(intact_sub, 104, (0.001, 0.001, 0.001)); key_scale(intact_sub, FRAME_END, (0.001, 0.001, 0.001))
        key_scale(conj_sub, 0, (0.001, 0.001, 0.001)); key_scale(conj_sub, 103, (0.001, 0.001, 0.001)); key_scale(conj_sub, 104, (1.0, 1.0, 1.0)); key_scale(conj_sub, FRAME_END, (1.0, 1.0, 1.0))

        key_scale(h2o_sub, 0, (1.0, 1.0, 1.0)); key_scale(h2o_sub, 211, (1.0, 1.0, 1.0)); key_scale(h2o_sub, 212, (0.001, 0.001, 0.001)); key_scale(h2o_sub, FRAME_END, (0.001, 0.001, 0.001))
        key_scale(h3o_sub, 0, (0.001, 0.001, 0.001)); key_scale(h3o_sub, 211, (0.001, 0.001, 0.001)); key_scale(h3o_sub, 212, (1.0, 1.0, 1.0)); key_scale(h3o_sub, FRAME_END, (1.0, 1.0, 1.0))

        # Proton rides attached to HNO3 until f=104, THEN departs strictly at f=104 -> arrives f=211
        key_loc(proton, 0, tuple(p_start))
        key_loc(proton, 104, tuple(p_depart))
        for k in range(1, 12):
            frac = k / 12.0
            f = int(104 + frac * (211 - 104))
            pos = p_depart.lerp(p_arrive, frac) + Vector((0.0, 0.0, 0.020 * math.sin(frac * math.pi)))
            key_loc(proton, f, tuple(pos))
        key_loc(proton, 211, tuple(p_arrive))
        key_loc(proton, FRAME_END, tuple(p_arrive))

        key_scale(p_cov, 0, (1.0, 1.0, 1.0)); key_scale(p_cov, 103, (1.0, 1.0, 1.0)); key_scale(p_cov, 104, (0.001, 0.001, 0.001)); key_scale(p_cov, FRAME_END, (0.001, 0.001, 0.001))
        key_scale(p_ion, 0, (0.001, 0.001, 0.001)); key_scale(p_ion, 103, (0.001, 0.001, 0.001)); key_scale(p_ion, 104, (1.0, 1.0, 1.0))
        key_scale(p_ion, 211, (1.0, 1.0, 1.0)); key_scale(p_ion, 212, (0.001, 0.001, 0.001)); key_scale(p_ion, FRAME_END, (0.001, 0.001, 0.001))

        key_loc(flash, 0, tuple(p_arrive))
        key_scale(flash, 0, (0.001, 0.001, 0.001)); key_scale(flash, 206, (0.001, 0.001, 0.001))
        key_scale(flash, 212, (1.0, 1.0, 1.0)); key_scale(flash, 224, (0.001, 0.001, 0.001)); key_scale(flash, FRAME_END, (0.001, 0.001, 0.001))
    else:
        # Weak acid CH3COOH (<=> TRUE REVERSIBLE PROTON TRANSFER!):
        #   0..96: approach | 96..176: forward H+ transfer -> CH3COO- + H3O+
        #   176..256: brief conjugate hold & slight separation | 256..276: re-approach
        #   276..348: REVERSE H+ transfer (H3O+ -> CH3COO-) reforming intact CH3COOH + H2O (<=>)!
        key_loc(acid_root, 0, (acid_x0, 0.0, 0.095))
        key_loc(acid_root, 96, (acid_xm, 0.0, 0.095))
        key_loc(acid_root, 180, (acid_xm, 0.0, 0.095))
        key_loc(acid_root, 220, (-0.090, 0.0, 0.095))
        key_loc(acid_root, 268, (acid_xm, 0.0, 0.095))
        key_loc(acid_root, 352, (acid_xm, 0.0, 0.095))
        key_loc(acid_root, FRAME_END, (acid_x0, 0.0, 0.095))

        key_loc(wat_root, 0, (wat_x0, 0.0, 0.095))
        key_loc(wat_root, 96, (wat_xm, 0.0, 0.095))
        key_loc(wat_root, 180, (wat_xm, 0.0, 0.095))
        key_loc(wat_root, 220, (0.090, 0.0, 0.095))
        key_loc(wat_root, 268, (wat_xm, 0.0, 0.095))
        key_loc(wat_root, 352, (wat_xm, 0.0, 0.095))
        key_loc(wat_root, FRAME_END, (wat_x0, 0.0, 0.095))

        # Intact CH3COOH (0..95, then reforms at 348..384) vs CH3COO- (96..347)
        key_scale(intact_sub, 0, (1.0, 1.0, 1.0)); key_scale(intact_sub, 95, (1.0, 1.0, 1.0)); key_scale(intact_sub, 96, (0.001, 0.001, 0.001))
        key_scale(intact_sub, 347, (0.001, 0.001, 0.001)); key_scale(intact_sub, 348, (1.0, 1.0, 1.0)); key_scale(intact_sub, FRAME_END, (1.0, 1.0, 1.0))

        key_scale(conj_sub, 0, (0.001, 0.001, 0.001)); key_scale(conj_sub, 95, (0.001, 0.001, 0.001)); key_scale(conj_sub, 96, (1.0, 1.0, 1.0))
        key_scale(conj_sub, 347, (1.0, 1.0, 1.0)); key_scale(conj_sub, 348, (0.001, 0.001, 0.001)); key_scale(conj_sub, FRAME_END, (0.001, 0.001, 0.001))

        # H2O (0..175, then reforms at 272..384) vs H3O+ (176..271)
        key_scale(h2o_sub, 0, (1.0, 1.0, 1.0)); key_scale(h2o_sub, 175, (1.0, 1.0, 1.0)); key_scale(h2o_sub, 176, (0.001, 0.001, 0.001))
        key_scale(h2o_sub, 271, (0.001, 0.001, 0.001)); key_scale(h2o_sub, 272, (1.0, 1.0, 1.0)); key_scale(h2o_sub, FRAME_END, (1.0, 1.0, 1.0))

        key_scale(h3o_sub, 0, (0.001, 0.001, 0.001)); key_scale(h3o_sub, 175, (0.001, 0.001, 0.001)); key_scale(h3o_sub, 176, (1.0, 1.0, 1.0))
        key_scale(h3o_sub, 271, (1.0, 1.0, 1.0)); key_scale(h3o_sub, 272, (0.001, 0.001, 0.001)); key_scale(h3o_sub, FRAME_END, (0.001, 0.001, 0.001))

        # Proton trajectory: rides CH3COOH (0..96) -> flies forward (96..175) -> bonded in H3O+ (176..271) -> flies BACK (272..347) -> rides CH3COOH (348..384)
        key_loc(proton, 0, tuple(p_start))
        key_loc(proton, 96, tuple(p_depart))
        for k in range(1, 10):
            frac = k / 10.0
            f = int(96 + frac * (175 - 96))
            pos = p_depart.lerp(p_arrive, frac) + Vector((0.0, 0.0, 0.020 * math.sin(frac * math.pi)))
            key_loc(proton, f, tuple(pos))
        key_loc(proton, 175, tuple(p_arrive))
        key_loc(proton, 272, tuple(p_arrive))
        for k in range(1, 10):
            frac = k / 10.0
            f = int(272 + frac * (347 - 272))
            pos = p_arrive.lerp(p_depart, frac) + Vector((0.0, 0.0, -0.018 * math.sin(frac * math.pi)))
            key_loc(proton, f, tuple(pos))
        key_loc(proton, 348, tuple(p_depart))
        key_loc(proton, FRAME_END, tuple(p_start))

        key_scale(p_cov, 0, (1.0, 1.0, 1.0)); key_scale(p_cov, 95, (1.0, 1.0, 1.0)); key_scale(p_cov, 96, (0.001, 0.001, 0.001))
        key_scale(p_cov, 347, (0.001, 0.001, 0.001)); key_scale(p_cov, 348, (1.0, 1.0, 1.0)); key_scale(p_cov, FRAME_END, (1.0, 1.0, 1.0))

        key_scale(p_ion, 0, (0.001, 0.001, 0.001)); key_scale(p_ion, 95, (0.001, 0.001, 0.001)); key_scale(p_ion, 96, (1.0, 1.0, 1.0))
        key_scale(p_ion, 175, (1.0, 1.0, 1.0)); key_scale(p_ion, 176, (0.001, 0.001, 0.001))
        key_scale(p_ion, 271, (0.001, 0.001, 0.001)); key_scale(p_ion, 272, (1.0, 1.0, 1.0))
        key_scale(p_ion, 347, (1.0, 1.0, 1.0)); key_scale(p_ion, 348, (0.001, 0.001, 0.001)); key_scale(p_ion, FRAME_END, (0.001, 0.001, 0.001))

        # Two crisp flashes: forward protonation at p_arrive (f176) & reverse reprotonation at p_depart (f348)
        key_loc(flash, 0, tuple(p_arrive))
        key_loc(flash, 220, tuple(p_arrive))
        key_loc(flash, 270, tuple(p_depart))
        key_scale(flash, 0, (0.001, 0.001, 0.001)); key_scale(flash, 172, (0.001, 0.001, 0.001))
        key_scale(flash, 176, (1.0, 1.0, 1.0)); key_scale(flash, 188, (0.001, 0.001, 0.001))
        key_scale(flash, 344, (0.001, 0.001, 0.001)); key_scale(flash, 348, (1.0, 1.0, 1.0)); key_scale(flash, 360, (0.001, 0.001, 0.001))
        key_scale(flash, FRAME_END, (0.001, 0.001, 0.001))

    export_both(base_name)


# ---------------------------------------------------------------------------
# SCENE 3: AR3 Acid + CaCO3 Reaction (Round Test Tubes + Calcite Lattice + Charge-Balanced!)
# ---------------------------------------------------------------------------
def _build_ar3_scene(mode: str, base_name: str) -> None:
    is_both = mode == "both"
    FRAME_END = 384  # 24.0s @ 16fps
    F_TRANS = 128    # 8.0s macro -> molecular switch
    reset_scene(FRAME_END)
    mats = build_common_mats()
    root = add_empty("AR3_Root", (0.0, 0.0, 0.0))

    # --- Phase 1 (0..8 s): True U-Bottom Round Lab Test Tube(s) ---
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

        # CaCO3 solid granules settling into U-bottom
        pile = add_empty(f"{prefix}_CaCO3", (cx, 0.0, 0.190), parent=macro_root)
        offsets = [(-0.006, 0.004, 0.006), (0.006, -0.003, 0.007), (0.0, 0.004, 0.011), (-0.003, -0.005, 0.006)]
        for k, off in enumerate(offsets):
            add_sphere(f"{prefix}_Grain_{k}", 0.0062, off, mats["caco3"], parent=pile, segments=12, rings=8)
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
            bub = add_sphere(f"{prefix}_CO2_{b}", 0.0036 + (b % 2) * 0.0013, (bx, by, 0.028), mats["co2_bubble"], parent=macro_root, segments=12, rings=8)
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

    # --- Phase 2 (8..24 s): Calcite Ionic Lattice + Strictly Charge-Balanced Molecular Reaction ---
    mol_stage = add_empty("AR3_Molecular_Root", (0.0, 0.0, 0.0), parent=root)
    key_scale(mol_stage, 0, (0.001, 0.001, 0.001))
    key_scale(mol_stage, F_TRANS, (0.001, 0.001, 0.001))
    key_scale(mol_stage, F_TRANS + 8, (1.0, 1.0, 1.0))
    key_scale(mol_stage, FRAME_END, (1.0, 1.0, 1.0))

    bench_w = 0.50 if is_both else 0.30
    add_box("MolBench", (bench_w, 0.18, 0.008), (0.0, 0.0, 0.004), mats["base"], parent=mol_stage)
    add_cylinder("MolWaterSurface", 0.23 if is_both else 0.13, 0.0025, (0.0, 0.0, 0.145), mats["water"], parent=mol_stage, vertices=32)

    # UNIFIED Angstrom scale across EVERY species in AR 3!
    A_SCALE_AR3 = 0.0138
    R_CA = atom_radius("Ca", A_SCALE_AR3)
    R_HP = atom_radius("H_plus", A_SCALE_AR3)
    R_C = atom_radius("C", A_SCALE_AR3)
    R_O = atom_radius("O", A_SCALE_AR3)
    R_B = 0.11 * A_SCALE_AR3

    def build_co3_planar(name_prefix: str, loc, parent):
        """Symmetric D3h CO3^2- (120 deg, C-O = 1.284 A, 3 equal bonds + resonance ring)."""
        g = add_empty(name_prefix, loc, parent=parent)
        pts = coords_co3_ang()
        add_sphere(f"{name_prefix}_C", R_C, (0.0, 0.0, 0.0), mats["C"], parent=g, segments=12, rings=8)
        for k, oc in enumerate(pts["O"]):
            pos = tuple(oc * A_SCALE_AR3)
            add_sphere(f"{name_prefix}_O_{k}", R_O, pos, mats["O"], parent=g, segments=12, rings=8)
            add_bond(f"{name_prefix}_CB_{k}", (0.0, 0.0, 0.0), pos, R_B, mats["bond"], parent=g)
        add_resonance_ring(f"{name_prefix}_Res", 0.72 * A_SCALE_AR3, 0.055 * A_SCALE_AR3, mats["resonance"], g)
        return g

    def build_h2co3_intermediate(name_prefix: str, loc, parent):
        """Unstable carbonic acid intermediate H2CO3 (planar C2v: O=C(OH)2) formed before splitting into H2O + CO2."""
        g = add_empty(name_prefix, loc, parent=parent)
        add_sphere(f"{name_prefix}_C", R_C, (0.0, 0.0, 0.0), mats["C"], parent=g, segments=12, rings=8)
        # Carbonyl C=O along +X (1.21 A), two hydroxyl C-OH at +/-122 deg (1.34 A)
        o_dbl = Vector((1.21 * A_SCALE_AR3, 0.0, 0.0))
        a_oh = math.radians(122.0)
        o_h1 = Vector((1.34 * A_SCALE_AR3 * math.cos(a_oh), 1.34 * A_SCALE_AR3 * math.sin(a_oh), 0.0))
        o_h2 = Vector((1.34 * A_SCALE_AR3 * math.cos(-a_oh), 1.34 * A_SCALE_AR3 * math.sin(-a_oh), 0.0))
        # Bent O-H bonds (~106 deg, 0.97 A) with orange tracker H so students see the 2 attached protons!
        h1 = o_h1 + Vector((0.97 * A_SCALE_AR3 * math.cos(math.radians(16.0)), 0.97 * A_SCALE_AR3 * math.sin(math.radians(16.0)), 0.0))
        h2 = o_h2 + Vector((0.97 * A_SCALE_AR3 * math.cos(math.radians(-16.0)), 0.97 * A_SCALE_AR3 * math.sin(math.radians(-16.0)), 0.0))

        add_sphere(f"{name_prefix}_Odbl", R_O, tuple(o_dbl), mats["O"], parent=g, segments=12, rings=8)
        add_double_bond(f"{name_prefix}_C_Odbl", (0.0, 0.0, 0.0), tuple(o_dbl), 0.072 * A_SCALE_AR3, 0.090 * A_SCALE_AR3, mats["bond_double"], g, normal_hint=(0, 0, 1))
        for idx_o, (op, hp) in enumerate([(o_h1, h1), (o_h2, h2)]):
            add_sphere(f"{name_prefix}_Oh_{idx_o}", R_O, tuple(op), mats["O"], parent=g, segments=12, rings=8)
            add_bond(f"{name_prefix}_COh_{idx_o}", (0.0, 0.0, 0.0), tuple(op), R_B, mats["bond"], parent=g)
            add_sphere(f"{name_prefix}_H_{idx_o}", atom_radius("H", A_SCALE_AR3), tuple(hp), mats["H_plus"], parent=g, segments=10, rings=6)
            add_bond(f"{name_prefix}_OH_{idx_o}", tuple(op), tuple(hp), R_B * 0.9, mats["bond"], parent=g)
        return g

    def build_molecular_reaction_lane(prefix: str, lane_x: float, is_strong: bool):
        lane = add_empty(f"MolLane_{prefix}", (lane_x, 0.0, 0.0), parent=mol_stage)
        badge_mat = mats["strong_badge"] if is_strong else mats["weak_badge"]
        add_box(f"{prefix}_MolBadge", (0.19, 0.012, 0.004), (0.0, -0.075, 0.010), badge_mat, parent=lane)

        # Subtle crystal footprint pad on bench so full erosion (4/4 in HNO3 vs 1/4 in CH3COOH) is unmistakably clear!
        pad_mat = make_material(f"{prefix}_CrystalPad", (0.28, 0.32, 0.36, 1.0), roughness=0.7)
        add_box(f"{prefix}_CrystalPad", (0.078, 0.068, 0.003), (0.0, 0.0, 0.0095), pad_mat, parent=lane)

        # Helper to animate ONE full surface dissolution wave:
        #   solid (Ca2+ + CO3^2-) + 2 H+ -> [H2CO3 intermediate lifting off + Ca2+ detaching] -> H2O(l) + CO2(g) rising!
        def add_dissolution_wave(
            w_tag: str,
            co3_pos: tuple[float, float, float],
            ca_pos: tuple[float, float, float],
            h_starts: list[tuple[float, float, float]],
            f_start_attack: int,
            f_protonate: int,
            f_split: int,
            phase_seed: float,
        ):
            surf_co3 = build_co3_planar(f"{prefix}_{w_tag}_SurfCO3", co3_pos, lane)
            key_scale(surf_co3, F_TRANS, (1.0, 1.0, 1.0))
            key_scale(surf_co3, f_protonate - 1, (1.0, 1.0, 1.0))
            key_scale(surf_co3, f_protonate, (0.001, 0.001, 0.001))
            key_scale(surf_co3, FRAME_END, (0.001, 0.001, 0.001))

            # Ca2+ sits FIXED in crystal until f_protonate, then smoothly detaches & dissolves into solution!
            ca_obj = add_sphere(f"{prefix}_{w_tag}_DissolvingCa2", R_CA, ca_pos, mats["Ca2_plus"], parent=lane, segments=12, rings=8)
            key_loc(ca_obj, F_TRANS, ca_pos)
            key_loc(ca_obj, f_protonate, ca_pos)
            key_loc(ca_obj, f_split, (ca_pos[0] * 1.45, ca_pos[1] * 1.45, ca_pos[2] + 0.026))
            for f in range(f_split + 12, FRAME_END + 1, 22):
                u = (f - f_split) / max(1, FRAME_END - f_split)
                ang_ca = u * math.pi * 2.0 + phase_seed
                cx_f = ca_pos[0] * 1.3 + 0.044 * math.sin(ang_ca)
                cy_f = ca_pos[1] * 1.3 + 0.032 * math.cos(ang_ca * 0.9)
                cz_f = ca_pos[2] + 0.028 + 0.052 * min(1.0, u * 1.4) + 0.008 * math.sin(ang_ca * 1.4)
                key_loc(ca_obj, f, (cx_f, cy_f, min(0.132, cz_f)))

            # 2 Attacking H+ ions flying from solution onto the two oxygens of surface CO3^2-
            for h_idx, (sx, sy, sz) in enumerate(h_starts):
                hp = add_sphere(f"{prefix}_{w_tag}_AttackH_{h_idx}", R_HP, (sx, sy, sz), mats["H_plus"], parent=lane, segments=10, rings=6)
                key_loc(hp, F_TRANS, (sx, sy, sz))
                if f_start_attack > F_TRANS + 8:
                    for f in range(F_TRANS + 16, f_start_attack, 22):
                        ang_d = f * 0.05 + h_idx * 1.9 + phase_seed
                        key_loc(hp, f, (sx + 0.010 * math.cos(ang_d), sy + 0.008 * math.sin(ang_d), sz + 0.006 * math.sin(ang_d * 0.8)))
                key_loc(hp, f_start_attack, (sx, sy, sz))
                mid_f = (f_start_attack + f_protonate) // 2
                key_loc(hp, mid_f, ((sx + co3_pos[0]) * 0.5, (sy + co3_pos[1]) * 0.5, (sz + co3_pos[2] + 0.014) * 0.5))
                key_loc(hp, f_protonate, (co3_pos[0] - 0.008, co3_pos[1] + (0.011 if h_idx == 0 else -0.011), co3_pos[2] + 0.003))
                key_scale(hp, F_TRANS, (1.0, 1.0, 1.0))
                key_scale(hp, f_protonate - 1, (1.0, 1.0, 1.0))
                key_scale(hp, f_protonate, (0.001, 0.001, 0.001))
                key_scale(hp, FRAME_END, (0.001, 0.001, 0.001))

            # Unstable H2CO3 intermediate visible between f_protonate and f_split (lifting off crystal!)
            lift_pos = (co3_pos[0], co3_pos[1], co3_pos[2] + 0.022)
            h2co3 = build_h2co3_intermediate(f"{prefix}_{w_tag}_H2CO3", co3_pos, lane)
            key_scale(h2co3, F_TRANS, (0.001, 0.001, 0.001))
            key_scale(h2co3, f_protonate - 1, (0.001, 0.001, 0.001))
            key_scale(h2co3, f_protonate, (1.0, 1.0, 1.0))
            key_scale(h2co3, f_split - 1, (1.0, 1.0, 1.0))
            key_scale(h2co3, f_split, (0.001, 0.001, 0.001))
            key_scale(h2co3, FRAME_END, (0.001, 0.001, 0.001))
            key_loc(h2co3, f_protonate, co3_pos)
            key_loc(h2co3, (f_protonate + f_split) // 2, (co3_pos[0] + 0.003, co3_pos[1] - 0.003, co3_pos[2] + 0.012))
            key_loc(h2co3, f_split - 1, lift_pos)
            key_rot(h2co3, f_protonate, (0.0, 0.0, 0.0))
            key_rot(h2co3, f_split - 1, (0.28, -0.24, 0.35))

            # Crisp cleavage flash at f_split
            flash = add_sphere(f"{prefix}_{w_tag}_SplitFlash", 0.014, lift_pos, mats["flash"], parent=lane, segments=10, rings=6)
            key_scale(flash, 0, (0.001, 0.001, 0.001))
            key_scale(flash, f_split - 1, (0.001, 0.001, 0.001))
            key_scale(flash, f_split + 2, (1.28, 1.28, 1.28))
            key_scale(flash, f_split + 9, (0.001, 0.001, 0.001))
            key_scale(flash, FRAME_END, (0.001, 0.001, 0.001))

            # Product H2O(l) emerging from cleaved -OH side & drifting in aqueous solution
            h2o_start = (lift_pos[0] - 0.012, lift_pos[1] + 0.008, lift_pos[2])
            h2o_prod = build_h2o_bent(f"{prefix}_{w_tag}_ProdH2O", h2o_start, mats, lane, A_SCALE_AR3)
            key_scale(h2o_prod, F_TRANS, (0.001, 0.001, 0.001))
            key_scale(h2o_prod, f_split - 1, (0.001, 0.001, 0.001))
            key_scale(h2o_prod, f_split, (1.0, 1.0, 1.0))
            for f in range(f_split, FRAME_END + 1, 22):
                u = (f - f_split) / max(1, FRAME_END - f_split)
                sign_x = 1.0 if int(phase_seed) % 2 == 0 else -1.0
                key_loc(h2o_prod, f, (
                    h2o_start[0] - 0.026 * u * sign_x + 0.008 * math.sin(f * 0.06 + phase_seed),
                    h2o_start[1] + 0.020 * math.sin(u * math.pi + phase_seed),
                    min(0.128, h2o_start[2] + 0.044 * u),
                ))
                key_rot(h2o_prod, f, (u * 1.4, u * 1.8, u * 1.1))

            # Product CO2(g) linear 180 deg rising rapidly through z=0.145 water surface into air!
            co2_start = (lift_pos[0] + 0.010, lift_pos[1] - 0.006, lift_pos[2] + 0.004)
            co2_prod = build_co2_linear(f"{prefix}_{w_tag}_ProdCO2", co2_start, mats, lane, A_SCALE_AR3)
            key_scale(co2_prod, F_TRANS, (0.001, 0.001, 0.001))
            key_scale(co2_prod, f_split - 1, (0.001, 0.001, 0.001))
            key_scale(co2_prod, f_split, (1.0, 1.0, 1.0))
            rise_span = 76 if is_strong else 110
            for f in range(f_split, FRAME_END + 1, 16):
                u = min(1.0, (f - f_split) / rise_span)
                drift = max(0.0, (f - (f_split + rise_span)) / max(1, FRAME_END - f_split))
                key_loc(co2_prod, f, (
                    co2_start[0] + 0.014 * math.sin(u * math.pi * 2.0 + phase_seed) + 0.018 * drift * math.cos(phase_seed),
                    co2_start[1] + 0.008 * math.cos(u * math.pi * 1.5 + phase_seed),
                    co2_start[2] + 0.132 * u + 0.018 * drift,
                ))
                key_rot(co2_prod, f, (0.25 + u * 0.6, 0.35 + u * 0.8, 0.5 + u * 1.2))

        # 4-unit 2-layer Calcite Ionic Crystal (2 upper surface units + 2 lower units exposed as upper layer erodes!)
        # Upper layer (z = 0.047)
        u1_co3, u1_ca = ( 0.018,  0.016, 0.047), ( 0.018, -0.016, 0.047)
        u2_co3, u2_ca = (-0.018, -0.016, 0.047), (-0.018,  0.016, 0.047)
        # Lower layer (z = 0.022, checkerboard opposite charges directly beneath!)
        u3_co3, u3_ca = ( 0.018, -0.016, 0.022), ( 0.018,  0.016, 0.022)
        u4_co3, u4_ca = (-0.018,  0.016, 0.022), (-0.018, -0.016, 0.022)

        if is_strong:
            # HNO3 (8 total acid units = 8 H+ + 8 NO3-, sum q = 0 everywhere!):
            # FOUR rapid successive dissolution waves erode ALL 4/4 crystal units layer-by-layer (4 CO2 rising!)
            add_dissolution_wave(
                "Wave1", u1_co3, u1_ca,
                [(-0.044, 0.028, 0.106), (0.058, 0.010, 0.102)],
                f_start_attack=130, f_protonate=152, f_split=168, phase_seed=0.0,
            )
            add_dissolution_wave(
                "Wave2", u2_co3, u2_ca,
                [(-0.064, -0.026, 0.098), (0.022, -0.042, 0.112)],
                f_start_attack=166, f_protonate=194, f_split=210, phase_seed=1.5,
            )
            add_dissolution_wave(
                "Wave3", u3_co3, u3_ca,
                [(0.064, -0.032, 0.118), (-0.010, -0.048, 0.122)],
                f_start_attack=210, f_protonate=240, f_split=256, phase_seed=3.0,
            )
            add_dissolution_wave(
                "Wave4", u4_co3, u4_ca,
                [(-0.068, 0.034, 0.122), (0.046, 0.040, 0.126)],
                f_start_attack=256, f_protonate=288, f_split=304, phase_seed=4.5,
            )
        else:
            # CH3COOH (8 total acid units = 2 H+ + 2 CH3COO- + 6 intact CH3COOH, sum q = 0 everywhere!):
            # ONLY ONE slow wave erodes Unit 1 (1/4); Units 2, 3, 4 (75% of crystal!) stay SOLID & INTACT!
            add_dissolution_wave(
                "Wave1", u1_co3, u1_ca,
                [(-0.056, 0.026, 0.116), (0.064, 0.010, 0.114)],
                f_start_attack=144, f_protonate=248, f_split=276, phase_seed=0.8,
            )
            # Remaining 3 crystal units (75% of solid CaCO3) remain untouched & fixed!
            for tag_s, c_pos, ca_p in [("U2", u2_co3, u2_ca), ("U3", u3_co3, u3_ca), ("U4", u4_co3, u4_ca)]:
                build_co3_planar(f"{prefix}_{tag_s}_IntactCO3", c_pos, lane)
                add_sphere(f"{prefix}_{tag_s}_IntactCa", R_CA, ca_p, mats["Ca2_plus"], parent=lane, segments=12, rings=8)

            # 6 intact un-ionized CH3COOH molecules visibly showing weak acid stays mostly molecular!
            intact_spots = [
                (-0.072, -0.028, 0.088), ( 0.070,  0.026, 0.114), (-0.010, -0.048, 0.120),
                (-0.066,  0.036, 0.124), ( 0.066, -0.036, 0.084), ( 0.012,  0.046, 0.126),
            ]
            for m_i, (mx, my, mz) in enumerate(intact_spots):
                mol = build_intact_ch3cooh_static(f"{prefix}_IntactCH3COOH_{m_i}", (mx, my, mz), mats, lane, A_SCALE_AR3)
                for f in range(F_TRANS, FRAME_END + 1, 28):
                    ang = f * 0.032 + m_i * 1.4
                    key_loc(mol, f, (mx + 0.010 * math.cos(ang), my + 0.008 * math.sin(ang), min(0.132, mz + 0.007 * math.sin(ang * 0.8))))
                    key_rot(mol, f, (ang * 0.35, ang * 0.25, ang * 0.45))

        # Free anions (8 NO3- for HNO3 | 2 CH3COO- for CH3COOH) -> 100% charge balanced at every frame!
        if is_strong:
            anion_bases = [
                (-0.074,  0.032, 0.082), ( 0.072, -0.030, 0.088), ( 0.044,  0.042, 0.122), (-0.056, -0.042, 0.120),
                ( 0.004,  0.050, 0.094), (-0.076, -0.010, 0.110), ( 0.074,  0.014, 0.114), (-0.022, -0.052, 0.084),
            ]
        else:
            anion_bases = [
                (-0.054,  0.032, 0.094),
                ( 0.054, -0.026, 0.102),
            ]
        for a_i, (bx, by, bz) in enumerate(anion_bases):
            an = (
                build_no3_resonance(f"{prefix}_FreeNO3_{a_i}", (bx, by, bz), mats, lane, A_SCALE_AR3, plane="XZ")
                if is_strong
                else build_ch3coo_resonance(f"{prefix}_FreeAc_{a_i}", (bx, by, bz), mats, lane, A_SCALE_AR3)
            )
            for f in range(F_TRANS, FRAME_END + 1, 24):
                ang = f * 0.044 + a_i * 1.3
                key_loc(an, f, (
                    bx + 0.014 * math.cos(ang),
                    by + 0.012 * math.sin(ang * 1.15),
                    min(0.132, max(0.068, bz + 0.010 * math.sin(ang * 0.85))),
                ))
                key_rot(an, f, (ang * 0.65, ang * 0.45, ang * 0.85))

    if mode == "hno3":
        build_molecular_reaction_lane("HNO3", 0.0, is_strong=True)
    elif mode == "ch3cooh":
        build_molecular_reaction_lane("CH3COOH", 0.0, is_strong=False)
    else:
        build_molecular_reaction_lane("HNO3", -0.130, is_strong=True)
        build_molecular_reaction_lane("CH3COOH", 0.130, is_strong=False)

    export_both(base_name)


if __name__ == "__main__":
    if "--ar3-only" in sys.argv:
        _build_ar3_scene("hno3", "ar3_hno3")
        _build_ar3_scene("ch3cooh", "ar3_ch3cooh")
        _build_ar3_scene("both", "ar3_caco3_reaction")
        print("CHEMAR V2: AR3 (3 VARIANTS WITH H2CO3 DECOMPOSITION) EXPORTED SUCCESSFULLY.")
    elif "--ar1-ar2-only" in sys.argv:
        _build_ar1_scene("hno3", "ar1_hno3")
        _build_ar1_scene("ch3cooh", "ar1_ch3cooh")
        _build_ar1_scene("both", "ar1_acid_dissociation")
        _build_bronsted_proton_transfer("hno3", "ar2_bronsted_lowry")
        _build_bronsted_proton_transfer("ch3cooh", "ar2_ch3cooh")
        print("CHEMAR V2: AR1 (3) & AR2 (2, REVERSIBLE CH3COOH) RE-EXPORTED SUCCESSFULLY.")
    else:
        _build_ar1_scene("hno3", "ar1_hno3")
        _build_ar1_scene("ch3cooh", "ar1_ch3cooh")
        _build_ar1_scene("both", "ar1_acid_dissociation")
        _build_bronsted_proton_transfer("hno3", "ar2_bronsted_lowry")
        _build_bronsted_proton_transfer("ch3cooh", "ar2_ch3cooh")
        _build_ar3_scene("hno3", "ar3_hno3")
        _build_ar3_scene("ch3cooh", "ar3_ch3cooh")
        _build_ar3_scene("both", "ar3_caco3_reaction")
        print("CHEMAR V2: AR1 (3), AR2 (2), AR3 (3) EXPORTED SUCCESSFULLY.")

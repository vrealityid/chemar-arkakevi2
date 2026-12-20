"""
ChemAR v2 — Scientifically Audited CPK/Molymod Palette, Covalent/Ionic Radii,
Lab Glassware Builders (Beaker, Round-Bottom Test Tube, Conical Erlenmeyer Flask),
and iOS USDZ Transparency Post-Processor.
"""

import math
import os
import shutil
import tempfile
import zipfile

# Calm pedagogical animation FPS natively baked in GLB & USDZ
SIM_FPS = 16

# Standard CPK / Molymod colors (Client Revision Spec — Zero Orange H, Matte Silver Doff Na+/Ca2+):
# - O: Molymod Red (#e02426)
# - N: CPK Royal Blue (#3073f0)
# - C: Molymod Black (#17171c)
# - H (covalent & transferred H+): Molymod White (#f2f5fa) — NO orange anywhere
# - S: Molymod Yellow (#f2d11f)
# - Br: CPK Dark Red-Brown (#a62929)
# - Na+: Matte Silver-Grey Doff (#c2c7cc, non-glossy)
# - Ca2+: Matte Silver-Grey Doff (#c2c7cc, non-glossy)
MOLYMOD = {
    "O": (0.88, 0.14, 0.15, 1.0),
    "N": (0.19, 0.45, 0.94, 1.0),
    "C": (0.09, 0.09, 0.11, 1.0),
    "H_cov": (0.95, 0.96, 0.98, 1.0),
    "H_plus": (0.95, 0.96, 0.98, 1.0),
    "S": (0.95, 0.82, 0.12, 1.0),
    "Br": (0.65, 0.16, 0.16, 1.0),
    "Na_plus": (0.38, 0.41, 0.46, 1.0),
    "Ca2_plus": (0.38, 0.41, 0.46, 1.0),
    "Bond": (0.84, 0.86, 0.89, 1.0),
    "Bond_Double": (0.68, 0.73, 0.79, 1.0),
    "Bracket": (0.14, 0.18, 0.24, 1.0),
    "BadgeBg": (0.10, 0.13, 0.18, 1.0),
    "BadgeFg": (0.98, 0.99, 1.00, 1.0),
}

# Unified relative radius basis (normalized to client diameter table, H_cov = 3.0 cm -> 0.30):
#   H_plus (0.05 / 0.5 cm, momentary transfer only) < H_cov (0.30 / 3.0 cm)
#   < O (0.64 / 6.4 cm) < N (0.69 / 6.9 cm) < C (0.74 / 7.4 cm)
#   < Ca2+ (0.97 / 9.7 cm) < Na+ (0.99 / 9.9 cm)
ATOM_RADII_ANG = {
    "H_plus": 0.05,
    "H": 0.30,
    "H_cov": 0.30,
    "O": 0.64,
    "N": 0.69,
    "C": 0.74,
    "Ca": 0.97,
    "Na": 0.99,
    "S": 1.05,
    "Br": 1.14,
}

# Standard Ball-and-Stick multiplier applied uniformly to ATOM_RADII_ANG
BS_MULT = 0.58


def atom_radius(element: str, ang_scale: float, mult: float = BS_MULT) -> float:
    return ATOM_RADII_ANG[element] * mult * ang_scale


# Material name substrings -> UsdPreviewSurface overrides for iOS AR Quick Look
USDZ_TRANSPARENCY_RULES = [
    ("LabGlass", 0.11, 0.08, 0.0, 0.22),
    ("TubeGlass", 0.11, 0.08, 0.0, 0.22),
    ("ErlenmeyerGlass", 0.11, 0.08, 0.0, 0.22),
    ("Glass", 0.11, 0.08, 0.0, 0.22),
    ("WaterSolution", 0.06, 0.06, 0.0, 0.14),
    ("AcidLiq", 0.07, 0.06, 0.0, 0.14),
    ("Water", 0.06, 0.06, 0.0, 0.14),
    ("SolventO", 0.34, 0.22, 0.0, 0.18),
    ("SolventH", 0.34, 0.22, 0.0, 0.18),
    ("SolventBond", 0.30, 0.25, 0.0, 0.15),
    ("StageDisc", 0.16, 0.15, 0.0, 0.20),
    ("BulbOff", 0.24, 0.12, 0.0, 0.30),
    ("BulbHaloBright", 0.34, 0.10, 0.0, 0.10),
    ("BulbHaloDim", 0.14, 0.22, 0.0, 0.10),
    ("BulbHalo", 0.24, 0.15, 0.0, 0.10),
    ("ProtonFlash", 0.38, 0.10, 0.0, 0.10),
    ("CO2_Bubble", 0.38, 0.08, 0.0, 0.25),
    ("BTB_Yellow", 0.22, 0.08, 0.0, 0.18),
    ("BTB_Green", 0.22, 0.08, 0.0, 0.18),
    ("BTB_Blue", 0.22, 0.08, 0.0, 0.18),
    ("BTB_Grad", 0.22, 0.08, 0.0, 0.18),
    ("PiCloud_Yellow", 0.24, 0.18, 0.0, 0.12),
    ("PiCloud_Blue", 0.28, 0.18, 0.0, 0.12),
    ("ResonanceRing", 0.48, 0.20, 0.0, 0.20),
]


def _match_rule(shader_path: str):
    leaf = shader_path.split("/")[-2] if "/" in shader_path else shader_path
    for key, opacity, rough, met, spec in USDZ_TRANSPARENCY_RULES:
        if leaf == key or leaf.startswith(f"{key}.") or leaf.startswith(f"{key}_"):
            return opacity, rough, met, spec
    return None


def patch_usdz_transparency(usdz_path: str) -> dict[str, float]:
    """Patch transparent UsdPreviewSurface materials inside `usdz_path` so iOS Quick Look renders them clearly."""
    from pxr import Sdf, Usd, UsdShade, UsdUtils

    patched: dict[str, float] = {}
    tmp_dir = tempfile.mkdtemp(prefix="usdz_fix_")
    try:
        with zipfile.ZipFile(usdz_path, "r") as zf:
            zf.extractall(tmp_dir)

        root_layer_path = None
        for root_walk, _, files in os.walk(tmp_dir):
            for fname in files:
                if fname.endswith((".usdc", ".usda", ".usd")):
                    root_layer_path = os.path.join(root_walk, fname)
                    break
            if root_layer_path:
                break

        if not root_layer_path:
            raise RuntimeError(f"No USD layer found inside {usdz_path}")

        stage = Usd.Stage.Open(root_layer_path)
        stage.SetFramesPerSecond(float(SIM_FPS))
        stage.SetTimeCodesPerSecond(float(SIM_FPS))

        # Remove Blender's exported World DomeLight (references unsupported .exr & darkens iOS AR Quick Look)
        lights_to_remove = [
            prim.GetPath()
            for prim in stage.Traverse()
            if prim.GetTypeName() in ("DomeLight", "DistantLight", "RectLight", "SphereLight")
        ]
        for lpath in lights_to_remove:
            stage.RemovePrim(lpath)

        for prim in stage.Traverse():
            if not prim.IsA(UsdShade.Shader):
                continue
            p_str = str(prim.GetPath())
            rule = _match_rule(p_str)
            if rule is None:
                continue
            opacity, rough, met, spec = rule
            shader = UsdShade.Shader(prim)
            for inp_name, val in [
                ("opacity", opacity),
                ("roughness", rough),
                ("metallic", met),
                ("specular", spec),
            ]:
                inp = shader.GetInput(inp_name)
                if not inp:
                    inp = shader.CreateInput(inp_name, Sdf.ValueTypeNames.Float)
                inp.Set(float(val))
            thresh = shader.GetInput("opacityThreshold")
            if thresh:
                thresh.Set(0.0)
            patched[p_str] = opacity

        stage.GetRootLayer().Save()

        # Remove any extracted .exr files (unsupported by Apple iOS AR Quick Look)
        for root_walk, _, files in os.walk(tmp_dir):
            for fname in files:
                if fname.lower().endswith(".exr"):
                    try:
                        os.remove(os.path.join(root_walk, fname))
                    except OSError:
                        pass

        repacked = os.path.join(tmp_dir, "repacked.usdz")
        ok = UsdUtils.CreateNewUsdzPackage(Sdf.AssetPath(root_layer_path), repacked)
        if not ok or not os.path.exists(repacked):
            raise RuntimeError(f"CreateNewUsdzPackage failed for {usdz_path}")
        shutil.copyfile(repacked, usdz_path)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    verify_stage = Usd.Stage.Open(usdz_path)
    verified: dict[str, float] = {}
    for prim in verify_stage.Traverse():
        if prim.IsA(UsdShade.Shader):
            p_str = str(prim.GetPath())
            if p_str in patched:
                verified[p_str] = float(UsdShade.Shader(prim).GetInput("opacity").Get())
    return verified


def _smooth(obj):
    for poly in obj.data.polygons:
        poly.use_smooth = True


def add_open_beaker_shell(
    bpy_mod,
    prefix: str,
    cx: float,
    cy: float,
    base_z: float,
    radius: float,
    height: float,
    glass_mat,
    liquid_mat=None,
    liquid_ratio: float = 0.72,
    parent=None,
    vertices: int = 32,
):
    """Single-wall open-top cylindrical beaker + bottom disc + rim + optional liquid."""
    bpy = bpy_mod

    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=0.003, location=(cx, cy, base_z + 0.0015))
    bot = bpy.context.active_object
    bot.name = f"{prefix}_BeakerBottom"
    _smooth(bot)
    bot.data.materials.append(glass_mat)
    if parent is not None:
        bot.parent = parent

    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices,
        radius=radius,
        depth=height,
        end_fill_type="NOTHING",
        location=(cx, cy, base_z + height * 0.5),
    )
    wall = bpy.context.active_object
    wall.name = f"{prefix}_BeakerWall"
    _smooth(wall)
    wall.data.materials.append(glass_mat)
    if parent is not None:
        wall.parent = parent

    bpy.ops.mesh.primitive_torus_add(
        major_radius=radius,
        minor_radius=0.0022,
        major_segments=vertices,
        minor_segments=10,
        location=(cx, cy, base_z + height),
    )
    rim = bpy.context.active_object
    rim.name = f"{prefix}_BeakerRim"
    _smooth(rim)
    rim.data.materials.append(glass_mat)
    if parent is not None:
        rim.parent = parent

    liq = None
    if liquid_mat is not None:
        liq_h = height * liquid_ratio
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=max(24, vertices - 4),
            radius=radius - 0.004,
            depth=liq_h,
            location=(cx, cy, base_z + 0.004 + liq_h * 0.5),
        )
        liq = bpy.context.active_object
        liq.name = f"{prefix}_Liquid"
        _smooth(liq)
        liq.data.materials.append(liquid_mat)
        if parent is not None:
            liq.parent = parent
    return liq


def add_round_test_tube(
    bpy_mod,
    prefix: str,
    cx: float,
    cy: float,
    base_z: float,
    radius: float,
    height: float,
    glass_mat,
    liquid_mat=None,
    liquid_ratio: float = 0.68,
    parent=None,
    vertices: int = 28,
):
    """True U-bottom (hemisphere) lab test tube + open cylinder wall + rolled rim + matching round liquid."""
    import bmesh

    bpy = bpy_mod
    cyl_h = max(0.02, height - radius)

    # 1) Hemisphere bottom mesh (clean single-surface glass, zero internal overlap)
    mesh_bot = bpy.data.meshes.new(f"{prefix}_TubeBottomMesh")
    bm = bmesh.new()
    rings = 10
    ring_verts = []
    for r_idx in range(1, rings + 1):
        theta = (math.pi * 0.5) * (r_idx / rings)  # 0 at bottom pole, pi/2 at equator
        z_local = radius - radius * math.cos(theta)
        r_ring = radius * math.sin(theta)
        ring = [
            bm.verts.new((r_ring * math.cos(2 * math.pi * k / vertices), r_ring * math.sin(2 * math.pi * k / vertices), z_local))
            for k in range(vertices)
        ]
        ring_verts.append(ring)
    pole = bm.verts.new((0.0, 0.0, 0.0))
    for k in range(vertices):
        bm.faces.new((pole, ring_verts[0][(k + 1) % vertices], ring_verts[0][k]))
    for r_idx in range(rings - 1):
        for k in range(vertices):
            k2 = (k + 1) % vertices
            bm.faces.new((ring_verts[r_idx][k], ring_verts[r_idx][k2], ring_verts[r_idx + 1][k2], ring_verts[r_idx + 1][k]))
    bm.normal_update()
    bm.to_mesh(mesh_bot)
    bm.free()

    bot_obj = bpy.data.objects.new(f"{prefix}_TubeBottom", mesh_bot)
    bpy.context.scene.collection.objects.link(bot_obj)
    bot_obj.location = (cx, cy, base_z)
    _smooth(bot_obj)
    bot_obj.data.materials.append(glass_mat)
    if parent is not None:
        bot_obj.parent = parent

    # 2) Open cylinder body starting at equator z = base_z + radius
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices,
        radius=radius,
        depth=cyl_h,
        end_fill_type="NOTHING",
        location=(cx, cy, base_z + radius + cyl_h * 0.5),
    )
    wall = bpy.context.active_object
    wall.name = f"{prefix}_TubeWall"
    _smooth(wall)
    wall.data.materials.append(glass_mat)
    if parent is not None:
        wall.parent = parent

    # 3) Rolled glass rim
    bpy.ops.mesh.primitive_torus_add(
        major_radius=radius,
        minor_radius=0.0020,
        major_segments=vertices,
        minor_segments=10,
        location=(cx, cy, base_z + height),
    )
    rim = bpy.context.active_object
    rim.name = f"{prefix}_TubeRim"
    _smooth(rim)
    rim.data.materials.append(glass_mat)
    if parent is not None:
        rim.parent = parent

    # 4) Matching U-bottom liquid volume
    liq = None
    if liquid_mat is not None:
        lr = radius - 0.0028
        liq_total_h = height * liquid_ratio
        liq_cyl_h = max(0.01, liq_total_h - lr)

        mesh_l = bpy.data.meshes.new(f"{prefix}_TubeLiqMesh")
        bm_l = bmesh.new()
        l_rings = []
        for r_idx in range(1, 9):
            theta = (math.pi * 0.5) * (r_idx / 8)
            zl = lr - lr * math.cos(theta)
            rr = lr * math.sin(theta)
            l_rings.append([
                bm_l.verts.new((rr * math.cos(2 * math.pi * k / vertices), rr * math.sin(2 * math.pi * k / vertices), zl))
                for k in range(vertices)
            ])
        top_ring = [
            bm_l.verts.new((lr * math.cos(2 * math.pi * k / vertices), lr * math.sin(2 * math.pi * k / vertices), lr + liq_cyl_h))
            for k in range(vertices)
        ]
        l_rings.append(top_ring)
        l_pole = bm_l.verts.new((0.0, 0.0, 0.0))
        top_ctr = bm_l.verts.new((0.0, 0.0, lr + liq_cyl_h))
        for k in range(vertices):
            k2 = (k + 1) % vertices
            bm_l.faces.new((l_pole, l_rings[0][k2], l_rings[0][k]))
            bm_l.faces.new((top_ctr, top_ring[k], top_ring[k2]))
        for r_idx in range(len(l_rings) - 1):
            for k in range(vertices):
                k2 = (k + 1) % vertices
                bm_l.faces.new((l_rings[r_idx][k], l_rings[r_idx][k2], l_rings[r_idx + 1][k2], l_rings[r_idx + 1][k]))
        bm_l.normal_update()
        bm_l.to_mesh(mesh_l)
        bm_l.free()

        liq = bpy.data.objects.new(f"{prefix}_TubeLiquid", mesh_l)
        bpy.context.scene.collection.objects.link(liq)
        liq.location = (cx, cy, base_z + 0.0025)
        _smooth(liq)
        liq.data.materials.append(liquid_mat)
        if parent is not None:
            liq.parent = parent
    return liq


def add_erlenmeyer_shell(
    bpy_mod,
    prefix: str,
    cx: float,
    cy: float,
    base_z: float,
    bottom_r: float,
    neck_r: float,
    body_h: float,
    neck_h: float,
    glass_mat,
    parent=None,
    vertices: int = 36,
):
    """True conical Erlenmeyer flask (flat base + conical body + cylindrical neck + rolled lip)."""
    bpy = bpy_mod

    # 1) Flat bottom disc
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=bottom_r, depth=0.003, location=(cx, cy, base_z + 0.0015))
    bot = bpy.context.active_object
    bot.name = f"{prefix}_FlaskBottom"
    _smooth(bot)
    bot.data.materials.append(glass_mat)
    if parent is not None:
        bot.parent = parent

    # 2) Conical frustum body (open top & bottom to avoid double walls)
    bpy.ops.mesh.primitive_cone_add(
        vertices=vertices,
        radius1=bottom_r,
        radius2=neck_r,
        depth=body_h,
        end_fill_type="NOTHING",
        location=(cx, cy, base_z + body_h * 0.5),
    )
    cone = bpy.context.active_object
    cone.name = f"{prefix}_FlaskCone"
    _smooth(cone)
    cone.data.materials.append(glass_mat)
    if parent is not None:
        cone.parent = parent

    # 3) Cylindrical neck
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices,
        radius=neck_r,
        depth=neck_h,
        end_fill_type="NOTHING",
        location=(cx, cy, base_z + body_h + neck_h * 0.5),
    )
    neck = bpy.context.active_object
    neck.name = f"{prefix}_FlaskNeck"
    _smooth(neck)
    neck.data.materials.append(glass_mat)
    if parent is not None:
        neck.parent = parent

    # 4) Rolled lip torus
    bpy.ops.mesh.primitive_torus_add(
        major_radius=neck_r,
        minor_radius=0.0022,
        major_segments=vertices,
        minor_segments=10,
        location=(cx, cy, base_z + body_h + neck_h),
    )
    rim = bpy.context.active_object
    rim.name = f"{prefix}_FlaskRim"
    _smooth(rim)
    rim.data.materials.append(glass_mat)
    if parent is not None:
        rim.parent = parent


def add_erlenmeyer_liquid(
    bpy_mod,
    name: str,
    cx: float,
    cy: float,
    base_z: float,
    bottom_r: float,
    neck_r: float,
    body_h: float,
    liq_h: float,
    liquid_mat,
    parent=None,
    vertices: int = 32,
):
    """Conical frustum liquid fitting snugly inside an Erlenmeyer flask with local origin at z=0 (bottom)."""
    import bmesh

    bpy = bpy_mod
    r_bot = bottom_r - 0.0035
    frac = min(0.95, liq_h / body_h)
    r_top = (bottom_r + (neck_r - bottom_r) * frac) - 0.0035

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm = bmesh.new()
    bot_ring = [
        bm.verts.new((r_bot * math.cos(2 * math.pi * k / vertices), r_bot * math.sin(2 * math.pi * k / vertices), 0.0))
        for k in range(vertices)
    ]
    top_ring = [
        bm.verts.new((r_top * math.cos(2 * math.pi * k / vertices), r_top * math.sin(2 * math.pi * k / vertices), liq_h))
        for k in range(vertices)
    ]
    b_ctr = bm.verts.new((0.0, 0.0, 0.0))
    t_ctr = bm.verts.new((0.0, 0.0, liq_h))
    for k in range(vertices):
        k2 = (k + 1) % vertices
        bm.faces.new((b_ctr, bot_ring[k2], bot_ring[k]))
        bm.faces.new((t_ctr, top_ring[k], top_ring[k2]))
        bm.faces.new((bot_ring[k], bot_ring[k2], top_ring[k2], top_ring[k]))
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = (cx, cy, base_z + 0.003)
    _smooth(obj)
    obj.data.materials.append(liquid_mat)
    if parent is not None:
        obj.parent = parent
    return obj


# ---------------------------------------------------------------------------
# 3D Ion Square Brackets [ ... ] & Charge Badges (+, -, 2+, 2-)
# Lightweight pure-bmesh meshes that export cleanly to both GLB & iOS USDZ!
# ---------------------------------------------------------------------------
def _bm_add_box(bm, cx: float, cy: float, cz: float, sx: float, sy: float, sz: float):
    """Append an axis-aligned rectangular prism into an existing bmesh."""
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    verts = [
        bm.verts.new((cx - hx, cy - hy, cz - hz)),
        bm.verts.new((cx + hx, cy - hy, cz - hz)),
        bm.verts.new((cx + hx, cy + hy, cz - hz)),
        bm.verts.new((cx - hx, cy + hy, cz - hz)),
        bm.verts.new((cx - hx, cy - hy, cz + hz)),
        bm.verts.new((cx + hx, cy - hy, cz + hz)),
        bm.verts.new((cx + hx, cy + hy, cz + hz)),
        bm.verts.new((cx - hx, cy + hy, cz + hz)),
    ]
    faces = [
        (0, 3, 2, 1),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (2, 3, 7, 6),
        (0, 4, 7, 3),
        (1, 2, 6, 5),
    ]
    for f_idx in faces:
        bm.faces.new(tuple(verts[i] for i in f_idx))


def _build_glyph_strokes(charge_str: str, r: float):
    """Return list of (cx, cz, sx, sz) stroke rectangles in badge-local XZ plane for '+', '-', '2+', '2-'."""
    t = r * 0.24
    if charge_str == "+":
        L = r * 1.12
        return [
            (0.0, 0.0, L, t),
            (0.0, 0.0, t, L),
        ]
    if charge_str in ("-", "−"):
        L = r * 1.12
        return [(0.0, 0.0, L, t)]
    # Two-character badges: '2+' or '2-'
    tw = r * 0.16
    # Digit '2' centered at x = -0.34*r, height = 0.88*r, width = 0.50*r
    x2 = -0.34 * r
    w2 = 0.50 * r
    h2 = 0.88 * r
    half_h = h2 * 0.5
    half_w = w2 * 0.5
    strokes = [
        (x2, half_h - tw * 0.5, w2, tw),                        # top bar
        (x2 + half_w - tw * 0.5, half_h * 0.5, tw, half_h),     # upper-right vertical
        (x2, 0.0, w2, tw),                                      # middle bar
        (x2 - half_w + tw * 0.5, -half_h * 0.5, tw, half_h),    # lower-left vertical
        (x2, -half_h + tw * 0.5, w2, tw),                       # bottom bar
    ]
    xs = 0.36 * r
    ls = 0.54 * r
    strokes.append((xs, 0.0, ls, tw))
    if "+" in charge_str:
        strokes.append((xs, 0.0, tw, ls))
    return strokes


def add_charge_badge_3d(
    bpy_mod,
    prefix: str,
    loc: tuple[float, float, float],
    radius: float,
    charge_str: str,
    bg_mat,
    fg_mat,
    parent=None,
):
    """Create a dark circular 3D charge badge with double-sided crisp white glyph ('+', '-', '2+', '2-')."""
    import bmesh

    bpy = bpy_mod
    depth = max(radius * 0.34, 0.0004)
    badge_root = bpy.data.objects.new(f"{prefix}_ChargeBadge", None)
    bpy.context.scene.collection.objects.link(badge_root)
    badge_root.location = loc
    if parent is not None:
        badge_root.parent = parent

    # Circular disc facing -Y / +Y (upright in XZ plane)
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=16,
        radius=radius,
        depth=depth,
        location=(0.0, 0.0, 0.0),
        rotation=(math.pi * 0.5, 0.0, 0.0),
    )
    disc = bpy.context.active_object
    disc.name = f"{prefix}_BadgeDisc"
    _smooth(disc)
    disc.data.materials.append(bg_mat)
    disc.parent = badge_root

    # Single merged bmesh glyph protruding cleanly on BOTH front (-Y) and back (+Y)
    glyph_mesh = bpy.data.meshes.new(f"{prefix}_GlyphMesh")
    bm = bmesh.new()
    glyph_y = depth * 1.24
    for cx, cz, sx, sz in _build_glyph_strokes(charge_str, radius):
        _bm_add_box(bm, cx, 0.0, cz, sx, glyph_y, sz)
    bm.normal_update()
    bm.to_mesh(glyph_mesh)
    bm.free()

    glyph_obj = bpy.data.objects.new(f"{prefix}_BadgeGlyph", glyph_mesh)
    bpy.context.scene.collection.objects.link(glyph_obj)
    glyph_obj.data.materials.append(fg_mat)
    glyph_obj.parent = badge_root
    return badge_root


def add_ion_bracket_3d(
    bpy_mod,
    prefix: str,
    half_w: float,
    half_h: float,
    charge_str: str,
    bracket_mat,
    badge_bg_mat,
    badge_fg_mat,
    parent=None,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    plane: str = "XZ",
    badge_scale: float = 1.0,
):
    """Create 3D square brackets [ ... ] + single top-right charge badge around a polyatomic ion."""
    import bmesh

    bpy = bpy_mod
    cx0, cy0, cz0 = center
    grp = bpy.data.objects.new(f"{prefix}_BracketGrp", None)
    bpy.context.scene.collection.objects.link(grp)
    grp.location = (cx0, cy0, cz0)
    if plane == "XY":
        grp.rotation_euler = (-math.pi * 0.5, 0.0, 0.0)
    if parent is not None:
        grp.parent = parent

    t = max(min(half_w, half_h) * 0.085, 0.00075)
    cap = max(half_w * 0.24, t * 2.4)
    mesh = bpy.data.meshes.new(f"{prefix}_BracketMesh")
    bm = bmesh.new()
    # Left bracket '['
    _bm_add_box(bm, -half_w, 0.0, 0.0, t, t, half_h * 2.0)
    _bm_add_box(bm, -half_w + cap * 0.5 - t * 0.5, 0.0, half_h - t * 0.5, cap, t, t)
    _bm_add_box(bm, -half_w + cap * 0.5 - t * 0.5, 0.0, -half_h + t * 0.5, cap, t, t)
    # Right bracket ']'
    _bm_add_box(bm, half_w, 0.0, 0.0, t, t, half_h * 2.0)
    _bm_add_box(bm, half_w - cap * 0.5 + t * 0.5, 0.0, half_h - t * 0.5, cap, t, t)
    _bm_add_box(bm, half_w - cap * 0.5 + t * 0.5, 0.0, -half_h + t * 0.5, cap, t, t)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    b_obj = bpy.data.objects.new(f"{prefix}_Brackets", mesh)
    bpy.context.scene.collection.objects.link(b_obj)
    b_obj.data.materials.append(bracket_mat)
    b_obj.parent = grp

    badge_r = max(min(half_w, half_h) * 0.34, 0.0032) * badge_scale
    badge_loc = (half_w + badge_r * 0.85, 0.0, half_h + badge_r * 0.15)
    add_charge_badge_3d(bpy, f"{prefix}_Badge", badge_loc, badge_r, charge_str, badge_bg_mat, badge_fg_mat, parent=grp)
    return grp


def add_monoatomic_badge_3d(
    bpy_mod,
    prefix: str,
    sphere_r: float,
    charge_str: str,
    badge_bg_mat,
    badge_fg_mat,
    parent=None,
    badge_scale: float = 1.0,
):
    """Create a single top-right charge badge for monoatomic ions (Na+, Ca2+, momentary H+) without brackets."""
    badge_r = max(sphere_r * 0.52, 0.0030) * badge_scale
    loc = (sphere_r * 0.92 + badge_r * 0.35, -sphere_r * 0.25, sphere_r * 0.82 + badge_r * 0.15)
    return add_charge_badge_3d(bpy_mod, prefix, loc, badge_r, charge_str, badge_bg_mat, badge_fg_mat, parent=parent)


# ---------------------------------------------------------------------------
# Continuous Animation Helpers (Zero Pop, Zero Blink, Dynamic Elastic Bonds)
# ---------------------------------------------------------------------------
def smoothstep(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def create_unit_bond(bpy_mod, name: str, radius: float, mat, parent=None):
    """Create a depth=1.0 Z-aligned cylinder at origin so scaling Z by distance connects any two moving atoms."""
    bpy = bpy_mod
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=radius, depth=1.0, location=(0.0, 0.0, 0.0))
    obj = bpy.context.active_object
    obj.name = name
    _smooth(obj)
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def key_dynamic_bond(
    bond_obj,
    frame: int,
    p1,
    p2,
    thickness: float = 1.0,
    prev_euler=None,
):
    """Keyframe a unit bond to span smoothly from p1 to p2 with radial thickness factor [0.001..1.0]."""
    from mathutils import Vector

    v1, v2 = Vector(p1), Vector(p2)
    diff = v2 - v1
    dist = diff.length
    mid = (v1 + v2) * 0.5
    if dist < 1e-6:
        bond_obj.location = tuple(mid)
        bond_obj.scale = (0.001, 0.001, 0.001)
        bond_obj.keyframe_insert(data_path="location", frame=frame)
        bond_obj.keyframe_insert(data_path="scale", frame=frame)
        return prev_euler

    quat = diff.to_track_quat("Z", "Y")
    euler = quat.to_euler("XYZ", prev_euler) if prev_euler is not None else quat.to_euler("XYZ")
    t_eff = max(0.001, float(thickness))
    z_eff = max(0.001, float(dist)) if t_eff > 0.02 else 0.001

    bond_obj.location = tuple(mid)
    bond_obj.rotation_euler = tuple(euler)
    bond_obj.scale = (t_eff, t_eff, z_eff)
    bond_obj.keyframe_insert(data_path="location", frame=frame)
    bond_obj.keyframe_insert(data_path="rotation_euler", frame=frame)
    bond_obj.keyframe_insert(data_path="scale", frame=frame)
    return euler

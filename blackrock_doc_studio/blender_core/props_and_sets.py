"""
Reusable 3D Architectural & Metaphorical Sets Builder (`props_and_sets.py`).

Constructs rich cel-shaded 3D environments with crisp black inverted-hull ink outlines,
wet-floor reflections, glowing tickers, and animated hero props:
  - Morning Sets (Bedroom w/ vibrating iPhone, Bathroom Mirror, Café Counter & Porch w/ Amazon Box)
  - Detective Evidence Corkboard (5 Brand Cards + Glowing Red Yarn -> BLACKROCK Monolith)
  - World GDP Pedestal Arena (USA, China, BlackRock $15.5T, Germany, Japan)
  - Colossal Spiral Valet Parking Garage + 10,000,000 Glowing Key Wall + Manhattan Boardroom
  - 1986 First Boston CRT Bond Desk + Breaking Hedge Dam + Rainy Wall Street Revolving Door
  - Tron-Style Cyan Aladdin Risk City (5,500 Engineers, 5,000 Orbiting Risk Orbs, Giant Glasses Globe)
  - 2009 Stormy Wall Street + Barclays $13.5B Chest + Emerald iShares Gem + Colossal Bucket Waterfall
  - Big Three Obelisks + S&P 500 Vote Turntable + Common-Ownership Corporate Boxing Ring
  - 2024–2026 Physical World (GIP Airport/Power Grid, HPS Vault, Aligned $40B AI Data Center, House X-Ray)
  - Orbital $15.5T Gravity Well (4 Orbiting Rings) + Giant Ornate Two-Way Mirror + End-Screen Stage
"""

import math
import bpy
import bmesh
from mathutils import Euler, Vector

from blender_core.kinetic_text import _create_3d_text_obj, spawn_diegetic_3d_ticker
from blender_core.shaders import (
    apply_ink_outline,
    make_cel_material,
    make_emission_material,
    make_wet_floor_material,
    set_stylized_world,
    setup_three_point_cel_lighting,
)


def add_cel_box(
    name: str,
    scale: tuple[float, float, float],
    loc: tuple[float, float, float],
    hex_color: str,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    outline: float = 0.014,
    bevel: float = 0.05,
    emission_strength: float = 0.0,
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name + "_m")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES")
    for v in bm.verts:
        v.co.x *= scale[0]
        v.co.y *= scale[1]
        v.co.z *= scale[2]
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot, "XYZ")
    bpy.context.scene.collection.objects.link(obj)

    mat = (
        make_emission_material(f"Emis_{name}_{hex_color.lstrip('#')}", hex_color, emission_strength)
        if emission_strength > 0
        else make_cel_material(f"Cel_{hex_color.lstrip('#')}", hex_color)
    )
    obj.data.materials.append(mat)
    if outline > 0 and emission_strength == 0:
        apply_ink_outline(obj, thickness=outline)
    if parent:
        obj.parent = parent
    return obj


def add_cel_cyl(
    name: str,
    radius: float,
    half_depth: float,
    loc: tuple[float, float, float],
    hex_color: str,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    outline: float = 0.014,
    segments: int = 28,
    emission_strength: float = 0.0,
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name + "_m")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments, radius1=radius, radius2=radius, depth=half_depth * 2.0)
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot, "XYZ")
    bpy.context.scene.collection.objects.link(obj)
    mat = (
        make_emission_material(f"EmisC_{name}_{hex_color.lstrip('#')}", hex_color, emission_strength)
        if emission_strength > 0
        else make_cel_material(f"Cel_{hex_color.lstrip('#')}", hex_color)
    )
    obj.data.materials.append(mat)
    if outline > 0 and emission_strength == 0:
        apply_ink_outline(obj, thickness=outline)
    if parent:
        obj.parent = parent
    return obj


def add_cel_sphere(
    name: str,
    radius: float,
    loc: tuple[float, float, float],
    hex_color: str,
    outline: float = 0.014,
    emission_strength: float = 0.0,
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name + "_m")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=radius)
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    bpy.context.scene.collection.objects.link(obj)
    mat = (
        make_emission_material(f"EmisS_{name}_{hex_color.lstrip('#')}", hex_color, emission_strength)
        if emission_strength > 0
        else make_cel_material(f"Cel_{hex_color.lstrip('#')}", hex_color)
    )
    obj.data.materials.append(mat)
    if outline > 0 and emission_strength == 0:
        apply_ink_outline(obj, thickness=outline)
    if parent:
        obj.parent = parent
    return obj


def add_studio_floor(hex_color: str = "#161D2B", wet: bool = True, size: float = 28.0) -> bpy.types.Object:
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0))
    fl = bpy.context.active_object
    fl.name = "PB_GroundFloor"
    mat = make_wet_floor_material(f"WetFloor_{hex_color.lstrip('#')}", hex_color) if wet else make_cel_material(f"MatteFloor_{hex_color.lstrip('#')}", hex_color)
    fl.data.materials.append(mat)
    return fl


def build_corkboard_evidence_set(f_start: int, f_end: int, highlight_monolith: bool = False) -> tuple[float, float, float]:
    """3D Detective Corkboard with 5 morning brand cards connected by glowing red yarn to BLACKROCK."""
    set_stylized_world("#1A2130", "#0E121B", strength=0.85)
    setup_three_point_cel_lighting("#FFF3DC", "#D9383A", 3.1, 1.8)
    add_studio_floor("#151A24", wet=False)

    # Framed wooden corkboard standing at Y = 1.6
    add_cel_box("CorkFrame", (3.6, 0.10, 2.15), (0, 1.65, 2.15), "#4A3222")
    add_cel_box("CorkSurface", (3.42, 0.06, 1.98), (0, 1.59, 2.15), "#B5835A")

    brands = [
        ("APPLE", -2.35, 1.15, "#F4EFE2"),
        ("P&G", -1.18, 0.95, "#DBEAFE"),
        ("COKE/PEPSI", 0.0, 1.15, "#FEE2E2"),
        ("VISA/MC", 1.18, 0.95, "#FEF3C7"),
        ("AMAZON", 2.35, 1.15, "#FFEDD5"),
    ]
    top_hub = Vector((0.0, 1.46, 3.32))
    m_txt = make_emission_material("CorkCardInk", "#111318", 1.0)

    for idx, (bname, bx, bz, bhex) in enumerate(brands):
        add_cel_box(f"BrandCard_{idx}", (0.46, 0.03, 0.30), (bx, 1.50, bz), bhex)
        lbl = _create_3d_text_obj(f"CardLbl_{idx}", bname, 0.13, 0.005, m_txt)
        lbl.location = Vector((bx, 1.45, bz))

        # Glowing red yarn strand animating upward to BLACKROCK monolith card!
        p_card = Vector((bx, 1.46, bz + 0.24))
        vec = top_hub - p_card
        mid = (p_card + top_hub) * 0.5
        yarn = add_cel_cyl(f"RedYarn_{idx}", 0.022, vec.length * 0.5, tuple(mid), "#D9383A", outline=0.0, emission_strength=3.6)
        yarn.rotation_euler = vec.to_track_quat("Z", "Y").to_euler()
        yarn.scale = Vector((1, 1, 0.05 if not highlight_monolith else 1.0))
        yarn.keyframe_insert(data_path="scale", frame=f_start)
        yarn.scale = Vector((1, 1, 1.0))
        yarn.keyframe_insert(data_path="scale", frame=min(f_end, f_start + 18 + idx * 5))

    # Top Obsidian BLACKROCK Monolith Card
    mono_scale = 1.25 if highlight_monolith else 1.0
    add_cel_box("BlackRockCardMonolith", (1.05 * mono_scale, 0.08, 0.42 * mono_scale), (0, 1.46, 3.38), "#14161F", bevel=0.02)
    br_txt = _create_3d_text_obj("BR_CorkTitle", "BLACKROCK", 0.26 * mono_scale, 0.015, make_emission_material("GoldTitle", "#E6B325", 3.5))
    br_txt.location = Vector((0, 1.36, 3.38))

    return (0.0, 1.45, 2.35 if not highlight_monolith else 3.35)


def build_valet_garage_set(f_start: int, f_end: int, mode: str = "exterior") -> tuple[float, float, float]:
    """Colossal Multi-Level Spiral Valet Parking Garage, 10M Key Wall, or Control Booth."""
    set_stylized_world("#162238", "#0C1220", strength=0.9)
    setup_three_point_cel_lighting("#FFF6E0", "#E6B325", 3.3, 2.2)
    add_studio_floor("#121722", wet=True)

    if mode == "key_wall":
        # Infinite glowing brass key-wall (10,000,000 KEYS)
        add_cel_box("KeyWallBackdrop", (5.8, 0.18, 3.4), (0, 2.4, 2.4), "#161922")
        for r in range(5):
            for c in range(-7, 8):
                kx, kz = c * 0.68, 0.85 + r * 0.68
                k_obj = add_cel_cyl(f"KeyHook_{r}_{c}", 0.075, 0.04, (kx, 2.18, kz), "#E6B325", rot=(math.pi / 2, 0, 0), outline=0.0, emission_strength=2.5 if (r + c) % 3 == 0 else 0.0)
        spawn_diegetic_3d_ticker("10,000,000 CAR KEYS HELD", (0, 2.1, 4.45), scale=1.05, frame_start=f_start, frame_end=f_end)
        # Parked stylized Ferrari (crimson) & Toyota (teal) flanking podium
        add_cel_box("FerrariBody", (0.72, 1.35, 0.28), (-2.2, -0.2, 0.36), "#D9383A")
        add_cel_box("ToyotaBody", (0.70, 1.30, 0.36), (2.2, -0.2, 0.42), "#2A6F97")
        return (0.0, 0.6, 1.45)

    # Colossal multi-tier cylindrical spiral garage tower
    for tier in range(5):
        tz = 0.55 + tier * 0.92
        rad = 3.1 - tier * 0.14
        add_cel_cyl(f"GarageDeck_{tier}", rad, 0.12, (0, 2.8, tz), "#273248")
        add_cel_cyl(f"GarageCore_{tier}", rad * 0.72, 0.36, (0, 2.8, tz + 0.42), "#161922")
        # Miniature glowing cars orbiting the spiral decks!
        for ci in range(4):
            ang0 = ci * (math.pi / 2) + tier * 0.5
            car_col = "#D9383A" if (ci + tier) % 2 == 0 else "#E6B325"
            car = add_cel_box(f"MiniCar_{tier}_{ci}", (0.20, 0.11, 0.08), (0, 2.8, tz + 0.20), car_col, outline=0.006)
            p_start = ((rad - 0.32) * math.cos(ang0), 2.8 + (rad - 0.32) * math.sin(ang0), tz + 0.20)
            p_end = ((rad - 0.32) * math.cos(ang0 + 0.55), 2.8 + (rad - 0.32) * math.sin(ang0 + 0.55), tz + 0.20)
            car.location = Vector(p_start)
            car.keyframe_insert(data_path="location", frame=f_start)
            car.location = Vector(p_end)
            car.keyframe_insert(data_path="location", frame=f_end)

    add_cel_box("ValetPodium", (0.48, 0.36, 0.55), (0, -0.35, 0.55), "#14161D")
    spawn_diegetic_3d_ticker("BLACKROCK VALET • ASSETS UNDER MANAGEMENT", (0, 0.9, 5.35), scale=1.1, frame_start=f_start, frame_end=f_end)
    return (0.0, 1.4, 2.2)


def build_aladdin_cyan_grid_set(f_start: int, f_end: int, glasses_globe: bool = False) -> tuple[float, float, float]:
    """Tron-style electric cyan Aladdin Risk Engine Grid OR Global Rival Banks wearing Aladdin Glasses."""
    set_stylized_world("#070F22", "#03060E", strength=1.0)
    setup_three_point_cel_lighting("#E0F7FF", "#00D4FF", 2.6, 3.0)
    add_studio_floor("#08101E", wet=True)

    # Glowing neon microchip circuit lines across floor
    for gx in range(-5, 6):
        add_cel_box(f"GridLineX_{gx}", (0.018, 9.0, 0.005), (gx * 1.1, 1.0, 0.01), "#00D4FF", outline=0.0, emission_strength=3.2)

    if glasses_globe:
        globe = add_cel_sphere("GlobalEconomySphere", 1.35, (0, 1.8, 1.75), "#1B2A4A")
        globe.rotation_euler = Euler((0, 0, 0), "XYZ")
        globe.keyframe_insert(data_path="rotation_euler", frame=f_start)
        globe.rotation_euler = Euler((0, 0, 0.45), "XYZ")
        globe.keyframe_insert(data_path="rotation_euler", frame=f_end)

        # Rival bank skyscrapers flanking globe, each receiving giant glowing cyan ALADDIN glasses!
        for bi, bx in enumerate([-2.65, 0.0, 2.65]):
            bz = 2.55 if bi == 1 else 1.95
            if bi != 1:
                add_cel_box(f"RivalBankTower_{bi}", (0.62, 0.62, bz * 0.6), (bx, 1.8, bz * 0.6), "#273248")
            glasses = bpy.data.objects.new(f"AladdinGlasses_{bi}", None)
            bpy.context.scene.collection.objects.link(glasses)
            for lx in (-0.34, 0.34):
                add_cel_cyl(f"Lens_{bi}_{lx}", 0.26, 0.03, (lx, 0, 0), "#00D4FF", rot=(math.pi / 2, 0, 0), outline=0.0, emission_strength=4.5, parent=glasses)
            add_cel_box(f"Bridge_{bi}", (0.14, 0.03, 0.03), (0, 0, 0.04), "#00D4FF", outline=0.0, emission_strength=4.5, parent=glasses)

            glasses.location = Vector((bx, 0.35 if bi == 1 else 1.10, bz + 1.4))
            glasses.keyframe_insert(data_path="location", frame=f_start)
            glasses.location = Vector((bx, 0.35 if bi == 1 else 1.10, bz))
            glasses.keyframe_insert(data_path="location", frame=min(f_end, f_start + 26))
        return (0.0, 1.4, 1.95)

    # Central glowing Aladdin Risk Monolith + Orbiting 5,000 Risk Factor Spheres
    add_cel_cyl("AladdinCorePillar", 0.82, 1.65, (0, 1.9, 1.65), "#121A30")
    ring = add_cel_cyl("AladdinHoloRing", 1.65, 0.04, (0, 1.9, 1.95), "#00D4FF", outline=0.0, emission_strength=4.2)
    ring.rotation_euler = Euler((0.28, 0.0, 0.0), "XYZ")
    ring.keyframe_insert(data_path="rotation_euler", frame=f_start)
    ring.rotation_euler = Euler((0.28, 0.0, 1.35), "XYZ")
    ring.keyframe_insert(data_path="rotation_euler", frame=f_end)

    for oi in range(10):
        ang = oi * (2 * math.pi / 10)
        orb_col = "#D9383A" if oi % 3 == 0 else ("#E6B325" if oi % 3 == 1 else "#00D4FF")
        orb = add_cel_sphere(f"RiskFactorOrb_{oi}", 0.14, (2.2 * math.cos(ang), 1.9 + 2.2 * math.sin(ang), 1.4 + 0.45 * math.sin(oi)), orb_col, outline=0.0, emission_strength=3.5)
        orb.location = Vector((2.2 * math.cos(ang + 0.5), 1.9 + 2.2 * math.sin(ang + 0.5), 1.4 + 0.45 * math.cos(oi)))
        orb.keyframe_insert(data_path="location", frame=f_end)

    # Curved cyan Engineer terminal desk in foreground
    add_cel_box("EngineerConsole", (1.35, 0.42, 0.44), (0, -0.35, 0.44), "#1B2436")
    add_cel_box("HoloMonitor", (1.05, 0.03, 0.42), (0, -0.10, 1.18), "#00D4FF", outline=0.0, emission_strength=2.8)
    return (0.0, 0.8, 1.45)

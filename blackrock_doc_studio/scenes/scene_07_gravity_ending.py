"""
Segment 7 (`8:20` – End) — Swiveling Bond-Villain Chair, $15.5T Gravity Well, Mirror & End-Screen.
"""

import math
import bpy
from mathutils import Euler, Vector

from blender_core.camera_rig import build_shot_camera
from blender_core.characters import animate_character_action, spawn_character
from blender_core.kinetic_text import _create_3d_text_obj, build_kinetic_black_beat_scene, spawn_diegetic_3d_ticker
from blender_core.props_and_sets import (
    add_cel_box,
    add_cel_cyl,
    add_cel_sphere,
    add_studio_floor,
)
from blender_core.shaders import (
    make_emission_material,
    set_stylized_world,
    setup_three_point_cel_lighting,
    spawn_particle_field,
)


def _build_orbital_gravity_well(f0: int, f1: int, sub: int = 0, with_capitol: bool = False) -> tuple[float, float, float]:
    set_stylized_world("#070D1C", "#03050B", strength=1.0)
    setup_three_point_cel_lighting("#FFF6E5", "#E6B325", 3.2, 3.0)
    add_studio_floor("#060A14", wet=True)

    # Colossal $15.5T Celestial Obsidian-Gold Gravity Well Sphere
    well_y = 2.6 if with_capitol else 1.85
    core = add_cel_sphere("GravityWellCore15_5T", 0.96, (0, well_y, 2.05), "#14161F")
    halo = add_cel_cyl("GravityWellGoldHalo", 1.18, 0.035, (0, well_y, 2.05), "#E6B325", outline=0.0, emission_strength=4.5)
    halo.rotation_euler = Euler((0.42, 0.15, 0.0), "XYZ")
    halo.keyframe_insert(data_path="rotation_euler", frame=f0)
    halo.rotation_euler = Euler((0.42, 0.15, 1.45), "XYZ")
    halo.keyframe_insert(data_path="rotation_euler", frame=f1)

    # 4 Tilted Orbiting Rings: STOCKS, CORPORATE VOTES, PRIVATE LENDING, INFRASTRUCTURE
    rings = [
        ("STOCKS", 1.65, (0.35, -0.22), "#10B981"),
        ("CORPORATE VOTES", 2.05, (-0.28, 0.34), "#E6B325"),
        ("PRIVATE LENDING", 2.45, (0.48, 0.25), "#D9383A"),
        ("INFRASTRUCTURE", 2.85, (-0.38, -0.30), "#00D4FF"),
    ]
    for ri, (rname, rrad, (tx, ty), rcol) in enumerate(rings):
        ring = add_cel_cyl(f"OrbitRing_{ri}", rrad, 0.022, (0, well_y, 2.05), rcol, outline=0.0, emission_strength=3.6)
        ring.rotation_euler = Euler((tx, ty, ri * 0.4), "XYZ")
        ring.keyframe_insert(data_path="rotation_euler", frame=f0)
        ring.rotation_euler = Euler((tx, ty, ri * 0.4 + (0.85 if ri % 2 == 0 else -0.85)), "XYZ")
        ring.keyframe_insert(data_path="rotation_euler", frame=f1)

    # Golden paycheck envelopes spiraling inward like a galaxy!
    spawn_particle_field("paycheck_envelopes", 54, (0, well_y, 2.05), (3.6, 2.2, 1.4), f0, f1, seed=703 + sub)

    if with_capitol:
        # Left: Washington Capitol Dome Silhouette; Right: Wall Street Skyscrapers
        add_cel_box("CapitolBase", (0.95, 0.45, 0.42), (-2.45, 0.85, 0.42), "#334155")
        add_cel_sphere("CapitolDome", 0.52, (-2.45, 0.85, 1.05), "#475569")
        for wi, wx in enumerate([1.85, 2.45, 3.05]):
            wh = 0.85 + (wi % 2) * 0.45
            add_cel_box(f"WallStSilhouette_{wi}", (0.26, 0.28, wh), (wx, 0.85, wh), "#1E293B")
        spawn_diegetic_3d_ticker("WASHINGTON & WALL STREET • THE $15.5T QUESTION", (0, well_y + 0.4, 4.35), scale=0.95, accent_hex="#E6B325", frame_start=f0, frame_end=f1)
    else:
        spawn_diegetic_3d_ticker("$15.5 TRILLION GRAVITY WELL • STOCKS • VOTES • CREDIT • INFRA", (0, well_y + 0.3, 4.35), scale=0.96, accent_hex="#E6B325", frame_start=f0, frame_end=f1)

    return (0.0, well_y * 0.65, 1.95)


def build_shot(shot: dict) -> None:
    if shot["shot_type"] == "kinetic_black":
        build_kinetic_black_beat_scene(shot, frame_start=1)
        return

    f0 = 1
    f1 = int(shot["duration_frames"])
    tag = shot["visual_tag"]
    sub = int(shot.get("sub_shot_index", 0))
    focus = (0.0, 0.8, 1.45)
    scene_scale = 1.05

    if tag == "dark_spotlight_leather_chair_back":
        set_stylized_world("#0E1017", "#05060A", strength=0.9)
        setup_three_point_cel_lighting("#FFF3D6", "#D9383A", 3.4, 2.0)
        add_studio_floor("#0A0C12", wet=True)

        # High-backed tufted Bond-villain leather chair swiveling 180 deg to reveal ONLY a toothpaste tube!
        chair_piv = bpy.data.objects.new("VillainChairSwivel", None)
        chair_piv.location = Vector((0, 0.85, 0.0))
        bpy.context.scene.collection.objects.link(chair_piv)

        add_cel_cyl("ChairPedestal", 0.36, 0.22, (0, 0, 0.22), "#273248", parent=chair_piv)
        add_cel_box("LeatherSeat", (0.48, 0.46, 0.12), (0, 0, 0.55), "#4A1D1F", parent=chair_piv)
        add_cel_box("HighLeatherBack", (0.50, 0.12, 0.68), (0, 0.36, 1.28), "#4A1D1F", parent=chair_piv)
        # Tiny mint-and-white toothpaste tube sitting alone on the cushion
        add_cel_cyl("ToothpasteTube", 0.065, 0.18, (0, -0.05, 0.74), "#F8FAFC", rot=(0.2, 0.9, 0.3), parent=chair_piv)
        add_cel_cyl("ToothpasteCap", 0.045, 0.04, (0.14, -0.05, 0.81), "#10B981", rot=(0.2, 0.9, 0.3), outline=0.0, emission_strength=3.0, parent=chair_piv)

        # Starts facing away (back to camera), swivels smoothly 180 degrees to face camera empty!
        chair_piv.rotation_euler = Euler((0, 0, math.pi), "XYZ")
        chair_piv.keyframe_insert(data_path="rotation_euler", frame=f0)
        chair_piv.rotation_euler = Euler((0, 0, 0.0), "XYZ")
        chair_piv.keyframe_insert(data_path="rotation_euler", frame=min(f1, f0 + 34))
        focus = (0.0, 0.85, 1.05)

    elif tag in ("orbital_15_5t_paycheck_gravity_well", "capitol_and_wallstreet_facing_well"):
        focus = _build_orbital_gravity_well(f0, f1, sub=sub, with_capitol=(tag == "capitol_and_wallstreet_facing_well"))
        scene_scale = 1.28

    elif tag == "giant_mirror_savers_vs_tangled_skyline":
        set_stylized_world("#101829", "#070B14", strength=0.95)
        setup_three_point_cel_lighting("#FFF6E5", "#00D4FF", 3.2, 2.6)
        add_studio_floor("#0B101B", wet=True)

        # Giant ornate brass-framed two-way mirror dividing Everyday Savers (left) & Global Skyline Web (right)
        add_cel_box("OrnateMirrorFrame", (0.12, 1.45, 1.65), (0, 1.25, 1.65), "#E6B325")
        add_cel_box("MirrorGlassPlane", (0.03, 1.32, 1.52), (0, 1.25, 1.65), "#38BDF8", outline=0.0, emission_strength=1.8)
        for si, (sx, sy, sh) in enumerate([(1.35, 1.1, 1.25), (2.05, 1.6, 1.75), (2.65, 1.0, 1.40)]):
            add_cel_box(f"TangledTower_{si}", (0.32, 0.32, sh), (sx, sy, sh), "#1E293B")
            add_cel_cyl(f"WebBeam_{si}", 0.025, 1.1, (sx * 0.55, sy, 1.45 + si * 0.25), "#E6B325", rot=(0, math.pi / 2, 0), outline=0.0, emission_strength=3.4)
        spawn_diegetic_3d_ticker("RETIREMENT MIRROR  vs  UNTANGLEABLE GLOBAL ENGINE", (0, 1.85, 3.68), scale=0.95, accent_hex="#E6B325", frame_start=f0, frame_end=f1)
        focus = (0.0, 1.1, 1.55)
        scene_scale = 1.18

    else:  # endscreen_handoff_visa_mastercard_card & animated_endscreen_ambient_loop
        set_stylized_world("#0B1220", "#05080F", strength=1.0)
        setup_three_point_cel_lighting("#FFF6E5", "#E6B325", 3.2, 2.6)
        add_studio_floor("#080D18", wet=True)

        # Glowing 3D "WATCH NEXT: VISA & MASTERCARD" Video Card Frame (Right) + Circular SUBSCRIBE Medallion (Left)
        card_frame = add_cel_box("WatchNextCardFrame", (1.35, 0.08, 0.78), (1.35, 1.25, 1.75), "#161922")
        add_cel_box("WatchNextGoldBorder", (1.42, 0.04, 0.84), (1.35, 1.30, 1.75), "#E6B325", outline=0.0, emission_strength=3.4)
        # Animated floating card-tap motif inside the Watch Next frame
        swipe_card = add_cel_box("VisaMastercardPreview", (0.42, 0.03, 0.26), (1.35, 1.14, 1.78), "#10B981", outline=0.0, emission_strength=3.2)
        swipe_card.rotation_euler = Euler((0.0, -0.18, 0.0), "XYZ")
        swipe_card.keyframe_insert(data_path="rotation_euler", frame=f0)
        swipe_card.rotation_euler = Euler((0.0, 0.18, 0.0), "XYZ")
        swipe_card.keyframe_insert(data_path="rotation_euler", frame=f1)

        m_white = make_emission_material("PB_EndWhite", "#F8FAFC", 2.8)
        wn_lbl = _create_3d_text_obj("WatchNextHeader", "WATCH NEXT: VISA & MASTERCARD", 0.15, 0.01, m_white)
        wn_lbl.location = Vector((1.35, 1.13, 2.32))

        medallion = add_cel_cyl("SubscribeMedallion3D", 0.54, 0.06, (-1.65, 1.25, 1.75), "#E6B325", rot=(math.pi / 2, 0, 0), outline=0.0, emission_strength=3.2)
        medallion.rotation_euler = Euler((math.pi / 2, 0.0, -0.22), "XYZ")
        medallion.keyframe_insert(data_path="rotation_euler", frame=f0)
        medallion.rotation_euler = Euler((math.pi / 2, 0.0, 0.22), "XYZ")
        medallion.keyframe_insert(data_path="rotation_euler", frame=f1)

        spawn_particle_field("paycheck_envelopes", 24, (0, 1.4, 2.2), (3.2, 1.2, 1.2), f0, f1, seed=707 + sub)
        spawn_diegetic_3d_ticker("NOTEBOOK TRILLIONS • SUBSCRIBE FOR WEEKLY DEEP DIVES", (0, 1.95, 3.35), scale=0.98, accent_hex="#E6B325", frame_start=f0, frame_end=f1)
        focus = (0.15, 1.0, 1.65)
        scene_scale = 1.15

    actions = shot.get("character_actions", [])
    for ci, act in enumerate(actions):
        if tag == "giant_mirror_savers_vs_tangled_skyline":
            cx = -0.85 if act["character"] == "Analyst" else (-1.65 - ci * 0.52)
        elif "endscreen" in tag:
            cx = -0.35
        else:
            cx = -1.65 if "chair" in tag else (ci - (len(actions) - 1) * 0.5) * 1.15
        cy = -0.35
        rig = spawn_character(act["character"], location=(cx, cy, 0.0), yaw=-0.22 if "endscreen" in tag else 0.15, instance_tag=str(ci))
        animate_character_action(rig, act, f0, f1, global_frame_offset=int(shot["frame_start"]))

    build_shot_camera(shot["camera"], focus_center=focus, frame_start=f0, frame_end=f1, sub_shot_index=sub, scene_scale=scene_scale)

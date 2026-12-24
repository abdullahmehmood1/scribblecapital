"""
Segment 3 (`2:20` – `4:05`) — 1986: The $100M Mistake & Building Aladdin.
"""

import math
import bpy
from mathutils import Euler, Vector

from blender_core.camera_rig import build_shot_camera
from blender_core.characters import animate_character_action, spawn_character
from blender_core.kinetic_text import build_kinetic_black_beat_scene, spawn_diegetic_3d_ticker
from blender_core.props_and_sets import (
    add_cel_box,
    add_cel_cyl,
    add_studio_floor,
    build_aladdin_cyan_grid_set,
)
from blender_core.shaders import (
    set_stylized_world,
    setup_three_point_cel_lighting,
    spawn_particle_field,
)


def build_shot(shot: dict) -> None:
    if shot["shot_type"] == "kinetic_black":
        build_kinetic_black_beat_scene(shot, frame_start=1)
        return

    f0 = 1
    f1 = int(shot["duration_frames"])
    tag = shot["visual_tag"]
    sub = int(shot.get("sub_shot_index", 0))
    focus = (0.0, 0.6, 1.35)
    scene_scale = 1.0

    if tag in ("analyst_rewinds_tape_to_1986", "first_boston_1986_crt_trading_desk"):
        set_stylized_world("#36261A", "#1B130D", strength=0.9)
        setup_three_point_cel_lighting("#FFD89B", "#F59E0B", 3.3, 1.9)
        add_studio_floor("#231C18", wet=False)
        # 1986 First Boston Mortgage Bond Desk with chunky beige CRT terminals
        add_cel_box("Desk1986", (1.95, 0.58, 0.44), (0, 0.55, 0.44), "#5C3D28")
        for mx in (-0.95, 0.0, 0.95):
            add_cel_box(f"CRTMonitor_{mx}", (0.32, 0.34, 0.28), (mx, 0.62, 1.15), "#D6CFC2")
            add_cel_box(f"CRTScreen_{mx}", (0.26, 0.02, 0.20), (mx, 0.27, 1.16), "#10B981", outline=0.0, emission_strength=3.2)
        spawn_diegetic_3d_ticker("FIRST BOSTON • MORTGAGE BOND DESK • 1986", (0, 1.85, 2.95), scale=0.92, accent_hex="#E6B325", frame_start=f0, frame_end=f1)
        focus = (0.0, 0.35, 1.32)

    elif tag in ("rate_needle_plunge_hedge_dam_break", "crimson_minus_100m_ticker_crash", "fink_alone_at_dark_desk"):
        set_stylized_world("#2C1014", "#12070A", strength=0.95)
        setup_three_point_cel_lighting("#FFE4E6", "#D9383A", 3.1, 2.6)
        add_studio_floor("#180C10", wet=True)

        if tag == "rate_needle_plunge_hedge_dam_break":
            # Plunging interest-rate needle + cracking wooden HEDGE dam + refinancing houses
            add_cel_cyl("RateDialFace", 0.95, 0.08, (-1.65, 1.35, 1.85), "#F4EFE2", rot=(math.pi / 2, 0, 0))
            needle = add_cel_box("RateNeedle", (0.75, 0.04, 0.06), (-1.65, 1.24, 1.85), "#D9383A", outline=0.0, emission_strength=3.5)
            needle.rotation_euler = Euler((0, -0.75, 0), "XYZ")
            needle.keyframe_insert(data_path="rotation_euler", frame=f0)
            needle.rotation_euler = Euler((0, 0.95, 0), "XYZ")
            needle.keyframe_insert(data_path="rotation_euler", frame=f1)

            for hi, hx in enumerate([0.4, 1.5, 2.6]):
                add_cel_box(f"RefiHouse_{hi}", (0.38, 0.38, 0.34), (hx, 1.5, 0.34), "#F4EFE2")
            dam_l = add_cel_box("HedgeDamL", (0.65, 0.14, 0.55), (0.95, 0.75, 0.55), "#7C583C")
            dam_r = add_cel_box("HedgeDamR", (0.65, 0.14, 0.55), (1.85, 0.75, 0.55), "#7C583C")
            dam_l.rotation_euler = Euler((0.45, -0.35, -0.5), "XYZ")
            dam_l.keyframe_insert(data_path="rotation_euler", frame=f1)
            dam_r.rotation_euler = Euler((0.45, 0.35, 0.5), "XYZ")
            dam_r.keyframe_insert(data_path="rotation_euler", frame=f1)
            spawn_diegetic_3d_ticker("RATES DROP ↓ • HEDGES FAIL", (0.2, 1.75, 3.1), scale=0.9, accent_hex="#D9383A", frame_start=f0, frame_end=f1)
        else:
            add_cel_box("DarkLossDesk", (1.45, 0.52, 0.44), (0, 0.45, 0.44), "#2B1E1A")
            if tag == "crimson_minus_100m_ticker_crash":
                spawn_particle_field("crimson_loss_bills", 28, (0, 0.5, 2.6), (2.2, 0.8, 1.1), f0, f1, seed=304)
                spawn_diegetic_3d_ticker("Q2 1986 LOSS: -$100,000,000", (0, 1.55, 2.75), scale=1.1, accent_hex="#D9383A", frame_start=f0, frame_end=f1)

    elif tag == "fink_rainy_wallstreet_exit_box":
        set_stylized_world("#131C2B", "#090D15", strength=0.85)
        setup_three_point_cel_lighting("#CBD5E1", "#60A5FA", 2.6, 2.2)
        add_studio_floor("#0D121C", wet=True)
        add_cel_box("FirstBostonPortal", (2.6, 0.45, 2.8), (0, 2.2, 2.8), "#1E293B")
        add_cel_cyl("RevolvingDoorGlass", 0.92, 1.25, (0, 1.7, 1.25), "#38BDF8")
        add_cel_box("BankersBox", (0.26, 0.20, 0.18), (-0.15, -0.35, 0.95), "#D6CFC2")
        spawn_particle_field("rain_streaks", 38, (0, 0.2, 3.5), (3.2, 1.8, 1.5), f0, f1, seed=307)
        focus = (0.0, 0.2, 1.25)

    elif tag == "eight_partners_1988_small_table":
        set_stylized_world("#1A2436", "#0D131E", strength=0.9)
        setup_three_point_cel_lighting("#FFF3DC", "#00D4FF", 3.1, 2.4)
        add_studio_floor("#131924", wet=False)
        add_cel_box("FoundersTable1988", (1.85, 0.95, 0.42), (0, 0.65, 0.42), "#5C3D28")
        bp = add_cel_box("AladdinBlueprint1988", (1.15, 0.65, 0.015), (0, 0.65, 0.86), "#00D4FF", outline=0.0, emission_strength=3.2)
        bp.scale = Vector((0.2, 0.2, 1.0))
        bp.keyframe_insert(data_path="scale", frame=f0)
        bp.scale = Vector((1.0, 1.0, 1.0))
        bp.keyframe_insert(data_path="scale", frame=min(f1, f0 + 22))
        # Subtle partner silhouettes flanking table
        for px in (-1.55, -0.95, 0.95, 1.55):
            add_cel_cyl(f"PartnerSilhouette_{px}", 0.20, 0.58, (px, 1.35, 0.85), "#1E293B")
        spawn_diegetic_3d_ticker("1988 • BLACKROCK FOUNDED (8 PARTNERS)", (0, 1.95, 2.85), scale=0.92, accent_hex="#E6B325", frame_start=f0, frame_end=f1)
        focus = (0.0, 0.65, 1.25)

    else:  # Aladdin Risk City & Rival Banks Wearing Aladdin Glasses
        is_globe = tag in ("open_vault_cyan_cables_rented_out", "rival_towers_plugging_into_aladdin")
        focus = build_aladdin_cyan_grid_set(f0, f1, glasses_globe=is_globe)
        lbl = shot.get("diegetic_counter") or shot.get("diegetic_label") or "ALADDIN • GLOBAL RISK OPERATING SYSTEM"
        spawn_diegetic_3d_ticker(lbl, (0, 2.2, 3.85), scale=1.0, accent_hex="#00D4FF", frame_start=f0, frame_end=f1)
        if tag == "aladdin_5500_engineers_5000_risk_orbs":
            spawn_particle_field("cyan_data_orbs", 24, (0, 1.2, 1.8), (2.8, 1.4, 1.1), f0, f1, seed=310)
        scene_scale = 1.2 if is_globe else 1.0

    actions = shot.get("character_actions", [])
    for ci, act in enumerate(actions):
        cx = (ci - (len(actions) - 1) * 0.5) * 1.15
        cy = -0.75 if "aladdin" in tag else -0.25
        rig = spawn_character(act["character"], location=(cx, cy, 0.0), yaw=0.18 if cx < 0 else -0.18, instance_tag=str(ci))
        walk_d = (0.0, -1.1) if tag == "fink_rainy_wallstreet_exit_box" else (0.0, 0.0)
        animate_character_action(rig, act, f0, f1, global_frame_offset=int(shot["frame_start"]), walk_delta=walk_d)

    build_shot_camera(shot["camera"], focus_center=focus, frame_start=f0, frame_end=f1, sub_shot_index=sub, scene_scale=scene_scale)

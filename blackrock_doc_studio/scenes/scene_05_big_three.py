"""
Segment 5 (`5:25` – `6:55`) — The Big Three & The Common-Ownership Competition Paradox.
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
    add_studio_floor,
)
from blender_core.shaders import (
    make_emission_material,
    set_stylized_world,
    setup_three_point_cel_lighting,
    spawn_particle_field,
)


def _build_corporate_boxing_ring(f0: int, f1: int, overhead_strings: bool = False) -> None:
    add_cel_box("BoxingCanvas", (2.6, 2.2, 0.24), (0, 1.1, 0.24), "#1E293B")
    add_cel_box("CanvasMatTop", (2.42, 2.02, 0.03), (0, 1.1, 0.50), "#F4EFE2")
    corners = [(-2.35, -0.85, "#D62828"), (2.35, -0.85, "#1D4ED8"), (-2.35, 3.05, "#D62828"), (2.35, 3.05, "#1D4ED8")]
    for ci, (px, py, pcol) in enumerate(corners):
        add_cel_cyl(f"RingPost_{ci}", 0.07, 0.72, (px, py, 1.15), pcol)
    for rz in (0.85, 1.18, 1.50):
        add_cel_box(f"RopeFront_{rz}", (2.35, 0.025, 0.025), (0, -0.85, rz), "#D9383A")
        add_cel_box(f"RopeBack_{rz}", (2.35, 0.025, 0.025), (0, 3.05, rz), "#1D4ED8")

    if overhead_strings:
        # Giant shared BlackRock Common-Ownership marionette cross-bar above BOTH corners!
        bridge = add_cel_box("CommonOwnershipBridge", (2.45, 0.35, 0.22), (0, 1.1, 3.55), "#161922")
        bridge.location = Vector((0, 1.1, 3.85))
        bridge.keyframe_insert(data_path="location", frame=f0)
        bridge.location = Vector((0, 1.1, 3.35))
        bridge.keyframe_insert(data_path="location", frame=f1)
        for sx in (-1.35, -0.95, 0.95, 1.35):
            add_cel_cyl(f"PuppetString_{sx}", 0.018, 1.15, (sx, 1.1, 2.25), "#E6B325", outline=0.0, emission_strength=3.6)


def build_shot(shot: dict) -> None:
    if shot["shot_type"] == "kinetic_black":
        build_kinetic_black_beat_scene(shot, frame_start=1)
        return

    f0 = 1
    f1 = int(shot["duration_frames"])
    tag = shot["visual_tag"]
    sub = int(shot.get("sub_shot_index", 0))
    focus = (0.0, 0.9, 1.45)
    scene_scale = 1.05
    char_z = 0.0

    if tag in ("camera_tilts_into_shadowed_plaza", "big_three_monoliths_rise", "sp500_pie_5_to_25_percent_votes"):
        set_stylized_world("#131B2B", "#090D15", strength=0.92)
        setup_three_point_cel_lighting("#FFF5E0", "#E6B325", 3.2, 2.4)
        add_studio_floor("#0E131D", wet=True)

        # Three towering monoliths: BLACKROCK, VANGUARD, STATE STREET
        firms = [("VANGUARD", -2.25, "#334155", 1.75), ("BLACKROCK", 0.0, "#14161F", 2.25), ("STATE STREET", 2.25, "#273248", 1.65)]
        m_gold = make_emission_material("PB_Big3Gold", "#E6B325", 3.4)
        for fname, fx, fcol, fh in firms:
            mono = add_cel_box(f"Monolith_{fname}", (0.62, 0.45, fh), (fx, 2.35, fh), fcol)
            lbl = _create_3d_text_obj(f"MonoLbl_{fname}", fname, 0.19, 0.012, m_gold)
            lbl.parent = mono
            lbl.location = Vector((0, -0.48, fh * 0.55))
            if tag == "big_three_monoliths_rise":
                mono.location = Vector((fx, 2.35, -fh * 0.65))
                mono.keyframe_insert(data_path="location", frame=f0)
                mono.location = Vector((fx, 2.35, fh))
                mono.keyframe_insert(data_path="location", frame=min(f1, f0 + 30))

        if tag == "sp500_pie_5_to_25_percent_votes":
            # S&P 500 circular voting turntable with animated golden 25% quarter-wedge spotlight
            add_cel_cyl("SP500ArenaBase", 1.55, 0.12, (0, 0.55, 0.14), "#1E293B")
            wedge = add_cel_box("BigThree25PctSlice", (0.78, 0.78, 0.18), (0.68, 0.05, 0.24), "#E6B325", outline=0.0, emission_strength=3.2)
            wedge.scale = Vector((0.25, 0.25, 1.0))
            wedge.keyframe_insert(data_path="scale", frame=f0)
            wedge.scale = Vector((1.0, 1.0, 1.0))
            wedge.keyframe_insert(data_path="scale", frame=f1)
            spawn_diegetic_3d_ticker("S&P 500 • 1998: 5%  →  TODAY: ~25% OF BOARD VOTES", (0, 2.2, 4.35), scale=1.02, accent_hex="#E6B325", frame_start=f0, frame_end=f1)
        elif tag == "big_three_monoliths_rise":
            spawn_diegetic_3d_ticker("THE BIG THREE • BLACKROCK • VANGUARD • STATE STREET", (0, 2.2, 4.35), scale=1.0, accent_hex="#E6B325", frame_start=f0, frame_end=f1)
        focus = (0.0, 1.35, 1.85)
        scene_scale = 1.22

    elif tag in (
        "analyst_steps_into_boxing_arena",
        "rival_duos_montage_arena",
        "overhead_common_ownership_strings",
        "coke_slashes_price_war_coins_spill",
        "camera_whips_up_to_shared_owner_bridge",
        "rival_ceos_toast_rising_margins",
    ):
        set_stylized_world("#1A1F2E", "#0C0F18", strength=0.95)
        setup_three_point_cel_lighting("#FFF6E5", "#D9383A" if "slashes" in tag else "#E6B325", 3.4, 2.4)
        add_studio_floor("#10141E", wet=True)

        has_strings = tag in ("overhead_common_ownership_strings", "camera_whips_up_to_shared_owner_bridge", "rival_ceos_toast_rising_margins")
        _build_corporate_boxing_ring(f0, f1, overhead_strings=has_strings)
        char_z = 0.52

        if tag == "coke_slashes_price_war_coins_spill":
            board_l = add_cel_box("SlashedPriceL", (0.48, 0.06, 0.28), (-0.35, 0.85, 1.55), "#D9383A")
            board_r = add_cel_box("SlashedPriceR", (0.48, 0.06, 0.28), (0.35, 0.85, 1.45), "#D9383A")
            board_l.rotation_euler = Euler((0, -0.45, 0), "XYZ")
            board_l.keyframe_insert(data_path="rotation_euler", frame=f1)
            board_r.rotation_euler = Euler((0, 0.45, 0), "XYZ")
            board_r.keyframe_insert(data_path="rotation_euler", frame=f1)
            spawn_particle_field("crimson_loss_bills", 26, (0, 0.9, 1.8), (1.4, 0.8, 0.8), f0, f1, seed=507)
            spawn_diegetic_3d_ticker("PRICE WAR: $1.99 → $0.99 (BOTH INVESTMENTS BLEED)", (0, 2.8, 3.35), scale=0.95, accent_hex="#D9383A", frame_start=f0, frame_end=f1)
        elif tag == "rival_ceos_toast_rising_margins":
            for mx in (-1.55, 1.55):
                bar = add_cel_box(f"MarginPillar_{mx}", (0.32, 0.32, 0.95), (mx, 2.15, 0.95), "#1C7C54", outline=0.0, emission_strength=2.8)
                bar.scale = Vector((1.0, 1.0, 0.3))
                bar.keyframe_insert(data_path="scale", frame=f0)
                bar.scale = Vector((1.0, 1.0, 1.25))
                bar.keyframe_insert(data_path="scale", frame=f1)
            spawn_particle_field("paycheck_envelopes", 22, (0, 1.1, 2.1), (1.6, 0.9, 0.8), f0, f1, seed=509)
            spawn_diegetic_3d_ticker("COMMON OWNERSHIP • HIGH MARGINS ↑ • NO PRICE WAR", (0, 2.8, 3.75), scale=0.98, accent_hex="#10B981", frame_start=f0, frame_end=f1)
        else:
            lbl = shot.get("diegetic_label") or ("COMMON OWNERSHIP" if has_strings else "RIVAL BRANDS • SHARED TOP SHAREHOLDER")
            spawn_diegetic_3d_ticker(lbl, (0, 2.8, 3.85), scale=1.0, accent_hex="#E6B325", frame_start=f0, frame_end=f1)

        focus = (0.0, 1.1, 2.45 if tag == "camera_whips_up_to_shared_owner_bridge" else 1.65)
        scene_scale = 1.18

    elif tag == "shredded_smoking_gun_email_myth":
        set_stylized_world("#1C1926", "#0D0B12", strength=0.9)
        setup_three_point_cel_lighting("#FFF3DC", "#D9383A", 3.2, 2.2)
        add_studio_floor("#13111A", wet=False)

        add_cel_box("ShredderStand", (0.68, 0.48, 0.58), (0.55, 0.55, 0.58), "#273248")
        email = add_cel_box("FakeConspiracyEmail", (0.52, 0.03, 0.36), (0.55, 0.55, 1.55), "#D9383A", outline=0.0, emission_strength=3.2)
        email.location = Vector((0.55, 0.55, 1.68))
        email.keyframe_insert(data_path="location", frame=f0)
        email.location = Vector((0.55, 0.55, 0.92))
        email.scale = Vector((1.0, 1.0, 0.15))
        email.keyframe_insert(data_path="location", frame=f1)
        email.keyframe_insert(data_path="scale", frame=f1)
        spawn_diegetic_3d_ticker("NO SMOKING-GUN EMAIL • ALIGNED INCENTIVES ALONE", (0, 1.85, 2.95), scale=0.95, accent_hex="#E6B325", frame_start=f0, frame_end=f1)
        focus = (0.2, 0.5, 1.35)

    else:  # ceos_glance_at_front_row_board_stamp
        set_stylized_world("#161F30", "#0A0E18", strength=0.92)
        setup_three_point_cel_lighting("#FFF5E0", "#E6B325", 3.3, 2.4)
        add_studio_floor("#101521", wet=True)

        add_cel_box("SpringBoardTable", (2.35, 0.85, 0.42), (0, 0.85, 0.42), "#4A3222")
        stamp = add_cel_cyl("SpringBoardRubberStamp", 0.22, 0.28, (0, 0.42, 1.18), "#E6B325", outline=0.0, emission_strength=3.0)
        stamp.location = Vector((0, 0.42, 1.48))
        stamp.keyframe_insert(data_path="location", frame=f0)
        stamp.location = Vector((0, 0.42, 1.02))
        stamp.keyframe_insert(data_path="location", frame=min(f1, f0 + 24))
        spawn_diegetic_3d_ticker("ANNUAL SPRING BOARD VOTE • 25% VOTING BLOC", (0, 2.1, 3.15), scale=0.98, accent_hex="#E6B325", frame_start=f0, frame_end=f1)
        focus = (0.0, 0.65, 1.38)

    actions = shot.get("character_actions", [])
    # Alternate rival tech CEOs on sub-shots of rival_duos_montage_arena for visual variety!
    for ci, act in enumerate(actions):
        ckey = act["character"]
        if tag == "rival_duos_montage_arena" and sub % 2 == 1:
            ckey = "CEO_Apple" if ci == 0 else "CEO_Microsoft"
        cx = (ci - (len(actions) - 1) * 0.5) * 1.25
        cy = 1.05 if char_z > 0 else -0.25
        yaw = -0.45 if (char_z > 0 and cx < 0) else (0.45 if (char_z > 0 and cx > 0) else 0.0)
        rig = spawn_character(ckey, location=(cx, cy, char_z), yaw=yaw, instance_tag=str(ci))
        animate_character_action(rig, act, f0, f1, global_frame_offset=int(shot["frame_start"]))

    build_shot_camera(shot["camera"], focus_center=focus, frame_start=f0, frame_end=f1, sub_shot_index=sub, scene_scale=scene_scale)

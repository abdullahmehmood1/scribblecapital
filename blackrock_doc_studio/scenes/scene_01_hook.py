"""
Segment 1 (`0:00` – `0:55`) — Morning Routine, Corkboard Reveal & $15.5T Scale.
"""

import math
import bpy
from mathutils import Euler, Vector

from blender_core.camera_rig import build_shot_camera
from blender_core.characters import animate_character_action, spawn_character
from blender_core.kinetic_text import (
    _create_3d_text_obj,
    build_kinetic_black_beat_scene,
    spawn_diegetic_3d_ticker,
)
from blender_core.props_and_sets import (
    add_cel_box,
    add_cel_cyl,
    add_studio_floor,
    build_corkboard_evidence_set,
)
from blender_core.shaders import (
    make_emission_material,
    set_stylized_world,
    setup_three_point_cel_lighting,
)


def build_shot(shot: dict) -> None:
    if shot["shot_type"] == "kinetic_black":
        build_kinetic_black_beat_scene(shot, frame_start=1)
        return

    f0 = 1
    f1 = int(shot["duration_frames"])
    tag = shot["visual_tag"]
    sub = int(shot.get("sub_shot_index", 0))
    focus = (0.0, 0.2, 1.25)
    scene_scale = 1.0

    if tag in ("morning_bedroom_dawn", "iphone_alarm_macro"):
        set_stylized_world("#2A3550", "#141A29", strength=0.85)
        setup_three_point_cel_lighting("#FFE4B5", "#60A5FA", 3.0, 1.6)
        add_studio_floor("#232028", wet=False)

        # Bed & wooden nightstand
        add_cel_box("BedFrame", (1.15, 1.65, 0.28), (-1.35, 0.6, 0.28), "#4A3525")
        add_cel_box("Mattress", (1.08, 1.55, 0.18), (-1.35, 0.6, 0.52), "#F4EFE2")
        add_cel_box("Blanket", (1.10, 1.05, 0.20), (-1.35, 0.3, 0.58), "#5E8C71")
        add_cel_box("Nightstand", (0.46, 0.42, 0.42), (0.35, 0.5, 0.42), "#5C3D28")

        # Vibrating iPhone on nightstand + 3D APPLE plaque
        phone = add_cel_box("VibratingIPhone", (0.14, 0.24, 0.022), (0.35, 0.45, 0.87), "#111318")
        add_cel_box("PhoneScreenGlow", (0.12, 0.21, 0.025), (0.35, 0.45, 0.875), "#38BDF8", outline=0.0, emission_strength=3.5)
        for fr in range(f0, f1 + 1, 2):
            jx = 0.025 * (1 if (fr // 2) % 2 == 0 else -1)
            phone.location = Vector((0.35 + jx, 0.45, 0.88))
            phone.rotation_euler = Euler((0, jx * 1.8, 0.15), "XYZ")
            phone.keyframe_insert(data_path="location", frame=fr)
            phone.keyframe_insert(data_path="rotation_euler", frame=fr)

        if tag == "iphone_alarm_macro":
            spawn_diegetic_3d_ticker("APPLE • iPHONE ALARM 07:00", (0.35, 0.95, 1.48), scale=0.62, accent_hex="#F8FAFC", frame_start=f0, frame_end=f1)
            focus = (0.35, 0.45, 0.98)
            scene_scale = 0.75
        else:
            focus = (-0.45, 0.5, 0.95)

    elif tag == "bathroom_toothbrush_mirror":
        set_stylized_world("#283A48", "#16222C", strength=0.9)
        setup_three_point_cel_lighting("#F8FAFC", "#38BDF8", 3.2, 1.8)
        add_studio_floor("#CBD5E1", wet=True)
        add_cel_box("VanityCounter", (1.45, 0.48, 0.48), (0, 0.85, 0.48), "#E2E8F0")
        add_cel_box("MirrorFrame", (1.15, 0.05, 0.85), (0, 1.25, 1.85), "#94A3B8")
        add_cel_box("MirrorGlass", (1.06, 0.06, 0.78), (0, 1.24, 1.85), "#38BDF8", outline=0.0, emission_strength=1.4)
        # Toothpaste tube + animated brush
        add_cel_cyl("CrestTube", 0.06, 0.16, (-0.45, 0.62, 1.04), "#1D4ED8", rot=(0.2, 0.5, 0))
        brush = add_cel_box("Toothbrush", (0.16, 0.025, 0.025), (0.12, 0.12, 1.52), "#D9383A")
        for fr in range(f0, f1 + 1, 4):
            sx = 0.08 * (1 if (fr // 4) % 2 == 0 else -1)
            brush.location = Vector((0.05 + sx, -0.05, 1.52))
            brush.keyframe_insert(data_path="location", frame=fr)
        spawn_diegetic_3d_ticker("PROCTER & GAMBLE (CREST / ORAL-B)", (0, 1.18, 2.88), scale=0.72, accent_hex="#38BDF8", frame_start=f0, frame_end=f1)
        focus = (0.0, 0.35, 1.52)

    elif tag == "cafe_tap_and_amazon_porch":
        set_stylized_world("#2E3B4E", "#19212C", strength=0.9)
        setup_three_point_cel_lighting("#FFF0D4", "#E6B325", 3.3, 1.8)
        add_studio_floor("#1F2633", wet=False)
        if sub == 0:
            # Café counter + Coke/Pepsi cans + NFC card tap terminal
            add_cel_box("CafeCounter", (1.65, 0.52, 0.54), (0, 0.65, 0.54), "#6B442A")
            add_cel_cyl("CokeCan", 0.07, 0.12, (-0.65, 0.55, 1.20), "#D62828")
            add_cel_cyl("PepsiCan", 0.07, 0.12, (-0.44, 0.55, 1.20), "#1D4ED8")
            add_cel_cyl("CoffeeCup", 0.08, 0.14, (-0.15, 0.52, 1.22), "#F4EFE2")
            add_cel_box("POSTerminal", (0.14, 0.18, 0.10), (0.35, 0.45, 1.18), "#1E293B", rot=(-0.3, 0, 0))
            card = add_cel_box("VisaCardTap", (0.12, 0.08, 0.008), (0.35, 0.20, 1.48), "#1D4ED8")
            card.location = Vector((0.35, 0.42, 1.31))
            card.keyframe_insert(data_path="location", frame=min(f1, f0 + 18))
            spawn_diegetic_3d_ticker("VISA • MASTERCARD • COKE • PEPSI", (0, 1.35, 2.55), scale=0.78, frame_start=f0, frame_end=f1)
            focus = (0.15, 0.45, 1.28)
        else:
            # Front porch steps + Amazon parcel Consumer steps directly over!
            add_cel_box("PorchDeck", (2.4, 1.4, 0.18), (0, 0.5, 0.18), "#7C583C")
            add_cel_box("FrontDoor", (0.68, 0.08, 1.25), (0, 1.85, 1.42), "#2B3A4A")
            parcel = add_cel_box("AmazonBox", (0.28, 0.24, 0.20), (0.0, 0.05, 0.56), "#C68B59")
            spawn_diegetic_3d_ticker("AMAZON DELIVERY", (0, 1.65, 2.85), scale=0.78, accent_hex="#F59E0B", frame_start=f0, frame_end=f1)
            focus = (0.0, 0.2, 0.95)

    elif tag == "five_brand_pillars_split":
        set_stylized_world("#182032", "#0D121D", strength=0.9)
        setup_three_point_cel_lighting("#FFF6E5", "#E6B325", 3.2, 2.0)
        add_studio_floor("#121723", wet=True)
        cols = [("APPLE", "#CBD5E1"), ("P&G", "#38BDF8"), ("COKE/PEPSI", "#D62828"), ("VISA/MC", "#E6B325"), ("AMAZON", "#F97316")]
        for idx, (lbl, hx) in enumerate(cols):
            px = (idx - 2) * 1.35
            pillar = add_cel_box(f"BrandPillar_{idx}", (0.42, 0.42, 1.15), (px, 1.75, 1.15), hx)
            pillar.scale = Vector((1, 1, 0.2))
            pillar.keyframe_insert(data_path="scale", frame=f0)
            pillar.scale = Vector((1, 1, 1.0))
            pillar.keyframe_insert(data_path="scale", frame=min(f1, f0 + 16 + idx * 4))
            t = _create_3d_text_obj(f"PilTxt_{idx}", lbl, 0.16, 0.01, make_emission_material(f"PT_{idx}", "#FFFFFF", 2.2))
            t.location = Vector((px, 1.30, 2.52))
        focus = (0.0, 1.2, 1.45)
        scene_scale = 1.15

    elif tag in ("corkboard_red_yarn_converge", "obsidian_blackrock_monolith_card"):
        focus = build_corkboard_evidence_set(f0, f1, highlight_monolith=(tag == "obsidian_blackrock_monolith_card"))
        scene_scale = 0.85 if tag == "obsidian_blackrock_monolith_card" else 1.05

    elif tag == "diegetic_15_5t_facade_ticker":
        set_stylized_world("#131B2E", "#090D16", strength=0.95)
        setup_three_point_cel_lighting("#FFF6E5", "#1C7C54", 3.2, 2.2)
        add_studio_floor("#0E131F", wet=True)
        add_cel_box("BlackRockHQFacade", (2.8, 0.9, 4.2), (0, 2.8, 4.2), "#161922")
        spawn_diegetic_3d_ticker("BLACKROCK AUM: $15.5 TRILLION", (0, 1.85, 2.85), scale=1.25, accent_hex="#E6B325", frame_start=f0, frame_end=f1)
        focus = (0.0, 1.5, 2.15)
        scene_scale = 1.15

    elif tag == "world_gdp_pillars_comparison":
        set_stylized_world("#141E30", "#0B101B", strength=0.9)
        setup_three_point_cel_lighting("#FFF8EA", "#E6B325", 3.3, 2.2)
        add_studio_floor("#101622", wet=True)
        bars = [
            ("USA $29T", -3.0, 2.55, "#3B82F6"),
            ("CHINA $18.5T", -1.5, 1.85, "#EF4444"),
            ("BLACKROCK $15.5T", 0.0, 1.62, "#161922"),
            ("GERMANY $4.7T", 1.5, 0.62, "#64748B"),
            ("JAPAN $4.2T", 3.0, 0.55, "#64748B"),
        ]
        for bi, (blbl, bx, bh, bcol) in enumerate(bars):
            col_obj = add_cel_box(f"GDPBar_{bi}", (0.52, 0.52, bh), (bx, 1.6, bh), bcol)
            if "BLACKROCK" in blbl:
                add_cel_box("BR_GoldCrown", (0.55, 0.55, 0.06), (bx, 1.6, bh * 2.02), "#E6B325", outline=0.0, emission_strength=3.5)
            col_obj.scale = Vector((1, 1, 0.1))
            col_obj.keyframe_insert(data_path="scale", frame=f0)
            col_obj.scale = Vector((1, 1, 1.0))
            col_obj.keyframe_insert(data_path="scale", frame=min(f1, f0 + 22))
            tl = _create_3d_text_obj(f"GDPLbl_{bi}", blbl, 0.16, 0.01, make_emission_material(f"GL_{bi}", "#E6B325" if "BLACKROCK" in blbl else "#F8FAFC", 2.5))
            tl.location = Vector((bx, 1.0, bh * 2.0 + 0.28))
        focus = (0.0, 1.3, 1.75)
        scene_scale = 1.25

    else:  # viral_phone_shadow_villain_feed & analyst_flips_screen_reveal_gears
        set_stylized_world("#1B172A", "#0D0B16", strength=0.9)
        setup_three_point_cel_lighting("#FFF3DC", "#D9383A", 3.1, 2.2)
        add_studio_floor("#12131F", wet=True)

        board = add_cel_box("ViralPhoneSlab", (0.95, 0.08, 1.55), (0, 0.95, 1.65), "#161922")
        add_cel_box("ViralScreenRed", (0.86, 0.09, 1.40), (0, 0.94, 1.65), "#D9383A", parent=board)
        # Mechanical golden gears mounted on the reverse side of the slab!
        for gi, (gx, gz, gr) in enumerate([(-0.3, 0.2, 0.36), (0.32, -0.18, 0.42), (0.0, 0.55, 0.28)]):
            gear = add_cel_cyl(f"TruthGear_{gi}", gr, 0.06, (gx, 0.14, gz), "#E6B325", rot=(math.pi / 2, 0, 0), segments=12, parent=board)
        if tag == "analyst_flips_screen_reveal_gears":
            board.rotation_euler = Euler((0, 0, 0), "XYZ")
            board.keyframe_insert(data_path="rotation_euler", frame=f0)
            board.rotation_euler = Euler((0, 0, math.pi), "XYZ")
            board.keyframe_insert(data_path="rotation_euler", frame=min(f1, f0 + int((f1 - f0) * 0.65)))
        spawn_diegetic_3d_ticker("VIRAL MYTH  vs  QUIET MECHANISM", (0, 1.25, 3.55), scale=0.85, accent_hex="#D9383A", frame_start=f0, frame_end=f1)
        focus = (0.0, 0.85, 1.65)

    # Spawn & animate shot's declared characters
    for ci, act in enumerate(shot.get("character_actions", [])):
        cx = -1.25 + ci * 1.45 if tag != "cafe_tap_and_amazon_porch" else (-0.85 if sub > 0 else -0.35)
        cy = -0.35 if tag != "morning_bedroom_dawn" else 0.45
        rig = spawn_character(act["character"], location=(cx, cy, 0.0), yaw=0.25 if cx < 0 else -0.25, instance_tag=str(ci))
        walk_d = (1.75, 0.0) if (tag == "cafe_tap_and_amazon_porch" and sub > 0) else (0.0, 0.0)
        animate_character_action(rig, act, f0, f1, global_frame_offset=int(shot["frame_start"]), walk_delta=walk_d)

    build_shot_camera(shot["camera"], focus_center=focus, frame_start=f0, frame_end=f1, sub_shot_index=sub, scene_scale=scene_scale)

"""
Segment 4 (`4:05` – `5:25`) — 2009 Barclays/iShares Masterstroke + 5s Pause + Mid-Roll CTA.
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


def build_shot(shot: dict) -> None:
    if shot["shot_type"] == "kinetic_black":
        build_kinetic_black_beat_scene(shot, frame_start=1)
        return

    f0 = 1
    f1 = int(shot["duration_frames"])
    tag = shot["visual_tag"]
    sub = int(shot.get("sub_shot_index", 0))
    focus = (0.0, 0.7, 1.45)
    scene_scale = 1.0

    if tag in ("storm_clouds_over_wall_street_2008", "burning_2009_banks_barclays_for_sale"):
        is_fire = tag == "burning_2009_banks_barclays_for_sale"
        set_stylized_world("#2C1410" if is_fire else "#141D2E", "#120807" if is_fire else "#0A0E17", strength=0.95)
        setup_three_point_cel_lighting("#FFD8B8" if is_fire else "#CBD5E1", "#F97316" if is_fire else "#60A5FA", 3.2, 2.5)
        add_studio_floor("#120E14", wet=True)

        # Tilting crisis bank skyscrapers along Wall Street canyon
        tilts = [(-2.6, 2.2, 0.16), (-1.1, 2.5, -0.14), (1.2, 2.4, 0.18), (2.7, 2.1, -0.12)]
        for bi, (bx, by, tilt_y) in enumerate(tilts):
            bh = 1.7 + (bi % 2) * 0.45
            tower = add_cel_box(f"CrisisBank_{bi}", (0.56, 0.56, bh), (bx, by, bh), "#273248")
            tower.rotation_euler = Euler((0.0, tilt_y * 0.5, 0.0), "XYZ")
            tower.keyframe_insert(data_path="rotation_euler", frame=f0)
            tower.rotation_euler = Euler((0.0, tilt_y, 0.0), "XYZ")
            tower.keyframe_insert(data_path="rotation_euler", frame=f1)

        if is_fire:
            # Barclays crown-jewel pedestal + FOR SALE sign + bleeding crimson cash
            add_cel_box("BarclaysPedestal", (0.75, 0.55, 0.48), (0.0, 1.15, 0.48), "#1E293B")
            chest = add_cel_box("BarclaysBGI_Chest", (0.52, 0.36, 0.32), (0.0, 1.15, 1.26), "#E6B325")
            chest.rotation_euler = Euler((0, 0, -0.15), "XYZ")
            chest.keyframe_insert(data_path="rotation_euler", frame=f0)
            chest.rotation_euler = Euler((0, 0, 0.15), "XYZ")
            chest.keyframe_insert(data_path="rotation_euler", frame=f1)
            spawn_particle_field("crimson_loss_bills", 30, (0, 1.6, 2.8), (3.0, 1.2, 1.2), f0, f1, seed=402)
            spawn_diegetic_3d_ticker("2009 CRISIS • BARCLAYS GLOBAL INVESTORS FOR SALE", (0, 2.2, 3.65), scale=0.95, accent_hex="#D9383A", frame_start=f0, frame_end=f1)
        else:
            spawn_particle_field("rain_streaks", 42, (0, 1.0, 3.6), (3.5, 1.8, 1.5), f0, f1, seed=401)
            spawn_diegetic_3d_ticker("2008–2009 • GLOBAL FINANCIAL CRISIS", (0, 2.2, 3.65), scale=0.95, accent_hex="#60A5FA", frame_start=f0, frame_end=f1)
        focus = (0.0, 1.1, 1.45)
        scene_scale = 1.15

    elif tag in ("fink_acquires_barclays_chest_13_5b", "emerald_ishares_gem_unboxed"):
        is_gem = tag == "emerald_ishares_gem_unboxed"
        set_stylized_world("#0E221D" if is_gem else "#182234", "#07110F" if is_gem else "#0B101A", strength=0.95)
        setup_three_point_cel_lighting("#FFF6E5", "#10B981" if is_gem else "#E6B325", 3.3, 2.8)
        add_studio_floor("#0E1520", wet=True)

        add_cel_box("DealTable", (1.55, 0.75, 0.42), (0, 0.65, 0.42), "#1F2937")
        add_cel_box("BGI_ChestBase", (0.58, 0.40, 0.24), (0, 0.65, 1.08), "#4A3222")
        lid = add_cel_box("BGI_ChestLid", (0.60, 0.42, 0.14), (0, 0.85, 1.38), "#E6B325")

        if is_gem:
            lid.rotation_euler = Euler((-0.25, 0, 0), "XYZ")
            lid.keyframe_insert(data_path="rotation_euler", frame=f0)
            lid.rotation_euler = Euler((-1.35, 0, 0), "XYZ")
            lid.keyframe_insert(data_path="rotation_euler", frame=min(f1, f0 + 20))

            gem = add_cel_sphere("iSharesEmeraldGem", 0.34, (0, 0.65, 1.32), "#10B981", outline=0.0, emission_strength=4.8)
            gem.location = Vector((0, 0.65, 1.25))
            gem.rotation_euler = Euler((0.3, 0.2, 0.0), "XYZ")
            gem.keyframe_insert(data_path="location", frame=f0)
            gem.keyframe_insert(data_path="rotation_euler", frame=f0)
            gem.location = Vector((0, 0.65, 1.88))
            gem.rotation_euler = Euler((0.3, 0.2, 1.85), "XYZ")
            gem.keyframe_insert(data_path="location", frame=f1)

            lbl = _create_3d_text_obj("iSharesGemLabel", "iSHARES", 0.26, 0.015, make_emission_material("PB_EmeraldTxt", "#10B981", 4.0))
            lbl.location = Vector((0, 0.18, 1.88))
            spawn_diegetic_3d_ticker("iSHARES ETFs • CROWN JEWEL INSIDE BGI", (0, 1.95, 3.05), scale=0.95, accent_hex="#10B981", frame_start=f0, frame_end=f1)
            focus = (0.0, 0.55, 1.68)
        else:
            spawn_diegetic_3d_ticker("BARCLAYS GLOBAL INVESTORS • $13.5 BILLION", (0, 1.95, 3.05), scale=1.0, accent_hex="#E6B325", frame_start=f0, frame_end=f1)
            focus = (0.0, 0.55, 1.32)

    elif tag in ("smug_stock_pickers_laugh_at_etf", "investors_abandon_brokers_for_index_river"):
        set_stylized_world("#1B2436", "#0D131E", strength=0.9)
        setup_three_point_cel_lighting("#FFF3DC", "#10B981", 3.2, 2.2)
        add_studio_floor("#131A26", wet=False)

        # Left: gilded high-fee active stock-picker booth (2.00% FEE)
        add_cel_box("ActiveBrokerBooth", (0.95, 0.55, 0.62), (-1.65, 1.15, 0.62), "#4A3222")
        spawn_diegetic_3d_ticker("ACTIVE PICKER: 2.00% FEE", (-1.65, 1.15, 1.72), scale=0.65, accent_hex="#D9383A", frame_start=f0, frame_end=f1)

        # Right: sleek emerald passive index gateway (ETF 0.03% FEE)
        add_cel_box("PassiveETFArch", (1.05, 0.45, 1.15), (1.65, 1.15, 1.15), "#161922")
        add_cel_box("ETFPortalGlow", (0.78, 0.08, 0.92), (1.65, 0.92, 1.05), "#10B981", outline=0.0, emission_strength=3.4)
        spawn_diegetic_3d_ticker("INDEX ETF: 0.03% FEE", (1.65, 1.15, 2.65), scale=0.68, accent_hex="#10B981", frame_start=f0, frame_end=f1)

        if tag == "investors_abandon_brokers_for_index_river":
            spawn_particle_field("floating_cash", 34, (1.55, 0.6, 2.1), (1.1, 0.8, 0.9), f0, f1, seed=406)
        focus = (0.2, 0.8, 1.35)

    elif tag == "colossal_blackrock_ishares_bucket":
        set_stylized_world("#0D211E", "#071210", strength=0.95)
        setup_three_point_cel_lighting("#FFF8E7", "#10B981", 3.4, 2.9)
        add_studio_floor("#0C1618", wet=True)

        # Colossal riveted steel BlackRock iShares bucket catching roaring cash waterfall
        add_cel_cyl("ColossalBucketOuter", 1.85, 1.25, (0, 1.55, 1.25), "#161922")
        add_cel_cyl("ColossalBucketRim", 1.96, 0.12, (0, 1.55, 2.48), "#E6B325")
        add_cel_cyl("BucketEmeraldFill", 1.72, 0.15, (0, 1.55, 2.38), "#10B981", outline=0.0, emission_strength=3.0)

        waterfall = add_cel_cyl("CashWaterfallColumn", 0.72, 1.85, (0, 1.55, 4.15), "#1C7C54", outline=0.0, emission_strength=2.6)
        waterfall.scale = Vector((0.88, 0.88, 1.0))
        waterfall.keyframe_insert(data_path="scale", frame=f0)
        waterfall.scale = Vector((1.12, 1.12, 1.0))
        waterfall.keyframe_insert(data_path="scale", frame=f1)

        spawn_particle_field("floating_cash", 48, (0, 1.45, 3.6), (1.45, 1.1, 1.3), f0, f1, seed=407)
        spawn_diegetic_3d_ticker("BLACKROCK • iSHARES PASSIVE INDEX BUCKET", (0, 1.35, 4.65), scale=1.05, accent_hex="#10B981", frame_start=f0, frame_end=f1)
        focus = (0.0, 1.2, 2.0)
        scene_scale = 1.25

    elif tag in ("q3_2026_205b_two_billion_per_day_doors", "five_second_golden_doors_skyline_pause"):
        set_stylized_world("#131C2E", "#090D16", strength=0.92)
        setup_three_point_cel_lighting("#FFF4D9", "#E6B325", 3.4, 2.6)
        add_studio_floor("#0E1420", wet=True)

        # Towering BlackRock headquarters portal with swinging golden intake doors & conveyor belt
        add_cel_box("HQFacade", (3.6, 0.45, 3.2), (0, 2.6, 3.2), "#161922")
        door_l = add_cel_box("GoldDoorL", (0.68, 0.08, 1.45), (-0.72, 2.12, 1.45), "#E6B325")
        door_r = add_cel_box("GoldDoorR", (0.68, 0.08, 1.45), (0.72, 2.12, 1.45), "#E6B325")
        door_l.rotation_euler = Euler((0, 0, -0.35), "XYZ")
        door_l.keyframe_insert(data_path="rotation_euler", frame=f0)
        door_l.rotation_euler = Euler((0, 0, -0.95), "XYZ")
        door_l.keyframe_insert(data_path="rotation_euler", frame=f1)
        door_r.rotation_euler = Euler((0, 0, 0.35), "XYZ")
        door_r.keyframe_insert(data_path="rotation_euler", frame=f0)
        door_r.rotation_euler = Euler((0, 0, 0.95), "XYZ")
        door_r.keyframe_insert(data_path="rotation_euler", frame=f1)

        # Conveyor belt marching glowing gold/emerald capital blocks into the golden doors
        add_cel_box("IntakeConveyor", (0.85, 3.2, 0.12), (0, 0.2, 0.12), "#273248")
        for bi in range(5):
            y0 = -2.2 + bi * 0.92
            blk_col = "#10B981" if bi % 2 == 0 else "#E6B325"
            blk = add_cel_box(f"InflowBlock_{bi}", (0.34, 0.24, 0.22), (0, y0, 0.44), blk_col, outline=0.0, emission_strength=3.2)
            blk.location = Vector((0, y0, 0.44))
            blk.keyframe_insert(data_path="location", frame=f0)
            blk.location = Vector((0, y0 + 1.15, 0.44))
            blk.keyframe_insert(data_path="location", frame=f1)

        spawn_particle_field("floating_cash", 32, (0, 0.8, 2.2), (2.4, 1.5, 1.1), f0, f1, seed=408 + sub)
        counter_txt = shot.get("diegetic_counter") or "+$205B Q3 2026 • +$2,000,000,000 / DAY"
        spawn_diegetic_3d_ticker(counter_txt, (0, 2.05, 3.75), scale=1.08, accent_hex="#E6B325", frame_start=f0, frame_end=f1)
        focus = (0.0, 1.2, 1.75)
        scene_scale = 1.18

    else:  # notebook_trillions_midroll_cta_overlook
        set_stylized_world("#131D31", "#0A0F1A", strength=0.95)
        setup_three_point_cel_lighting("#FFF6E5", "#E6B325", 3.3, 2.5)
        add_studio_floor("#0F1623", wet=True)

        # Rainy Manhattan overlook balustrade + 3D Subscribe Button + Ringing Bell + Comment Card
        add_cel_box("OverlookRail", (4.2, 0.16, 0.48), (0, 1.65, 0.48), "#273248")
        sub_btn = add_cel_box("Subscribe3DButton", (0.95, 0.22, 0.36), (0.85, 0.95, 1.45), "#D9383A", outline=0.0, emission_strength=3.4)
        sub_txt = _create_3d_text_obj("SubBtnTxt", "SUBSCRIBE", 0.24, 0.015, make_emission_material("PB_SubWhite", "#FFFFFF", 2.8))
        sub_txt.parent = sub_btn
        sub_txt.location = Vector((0, -0.24, 0))
        # Animated press bounce
        f_press = f0 + max(8, (f1 - f0) // 2)
        sub_btn.scale = Vector((1.0, 1.0, 1.0))
        sub_btn.keyframe_insert(data_path="scale", frame=f0)
        sub_btn.scale = Vector((0.90, 0.85, 0.90))
        sub_btn.keyframe_insert(data_path="scale", frame=f_press)
        sub_btn.scale = Vector((1.06, 1.0, 1.06))
        sub_btn.keyframe_insert(data_path="scale", frame=min(f1, f_press + 7))

        bell = add_cel_cyl("NotifyBell3D", 0.22, 0.22, (2.15, 0.95, 1.48), "#E6B325", outline=0.0, emission_strength=3.2)
        bell.rotation_euler = Euler((0, -0.28, 0), "XYZ")
        bell.keyframe_insert(data_path="rotation_euler", frame=f0)
        bell.rotation_euler = Euler((0, 0.28, 0), "XYZ")
        bell.keyframe_insert(data_path="rotation_euler", frame=f1)

        spawn_diegetic_3d_ticker("NOTEBOOK TRILLIONS • SMART BUSINESS OR TOO MUCH POWER?", (0.35, 1.35, 2.55), scale=0.92, accent_hex="#E6B325", frame_start=f0, frame_end=f1)
        focus = (0.35, 0.65, 1.42)

    actions = shot.get("character_actions", [])
    for ci, act in enumerate(actions):
        cx = -1.05 + ci * 1.15 if tag == "notebook_trillions_midroll_cta_overlook" else (ci - (len(actions) - 1) * 0.5) * 1.15
        cy = -0.55 if "bucket" in tag or "doors" in tag else -0.25
        rig = spawn_character(act["character"], location=(cx, cy, 0.0), yaw=0.15 if cx < 0 else -0.15, instance_tag=str(ci))
        walk_d = (0.85, 0.35) if tag == "investors_abandon_brokers_for_index_river" else (0.0, 0.0)
        animate_character_action(rig, act, f0, f1, global_frame_offset=int(shot["frame_start"]), walk_delta=walk_d)

    build_shot_camera(shot["camera"], focus_center=focus, frame_start=f0, frame_end=f1, sub_shot_index=sub, scene_scale=scene_scale)

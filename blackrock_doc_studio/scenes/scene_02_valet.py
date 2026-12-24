"""
Segment 2 (`0:55` – `2:20`) — The Valet Parking Garage & Proxy Voting Power.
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
    build_valet_garage_set,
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
    focus = (0.0, 0.8, 1.45)
    scene_scale = 1.0

    if tag in ("analyst_shatters_myth_glass", "crossed_out_billionaire_shopping_cart"):
        set_stylized_world("#1A2234", "#0E131E", strength=0.9)
        setup_three_point_cel_lighting("#FFF6E5", "#D9383A", 3.2, 2.0)
        add_studio_floor("#131824", wet=True)
        # Giant golden shopping cart crossed out with red X bars
        add_cel_box("ShoppingCartBasket", (1.05, 0.65, 0.55), (0.35, 1.0, 1.05), "#E6B325")
        add_cel_box("FakeAppleBox", (0.32, 0.32, 0.35), (0.05, 1.0, 1.65), "#F4EFE2")
        add_cel_box("FakeCokeBox", (0.32, 0.32, 0.35), (0.65, 1.0, 1.65), "#D62828")
        for sgn in (-0.68, 0.68):
            xbar = add_cel_box(f"RedMythCross_{sgn}", (1.55, 0.06, 0.12), (0.35, 0.28, 1.25), "#D9383A", rot=(0, sgn, 0), outline=0.0, emission_strength=3.5)
            xbar.scale = Vector((0.05, 1, 1))
            xbar.keyframe_insert(data_path="scale", frame=f0)
            xbar.scale = Vector((1.0, 1, 1))
            xbar.keyframe_insert(data_path="scale", frame=min(f1, f0 + 18))
        spawn_diegetic_3d_ticker("NOT BLACKROCK'S PRIVATE CASH", (0.2, 1.4, 2.75), scale=0.85, accent_hex="#D9383A", frame_start=f0, frame_end=f1)
        focus = (0.15, 0.8, 1.35)

    elif tag == "everyday_savers_ramp_march":
        set_stylized_world("#1C2C3E", "#101926", strength=0.9)
        setup_three_point_cel_lighting("#FFF6E5", "#1C7C54", 3.3, 2.1)
        add_studio_floor("#141C29", wet=False)
        add_cel_box("PensionRamp", (2.8, 0.9, 0.14), (0, 0.4, 0.35), "#273549", rot=(0, -0.14, 0))
        add_cel_box("AUMHopper", (0.85, 0.85, 1.35), (2.45, 0.5, 1.35), "#161922")
        spawn_particle_field("paycheck_envelopes", 18, (1.2, 0.4, 1.6), (1.4, 0.5, 0.6), f0, f1, seed=203)
        spawn_diegetic_3d_ticker("PENSIONS • FIREFIGHTERS • 401(K)s", (0, 1.8, 2.95), scale=0.95, accent_hex="#10B981", frame_start=f0, frame_end=f1)
        focus = (0.2, 0.4, 1.35)
        scene_scale = 1.15

    elif tag in ("colossal_spiral_valet_garage_reveal", "valet_ten_million_keys_handoff", "valet_control_booth_vip_lanes"):
        mode = "key_wall" if tag == "valet_ten_million_keys_handoff" else "exterior"
        focus = build_valet_garage_set(f0, f1, mode=mode)
        scene_scale = 1.35 if tag == "colossal_spiral_valet_garage_reveal" else 0.95

    elif tag == "sec_13f_q3_2026_tile_matrix":
        set_stylized_world("#111A2B", "#090E18", strength=0.95)
        setup_three_point_cel_lighting("#FFF6E5", "#00D4FF", 3.0, 2.4)
        add_studio_floor("#0D1320", wet=True)
        for r in range(4):
            for c in range(-5, 6):
                tx, tz = c * 0.78, 0.65 + r * 0.72
                col = "#1C7C54" if (r + c) % 3 == 0 else ("#E6B325" if (r + c) % 4 == 0 else "#273549")
                tile = add_cel_box(f"CompTile_{r}_{c}", (0.31, 0.05, 0.26), (tx, 1.85, tz), col)
                tile.scale = Vector((0.1, 1, 0.1))
                tile.keyframe_insert(data_path="scale", frame=f0)
                tile.scale = Vector((1.0, 1, 1.0))
                tile.keyframe_insert(data_path="scale", frame=min(f1, f0 + 10 + (r * 3 + abs(c) * 2)))
        spawn_diegetic_3d_ticker("Q3 2026 13F: 5,805 COMPANIES • $6.8T STOCKS", (0, 1.75, 3.85), scale=1.05, accent_hex="#E6B325", frame_start=f0, frame_end=f1)
        focus = (0.0, 1.4, 1.95)
        scene_scale = 1.18

    elif tag == "dividend_pipes_to_everyday_homes":
        set_stylized_world("#182838", "#0E1722", strength=0.9)
        setup_three_point_cel_lighting("#FFF6E5", "#10B981", 3.2, 2.0)
        add_studio_floor("#141E2B", wet=False)
        add_cel_cyl("DividendPipe", 0.18, 2.8, (0, 0.85, 1.25), "#E6B325", rot=(0, math.pi / 2, 0))
        for hx in (-2.2, 0.0, 2.2):
            add_cel_box(f"SaverHouse_{hx}", (0.55, 0.55, 0.52), (hx, 1.75, 0.52), "#F4EFE2")
            add_cel_box(f"HouseRoof_{hx}", (0.65, 0.62, 0.26), (hx, 1.75, 1.18), "#B45309")
        spawn_particle_field("floating_cash", 20, (0, 0.8, 1.6), (2.2, 0.4, 0.7), f0, f1, seed=208)
        spawn_diegetic_3d_ticker("PROFITS FLOW TO FUND INVESTORS", (0, 1.7, 2.65), scale=0.9, accent_hex="#10B981", frame_start=f0, frame_end=f1)
        focus = (0.0, 1.1, 1.25)

    elif tag in ("glowing_proxy_ballot_close_reveal", "empty_shareholder_hall_floating_ballots"):
        set_stylized_world("#191D2E", "#0C0E18", strength=0.9)
        setup_three_point_cel_lighting("#FFF3D8", "#E6B325", 3.1, 2.2)
        add_studio_floor("#131622", wet=False)
        # Rows of empty auditorium seats + glowing proxy ballots floating upward!
        for r in range(3):
            for sx in range(-3, 4):
                add_cel_box(f"EmptySeat_{r}_{sx}", (0.28, 0.26, 0.34), (sx * 0.82, 0.8 + r * 0.95, 0.34), "#334155")
        for bi in range(9):
            bx = -1.8 + (bi % 5) * 0.9
            bz = 0.9 + (bi // 3) * 0.65
            bal = add_cel_box(f"FloatingBallot_{bi}", (0.22, 0.02, 0.30), (bx, 0.4, bz), "#E6B325", outline=0.0, emission_strength=3.4)
            bal.location = Vector((bx * 0.3, 0.8, bz + 1.35))
            bal.rotation_euler = Euler((0.3, 0.4, 0.5), "XYZ")
            bal.keyframe_insert(data_path="location", frame=f1)
            bal.keyframe_insert(data_path="rotation_euler", frame=f1)
        spawn_diegetic_3d_ticker("PROXY VOTE • DEFAULT FUND BALLOT", (0, 2.4, 3.1), scale=0.95, accent_hex="#E6B325", frame_start=f0, frame_end=f1)
        focus = (0.0, 0.6, 1.45)
        scene_scale = 0.82 if tag == "glowing_proxy_ballot_close_reveal" else 1.12

    else:  # valet_front_row_manhattan_boardroom
        set_stylized_world("#131C2E", "#0A0E18", strength=0.95)
        setup_three_point_cel_lighting("#FFF6E5", "#E6B325", 3.4, 2.2)
        add_studio_floor("#111723", wet=True)
        add_cel_box("BoardTable", (2.45, 0.95, 0.42), (0, 0.85, 0.42), "#4A3222")
        # Giant gleaming brass gavel representing millions of pooled shareholder votes
        gavel = add_cel_cyl("GiantProxyGavel", 0.28, 0.45, (0, 0.45, 1.16), "#E6B325", rot=(0, math.pi / 2, 0.2))
        gavel.location = Vector((0, 0.45, 1.65))
        gavel.keyframe_insert(data_path="location", frame=f0)
        gavel.location = Vector((0, 0.45, 1.12))
        gavel.keyframe_insert(data_path="location", frame=min(f1, f0 + 16))
        spawn_diegetic_3d_ticker("FRONT ROW OF CORPORATE AMERICA", (0, 2.2, 3.15), scale=0.95, frame_start=f0, frame_end=f1)
        focus = (0.0, 0.55, 1.35)

    actions = shot.get("character_actions", [])
    for ci, act in enumerate(actions):
        cx = (ci - (len(actions) - 1) * 0.5) * 1.15
        rig = spawn_character(act["character"], location=(cx, -0.45, 0.0), yaw=0.2 if cx < 0 else -0.2, instance_tag=str(ci))
        walk_d = (0.85, 0.0) if tag == "everyday_savers_ramp_march" else (0.0, 0.0)
        animate_character_action(rig, act, f0, f1, global_frame_offset=int(shot["frame_start"]), walk_delta=walk_d)

    build_shot_camera(shot["camera"], focus_center=focus, frame_start=f0, frame_end=f1, sub_shot_index=sub, scene_scale=scene_scale)

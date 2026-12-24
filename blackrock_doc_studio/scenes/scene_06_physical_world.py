"""
Segment 6 (`6:55` – `8:20`) — 2024–2026 Pivot: From Paper Stocks to Physical Infrastructure.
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


def build_shot(shot: dict) -> None:
    if shot["shot_type"] == "kinetic_black":
        build_kinetic_black_beat_scene(shot, frame_start=1)
        return

    f0 = 1
    f1 = int(shot["duration_frames"])
    tag = shot["visual_tag"]
    sub = int(shot.get("sub_shot_index", 0))
    focus = (0.0, 0.9, 1.45)
    scene_scale = 1.1

    if tag in ("timeline_2024_2026_steel_horizon", "paper_stocks_dissolve_into_steel_bones"):
        set_stylized_world("#182232", "#0B1018", strength=0.92)
        setup_three_point_cel_lighting("#FFF4DC", "#E6B325", 3.3, 2.4)
        add_studio_floor("#111722", wet=True)

        # Heavy structural steel I-beams & glowing copper power conduits ("physical bones")
        for gx in (-2.2, 0.0, 2.2):
            beam = add_cel_box(f"SteelGirder_{gx}", (0.24, 0.24, 1.65), (gx, 1.85, 1.65), "#334155")
            if tag == "paper_stocks_dissolve_into_steel_bones":
                beam.location = Vector((gx, 1.85, -0.4))
                beam.keyframe_insert(data_path="location", frame=f0)
                beam.location = Vector((gx, 1.85, 1.65))
                beam.keyframe_insert(data_path="location", frame=f1)
        add_cel_box("SteelCrossBeam", (2.85, 0.26, 0.22), (0, 1.85, 3.15), "#475569")
        add_cel_cyl("CopperConduit", 0.11, 2.8, (0, 1.55, 0.35), "#F59E0B", rot=(0, math.pi / 2, 0), outline=0.0, emission_strength=3.0)

        if tag == "paper_stocks_dissolve_into_steel_bones":
            # Paper stock certificates fluttering away upward
            for pi in range(8):
                px = -1.8 + pi * 0.52
                sheet = add_cel_box(f"PaperStock_{pi}", (0.18, 0.12, 0.008), (px, 0.65, 1.1 + (pi % 3) * 0.25), "#F4EFE2")
                sheet.location = Vector((px, 0.65, 1.0))
                sheet.keyframe_insert(data_path="location", frame=f0)
                sheet.location = Vector((px + 0.35, 0.95, 2.95))
                sheet.scale = Vector((0.25, 0.25, 0.25))
                sheet.keyframe_insert(data_path="location", frame=f1)
                sheet.keyframe_insert(data_path="scale", frame=f1)
            spawn_diegetic_3d_ticker("BEYOND PAPER STOCKS • PHYSICAL BONES OF THE WORLD", (0, 2.1, 3.85), scale=0.98, accent_hex="#E6B325", frame_start=f0, frame_end=f1)
        else:
            spawn_diegetic_3d_ticker("2024 — 2026 • BLACKROCK REAL-ASSETS PIVOT", (0, 2.1, 3.85), scale=1.0, accent_hex="#E6B325", frame_start=f0, frame_end=f1)
        focus = (0.0, 1.2, 1.65)

    elif tag == "oct_2024_gip_airports_pipelines_grids":
        set_stylized_world("#132238", "#0A111D", strength=0.95)
        setup_three_point_cel_lighting("#FFF6E5", "#E6B325", 3.4, 2.5)
        add_studio_floor("#0E1726", wet=True)

        # Runway + Animated taking-off Jet + Glowing Energy Pipeline + High-Voltage Grid Towers
        add_cel_box("AirportRunway", (2.8, 0.55, 0.05), (0, 1.35, 0.06), "#1E293B")
        jet = add_cel_box("InfraJet", (0.42, 0.14, 0.10), (-1.9, 1.35, 0.24), "#F8FAFC")
        jet.location = Vector((-1.9, 1.35, 0.22))
        jet.rotation_euler = Euler((0, -0.18, 0), "XYZ")
        jet.keyframe_insert(data_path="location", frame=f0)
        jet.location = Vector((1.95, 1.35, 1.45))
        jet.keyframe_insert(data_path="location", frame=f1)

        add_cel_cyl("EnergyPipeline", 0.14, 2.7, (0, 2.25, 0.28), "#E6B325", rot=(0, math.pi / 2, 0), outline=0.0, emission_strength=3.0)
        for tx in (-2.1, 0.0, 2.1):
            add_cel_box(f"GridPylon_{tx}", (0.18, 0.18, 1.25), (tx, 2.65, 1.25), "#475569")
            add_cel_box(f"GridCrossarm_{tx}", (0.55, 0.06, 0.06), (tx, 2.65, 2.25), "#00D4FF", outline=0.0, emission_strength=3.2)

        spawn_diegetic_3d_ticker("OCT 2024 • GLOBAL INFRASTRUCTURE PARTNERS ($12.5B • $170B AUM)", (0, 2.7, 3.65), scale=0.95, accent_hex="#E6B325", frame_start=f0, frame_end=f1)
        focus = (0.0, 1.5, 1.45)
        scene_scale = 1.2

    elif tag == "july_2025_hps_157b_private_credit_vault":
        set_stylized_world("#161D2C", "#0A0E16", strength=0.92)
        setup_three_point_cel_lighting("#FFF3DC", "#E6B325", 3.3, 2.4)
        add_studio_floor("#0F141F", wet=True)

        # Left: Sleepy marble Traditional Bank; Right: Glowing Obsidian HPS Private Credit Vault
        add_cel_box("OldMarbleBank", (1.05, 0.65, 1.15), (-1.85, 1.65, 1.15), "#64748B")
        spawn_diegetic_3d_ticker("TRADITIONAL BANK", (-1.85, 1.25, 2.55), scale=0.62, accent_hex="#94A3B8", frame_start=f0, frame_end=f1)

        add_cel_box("HPSPrivateVault", (1.25, 0.75, 1.45), (1.45, 1.55, 1.45), "#14161F")
        wheel = add_cel_cyl("VaultDoorWheel", 0.58, 0.08, (1.45, 0.76, 1.45), "#E6B325", rot=(math.pi / 2, 0, 0), outline=0.0, emission_strength=3.4)
        wheel.rotation_euler = Euler((math.pi / 2, 0.0, 0.0), "XYZ")
        wheel.keyframe_insert(data_path="rotation_euler", frame=f0)
        wheel.rotation_euler = Euler((math.pi / 2, 1.65, 0.0), "XYZ")
        wheel.keyframe_insert(data_path="rotation_euler", frame=f1)

        spawn_diegetic_3d_ticker("JUL 2025 • HPS PRIVATE CREDIT (+$157 BILLION)", (0.35, 2.1, 3.65), scale=1.0, accent_hex="#E6B325", frame_start=f0, frame_end=f1)
        focus = (0.35, 1.1, 1.5)
        scene_scale = 1.18

    elif tag in ("july_2026_aligned_40b_ai_data_centers", "aerial_pullback_above_connected_city"):
        set_stylized_world("#061022", "#030710", strength=1.0)
        setup_three_point_cel_lighting("#E0F7FF", "#00D4FF", 2.8, 3.2)
        add_studio_floor("#070F1D", wet=True)

        # Monumental Aligned AI Data Center server halls pulsing with electric cyan compute streams
        for rx in (-2.2, -0.75, 0.75, 2.2):
            add_cel_box(f"AIServerHall_{rx}", (0.48, 1.35, 1.15), (rx, 1.85, 1.15), "#141824")
            add_cel_box(f"CyanRackStrip_{rx}", (0.08, 1.38, 0.95), (rx, 1.12, 1.15), "#00D4FF", outline=0.0, emission_strength=4.2)
        spawn_particle_field("cyan_data_orbs", 34, (0, 1.3, 1.9), (2.8, 1.4, 1.2), f0, f1, seed=605)
        lbl = "JUL 2026 • $40B ALIGNED AI DATA CENTERS" if "aligned" in tag else "STOCKS + PRIVATE LOANS + POWER GRIDS + AI CLOUD"
        spawn_diegetic_3d_ticker(lbl, (0, 2.4, 3.55), scale=1.02, accent_hex="#00D4FF", frame_start=f0, frame_end=f1)
        focus = (0.0, 1.3, 1.55)
        scene_scale = 1.35 if "aerial" in tag else 1.15

    else:  # house_xray_underworld_cables_diorama
        set_stylized_world("#10192B", "#070B14", strength=0.95)
        setup_three_point_cel_lighting("#FFF6E5", "#00D4FF", 3.2, 2.8)
        add_studio_floor("#0A0F1A", wet=True)

        # Two-story X-Ray Diorama: Upper Consumer Living Room (Z = 1.6..3.1) + Underground Infrastructure Cutaway (Z = 0.1..1.5)
        add_cel_box("HouseFloorSlab", (2.85, 1.15, 0.09), (0, 1.35, 1.55), "#334155")
        add_cel_box("HouseBackWall", (2.75, 0.08, 0.82), (0, 2.42, 2.45), "#253046")
        # Upper everyday life props: Streaming TV, AI Laptop, Grocery Bag, Warm Ceiling Lamp
        add_cel_box("StreamingTV", (0.58, 0.04, 0.34), (-1.25, 2.28, 2.35), "#00D4FF", outline=0.0, emission_strength=3.2)
        add_cel_box("AILaptop", (0.24, 0.18, 0.16), (0.0, 1.35, 1.82), "#00D4FF", outline=0.0, emission_strength=3.4)
        add_cel_box("GroceryBag", (0.22, 0.16, 0.26), (1.25, 1.35, 1.88), "#D69E5C")
        add_cel_cyl("CeilingLamp", 0.22, 0.08, (0, 1.45, 3.15), "#FFF3C4", outline=0.0, emission_strength=4.0)

        # Underground cutaway conduits converging on BlackRock Infrastructure Hub
        add_cel_box("UndergroundCore", (0.85, 0.55, 0.42), (0, 1.35, 0.52), "#14161F")
        conduits = [(-1.45, "#E6B325", "LOANS"), (0.0, "#10B981", "GRIDS"), (1.45, "#00D4FF", "AI CLOUD")]
        for cx, ccol, cname in conduits:
            pipe = add_cel_cyl(f"UndergroundPipe_{cname}", 0.09, 0.55, (cx, 1.35, 1.02), ccol, outline=0.0, emission_strength=3.8)
            pipe.scale = Vector((0.85, 0.85, 1.0))
            pipe.keyframe_insert(data_path="scale", frame=f0)
            pipe.scale = Vector((1.18, 1.18, 1.0))
            pipe.keyframe_insert(data_path="scale", frame=f1)

        spawn_diegetic_3d_ticker("UNDERNEATH DAILY LIFE: PRIVATE LOANS • POWER GRIDS • AI DATA CENTERS", (0, 2.35, 3.78), scale=0.92, accent_hex="#00D4FF", frame_start=f0, frame_end=f1)
        focus = (0.0, 1.35, 1.65)
        scene_scale = 1.22

    actions = shot.get("character_actions", [])
    for ci, act in enumerate(actions):
        cz = 1.64 if (tag == "house_xray_underworld_cables_diorama" and act["character"] == "Consumer") else 0.0
        cx = -1.95 if (tag == "house_xray_underworld_cables_diorama" and act["character"] == "Analyst") else (ci - (len(actions) - 1) * 0.5) * 1.2
        cy = 1.15 if cz > 0 else -0.45
        rig = spawn_character(act["character"], location=(cx, cy, cz), yaw=0.15 if cx < 0 else -0.15, instance_tag=str(ci))
        walk_d = (1.15, 0.25) if (tag == "july_2025_hps_157b_private_credit_vault" and ci > 0) else (0.0, 0.0)
        animate_character_action(rig, act, f0, f1, global_frame_offset=int(shot["frame_start"]), walk_delta=walk_d)

    build_shot_camera(shot["camera"], focus_center=focus, frame_start=f0, frame_end=f1, sub_shot_index=sub, scene_scale=scene_scale)

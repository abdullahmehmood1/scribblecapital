"""
Kinetic White-on-Black Punchline Beats & Diegetic 3D In-World Tickers (`kinetic_text.py`).

1. `build_kinetic_black_beat_scene`:
   Pure `#0A0A0D` black void where crisp white handwritten-marker style 3D typography
   pops and animates word-by-word in sync with real audio `words` timestamps, accented
   with gold/crimson underline strokes (e.g. "Not billion. Trillion.", "I screwed up. And it was bad.").
2. `spawn_diegetic_3d_ticker`:
   Physically mounted 3D architectural LED/brass signage (`$15.5 TRILLION`, `5,805 COMPANIES`,
   `+$2 BILLION / DAY`) embedded on building facades, garage portals, and glass walls.
"""

import math
import bpy
from mathutils import Euler, Vector

from blender_core.shaders import (
    apply_ink_outline,
    hex_to_linear,
    make_cel_material,
    make_emission_material,
    set_stylized_world,
)


def _create_3d_text_obj(
    name: str,
    body: str,
    size: float,
    extrude: float,
    mat: bpy.types.Material,
    align_x: str = "CENTER",
) -> bpy.types.Object:
    curve = bpy.data.curves.new(name=name + "_Curve", type="FONT")
    curve.body = body
    curve.size = size
    curve.extrude = extrude
    curve.bevel_depth = extrude * 0.15
    curve.align_x = align_x
    curve.align_y = "CENTER"

    obj = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    # Orient upright facing -Y (front camera view)
    obj.rotation_euler = Euler((math.pi / 2, 0.0, 0.0), "XYZ")
    return obj


def build_kinetic_black_beat_scene(shot: dict, frame_start: int = 1) -> None:
    """
    Constructs a pure `#0A0A0D` black interstitial punchline shot where words pop on
    one-by-one locked to `shot['words']` real timestamps, with subtle camera push-in.
    """
    dur = int(shot["duration_frames"])
    f_end = frame_start + dur - 1
    set_stylized_world("#0A0A0D", "#060608", strength=1.0)

    # Pure matte black backdrop wall so zero stray reflections appear
    bpy.ops.mesh.primitive_plane_add(size=40.0, location=(0, 3.0, 1.5), rotation=(math.pi / 2, 0, 0))
    bg_plane = bpy.context.active_object
    bg_plane.name = "KineticBlackVoidPlane"
    bg_plane.data.materials.append(make_emission_material("PB_PureBlackVoid", "#0A0A0D", strength=1.0))

    m_white = make_emission_material("PB_MarkerWhite", "#F8FAFC", strength=2.2)
    m_gold = make_emission_material("PB_MarkerGold", "#E6B325", strength=3.0)
    m_red = make_emission_material("PB_MarkerCrimson", "#D9383A", strength=3.0)

    raw_text = shot.get("narration_text", "").strip()
    tokens = raw_text.split() if raw_text else ["BLACKROCK"]
    word_timings = shot.get("words", [])
    shot_s0 = float(shot.get("start_sec", 0.0))

    # Wrap words into clean balanced lines (max ~24 chars per line)
    lines: list[list[tuple[int, str]]] = []
    cur_line: list[tuple[int, str]] = []
    cur_chars = 0
    for wi, tok in enumerate(tokens):
        if cur_line and cur_chars + 1 + len(tok) > 24:
            lines.append(cur_line)
            cur_line = [(wi, tok)]
            cur_chars = len(tok)
        else:
            cur_line.append((wi, tok))
            cur_chars += len(tok) + (1 if len(cur_line) > 1 else 0)
    if cur_line:
        lines.append(cur_line)

    font_size = 0.52 if len(tokens) <= 5 else (0.38 if len(tokens) <= 12 else 0.31)
    line_spacing = font_size * 1.48
    top_z = 1.5 + (len(lines) - 1) * line_spacing * 0.5

    highlight_keywords = {
        "trillion", "backwards", "screwed", "bad", "glasses", "villain", "competitors", "blackrock's"
    }

    for li, line_items in enumerate(lines):
        line_str = " ".join(t for _, t in line_items)
        total_w = len(line_str) * font_size * 0.54
        cursor_x = -total_w * 0.5
        z_pos = top_z - li * line_spacing

        for wi, tok in line_items:
            clean = tok.lower().strip(".,!?:;\"'()")
            is_accent = clean in highlight_keywords
            w_mat = m_red if clean in {"bad", "screwed", "backwards", "villain"} else (m_gold if is_accent else m_white)

            w_width = len(tok) * font_size * 0.54
            x_center = cursor_x + w_width * 0.5
            cursor_x += w_width + font_size * 0.30

            t_obj = _create_3d_text_obj(f"KineticWord_{wi}", tok, font_size, 0.012, w_mat, align_x="CENTER")
            # Slight organic handwritten marker tilt
            marker_tilt = ((wi % 3) - 1) * 0.022
            t_obj.location = Vector((x_center, 0.0, z_pos))
            t_obj.rotation_euler = Euler((math.pi / 2, marker_tilt, 0.0), "XYZ")

            # Compute exact reveal frame locked to audio word timestamp
            if wi < len(word_timings):
                rel_s = max(0.0, float(word_timings[wi]["start"]) - shot_s0)
                f_on = frame_start + min(dur - 5, max(0, int(round(rel_s * 24))))
            else:
                f_on = frame_start + int((dur * 0.72) * (wi / max(1, len(tokens))))

            if f_on > frame_start:
                t_obj.scale = Vector((0.001, 0.001, 0.001))
                t_obj.keyframe_insert(data_path="scale", frame=frame_start)
                t_obj.keyframe_insert(data_path="scale", frame=max(frame_start, f_on - 1))

            t_obj.scale = Vector((1.16, 1.16, 1.16))
            t_obj.keyframe_insert(data_path="scale", frame=f_on + 2)
            t_obj.scale = Vector((1.0, 1.0, 1.0))
            t_obj.keyframe_insert(data_path="scale", frame=min(f_end, f_on + 5))

            if is_accent:
                # Handwritten marker underline sweeping left-to-right beneath punchline word
                bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x_center, -0.02, z_pos - font_size * 0.56))
                uline = bpy.context.active_object
                uline.name = f"MarkerUnderline_{wi}"
                uline.data.materials.append(w_mat)
                uline.scale = Vector((0.001, 0.02, 0.026))
                uline.keyframe_insert(data_path="scale", frame=frame_start)
                if f_on > frame_start:
                    uline.keyframe_insert(data_path="scale", frame=f_on)
                uline.scale = Vector((max(0.25, w_width * 0.96), 0.02, 0.026))
                uline.keyframe_insert(data_path="scale", frame=min(f_end, f_on + 6))

    # Dedicated tight orthographic-feel push-in camera directly framing the kinetic marker text
    cam_d = bpy.data.cameras.new("KineticCam")
    cam_d.lens = 58.0
    cam_o = bpy.data.objects.new("KineticCam", cam_d)
    bpy.context.scene.collection.objects.link(cam_o)
    bpy.context.scene.camera = cam_o

    cam_o.rotation_euler = Euler((math.pi / 2, 0.0, 0.0), "XYZ")
    cam_o.location = Vector((0.0, -7.2, 1.5))
    cam_o.keyframe_insert(data_path="location", frame=frame_start)
    cam_o.location = Vector((0.0, -6.35, 1.5))
    cam_o.keyframe_insert(data_path="location", frame=f_end)


def spawn_diegetic_3d_ticker(
    text: str,
    location: tuple[float, float, float] = (0.0, 2.2, 3.1),
    scale: float = 1.0,
    accent_hex: str = "#E6B325",
    housing_hex: str = "#161922",
    yaw: float = 0.0,
    frame_start: int = 1,
    frame_end: int = 72,
) -> bpy.types.Object:
    """
    Creates an in-world architectural 3D ticker board / brass plaque physically mounted
    inside the 3D set (never a flat PowerPoint HUD overlay).
    """
    if not text:
        dummy = bpy.data.objects.new("EmptyTicker", None)
        bpy.context.scene.collection.objects.link(dummy)
        return dummy

    root = bpy.data.objects.new("DiegeticTickerRoot", None)
    root.location = Vector(location)
    root.rotation_euler = Euler((0.0, 0.0, yaw), "XYZ")
    bpy.context.scene.collection.objects.link(root)

    board_w = max(1.8, min(6.2, len(text) * 0.175)) * scale
    board_h = 0.52 * scale

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0.06, 0))
    housing = bpy.context.active_object
    housing.name = "TickerHousing"
    housing.scale = Vector((board_w, 0.12 * scale, board_h))
    housing.data.materials.append(make_cel_material("PB_TickerHousing", housing_hex))
    apply_ink_outline(housing, thickness=0.015)
    housing.parent = root
    housing.location = Vector((0, 0.06, 0))

    # Glowing trim rail
    m_glow = make_emission_material(f"PB_TickerGlow_{accent_hex.lstrip('#')}", accent_hex, strength=3.4)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.01, board_h * 0.48))
    rail = bpy.context.active_object
    rail.scale = Vector((board_w * 0.96, 0.03 * scale, 0.035 * scale))
    rail.data.materials.append(m_glow)
    rail.parent = root
    rail.location = Vector((0, -0.01, board_h * 0.48))

    txt_size = min(0.28, (board_w * 0.86) / max(4, len(text) * 0.58))
    t_obj = _create_3d_text_obj("DiegeticTickerText", text, txt_size, 0.015 * scale, m_glow)
    t_obj.parent = root
    t_obj.location = Vector((0, -0.03 * scale, -0.02 * scale))

    # Subtle physical pop-in mount settles quickly in first 8 frames
    root.scale = Vector((0.86, 0.86, 0.86))
    root.keyframe_insert(data_path="scale", frame=frame_start)
    root.scale = Vector((1.0, 1.0, 1.0))
    root.keyframe_insert(data_path="scale", frame=min(frame_end, frame_start + 7))

    return root

"""
Immutable 2.5D/3D Rigged Character System (`characters.py`).

Replicates the "Paper Billions" character design grammar:
  - Stylized pill/oval cel-shaded 3D bodies with crisp black inverted-hull ink outlines
  - Thin articulated ink-black (`#111318`) stick-figure arms & legs driven by a clean
    17-bone Armature (`pelvis`, `spine`, `neck`, `head`, `arm_u.L/R`, `arm_l.L/R`,
    `hand.L/R`, `leg_u.L/R`, `leg_l.L/R`, `foot.L/R`, `prop_socket.R`)
  - Swappable 2D Facial Acting Plane on the head surface with blinking eyelids,
    expressive eyebrow acting, 2D emotion pop-up overlays (sweat drop, shock burst,
    anger cross-vein), and audio-RMS-driven mouth lip-sync!
"""

import json
import math
import sys
from pathlib import Path
import bpy
import bmesh
from mathutils import Euler, Vector

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import AUDIO_DIR, CHARACTER_BIBLE
from blender_core.shaders import apply_ink_outline, make_cel_material, make_emission_material

_LIPSYNC_CACHE: list[float] | None = None


def _get_lipsync_rms() -> list[float]:
    global _LIPSYNC_CACHE
    if _LIPSYNC_CACHE is not None:
        return _LIPSYNC_CACHE
    rms_p = AUDIO_DIR / "lipsync_rms_24fps.json"
    if rms_p.exists():
        _LIPSYNC_CACHE = json.loads(rms_p.read_text(encoding="utf-8"))
    else:
        _LIPSYNC_CACHE = []
    return _LIPSYNC_CACHE


def _make_mesh_prim(
    kind: str,
    name: str,
    scale: tuple[float, float, float],
    mat: bpy.types.Material,
    outline: float = 0.012,
    segments: int = 22,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name + "_m")
    bm = bmesh.new()
    if kind == "pill":
        bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=16, radius=1.0)
    elif kind == "cyl":
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=14, radius1=1.0, radius2=0.95, depth=2.0)
    elif kind == "box":
        bmesh.ops.create_cube(bm, size=2.0)
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.14, segments=2, affect="EDGES")
    elif kind == "disc":
        bmesh.ops.create_circle(bm, cap_ends=True, cap_tris=False, segments=18, radius=1.0)
    else:
        bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=14, radius=1.0)

    for v in bm.verts:
        v.co.x *= scale[0]
        v.co.y *= scale[1]
        v.co.z *= scale[2]
    for f in bm.faces:
        f.smooth = kind != "disc"
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    if outline > 0:
        apply_ink_outline(obj, thickness=outline)
    return obj


def _bind_to_bone(obj: bpy.types.Object, arm: bpy.types.Object, bone_name: str, local_pos: tuple, local_rot=(0.0, 0.0, 0.0)) -> None:
    bone = arm.data.bones[bone_name]
    obj.parent = arm
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name
    obj.matrix_parent_inverse = (arm.matrix_world @ bone.matrix_local).inverted()
    mw = arm.matrix_world @ Vector(local_pos)
    mat = Euler(local_rot, "XYZ").to_matrix().to_4x4()
    mat.translation = mw
    obj.matrix_world = arm.matrix_world @ (Matrix_loc_rot(local_pos, local_rot))


def Matrix_loc_rot(loc: tuple, rot: tuple):
    m = Euler(rot, "XYZ").to_matrix().to_4x4()
    m.translation = Vector(loc)
    return m


def spawn_character(
    char_key: str,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    yaw: float = 0.0,
    instance_tag: str = "",
) -> dict:
    """
    Spawns an immutable rigged character from `CHARACTER_BIBLE` at `location` facing `-Y` (rotated by `yaw`).
    Returns dict with `armature`, `mouth`, `brows`, `eyelids`, `emotion_props`, and `prop_socket_bone`.
    """
    spec = CHARACTER_BIBLE.get(char_key, CHARACTER_BIBLE["Analyst"])
    uid = f"{char_key}{('_' + instance_tag) if instance_tag else ''}"
    h_ratio = spec["body_height"] / 1.74

    arm_data = bpy.data.armatures.new(f"{uid}_ArmData")
    arm = bpy.data.objects.new(f"{uid}_Rig", arm_data)
    arm.location = Vector(location)
    arm.rotation_euler = Euler((0.0, 0.0, yaw), "XYZ")
    bpy.context.scene.collection.objects.link(arm)

    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_b(bn: str, h: tuple, t: tuple, parent_n: str | None = None):
        b = eb.new(bn)
        b.head = Vector((h[0], h[1], h[2] * h_ratio))
        b.tail = Vector((t[0], t[1], t[2] * h_ratio))
        if parent_n:
            b.parent = eb[parent_n]
        return b

    add_b("root", (0, 0, 0), (0, 0, 0.2))
    add_b("pelvis", (0, 0, 0.68), (0, 0, 0.80), "root")
    add_b("spine", (0, 0, 0.80), (0, 0, 1.32), "pelvis")
    add_b("neck", (0, 0, 1.32), (0, 0, 1.40), "spine")
    add_b("head", (0, 0, 1.40), (0, 0, 1.74), "neck")

    for s, sx in [("L", 1.0), ("R", -1.0)]:
        add_b(f"arm_u.{s}", (0.22 * sx, 0, 1.24), (0.25 * sx, 0, 0.98), "spine")
        add_b(f"arm_l.{s}", (0.25 * sx, 0, 0.98), (0.26 * sx, -0.04, 0.74), f"arm_u.{s}")
        add_b(f"hand.{s}", (0.26 * sx, -0.04, 0.74), (0.26 * sx, -0.08, 0.66), f"arm_l.{s}")
        add_b(f"prop_socket.{s}", (0.26 * sx, -0.08, 0.69), (0.26 * sx, -0.16, 0.69), f"hand.{s}")

        add_b(f"leg_u.{s}", (0.10 * sx, 0, 0.68), (0.10 * sx, 0, 0.36), "pelvis")
        add_b(f"leg_l.{s}", (0.10 * sx, 0, 0.36), (0.10 * sx, 0, 0.05), f"leg_u.{s}")
        add_b(f"foot.{s}", (0.10 * sx, 0, 0.05), (0.10 * sx, -0.14, 0.02), f"leg_l.{s}")

    bpy.ops.object.mode_set(mode="OBJECT")

    # Materials
    m_suit = make_cel_material(f"{char_key}_Suit", spec["suit_color"])
    m_shirt = make_cel_material(f"{char_key}_Shirt", spec["shirt_color"])
    m_skin = make_cel_material(f"{char_key}_Skin", spec["skin_color"])
    m_hair = make_cel_material(f"{char_key}_Hair", spec["hair_color"])
    m_ink = make_cel_material("PB_StickLimbInk", "#111318", shadow_factor=0.8, highlight_boost=1.0)
    m_white = make_cel_material("PB_EyeWhite", "#FFFFFF", shadow_factor=0.9)
    m_hand = make_cel_material(f"{char_key}_Hand", spec.get("glove_color") or spec["skin_color"])

    # 1. Pill/Oval Body & Shirt/Tie Details
    tr = spec["torso_radius"]
    torso = _make_mesh_prim("pill", f"{uid}_PillTorso", (tr[0], tr[1], tr[2] * h_ratio), m_suit, outline=0.015)
    _bind_to_bone(torso, arm, "spine", (0, 0, 1.04 * h_ratio))

    collar = _make_mesh_prim("box", f"{uid}_Collar", (0.075, 0.03, 0.12 * h_ratio), m_shirt, outline=0.006)
    _bind_to_bone(collar, arm, "spine", (0, -tr[1] * 0.90, 1.21 * h_ratio))

    if spec.get("tie_color"):
        m_tie = make_cel_material(f"{char_key}_Tie", spec["tie_color"])
        tie = _make_mesh_prim("box", f"{uid}_Tie", (0.028, 0.022, 0.15 * h_ratio), m_tie, outline=0.005)
        _bind_to_bone(tie, arm, "spine", (0, -tr[1] * 0.97, 1.15 * h_ratio))

    # 2. Stylized Oval Head + Hair / Cap / Glasses
    head = _make_mesh_prim("pill", f"{uid}_Head", (0.165, 0.155, 0.185 * h_ratio), m_skin, outline=0.014)
    _bind_to_bone(head, arm, "head", (0, 0, 1.56 * h_ratio))

    hs = spec["hair_style"]
    if hs == "peaked_valet_cap":
        cap = _make_mesh_prim("cyl", f"{uid}_ValetCap", (0.175, 0.17, 0.055), m_hair, outline=0.01)
        _bind_to_bone(cap, arm, "head", (0, 0, 1.73 * h_ratio))
        m_gold = make_cel_material("PB_ValetGoldBand", "#E6B325")
        band = _make_mesh_prim("cyl", f"{uid}_CapBand", (0.178, 0.173, 0.015), m_gold, outline=0.0)
        _bind_to_bone(band, arm, "head", (0, 0, 1.69 * h_ratio))
        visor = _make_mesh_prim("box", f"{uid}_Visor", (0.12, 0.06, 0.01), m_ink, outline=0.0)
        _bind_to_bone(visor, arm, "head", (0, -0.16, 1.68 * h_ratio))
    elif hs == "yellow_helmet":
        helm = _make_mesh_prim("pill", f"{uid}_Helmet", (0.19, 0.21, 0.11), m_hair, outline=0.012)
        _bind_to_bone(helm, arm, "head", (0, 0.01, 1.71 * h_ratio))
    elif hs == "silver_balding_crown":
        for side_x in (-0.15, 0.15):
            fringe = _make_mesh_prim("pill", f"{uid}_HairSide_{side_x}", (0.038, 0.11, 0.055), m_hair, outline=0.006)
            _bind_to_bone(fringe, arm, "head", (side_x, 0.01, 1.60 * h_ratio))
    elif hs == "spiky_messy":
        for si, (ox, oy, oz, rot_y) in enumerate([(-0.08, 0, 1.74, -0.4), (0.0, -0.03, 1.76, 0.0), (0.08, 0, 1.74, 0.4), (0, 0.06, 1.73, 0.2)]):
            spike = _make_mesh_prim("box", f"{uid}_Spike_{si}", (0.055, 0.075, 0.065), m_hair, outline=0.008)
            _bind_to_bone(spike, arm, "head", (ox, oy, oz * h_ratio), (0, rot_y, 0))
    else:
        crown = _make_mesh_prim("pill", f"{uid}_HairTop", (0.175, 0.168, 0.095), m_hair, outline=0.01)
        _bind_to_bone(crown, arm, "head", (0.01, 0.015, 1.69 * h_ratio))

    if spec.get("glasses"):
        for side, sx in [("L", 0.062), ("R", -0.062)]:
            kind_g = "cyl" if "round" in spec["glasses"] else "box"
            g_rim = _make_mesh_prim(kind_g, f"{uid}_Glass_{side}", (0.044, 0.044, 0.006), m_ink, outline=0.0)
            _bind_to_bone(g_rim, arm, "head", (sx, -0.162, 1.58 * h_ratio), (math.pi / 2, 0, 0))

    # 3. Swappable 2D Facial Acting Plane (Eyes, Brows, Blink Lids, Audio Mouth, Emotion Pop-ups)
    eyelids = []
    brows = []
    for side, sx in [("L", 0.058), ("R", -0.058)]:
        eye_bg = _make_mesh_prim("disc", f"{uid}_Eye_{side}", (0.030, 0.034, 1.0), m_white, outline=0.0)
        _bind_to_bone(eye_bg, arm, "head", (sx, -0.156, 1.58 * h_ratio), (math.pi / 2, 0, 0))

        pupil = _make_mesh_prim("disc", f"{uid}_Pupil_{side}", (0.014, 0.017, 1.0), m_ink, outline=0.0)
        _bind_to_bone(pupil, arm, "head", (sx, -0.159, 1.58 * h_ratio), (math.pi / 2, 0, 0))

        lid = _make_mesh_prim("box", f"{uid}_Lid_{side}", (0.033, 0.006, 0.036), m_skin, outline=0.0)
        _bind_to_bone(lid, arm, "head", (sx, -0.160, 1.605 * h_ratio))
        lid.scale = Vector((1.0, 1.0, 0.05))
        eyelids.append(lid)

        brow = _make_mesh_prim("box", f"{uid}_Brow_{side}", (0.034, 0.006, 0.008), m_ink, outline=0.0)
        _bind_to_bone(brow, arm, "head", (sx, -0.161, 1.632 * h_ratio))
        brows.append(brow)

        if spec.get("eye_bags"):
            bag = _make_mesh_prim("box", f"{uid}_EyeBag_{side}", (0.026, 0.004, 0.004), m_ink, outline=0.0)
            _bind_to_bone(bag, arm, "head", (sx, -0.158, 1.538 * h_ratio))

    mouth = _make_mesh_prim("box", f"{uid}_Mouth2D", (0.042, 0.006, 0.010), m_ink, outline=0.0)
    _bind_to_bone(mouth, arm, "head", (0.0, -0.158, 1.488 * h_ratio))

    # 2D Emotion Overlays (hidden at scale 0.001 unless triggered by shot expression!)
    sweat = _make_mesh_prim("pill", f"{uid}_SweatDrop", (0.018, 0.012, 0.032), make_emission_material("PB_SweatCyan", "#38BDF8", 2.2), outline=0.004)
    _bind_to_bone(sweat, arm, "head", (-0.145, -0.11, 1.64 * h_ratio))
    sweat.scale = Vector((0.001, 0.001, 0.001))

    shock_star = _make_mesh_prim("box", f"{uid}_ShockBurst", (0.055, 0.008, 0.014), make_emission_material("PB_ShockGold", "#E6B325", 3.5), outline=0.0)
    _bind_to_bone(shock_star, arm, "head", (0.19, -0.08, 1.72 * h_ratio), (0, -0.45, 0))
    shock_star.scale = Vector((0.001, 0.001, 0.001))

    anger_vein = _make_mesh_prim("box", f"{uid}_AngerVein", (0.028, 0.008, 0.028), make_emission_material("PB_AngerRed", "#D9383A", 3.0), outline=0.0)
    _bind_to_bone(anger_vein, arm, "head", (0.12, -0.13, 1.67 * h_ratio))
    anger_vein.scale = Vector((0.001, 0.001, 0.001))

    # 4. Articulated Thin Ink-Black Stick-Figure Arms & Legs
    limb_r = 0.021
    for s, sx in [("L", 1.0), ("R", -1.0)]:
        au = _make_mesh_prim("cyl", f"{uid}_ArmU_{s}", (limb_r, limb_r, 0.135 * h_ratio), m_ink, outline=0.0)
        _bind_to_bone(au, arm, f"arm_u.{s}", (0.235 * sx, 0, 1.11 * h_ratio))

        al = _make_mesh_prim("cyl", f"{uid}_ArmL_{s}", (limb_r, limb_r, 0.125 * h_ratio), m_ink, outline=0.0)
        _bind_to_bone(al, arm, f"arm_l.{s}", (0.255 * sx, -0.02, 0.86 * h_ratio))

        hd = _make_mesh_prim("pill", f"{uid}_Hand_{s}", (0.036, 0.030, 0.042), m_hand, outline=0.008)
        _bind_to_bone(hd, arm, f"hand.{s}", (0.26 * sx, -0.05, 0.71 * h_ratio))

        lu = _make_mesh_prim("cyl", f"{uid}_LegU_{s}", (limb_r * 1.15, limb_r * 1.15, 0.165 * h_ratio), m_ink, outline=0.0)
        _bind_to_bone(lu, arm, f"leg_u.{s}", (0.10 * sx, 0, 0.52 * h_ratio))

        ll = _make_mesh_prim("cyl", f"{uid}_LegL_{s}", (limb_r * 1.1, limb_r * 1.1, 0.16 * h_ratio), m_ink, outline=0.0)
        _bind_to_bone(ll, arm, f"leg_l.{s}", (0.10 * sx, 0, 0.20 * h_ratio))

        shoe = _make_mesh_prim("box", f"{uid}_Shoe_{s}", (0.048, 0.095, 0.035), m_ink, outline=0.0)
        _bind_to_bone(shoe, arm, f"foot.{s}", (0.10 * sx, -0.045, 0.035))

    return {
        "char_key": char_key,
        "armature": arm,
        "mouth": mouth,
        "brows": brows,
        "eyelids": eyelids,
        "sweat": sweat,
        "shock_star": shock_star,
        "anger_vein": anger_vein,
    }


def animate_character_action(
    rig_bundle: dict,
    action_spec: dict,
    local_f_start: int,
    local_f_end: int,
    global_frame_offset: int = 0,
    walk_delta: tuple[float, float] = (0.0, 0.0),
) -> None:
    """
    Animates full-body pose_start -> anticipation -> pose_end, periodic blinks,
    eyebrow & emotion pop-up acting, and audio-RMS mouth lip-sync.
    """
    arm = rig_bundle["armature"]
    pb = arm.pose.bones
    dur = max(12, local_f_end - local_f_start)
    f0 = local_f_start
    f1 = f0 + int(dur * 0.25)
    f2 = f0 + int(dur * 0.68)
    f3 = local_f_end

    def krot(bn: str, fr: int, rx: float, ry: float, rz: float):
        b = pb[bn]
        b.rotation_mode = "XYZ"
        b.rotation_euler = Euler((rx, ry, rz), "XYZ")
        b.keyframe_insert(data_path="rotation_euler", frame=fr)

    def kloc(bn: str, fr: int, lx: float, ly: float, lz: float):
        b = pb[bn]
        b.location = Vector((lx, ly, lz))
        b.keyframe_insert(data_path="location", frame=fr)

    pose_tag = (action_spec.get("pose_start", "") + " " + action_spec.get("pose_end", "")).lower()
    expr = action_spec.get("expression", "calm").lower()

    # 1. Root locomotion if walking/striding/marching
    p_init = arm.location.copy()
    is_walk = any(k in pose_tag for k in ("walk", "stride", "march", "approach", "step")) or (abs(walk_delta[0]) + abs(walk_delta[1]) > 0.05)
    if is_walk:
        dx = walk_delta[0] if abs(walk_delta[0]) + abs(walk_delta[1]) > 0.05 else -math.sin(arm.rotation_euler.z) * 1.15
        dy = walk_delta[1] if abs(walk_delta[0]) + abs(walk_delta[1]) > 0.05 else -math.cos(arm.rotation_euler.z) * 1.15
        arm.location = p_init
        arm.keyframe_insert(data_path="location", frame=f0)
        arm.location = Vector((p_init.x + dx, p_init.y + dy, p_init.z))
        arm.keyframe_insert(data_path="location", frame=f3)

        step_idx = 0
        for fr in range(f0, f3 + 1, 7):
            ph = 1.0 if step_idx % 2 == 0 else -1.0
            kloc("pelvis", fr, 0.015 * ph, 0, 0.025 * abs(ph))
            krot("leg_u.L", fr, 0.48 * ph, 0, 0)
            krot("leg_u.R", fr, -0.48 * ph, 0, 0)
            krot("leg_l.L", fr, -max(0.05, 0.38 * (-ph + 0.3)), 0, 0)
            krot("leg_l.R", fr, -max(0.05, 0.38 * (ph + 0.3)), 0, 0)
            krot("arm_u.L", fr, -0.35 * ph, 0, -0.08)
            krot("arm_u.R", fr, 0.35 * ph, 0, 0.08)
            krot("spine", fr, 0.06, 0, -0.05 * ph)
            step_idx += 1

    # 2. Upper-body literal action choreography (anticipation -> action -> follow-through)
    if any(k in pose_tag for k in ("tap", "pin", "point", "gesture", "flip", "unlock", "stamp", "ring")):
        krot("spine", f0, -0.04, 0, 0.08)
        krot("arm_u.R", f0, 0.25, 0, 0.14)
        krot("arm_l.R", f0, 0.65, 0, 0)

        krot("spine", f1, -0.08, 0, 0.14)
        krot("arm_u.R", f1, -0.15, 0, 0.20)
        krot("arm_l.R", f1, 0.95, 0, 0)

        krot("spine", f2, 0.12, 0, -0.15)
        krot("arm_u.R", f2, 1.05, -0.10, 0.18)
        krot("arm_l.R", f2, 0.22, 0, 0)
        krot("arm_u.L", f2, 0.42, 0, -0.16)
        krot("head", f2, -0.06, 0.04, -0.14)

        krot("spine", f3, 0.05, 0, -0.06)
        krot("arm_u.R", f3, 0.78, 0, 0.15)
        krot("arm_l.R", f3, 0.40, 0, 0)
    elif any(k in pose_tag for k in ("slam", "despair", "brace", "flinch", "slash")):
        krot("spine", f0, -0.10, 0, 0)
        krot("arm_u.L", f0, 1.35, 0, -0.25)
        krot("arm_u.R", f0, 1.35, 0, 0.25)

        krot("spine", f2, 0.28, 0, -0.08)
        kloc("pelvis", f2, 0, 0, -0.08)
        krot("leg_u.L", f2, 0.25, 0, 0)
        krot("leg_l.L", f2, -0.28, 0, 0)
        krot("arm_u.L", f2, 1.15, 0.2, -0.12)
        krot("arm_u.R", f2, 1.15, -0.2, 0.12)
        krot("arm_l.L", f2, 1.05, 0, 0.35)
        krot("arm_l.R", f2, 1.05, 0, -0.35)
        krot("head", f2, 0.26, 0, 0.10)

        krot("spine", f3, 0.20, 0, 0.04)
    elif any(k in pose_tag for k in ("type", "lean", "draw", "sip", "brush", "scroll")):
        krot("spine", f0, 0.14, 0, 0)
        krot("arm_u.L", f0, 0.72, 0, -0.10)
        krot("arm_u.R", f0, 0.78, 0, 0.10)
        krot("arm_l.L", f0, 0.75, 0, 0.18)
        krot("arm_l.R", f0, 0.80, 0, -0.18)
        for fr in range(f0 + 4, f3, 6):
            alt = 1.0 if ((fr // 6) % 2 == 0) else -1.0
            krot("arm_l.R", fr, 0.82 + 0.18 * alt, 0, -0.16)
            krot("arm_l.L", fr, 0.78 - 0.16 * alt, 0, 0.16)
            krot("head", fr, 0.12, 0.03 * alt, -0.06 * alt)
    elif any(k in pose_tag for k in ("sit", "lounge", "sleeping")):
        kloc("pelvis", f0, 0, 0, -0.28)
        krot("leg_u.L", f0, 1.35, 0, -0.08)
        krot("leg_u.R", f0, 1.35, 0, 0.08)
        krot("leg_l.L", f0, -1.30, 0, 0)
        krot("leg_l.R", f0, -1.30, 0, 0)
        krot("arm_u.R", f0, 0.55, 0, 0.12)
        krot("arm_u.R", f2, 0.88, 0, 0.18)
        krot("head", f0, 0.08, 0, 0)
        krot("head", f2, -0.06, 0, -0.12)
    else:
        # Active two-handed presentation / catch / toast choreography
        krot("spine", f0, 0.0, 0, 0.06)
        krot("arm_u.L", f0, 0.32, 0, -0.14)
        krot("arm_u.R", f0, 0.36, 0, 0.14)
        krot("arm_u.L", f2, 0.85, 0, -0.26)
        krot("arm_u.R", f2, 0.92, 0, 0.26)
        krot("arm_l.L", f2, 0.45, 0, 0.10)
        krot("arm_l.R", f2, 0.45, 0, -0.10)
        krot("head", f2, -0.08, 0, 0.10)
        krot("arm_u.L", f3, 0.62, 0, -0.18)
        krot("arm_u.R", f3, 0.68, 0, 0.18)

    # 3. Periodic 2D Eyelid Blinks
    for lid in rig_bundle["eyelids"]:
        lid.scale = Vector((1.0, 1.0, 0.05))
        lid.keyframe_insert(data_path="scale", frame=f0)
        bc = f0 + 16
        while bc + 4 < f3:
            lid.scale = Vector((1.0, 1.0, 0.05))
            lid.keyframe_insert(data_path="scale", frame=bc - 2)
            lid.scale = Vector((1.0, 1.0, 1.0))
            lid.keyframe_insert(data_path="scale", frame=bc)
            lid.scale = Vector((1.0, 1.0, 0.05))
            lid.keyframe_insert(data_path="scale", frame=bc + 2)
            bc += 44

    # 4. Eyebrow Tilt & 2D Emotion Pop-Up Overlays
    brow_tilt = 0.0
    if any(k in expr for k in ("angry", "fierce", "intense", "sharp")):
        brow_tilt = 0.34
    elif any(k in expr for k in ("shock", "awed", "hopeful", "curious")):
        brow_tilt = -0.24
    elif any(k in expr for k in ("wry", "skeptical", "knowing")):
        brow_tilt = 0.20

    for bi, brow in enumerate(rig_bundle["brows"]):
        sgn = -1.0 if bi == 0 else 1.0
        if "wry" in expr and bi == 1:
            sgn *= -1.2
        brow.rotation_euler = Euler((0, sgn * brow_tilt, 0), "XYZ")
        brow.keyframe_insert(data_path="rotation_euler", frame=f1)

    if any(k in expr for k in ("sweat", "panic", "cautious")):
        sw = rig_bundle["sweat"]
        sw.scale = Vector((0.001, 0.001, 0.001))
        sw.keyframe_insert(data_path="scale", frame=f0)
        sw.scale = Vector((1.0, 1.0, 1.0))
        sw.keyframe_insert(data_path="scale", frame=f1)
    if any(k in expr for k in ("shock", "awed")):
        sh = rig_bundle["shock_star"]
        sh.scale = Vector((0.001, 0.001, 0.001))
        sh.keyframe_insert(data_path="scale", frame=f0)
        sh.scale = Vector((1.15, 1.15, 1.15))
        sh.keyframe_insert(data_path="scale", frame=f1)
    if any(k in expr for k in ("angry", "fierce")):
        av = rig_bundle["anger_vein"]
        av.scale = Vector((1.0, 1.0, 1.0))
        av.keyframe_insert(data_path="scale", frame=f1)

    # 5. Audio-RMS Mouth Lip-Sync Driver
    mouth = rig_bundle["mouth"]
    if action_spec.get("lip_sync", False):
        rms_table = _get_lipsync_rms()
        for lf in range(f0, f3 + 1, 2):
            gf = global_frame_offset + (lf - f0)
            amp = rms_table[gf] if 0 <= gf < len(rms_table) else (0.55 if (lf // 4) % 2 == 0 else 0.1)
            mouth.scale = Vector((0.85 + 0.35 * amp, 1.0, 0.45 + 2.6 * amp))
            mouth.keyframe_insert(data_path="scale", frame=lf)
    else:
        mouth.scale = Vector((1.0, 1.0, 0.55))
        mouth.keyframe_insert(data_path="scale", frame=f0)

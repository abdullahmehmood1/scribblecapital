"""
Automated 2-Axis Camera Rig & Smooth Cinematography System (`camera_rig.py`).

Translates `{size, angle, motion, focal_length_mm}` from `storyboard.json` into genuine
3D Blender camera movement (Dolly Push/Pull, Lateral Track, Orbit Arc, Crane Rise/Tilt,
Zoom-Through Portal, Whip-Pan Snap, Over-the-Shoulder, Top-Down Cutaway, Dutch Tension)
with smooth Bezier ease-in/ease-out and Depth of Field targeting `focus_point`.
"""

import math
import bpy
from mathutils import Euler, Vector


SIZE_DISTANCES = {
    "EXTREME_WIDE": 13.5,
    "WIDE_ESTABLISHING": 9.2,
    "MEDIUM_WIDE": 6.4,
    "MEDIUM": 4.5,
    "MEDIUM_CLOSEUP": 3.1,
    "CLOSEUP": 2.1,
    "MACRO_PROP": 1.35,
}

ANGLE_OFFSETS = {
    # (azimuth_rad, elevation_rad, roll_deg)
    "EYE_LEVEL_THREE_QUARTER": (0.42, 0.10, 0.0),
    "LOW_ANGLE_HERO": (-0.35, -0.14, 0.0),
    "HIGH_ANGLE_DIORAMA": (0.52, 0.48, 0.0),
    "OVER_THE_SHOULDER": (-0.58, 0.14, 0.0),
    "TOP_DOWN_GODSEYE": (0.08, 1.24, 0.0),
    "SIDE_PROFILE_CUTAWAY": (1.12, 0.12, 0.0),
    "DUTCH_TENSION": (-0.44, 0.08, 7.5),
}


def build_shot_camera(
    cam_spec: dict,
    focus_center: tuple[float, float, float] = (0.0, 0.0, 1.25),
    frame_start: int = 1,
    frame_end: int = 72,
    sub_shot_index: int = 0,
    scene_scale: float = 1.0,
) -> bpy.types.Object:
    size_key = cam_spec.get("size", "MEDIUM")
    angle_key = cam_spec.get("angle", "EYE_LEVEL_THREE_QUARTER")
    motion_key = cam_spec.get("motion", "PUSH_IN_DOLLY")
    lens_mm = float(cam_spec.get("focal_length_mm", 40.0))

    base_dist = SIZE_DISTANCES.get(size_key, 5.0) * scene_scale
    az, el, roll_deg = ANGLE_OFFSETS.get(angle_key, (0.35, 0.12, 0.0))
    # Alternate side slightly on sub-shots for dynamic reverse/complementary framing
    if sub_shot_index % 2 == 1:
        az = -az * 0.85 + 0.22

    fc = Vector(focus_center)

    def spherical_pos(dist: float, azim: float, elev: float) -> Vector:
        horiz = dist * math.cos(elev)
        x = fc.x + horiz * math.sin(azim)
        y = fc.y - horiz * math.cos(azim)
        z = max(0.28, fc.z + dist * math.sin(elev))
        return Vector((x, y, z))

    p0 = spherical_pos(base_dist, az, el)
    p1 = spherical_pos(base_dist, az, el)
    t0 = fc.copy()
    t1 = fc.copy()

    if motion_key == "PUSH_IN_DOLLY":
        p0 = spherical_pos(base_dist * 1.18, az, el)
        p1 = spherical_pos(base_dist * 0.82, az + 0.06, el * 0.92)
    elif motion_key == "PULL_BACK_REVEAL":
        p0 = spherical_pos(base_dist * 0.72, az - 0.05, el * 0.85)
        p1 = spherical_pos(base_dist * 1.26, az + 0.08, el * 1.08)
    elif motion_key == "LATERAL_TRACK_RIGHT":
        p0 = spherical_pos(base_dist, az - 0.26, el) + Vector((-0.75 * scene_scale, 0, 0))
        p1 = spherical_pos(base_dist, az + 0.26, el) + Vector((0.75 * scene_scale, 0, 0))
        t0 = fc + Vector((-0.25 * scene_scale, 0, 0))
        t1 = fc + Vector((0.25 * scene_scale, 0, 0))
    elif motion_key == "LATERAL_TRACK_LEFT":
        p0 = spherical_pos(base_dist, az + 0.26, el) + Vector((0.75 * scene_scale, 0, 0))
        p1 = spherical_pos(base_dist, az - 0.26, el) + Vector((-0.75 * scene_scale, 0, 0))
        t0 = fc + Vector((0.25 * scene_scale, 0, 0))
        t1 = fc + Vector((-0.25 * scene_scale, 0, 0))
    elif motion_key == "ORBIT_ARC_CW":
        p0 = spherical_pos(base_dist, az - 0.42, el)
        p1 = spherical_pos(base_dist, az + 0.42, el + 0.06)
    elif motion_key == "CRANE_RISE_TILT":
        p0 = spherical_pos(base_dist * 0.95, az, max(-0.10, el - 0.22))
        p1 = spherical_pos(base_dist * 1.12, az + 0.12, min(1.25, el + 0.28))
        t1 = fc + Vector((0, 0, 0.25 * scene_scale))
    elif motion_key == "ZOOM_THROUGH_PORTAL":
        p0 = spherical_pos(base_dist * 1.38, az, el)
        p1 = spherical_pos(base_dist * 0.56, az, el * 0.8)
    elif motion_key == "WHIP_PAN_SNAP":
        p0 = spherical_pos(base_dist, az - 0.55, el)
        p1 = spherical_pos(base_dist * 0.94, az + 0.12, el)
        t0 = fc + Vector((-1.4 * scene_scale, 0, 0))

    cam_data = bpy.data.cameras.new("PB_ShotCam")
    cam_data.lens = lens_mm
    cam_data.clip_start = 0.05
    cam_data.clip_end = 400.0
    if size_key in ("CLOSEUP", "MACRO_PROP", "MEDIUM_CLOSEUP"):
        cam_data.dof.use_dof = True
        cam_data.dof.aperture_fstop = 2.8 if size_key == "MACRO_PROP" else 4.0

    cam_obj = bpy.data.objects.new("PB_ShotCam", cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    aim = bpy.data.objects.new("PB_CamAim", None)
    bpy.context.scene.collection.objects.link(aim)
    if cam_data.dof.use_dof:
        cam_data.dof.focus_object = aim

    track = cam_obj.constraints.new(type="TRACK_TO")
    track.target = aim
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    # Whip-pan settles quickly in first 30% then glides cleanly
    if motion_key == "WHIP_PAN_SNAP":
        f_mid = frame_start + max(4, int((frame_end - frame_start) * 0.28))
        p_mid = p0.lerp(p1, 0.82)
        t_mid = t0.lerp(t1, 0.88)
        for fr, pos, trg in [(frame_start, p0, t0), (f_mid, p_mid, t_mid), (frame_end, p1, t1)]:
            cam_obj.location = pos
            cam_obj.keyframe_insert(data_path="location", frame=fr)
            aim.location = trg
            aim.keyframe_insert(data_path="location", frame=fr)
    else:
        for fr, pos, trg in [(frame_start, p0, t0), (frame_end, p1, t1)]:
            cam_obj.location = pos
            cam_obj.keyframe_insert(data_path="location", frame=fr)
            aim.location = trg
            aim.keyframe_insert(data_path="location", frame=fr)

    if abs(roll_deg) > 0.1:
        # Subtle Dutch roll via camera parent tilt pivot
        piv = bpy.data.objects.new("PB_DutchPivot", None)
        piv.rotation_euler = Euler((0, math.radians(roll_deg), 0), "XYZ")
        bpy.context.scene.collection.objects.link(piv)
        cam_obj.parent = piv

    for o in (cam_obj, aim):
        if o.animation_data and o.animation_data.action:
            for fcurve in o.animation_data.action.fcurves:
                for kp in fcurve.keyframe_points:
                    kp.interpolation = "BEZIER"
                    kp.handle_left_type = "AUTO_CLAMPED"
                    kp.handle_right_type = "AUTO_CLAMPED"

    return cam_obj

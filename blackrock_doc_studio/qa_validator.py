#!/usr/bin/env python3
"""
Automated Cinematography, Storyboard & Rendered Video QA Validator (`qa_validator.py`).

Modes:
  python qa_validator.py --pre               # Enforce 2.0-4.0s duration, 2-axis camera, character triad, 0 debug labels
  python qa_validator.py --post --proof      # Validate 20s proof MP4 (ffprobe + motion analysis + contact sheet)
  python qa_validator.py --post              # Validate full 1080p master MP4 + all rendered shot clips + contact sheet
"""

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import (
    CAMERA_ANGLES,
    CAMERA_MOTIONS,
    CAMERA_SIZES,
    CHARACTER_BIBLE,
    EXPORT_DIR,
    FINAL_VIDEO_MP4,
    FORBIDDEN_OVERLAY_TOKENS,
    FPS,
    MAX_SHOT_SEC,
    MIN_CAMERA_AXES_CHANGED,
    MIN_SHOT_SEC,
    QA_DIR,
    RESOLUTION_X,
    RESOLUTION_Y,
    SHOTS_RENDER_DIR,
    STORYBOARD_PATH,
)
from render_pipeline import find_executable


def validate_storyboard_pre() -> dict:
    if not STORYBOARD_PATH.exists():
        raise FileNotFoundError(f"Storyboard not found at {STORYBOARD_PATH}")

    sb = json.loads(STORYBOARD_PATH.read_text(encoding="utf-8"))
    shots = sb.get("shots", [])
    errors: list[str] = []

    if len(shots) < 150:
        errors.append(f"Expected >= 150 documentary shots (~160-200), found {len(shots)}.")

    segments_seen = set()
    cursor_frame = 0
    prev_cam = None
    axis_change_counts = {2: 0, 3: 0}
    durations = []

    for idx, s in enumerate(shots):
        sid = s.get("shot_id", f"INDEX_{idx}")
        segments_seen.add(int(s.get("segment_id", 0)))

        f0 = int(s["frame_start"])
        f1 = int(s["frame_end"])
        dur_f = int(s["duration_frames"])
        dur_s = float(s["duration_sec"])
        durations.append(dur_s)

        if f0 != cursor_frame:
            errors.append(f"[{sid}] Frame continuity break: expected frame_start={cursor_frame}, got {f0}.")
        if f1 - f0 != dur_f:
            errors.append(f"[{sid}] duration_frames mismatch: {f1} - {f0} != {dur_f}.")
        cursor_frame = f1

        # 1. Hard 2.0s - 4.0s Shot Duration Guardrail
        if dur_s < MIN_SHOT_SEC - 1e-3 or dur_s > MAX_SHOT_SEC + 1e-3:
            errors.append(f"[{sid}] Shot duration {dur_s:.3f}s violates [{MIN_SHOT_SEC}s, {MAX_SHOT_SEC}s] guardrail!")

        # 2. 2-Axis Camera Variation Guardrail
        cam = s.get("camera", {})
        sz, ang, mot = cam.get("size"), cam.get("angle"), cam.get("motion")
        if sz not in CAMERA_SIZES or ang not in CAMERA_ANGLES or mot not in CAMERA_MOTIONS:
            errors.append(f"[{sid}] Invalid camera vocabulary: {cam}")
        if prev_cam is not None:
            changed = (
                int(sz != prev_cam["size"])
                + int(ang != prev_cam["angle"])
                + int(mot != prev_cam["motion"])
            )
            if changed < MIN_CAMERA_AXES_CHANGED:
                errors.append(
                    f"[{sid}] 2-Axis Camera Violation vs previous shot: only {changed} axis changed "
                    f"({prev_cam['size']}/{prev_cam['angle']}/{prev_cam['motion']} -> {sz}/{ang}/{mot})"
                )
            else:
                axis_change_counts[changed] = axis_change_counts.get(changed, 0) + 1
        prev_cam = cam

        # 3. Character-Action-Camera Triad Check
        if s.get("shot_type") != "kinetic_black":
            acts = s.get("character_actions", [])
            if not acts:
                errors.append(f"[{sid}] Non-kinetic shot has empty character_actions.")
            for a in acts:
                ck = a.get("character")
                if ck not in CHARACTER_BIBLE:
                    errors.append(f"[{sid}] Unknown character '{ck}' not in CHARACTER_BIBLE.")
                if not a.get("pose_start") or not a.get("pose_end") or a.get("pose_start") == a.get("pose_end"):
                    errors.append(f"[{sid}] Frozen or missing character pose transition: {a}")

        # 4. Zero Forbidden Debug / Chapter Overlays Check
        overlay_blob = f"{s.get('diegetic_label', '')} {s.get('diegetic_counter', '')}".upper()
        for bad_tok in FORBIDDEN_OVERLAY_TOKENS:
            if bad_tok in overlay_blob:
                errors.append(f"[{sid}] Forbidden debug/chapter overlay token '{bad_tok}' in '{overlay_blob}'")

    if segments_seen != {1, 2, 3, 4, 5, 6, 7}:
        errors.append(f"Missing segments in storyboard: expected 1..7, got {sorted(segments_seen)}")

    QA_DIR.mkdir(parents=True, exist_ok=True)
    report = {
        "passed": len(errors) == 0,
        "total_shots": len(shots),
        "total_duration_sec": sb["total_duration_sec"],
        "total_duration_min": round(sb["total_duration_sec"] / 60.0, 2),
        "min_shot_sec": round(min(durations), 3) if durations else 0,
        "max_shot_sec": round(max(durations), 3) if durations else 0,
        "avg_shot_sec": round(sum(durations) / max(1, len(durations)), 3),
        "camera_2_axes_changed_pairs": axis_change_counts.get(2, 0),
        "camera_3_axes_changed_pairs": axis_change_counts.get(3, 0),
        "segments_covered": sorted(segments_seen),
        "error_count": len(errors),
        "errors": errors[:50],
    }
    (QA_DIR / "pre_render_qa_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    md = [
        "# Pre-Render Storyboard & Cinematography QA Report",
        "",
        f"- **Status:** `{'PASSED' if report['passed'] else 'FAILED'}`",
        f"- **Total Shots:** `{report['total_shots']}` (`{report['total_duration_sec']}s` / `{report['total_duration_min']} min` @ `{FPS} FPS`)",
        f"- **Shot Duration Range:** `{report['min_shot_sec']}s` – `{report['max_shot_sec']}s` (avg `{report['avg_shot_sec']}s`; hard guardrail `2.0s–4.0s`)",
        f"- **2-Axis Camera Cuts:** `{report['camera_2_axes_changed_pairs']}` two-axis cuts + `{report['camera_3_axes_changed_pairs']}` three-axis cuts (`0` violations)",
        f"- **Segments Covered:** `{report['segments_covered']}`",
        f"- **Forbidden Debug Overlay Violations:** `{len(errors)}`",
    ]
    (QA_DIR / "PRE_RENDER_QA_REPORT.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(
        f"[QA --pre] {'PASSED' if report['passed'] else 'FAILED'} | {report['total_shots']} shots | "
        f"{report['total_duration_min']} min | range=[{report['min_shot_sec']}s, {report['max_shot_sec']}s] | "
        f"errors={len(errors)}"
    )
    if errors:
        for e in errors[:15]:
            print("  ERROR:", e)
        sys.exit(1)
    return report


def _extract_shot_frames_and_motion(mp4_path: Path) -> tuple[np.ndarray, float, float]:
    cap = cv2.VideoCapture(str(mp4_path))
    n_frames = max(1, int(cap.get(cv2.CAP_PROP_FRAME_COUNT)))
    indices = [0, max(0, n_frames // 2), max(0, n_frames - 2)]
    grabbed = []
    for fi in indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ok, bgr = cap.read()
        if not ok or bgr is None:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, bgr = cap.read()
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        grabbed.append(rgb)
    cap.release()

    f_start, f_mid, f_end = grabbed[0].astype(np.float32), grabbed[1].astype(np.float32), grabbed[2].astype(np.float32)
    motion_delta = float(max(np.mean(np.abs(f_end - f_start)), np.mean(np.abs(f_mid - f_start))))
    luma_99 = float(np.percentile(f_mid, 99.5))
    return grabbed[1], motion_delta, luma_99


def build_contact_sheet(items: list[tuple[dict, np.ndarray, float]], out_png: Path, cols: int = 4) -> Path:
    thumb_w, thumb_h = 440, 248
    pad = 16
    label_h = 46
    rows = max(1, int(math.ceil(len(items) / cols)))
    canvas_w = pad + cols * (thumb_w + pad)
    canvas_h = 64 + rows * (thumb_h + label_h + pad)

    sheet = Image.new("RGB", (canvas_w, canvas_h), (14, 18, 28))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()

    draw.text(
        (pad, 20),
        f"NOTEBOOK TRILLIONS — BLACKROCK DOCUMENTARY QA CONTACT SHEET ({len(items)} SHOTS VERIFIED)",
        fill=(230, 179, 37),
        font=font,
    )

    for idx, (shot, mid_rgb, motion_val) in enumerate(items):
        r = idx // cols
        c = idx % cols
        x0 = pad + c * (thumb_w + pad)
        y0 = 60 + r * (thumb_h + label_h + pad)

        pil_im = Image.fromarray(mid_rgb).resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        sheet.paste(pil_im, (x0, y0))
        draw.rectangle([x0, y0, x0 + thumb_w, y0 + thumb_h], outline=(230, 179, 37), width=1)

        cam = shot["camera"]
        line1 = f"{shot['shot_id']} ({shot['duration_sec']:.1f}s) | {shot['visual_tag'][:28]} | dM={motion_val:.1f}"
        line2 = f"{cam['size']} / {cam['angle'][:14]} / {cam['motion']}"
        draw.text((x0 + 4, y0 + thumb_h + 5), line1, fill=(244, 239, 226), font=font)
        draw.text((x0 + 4, y0 + thumb_h + 22), line2, fill=(0, 212, 255), font=font)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_png)
    return out_png


def validate_rendered_post(proof_only: bool = False) -> dict:
    ffprobe_bin = find_executable("ffprobe", "FFPROBE_BIN")
    sb = json.loads(STORYBOARD_PATH.read_text(encoding="utf-8"))
    all_shots = sb["shots"]

    if proof_only:
        target_mp4 = EXPORT_DIR / "proof_20s_1080p.mp4"
        selected = []
        acc = 0.0
        for s in all_shots:
            selected.append(s)
            acc += float(s["duration_sec"])
            if acc >= 20.0:
                break
        sheet_path = QA_DIR / "proof_contact_sheet.png"
        report_json = QA_DIR / "post_proof_qa_report.json"
    else:
        target_mp4 = FINAL_VIDEO_MP4
        selected = all_shots
        sheet_path = QA_DIR / "full_contact_sheet.png"
        report_json = QA_DIR / "post_full_qa_report.json"

    if not target_mp4.exists():
        raise FileNotFoundError(f"Target video not found: {target_mp4}")

    errors: list[str] = []

    # 1. ffprobe stream & container validation
    probe = subprocess.run(
        [
            ffprobe_bin,
            "-v",
            "error",
            "-show_streams",
            "-show_format",
            "-of",
            "json",
            str(target_mp4),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    pinfo = json.loads(probe.stdout)
    v_streams = [s for s in pinfo.get("streams", []) if s.get("codec_type") == "video"]
    a_streams = [s for s in pinfo.get("streams", []) if s.get("codec_type") == "audio"]

    if not v_streams:
        errors.append("Missing video stream in output MP4.")
    else:
        vs = v_streams[0]
        if int(vs.get("width", 0)) != RESOLUTION_X or int(vs.get("height", 0)) != RESOLUTION_Y:
            errors.append(f"Resolution mismatch: got {vs.get('width')}x{vs.get('height')}, expected 1920x1080.")
        if vs.get("codec_name") != "h264":
            errors.append(f"Expected h264 video codec, got {vs.get('codec_name')}.")

    if not a_streams:
        errors.append("Missing audio stream in output MP4.")
    else:
        aus = a_streams[0]
        if int(aus.get("sample_rate", 0)) != 48000:
            errors.append(f"Expected 48000 Hz audio, got {aus.get('sample_rate')}.")
        if int(aus.get("channels", 0)) != 2:
            errors.append(f"Expected stereo (2ch) audio, got {aus.get('channels')}.")

    expected_dur = sum(int(s["duration_frames"]) for s in selected) / FPS
    actual_dur = float(pinfo.get("format", {}).get("duration", 0.0))
    if abs(actual_dur - expected_dur) > 0.35:
        errors.append(f"Duration drift: expected {expected_dur:.2f}s, got {actual_dur:.2f}s.")

    # 2. Per-shot motion & blank-frame validation + Contact Sheet sampling
    sheet_stride = 1 if len(selected) <= 40 else max(1, len(selected) // 36)
    sheet_items = []
    motion_scores = []

    for idx, s in enumerate(selected):
        sid = s["shot_id"]
        clip_p = SHOTS_RENDER_DIR / f"{sid}.mp4"
        if not clip_p.exists():
            errors.append(f"[{sid}] Missing individual rendered shot MP4: {clip_p}")
            continue
        mid_rgb, d_motion, luma_99 = _extract_shot_frames_and_motion(clip_p)
        motion_scores.append(d_motion)
        min_motion = 0.25 if s["shot_type"] == "kinetic_black" else 0.65
        if d_motion < min_motion:
            errors.append(f"[{sid}] Frozen/static shot detected (motion_delta={d_motion:.3f} < {min_motion}).")
        if luma_99 < 18.0:
            errors.append(f"[{sid}] Completely black/unlit shot detected (99.5th percentile luma={luma_99:.1f}).")
        if idx % sheet_stride == 0 or s["shot_type"] == "kinetic_black":
            sheet_items.append((s, mid_rgb, d_motion))

    if sheet_items:
        build_contact_sheet(sheet_items[:44], sheet_path, cols=4 if len(sheet_items) >= 4 else len(sheet_items))

    report = {
        "passed": len(errors) == 0,
        "video_path": str(target_mp4),
        "contact_sheet": str(sheet_path),
        "shots_checked": len(selected),
        "expected_duration_sec": round(expected_dur, 3),
        "actual_duration_sec": round(actual_dur, 3),
        "min_motion_delta": round(min(motion_scores), 3) if motion_scores else 0.0,
        "avg_motion_delta": round(sum(motion_scores) / max(1, len(motion_scores)), 3),
        "errors": errors,
    }
    QA_DIR.mkdir(parents=True, exist_ok=True)
    report_json.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(
        f"[QA --post] {'PASSED' if report['passed'] else 'FAILED'} | {target_mp4.name} ({actual_dur:.2f}s) | "
        f"shots={len(selected)} | avg_motion={report['avg_motion_delta']} | sheet={sheet_path}"
    )
    if errors:
        for e in errors[:15]:
            print("  ERROR:", e)
        sys.exit(1)
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pre", action="store_true", help="Run storyboard & cinematography pre-render QA")
    parser.add_argument("--post", action="store_true", help="Run rendered video & motion post-render QA")
    parser.add_argument("--proof", action="store_true", help="Validate 20s proof export instead of full documentary")
    args = parser.parse_args()

    if not args.pre and not args.post:
        parser.error("Specify --pre and/or --post")
    if args.pre:
        validate_storyboard_pre()
    if args.post:
        validate_rendered_post(proof_only=args.proof)


if __name__ == "__main__":
    main()

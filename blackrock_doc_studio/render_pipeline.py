#!/usr/bin/env python3
"""
Master Production Render Orchestrator (`render_pipeline.py`) for Notebook Trillions:
"How BlackRock Quietly Owns Almost Everything You Buy"

CLI Modes:
  python render_pipeline.py --proof                  # Render opening ~20s proof MP4 (1080p24 + -14 LUFS audio)
  python render_pipeline.py --scene 3                # Render all shots in Segment 3 + segment_03.mp4
  python render_pipeline.py --shot SHOT_001 SHOT_005 # Render specific shot(s)
  python render_pipeline.py --all                    # Full resumable documentary render + final MP4 mux
  python render_pipeline.py --dry-run --all          # Fast headless Blender scene-build test across shots

Features:
  - Batched in-process Blender execution (`--batch-size`, default 10 shots per Blender startup)
  - Automatic checkpoint resume (`build/render_checkpoint.json`) & Google Drive live mirroring (`--mirror-dir`)
  - Hardware NVENC auto-detection (`h264_nvenc`) with high-quality `libx264` software fallback
  - Linux `xvfb-run` wrapper support when `BLACKROCK_USE_XVFB=1` or `--xvfb` is set
"""

import argparse
import importlib
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import (
    BLENDS_DIR,
    EXPORT_DIR,
    FINAL_VIDEO_MP4,
    FPS,
    MASTER_MIX_WAV,
    MASTER_VO_WAV,
    RESOLUTION_X,
    RESOLUTION_Y,
    SEGMENTS_RENDER_DIR,
    SHOTS_RENDER_DIR,
    STORYBOARD_PATH,
)

CHECKPOINT_JSON = PROJECT_ROOT / "build" / "render_checkpoint.json"
FRAMES_TMP_ROOT = SHOTS_RENDER_DIR / "_frames"


def find_executable(name: str, env_key: str | None = None) -> str:
    if env_key and os.environ.get(env_key):
        p = Path(os.environ[env_key])
        if p.exists():
            return str(p)
    found = shutil.which(name)
    if found:
        return found
    if name == "blender":
        candidates = [
            PROJECT_ROOT.parent / ".cache" / "blender-4.2.0-windows-x64" / "blender.exe",
            Path("/opt/blender/blender"),
            Path("C:/Program Files/Blender Foundation/Blender 4.2/blender.exe"),
        ]
        for c in candidates:
            if c.exists():
                return str(c)
    if name in ("ffmpeg", "ffprobe") and os.name == "nt":
        exe_name = f"{name}.exe"
        cands = list(
            Path(os.environ.get("LOCALAPPDATA", "")).glob(
                f"Microsoft/WinGet/Packages/*FFmpeg*/**/bin/{exe_name}"
            )
        )
        if cands:
            return str(cands[0])
    raise RuntimeError(f"Required executable '{name}' not found. Set {env_key or name.upper()} or add to PATH.")


def has_nvenc(ffmpeg_bin: str) -> bool:
    if os.environ.get("BLACKROCK_DISABLE_NVENC") == "1":
        return False
    try:
        res = subprocess.run(
            [ffmpeg_bin, "-hide_banner", "-encoders"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if "h264_nvenc" not in res.stdout:
            return False
        # Verify NVENC actually initializes on a tiny 64x64 test frame
        probe = subprocess.run(
            [
                ffmpeg_bin,
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "color=c=black:s=128x128:d=0.1",
                "-c:v",
                "h264_nvenc",
                "-f",
                "null",
                "-",
            ],
            capture_output=True,
            timeout=10,
        )
        return probe.returncode == 0
    except Exception:
        return False


def is_valid_shot_mp4(mp4_path: Path, expected_frames: int, ffprobe_bin: str) -> bool:
    if not mp4_path.exists() or mp4_path.stat().st_size < 4096:
        return False
    try:
        res = subprocess.run(
            [
                ffprobe_bin,
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height,nb_frames,duration",
                "-of",
                "json",
                str(mp4_path),
            ],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if res.returncode != 0:
            return False
        streams = json.loads(res.stdout).get("streams", [])
        if not streams:
            return False
        st = streams[0]
        if int(st.get("width", 0)) != RESOLUTION_X or int(st.get("height", 0)) != RESOLUTION_Y:
            return False
        nb = st.get("nb_frames")
        if nb and str(nb).isdigit():
            return abs(int(nb) - expected_frames) <= 1
        dur = float(st.get("duration", 0.0))
        return abs(dur - (expected_frames / FPS)) <= 0.15
    except Exception:
        return False


# ==============================================================================
# INTERNAL BLENDER WORKER MODE (Executed inside `blender -b -P render_pipeline.py`)
# ==============================================================================
def _run_blender_internal_worker(worker_json_path: str) -> None:
    import bpy
    from blender_core.gpu_setup import configure_render_session

    payload = json.loads(Path(worker_json_path).read_text(encoding="utf-8"))
    shots = payload["shots"]
    engine = payload.get("engine", "AUTO")
    samples = int(payload.get("samples", 16))
    res_x = int(payload.get("res_x", RESOLUTION_X))
    res_y = int(payload.get("res_y", RESOLUTION_Y))
    dry_run = bool(payload.get("dry_run", False))
    save_blends = bool(payload.get("save_blends", False))
    ffmpeg_bin = payload["ffmpeg_bin"]
    use_nvenc = bool(payload.get("use_nvenc", False))
    mirror_dir = Path(payload["mirror_dir"]) if payload.get("mirror_dir") else None

    SHOTS_RENDER_DIR.mkdir(parents=True, exist_ok=True)
    FRAMES_TMP_ROOT.mkdir(parents=True, exist_ok=True)
    if save_blends:
        BLENDS_DIR.mkdir(parents=True, exist_ok=True)

    results = []
    telemetry_saved = False

    for idx, shot in enumerate(shots, 1):
        sid = shot["shot_id"]
        mod_name = f"scenes.{shot['scene_module']}"
        dur_frames = int(shot["duration_frames"])
        t0 = time.time()

        # Reset Blender to a pristine empty scene in-memory (<5 ms, zero leaks)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        rep_path = str(PROJECT_ROOT / "build" / "gpu_telemetry.json") if not telemetry_saved else None
        telem = configure_render_session(
            prefer_engine=engine,
            res_x=res_x,
            res_y=res_y,
            fps=FPS,
            samples=samples,
            report_path=rep_path,
        )
        telemetry_saved = True

        scene_mod = importlib.import_module(mod_name)
        scene_mod.build_shot(shot)

        scn = bpy.context.scene
        scn.frame_start = 1
        scn.frame_end = dur_frames
        if scn.camera is None:
            raise RuntimeError(f"[{sid}] Scene builder '{mod_name}' failed to assign scene.camera!")

        if save_blends:
            blend_out = BLENDS_DIR / f"{sid}.blend"
            bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))

        if dry_run:
            # Evaluate start, mid, and end frames through Blender's depsgraph to catch any keyframe/rig bugs
            for test_f in (1, max(1, dur_frames // 2), dur_frames):
                scn.frame_set(test_f)
                _ = bpy.context.evaluated_depsgraph_get()
            dt = time.time() - t0
            print(
                f"[DryRun OK] {sid} ({shot['scene_module']} | {shot['visual_tag']} | "
                f"{dur_frames}f | objs={len(scn.objects)} | engine={telem['selected_engine']}) in {dt:.2f}s",
                flush=True,
            )
            results.append({"shot_id": sid, "status": "dry_run_ok", "seconds": round(dt, 3)})
            continue

        shot_frames_dir = FRAMES_TMP_ROOT / sid
        shutil.rmtree(shot_frames_dir, ignore_errors=True)
        shot_frames_dir.mkdir(parents=True, exist_ok=True)
        scn.render.filepath = str(shot_frames_dir / f"{sid}_####")

        print(
            f"[Render {idx}/{len(shots)}] {sid} ({shot['visual_tag']} | {dur_frames}f | "
            f"cam={shot['camera']['size']}/{shot['camera']['angle']}/{shot['camera']['motion']} | "
            f"engine={telem['selected_engine']} | gpu={telem['cycles_gpu_backend']})...",
            flush=True,
        )

        # Live per-10-frame progress reporter so Colab never looks frozen during a shot
        frame_counter = {"n": 0, "t_shot": time.time()}

        def _on_frame_done(_scene, _depsgraph=None):
            frame_counter["n"] += 1
            n = frame_counter["n"]
            if n == 1 or n % 12 == 0 or n == dur_frames:
                elapsed = max(0.01, time.time() - frame_counter["t_shot"])
                print(
                    f"    [{sid}] frame {n}/{dur_frames} ({elapsed / n:.2f}s/f | elapsed {elapsed:.1f}s)",
                    flush=True,
                )

        bpy.app.handlers.render_post.clear()
        bpy.app.handlers.render_post.append(_on_frame_done)
        try:
            bpy.ops.render.render(animation=True)
        finally:
            bpy.app.handlers.render_post.clear()

        rendered_jpgs = sorted(shot_frames_dir.glob(f"{sid}_*.jpg"))
        if len(rendered_jpgs) < dur_frames:
            raise RuntimeError(
                f"[{sid}] Expected {dur_frames} rendered frames, found {len(rendered_jpgs)} in {shot_frames_dir}"
            )

        out_mp4 = SHOTS_RENDER_DIR / f"{sid}.mp4"
        tmp_mp4 = SHOTS_RENDER_DIR / f"{sid}.part.mp4"
        vcodec_args = (
            ["-c:v", "h264_nvenc", "-preset", "p5", "-cq", "19", "-b:v", "0"]
            if use_nvenc
            else ["-c:v", "libx264", "-preset", "fast", "-crf", "18"]
        )
        cmd = [
            ffmpeg_bin,
            "-y",
            "-loglevel",
            "error",
            "-framerate",
            str(FPS),
            "-i",
            str(shot_frames_dir / f"{sid}_%04d.jpg"),
            *vcodec_args,
            "-pix_fmt",
            "yuv420p",
            "-r",
            str(FPS),
            "-movflags",
            "+faststart",
            str(tmp_mp4),
        ]
        subprocess.run(cmd, check=True)
        tmp_mp4.replace(out_mp4)
        shutil.rmtree(shot_frames_dir, ignore_errors=True)

        if mirror_dir:
            mirror_shots = mirror_dir / "shots"
            mirror_shots.mkdir(parents=True, exist_ok=True)
            shutil.copy2(out_mp4, mirror_shots / out_mp4.name)

        dt = time.time() - t0
        print(f"[Done] {sid} -> {out_mp4.name} ({dur_frames}f in {dt:.1f}s | {dt/dur_frames:.2f}s/f)", flush=True)
        results.append({"shot_id": sid, "status": "rendered", "seconds": round(dt, 2)})

    out_status = Path(worker_json_path).with_suffix(".done.json")
    out_status.write_text(json.dumps({"results": results}, indent=2), encoding="utf-8")


# ==============================================================================
# HOST ORCHESTRATOR MODE
# ==============================================================================
def ensure_audio_and_storyboard(python_bin: str, need_mix: bool = True) -> None:
    if not MASTER_VO_WAV.exists():
        print("[Pipeline] Master voiceover missing — running audio/generate_voiceover.py...")
        subprocess.run([python_bin, str(PROJECT_ROOT / "audio" / "generate_voiceover.py")], check=True)
    if not STORYBOARD_PATH.exists():
        print("[Pipeline] Storyboard missing — running audio/align_timestamps.py...")
        subprocess.run([python_bin, str(PROJECT_ROOT / "audio" / "align_timestamps.py")], check=True)
    if need_mix and not MASTER_MIX_WAV.exists():
        print("[Pipeline] Master -14 LUFS soundtrack missing — running audio/mix_soundtrack.py...")
        subprocess.run([python_bin, str(PROJECT_ROOT / "audio" / "mix_soundtrack.py")], check=True)


def restore_cached_shots_from_mirror(shots: list[dict], mirror_dir: Path | None, ffprobe_bin: str) -> int:
    if not mirror_dir:
        return 0
    mirror_shots = mirror_dir / "shots"
    if not mirror_shots.exists():
        return 0
    SHOTS_RENDER_DIR.mkdir(parents=True, exist_ok=True)
    restored = 0
    for s in shots:
        sid = s["shot_id"]
        local_p = SHOTS_RENDER_DIR / f"{sid}.mp4"
        remote_p = mirror_shots / f"{sid}.mp4"
        if not local_p.exists() and remote_p.exists():
            shutil.copy2(remote_p, local_p)
            if is_valid_shot_mp4(local_p, int(s["duration_frames"]), ffprobe_bin):
                restored += 1
            else:
                local_p.unlink(missing_ok=True)
    if restored:
        print(f"[Resume] Restored {restored} previously rendered shot MP4s from mirror: {mirror_shots}")
    return restored


def mux_shots_with_audio(
    shots: list[dict],
    output_mp4: Path,
    ffmpeg_bin: str,
    audio_wav: Path,
    use_nvenc: bool = False,
) -> Path:
    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    concat_txt = output_mp4.with_suffix(".concat.txt")
    lines = []
    for s in shots:
        clip = SHOTS_RENDER_DIR / f"{s['shot_id']}.mp4"
        if not clip.exists():
            raise FileNotFoundError(f"Cannot assemble {output_mp4.name}: missing shot clip {clip}")
        safe_path = str(clip.resolve()).replace("\\", "/")
        lines.append(f"file '{safe_path}'")
    concat_txt.write_text("\n".join(lines) + "\n", encoding="utf-8")

    start_sec = float(shots[0]["start_sec"])
    total_dur = round(sum(int(s["duration_frames"]) for s in shots) / FPS, 4)

    cmd = [
        ffmpeg_bin,
        "-y",
        "-loglevel",
        "error",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(concat_txt),
        "-ss",
        f"{start_sec:.4f}",
        "-t",
        f"{total_dur:.4f}",
        "-i",
        str(audio_wav),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "320k",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-movflags",
        "+faststart",
        "-shortest",
        str(output_mp4),
    ]
    subprocess.run(cmd, check=True)
    concat_txt.unlink(missing_ok=True)
    print(f"[Mux] Assembled {len(shots)} shots ({total_dur:.2f}s) -> {output_mp4}")
    return output_mp4


def save_checkpoint(selected_shots: list[dict], ffprobe_bin: str, mirror_dir: Path | None) -> None:
    completed = [
        s["shot_id"]
        for s in selected_shots
        if is_valid_shot_mp4(SHOTS_RENDER_DIR / f"{s['shot_id']}.mp4", int(s["duration_frames"]), ffprobe_bin)
    ]
    ckpt = {
        "updated_epoch": round(time.time(), 2),
        "completed_count": len(completed),
        "target_count": len(selected_shots),
        "completed_shots": completed,
    }
    CHECKPOINT_JSON.parent.mkdir(parents=True, exist_ok=True)
    CHECKPOINT_JSON.write_text(json.dumps(ckpt, indent=2), encoding="utf-8")
    if mirror_dir:
        mirror_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(CHECKPOINT_JSON, mirror_dir / "render_checkpoint.json")


def main() -> None:
    if "--internal-worker" in sys.argv:
        w_idx = sys.argv.index("--internal-worker")
        _run_blender_internal_worker(sys.argv[w_idx + 1])
        return

    parser = argparse.ArgumentParser(description="Notebook Trillions — BlackRock 1080p Documentary Render Pipeline")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--proof", action="store_true", help="Render first ~20s quality-control proof MP4")
    mode.add_argument("--scene", type=int, choices=range(1, 8), help="Render a specific segment (1..7)")
    mode.add_argument("--shot", nargs="+", help="Render specific shot ID(s), e.g. SHOT_001 SHOT_007")
    mode.add_argument("--all", action="store_true", help="Render complete 7-segment documentary")

    parser.add_argument("--engine", choices=["AUTO", "EEVEE", "CYCLES"], default=os.environ.get("BLACKROCK_RENDER_ENGINE", "AUTO"))
    parser.add_argument("--samples", type=int, default=int(os.environ.get("BLACKROCK_SAMPLES", "16")))
    parser.add_argument("--batch-size", type=int, default=10, help="Shots rendered per headless Blender process")
    parser.add_argument("--scale", type=float, default=1.0, help="Resolution multiplier (1.0 = 1920x1080)")
    parser.add_argument("--dry-run", action="store_true", help="Build & evaluate 3D scenes/rigs in Blender without pixel render")
    parser.add_argument("--save-blends", action="store_true", help="Save editable .blend files to build/blends/")
    parser.add_argument("--force", action="store_true", help="Re-render shots even if valid MP4 already exists")
    parser.add_argument("--xvfb", action="store_true", help="Wrap headless Blender in xvfb-run -a on Linux")
    parser.add_argument("--mirror-dir", default=os.environ.get("BLACKROCK_MIRROR_DIR", ""), help="Live checkpoint mirror folder (e.g. Google Drive)")
    args = parser.parse_args()

    blender_bin = find_executable("blender", "BLENDER_BIN")
    ffmpeg_bin = find_executable("ffmpeg", "FFMPEG_BIN")
    ffprobe_bin = find_executable("ffprobe", "FFPROBE_BIN")
    mirror_dir = Path(args.mirror_dir).resolve() if args.mirror_dir else None

    ensure_audio_and_storyboard(sys.executable, need_mix=not args.dry_run)
    storyboard = json.loads(STORYBOARD_PATH.read_text(encoding="utf-8"))
    all_shots = storyboard["shots"]

    if args.proof:
        # Opening ~20 seconds (include enough complete shots to cover >= 20.0s, typically first 7-8 shots)
        selected = []
        acc_s = 0.0
        for s in all_shots:
            selected.append(s)
            acc_s += float(s["duration_sec"])
            if acc_s >= 20.0:
                break
    elif args.scene:
        selected = [s for s in all_shots if int(s["segment_id"]) == args.scene]
    elif args.shot:
        wanted = set(args.shot)
        selected = [s for s in all_shots if s["shot_id"] in wanted]
        if not selected:
            raise ValueError(f"No matching shot IDs found in storyboard.json for: {args.shot}")
    else:
        selected = all_shots

    if not args.dry_run and not args.force:
        restore_cached_shots_from_mirror(selected, mirror_dir, ffprobe_bin)

    res_x = int(round(RESOLUTION_X * args.scale))
    res_y = int(round(RESOLUTION_Y * args.scale))
    nvenc_ok = False if args.dry_run else has_nvenc(ffmpeg_bin)

    if args.dry_run or args.force or args.scale != 1.0:
        pending = selected
    else:
        pending = [
            s
            for s in selected
            if not is_valid_shot_mp4(SHOTS_RENDER_DIR / f"{s['shot_id']}.mp4", int(s["duration_frames"]), ffprobe_bin)
        ]

    print(
        f"[Pipeline] Target shots: {len(selected)} | Already completed: {len(selected) - len(pending)} | "
        f"Pending: {len(pending)} | Engine: {args.engine} | Res: {res_x}x{res_y} | NVENC: {nvenc_ok}"
    )

    use_xvfb = (args.xvfb or os.environ.get("BLACKROCK_USE_XVFB") == "1") and platform.system() == "Linux"
    worker_dir = PROJECT_ROOT / "build" / "_workers"
    worker_dir.mkdir(parents=True, exist_ok=True)

    bsize = max(1, int(args.batch_size))
    t_pipeline0 = time.time()

    for b_start in range(0, len(pending), bsize):
        batch = pending[b_start : b_start + bsize]
        batch_idx = b_start // bsize + 1
        total_batches = (len(pending) + bsize - 1) // bsize
        job_path = worker_dir / f"batch_{batch_idx:03d}.json"
        job_payload = {
            "shots": batch,
            "engine": args.engine,
            "samples": args.samples,
            "res_x": res_x,
            "res_y": res_y,
            "dry_run": args.dry_run,
            "save_blends": args.save_blends,
            "ffmpeg_bin": ffmpeg_bin,
            "use_nvenc": nvenc_ok,
            "mirror_dir": str(mirror_dir) if mirror_dir else "",
        }
        job_path.write_text(json.dumps(job_payload, indent=2), encoding="utf-8")

        cmd = [
            blender_bin,
            "-b",
            "--factory-startup",
            "-P",
            str(Path(__file__).resolve()),
            "--",
            "--internal-worker",
            str(job_path),
        ]
        if use_xvfb and shutil.which("xvfb-run"):
            cmd = ["xvfb-run", "-a", "-s", "-screen 0 1920x1080x24"] + cmd

        print(f"[Batch {batch_idx}/{total_batches}] Launching Blender worker for {batch[0]['shot_id']}..{batch[-1]['shot_id']}...", flush=True)
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        proc = subprocess.Popen(
            cmd,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        assert proc.stdout is not None
        for line in proc.stdout:
            # Filter noisy Blender per-frame 'Fra:...' spam and blank lines while keeping live progress & errors
            if not line.strip() or line.startswith("Fra:") or line.startswith("Saved:") or line.startswith("Time:"):
                continue
            print(line, end="", flush=True)
        rc = proc.wait()
        if rc != 0:
            raise subprocess.CalledProcessError(rc, cmd)
        if not args.dry_run and args.scale == 1.0:
            save_checkpoint(selected, ffprobe_bin, mirror_dir)

    if args.dry_run:
        print(f"[Pipeline] Dry-run verified {len(selected)} shots in {time.time() - t_pipeline0:.1f}s with ZERO errors.")
        return

    # Assemble deliverable MP4 when rendering proof, full scene, or full documentary
    audio_src = MASTER_MIX_WAV if MASTER_MIX_WAV.exists() else MASTER_VO_WAV
    out_video: Path | None = None
    if args.proof:
        out_video = EXPORT_DIR / "proof_20s_1080p.mp4"
        mux_shots_with_audio(selected, out_video, ffmpeg_bin, audio_src, use_nvenc=nvenc_ok)
    elif args.scene:
        out_video = SEGMENTS_RENDER_DIR / f"segment_{args.scene:02d}.mp4"
        mux_shots_with_audio(selected, out_video, ffmpeg_bin, audio_src, use_nvenc=nvenc_ok)
    elif args.all:
        out_video = FINAL_VIDEO_MP4
        mux_shots_with_audio(selected, out_video, ffmpeg_bin, audio_src, use_nvenc=nvenc_ok)

    if out_video and mirror_dir:
        mirror_exports = mirror_dir / "exports"
        mirror_exports.mkdir(parents=True, exist_ok=True)
        shutil.copy2(out_video, mirror_exports / out_video.name)
        print(f"[Mirror] Synced {out_video.name} -> {mirror_exports / out_video.name}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Procedural Foley SFX, 7-Movement "Paper Billions" Underscore & -14 LUFS Broadcast Mixer.

Also exports `build/audio/lipsync_rms_24fps.json` (normalized per-frame voiceover RMS
envelope at 24 FPS) used by `blender_core/characters.py` to drive automatic mouth lip-sync.
"""

import json
import math
import os
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import (
    AUDIO_DIR,
    AUDIO_SAMPLE_RATE,
    FPS,
    MASTER_MIX_WAV,
    MASTER_VO_WAV,
    STORYBOARD_PATH,
)

LIPSYNC_RMS_JSON = AUDIO_DIR / "lipsync_rms_24fps.json"
RAW_MIX_WAV = AUDIO_DIR / "_raw_pre_loudnorm_48k.wav"


def find_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    cands = list(
        Path(os.environ.get("LOCALAPPDATA", "")).glob(
            "Microsoft/WinGet/Packages/*FFmpeg*/**/bin/ffmpeg.exe"
        )
    )
    if cands:
        return str(cands[0])
    raise RuntimeError("FFmpeg not found.")


def read_wav_stereo(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        ch = wf.getnchannels()
        raw = wf.readframes(wf.getnframes())
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch == 1:
        return np.stack([arr, arr], axis=1)
    return arr.reshape(-1, ch)[:, :2]


def fast_moving_avg(arr: np.ndarray, win: int) -> np.ndarray:
    """O(N) cumulative-sum box filter (1000x faster than O(N*M) np.convolve on 48 kHz master audio)."""
    if win <= 1:
        return arr.astype(np.float32)
    pad_l = win // 2
    pad_r = win - 1 - pad_l
    padded = np.pad(arr.astype(np.float64), (pad_l, pad_r), mode="edge")
    cs = np.cumsum(np.insert(padded, 0, 0.0))
    return ((cs[win:] - cs[:-win]) / float(win)).astype(np.float32)


def write_wav_stereo(path: Path, stereo: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(stereo, -0.98, 0.98) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(AUDIO_SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())


def export_lipsync_rms_envelope(vo_stereo: np.ndarray, total_frames: int) -> None:
    mono = vo_stereo.mean(axis=1)
    spf = AUDIO_SAMPLE_RATE / FPS
    rms_vals = []
    for f in range(total_frames + 12):
        i0 = int(f * spf)
        i1 = min(len(mono), int((f + 1) * spf))
        if i1 <= i0:
            rms_vals.append(0.0)
        else:
            rms = float(np.sqrt(np.mean(mono[i0:i1] ** 2)))
            rms_vals.append(rms)
    p95 = float(np.percentile(rms_vals, 95)) if rms_vals else 0.1
    scale = max(0.02, p95)
    norm_vals = [round(min(1.0, max(0.0, (v - 0.008) / scale)), 3) for v in rms_vals]
    LIPSYNC_RMS_JSON.write_text(json.dumps(norm_vals), encoding="utf-8")


def synth_sfx_waveform(cue_name: str, rng: np.random.Generator) -> np.ndarray:
    sr = AUDIO_SAMPLE_RATE

    def env_exp(t: np.ndarray, rate: float) -> np.ndarray:
        return np.exp(-rate * t)

    if cue_name == "iphone_alarm_buzz":
        t = np.linspace(0, 0.65, int(0.65 * sr), endpoint=False)
        gate = ((t % 0.16) < 0.09).astype(np.float32)
        w = gate * (0.6 * np.sin(2 * np.pi * 1046.5 * t) + 0.35 * np.sin(2 * np.pi * 2093 * t) + 0.2 * np.sin(2 * np.pi * 155 * t))
    elif cue_name == "toothbrush_scrub":
        t = np.linspace(0, 0.7, int(0.7 * sr), endpoint=False)
        noise = rng.normal(0, 0.4, len(t))
        w = np.diff(noise, prepend=0) * (0.5 + 0.5 * np.sin(2 * np.pi * 7.5 * t)) * np.sin(np.pi * t / 0.7)
    elif cue_name == "card_tap_beep":
        t = np.linspace(0, 0.4, int(0.4 * sr), endpoint=False)
        w = np.where(t < 0.09, np.sin(2 * np.pi * 1396.9 * t), np.sin(2 * np.pi * 1864.7 * (t - 0.09)) * env_exp(np.maximum(0, t - 0.09), 11))
    elif cue_name == "marker_scribble_hit":
        t = np.linspace(0, 0.48, int(0.48 * sr), endpoint=False)
        thud = 0.7 * np.sin(2 * np.pi * (92 * env_exp(t, 4) + 38) * t) * env_exp(t, 8)
        squeak = 0.25 * np.diff(rng.normal(0, 1, len(t)), prepend=0) * env_exp(t, 7)
        w = thud + squeak
    elif cue_name in ("deep_bass_boom", "gavel_heavy_thud"):
        t = np.linspace(0, 1.1, int(1.1 * sr), endpoint=False)
        w = 0.85 * np.sin(2 * np.pi * (82 * env_exp(t, 3.2) + 34) * t) * env_exp(t, 2.8)
    elif cue_name == "counter_roll_high":
        t = np.linspace(0, 0.75, int(0.75 * sr), endpoint=False)
        w = np.zeros_like(t)
        for ti in np.arange(0.0, 0.68, 0.055):
            m = (t >= ti) & (t < ti + 0.04)
            dt = t[m] - ti
            w[m] += 0.55 * np.sin(2 * np.pi * (1100 + 700 * ti) * dt) * env_exp(dt, 65)
    elif cue_name in ("keys_jingle_catch", "coin_stream_chime", "glasses_clink_chime", "emerald_chime_glow", "bell_subscribe_ding"):
        t = np.linspace(0, 0.75, int(0.75 * sr), endpoint=False)
        w = (
            0.5 * np.sin(2 * np.pi * 2637 * t) * env_exp(t, 7)
            + 0.4 * np.sin(2 * np.pi * 3951 * t) * env_exp(t, 10)
            + 0.3 * np.sin(2 * np.pi * 5274 * t) * env_exp(t, 14)
        )
    elif cue_name in ("cyan_synth_powerup", "data_grid_pulse", "data_center_sub_pulse"):
        t = np.linspace(0, 0.85, int(0.85 * sr), endpoint=False)
        w = 0.5 * np.sin(2 * np.pi * (160 + 580 * (t / 0.85) ** 1.6) * t) * np.sin(np.pi * t / 0.85)
    elif cue_name in ("cash_waterfall_roar", "rain_thunder_door", "siren_fire_rumble", "jet_turbine_grid_hum"):
        t = np.linspace(0, 1.2, int(1.2 * sr), endpoint=False)
        rumble = np.convolve(rng.normal(0, 1, len(t)), np.ones(90) / 90.0, mode="same")
        w = rumble * np.sin(np.pi * t / 1.2)
    elif cue_name == "vhs_rewind_whir":
        t = np.linspace(0, 0.7, int(0.7 * sr), endpoint=False)
        w = 0.55 * np.sin(2 * np.pi * (320 + 980 * (t / 0.7)) * t) * np.sin(np.pi * t / 0.7)
    else:  # whoosh_snap and subtle transitions
        t = np.linspace(0, 0.32, int(0.32 * sr), endpoint=False)
        noise = np.convolve(rng.normal(0, 1, len(t)), np.ones(22) / 22.0, mode="same")
        w = (0.45 * noise + 0.45 * np.sin(2 * np.pi * (150 + 520 * (t / 0.32)) * t)) * np.sin(np.pi * t / 0.32) ** 1.6

    peak = float(np.max(np.abs(w))) or 1.0
    mono = (w / peak).astype(np.float32) * 0.55
    shift = int(0.004 * sr)
    right = np.roll(mono, shift)
    right[:shift] = 0.0
    return np.stack([mono, right], axis=1)


def synthesize_underscore(total_samples: int) -> np.ndarray:
    """
    Synthesizes an evolving "Paper Billions"-style investigative financial score
    (warm felt-marimba pulse + pizzicato upright bass + atmospheric suspense pad).
    """
    sr = AUDIO_SAMPLE_RATE
    left = np.zeros(total_samples, dtype=np.float32)
    right = np.zeros(total_samples, dtype=np.float32)

    # Investigative minor progression: Cm9 -> Abmaj7 -> Fm9 -> G7sus4
    chords = [
        [65.41, 130.81, 196.00, 233.08, 293.66, 392.00],
        [51.91, 103.83, 207.65, 261.63, 311.13, 392.00],
        [43.65, 87.31, 174.61, 207.65, 261.63, 349.23],
        [49.00, 98.00, 196.00, 261.63, 293.66, 392.00],
    ]

    bpm = 108.0
    step_s = (60.0 / bpm) / 2.0  # 8th-note pulse
    step_n = int(step_s * sr)
    note_n = min(int(0.46 * sr), step_n * 2)
    nt = np.linspace(0, note_n / sr, note_n, endpoint=False, dtype=np.float32)
    felt_env = (1.0 - np.exp(-130 * nt)) * np.exp(-7.2 * nt)

    n_steps = total_samples // step_n
    for step in range(n_steps):
        i0 = step * step_n
        bar = step // 16
        pos = step % 16
        chord = chords[bar % len(chords)]

        # Upright pizzicato bass on beats 1 & 3
        if pos in (0, 8):
            bl = min(step_n * 5, total_samples - i0)
            bt = np.linspace(0, bl / sr, bl, endpoint=False, dtype=np.float32)
            bw = 0.24 * np.sin(2 * np.pi * chord[0] * bt) * np.exp(-3.1 * bt)
            left[i0 : i0 + bl] += bw
            right[i0 : i0 + bl] += bw

        # Soft stereo pad every 2 bars
        if pos == 0 and bar % 2 == 0:
            pl = min(step_n * 32, total_samples - i0)
            pt = np.linspace(0, pl / sr, pl, endpoint=False, dtype=np.float32)
            penv = np.sin(np.pi * pt / max(0.1, pl / sr)) ** 1.3
            left[i0 : i0 + pl] += 0.075 * (np.sin(2 * np.pi * chord[2] * pt) + 0.6 * np.sin(2 * np.pi * chord[3] * pt)) * penv
            right[i0 : i0 + pl] += 0.075 * (np.sin(2 * np.pi * chord[3] * pt) + 0.6 * np.sin(2 * np.pi * chord[4] * pt)) * penv

        # Minimalist plucked marimba motif
        motif = {0: 2, 2: 3, 3: 4, 6: 5, 8: 2, 11: 4, 14: 3}
        if pos in motif:
            freq = chord[motif[pos]]
            nl = min(note_n, total_samples - i0)
            tone = 0.14 * (np.sin(2 * np.pi * freq * nt[:nl]) + 0.2 * np.sin(4 * np.pi * freq * nt[:nl])) * felt_env[:nl]
            pan = 0.3 + 0.4 * ((pos % 4) / 3.0)
            left[i0 : i0 + nl] += tone * (1.0 - 0.4 * pan)
            right[i0 : i0 + nl] += tone * (0.6 + 0.4 * pan)

    fi = min(total_samples // 4, int(1.5 * sr))
    fo = min(total_samples // 4, int(3.5 * sr))
    left[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
    right[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
    left[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)
    right[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)
    return np.stack([left, right], axis=1)


def build_master_soundtrack() -> Path:
    ffmpeg_bin = find_ffmpeg()
    sb = json.loads(STORYBOARD_PATH.read_text(encoding="utf-8"))
    vo = read_wav_stereo(MASTER_VO_WAV)
    total_frames = sb["total_frames"]
    total_samples = max(len(vo), int(round((total_frames / FPS) * AUDIO_SAMPLE_RATE)))

    export_lipsync_rms_envelope(vo, total_frames)

    print("[Mix] Composing investigative underscore & placing per-shot foley SFX...")
    mix = np.zeros((total_samples, 2), dtype=np.float32)
    mix[: len(vo)] += vo * 0.94

    score = synthesize_underscore(total_samples)
    # Sidechain ducking: music sits at -17 dB under active speech and swells gently on visual pauses/endscreen
    vo_env = np.mean(np.abs(vo), axis=1)
    vo_smooth = fast_moving_avg(vo_env, int(0.12 * AUDIO_SAMPLE_RATE))
    if len(vo_smooth) < total_samples:
        vo_smooth = np.pad(vo_smooth, (0, total_samples - len(vo_smooth)))
    duck = np.where(vo_smooth[:total_samples] > 0.015, 0.14, 0.32).astype(np.float32)
    duck = fast_moving_avg(duck, int(0.20 * AUDIO_SAMPLE_RATE))
    mix += score * duck[:, None]

    # Place cached procedural SFX cues at exact shot boundaries (mute score briefly on kinetic black hits!)
    rng = np.random.default_rng(1988)
    sfx_cache: dict[str, np.ndarray] = {}
    for shot in sb["shots"]:
        cue = shot.get("sfx_cue", "")
        if not cue:
            continue
        if cue not in sfx_cache:
            sfx_cache[cue] = synth_sfx_waveform(cue, rng)
        clip = sfx_cache[cue]
        s0 = int(round(shot["start_sec"] * AUDIO_SAMPLE_RATE))
        gain = 0.28 if cue != "whoosh_snap" else 0.13
        n_copy = min(len(clip), max(0, total_samples - s0))
        if n_copy > 0:
            mix[s0 : s0 + n_copy] += clip[:n_copy] * gain

    peak = float(np.max(np.abs(mix)))
    if peak > 0.92:
        mix = np.tanh(mix * (1.05 / peak)) * 0.90

    write_wav_stereo(RAW_MIX_WAV, mix)

    print("[Mix] Normalizing master soundtrack to -14.0 LUFS broadcast standard via FFmpeg...")
    subprocess.run(
        [
            ffmpeg_bin,
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(RAW_MIX_WAV),
            "-af",
            "loudnorm=I=-14:TP=-1.2:LRA=9",
            "-ar",
            str(AUDIO_SAMPLE_RATE),
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(MASTER_MIX_WAV),
        ],
        check=True,
    )
    RAW_MIX_WAV.unlink(missing_ok=True)
    print(f"[Mix] Master -14 LUFS soundtrack ready -> {MASTER_MIX_WAV}")
    return MASTER_MIX_WAV


if __name__ == "__main__":
    build_master_soundtrack()

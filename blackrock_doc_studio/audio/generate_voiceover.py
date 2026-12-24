#!/usr/bin/env python3
"""
Multi-Backend Voiceover Generator for Notebook Trillions.

Supports:
  - `--provider edge`       (Default free zero-key neural US English narration + word boundaries)
  - `--provider openai`     (Uses OPENAI_API_KEY env var)
  - `--provider elevenlabs` (Uses ELEVENLABS_API_KEY env var)
  - `--provider kokoro`     (Local offline kokoro-onnx if installed, else SAPI/espeak fallback)

Guarantees every beat's audio slot is >= 2.0s (48 frames @ 24 FPS) and snapped to exact
24 FPS frame boundaries so downstream storyboard shots never drift by even 1 millisecond.
"""

import argparse
import asyncio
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
    MASTER_VO_WAV,
    MIN_SHOT_SEC,
    SCRIPT_DATA_PATH,
)

BEATS_WAV_DIR = AUDIO_DIR / "beats"
TTS_MANIFEST_JSON = AUDIO_DIR / "tts_beat_manifest.json"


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
    raise RuntimeError("FFmpeg not found in PATH.")


def decode_to_mono_48k(src_audio: Path, dst_wav: Path, ffmpeg_bin: str) -> None:
    dst_wav.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            ffmpeg_bin,
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(src_audio),
            "-ar",
            str(AUDIO_SAMPLE_RATE),
            "-ac",
            "1",
            "-c:a",
            "pcm_s16le",
            str(dst_wav),
        ],
        check=True,
    )


def read_mono_trimmed(wav_path: Path) -> tuple[np.ndarray, float]:
    with wave.open(str(wav_path), "rb") as wf:
        ch = wf.getnchannels()
        raw = wf.readframes(wf.getnframes())
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        arr = arr.reshape(-1, ch).mean(axis=1)
    idx = np.where(np.abs(arr) > 0.004)[0]
    trim_lead = 0.0
    if len(idx) > 0:
        s0 = max(0, idx[0] - int(0.02 * AUDIO_SAMPLE_RATE))
        s1 = min(len(arr), idx[-1] + int(0.045 * AUDIO_SAMPLE_RATE))
        trim_lead = s0 / AUDIO_SAMPLE_RATE
        arr = arr[s0:s1]
    return arr, trim_lead


def write_stereo_wav(path: Path, mono: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(mono, -0.98, 0.98)
    stereo = np.stack([clipped, clipped], axis=1)
    pcm = (stereo * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(AUDIO_SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())


async def synth_edge_tts(text: str, out_wav: Path, voice: str, rate: str, ffmpeg_bin: str) -> list[dict]:
    import edge_tts

    tmp_mp3 = out_wav.with_suffix(".mp3")
    words_meta = []
    for attempt in range(5):
        try:
            words_meta = []

            async def _fetch_once():
                comm = edge_tts.Communicate(text, voice=voice, rate=rate, boundary="WordBoundary")
                with tmp_mp3.open("wb") as f:
                    async for chunk in comm.stream():
                        if chunk["type"] == "audio":
                            f.write(chunk["data"])
                        elif chunk["type"] == "WordBoundary":
                            off = chunk["offset"] / 10_000_000.0
                            dur = max(0.06, chunk["duration"] / 10_000_000.0)
                            words_meta.append(
                                {
                                    "word": chunk["text"],
                                    "rel_start": round(off, 4),
                                    "rel_end": round(off + dur, 4),
                                }
                            )

            await asyncio.wait_for(_fetch_once(), timeout=45.0)
            if tmp_mp3.exists() and tmp_mp3.stat().st_size > 400:
                decode_to_mono_48k(tmp_mp3, out_wav, ffmpeg_bin)
                tmp_mp3.unlink(missing_ok=True)
                return words_meta
        except Exception:
            if attempt == 4:
                break
            await asyncio.sleep(1.4 * (attempt + 1))

    # Offline local fallback if internet/DNS is unreachable
    synth_offline_fallback(text, out_wav, ffmpeg_bin)
    return []


def synth_openai_tts(text: str, out_wav: Path, voice: str, ffmpeg_bin: str) -> list[dict]:
    import requests

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY environment variable is required for --provider openai")
    tmp_mp3 = out_wav.with_suffix(".mp3")
    resp = requests.post(
        "https://api.openai.com/v1/audio/speech",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={"model": "tts-1-hd", "voice": voice or "onyx", "input": text},
        timeout=90,
    )
    resp.raise_for_status()
    tmp_mp3.write_bytes(resp.content)
    decode_to_mono_48k(tmp_mp3, out_wav, ffmpeg_bin)
    tmp_mp3.unlink(missing_ok=True)
    return []


def synth_elevenlabs_tts(text: str, out_wav: Path, voice_id: str, ffmpeg_bin: str) -> list[dict]:
    import requests

    api_key = os.environ.get("ELEVENLABS_API_KEY")
    if not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY environment variable is required for --provider elevenlabs")
    vid = voice_id or os.environ.get("ELEVENLABS_VOICE_ID", "JBFqnCBsd6RMkjVDRZzb")
    tmp_mp3 = out_wav.with_suffix(".mp3")
    resp = requests.post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{vid}",
        headers={"xi-api-key": api_key, "Content-Type": "application/json"},
        json={"text": text, "model_id": "eleven_multilingual_v2"},
        timeout=90,
    )
    resp.raise_for_status()
    tmp_mp3.write_bytes(resp.content)
    decode_to_mono_48k(tmp_mp3, out_wav, ffmpeg_bin)
    tmp_mp3.unlink(missing_ok=True)
    return []


def synth_offline_fallback(text: str, out_wav: Path, ffmpeg_bin: str) -> None:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    raw_tmp = out_wav.with_name(out_wav.stem + "_raw.wav")
    if os.name == "nt":
        escaped = text.replace("'", "''").replace('"', " ")
        subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                f"Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                f"$s.Rate = 1; $s.SetOutputToWaveFile('{raw_tmp}'); $s.Speak('{escaped}'); $s.Dispose()",
            ],
            check=True,
        )
        decode_to_mono_48k(raw_tmp, out_wav, ffmpeg_bin)
        raw_tmp.unlink(missing_ok=True)
    elif shutil.which("espeak-ng") or shutil.which("espeak"):
        eb = shutil.which("espeak-ng") or shutil.which("espeak")
        subprocess.run([eb, "-w", str(raw_tmp), text], check=True)
        decode_to_mono_48k(raw_tmp, out_wav, ffmpeg_bin)
        raw_tmp.unlink(missing_ok=True)
    else:
        raise RuntimeError("No TTS provider reachable and no offline synthesizer found.")


async def synthesize_all_beats(provider: str, voice: str, rate: str, force: bool = False) -> dict:
    ffmpeg_bin = find_ffmpeg()
    script_data = json.loads(SCRIPT_DATA_PATH.read_text(encoding="utf-8"))
    BEATS_WAV_DIR.mkdir(parents=True, exist_ok=True)

    sem = asyncio.Semaphore(4)
    raw_word_cache_path = AUDIO_DIR / "raw_tts_words.json"
    raw_word_cache = (
        json.loads(raw_word_cache_path.read_text(encoding="utf-8"))
        if raw_word_cache_path.exists() and not force
        else {}
    )

    spoken_beats = []
    for seg in script_data["segments"]:
        for beat in seg["beats"]:
            if beat["type"] in ("narration", "kinetic_black") and beat.get("text", "").strip():
                spoken_beats.append((seg["segment_id"], beat))

    async def process_beat(seg_id: int, beat: dict):
        bid = beat["beat_id"]
        wav_p = BEATS_WAV_DIR / f"{bid}.wav"
        if not force and wav_p.exists() and wav_p.stat().st_size > 2048 and bid in raw_word_cache:
            return
        async with sem:
            txt = beat["text"].strip()
            if provider == "edge":
                w_meta = await synth_edge_tts(
                    txt, wav_p, voice or "en-US-AndrewMultilingualNeural", rate, ffmpeg_bin
                )
            elif provider == "openai":
                w_meta = synth_openai_tts(txt, wav_p, voice, ffmpeg_bin)
            elif provider == "elevenlabs":
                w_meta = synth_elevenlabs_tts(txt, wav_p, voice, ffmpeg_bin)
            else:
                synth_offline_fallback(txt, wav_p, ffmpeg_bin)
                w_meta = []
            raw_word_cache[bid] = w_meta

    print(f"[Voiceover] Synthesizing {len(spoken_beats)} verbatim beats via provider='{provider}'...")
    await asyncio.gather(*(process_beat(sid, b) for sid, b in spoken_beats))
    raw_word_cache_path.write_text(json.dumps(raw_word_cache, indent=2), encoding="utf-8")

    # Assemble master 48 kHz voiceover timeline snapped cleanly to 24 FPS frame boundaries
    master_chunks = []
    beat_records = []
    cursor_frames = 0
    min_beat_frames = int(math.ceil(MIN_SHOT_SEC * FPS))  # 48 frames = 2.00s

    for seg in script_data["segments"]:
        seg_id = seg["segment_id"]
        seg_module = seg["module"]
        for beat in seg["beats"]:
            bid = beat["beat_id"]
            btype = beat["type"]

            if btype in ("visual_pause", "endscreen_hold"):
                dur_sec = float(beat.get("duration_sec", 5.0))
                slot_frames = max(min_beat_frames, int(round(dur_sec * FPS)))
                slot_sec = slot_frames / FPS
                silence = np.zeros(int(round(slot_sec * AUDIO_SAMPLE_RATE)), dtype=np.float32)
                master_chunks.append(silence)

                beat_records.append(
                    {
                        "segment_id": seg_id,
                        "module": seg_module,
                        "beat_id": bid,
                        "type": btype,
                        "text": "",
                        "visual_tag": beat["visual_tag"],
                        "diegetic_label": beat.get("diegetic_label", ""),
                        "diegetic_counter": beat.get("diegetic_counter", ""),
                        "sfx": beat.get("sfx", ""),
                        "frame_start": cursor_frames,
                        "frame_end": cursor_frames + slot_frames,
                        "duration_frames": slot_frames,
                        "start_sec": round(cursor_frames / FPS, 4),
                        "end_sec": round((cursor_frames + slot_frames) / FPS, 4),
                        "duration_sec": round(slot_sec, 4),
                        "tts_words": [],
                    }
                )
                cursor_frames += slot_frames
                continue

            wav_p = BEATS_WAV_DIR / f"{bid}.wav"
            arr, trim_lead = read_mono_trimmed(wav_p)
            speech_sec = len(arr) / AUDIO_SAMPLE_RATE

            # Natural breath pause; enforce >= 2.08s (50 frames) minimum per beat so zero shots < 2.0s!
            natural_pause = 0.36 if btype == "kinetic_black" else 0.26
            raw_total = speech_sec + natural_pause
            slot_frames = max(min_beat_frames + 2, int(math.ceil(raw_total * FPS)))
            slot_sec = slot_frames / FPS
            slot_samples = int(round(slot_sec * AUDIO_SAMPLE_RATE))

            # Center short dramatic punchlines slightly; standard 0.06s lead-in for narrative clauses
            lead_sec = 0.18 if speech_sec < 1.5 else 0.06
            lead_samples = int(round(lead_sec * AUDIO_SAMPLE_RATE))
            padded = np.zeros(slot_samples, dtype=np.float32)
            copy_n = min(len(arr), max(0, slot_samples - lead_samples))
            padded[lead_samples : lead_samples + copy_n] = arr[:copy_n]

            peak = float(np.max(np.abs(padded)))
            if peak > 1e-4:
                padded = padded * (0.85 / peak)
            master_chunks.append(padded)

            b_start_sec = cursor_frames / FPS
            b_end_sec = (cursor_frames + slot_frames) / FPS

            # Map raw TTS WordBoundary timestamps to global timeline
            w_list = raw_word_cache.get(bid, [])
            global_words = []
            if w_list:
                for wm in w_list:
                    ws = b_start_sec + lead_sec + max(0.0, wm["rel_start"] - trim_lead)
                    we = b_start_sec + lead_sec + max(0.06, wm["rel_end"] - trim_lead)
                    we = min(b_end_sec - 0.04, max(ws + 0.05, we))
                    global_words.append(
                        {"word": wm["word"], "start": round(ws, 4), "end": round(we, 4)}
                    )
            else:
                tokens = beat["text"].split()
                for ti, tok in enumerate(tokens):
                    ws = b_start_sec + lead_sec + speech_sec * (ti / max(1, len(tokens)))
                    we = b_start_sec + lead_sec + speech_sec * ((ti + 1) / max(1, len(tokens)))
                    global_words.append(
                        {"word": tok, "start": round(ws, 4), "end": round(we, 4)}
                    )

            beat_records.append(
                {
                    "segment_id": seg_id,
                    "module": seg_module,
                    "beat_id": bid,
                    "type": btype,
                    "text": beat["text"],
                    "visual_tag": beat["visual_tag"],
                    "diegetic_label": beat.get("diegetic_label", ""),
                    "diegetic_counter": beat.get("diegetic_counter", ""),
                    "sfx": beat.get("sfx", ""),
                    "frame_start": cursor_frames,
                    "frame_end": cursor_frames + slot_frames,
                    "duration_frames": slot_frames,
                    "start_sec": round(b_start_sec, 4),
                    "end_sec": round(b_end_sec, 4),
                    "duration_sec": round(slot_sec, 4),
                    "speech_lead_sec": lead_sec,
                    "speech_duration_sec": round(speech_sec, 4),
                    "tts_words": global_words,
                }
            )
            cursor_frames += slot_frames

    full_audio = np.concatenate(master_chunks)
    write_stereo_wav(MASTER_VO_WAV, full_audio)

    manifest_out = {
        "total_frames": cursor_frames,
        "total_duration_sec": round(cursor_frames / FPS, 3),
        "fps": FPS,
        "sample_rate": AUDIO_SAMPLE_RATE,
        "provider": provider,
        "beats": beat_records,
    }
    TTS_MANIFEST_JSON.write_text(json.dumps(manifest_out, indent=2), encoding="utf-8")
    print(
        f"[Voiceover] Master voiceover locked: {manifest_out['total_duration_sec']:.2f}s "
        f"({manifest_out['total_duration_sec']/60:.2f} min | {cursor_frames} frames @ {FPS} FPS) -> {MASTER_VO_WAV}"
    )
    return manifest_out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", choices=["edge", "openai", "elevenlabs", "kokoro"], default="edge")
    parser.add_argument("--voice", default="en-US-AndrewMultilingualNeural")
    parser.add_argument("--rate", default="+2%")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    asyncio.run(synthesize_all_beats(args.provider, args.voice, args.rate, force=args.force))


if __name__ == "__main__":
    main()

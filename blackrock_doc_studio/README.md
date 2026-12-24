# Notebook Trillions — Animated Documentary Studio
### *"How BlackRock Quietly Owns Almost Everything You Buy"*

End-to-end, frame-locked **1080p (`1920×1080`, `24 FPS`)** 2.5D/3D cel-shaded animated financial documentary production pipeline built in **Python + Headless Blender 4.2 LTS (`bpy`) + `faster-whisper` + FFmpeg (`-14 LUFS`)**, paired with a zero-error, resumable **Google Colab NVIDIA GPU rendering notebook** (`render_blackrock_colab.ipynb`).

---

## 1. Production Architecture & Hard Guardrails

```text
blackrock_doc_studio/
├── README.md                          # Setup, local dry-run, proof gate & Colab GPU guide
├── requirements.txt                   # TTS, faster-whisper, Pillow, OpenCV, NumPy, FFmpeg bindings
├── config.py                          # 1920x1080 @ 24 FPS, editorial palette, 13-character immutable bible
├── script_data.json                   # 100% verbatim 7-segment script + kinetic black beats + SFX cues
├── storyboard.json                    # Frame-locked shots (strictly 2.0s–4.0s, >=2 camera axes changed/cut)
├── audio/
│   ├── generate_voiceover.py          # Multi-backend TTS (Edge-TTS default, OpenAI, ElevenLabs, offline fallback)
│   ├── align_timestamps.py            # faster-whisper word timestamps + 2.0–4.0s shot & 2-axis camera solver
│   └── mix_soundtrack.py              # 24 FPS lip-sync RMS envelope + procedural foley + -14 LUFS score mix
├── blender_core/
│   ├── shaders.py                     # Dual EEVEE/Cycles 3-tone Cel BSDF, paper bump, #111318 ink outlines, particles
│   ├── characters.py                  # 17-bone rigged pill-body + stick-limb characters + 2D facial acting & lip-sync
│   ├── props_and_sets.py              # Reusable 3D sets (corkboard, spiral valet garage, Aladdin cyan city)
│   ├── camera_rig.py                  # 2-axis 3D spherical camera trajectories, Bezier easing, whip-pan & DOF
│   ├── kinetic_text.py                # Word-locked white-on-black (#0A0A0D) marker punchlines & diegetic 3D tickers
│   └── gpu_setup.py                   # Headless Linux NVIDIA EGL (EEVEE) & OPTIX/CUDA (Cycles) auto-configurator
├── scenes/
│   ├── scene_01_hook.py               # 0:00–0:55  Morning routine, detective corkboard, $15.5T GDP pillars
│   ├── scene_02_valet.py              # 0:55–2:20  Spiral Valet Garage, 10M keys, 5,805 companies, proxy votes
│   ├── scene_03_1986_aladdin.py       # 2:20–4:05  1986 First Boston -$100M crash, 1988 founding, Aladdin glasses
│   ├── scene_04_2009_ishares_cta.py   # 4:05–5:25  2009 Barclays/iShares $13.5B deal, $2B/day doors, 5s pause & CTA
│   ├── scene_05_big_three.py          # 5:25–6:55  Big Three monoliths, 25% S&P votes, Common Ownership boxing ring
│   ├── scene_06_physical_world.py     # 6:55–8:20  2024–2026 GIP airports/grids, HPS credit, $40B Aligned AI centers
│   └── scene_07_gravity_ending.py     # 8:20–End   Empty Bond-villain chair, $15.5T gravity well, mirror & end-screen
├── render_pipeline.py                 # Resumable batched CLI orchestrator (--proof, --scene N, --shot ID, --all)
├── qa_validator.py                    # Pre-render storyboard guardrail audit + post-render ffprobe/motion/contact sheet
└── render_blackrock_colab.ipynb       # Ready-to-run Google Colab NVIDIA GPU rendering notebook
```

### Enforced Cinematography & Visual Rules
- **Shot Pacing:** 100% of shots in `storyboard.json` are strictly **`2.0s–4.0s` (`48–96 frames @ 24 FPS`)**—zero static slides, zero frozen holds (even the 5s breathing pause and 12s animated end-screen are split into continuous 2.5s–3.0s multi-angle animated shots).
- **2-Axis Camera Variation:** Every consecutive cut changes **at least 2 of 3 axes** (`{shot_size, camera_angle, camera_motion}`).
- **Immutable Rigged Character Bible:** All 13 recurring characters (`Analyst`, `Consumer`, `Larry_Fink_1986`, `Larry_Fink_2026`, `Valet_Captain`, `Aladdin_Engineer`, `CEO_Coke`, `CEO_Pepsi`, `CEO_Apple`, `CEO_Microsoft`, `Teacher_Investor`, `Firefighter_Investor`, `Retail_Saver`) use locked outfits, proportions, 17-bone armatures, blinking 2D facial planes, and audio-RMS lip-sync.
- **Zero Debug Overlays:** `qa_validator.py --pre` rejects any chapter/debug headers (`ACT 1`, `Scene 04`, `SHOT_`, etc.). Only diegetic 3D tickers and kinetic white-on-black (`#0A0A0D`) punchline beats appear on screen.

---

## 2. Google Colab NVIDIA GPU Rendering (Recommended Fastest Full Render)

1. Open **[Google Colab](https://colab.research.google.com/)** and upload `render_blackrock_colab.ipynb` (or open it directly from GitHub: `https://github.com/abdullahmehmood1/scribblecapital`).
2. Select **`Runtime -> Change runtime type -> Hardware accelerator: T4 GPU`** (or **`L4` / `A100 GPU`** for maximum speed).
3. Click **`Runtime -> Run all`**.
4. What the notebook does automatically:
   - Mounts Google Drive at `/content/drive/MyDrive/Notebook_Trillions_BlackRock_Render` as a live checkpoint & export mirror while executing on Colab's fast native `/content` SSD (avoiding Google Drive FUSE `noexec` errors).
   - Clones the repository, installs Ubuntu 22.04/24.04-compatible OpenGL/EGL libraries and **Blender 4.2.0 LTS**, and runs a real 1080p GPU test-frame probe (`NVIDIA EGL EEVEE` → `Xvfb EEVEE` → `Cycles OPTIX/CUDA`) plus `h264_nvenc` hardware encoding detection.
   - Verifies/builds the frame-locked `-14 LUFS` master soundtrack and runs `qa_validator.py --pre`.
   - Renders and displays the **20-second 1080p Quality-Control Proof** (`proof_20s_1080p.mp4` + inline contact sheet).
   - Renders all ~185 shots with automatic checkpoint resume (if Colab disconnects, re-running skips every shot already mirrored to Google Drive!) and exports the finished 1080p MP4 directly to your Google Drive `exports/` folder.

---

## 3. Local CLI Usage

### Prerequisites
- **Python 3.10–3.12**, **Blender 4.2 LTS** (`BLENDER_BIN` env var or `blender` in `PATH`), and **FFmpeg / FFprobe** in `PATH`.

```bash
cd blackrock_doc_studio
pip install -r requirements.txt

# 1. Synthesize verbatim voiceover, extract word timestamps & mix -14 LUFS soundtrack
python audio/generate_voiceover.py --provider edge
python audio/align_timestamps.py
python audio/mix_soundtrack.py

# 2. Validate storyboard guardrails (2.0-4.0s bounds, 2-axis camera cuts, 0 debug tokens)
python qa_validator.py --pre

# 3. Fast headless Blender dry-run across all 7 scene modules (builds & evaluates rigs/cameras)
python render_pipeline.py --all --dry-run

# 4. Render 20-second 1080p24 Proof Gate + QA Contact Sheet
python render_pipeline.py --proof
python qa_validator.py --post --proof

# 5. Render a single segment (e.g. Segment 3: 1986 & Aladdin) or full documentary
python render_pipeline.py --scene 3
python render_pipeline.py --all
python qa_validator.py --post
```

### Optional Commercial TTS Providers
By default, `generate_voiceover.py` uses free zero-key neural narration (`--provider edge`). To switch to ElevenLabs or OpenAI TTS:
```bash
export OPENAI_API_KEY="sk-..."
python audio/generate_voiceover.py --provider openai --voice onyx --force

# OR
export ELEVENLABS_API_KEY="..."
python audio/generate_voiceover.py --provider elevenlabs --force
```

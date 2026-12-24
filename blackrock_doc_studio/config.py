"""
Master Production Configuration for Notebook Trillions:
"How BlackRock Quietly Owns Almost Everything You Buy"
"""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
AUDIO_DIR = PROJECT_ROOT / "build" / "audio"
SHOTS_RENDER_DIR = PROJECT_ROOT / "build" / "shots"
SEGMENTS_RENDER_DIR = PROJECT_ROOT / "build" / "segments"
BLENDS_DIR = PROJECT_ROOT / "build" / "blends"
QA_DIR = PROJECT_ROOT / "build" / "qa"
EXPORT_DIR = PROJECT_ROOT / "exports"

SCRIPT_DATA_PATH = PROJECT_ROOT / "script_data.json"
STORYBOARD_PATH = PROJECT_ROOT / "storyboard.json"
MASTER_VO_WAV = AUDIO_DIR / "master_voiceover_48k.wav"
WORD_TIMESTAMPS_JSON = AUDIO_DIR / "word_timestamps.json"
MASTER_MIX_WAV = AUDIO_DIR / "master_soundtrack_14lufs.wav"
FINAL_VIDEO_MP4 = EXPORT_DIR / "How_BlackRock_Quietly_Owns_Almost_Everything_You_Buy_1080p.mp4"

# Video & Timing Standards
RESOLUTION_X = 1920
RESOLUTION_Y = 1080
FPS = 24
AUDIO_SAMPLE_RATE = 48000
TARGET_LOUDNESS_LUFS = -14.0

# Strict Cinematography Guardrails
MIN_SHOT_SEC = 2.0
MAX_SHOT_SEC = 4.0
MIN_CAMERA_AXES_CHANGED = 2

# "Paper Billions" Editorial Cel-Shaded Color Palette (Hex)
PALETTE = {
    "void_black": "#0A0A0D",
    "ink_black": "#111318",
    "parchment_cream": "#F4EFE2",
    "warm_paper": "#E8DFC8",
    "slate_navy": "#1C2536",
    "deep_wallstreet": "#121824",
    "obsidian_monolith": "#161922",
    "financial_green": "#1C7C54",
    "emerald_ishares": "#10B981",
    "warm_gold": "#E6B325",
    "brass_highlight": "#F5C451",
    "alert_crimson": "#D9383A",
    "aladdin_cyan": "#00D4FF",
    "aladdin_indigo": "#3B28CC",
    "sage_hoodie": "#5E8C71",
    "lavender_hoodie": "#7C6AE6",
    "coke_red": "#D62828",
    "pepsi_blue": "#1D4ED8",
}

# Immutable Character Bible Registry (Locked Proportions, Outfits & Hex Colors)
CHARACTER_BIBLE = {
    "Analyst": {
        "role": "Notebook Trillions Narrator / Host",
        "body_height": 1.74,
        "torso_radius": (0.23, 0.16, 0.42),
        "suit_color": "#1B2A4A",
        "shirt_color": "#F4F1EA",
        "tie_color": "#C93033",
        "hair_style": "side_part_neat",
        "hair_color": "#1D1E22",
        "skin_color": "#EABFA0",
        "glasses": "wire_round",
        "signature_prop": "wooden_clipboard",
    },
    "Consumer": {
        "role": "Alex — Everyday Viewer Avatar",
        "body_height": 1.71,
        "torso_radius": (0.24, 0.17, 0.41),
        "suit_color": "#5E8C71",  # Sage hoodie
        "shirt_color": "#E9ECEF",
        "tie_color": None,
        "trouser_color": "#1E242B",
        "hair_style": "casual_tousled",
        "hair_color": "#3A281E",
        "skin_color": "#E4B495",
        "glasses": None,
        "signature_prop": "smartphone",
    },
    "Larry_Fink_1986": {
        "role": "33-Year-Old First Boston Mortgage Desk Star",
        "body_height": 1.76,
        "torso_radius": (0.23, 0.16, 0.43),
        "suit_color": "#DCE4F0",  # Crisp 80s pinstripe shirt sleeves
        "shirt_color": "#FFFFFF",
        "tie_color": "#D9383A",  # Loosened red tie
        "trouser_color": "#1D2636",
        "hair_style": "slicked_80s_full",
        "hair_color": "#1C1A17",
        "skin_color": "#ECC2A6",
        "glasses": None,
        "signature_prop": "desk_phone_receiver",
    },
    "Larry_Fink_2026": {
        "role": "BlackRock Chairman & CEO (Modern Era)",
        "body_height": 1.75,
        "torso_radius": (0.24, 0.17, 0.42),
        "suit_color": "#262A33",  # Tailored charcoal suit
        "shirt_color": "#F8F9FA",
        "tie_color": "#94A3B8",  # Silver silk tie
        "trouser_color": "#1F232B",
        "hair_style": "silver_balding_crown",
        "hair_color": "#B8C0CC",
        "skin_color": "#E8BFA4",
        "glasses": "rimless_modern",
        "signature_prop": "ishares_ledger",
    },
    "Valet_Captain": {
        "role": "BlackRock Asset-Management Personified",
        "body_height": 1.78,
        "torso_radius": (0.25, 0.17, 0.44),
        "suit_color": "#14161D",  # Crisp black valet vest
        "shirt_color": "#F8F9FA",
        "tie_color": "#E6B325",  # Gold valet trim & bow/tie
        "trouser_color": "#111318",
        "glove_color": "#FFFFFF",
        "hair_style": "peaked_valet_cap",
        "hair_color": "#14161D",
        "skin_color": "#DFAF8E",
        "glasses": None,
        "signature_prop": "giant_brass_keyring",
    },
    "Aladdin_Engineer": {
        "role": "BlackRock Aladdin Risk Modeler (1 of 5,500)",
        "body_height": 1.69,
        "torso_radius": (0.23, 0.16, 0.40),
        "suit_color": "#7C6AE6",  # Lavender/purple hoodie
        "shirt_color": "#1E1B4B",
        "tie_color": None,
        "trouser_color": "#18181B",
        "hair_style": "spiky_messy",
        "hair_color": "#181A20",
        "skin_color": "#DFB89E",
        "glasses": "tech_square",
        "eye_bags": True,
        "signature_prop": "coffee_mug_cyan",
    },
    "CEO_Coke": {
        "role": "Red-Tie Soda Executive",
        "body_height": 1.77,
        "torso_radius": (0.25, 0.17, 0.43),
        "suit_color": "#1E293B",
        "shirt_color": "#FFFFFF",
        "tie_color": "#D62828",
        "hair_style": "executive_wave",
        "hair_color": "#4A3728",
        "skin_color": "#E8B89A",
        "glasses": None,
        "signature_prop": "red_soda_can",
    },
    "CEO_Pepsi": {
        "role": "Blue-Tie Soda Executive",
        "body_height": 1.77,
        "torso_radius": (0.25, 0.17, 0.43),
        "suit_color": "#1F2430",
        "shirt_color": "#FFFFFF",
        "tie_color": "#1D4ED8",
        "hair_style": "side_part_neat",
        "hair_color": "#2B2D35",
        "skin_color": "#D8A484",
        "glasses": None,
        "signature_prop": "blue_soda_can",
    },
    "CEO_Apple": {
        "role": "Black-Turtleneck Tech Executive",
        "body_height": 1.76,
        "torso_radius": (0.22, 0.15, 0.43),
        "suit_color": "#141519",
        "shirt_color": "#141519",
        "tie_color": None,
        "hair_style": "silver_crop",
        "hair_color": "#CBD5E1",
        "skin_color": "#ECC4A8",
        "glasses": "wire_round",
        "signature_prop": "sleek_phone_slab",
    },
    "CEO_Microsoft": {
        "role": "Blue-Blazer Tech Executive",
        "body_height": 1.75,
        "torso_radius": (0.23, 0.16, 0.42),
        "suit_color": "#1E40AF",
        "shirt_color": "#E2E8F0",
        "tie_color": None,
        "hair_style": "silver_balding_crown",
        "hair_color": "#64748B",
        "skin_color": "#C6906E",
        "glasses": "tech_square",
        "signature_prop": "cloud_tablet",
    },
    "Teacher_Investor": {
        "role": "Public School Teacher Pension Saver",
        "body_height": 1.66,
        "torso_radius": (0.23, 0.16, 0.39),
        "suit_color": "#B45309",  # Warm cardigan
        "shirt_color": "#FEF3C7",
        "tie_color": None,
        "hair_style": "bun_neat",
        "hair_color": "#5C4033",
        "skin_color": "#E2B293",
        "glasses": "wire_round",
        "signature_prop": "pension_envelope",
    },
    "Firefighter_Investor": {
        "role": "Municipal Firefighter Retirement Saver",
        "body_height": 1.80,
        "torso_radius": (0.27, 0.19, 0.45),
        "suit_color": "#CA8A04",  # Turnout coat ochre-gold
        "shirt_color": "#1E293B",
        "tie_color": "#FACC15",  # Reflective stripe
        "hair_style": "yellow_helmet",
        "hair_color": "#EAB308",
        "skin_color": "#D49B78",
        "glasses": None,
        "signature_prop": "pension_envelope",
    },
    "Retail_Saver": {
        "role": "Everyday 401(k) & Brokerage Saver",
        "body_height": 1.70,
        "torso_radius": (0.23, 0.16, 0.40),
        "suit_color": "#2A6F97",
        "shirt_color": "#F1F5F9",
        "tie_color": None,
        "hair_style": "casual_tousled",
        "hair_color": "#222021",
        "skin_color": "#B87E5C",
        "glasses": None,
        "signature_prop": "401k_statement",
    },
}

# 2-Axis Camera Variation Vocabulary
CAMERA_SIZES = [
    "EXTREME_WIDE",
    "WIDE_ESTABLISHING",
    "MEDIUM_WIDE",
    "MEDIUM",
    "MEDIUM_CLOSEUP",
    "CLOSEUP",
    "MACRO_PROP",
]

CAMERA_ANGLES = [
    "EYE_LEVEL_THREE_QUARTER",
    "LOW_ANGLE_HERO",
    "HIGH_ANGLE_DIORAMA",
    "OVER_THE_SHOULDER",
    "TOP_DOWN_GODSEYE",
    "SIDE_PROFILE_CUTAWAY",
    "DUTCH_TENSION",
]

CAMERA_MOTIONS = [
    "PUSH_IN_DOLLY",
    "PULL_BACK_REVEAL",
    "LATERAL_TRACK_RIGHT",
    "LATERAL_TRACK_LEFT",
    "ORBIT_ARC_CW",
    "CRANE_RISE_TILT",
    "ZOOM_THROUGH_PORTAL",
    "WHIP_PAN_SNAP",
]

FORBIDDEN_OVERLAY_TOKENS = [
    "ACT 1", "ACT 2", "ACT 3", "ACT 4", "ACT 5", "ACT 6", "ACT 7",
    "ACT I", "ACT II", "ACT III", "CHAPTER ", "SCENE 0", "SCENE_0",
    "SEGMENT 1", "SEGMENT 2", "SHOT_0", "DEBUG",
]

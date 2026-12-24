#!/usr/bin/env python3
"""
Audio-First Word-Level Timestamp Aligner & Storyboard Compiler (`storyboard.json`).

1. Runs `faster-whisper` (`word_timestamps=True`) on the synthesized beat WAVs when
   available/enabled (or uses exact neural TTS `WordBoundary` telemetry) to obtain
   millisecond-accurate word timestamps across the full verbatim documentary.
2. Subdivides every narrative, kinetic, pause, and end-screen beat into individual shots
   strictly bounded to `[2.0s, 4.0s]` (`48 <= frames <= 96` @ 24 FPS).
3. Assigns every shot an explicit Character-Action-Camera Triad and mathematically
   solves the 2-Axis Camera Variation constraint (`>= 2` of `{size, angle, motion}`
   changed between EVERY pair of consecutive shots across all 7 segments).
"""

import argparse
import json
import math
import sys
import wave
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import (
    AUDIO_DIR,
    CAMERA_ANGLES,
    CAMERA_MOTIONS,
    CAMERA_SIZES,
    FPS,
    MAX_SHOT_SEC,
    MIN_SHOT_SEC,
    STORYBOARD_PATH,
    WORD_TIMESTAMPS_JSON,
)

TTS_MANIFEST_JSON = AUDIO_DIR / "tts_beat_manifest.json"
BEATS_WAV_DIR = AUDIO_DIR / "beats"

MIN_FRAMES = int(round(MIN_SHOT_SEC * FPS))  # 48 frames (2.00s)
MAX_FRAMES = int(round(MAX_SHOT_SEC * FPS))  # 96 frames (4.00s)


# Literal Character-Action Choreography Catalog mapped by visual_tag
VISUAL_TAG_CHOREOGRAPHY = {
    "morning_bedroom_dawn": [
        {"character": "Consumer", "pose_start": "sleeping_bed", "pose_end": "stir_reach_nightstand", "prop_interaction": "bedside_clock_0659", "expression": "groggy_blink"},
    ],
    "iphone_alarm_macro": [
        {"character": "Consumer", "pose_start": "hand_enter_frame", "pose_end": "tap_snooze_iphone", "prop_interaction": "vibrating_iphone_apple_badge", "expression": "squint_wake"},
    ],
    "bathroom_toothbrush_mirror": [
        {"character": "Consumer", "pose_start": "squeeze_crest_paste", "pose_end": "brush_teeth_mirror", "prop_interaction": "toothbrush_and_pg_tube", "expression": "focused_blink"},
    ],
    "cafe_tap_and_amazon_porch": [
        {"character": "Consumer", "pose_start": "tap_visa_terminal", "pose_end": "stride_over_amazon_parcel", "prop_interaction": "visa_card_coffee_amazon_box", "expression": "casual_smile"},
    ],
    "five_brand_pillars_split": [
        {"character": "Consumer", "pose_start": "hold_paycheck_center", "pose_end": "look_across_five_pillars", "prop_interaction": "five_competing_brand_plinths", "expression": "curious_brow"},
    ],
    "corkboard_red_yarn_converge": [
        {"character": "Analyst", "pose_start": "pin_shareholder_filing", "pose_end": "pull_red_yarn_upward", "prop_interaction": "detective_corkboard_13f_cards", "expression": "sharp_focus"},
    ],
    "obsidian_blackrock_monolith_card": [
        {"character": "Analyst", "pose_start": "step_aside_reveal", "pose_end": "tap_blackrock_header", "prop_interaction": "obsidian_blackrock_monolith", "expression": "serious_nod"},
    ],
    "diegetic_15_5t_facade_ticker": [
        {"character": "Analyst", "pose_start": "walk_plaza_look_up", "pose_end": "gesture_to_15_5t_ticker", "prop_interaction": "building_led_15_5_trillion", "expression": "awed_look"},
    ],
    "world_gdp_pillars_comparison": [
        {"character": "Analyst", "pose_start": "walk_past_japan_germany", "pose_end": "point_at_blackrock_vs_usa_china", "prop_interaction": "3d_country_gdp_columns", "expression": "explaining"},
    ],
    "viral_phone_shadow_villain_feed": [
        {"character": "Consumer", "pose_start": "scroll_tiktok_feed", "pose_end": "react_shock_conspiracy_meme", "prop_interaction": "glowing_smartphone_villain_card", "expression": "shock_eyes"},
    ],
    "analyst_flips_screen_reveal_gears": [
        {"character": "Analyst", "pose_start": "grip_viral_screen_frame", "pose_end": "flip_screen_180_reveal_gears", "prop_interaction": "rotating_monolith_gearwork", "expression": "knowing_half_smile"},
    ],
    "analyst_shatters_myth_glass": [
        {"character": "Analyst", "pose_start": "raise_brass_pointer", "pose_end": "tap_shatter_myth_pane", "prop_interaction": "fracturing_myth_glass_panel", "expression": "confident"},
    ],
    "crossed_out_billionaire_shopping_cart": [
        {"character": "Analyst", "pose_start": "push_away_gold_cart", "pose_end": "stamp_red_x_private_cash", "prop_interaction": "giant_shopping_cart_apple_coke", "expression": "skeptical_brow"},
    ],
    "everyday_savers_ramp_march": [
        {"character": "Teacher_Investor", "pose_start": "walk_up_ramp_carry_pension", "pose_end": "deposit_retirement_envelope", "prop_interaction": "glowing_pension_401k_envelopes", "expression": "hopeful"},
        {"character": "Firefighter_Investor", "pose_start": "march_beside_teacher", "pose_end": "hand_over_fund_folder", "prop_interaction": "firefighter_pension_dossier", "expression": "calm"},
        {"character": "Retail_Saver", "pose_start": "walk_holding_401k", "pose_end": "feed_intake_hopper", "prop_interaction": "401k_brokerage_card", "expression": "casual_smile"},
    ],
    "colossal_spiral_valet_garage_reveal": [
        {"character": "Valet_Captain", "pose_start": "stand_podium_salute", "pose_end": "open_golden_valet_barrier", "prop_interaction": "spiral_aum_parking_garage", "expression": "crisp_professional"},
    ],
    "valet_ten_million_keys_handoff": [
        {"character": "Valet_Captain", "pose_start": "catch_tossed_car_keys", "pose_end": "return_key_to_driver_on_demand", "prop_interaction": "ten_million_glowing_key_wall", "expression": "attentive"},
        {"character": "Consumer", "pose_start": "request_car_key_back", "pose_end": "receive_key_nod", "prop_interaction": "ferrari_toyota_key_fobs", "expression": "satisfied"},
    ],
    "valet_control_booth_vip_lanes": [
        {"character": "Valet_Captain", "pose_start": "lean_over_garage_console", "pose_end": "throw_vip_lane_switches", "prop_interaction": "miniature_moving_cars_grid", "expression": "calculating"},
    ],
    "sec_13f_q3_2026_tile_matrix": [
        {"character": "Analyst", "pose_start": "unfold_q3_2026_13f_filing", "pose_end": "sweep_arm_across_5805_tiles", "prop_interaction": "floating_5805_company_matrix", "expression": "explaining"},
    ],
    "dividend_pipes_to_everyday_homes": [
        {"character": "Retail_Saver", "pose_start": "watch_dividend_pipe", "pose_end": "catch_profit_coins_at_home", "prop_interaction": "golden_dividend_return_conduit", "expression": "happy"},
    ],
    "glowing_proxy_ballot_close_reveal": [
        {"character": "Valet_Captain", "pose_start": "lift_glowing_proxy_ballot", "pose_end": "clip_ballot_to_brass_keyring", "prop_interaction": "illuminated_proxy_vote_card", "expression": "intense_focus"},
    ],
    "empty_shareholder_hall_floating_ballots": [
        {"character": "Consumer", "pose_start": "lounge_on_couch_scroll_phone", "pose_end": "ignore_floating_proxy_ballot", "prop_interaction": "ballot_drifting_out_window", "expression": "unbothered"},
    ],
    "valet_front_row_manhattan_boardroom": [
        {"character": "Valet_Captain", "pose_start": "take_front_row_board_seat", "pose_end": "rest_giant_brass_gavel_on_table", "prop_interaction": "merged_ballot_gavel_boardroom", "expression": "commanding_calm"},
    ],
    "analyst_rewinds_tape_to_1986": [
        {"character": "Analyst", "pose_start": "spin_1986_calendar_reel", "pose_end": "step_into_80s_trading_portal", "prop_interaction": "rewinding_1986_ticker_tape", "expression": "storyteller"},
    ],
    "first_boston_1986_crt_trading_desk": [
        {"character": "Larry_Fink_1986", "pose_start": "cradle_two_phones_confident", "pose_end": "point_at_climbing_bond_crt", "prop_interaction": "chunky_1986_crt_bond_terminals", "expression": "cocky_grin"},
    ],
    "rate_needle_plunge_hedge_dam_break": [
        {"character": "Larry_Fink_1986", "pose_start": "stare_at_plunging_rate_dial", "pose_end": "brace_as_hedge_dam_cracks", "prop_interaction": "refinancing_houses_shattering_dam", "expression": "panic_sweat"},
    ],
    "crimson_minus_100m_ticker_crash": [
        {"character": "Larry_Fink_1986", "pose_start": "slam_phone_receiver_down", "pose_end": "hands_on_head_under_red_board", "prop_interaction": "crimson_100m_loss_display", "expression": "shock_despair"},
    ],
    "fink_alone_at_dark_desk": [
        {"character": "Larry_Fink_1986", "pose_start": "sit_slumped_under_single_lamp", "pose_end": "look_up_into_camera", "prop_interaction": "empty_first_boston_desk_night", "expression": "somber"},
    ],
    "fink_rainy_wallstreet_exit_box": [
        {"character": "Larry_Fink_1986", "pose_start": "push_revolving_door_with_box", "pose_end": "walk_into_wall_street_rain", "prop_interaction": "cardboard_banker_box_rain", "expression": "determined_frown"},
    ],
    "eight_partners_1988_small_table": [
        {"character": "Larry_Fink_1986", "pose_start": "lean_over_1988_table", "pose_end": "draw_risk_shield_with_partners", "prop_interaction": "1988_blackrock_founding_blueprint", "expression": "intense_focus"},
    ],
    "aladdin_cyan_core_ignition": [
        {"character": "Aladdin_Engineer", "pose_start": "type_boot_sequence", "pose_end": "ignite_aladdin_hologram_core", "prop_interaction": "cyan_aladdin_terminal_monolith", "expression": "focused_blink"},
    ],
    "aladdin_5500_engineers_5000_risk_orbs": [
        {"character": "Aladdin_Engineer", "pose_start": "sip_coffee_scan_5000_orbs", "pose_end": "route_risk_vectors_across_grid", "prop_interaction": "orbiting_5000_risk_factor_spheres", "expression": "tired_alert"},
    ],
    "open_vault_cyan_cables_rented_out": [
        {"character": "Larry_Fink_2026", "pose_start": "swing_open_aladdin_vault", "pose_end": "extend_cyan_data_conduits_out", "prop_interaction": "aladdin_licensing_cables", "expression": "strategic_calm"},
    ],
    "rival_towers_plugging_into_aladdin": [
        {"character": "Larry_Fink_2026", "pose_start": "oversee_global_client_grid", "pose_end": "lower_cyan_glasses_onto_banks", "prop_interaction": "giant_cyan_aladdin_eyeglasses", "expression": "composed"},
    ],
    "storm_clouds_over_wall_street_2008": [
        {"character": "Analyst", "pose_start": "open_umbrella_on_trading_balcony", "pose_end": "point_into_2008_lightning_canyon", "prop_interaction": "stormy_wall_street_barometer", "expression": "serious_nod"},
    ],
    "burning_2009_banks_barclays_for_sale": [
        {"character": "Larry_Fink_2026", "pose_start": "walk_calmly_past_tilting_banks", "pose_end": "inspect_barclays_auction_pedestal", "prop_interaction": "barclays_bgi_for_sale_chest", "expression": "sharp_focus"},
    ],
    "fink_acquires_barclays_chest_13_5b": [
        {"character": "Larry_Fink_2026", "pose_start": "place_13_5b_check_on_podium", "pose_end": "unlock_bgi_treasure_chest", "prop_interaction": "barclays_13_5b_vault_chest", "expression": "confident"},
    ],
    "emerald_ishares_gem_unboxed": [
        {"character": "Larry_Fink_2026", "pose_start": "lift_glowing_ishares_core", "pose_end": "mount_ishares_beacon_on_tower", "prop_interaction": "emerald_ishares_prism", "expression": "knowing_half_smile"},
    ],
    "smug_stock_pickers_laugh_at_etf": [
        {"character": "Analyst", "pose_start": "hold_003_percent_etf_tag", "pose_end": "contrast_against_2_percent_brokers", "prop_interaction": "fee_scale_2pct_vs_003pct", "expression": "wry_eyebrow"},
    ],
    "investors_abandon_brokers_for_index_river": [
        {"character": "Consumer", "pose_start": "walk_past_slick_broker_booth", "pose_end": "pour_savings_into_index_channel", "prop_interaction": "flowing_green_etf_cash_river", "expression": "decisive"},
    ],
    "colossal_blackrock_ishares_bucket": [
        {"character": "Larry_Fink_2026", "pose_start": "brace_beside_colossal_bucket", "pose_end": "watch_trillions_cascade_in", "prop_interaction": "giant_ishares_steel_bucket", "expression": "composed"},
    ],
    "q3_2026_205b_two_billion_per_day_doors": [
        {"character": "Valet_Captain", "pose_start": "hold_open_golden_intake_doors", "pose_end": "click_counter_205b_q3_2026", "prop_interaction": "conveyor_2b_per_day_cash_pallets", "expression": "crisp_professional"},
    ],
    "five_second_golden_doors_skyline_pause": [
        {"character": "Analyst", "pose_start": "stand_at_rainy_glass_overlook", "pose_end": "watch_2b_day_ticker_pulse", "prop_interaction": "panoramic_ticker_overlook", "expression": "reflective"},
    ],
    "notebook_trillions_midroll_cta_overlook": [
        {"character": "Analyst", "pose_start": "turn_to_camera_tap_subscribe", "pose_end": "point_to_comment_question_card", "prop_interaction": "3d_subscribe_bell_comment_card", "expression": "warm_host"},
    ],
    "camera_tilts_into_shadowed_plaza": [
        {"character": "Analyst", "pose_start": "walk_into_monolith_courtyard", "pose_end": "look_up_at_three_shadows", "prop_interaction": "flashlight_across_plaza", "expression": "curious_brow"},
    ],
    "big_three_monoliths_rise": [
        {"character": "Analyst", "pose_start": "stand_before_rising_towers", "pose_end": "gesture_across_three_pillars", "prop_interaction": "blackrock_vanguard_statestreet_obelisks", "expression": "explaining"},
    ],
    "sp500_pie_5_to_25_percent_votes": [
        {"character": "Valet_Captain", "pose_start": "turn_sp500_dial_from_5_to_20", "pose_end": "illuminate_25_percent_vote_wedge", "prop_interaction": "3d_sp500_board_vote_turntable", "expression": "commanding_calm"},
    ],
    "analyst_steps_into_boxing_arena": [
        {"character": "Analyst", "pose_start": "duck_through_boxing_ropes", "pose_end": "ring_ringside_competition_bell", "prop_interaction": "corporate_boxing_ring_bell", "expression": "sharp_focus"},
    ],
    "rival_duos_montage_arena": [
        {"character": "CEO_Coke", "pose_start": "raise_red_gloves_left_corner", "pose_end": "face_off_center_ring", "prop_interaction": "coke_pepsi_apple_msft_banners", "expression": "fierce"},
        {"character": "CEO_Pepsi", "pose_start": "raise_blue_gloves_right_corner", "pose_end": "face_off_center_ring", "prop_interaction": "rival_corner_stools", "expression": "fierce"},
    ],
    "overhead_common_ownership_strings": [
        {"character": "Valet_Captain", "pose_start": "hold_twin_control_bars_above", "pose_end": "tension_strings_to_both_corners", "prop_interaction": "common_ownership_marionette_rig", "expression": "calculating"},
    ],
    "coke_slashes_price_war_coins_spill": [
        {"character": "CEO_Coke", "pose_start": "slash_price_tag_to_99_cents", "pose_end": "flinch_as_margin_coins_drain", "prop_interaction": "slashed_price_tag_spilling_coins", "expression": "panic_sweat"},
        {"character": "CEO_Pepsi", "pose_start": "counter_slash_price_sign", "pose_end": "watch_both_profit_bars_drop", "prop_interaction": "draining_profit_meters", "expression": "angry"},
    ],
    "camera_whips_up_to_shared_owner_bridge": [
        {"character": "Analyst", "pose_start": "catch_falling_margin_coin", "pose_end": "point_up_at_shared_portfolio_scale", "prop_interaction": "dual_logo_portfolio_balance", "expression": "skeptical_brow"},
    ],
    "rival_ceos_toast_rising_margins": [
        {"character": "CEO_Coke", "pose_start": "lower_boxing_gloves", "pose_end": "clink_champagne_glass_with_rival", "prop_interaction": "rising_margin_price_balloons", "expression": "smug_grin"},
        {"character": "CEO_Pepsi", "pose_start": "lower_boxing_gloves", "pose_end": "clink_glass_watch_margins_climb", "prop_interaction": "crystal_toast_glasses", "expression": "smug_grin"},
    ],
    "shredded_smoking_gun_email_myth": [
        {"character": "Analyst", "pose_start": "hold_fake_conspiracy_email", "pose_end": "feed_email_into_brass_shredder", "prop_interaction": "illegal_email_shredder", "expression": "serious_nod"},
    ],
    "ceos_glance_at_front_row_board_stamp": [
        {"character": "CEO_Apple", "pose_start": "stand_at_board_podium", "pose_end": "glance_nervously_at_front_row", "prop_interaction": "spring_proxy_ballot_box", "expression": "cautious"},
        {"character": "Valet_Captain", "pose_start": "sit_front_row_cross_legs", "pose_end": "tap_board_approval_stamp", "prop_interaction": "brass_board_seat_stamp", "expression": "commanding_calm"},
    ],
    "timeline_2024_2026_steel_horizon": [
        {"character": "Analyst", "pose_start": "walk_along_2024_2026_girder", "pose_end": "look_out_over_industrial_horizon", "prop_interaction": "steel_i_beam_2024_2026_markers", "expression": "focused_blink"},
    ],
    "paper_stocks_dissolve_into_steel_bones": [
        {"character": "Larry_Fink_2026", "pose_start": "let_paper_certificate_blow_away", "pose_end": "grip_heavy_steel_infrastructure_valve", "prop_interaction": "fluttering_stock_sheets_to_rebar", "expression": "decisive"},
    ],
    "oct_2024_gip_airports_pipelines_grids": [
        {"character": "Larry_Fink_2026", "pose_start": "place_gip_12_5b_keystone", "pose_end": "illuminate_airport_pipeline_grid", "prop_interaction": "miniature_airport_jet_power_pylons", "expression": "confident"},
    ],
    "july_2025_hps_157b_private_credit_vault": [
        {"character": "CEO_Microsoft", "pose_start": "walk_past_closed_traditional_bank", "pose_end": "sign_private_credit_line_at_hps_vault", "prop_interaction": "hps_157b_private_credit_monolith", "expression": "attentive"},
    ],
    "july_2026_aligned_40b_ai_data_centers": [
        {"character": "Aladdin_Engineer", "pose_start": "walk_aisle_of_ai_server_racks", "pose_end": "connect_40b_aligned_compute_bus", "prop_interaction": "colossal_cyan_ai_data_center_halls", "expression": "awed_look"},
    ],
    "aerial_pullback_above_connected_city": [
        {"character": "Analyst", "pose_start": "stand_atop_glass_observation_spire", "pose_end": "gesture_over_wired_metropolis", "prop_interaction": "citywide_power_data_credit_grid", "expression": "explaining"},
    ],
    "house_xray_underworld_cables_diorama": [
        {"character": "Consumer", "pose_start": "switch_on_lamp_stream_tv_ask_ai", "pose_end": "unaware_above_glowing_substructure", "prop_interaction": "cutaway_house_underground_conduits", "expression": "casual_smile"},
    ],
    "dark_spotlight_leather_chair_back": [
        {"character": "Analyst", "pose_start": "approach_high_back_leather_chair", "pose_end": "spin_chair_180_reveal_toothpaste", "prop_interaction": "empty_villain_chair_with_toothpaste", "expression": "wry_eyebrow"},
    ],
    "orbital_15_5t_paycheck_gravity_well": [
        {"character": "Teacher_Investor", "pose_start": "release_golden_paycheck_envelope", "pose_end": "watch_stream_spiral_into_well", "prop_interaction": "orbital_15_5t_gravity_well_4_rings", "expression": "awed_look"},
        {"character": "Consumer", "pose_start": "stand_beside_saver_crowd", "pose_end": "gaze_at_orbiting_financial_rings", "prop_interaction": "401k_envelope_galaxy", "expression": "reflective"},
    ],
    "capitol_and_wallstreet_facing_well": [
        {"character": "Analyst", "pose_start": "stand_between_capitol_and_wallst", "pose_end": "hold_open_question_ledger", "prop_interaction": "capitol_dome_and_nyse_silhouettes", "expression": "serious_nod"},
    ],
    "giant_mirror_savers_vs_tangled_skyline": [
        {"character": "Analyst", "pose_start": "step_before_ornate_two_way_mirror", "pose_end": "look_from_savers_reflection_to_web", "prop_interaction": "giant_mirror_savers_and_skyscrapers", "expression": "reflective"},
    ],
    "endscreen_handoff_visa_mastercard_card": [
        {"character": "Analyst", "pose_start": "gesture_toward_watch_next_portal", "pose_end": "invite_viewer_click_visa_card", "prop_interaction": "3d_watch_next_visa_mastercard_frame", "expression": "warm_host"},
    ],
    "animated_endscreen_ambient_loop": [
        {"character": "Analyst", "pose_start": "subtle_nod_beside_watch_next_frame", "pose_end": "adjust_glasses_hold_clipboard", "prop_interaction": "3d_endscreen_visa_frame_and_subscribe", "expression": "warm_host"},
    ],
}

TRANSITION_CYCLE = [
    "cut",
    "match_cut",
    "whip_pan",
    "zoom_through",
    "object_wipe",
]


def maybe_run_faster_whisper(beats: list[dict], enable_whisper: bool) -> dict[str, list[dict]]:
    if not enable_whisper:
        return {}
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("[Align] faster-whisper not installed; using neural TTS WordBoundary timestamps.")
        return {}

    print("[Align] Running faster-whisper word-level timestamp extraction...")
    try:
        model = WhisperModel("base.en", device="auto", compute_type="int8")
    except Exception as exc:
        print(f"[Align] faster-whisper init skipped ({exc}); using neural TTS WordBoundary timestamps.")
        return {}

    whisper_map: dict[str, list[dict]] = {}
    for b in beats:
        if b["type"] not in ("narration", "kinetic_black") or not b["text"].strip():
            continue
        bid = b["beat_id"]
        wav_p = BEATS_WAV_DIR / f"{bid}.wav"
        if not wav_p.exists():
            continue
        try:
            with wave.open(str(wav_p), "rb") as wf:
                sr = wf.getframerate()
                ch = wf.getnchannels()
                pcm = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
            if ch > 1:
                pcm = pcm.reshape(-1, ch).mean(axis=1)
            # Downsample 48 kHz -> 16 kHz directly in numpy to bypass PyAV 14+ metadata_errors incompatibility
            if sr == 48000:
                audio_16k = pcm[::3].copy()
            else:
                n_out = max(1, int(round(len(pcm) * 16000.0 / sr)))
                audio_16k = np.interp(
                    np.linspace(0, len(pcm) - 1, n_out), np.arange(len(pcm)), pcm
                ).astype(np.float32)
            segments, _ = model.transcribe(audio_16k, word_timestamps=True, language="en")
            words = []
            b0 = b["start_sec"] + b.get("speech_lead_sec", 0.06)
            for seg in segments:
                for w in seg.words or []:
                    ws = round(min(b["end_sec"] - 0.05, b0 + max(0.0, float(w.start))), 4)
                    we = round(min(b["end_sec"] - 0.02, max(ws + 0.05, b0 + float(w.end))), 4)
                    words.append({"word": w.word.strip(), "start": ws, "end": we})
            if words:
                whisper_map[bid] = words
        except Exception as exc:
            print(f"[Align] Whisper fallback to TTS WordBoundary on {bid}: {exc}")
    print(f"[Align] faster-whisper aligned {len(whisper_map)} spoken beats.")
    return whisper_map


def partition_beat_frames(total_frames: int, words: list[dict], beat_start_frame: int) -> list[tuple[int, int]]:
    """
    Splits `total_frames` into sub-shots where EVERY sub-shot has `MIN_FRAMES <= dur <= MAX_FRAMES`
    (48..96 frames = 2.00s..4.00s @ 24 FPS), snapping to real word pauses when possible.
    """
    if total_frames <= MAX_FRAMES:
        return [(beat_start_frame, beat_start_frame + max(MIN_FRAMES, total_frames))]

    n_parts = max(2, int(math.ceil(total_frames / 86.0)))  # target ~3.5s average shot (175-195 total shots)
    while total_frames / n_parts < MIN_FRAMES and n_parts > 1:
        n_parts -= 1
    while total_frames / n_parts > MAX_FRAMES:
        n_parts += 1

    # Candidate word-boundary frame positions
    word_frames = sorted(
        {
            beat_start_frame + max(0, int(round((w["end"] - (beat_start_frame / FPS)) * FPS)))
            for w in words
        }
    )

    cuts = [beat_start_frame]
    end_f = beat_start_frame + total_frames

    for part_idx in range(1, n_parts):
        rem_parts = n_parts - part_idx
        prev_cut = cuts[-1]
        lo = max(prev_cut + MIN_FRAMES, end_f - rem_parts * MAX_FRAMES)
        hi = min(prev_cut + MAX_FRAMES, end_f - rem_parts * MIN_FRAMES)
        ideal = prev_cut + int(round((end_f - prev_cut) / (rem_parts + 1)))
        ideal = max(lo, min(hi, ideal))

        # Snap to nearest word boundary inside [lo, hi] if one exists
        valid_wf = [wf for wf in word_frames if lo <= wf <= hi]
        chosen = min(valid_wf, key=lambda wf: abs(wf - ideal)) if valid_wf else ideal
        cuts.append(chosen)

    cuts.append(end_f)
    return [(cuts[i], cuts[i + 1]) for i in range(len(cuts) - 1)]


def pick_next_2axis_camera(prev_cam: dict | None, shot_idx: int, visual_tag: str, sub_idx: int, is_kinetic: bool) -> dict:
    """
    Deterministically selects `{size, angle, motion, focal_length_mm, move_from, move_to}`
    guaranteeing >= 2 changed axes relative to `prev_cam`.
    """
    tag = visual_tag.lower()
    # Semantic bias seed
    pref_size_i = (shot_idx * 3 + sub_idx * 2) % len(CAMERA_SIZES)
    pref_angle_i = (shot_idx * 5 + sub_idx * 3) % len(CAMERA_ANGLES)
    pref_motion_i = (shot_idx * 7 + sub_idx * 5) % len(CAMERA_MOTIONS)

    if is_kinetic:
        pref_size_i = CAMERA_SIZES.index("CLOSEUP")
        pref_angle_i = CAMERA_ANGLES.index("EYE_LEVEL_THREE_QUARTER")
        pref_motion_i = CAMERA_MOTIONS.index("PUSH_IN_DOLLY")
    elif any(k in tag for k in ("macro", "iphone", "ballot", "gem", "stamp")):
        pref_size_i = CAMERA_SIZES.index("MACRO_PROP")
    elif any(k in tag for k in ("world", "garage_reveal", "aerial", "orbital", "data_centers", "airports")):
        pref_size_i = CAMERA_SIZES.index("EXTREME_WIDE") if sub_idx == 0 else CAMERA_SIZES.index("MEDIUM_WIDE")
        pref_angle_i = CAMERA_ANGLES.index("HIGH_ANGLE_DIORAMA")
    elif any(k in tag for k in ("corkboard", "matrix", "pie", "strings")):
        pref_angle_i = CAMERA_ANGLES.index("TOP_DOWN_GODSEYE") if sub_idx % 2 == 0 else CAMERA_ANGLES.index("OVER_THE_SHOULDER")

    for ds in range(len(CAMERA_SIZES)):
        sz = CAMERA_SIZES[(pref_size_i + ds) % len(CAMERA_SIZES)]
        for da in range(len(CAMERA_ANGLES)):
            ang = CAMERA_ANGLES[(pref_angle_i + da) % len(CAMERA_ANGLES)]
            for dm in range(len(CAMERA_MOTIONS)):
                mot = CAMERA_MOTIONS[(pref_motion_i + dm) % len(CAMERA_MOTIONS)]
                if prev_cam is not None:
                    changed = (
                        int(sz != prev_cam["size"])
                        + int(ang != prev_cam["angle"])
                        + int(mot != prev_cam["motion"])
                    )
                    if changed < 2:
                        continue
                lens_map = {
                    "EXTREME_WIDE": 22,
                    "WIDE_ESTABLISHING": 28,
                    "MEDIUM_WIDE": 35,
                    "MEDIUM": 45,
                    "MEDIUM_CLOSEUP": 58,
                    "CLOSEUP": 72,
                    "MACRO_PROP": 90,
                }
                return {
                    "size": sz,
                    "angle": ang,
                    "motion": mot,
                    "focal_length_mm": lens_map[sz],
                    "move_from": f"{sz.lower()}_{ang.lower()}_entry",
                    "move_to": f"{mot.lower()}_apex",
                }
    raise RuntimeError("Could not satisfy 2-axis camera constraint.")


def compile_storyboard(use_whisper: bool = True) -> dict:
    if not TTS_MANIFEST_JSON.exists():
        raise FileNotFoundError(f"Missing {TTS_MANIFEST_JSON} — run audio/generate_voiceover.py first.")

    tts_manifest = json.loads(TTS_MANIFEST_JSON.read_text(encoding="utf-8"))
    beats = tts_manifest["beats"]
    whisper_words = maybe_run_faster_whisper(beats, enable_whisper=use_whisper)

    all_words_export = []
    shots = []
    prev_cam = None
    shot_counter = 0

    for beat in beats:
        bid = beat["beat_id"]
        btype = beat["type"]
        # Use TTS WordBoundary count if verbatim token match is cleaner, enriched by Whisper timing
        tts_w = beat.get("tts_words", [])
        wh_w = whisper_words.get(bid, [])
        active_words = wh_w if (wh_w and abs(len(wh_w) - len(tts_w)) <= 2) else tts_w
        all_words_export.extend([{**w, "beat_id": bid} for w in active_words])

        spans = partition_beat_frames(beat["duration_frames"], active_words, beat["frame_start"])
        verbatim_tokens = beat["text"].split() if beat["text"].strip() else []

        for sub_i, (f0, f1) in enumerate(spans):
            shot_counter += 1
            sid = f"SHOT_{shot_counter:03d}"
            s0 = round(f0 / FPS, 4)
            s1 = round(f1 / FPS, 4)
            dur_s = round((f1 - f0) / FPS, 4)

            is_kinetic = btype == "kinetic_black"
            cam = pick_next_2axis_camera(prev_cam, shot_counter, beat["visual_tag"], sub_i, is_kinetic)
            prev_cam = cam

            # Slice verbatim narration words belonging to this shot window
            shot_words = [
                w for w in active_words if (w["start"] + w["end"]) * 0.5 >= s0 - 0.01 and (w["start"] + w["end"]) * 0.5 < s1 + 0.01
            ]
            if verbatim_tokens:
                if len(spans) == 1:
                    narration_slice = beat["text"]
                else:
                    t_idx0 = int(round(len(verbatim_tokens) * (sub_i / len(spans))))
                    t_idx1 = int(round(len(verbatim_tokens) * ((sub_i + 1) / len(spans))))
                    narration_slice = " ".join(verbatim_tokens[t_idx0:t_idx1]) or beat["text"]
            else:
                narration_slice = "[VISUAL_BREATHING_BEAT]" if btype == "visual_pause" else "[ANIMATED_ENDSCREEN]"

            base_actions = VISUAL_TAG_CHOREOGRAPHY.get(
                beat["visual_tag"],
                [
                    {
                        "character": "Analyst",
                        "pose_start": "stand_clipboard_ready",
                        "pose_end": "gesture_explain_diagram",
                        "prop_interaction": beat["visual_tag"],
                        "expression": "explaining",
                    }
                ],
            )
            # Vary pose phase across sub-shots so multi-shot sentences never repeat a frozen pose
            shot_actions = []
            for act in base_actions:
                phase_suffix = "" if sub_i == 0 else f"_phase_{sub_i + 1}"
                shot_actions.append(
                    {
                        **act,
                        "pose_start": act["pose_start"] + phase_suffix,
                        "pose_end": act["pose_end"] + phase_suffix,
                        "lip_sync": bool(verbatim_tokens) and act["character"] in ("Analyst", "Larry_Fink_1986", "Larry_Fink_2026"),
                    }
                )

            if is_kinetic:
                trans_in = "black_beat"
            elif sub_i == 0 and shot_counter > 1:
                trans_in = TRANSITION_CYCLE[shot_counter % len(TRANSITION_CYCLE)]
            else:
                trans_in = "match_cut" if sub_i > 0 else "cut"

            shots.append(
                {
                    "shot_id": sid,
                    "shot_number": shot_counter,
                    "segment_id": beat["segment_id"],
                    "scene_module": beat["module"],
                    "beat_id": bid,
                    "sub_shot_index": sub_i,
                    "sub_shot_total": len(spans),
                    "shot_type": btype,
                    "visual_tag": beat["visual_tag"],
                    "frame_start": f0,
                    "frame_end": f1,
                    "duration_frames": f1 - f0,
                    "start_sec": s0,
                    "end_sec": s1,
                    "duration_sec": dur_s,
                    "narration_text": narration_slice,
                    "words": shot_words,
                    "camera": cam,
                    "character_actions": shot_actions,
                    "diegetic_label": beat.get("diegetic_label", ""),
                    "diegetic_counter": beat.get("diegetic_counter", ""),
                    "sfx_cue": beat.get("sfx", "") if sub_i == 0 else "whoosh_snap",
                    "transition_in": trans_in,
                    "output_clip": f"build/shots/{sid}.mp4",
                }
            )

    WORD_TIMESTAMPS_JSON.write_text(json.dumps(all_words_export, indent=2), encoding="utf-8")

    storyboard = {
        "title": "How BlackRock Quietly Owns Almost Everything You Buy",
        "channel": "Notebook Trillions",
        "fps": FPS,
        "resolution": [1920, 1080],
        "total_frames": tts_manifest["total_frames"],
        "total_duration_sec": tts_manifest["total_duration_sec"],
        "total_shots": len(shots),
        "shots": shots,
    }
    STORYBOARD_PATH.write_text(json.dumps(storyboard, indent=2), encoding="utf-8")
    print(
        f"[Storyboard] Compiled & frame-locked {len(shots)} shots across 7 segments "
        f"({storyboard['total_duration_sec']:.2f}s | {storyboard['total_frames']} frames @ {FPS} FPS) -> {STORYBOARD_PATH}"
    )
    return storyboard


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-whisper", action="store_true", help="Skip faster-whisper and use TTS WordBoundary directly")
    args = parser.parse_args()
    compile_storyboard(use_whisper=not args.no_whisper)


if __name__ == "__main__":
    main()

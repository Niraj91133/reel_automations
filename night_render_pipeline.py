"""
night_render_pipeline.py
========================
PHASE 2: 02:30 AM – 06:00 AM NIGHT MEGA EDITING & RENDERING

Reads candidate reels sourced in Google Sheet & Database during Phase 1.
For all 6 channels:
  1. Downloads clean video streams (yt-dlp / rapidapi)
  2. Runs Gemini AI analysis for Viral Hook Pill + High-CTR Caption + Auto-DM CTAs
  3. Uses FFmpeg & Pillow to stamp theme banners, hook pills, and channel branding
  4. Encodes to pristine Instagram Reels spec: 1080x1920 (9:16), H.264, AAC, faststart
  5. Stores into C:/reel_cache/{channel_id}/tomorrow_reels/ready_01_*.mp4 .. ready_30_*.mp4

Ensures all 180 slots (30 per channel x 6 channels) are 100% pre-baked and waiting
in local buffer racks BEFORE the morning 07:00 AM dispatcher begins!
"""

import os
import sys
import time
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)

BASE_DIR = str(Path(__file__).resolve().parent)
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.config_manager import get_channel_config
from prebake_autopilot_channels import prebake_channel_reels

EMERGENCY_LOCK_PATH = os.path.join(BASE_DIR, "databases", "EMERGENCY_HALT_POSTING.lock")
if os.path.exists(EMERGENCY_LOCK_PATH):
    print("🛑 [Night Render Pipeline] Emergency halt lock active ('sara posting rok do'). Exiting immediately.")
    sys.exit(0)

CHANNELS = [
    ("thestartup_street", "🚀 Startup Road", 9),
    ("healthy_diet", "🥗 Gud Tree", 9),
    ("marketing_road24", "📱 Marketing Road", 9),
    ("viral_finds", "🛍️ Trending Road", 9),
    ("trading_road24", "📊 Trading Knowledge", 9),
    ("theloan_road", "💳 The Loan Road", 9),
    ("vacancy_road", "💼 Vacancy Road", 9),
    ("gud_tree", "🥗 GudTree", 9)
]

def run_night_render(target_channel=None, target_slots_override=None):
    start_time = datetime.now()
    print("=" * 80)
    print("⚙️ [PHASE 2] NIGHT MEGA EDITING & RENDERING (02:30 AM - 06:00 AM)")
    print(f"⏰ Start Time: {start_time.strftime('%Y-%m-%d %I:%M:%S %p')}")
    print("=" * 80)

    channels_to_run = [c for c in CHANNELS if c[0] == target_channel] if target_channel else CHANNELS
    total_baked = 0
    results = {}

    for idx, (ch_id, display_name, target_slots) in enumerate(channels_to_run, 1):
        effective_slots = target_slots_override or target_slots
        print(f"\n[{idx}/{len(channels_to_run)}] 🎬 Pre-Baking & Rendering for {display_name} (Target: {effective_slots} Reels)...")
        try:
            cfg = get_channel_config(ch_id)
            if not cfg.get("enabled", True):
                print(f"⏭️ Skipping {display_name} (Channel disabled).")
                continue

            baked = prebake_channel_reels(ch_id, count=effective_slots)
            count = len(baked) if isinstance(baked, list) else 0
            total_baked += count
            results[display_name] = count
            print(f"✅ [{display_name}] {count}/{effective_slots} slots packed in rack!")
        except Exception as e:
            print(f"❌ Error during rendering for {display_name}: {e}")
            results[display_name] = 0

        time.sleep(3)

    duration = datetime.now() - start_time
    print("\n" + "=" * 80)
    print("🏁 [PHASE 2 COMPLETE] NIGHT EDITING & RENDERING FINISHED")
    print(f"⏱️ Total Duration: {duration}")
    print(f"🎬 Total Reels Pre-Baked in Local Cache: {total_baked}")
    for name, cnt in results.items():
        print(f"   • {name}: {cnt} reels ready for tomorrow")
    print("=" * 80 + "\n")
    return results

if __name__ == "__main__":
    ch = sys.argv[1] if len(sys.argv) > 1 else None
    cnt = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else None
    run_night_render(target_channel=ch, target_slots_override=cnt)

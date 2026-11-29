"""
night_hunt_pipeline.py
======================
PHASE 1: 11:00 PM – 02:00 AM NIGHT MEGA HUNTING & GOOGLE SHEET SYNC

Runs the 4-Step Waterfall Hunt for all 6 channels:
  Step 1: Check Google Sheet Tab (Picks existing approved reels)
  Step 2: Check Creator & Raj Chat (Last 24h) -> Adds to Google Sheet
  Step 3: Check Imraaj & Channel Chat (Last 24h) -> Adds to Google Sheet
  Step 4: Self Hunt (Niche Keywords + Hashtags on Explore) -> Adds to Google Sheet

Ensures all 6 channels have at least 30-35 candidate reels lined up in their
respective Google Sheet tabs before the 02:30 AM rendering phase begins.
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
from core.hunt_and_post_workflow import gather_reels_waterfall
from core.database import ChannelDatabase

CHANNELS = [
    ("thestartup_street", "🚀 Startup Road", 12),
    ("healthy_diet", "🥗 Gud Tree", 12),
    ("marketing_road24", "📱 Marketing Road", 12),
    ("viral_finds", "🛍️ Trending Road", 12),
    ("trading_road24", "📊 Trading Knowledge", 12),
    ("theloan_road", "💳 The Loan Road", 12),
    ("vacancy_road", "💼 Vacancy Road", 12),
    ("gud_tree", "🥗 GudTree", 12)
]

def run_night_hunt(target_channel=None, target_quota=None):
    start_time = datetime.now()
    print("=" * 80)
    print("🌙 [PHASE 1] NIGHT MEGA HUNTING & GOOGLE SHEET SYNC (11:00 PM - 02:00 AM)")
    print(f"⏰ Start Time: {start_time.strftime('%Y-%m-%d %I:%M:%S %p')}")
    print("=" * 80)

    channels_to_run = [c for c in CHANNELS if c[0] == target_channel] if target_channel else CHANNELS
    total_gathered = 0
    results = {}

    for idx, (ch_id, display_name, quota) in enumerate(channels_to_run, 1):
        effective_quota = target_quota or quota
        print(f"\n[{idx}/{len(channels_to_run)}] 🏹 Starting Waterfall Hunt for {display_name} (Target: {effective_quota} Reels)...")
        try:
            cfg = get_channel_config(ch_id)
            if not cfg.get("enabled", True):
                print(f"⏭️ Skipping {display_name} (Channel disabled).")
                continue

            candidates = gather_reels_waterfall(ch_id, target_count=effective_quota)
            count = len(candidates) if isinstance(candidates, list) else 0
            total_gathered += count
            results[display_name] = count
            print(f"✅ [{display_name}] Successfully synced {count}/{effective_quota} reels to Google Sheet!")
        except Exception as e:
            print(f"❌ Error during hunting for {display_name}: {e}")
            results[display_name] = 0

        # Gentle cool-down between channels to protect Instagram sessions
        time.sleep(5)

    duration = datetime.now() - start_time
    print("\n" + "=" * 80)
    print("🏁 [PHASE 1 COMPLETE] NIGHT HUNTING & SHEET SYNC FINISHED")
    print(f"⏱️ Total Duration: {duration}")
    print(f"📦 Total Candidate Reels Sourced into Sheets: {total_gathered}")
    for name, cnt in results.items():
        print(f"   • {name}: {cnt} reels in Sheet")
    print("=" * 80 + "\n")
    return results

if __name__ == "__main__":
    ch = sys.argv[1] if len(sys.argv) > 1 else None
    cnt = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else None
    run_night_hunt(target_channel=ch, target_quota=cnt)

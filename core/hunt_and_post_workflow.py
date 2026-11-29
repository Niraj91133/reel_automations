import os
import sys
import time
from pathlib import Path
from datetime import datetime

sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)

BASE_DIR = str(Path(__file__).resolve().parent.parent)
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.config_manager import get_channel_config
from core.database import ChannelDatabase, is_reel_processed_globally, get_all_queued_shortcodes
from core.google_sheet_source import (
    fetch_reels_from_google_sheet,
    append_reels_to_google_sheet,
    get_sheet_all_shortcodes,
    CHANNEL_SHEET_MAP
)
from core.dm_harvester import get_shared_reels_from_chat

# Dedicated Multi-Channel Creator, Chat & Sheet Routing Profiles
FLOW_PROFILES = {
    "healthy_diet": {
        "source_name": "Lucy",
        "source_account": "sundari_ki_lucy",
        "chat1_label": "Lucy & Raj Chat",
        "chat2_label": "Imraaj & Gudtree Chat",
        "tab_name": "Gudtree",
        "channel_handle": "gudtree_"
    },
    "marketing_road24": {
        "source_name": "Ram",
        "source_account": "startupwithram",
        "chat1_label": "Ram & Raj Chat",
        "chat2_label": "Imraaj & Marketing Road Chat",
        "tab_name": "Marketing_Road",
        "channel_handle": "marketing_road24"
    },
    "theloan_road": {
        "source_name": "Vivek",
        "source_account": "vivek2000__",
        "chat1_label": "Vivek & Raj Chat",
        "chat2_label": "Imraaj & The Loan Road Chat",
        "tab_name": "Vivek2000",
        "channel_handle": "the_loan_road"
    },
    "the_loan_road": {
        "source_name": "Vivek",
        "source_account": "vivek2000__",
        "chat1_label": "Vivek & Raj Chat",
        "chat2_label": "Imraaj & The Loan Road Chat",
        "tab_name": "Vivek2000",
        "channel_handle": "the_loan_road"
    },
    "thestartup_street": {
        "source_name": "Raj",
        "source_account": "im_raaaj_",
        "chat1_label": "Raj Curated Chat",
        "chat2_label": "Imraaj & Startup Road Chat",
        "tab_name": "Startup_Road",
        "channel_handle": "thestartup_street"
    },
    "trading_road24": {
        "source_name": "Raj",
        "source_account": "im_raaaj_",
        "chat1_label": "Raj Trading Chat",
        "chat2_label": "Imraaj & Trading Road Chat",
        "tab_name": "Trading_Road",
        "channel_handle": "trading_road24"
    },
    "viral_finds": {
        "source_name": "Raj",
        "source_account": "im_raaaj_",
        "chat1_label": "Raj Trending Chat",
        "chat2_label": "Imraaj & Trending Road Chat",
        "tab_name": "Trending_Road",
        "channel_handle": "trending_road"
    },
    "vacancy_road": {
        "source_name": "Raj",
        "source_account": "im_raaaj_",
        "chat1_label": "Raj Vacancy Chat",
        "chat2_label": "Imraaj & Vacancy Road Chat",
        "tab_name": "Vacancy_Road",
        "channel_handle": "vacancy_road"
    },
    "gud_tree": {
        "source_name": "Raj",
        "source_account": "im_raaaj_",
        "chat1_label": "Raj GudTree Chat",
        "chat2_label": "Imraaj & GudTree Chat",
        "tab_name": "Gud_Tree",
        "channel_handle": "gud_tree"
    }
}

def gather_reels_waterfall(channel_id, target_count=30, force_chats=False):
    """
    Executes the definitive Reel Hunting & Posting Workflow across ALL channels:
    - Gudtree:         Sheet (Gudtree) -> Lucy & Raj Chat -> Imraaj & Gudtree Chat -> Self Hunt
    - Marketing Road:  Sheet (Marketing_Road) -> Ram & Raj Chat -> Imraaj & Marketing Road Chat -> Self Hunt
    - The Loan Road:   Sheet (Vivek2000) -> Vivek & Raj Chat -> Imraaj & The Loan Road Chat -> Self Hunt

    Rules Enforced:
    1. Google Sheet is first priority.
    2. 24-Hour Rule for chats.
    3. Sheet Update Mandatory: Every reel found in chats or hunt is added to Sheet before posting.
    4. Waterfall Quantity Fill: Insufficient count cascades to next step.
    5. Self-Hunting is last option.
    6. Strict Deduplication against DB and Google Sheet.
    """
    config = get_channel_config(channel_id)
    display_name = config.get("display_name", channel_id)
    db = ChannelDatabase(config["runtime"]["db_path"])

    profile = FLOW_PROFILES.get(channel_id, {
        "source_name": "Creator",
        "source_account": "im_raaaj_",
        "chat1_label": f"Creator & Raj Chat",
        "chat2_label": f"Imraaj & {display_name} Chat",
        "tab_name": "General",
        "channel_handle": channel_id
    })

    source_name = profile["source_name"]
    source_account = profile["source_account"]
    chat1_label = profile["chat1_label"]
    chat2_label = profile["chat2_label"]
    tab_name = profile["tab_name"]

    print("\n" + "=" * 75)
    print(f"🎬 [HUNT & POST WORKFLOW] Starting for [{display_name}] (Target: {target_count} Reels)")
    print(f"   📌 Flow Mapping: {source_name} (@{source_account}) ➔ Raj (@im_raaaj_) ➔ Sheet Tab [{tab_name}]")
    print("=" * 75)

    # Initialize with all shortcodes currently queued anywhere across all channels
    approved_codes = set(get_all_queued_shortcodes())
    seen_creators = set()
    candidates = []

    # Get all shortcodes already recorded in Sheet and Database to guarantee 0 duplicates
    sheet_codes = get_sheet_all_shortcodes(channel_id)
    print(f"📊 [Deduplication Guard] Loaded {len(sheet_codes)} shortcodes from Google Sheet [{tab_name} tab], {len(approved_codes)} queued codes.")

    # -------------------------------------------------------------------------
    # STEP 1: Google Sheet Check Karo (Enforce Unique Creators)
    # -------------------------------------------------------------------------
    print(f"\n▶️ STEP 1: Checking Google Sheet [{tab_name} Tab] for [{display_name}]...")
    try:
        sheet_reels = fetch_reels_from_google_sheet(channel_id, max_count=target_count * 3)
        if sheet_reels:
            for r in sheet_reels:
                sc = r.get("shortcode")
                cr = (r.get("creator") or "").strip().lower()
                from core.brand_security_guard import is_creator_blocked
                if is_creator_blocked(cr):
                    continue
                if sc and sc not in approved_codes and not db.is_reel_processed(sc) and not is_reel_processed_globally(sc, skip_db_names={"healthy_diet_history.db"} if channel_id == "gud_tree" else None):
                    # Google Sheet reels are curated & approved by the team.
                    # Accept all valid unposted reels from the sheet tab.
                    candidates.append({
                        "shortcode": sc,
                        "url": r.get("url") or f"https://www.instagram.com/reel/{sc}/",
                        "creator": r.get("creator", "sheet_creator"),
                        "views": r.get("views", "Sheet Link"),
                        "source": f"Step 1: Google Sheet ({tab_name})"
                    })
                    approved_codes.add(sc)
                    if cr and cr not in ("sheet_creator", "creator", "unknown", ""):
                        seen_creators.add(cr)
            print(f"✅ [Step 1 Result] Found {len(candidates)} unposted reels in Google Sheet [{tab_name}].")
        else:
            print(f"ℹ️ [Step 1 Result] Google Sheet [{tab_name}] is currently empty or has no pending reels.")
    except Exception as e:
        print(f"⚠️ [Step 1 Notice] Google Sheet check error: {e}")

    # Check if target reached
    if len(candidates) >= target_count and not force_chats:
        print(f"🎯 [Target Reached at Step 1] Collected full quota of {len(candidates)} reels directly from Google Sheet!")
        return candidates[:target_count]

    deficit = target_count - len(candidates)
    print(f"⏳ Deficit remaining: {deficit} reels. Proceeding to Step 2 ({chat1_label})...")

    # -------------------------------------------------------------------------
    # STEP 2: [Source Creator] & Raj ka Chat Check Karo (Last 24 Hours)
    # (Lucy & Raj / Ram & Raj / Vivek & Raj)
    # -------------------------------------------------------------------------
    print(f"\n▶️ STEP 2: Checking {chat1_label} (@{source_account} ➔ @im_raaaj_, Last 24 Hours)...")
    try:
        chat1_reels = get_shared_reels_from_chat(
            max_count=deficit,
            channel_id=channel_id,
            target_user=source_account,
            exclude_shortcodes=approved_codes.union(sheet_codes)
        )

        if chat1_reels:
            reels_to_add_to_sheet = []
            for r in chat1_reels:
                sc = r.get("shortcode")
                if sc and sc not in approved_codes and not db.is_reel_processed(sc) and not is_reel_processed_globally(sc, skip_db_names={"healthy_diet_history.db"} if channel_id == "gud_tree" else None):
                    item = {
                        "shortcode": sc,
                        "url": r.get("url") or f"https://www.instagram.com/reel/{sc}/",
                        "creator": r.get("creator", source_account),
                        "views": r.get("views", f"{source_name} Chat 24h"),
                        "source": f"Step 2: {chat1_label}"
                    }
                    candidates.append(item)
                    approved_codes.add(sc)
                    reels_to_add_to_sheet.append(item)

            print(f"✅ [Step 2 Result] Found {len(reels_to_add_to_sheet)} fresh reels from {chat1_label}.")

            # RULE 3: Sheet Update Mandatory
            if reels_to_add_to_sheet:
                print(f"📝 [Rule 3 Enforcement] Adding {len(reels_to_add_to_sheet)} reels from {chat1_label} to Google Sheet [{tab_name}]...")
                append_reels_to_google_sheet(channel_id, reels_to_add_to_sheet, source_label=f"{source_name}_Raj_Chat")
        else:
            print(f"ℹ️ [Step 2 Result] No reels found in {chat1_label} from the last 24 hours.")
    except Exception as e:
        print(f"⚠️ [Step 2 Notice] {chat1_label} check error: {e}")

    # Check if target reached
    if len(candidates) >= target_count and not force_chats:
        print(f"🎯 [Target Reached at Step 2] Total {len(candidates)} reels collected! Sending for posting.")
        return candidates[:target_count]

    deficit = target_count - len(candidates)
    print(f"⏳ Deficit remaining: {deficit} reels. Proceeding to Step 3 ({chat2_label})...")

    # -------------------------------------------------------------------------
    # STEP 3: Imraaj & [Channel Account] ka Chat Check Karo (Last 24 Hours)
    # (Imraaj & Gudtree / Imraaj & Marketing Road / Imraaj & The Loan Road)
    # -------------------------------------------------------------------------
    print(f"\n▶️ STEP 3: Checking {chat2_label} (Last 24 Hours)...")
    try:
        chat2_reels = get_shared_reels_from_chat(
            max_count=deficit,
            channel_id=channel_id,
            target_user="im_raaaj_",
            exclude_shortcodes=approved_codes.union(sheet_codes)
        )

        if chat2_reels:
            reels_to_add_to_sheet = []
            for r in chat2_reels:
                sc = r.get("shortcode")
                if sc and sc not in approved_codes and not db.is_reel_processed(sc) and not is_reel_processed_globally(sc, skip_db_names={"healthy_diet_history.db"} if channel_id == "gud_tree" else None):
                    item = {
                        "shortcode": sc,
                        "url": r.get("url") or f"https://www.instagram.com/reel/{sc}/",
                        "creator": r.get("creator", "im_raaaj_"),
                        "views": r.get("views", "Raj Chat 24h"),
                        "source": f"Step 3: {chat2_label}"
                    }
                    candidates.append(item)
                    approved_codes.add(sc)
                    reels_to_add_to_sheet.append(item)

            print(f"✅ [Step 3 Result] Found {len(reels_to_add_to_sheet)} fresh reels from {chat2_label}.")

            # RULE 3: Sheet Update Mandatory
            if reels_to_add_to_sheet:
                print(f"📝 [Rule 3 Enforcement] Adding {len(reels_to_add_to_sheet)} reels from {chat2_label} to Google Sheet [{tab_name}]...")
                append_reels_to_google_sheet(channel_id, reels_to_add_to_sheet, source_label="Imraaj_Chat")
        else:
            print(f"ℹ️ [Step 3 Result] No reels found in {chat2_label} from the last 24 hours.")
    except Exception as e:
        print(f"⚠️ [Step 3 Notice] {chat2_label} check error: {e}")

    # Check if target reached
    if len(candidates) >= target_count and not force_chats:
        print(f"🎯 [Target Reached at Step 3] Total {len(candidates)} reels collected! Sending for posting.")
        return candidates[:target_count]

    deficit = target_count - len(candidates)
    if deficit <= 0:
        print(f"🎯 [Target Reached] Total {len(candidates)} reels collected! Sending for posting.")
        return candidates[:target_count]

    print(f"⏳ Deficit remaining: {deficit} reels. Proceeding to Step 4 (Self-Hunting)...")

    # -------------------------------------------------------------------------
    # STEP 4: Khud Reel Hunt Karo (Last Option)
    # -------------------------------------------------------------------------
    print(f"\n▶️ STEP 4: Self-Hunting Niche Reels for [{display_name}] (Deficit: {deficit} reels)...")
    try:
        from core.niche_scout import scout_batch_viral_reels
        batch_scouted = scout_batch_viral_reels(
            channel_id=channel_id,
            target_count=deficit,
            exclude_shortcodes=approved_codes.union(sheet_codes)
        )
        hunted_new = []
        for scouted in batch_scouted:
            sc = scouted.get("shortcode")
            if sc and sc not in approved_codes and not db.is_reel_processed(sc) and not is_reel_processed_globally(sc):
                item = {
                    "shortcode": sc,
                    "url": scouted.get("url") or f"https://www.instagram.com/reel/{sc}/",
                    "creator": scouted.get("creator", "creator"),
                    "views": scouted.get("views", "Viral Self Hunt"),
                    "source": "Step 4: Self Hunt"
                }
                candidates.append(item)
                approved_codes.add(sc)
                hunted_new.append(item)

        # RULE 3: Sheet Update Mandatory
        if hunted_new:
            print(f"📝 [Rule 3 Enforcement] Adding {len(hunted_new)} self-hunted reels to Google Sheet [{tab_name}]...")
            append_reels_to_google_sheet(channel_id, hunted_new, source_label="Self_Hunt")

        print(f"✅ [Step 4 Result] Self-hunted {len(hunted_new)} fresh reels.")
    except Exception as e:
        print(f"⚠️ [Step 4 Notice] Self-hunting notice: {e}")

    # -------------------------------------------------------------------------
    # FINAL: Summary & Return for Posting
    # -------------------------------------------------------------------------
    print("\n" + "=" * 75)
    print(f"🏁 [FINAL STAGE] Total Collected: {len(candidates)}/{target_count} Reels for [{display_name}]")
    print(f"   • Step 1 (Google Sheet [{tab_name}]): {sum(1 for c in candidates if 'Step 1' in c['source'])}")
    print(f"   • Step 2 ({chat1_label}):             {sum(1 for c in candidates if 'Step 2' in c['source'])}")
    print(f"   • Step 3 ({chat2_label}):             {sum(1 for c in candidates if 'Step 3' in c['source'])}")
    print(f"   • Step 4 (Self Hunt):                 {sum(1 for c in candidates if 'Step 4' in c['source'])}")
    print(f"🚀 All reels documented in Google Sheet & Database. Ready for posting pipeline!")
    print("=" * 75 + "\n")

    return candidates[:target_count]

if __name__ == "__main__":
    ch = sys.argv[1] if len(sys.argv) > 1 else "marketing_road24"
    cnt = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    res = gather_reels_waterfall(ch, target_count=cnt)
    print(f"\nFinal Waterfall Sourced {len(res)} reels for {ch}:")
    for r in res:
        print(f"  • {r['shortcode']} | {r['source']} | {r['url']}")

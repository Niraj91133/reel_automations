import os
import sys
import time
import json
import shutil
import glob
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.config_manager import get_channel_config
from core.database import ChannelDatabase, is_reel_processed_globally, get_all_queued_shortcodes
from core.ai_service import analyze_reel_for_channel
from core.video_engine import render_channel_video
from core.downloader import download_reel_video

AUTOPILOT_CHANNELS = [
    ("thestartup_street", "🚀 Startup Road", "@startup_road"),
    ("theloan_road", "💳 The Loan Road", "@the_loan_road"),
    ("trading_road24", "📊 Trading Knowledge", "@trading_road24"),
    ("healthy_diet", "🥗 Gud Tree", "@gudtree_"),
    ("marketing_road24", "📱 Marketing Road 24", "@marketing_road24"),
    ("viral_finds", "🛍️ Trending Road", "@trending_road"),
    ("trading_pulse", "📈 Trading Road", "@trading_road_"),
    ("vacancy_road", "💼 Vacancy Road", "@vacancy_road"),
    ("gud_tree", "🥗 GudTree", "@gud_tree")
]

def prebake_channel_reels(channel_id, count=30):
    config = get_channel_config(channel_id)
    display_name = config.get("display_name", channel_id)
    if not config.get("enabled", True):
        print(f"⏭️ Skipping {display_name} (Channel is disabled in config).")
        return []
    workspace_dir = config["runtime"]["workspace_dir"]
    db = ChannelDatabase(config["runtime"]["db_path"])
    queue_dir = os.path.join(workspace_dir, "tomorrow_reels")
    os.makedirs(queue_dir, exist_ok=True)

    print(f"\n========================================================")
    print(f"🌙 [10 PM - 02 AM EDITING WINDOW] Pre-baking {count} Reels for: {display_name}")
    print(f"========================================================")

    # 0. Clean up / archive any already-processed reels globally or redundant slots
    arch_dir = os.path.join(queue_dir, "archive")
    os.makedirs(arch_dir, exist_ok=True)
    for vf in glob.glob(os.path.join(queue_dir, "ready_*.mp4")):
        mf = vf.rsplit(".", 1)[0] + ".json"
        if os.path.exists(mf):
            try:
                with open(mf, 'r', encoding='utf-8') as jf:
                    sc = json.load(jf).get("shortcode")
                if sc and (db.is_reel_processed(sc) or is_reel_processed_globally(sc, skip_db_names={"healthy_diet_history.db"} if channel_id == "gud_tree" else None)):
                    print(f"📦 [Prebake Cleanup] Shortcode {sc} was already processed globally! Archiving {os.path.basename(vf)}")
                    shutil.move(vf, os.path.join(arch_dir, os.path.basename(vf)))
                    shutil.move(mf, os.path.join(arch_dir, os.path.basename(mf)))
            except:
                pass

    # Deduplicate multiple files for the same slot or repeated shortcodes in queue
    existing_slots = {}
    seen_queued_codes = set()
    for f in sorted(glob.glob(os.path.join(queue_dir, "ready_*.mp4"))):
        if f.endswith(".tg_comp.mp4") or "claiming_" in os.path.basename(f):
            continue
        mf = f.rsplit(".", 1)[0] + ".json"
        if not os.path.exists(mf):
            continue
        try:
            with open(mf, 'r', encoding='utf-8') as jf:
                sc = json.load(jf).get("shortcode")
        except:
            sc = None

        b = os.path.basename(f)
        parts = b.split("_")
        if len(parts) >= 2 and parts[1].isdigit():
            slot_num = int(parts[1])
            # If this slot is already occupied, OR this shortcode is already in another slot: archive duplicate!
            if slot_num in existing_slots or (sc and sc in seen_queued_codes):
                print(f"⚠️ [Queue Deduplication] Redundant queued file detected ({b}, sc={sc}). Moving to archive.")
                shutil.move(f, os.path.join(arch_dir, b))
                if os.path.exists(mf):
                    shutil.move(mf, os.path.join(arch_dir, os.path.basename(mf)))
                continue

            existing_slots[slot_num] = f
            if sc:
                seen_queued_codes.add(sc)

    # 1. DEFINITIVE 4-TIER WATERFALL SOURCING PIPELINE
    # Step 1: Google Sheet -> Step 2: Lucy & Raj Chat -> Step 3: Imraaj Chat -> Step 4: Self Hunt
    candidates = []
    # Collect all shortcodes currently baked in ANY channel's queue to guarantee 0 collisions
    all_queued = get_all_queued_shortcodes()
    approved_codes = set(all_queued).union(seen_queued_codes)
    # In Phase 2, Google Sheet was already filled by Phase 1; pull ample pool to survive duration/niche filters
    target_pool = max(count * 5, 30)

    try:
        from core.hunt_and_post_workflow import gather_reels_waterfall
        wf_reels = gather_reels_waterfall(channel_id, target_count=target_pool)
        for r in wf_reels:
            sc = r.get("shortcode")
            if sc and sc not in approved_codes and not db.is_reel_processed(sc) and not is_reel_processed_globally(sc, skip_db_names={"healthy_diet_history.db"} if channel_id == "gud_tree" else None):
                candidates.append((sc, r.get("creator", "creator"), r.get("views", "Workflow Sourced")))
                approved_codes.add(sc)
        print(f"🎯 [{display_name}] Sourced {len(candidates)} reels via Hunt & Post Waterfall!")
    except Exception as e_wf:
        print(f"Workflow sourcing notice for {display_name}: {e_wf}")

    # Fallback to DB hunted pool if deficit remains
    if len(candidates) < count:
        deficit = count - len(candidates)
        pool_candidates = db.get_unprocessed_hunted_reels(limit=deficit * 2)
        for sc, cr, vw in pool_candidates:
            if sc not in approved_codes and not db.is_reel_processed(sc) and not is_reel_processed_globally(sc, skip_db_names={"healthy_diet_history.db"} if channel_id == "gud_tree" else None):
                candidates.append((sc, cr, vw))
                approved_codes.add(sc)
            if len(candidates) >= count:
                break

    # 🎯 STRICT CREATOR DIVERSITY ENFORCEMENT: Max 1 reel per creator across 30 daily slots
    diverse_candidates = []
    seen_creators = set()
    overflow_candidates = []

    for sc, cr, vw in candidates:
        cr_clean = (cr or "").strip().lower()
        if cr_clean and cr_clean not in ("creator", "sheet_creator", "unknown", ""):
            if cr_clean not in seen_creators:
                seen_creators.add(cr_clean)
                diverse_candidates.append((sc, cr, vw))
            else:
                overflow_candidates.append((sc, cr, vw))
        else:
            diverse_candidates.append((sc, cr, vw))

    # Prioritize diverse creators first, only backfill if fewer unique creators exist
    candidates = diverse_candidates
    if len(candidates) < count:
        candidates.extend(overflow_candidates[:count - len(candidates)])

    print(f"🔒 [FINAL GUARANTEE] {len(candidates)} Diverse Candidates Queued for {display_name} ({len(seen_creators)} unique creators, Target: {count} Baked)!")

    missing_slots = [s for s in range(1, count + 1) if s not in existing_slots]
    baked = []
    print(f"📦 [{display_name}] {len(existing_slots)}/{count} slots already ready. {len(missing_slots)} slots needed.")
    if not missing_slots:
        print(f"🎉 [{display_name}] All {count} slots are already 100% pre-baked and ready!")
        return [(s, 'ready', 'system', 'Already Baked') for s in existing_slots]

    for shortcode, creator, views_text in candidates:
        if not missing_slots:
            break

        slot_idx = missing_slots[0]
        approved_codes.add(shortcode)
        out_file = os.path.join(queue_dir, f"ready_{slot_idx:02d}_{shortcode}.mp4")
        meta_file = os.path.join(queue_dir, f"ready_{slot_idx:02d}_{shortcode}.json")

        if os.path.exists(out_file) and os.path.getsize(out_file) > 100_000 and os.path.exists(meta_file):
            print(f"Already pre-baked: {out_file}")
            baked.append((slot_idx, shortcode, creator, "Already Baked"))
            missing_slots.pop(0)
            continue

        reel_url = f"https://www.instagram.com/reel/{shortcode}/"
        curr_num = len(baked) + 1
        print(f"\n▶ [{curr_num}/{count}] Pre-baking {shortcode} (by @{creator}, {views_text})...")

        # Download with metadata
        temp_dl = os.path.join(queue_dir, f"raw_{shortcode}.mp4")
        cookie_file = os.path.join(BASE_DIR, f"cookies/{channel_id}_cookies.txt")
        raw_video, dl_meta = download_reel_video(reel_url, temp_dl, return_meta=True, cookie_file=cookie_file)

        if not raw_video or not os.path.exists(raw_video):
            print(f"⚠️ Failed download for {shortcode}. Trying next candidate.")
            continue

        # 🎯 STRICT META REEL DURATION GUARD (3s to 89s max)
        try:
            from core.video_engine import probe_video_stream_info
            v_dur, _ = probe_video_stream_info(raw_video)
            if v_dur is not None and (v_dur < 5.0 or v_dur > 89.0):
                print(f"🛑 [Duration Guard REJECTED] Reel {shortcode} duration {v_dur:.1f}s violates Meta limit (5s - 89s). Discarding...")
                try: os.remove(raw_video)
                except: pass
                db.mark_reel_processed(shortcode, creator, f"REJECTED_DURATION_{v_dur:.0f}s", "N/A")
                continue
        except Exception:
            pass

        # 🎯 STRICT HIGH-COMMENT & AUTO-DM CTA GUARD
        hunt_cfg = config.get("hunting_settings", {})
        min_comments_req = int(hunt_cfg.get("min_comments", 150))
        dl_comments = dl_meta.get("comment_count", 0) or 0
        dl_views = dl_meta.get("view_count", 0) or dl_meta.get("play_count", 0) or 0
        dl_desc = dl_meta.get("description", "") or ""
        dl_title = dl_meta.get("title", "") or ""
        dl_cta_present = any(sig in dl_desc.lower() for sig in [
            "comment", "comment karo", "comment '", "comment \"", "dm me", "dm karo",
            "bhejo", "send you", "type ", "drop ", "share karunga", "link dunga",
            "list chahiye", "pdf chahiye", "details chahiye", "link chahiye", "dm me bhej"
        ])

        # 1. Enforce high comment quantity whenever Instagram/yt-dlp exposes comment count
        if dl_comments > 0 and dl_comments < min_comments_req:
            print(f"🛑 [Comment Quantity Guard REJECTED] Reel {shortcode} has only {dl_comments} comments (Required: {min_comments_req}+). Discarding...")
            try:
                if os.path.exists(raw_video):
                    os.remove(raw_video)
            except:
                pass
            db.mark_reel_processed(shortcode, creator, f"REJECTED_LOW_COMMENTS_{dl_comments}", "N/A")
            continue

        # 2. Reject reels with 0 comments and low views (< 10K) when no caption CTA exists
        if dl_comments == 0 and (0 < dl_views < 10000) and not dl_cta_present:
            print(f"🛑 [Comment Guard REJECTED] Reel {shortcode} has 0 comments, low views ({dl_views}), and no comment CTA. Discarding...")
            try:
                if os.path.exists(raw_video):
                    os.remove(raw_video)
            except:
                pass
            db.mark_reel_processed(shortcode, creator, "REJECTED_ZERO_COMMENTS", "N/A")
            continue

        try:
            # AI synthesis with original context
            ai_data = analyze_reel_for_channel(
                raw_video,
                config,
                creator,
                original_description=dl_desc,
                original_title=dl_title
            )
            if ai_data.get("rejected"):
                reason = ai_data.get("reason", "unknown")
                print(f"🛑 [AI Filter Rejected] Reel {shortcode}: {reason}. Trying next candidate...")
                db.mark_reel_processed(shortcode, creator, f"REJECTED_{reason}", "N/A")
                continue

            hook_pill = ai_data.get("hook_pill", "KEY TAKEAWAY")
            main_title = ai_data.get("main_title", "VIRAL INSIGHT")
            sub_quote = ai_data.get("sub_quote", "")
            caption = ai_data.get("caption", f"Insights from @{creator}")

            # Meta Policy Pre-Render Compliance Check
            from core.compliance_guard import is_reel_compliant
            is_safe, reason = is_reel_compliant(main_title, hook_pill, caption)
            if not is_safe:
                print(f"🛑 [Compliance Guard SKIPPED] Reel {shortcode} rejected: {reason}")
                continue

            # GPU FFmpeg render
            rendered_temp, _ = render_channel_video(
                input_video_path=raw_video,
                channel_config=config,
                hook_pill=hook_pill,
                main_title=main_title,
                sub_quote=sub_quote
            )

            shutil.move(rendered_temp, out_file)

            # Metadata JSON
            with open(meta_file, 'w', encoding='utf-8') as f:
                json.dump({
                    "shortcode": shortcode,
                    "creator": creator,
                    "title": main_title,
                    "caption": caption,
                    "hook_pill": hook_pill
                }, f, indent=2)

            baked.append((slot_idx, shortcode, creator, main_title))
            print(f"✅ [{curr_num}/{count}] Successfully pre-baked: {main_title} -> {out_file}")
            missing_slots.pop(0)

        except Exception as e:
            print(f"❌ Error pre-baking {shortcode}: {e}")
        finally:
            if os.path.exists(temp_dl):
                try: os.remove(temp_dl)
                except: pass

    print(f"🎉 Completed pre-baking {len(baked)}/{count} reels for {display_name}!")
    return baked

def prebake_all_4_channels():
    summary = {}
    for ch_id, name, handle in AUTOPILOT_CHANNELS:
        res = prebake_channel_reels(ch_id, count=30)
        summary[name] = res
        time.sleep(3)
    return summary

if __name__ == '__main__':
    args = sys.argv[1:]
    if args:
        count = int(args[1]) if len(args) > 1 and args[1].isdigit() else 30
        prebake_channel_reels(args[0], count=count)
    else:
        prebake_all_4_channels()


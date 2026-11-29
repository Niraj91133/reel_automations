"""
master_24x7_scheduler.py
========================
24x7 Master Conductor & Night Cron Daemon for Reel Automations.

Autonomous Daily Timeline Enforcer:
  • 23:00 (11:00 PM IST): Triggers PHASE 1: Night Mega Hunting & Google Sheet Sync (night_hunt_pipeline.py)
  • 02:30 (02:30 AM IST): Triggers PHASE 2: Night Mega Editing & Rendering (night_render_pipeline.py)
  • 07:00 – 22:15 (07:00 AM – 10:15 PM): Master Dispatcher dispatches the prepared reels from the rack!
  • Port 54329 singleton lock to prevent double-execution.
"""

import os
import sys
import time
import socket
import atexit
import subprocess
from datetime import datetime, date
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)

BASE_DIR = str(Path(__file__).resolve().parent)
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.sentinel import send_telegram_alert

SCHEDULER_LOCK_PORT = 54329
_scheduler_socket = None

def acquire_scheduler_lock():
    global _scheduler_socket
    try:
        _scheduler_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        _scheduler_socket.bind(('127.0.0.1', SCHEDULER_LOCK_PORT))
        _scheduler_socket.listen(1)
        return True
    except OSError:
        print("🛑 [Master Scheduler] Another scheduler instance is ALREADY running! Exiting immediately.")
        sys.exit(0)

def run_script_sync(script_name, phase_label):
    emergency_lock = os.path.join(BASE_DIR, "databases", "EMERGENCY_HALT_POSTING.lock")
    if os.path.exists(emergency_lock):
        print(f"🛑 [Master Scheduler] Emergency halt lock active ('sara posting rok do'). Suppressing {phase_label}.")
        return

    print(f"\n🚀 [{datetime.now().strftime('%Y-%m-%d %I:%M:%S %p')}] Starting {phase_label} ({script_name})...")
    try:
        send_telegram_alert(
            f"🌙 <b>[24x7 SCHEDULER ACTIVATED]</b>\n\n"
            f"▶️ Starting <b>{phase_label}</b>...\n"
            f"⏰ Time: {datetime.now().strftime('%I:%M %p')}\n"
            f"📜 Script: <code>{script_name}</code>"
        )
    except Exception:
        pass

    script_path = os.path.join(BASE_DIR, script_name)
    proc = subprocess.run([sys.executable, script_path], cwd=BASE_DIR)
    
    status = "SUCCESS" if proc.returncode == 0 else f"FAILED (code {proc.returncode})"
    print(f"🏁 [{datetime.now().strftime('%Y-%m-%d %I:%M:%S %p')}] Completed {phase_label}: {status}")

    try:
        send_telegram_alert(
            f"✅ <b>[{phase_label} COMPLETED]</b>\n\n"
            f"Status: <b>{status}</b>\n"
            f"⏰ Finished at: {datetime.now().strftime('%I:%M %p')}"
        )
    except Exception:
        pass

def run_scheduler_loop():
    acquire_scheduler_lock()
    print("=" * 80)
    print("  👑 MASTER 24x7 NIGHT & DAY TIMELINE SCHEDULER ACTIVE")
    print("=" * 80)
    print("Schedule Enforced:")
    print("  • 11:00 PM IST (23:00): Phase 1 Night Mega Hunt & Google Sheet Sync")
    print("  • 02:30 AM IST (02:30): Phase 2 Night Mega Video Edit & Render")
    print("  • 07:00 AM - 10:15 PM:  Phase 3 Daytime Zero-Lag Dispatching")
    print(f"Singleton Port: {SCHEDULER_LOCK_PORT} (Locked)")
    print("=" * 80 + "\n")

    last_hunt_date = None
    last_render_date = None

    while True:
        try:
            now = datetime.now()
            today_str = now.strftime("%Y-%m-%d")
            hour = now.hour
            minute = now.minute

            # -------------------------------------------------------------
            # PHASE 1 TRIGGER: 11:00 PM (23:00 to 23:15)
            # -------------------------------------------------------------
            if hour == 23 and minute >= 0 and last_hunt_date != today_str:
                print(f"\n🌙 [Trigger 11:00 PM] Initiating Phase 1 Night Hunting for date {today_str}...")
                run_script_sync("night_hunt_pipeline.py", "Phase 1: Night Mega Hunt & Google Sheet Sync")
                last_hunt_date = today_str

            # -------------------------------------------------------------
            # PHASE 2 TRIGGER: 02:30 AM (02:30 to 02:45)
            # -------------------------------------------------------------
            if hour == 2 and minute >= 30 and last_render_date != today_str:
                print(f"\n⚙️ [Trigger 02:30 AM] Initiating Phase 2 Video Rendering for date {today_str}...")
                run_script_sync("night_render_pipeline.py", "Phase 2: Night Mega Video Edit & Render")
                last_render_date = today_str

            # Heartbeat print every hour on the hour
            if minute == 0 and now.second < 30:
                print(f"💓 [Scheduler Heartbeat] Current Time: {now.strftime('%I:%M %p')} | Last Hunt: {last_hunt_date} | Last Render: {last_render_date}")

            # Sleep 30 seconds
            time.sleep(30)

        except Exception as e:
            print(f"⚠️ Scheduler loop error: {e}")
            time.sleep(30)

if __name__ == "__main__":
    run_scheduler_loop()

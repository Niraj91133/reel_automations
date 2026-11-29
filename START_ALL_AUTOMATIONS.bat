@echo off
title Multi-Account Reel Automations (6 Channels)
cd /d "%~dp0"
echo ========================================================
echo   MULTI-ACCOUNT 24/7 AUTOMATIONS (6 CHANNELS)
echo   180 REELS/DAY + 120 STORIES/DAY (300 TOTAL/DAY)
echo ========================================================
echo [1/7] Launching Telegram Master Controller...
start "Master Controller" python master_controller.py
echo [2/7] Launching 24x7 Night Master Scheduler (11 PM Hunt / 2:30 AM Edit)...
start "Night Master Scheduler" python master_24x7_scheduler.py
echo [3/7] Launching 6-Channel 30-Reel/Day Scheduled Dispatcher...
start "6-Channel Reel Dispatcher" python run_all_4channels_tomorrow_dispatcher.py
echo [4/7] Launching 6-Channel 20-Story/Day Scheduled Dispatcher...
start "6-Channel Story Dispatcher" python run_all_4channels_story_dispatcher.py
echo [5/7] Launching 6-Channel Queue Auto-Replenisher Daemon...
start "Queue Replenisher" python auto_replenish_daemon.py
echo [6/7] Launching Sentinel AI 24x7 SRE Watchdog Daemon...
start "Sentinel AI Watchdog" python sentinel_daemon.py
echo [7/7] Launching Autopilot Hunting Daemon...
start "Autopilot Daemon" python run_3channel_autopilot.py
echo ========================================================
echo  ALL 7 ENGINES ONLINE!
echo  - Phase 1 (11 PM - 2 AM): Night Mega Hunt & Google Sheet Sync
echo  - Phase 2 (2:30 AM - 6 AM): Night Mega Video Edit & Render
echo  - Phase 3 (7 AM - 10:15 PM): 180 Reels / Day (30 per Channel)
echo  - 120 Stories / Day (20 per Channel across 6 Channels)
echo  - Meta Iron Shield & Cookie Guard Active
echo  - 24x7 Sentinel SRE Watchdog Monitoring & Alerting
echo ========================================================
timeout /t 5

@echo off
title Phase 1: Night Mega Hunting & Google Sheet Sync (11 PM - 2 AM)
cd /d "%~dp0"
echo ========================================================
echo   🌙 PHASE 1: NIGHT MEGA HUNTING & GOOGLE SHEET SYNC
echo   ========================================================
echo   - 4-Step Waterfall (Sheet -> Chats -> Explore Self Hunt)
echo   - Sourcing 35 fresh viral reels per channel
echo   - Cleanly appending & arranging in Google Sheet
echo ========================================================
echo.
python night_hunt_pipeline.py
echo.
pause

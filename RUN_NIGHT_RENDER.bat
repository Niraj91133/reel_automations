@echo off
title Phase 2: Night Mega Video Edit & Render (2:30 AM - 6 AM)
cd /d "%~dp0"
echo ========================================================
echo   ⚙️ PHASE 2: NIGHT MEGA VIDEO EDIT & RENDER
echo   ========================================================
echo   - Reads unposted reels from Google Sheet & Database
echo   - Gemini AI: Viral Hook Pill & Hinglish Caption
echo   - FFmpeg: Watermark removal & Channel Theme Branding
echo   - Pre-bakes all 180 slots (30 per channel) into buffer
echo ========================================================
echo.
python night_render_pipeline.py
echo.
pause

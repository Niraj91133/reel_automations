@echo off
title Night Cloud-Scheduler (Schedule Tomorrow's Reels)
cd /d "%~dp0"
echo ========================================================
echo   NIGHT CLOUD-SCHEDULER - PRE-BAKE TOMORROW'S REELS
echo ========================================================
echo Select Channel to Schedule:
echo 1. Startup Road (@startup_road) - 25 Reels
echo 2. Gudtree (@gudtree_) - 25 Reels
echo 3. Trading Road (@trading_road_) - 25 Reels
echo 4. The Loan Road (@the_loan_road) - 25 Reels
echo 5. Marketing Road (@marketing_road24) - 25 Reels
echo 6. Trending Road (@trending_road) - 25 Reels
echo 7. ALL 6 CHANNELS SEQUENTIALLY (150 Reels Total)
echo.
set /p ch_choice="Enter choice (1-7): "

if "%ch_choice%"=="1" set target=thestartup_street
if "%ch_choice%"=="2" set target=healthy_diet
if "%ch_choice%"=="3" set target=trading_road24
if "%ch_choice%"=="4" set target=theloan_road
if "%ch_choice%"=="5" set target=marketing_road24
if "%ch_choice%"=="6" set target=viral_finds
if "%ch_choice%"=="7" set target=all

if "%target%"=="" (
    echo Invalid choice. Exiting.
    pause
    exit /b
)

if "%target%"=="all" (
    echo Starting Night Cloud-Scheduling for ALL 6 Channels...
    python -c "from prebake_autopilot_channels import prebake_all_4_channels; prebake_all_4_channels(count_per_channel=25)"
) else (
    echo Starting Night Cloud-Scheduling for %target%...
    python -c "from prebake_autopilot_channels import prebake_channel_reels; prebake_channel_reels('%target%', count=25)"
)

pause

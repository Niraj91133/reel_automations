@echo off
title Run Single Channel Automation
cd /d "%~dp0"
echo ========================================================
echo        SELECT CHANNEL TO RUN REEL PIPELINE
echo ========================================================
echo  [1] Startup Road (thestartup_street - @startup_road)
echo  [2] Healthy Diet (healthy_diet - @gudtree_)
echo  [3] Trading Road (trading_road24 - @trading_road_)
echo  [4] The Loan Road (theloan_road - @the_loan_road)
echo  [5] Marketing Road (marketing_road24 - @marketing_road24)
echo  [6] Trending Road (viral_finds - @trending_road)
echo ========================================================
set /p choice="Enter choice (1-6): "

if "%choice%"=="1" set CHANNEL=thestartup_street
if "%choice%"=="2" set CHANNEL=healthy_diet
if "%choice%"=="3" set CHANNEL=trading_road24
if "%choice%"=="4" set CHANNEL=theloan_road
if "%choice%"=="5" set CHANNEL=marketing_road24
if "%choice%"=="6" set CHANNEL=viral_finds

if "%CHANNEL%"=="" (
    echo Invalid choice!
    pause
    exit /b
)

echo.
echo Running pipeline for %CHANNEL% (1 Reel)...
python run_channel.py --channel=%CHANNEL% --limit=1
echo.
pause

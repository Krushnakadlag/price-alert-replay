@echo off
cd /d "%~dp0"
python alert_replay.py --rules rules.csv --quotes quotes.csv
pause

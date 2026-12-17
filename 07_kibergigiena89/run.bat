@echo off
title КиберГигиена 89
cd /d "%~dp0"
python -m pip install -r requirements.txt
python app.py
pause

@echo off
title Щит 152-ФЗ
cd /d "%~dp0"
python -m pip install -r requirements.txt
python app.py
pause

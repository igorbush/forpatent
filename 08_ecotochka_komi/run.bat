@echo off
title ЭкоТочка Коми
cd /d "%~dp0"
python -m pip install -r requirements.txt
python app.py
pause

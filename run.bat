@echo off
title AgriSense - AgroSat Dashboard
cd /d "%~dp0"
echo ===================================================
echo Starting AgriSense / AgroSat Agriculture Dashboard...
echo ===================================================
"C:\Users\rams_\AppData\Local\Python\pythoncore-3.14-64\python.exe" -m streamlit run app.py
pause

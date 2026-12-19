# AgriSense / AgroSat Launch Script
Set-Location -Path $PSScriptRoot
Write-Host "===================================================" -ForegroundColor Green
Write-Host "Starting AgriSense / AgroSat Agriculture Dashboard..." -ForegroundColor Cyan
Write-Host "===================================================" -ForegroundColor Green
& "C:\Users\rams_\AppData\Local\Python\pythoncore-3.14-64\python.exe" -m streamlit run app.py

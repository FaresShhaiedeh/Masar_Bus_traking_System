@echo off
echo ============================================
echo REALISTIC SETUP - Buses with GPS
echo ============================================
echo.
cd c:\Users\Fares\Desktop\edit26.12.2025-main\Buses_BACK_END-main
python manage.py shell < setup_realistic.py
echo.
echo ============================================
pause

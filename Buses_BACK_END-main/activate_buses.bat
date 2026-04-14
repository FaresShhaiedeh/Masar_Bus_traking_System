@echo off
echo ============================================
echo Making all buses active...
echo ============================================
echo.
cd c:\Users\Fares\Desktop\edit26.12.2025-main\Buses_BACK_END-main
python manage.py shell < activate_buses.py
echo.
echo ============================================
pause

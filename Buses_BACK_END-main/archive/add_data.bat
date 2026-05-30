@echo off
echo ============================================
echo Adding simple test data...
echo ============================================
echo.
cd c:\Users\Fares\Desktop\edit26.12.2025-main\Buses_BACK_END-main
python manage.py shell < add_simple_data.py
echo.
echo ============================================
pause

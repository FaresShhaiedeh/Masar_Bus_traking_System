@echo off
echo ============================================
echo COMPLETE SETUP - Creating all data
echo ============================================
echo.
cd c:\Users\Fares\Desktop\edit26.12.2025-main\Buses_BACK_END-main
python manage.py shell < setup_all.py
echo.
echo ============================================
echo Done! Check the output above.
echo ============================================
pause

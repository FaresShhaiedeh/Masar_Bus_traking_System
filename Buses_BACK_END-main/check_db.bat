@echo off
echo ============================================
echo فحص قاعدة البيانات
echo ============================================
echo.
cd c:\Users\Fares\Desktop\edit26.12.2025-main\Buses_BACK_END-main
python manage.py shell < check_database.py
echo.
echo ============================================
pause

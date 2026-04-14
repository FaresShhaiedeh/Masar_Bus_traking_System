@echo off
echo ============================================
echo Starting test data generation...
echo ============================================
cd c:\Users\Fares\Desktop\edit26.12.2025-main\Buses_BACK_END-main
python manage.py shell < generate_test_data.py
echo.
echo ============================================
echo Done! Press any key to close...
pause

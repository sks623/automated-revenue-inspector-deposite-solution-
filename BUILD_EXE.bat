@echo off
setlocal
REM ========================================
REM SKS DEPOSIT SYSTEM - SINGLE EXE BUILD
REM ========================================

echo.
echo ========================================
echo    SKS DEPOSIT SYSTEM - BUILD EXE v2.0
echo ========================================
echo.

if not exist "main_integrated.py" (
    echo ERROR: main_integrated.py not found.
    echo Run this script from the project root folder.
    pause
    exit /b 1
)

echo [1/5] Checking build dependencies...
python -m pip show pyinstaller >nul 2>&1
if errorlevel 1 python -m pip install pyinstaller
python -m pip install -r requirements.txt

echo.
echo [2/5] Cleaning temporary PyInstaller folders...
if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"
if not exist "dist 2.0" mkdir "dist 2.0"

echo.
echo [3/5] Building single EXE...
python -m PyInstaller SKS_Deposit.spec --clean --noconfirm
if errorlevel 1 (
    echo.
    echo BUILD FAILED. Please review the messages above.
    pause
    exit /b 1
)

echo.
echo [4/5] Moving EXE to dist 2.0...
copy /Y "dist\SKS_Deposit_v2.0.exe" "dist 2.0\SKS_Deposit_v2.0.exe" >nul

echo SKS Deposit v2.0 > "dist 2.0\README_RUN.txt"
echo ================= >> "dist 2.0\README_RUN.txt"
echo 1. Double-click SKS_Deposit_v2.0.exe >> "dist 2.0\README_RUN.txt"
echo 2. Google Chrome must be installed. >> "dist 2.0\README_RUN.txt"
echo 3. Internet is needed once on first portal launch for ChromeDriver setup. >> "dist 2.0\README_RUN.txt"
echo 4. No Python installation is required. >> "dist 2.0\README_RUN.txt"
echo 5. If Windows Defender warns, choose More info, then Run anyway. >> "dist 2.0\README_RUN.txt"

echo.
echo [5/5] Done.
echo EXE: dist 2.0\SKS_Deposit_v2.0.exe
echo.
pause

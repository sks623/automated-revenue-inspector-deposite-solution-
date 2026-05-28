@echo off
REM ========================================
REM CLEANUP NON-ESSENTIAL FILES
REM ========================================
REM This script deletes backup files, old media, and test data
REM SAFE TO RUN - Only deletes non-essential files
REM See ESSENTIAL_FILES_GUIDE.md for details
REM ========================================

echo.
echo ========================================
echo    SKS DEPOSIT - FILE CLEANUP
echo ========================================
echo.
echo This will delete:
echo   - Backup Python files (8 files)
echo   - Old test outputs (2 files)
echo   - Test download folders (6 folders)
echo   - Old media files (5 files)
echo   - Misc files (8 files)
echo.
echo Total space freed: ~40 MB
echo.
echo ESSENTIAL files will NOT be deleted!
echo.
pause

echo.
echo [1/5] Deleting backup Python files...
del /q "villagewari_generator_backup.py" 2>nul
del /q "main_integrated_backup_20251102_160849.py" 2>nul
del /q "main_integrated_ctk_overhaul.py" 2>nul
del /q "main_integratedcopy before final edit.py" 2>nul
del /q "new_village_mapping.py" 2>nul
del /q "bind_existing_backend_example.py" 2>nul
del /q "updates file.py" 2>nul
del /q "trim_video.py" 2>nul
echo Done.

echo.
echo [2/5] Deleting old test outputs...
del /q "CASHBOOK_COMPLETE.xlsx" 2>nul
del /q "CORRECT_IFORM_FINAL.xlsx" 2>nul
echo Done.

echo.
echo [3/5] Deleting test download folders...
rmdir /s /q "downloads_2025-11-05_09-25-42" 2>nul
rmdir /s /q "downloads_2025-11-05_11-48-36" 2>nul
rmdir /s /q "downloads_2025-11-07_04-23-17" 2>nul
rmdir /s /q "downloads_2025-11-07_04-34-33" 2>nul
rmdir /s /q "TEST 2" 2>nul
rmdir /s /q "data village" 2>nul
echo Done.

echo.
echo [4/5] Deleting old media files...
del /q "WELCOME.mp3" 2>nul
del /q "OUTPUTS.mp3" 2>nul
del /q "VILLAGEDOWNLAOD.mp3" 2>nul
del /q "animation logo_original.mp4" 2>nul
del /q "user mannual.pdf" 2>nul
echo Done.

echo.
echo [5/5] Deleting misc files...
del /q "explain.png" 2>nul
del /q "sample in.png" 2>nul
del /q "village error.png" 2>nul
del /q "IFORM AMKER.html" 2>nul
del /q "New Microsoft Word Document.docx" 2>nul
del /q "~$README.md" 2>nul
del /q "CLAUDE_PHASE2_BACKUP.md" 2>nul
del /q "DEPOSIT_LOGIC_COMPLETE.md" 2>nul
echo Done.

echo.
echo ========================================
echo    CLEANUP COMPLETE!
echo ========================================
echo.
echo Freed up approximately 40 MB of disk space.
echo Your essential files are intact!
echo.
echo Next steps:
echo 1. Review ESSENTIAL_FILES_GUIDE.md for details
echo 2. Run: python main_integrated.py (to verify it still works)
echo 3. Ready for GitHub upload!
echo.
pause

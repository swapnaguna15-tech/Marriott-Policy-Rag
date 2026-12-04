@echo off
REM Restore the staged demo state: corpus, config, empty index.
setlocal enabledelayedexpansion
chcp 65001 >nul
cd /d "%~dp0"

if exist corpus rmdir /s /q corpus || goto :error
if exist config rmdir /s /q config || goto :error
xcopy /e /i /q /y ".seed\corpus" "corpus" >nul || goto :error
xcopy /e /i /q /y ".seed\config" "config" >nul || goto :error

if exist index rmdir /s /q index || goto :error
mkdir index || goto :error

if exist RESULTS.md del /f /q RESULTS.md

echo ✓ reset — corpus and config restored, index cleared. Run: python -m pytest tests/test_core.py -q
exit /b 0

:error
echo Reset failed. See the error above.
exit /b 1

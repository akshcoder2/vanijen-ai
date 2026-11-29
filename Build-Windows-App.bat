@echo off
cd /d "%~dp0"
py -3.12 -m pip install -r requirements.txt pyinstaller || exit /b 1
py -3.12 release\build_windows.py || exit /b 1
echo App ready in dist\Vanijen AI. Distribute the whole folder, not just the EXE.

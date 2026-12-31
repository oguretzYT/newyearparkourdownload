@echo off
cd /d "%~dp0"

echo [1/3] Checking/installing PyInstaller...
python -m pip install --upgrade pyinstaller
if errorlevel 1 goto fail_pip

echo [2/3] Building compact NewYearParkour.exe...
python -m PyInstaller --noconfirm --clean --onefile --console --name "NewYearParkour" --exclude-module numpy --exclude-module scipy --exclude-module pandas --exclude-module matplotlib --exclude-module PIL --exclude-module unittest --exclude-module pydoc --exclude-module doctest --exclude-module sqlite3 --exclude-module xmlrpc --exclude-module multiprocessing --exclude-module asyncio --exclude-module lib2to3 --paths . --hidden-import config --hidden-import storage --hidden-import yandex_music --hidden-import audio --hidden-import levels --hidden-import entities --hidden-import renderer --hidden-import game main.py
if errorlevel 1 goto fail_game

echo.
echo [3/3] Done! Output: dist\NewYearParkour.exe
pause
exit /b 0

:fail_pip
echo ERROR: Failed to install PyInstaller. Make sure Python is installed and in PATH.
pause
exit /b 1

:fail_game
echo ERROR: Failed to build NewYearParkour.exe.
pause
exit /b 1

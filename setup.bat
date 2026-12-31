@echo off
cd /d "%~dp0"

echo [1/4] Checking/installing PyInstaller...
python -m pip install --upgrade pyinstaller
if errorlevel 1 goto fail_pip

echo [2/4] Building temporary game executable...
python -m PyInstaller --noconfirm --clean --onefile --console --name "NewYearParkour" --exclude-module numpy --exclude-module scipy --exclude-module pandas --exclude-module matplotlib --exclude-module PIL --exclude-module unittest --exclude-module pydoc --exclude-module doctest --exclude-module sqlite3 --exclude-module xmlrpc --exclude-module multiprocessing --exclude-module asyncio --exclude-module lib2to3 --paths . --hidden-import config --hidden-import storage --hidden-import yandex_music --hidden-import audio --hidden-import levels --hidden-import entities --hidden-import renderer --hidden-import game main.py
if errorlevel 1 goto fail_game

echo [3/4] Building single Setup EXE...
set "ISCC="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"

if not defined ISCC goto fallback_py

echo Found Inno Setup: "%ISCC%"
"%ISCC%" installer.iss
if errorlevel 1 goto fail_inno

if not exist "dist" mkdir "dist"
copy /Y "installer_output\NewYearParkour_Setup.exe" "dist\NewYearParkour_Setup.exe" >nul
goto cleanup

:fallback_py
echo Inno Setup not found - building with setup_wizard.py instead.
python -m PyInstaller --noconfirm --clean --onefile --console --name "NewYearParkour_Setup" --exclude-module numpy --exclude-module scipy --exclude-module pandas --exclude-module matplotlib --exclude-module PIL --exclude-module unittest --exclude-module pydoc --exclude-module doctest --exclude-module sqlite3 --exclude-module xmlrpc --exclude-module multiprocessing --exclude-module asyncio --exclude-module lib2to3 --add-data "dist\NewYearParkour.exe;." setup_wizard.py
if errorlevel 1 goto fail_setup

:cleanup
echo [4/4] Cleaning up extra files...
if exist "dist\NewYearParkour.exe" del /F /Q "dist\NewYearParkour.exe"
if exist "build" rmdir /S /Q "build"
if exist "installer_output" rmdir /S /Q "installer_output"
if exist "NewYearParkour.spec" del /F /Q "NewYearParkour.spec"
if exist "NewYearParkour_Setup.spec" del /F /Q "NewYearParkour_Setup.spec"

echo.
echo DONE! Only one file left: dist\NewYearParkour_Setup.exe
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

:fail_inno
echo ERROR: Inno Setup build failed. Check the messages above.
pause
exit /b 1

:fail_setup
echo ERROR: Failed to build NewYearParkour_Setup.exe.
pause
exit /b 1

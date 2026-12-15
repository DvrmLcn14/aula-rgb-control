@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PY="
if exist "%LOCALAPPDATA%\Programs\Python\Launcher\py.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Launcher\py.exe"
if not defined PY for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python*") do if exist "%%D\python.exe" set "PY=%%D\python.exe"
if not defined PY where py >nul 2>nul && set "PY=py"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY goto :no_python
echo Python bulundu: %PY%
"%PY%" tus_isigi.py
if errorlevel 1 (
  echo.
  echo Uygulama bir hatayla kapandi. Yukaridaki hata metnini/fotografini gonder.
  echo Hata gunlugu: hata_gunlugu.txt
)
pause
goto :eof
:no_python
echo.
echo Python bulunamadi. Bu bilgisayara once Python kurman gerekiyor:
echo   https://www.python.org/downloads/
echo Kurulumda "Add python.exe to PATH" secenegini isaretle, sonra tekrar dene.
pause

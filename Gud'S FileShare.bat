@echo off
setlocal EnableExtensions
title Gud's File Share
cd /d "%~dp0"
set "APP=%~dp0share.py"
set "GUD_BAT=1"

if not exist "%APP%" (
  echo.
  echo   share.py nahi mili. Is file ko share.py ke saath ek hi folder me rakho.
  echo.
  pause
  exit /b 1
)

:start
call :findpy
if not defined PY goto nopy

:run
cls
echo.
echo   Gud's File Share shuru ho raha hai...
%PY% "%APP%"
if errorlevel 1 goto problem
exit /b 0

:nopy
cls
echo.
echo   Is PC par Python nahi mila. Ye app chalane ke liye Python chahiye (free hai).
echo.
choice /c YN /n /m "  Abhi install karein? (Y = haan, N = nahi): "
if errorlevel 2 exit /b 1
call :installpy
goto start

:problem
echo.
echo   -------------------------------------------------
echo   Kuch gadbad hui. Kya karna hai?
echo     1  Dobara try karo
echo     2  Phone par page nahi khul raha (Firewall fix)
echo     3  Python install ya repair karo
echo     4  Desktop shortcut banao (logo ke saath)
echo     5  Band karo
echo   -------------------------------------------------
choice /c 12345 /n /m "  Number dabao: "
if errorlevel 5 exit /b 1
if errorlevel 4 goto mkshort
if errorlevel 3 goto repair
if errorlevel 2 goto fixfw
goto start

:fixfw
echo.
echo   Windows permission poochhega, "Yes" dabao...
%PY% "%APP%" --fix-admin
goto problem

:mkshort
%PY% "%APP%" --shortcut
goto problem

:repair
call :installpy
goto start

:findpy
set "PY="
where py >nul 2>nul
if not errorlevel 1 (
  py -3 -c "import sys;sys.exit(0 if sys.version_info>=(3,7) else 1)" >nul 2>nul
  if not errorlevel 1 set "PY=py -3"
)
if defined PY exit /b 0
where python >nul 2>nul
if not errorlevel 1 (
  python -c "import sys;sys.exit(0 if sys.version_info>=(3,7) else 1)" >nul 2>nul
  if not errorlevel 1 set "PY=python"
)
if defined PY exit /b 0
for /d %%D in ("%LocalAppData%\Programs\Python\Python3*" "%ProgramFiles%\Python3*") do (
  if exist "%%~D\python.exe" "%%~D\python.exe" -c "import sys;sys.exit(0 if sys.version_info>=(3,7) else 1)" >nul 2>nul && set PY="%%~D\python.exe"
)
exit /b 0

:installpy
echo.
echo   Python install ho raha hai, thoda wait karo (internet chahiye)...
echo.
where winget >nul 2>nul
if not errorlevel 1 (
  winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements
  call :findpy
  if defined PY exit /b 0
)
set "ARCH=amd64"
if /i "%PROCESSOR_ARCHITECTURE%"=="ARM64" set "ARCH=arm64"
if /i "%PROCESSOR_ARCHITECTURE%"=="x86" if not defined PROCESSOR_ARCHITEW6432 set "ARCH=win32"
set "FILE=python-3.12.8-%ARCH%.exe"
if "%ARCH%"=="win32" set "FILE=python-3.12.8.exe"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -UseBasicParsing 'https://www.python.org/ftp/python/3.12.8/%FILE%' -OutFile '%TEMP%\gud_py.exe'"
if not exist "%TEMP%\gud_py.exe" (
  echo.
  echo   Download nahi ho paya. Internet check karo, ya python.org se Python khud install karo.
  pause
  exit /b 1
)
"%TEMP%\gud_py.exe" /passive InstallAllUsers=0 PrependPath=1 Include_launcher=1 Include_test=0
del "%TEMP%\gud_py.exe" >nul 2>nul
call :findpy
exit /b 0

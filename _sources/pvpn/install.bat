@echo off
rem Installs the pvpn command for the current user (Windows).
rem Afterwards you can type:  pvpn guest servers   /   pvpn connect NL
setlocal
where python >nul 2>nul || (echo Python 3.8+ not found on PATH. & exit /b 1)

python -m pip install --user "%~dp0" || python -m pip install "%~dp0" || exit /b 1

rem User-site scripts dir, e.g. %APPDATA%\Python\Python311\Scripts
for /f "delims=" %%i in ('python -c "import sys,os;print(os.path.join(os.path.expanduser('~'),'AppData','Roaming','Python','Python%d%d'%%(sys.version_info[0],sys.version_info[1]),'Scripts'))"') do set "SCRIPTS=%%i"

echo %PATH% | find /i "%SCRIPTS%" >nul || (
  echo Adding %SCRIPTS% to your user PATH...
  setx PATH "%PATH%;%SCRIPTS%" >nul
)

if exist "%SCRIPTS%\pvpn.exe" (
  "%SCRIPTS%\pvpn.exe" --version
  echo Enrolling a credentialless guest session (no account needed)...
  "%SCRIPTS%\pvpn.exe" guest login || echo Could not enroll now - 'pvpn connect' will enroll automatically on first use.
  echo.
  echo Installed. In a new terminal, try: pvpn servers  /  pvpn connect NL
) else (
  echo Could not find pvpn.exe under %SCRIPTS% - check 'python -m pip show -f pvpn'.
  exit /b 1
)
endlocal

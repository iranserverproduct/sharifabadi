@echo off
setlocal
set "deps=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies"
set "NODE_PATH=%deps%\node\node_modules"
if /i "%~1"=="--check" goto check
"%deps%\node\bin\node.exe" "%~dp0manual-browser.cjs" "%deps%\python\python.exe" "%~1"
exit /b %errorlevel%
:check
"%deps%\node\bin\node.exe" -e "require('playwright-core')"
if errorlevel 1 exit /b 1
"%deps%\node\bin\node.exe" --check "%~dp0manual-browser.cjs"
if errorlevel 1 exit /b 1
"%deps%\python\python.exe" -m py_compile "%~dp0manual_run.py"
exit /b %errorlevel%

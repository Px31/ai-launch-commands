@echo off
rem Strata — global launcher for local LLMs.
rem Routes `strata serve` to the bundle that knows the model:
rem   bare `strata serve` or a deepseek41 config -> the DeepSeek stack (F:\Strata\dsv41-stack)
rem   strata serve --profile <other config>      -> the current Strata terminal bundle
rem   strata serve --plan / other commands       -> the current Strata terminal CLI
rem The routing logic lives in strata_dispatch.py beside this file.
rem Install: keep both files on PATH (e.g. %USERPROFILE%\.local\bin). Source: Px31/ai-launch-commands.
setlocal
set "PYTHONUTF8=1"
set "PYTHONNOUSERSITE=1"
set "PYTHONHOME="
set "PYTHONPATH="
set "HERE=%~dp0"
set "PY="
if exist "%LOCALAPPDATA%\Strata\terminal\current\python\python.exe" set "PY=%LOCALAPPDATA%\Strata\terminal\current\python\python.exe"
if not defined PY if exist "F:\Strata\dsv41-stack\python\python.exe" set "PY=F:\Strata\dsv41-stack\python\python.exe"
if not defined PY (
    py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
    if not errorlevel 1 set "PY=py -3"
)
if not defined PY (
    python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
    if not errorlevel 1 set "PY=python"
)
if not defined PY (
    echo strata: no usable Python found. 1>&2
    echo.       Install the Strata terminal or set one up in F:\Strata\dsv41-stack\python\. 1>&2
    exit /b 5
)
%PY% "%HERE%strata_dispatch.py" %*
exit /b %errorlevel%
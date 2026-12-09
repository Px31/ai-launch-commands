@echo off
title Strata :: qwen4-abliterated (Qwen4-35B-A3B)
echo.
echo  Launching Qwen4-35B-A3B abliterated...
echo  Profile: %LOCALAPPDATA%\Strata\install\strata-qwen4-35b-a3b-custom-qwen4-abliterated.json
echo  Server:  http://localhost:8080
echo.
strata serve --profile "%LOCALAPPDATA%\Strata\install\strata-qwen4-35b-a3b-custom-qwen4-abliterated.json" --open
if errorlevel 1 (
    echo.
    echo  [!] strata serve exited with an error - see the log above.
    pause
)
@echo off
title Strata :: deepseek-v4.1-flash (DeepSeek-V4.1-Flash UD-IQ1_M)
echo.
echo  Launching DeepSeek-V4.1-Flash-1214 UD-IQ1_M...
echo  Profile: %LOCALAPPDATA%\Strata\install\strata-deepseek-v4.1-flash-ud-iq1_m.json
echo  Server:  http://localhost:8956
echo.
strata serve --profile "%LOCALAPPDATA%\Strata\install\strata-deepseek-v4.1-flash-ud-iq1_m.json" --open
if errorlevel 1 (
    echo.
    echo  [!] strata serve exited with an error - see the log above.
    pause
)
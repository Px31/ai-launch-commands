@echo off
title Strata :: muse-glimmer (Muse Glimmer 1.5-30B)
echo.
echo  Launching Muse Glimmer 1.5 Uncensored 30B...
echo  Profile: %LOCALAPPDATA%\Strata\install\strata-muse-glimmer-custom-uncensored-30b.json
echo  Server:  http://localhost:8957
echo.
strata serve --profile "%LOCALAPPDATA%\Strata\install\strata-muse-glimmer-custom-uncensored-30b.json" --open
if errorlevel 1 (
    echo.
    echo  [!] strata serve exited with an error - see the log above.
    pause
)
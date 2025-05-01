@echo off
SETLOCAL EnableDelayedExpansion
cls

REM Set spinner animation characters
SET "spinner=\|/-"
SET "spinnerIndex=0"

REM Function to display spinner
:displaySpinner
SET /A "spinnerIndex+=1"
IF !spinnerIndex! GEQ 4 SET "spinnerIndex=0"
<NUL SET /P "=!spinner:~%spinnerIndex%,1! Working... \r"
exit /b

REM Set paths relative to batch file location
SET "SCRIPT_DIR=%~dp0"
SET "DEPLOY_SCRIPT=%SCRIPT_DIR%deploy-JPCtools-AI.ps1"
SET "CONFIG_SCRIPT=%SCRIPT_DIR%config-JPCtools-AI.ps1"
SET "LOG_FILE=%SCRIPT_DIR%deploy.log"
SET "ERROR_LOG=%SCRIPT_DIR%error.log"
SET "LOCK_FILE=%SCRIPT_DIR%deploy.lock"
SET "DEPLOYMENT_SUCCESS=0"

REM Check for stale lock file (older than 1 hour)
FOR /F "tokens=*" %%i IN ('dir /b /a-d "%LOCK_FILE%" 2^>nul') DO (
    FOR /F "tokens=1,2" %%a IN ('powershell -command "(Get-Item '%LOCK_FILE%').LastWriteTime -lt (Get-Date).AddHours(-1)"') DO (
        IF "%%a"=="True" (
            echo [INFO] Removing stale lock file...
            del "%LOCK_FILE%" 2>nul
        )
    )
)

REM Display header with animation
cls
echo ========================================
echo    PyRevit Tools Deployment Process
echo ========================================
echo.
echo [INFO] Checking environment...
FOR /L %%A IN (1,1,5) DO (
    call :displaySpinner
    timeout /t 1 /nobreak >nul
)

REM Check if another instance is running
IF EXIST "%LOCK_FILE%" (
    echo [ERROR] Another deployment is in progress.
    echo If no other deployment is running, delete: %LOCK_FILE%
    echo Press any key to exit...
    pause > NUL
    exit /b 1
)

REM Create lock file with process ID for tracking
echo %date% %time% - PID: %RANDOM% > "%LOCK_FILE%"

REM Add cleanup on script exit
goto :main
:cleanup
    if exist "%LOCK_FILE%" del "%LOCK_FILE%"
    exit /b %1

:main
echo [INFO] Step 1/3: Initializing deployment...
echo [▓▓▓▓░░░░░░░░░░░░░░░░] 20%%
echo.
echo Current Task: Preparing deployment environment
FOR /L %%A IN (1,1,3) DO (
    call :displaySpinner
    timeout /t 1 /nobreak >nul
)

REM Clear error log and setup logging
type nul > "%ERROR_LOG%"
(
    echo ===================================== 
    echo Deployment process started at %date% %time%
    echo System: %COMPUTERNAME%
    echo User: %USERNAME%
    echo Script Directory: %SCRIPT_DIR%
    echo =====================================
) >> "%LOG_FILE%"

REM Execute deployment script
cls
echo ========================================
echo    PyRevit Tools Deployment Process
echo ========================================
echo.
echo [INFO] Step 2/3: Running deployment script...
echo [▓▓▓▓▓▓▓▓░░░░░░░░░░░░] 40%%
echo.
echo Current Task: Installing PyRevit components
FOR /L %%A IN (1,1,5) DO (
    call :displaySpinner
    timeout /t 1 /nobreak >nul
)

powershell -NoProfile -ExecutionPolicy Bypass -File "%DEPLOY_SCRIPT%" 2>> "%ERROR_LOG%"
SET DEPLOY_EXIT=!ERRORLEVEL!

IF !DEPLOY_EXIT! NEQ 0 (
    cls
    echo ========================================
    echo    PyRevit Tools Deployment Process
    echo ========================================
    echo.
    echo [ERROR] Deployment script failed
    echo [▓▓▓▓▓▓▓▓░░░░░░░░░░░░] 40%% - ERROR
    echo.
    type "%ERROR_LOG%"
    call :cleanup !DEPLOY_EXIT!
)

REM Execute configuration script
cls
echo ========================================
echo    PyRevit Tools Deployment Process
echo ========================================
echo.
echo [INFO] Step 3/3: Running configuration script...
echo [▓▓▓▓▓▓▓▓▓▓▓▓░░░░░░░░] 60%%
echo.
echo Current Task: Configuring PyRevit settings
FOR /L %%A IN (1,1,5) DO (
    call :displaySpinner
    timeout /t 1 /nobreak >nul
)

powershell -NoProfile -ExecutionPolicy Bypass -File "%CONFIG_SCRIPT%" 2>> "%ERROR_LOG%"
SET CONFIG_EXIT=!ERRORLEVEL!

IF !CONFIG_EXIT! NEQ 0 (
    cls
    echo ========================================
    echo    PyRevit Tools Deployment Process
    echo ========================================
    echo.
    echo [ERROR] Configuration script failed
    echo [▓▓▓▓▓▓▓▓▓▓▓▓░░░░░░░░] 60%% - ERROR
    echo.
    type "%ERROR_LOG%"
    call :cleanup !CONFIG_EXIT!
)

REM Success display
cls
echo ========================================
echo    PyRevit Tools Deployment Process
echo ========================================
echo.
echo [SUCCESS] Deployment completed successfully
echo [▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓] 100%%
echo.
echo Details saved to: %LOG_FILE%

call :cleanup 0
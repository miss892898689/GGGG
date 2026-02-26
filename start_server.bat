@echo off
echo Starting Stock Trading Tool Server...
cd backend

:: Check if dist exists, if not warn user
if not exist "dist" (
    echo [WARNING] 'dist' folder not found in backend. 
    echo Please run 'npm run build' in frontend folder and copy dist to backend.
    echo.
)

:: Set execution policy for current process just in case
powershell -Command "Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass"

:: Run server
python server.py

pause

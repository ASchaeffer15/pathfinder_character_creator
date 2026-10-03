@echo off
setlocal
cd /d "%~dp0\.."
echo ========================================================
echo   Building Pathfinder 2e Windows Native Executables
echo ========================================================

set CSC="C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if not exist %CSC% (
    echo [ERROR] Microsoft .NET C# compiler not found at %CSC%
    pause
    exit /b 1
)

echo [*] Regenerating custom app.ico...
if exist scripts\make_ico.py (
    python scripts\make_ico.py
)

echo [*] Compiling Install_Prerequisites.exe...
%CSC% /nologo /optimize+ /target:winexe /win32icon:installer\app.ico /r:System.dll /r:System.Windows.Forms.dll /r:System.Drawing.dll /r:System.Core.dll /out:Install_Prerequisites.exe installer\Setup_Prerequisites.cs
if %errorlevel% neq 0 (
    echo [ERROR] Failed to compile Install_Prerequisites.exe
    pause
    exit /b %errorlevel%
)

echo [*] Compiling Launch_Pathfinder.exe...
%CSC% /nologo /optimize+ /target:winexe /win32icon:installer\app.ico /r:System.dll /r:System.Windows.Forms.dll /r:System.Drawing.dll /r:System.Core.dll /out:Launch_Pathfinder.exe installer\Launch_Pathfinder.cs
if %errorlevel% neq 0 (
    echo [ERROR] Failed to compile Launch_Pathfinder.exe
    pause
    exit /b %errorlevel%
)

echo.
echo ========================================================
echo   Compilation Successful!
echo   - Install_Prerequisites.exe
echo   - Launch_Pathfinder.exe
echo ========================================================
echo.
pause

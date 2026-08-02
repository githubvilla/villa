@echo off
REM 用法: run_batch.bat C:\path\input C:\path\output
REM 假定 exe 位于同级 dist\batch_remove_windows.exe
set EXE=%~dp0dist\batch_remove_windows.exe
if not exist "%EXE%" (
  echo Error: %EXE% not found. Build the exe first.
  pause
  exit /b 1
)
if "%~1"=="" (
  echo Usage: run_batch.bat input_dir output_dir
  pause
  exit /b 1
)
"%EXE%" "%~1" "%~2"
pause

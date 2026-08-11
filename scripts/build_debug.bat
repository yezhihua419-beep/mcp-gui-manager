@echo off
setlocal
cd /d "%~dp0.."
echo [debug] building MCP-GUI-Manager-debug.exe ...
if exist ".venv\Scripts\python.exe" (
  set "PY=.venv\Scripts\python.exe"
) else (
  set "PY=python"
)
"%PY%" -m PyInstaller --noconfirm --clean --console --onefile --name MCP-GUI-Manager-debug ^
  --add-data "template/templates.json;template" ^
  --add-data "ui/theme_linear.json;ui" ^
  --add-data "ui/theme_raycast.json;ui" ^
  --add-data "ui/theme_cursor.json;ui" ^
  --add-data "ui/theme_vercel.json;ui" ^
  --add-data "ui/theme_warp.json;ui" ^
  --add-data "ui/theme_supabase.json;ui" ^
  --add-data "ui/theme_claude.json;ui" ^
  main.py
if errorlevel 1 (
  echo [debug] FAILED
  exit /b 1
)
echo done: dist\MCP-GUI-Manager-debug.exe
endlocal

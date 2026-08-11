@echo off
setlocal
cd /d "%~dp0.."
echo [release] building MCP-GUI-Manager.exe ...
if exist ".venv\Scripts\python.exe" (
  set "PY=.venv\Scripts\python.exe"
) else (
  set "PY=python"
)
"%PY%" -m PyInstaller --noconfirm --clean --windowed --onefile --name MCP-GUI-Manager ^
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
  echo [release] FAILED
  exit /b 1
)
echo done: dist\MCP-GUI-Manager.exe
endlocal

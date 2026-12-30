@echo off
where py >nul 2>nul
if not errorlevel 1 (
  py -3 "%~dp0mcp_server.py"
  exit /b
)
python "%~dp0mcp_server.py"

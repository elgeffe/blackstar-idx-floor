: << "::CMDLITERAL"
@echo off
where py >nul 2>nul
if not errorlevel 1 (
  py -3 "%~dp0mcp_server.py"
  exit /b
)
python "%~dp0mcp_server.py"
exit /b
::CMDLITERAL
# The lines above are for Windows, the one below for macOS and Linux.
exec python3 "$(dirname "$0")/mcp_server.py"

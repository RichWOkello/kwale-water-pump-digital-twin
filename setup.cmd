@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  where uv >nul 2>nul
  if errorlevel 1 (
    py -3.12 -m venv .venv
    if errorlevel 1 python -m venv .venv
  ) else (
    set "UV_CACHE_DIR=%CD%\.uv-cache"
    set "UV_PYTHON_INSTALL_DIR=%CD%\.uv-python"
    uv venv .venv --python 3.12
  )
)
if not exist ".venv\Scripts\python.exe" exit /b 1
where uv >nul 2>nul
if errorlevel 1 (
  .venv\Scripts\python.exe -m pip install -r requirements-dev.txt
) else (
  set "UV_CACHE_DIR=%CD%\.uv-cache"
  uv pip install --python .venv\Scripts\python.exe -r requirements-dev.txt
)
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe run_analysis.py

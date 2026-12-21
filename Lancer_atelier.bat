@echo off
rem Double-clic : ouvre l atelier de construction (Python 3.10+ requis)
cd /d "%~dp0"
python -m pip install -q -r requirements.txt
python -m mcbuild app
pause

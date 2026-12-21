#!/bin/sh
# Ouvre l atelier de construction (macOS / Linux)
cd "$(dirname "$0")"
python3 -m pip install -q -r requirements.txt
python3 -m mcbuild app

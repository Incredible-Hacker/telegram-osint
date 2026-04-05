#!/bin/bash
# Telegram OSINT Monitor Runner
# Ensures dependencies are loaded and the tool starts with the correct Python interpreter

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

if [ ! -d "venv" ]; then
    echo "[!] Error: 'venv' directory not found. Please set up the project first."
    exit 1
fi

./venv/bin/python3 telegram_monitor.py

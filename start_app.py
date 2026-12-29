#!/usr/bin/env python3
"""Start the Stock & ETF Risk Lab dashboard on http://localhost:8501."""

import subprocess
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent / "ui" / "stocks_app.py"

if __name__ == "__main__":
    sys.exit(subprocess.call([sys.executable, "-m", "streamlit", "run", str(APP), *sys.argv[1:]]))

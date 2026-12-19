"""Ensure skills/orca-link is on sys.path under `unittest discover -s tests`."""
from pathlib import Path
import sys

SKILL_DIR = Path(__file__).resolve().parents[1] / "skills" / "orca-link"
if str(SKILL_DIR) not in sys.path:
    sys.path.insert(0, str(SKILL_DIR))

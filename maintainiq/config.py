import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()
PACKAGE = Path(__file__).resolve().parent
HOME = Path(os.getenv("MAINTAINIQ_HOME", ".local")).resolve()
MANUALS = PACKAGE.parent / "data" / "manuals"
DB = HOME / "catalog.sqlite"
LOG = HOME / "review.sqlite"
MODEL = os.getenv("MAINTAINIQ_MODEL", "") or "extractive"
TIMEOUT = float(os.getenv("MAINTAINIQ_TIMEOUT", "25"))

"""Load local settings before database and authentication modules read them."""

import os
from pathlib import Path

from dotenv import load_dotenv

if not (os.getenv("PAGEWISE_TEST") or os.getenv("BOTWEB_TEST")):
    load_dotenv(
        Path(__file__).resolve().parents[1] / ".env", override=False, interpolate=False
    )

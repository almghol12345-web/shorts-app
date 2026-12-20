"""Fetches only the country outlines (data/maps/saudi.json) without the slow road and place
lookups of fetch_map.py. Run through fetch-data.yml with script=fetch_countries.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import fetch_map  # noqa: E402

if __name__ == "__main__":
    fetch_map.saudi()

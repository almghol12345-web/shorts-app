"""Fetches the world's land outline (Natural Earth 1:110m, public domain) as data/maps/world.json,
for globe shots. Run through fetch-data.yml with script=fetch_world.py."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import fetch_map  # noqa: E402

if __name__ == "__main__":
    url = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_land.geojson"
    data = json.loads(fetch_map.get(url))
    (fetch_map.OUT / "world.json").write_text(json.dumps({"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {}, "geometry": f["geometry"]} for f in data["features"]]},
        separators=(",", ":")))
    print(f"[fetch] land polygons: {len(data['features'])}")

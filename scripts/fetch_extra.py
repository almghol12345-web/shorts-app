"""Extra free map data (runs on GitHub Actions): Riyadh Metro lines and stations from OpenStreetMap,
and the Rub' al Khali outline from Natural Earth. Writes output/data/metro.json and regions.json."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fetch_map import OUT, get  # noqa: E402

import urllib.parse  # noqa: E402


def overpass(q: str) -> dict:
    for host in ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"):
        try:
            return json.loads(get(host, urllib.parse.urlencode({"data": q}).encode()))
        except Exception as exc:  # noqa: BLE001
            print(f"[fetch] {host}: {exc}")
    raise RuntimeError("overpass")


def metro() -> None:
    data = overpass("""[out:json][timeout:170];
relation["route"="subway"](24.40,46.35,25.15,47.15);
out geom;
node["railway"="station"]["station"="subway"](24.40,46.35,25.15,47.15);
out;""")
    lines, stations = [], []
    for e in data["elements"]:
        if e["type"] == "relation":
            ways = [[[round(p["lon"], 5), round(p["lat"], 5)] for p in m["geometry"]]
                    for m in e.get("members", []) if m.get("type") == "way" and m.get("geometry")
                    and m.get("role", "") in ("", "forward", "backward")]
            t = e.get("tags", {})
            lines.append({"ref": t.get("ref", ""), "name": t.get("name:ar") or t.get("name", ""),
                          "name_en": t.get("name:en", ""), "colour": t.get("colour", ""), "ways": ways})
        elif e["type"] == "node":
            t = e.get("tags", {})
            stations.append({"name": t.get("name:ar") or t.get("name", ""), "lon": e["lon"], "lat": e["lat"]})
    (OUT / "metro.json").write_text(json.dumps({"lines": lines, "stations": stations}, ensure_ascii=False))
    print(f"[fetch] metro: {len(lines)} routes {[l['ref'] + ' ' + l['colour'] for l in lines]}, {len(stations)} stations")


def regions() -> None:
    url = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
           "ne_10m_geography_regions_polys.geojson")
    data = json.loads(get(url))
    keep = [f for f in data["features"] if "rub" in str(f["properties"].get("name", "")).lower()
            or "nafud" in str(f["properties"].get("name", "")).lower()
            or "dahna" in str(f["properties"].get("name", "")).lower()]
    (OUT / "regions.json").write_text(json.dumps({"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"name": f["properties"].get("name")}, "geometry": f["geometry"]}
        for f in keep]}, separators=(",", ":")))
    print(f"[fetch] regions: {[f['properties'].get('name') for f in keep]}")


if __name__ == "__main__":
    for step in (metro, regions):
        try:
            step()
        except Exception as exc:  # noqa: BLE001
            print(f"[fetch] {step.__name__} failed: {exc}")

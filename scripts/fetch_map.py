"""Fetch free map data for the map-style Shorts (runs on GitHub Actions, which has internet).

Writes output/data/:
  riyadh_roads.json   major roads of Riyadh from OpenStreetMap (ODbL, credit "OpenStreetMap")
  places.json         coordinates of named places found by OpenStreetMap search
  saudi.json          the outline of Saudi Arabia from Natural Earth (public domain)
  *.ttf               Arabic fonts from Google Fonts (OFL)
"""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

OUT = Path("output/data")
OUT.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "shorts-app-map/1.0 (github.com/almghol12345-web/shorts-app)"}


def get(url: str, data: bytes | None = None, timeout: int = 180) -> bytes:
    req = urllib.request.Request(url, data=data, headers=UA)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as exc:  # noqa: BLE001
            print(f"[fetch] {url[:60]} attempt {attempt + 1}: {exc}")
            time.sleep(10 * (attempt + 1))
    raise RuntimeError(url)


def roads() -> None:
    q = """[out:json][timeout:170];
way["highway"~"^(motorway|trunk|primary|secondary|motorway_link|trunk_link)$"](24.40,46.35,25.15,47.15);
out geom;"""
    for host in ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"):
        try:
            raw = get(host, urllib.parse.urlencode({"data": q}).encode())
            break
        except RuntimeError:
            continue
    els = json.loads(raw)["elements"]
    out = []
    for e in els:
        g = e.get("geometry")
        if not g:
            continue
        out.append({"k": e["tags"].get("highway", ""), "n": e["tags"].get("name:ar") or e["tags"].get("name", ""),
                    "p": [[round(p["lon"], 5), round(p["lat"], 5)] for p in g]})
    (OUT / "riyadh_roads.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    print(f"[fetch] roads: {len(out)} ways")


PLACES = ["Boulevard Riyadh City", "Boulevard World", "Via Riyadh", "Riyadh Zoo", "Kingdom Centre Riyadh",
          "Al Faisaliah Tower", "King Fahd International Stadium", "King Khalid International Airport"]


def places() -> None:
    found = {}
    for name in PLACES:
        url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(
            {"q": name, "format": "json", "limit": 3, "countrycodes": "sa", "accept-language": "ar"})
        try:
            res = json.loads(get(url, timeout=60))
        except RuntimeError:
            res = []
        found[name] = [{"lat": float(r["lat"]), "lon": float(r["lon"]), "name": r.get("display_name", ""),
                        "type": r.get("type", "")} for r in res]
        print(f"[fetch] {name}: {found[name][:1]}")
        time.sleep(1.5)
    (OUT / "places.json").write_text(json.dumps(found, ensure_ascii=False, indent=1))


def saudi() -> None:
    url = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_0_countries.geojson"
    data = json.loads(get(url))
    keep = {"SAU", "YEM", "OMN", "ARE", "QAT", "BHR", "KWT", "IRQ", "JOR", "EGY", "ISR", "PSX", "SYR", "IRN",
            "SDN", "ERI",
            # the rest of the land inside the region frame, so no land shows as sea (Red Sea, 20 Dec)
            "ETH", "DJI", "SOM", "SOL", "SSD", "LBY", "TCD", "KEN", "UGA", "CAF", "LBN", "TUR", "CYP",
            "PAK", "AFG", "TKM", "AZE", "ARM", "GEO", "UZB"}
    feats = [f for f in data["features"] if f["properties"].get("ADM0_A3") in keep]
    (OUT / "saudi.json").write_text(json.dumps({"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"a3": f["properties"]["ADM0_A3"]}, "geometry": f["geometry"]}
        for f in feats]}, separators=(",", ":")))
    print(f"[fetch] countries: {len(feats)}")


FONTS = {"ArefRuqaa-Regular.ttf": "ofl/arefruqaa/ArefRuqaa-Regular.ttf",
         "ArefRuqaa-Bold.ttf": "ofl/arefruqaa/ArefRuqaa-Bold.ttf",
         "ReemKufi.ttf": "ofl/reemkufi/ReemKufi%5Bwght%5D.ttf",
         "Changa.ttf": "ofl/changa/Changa%5Bwght%5D.ttf"}


def fonts() -> None:
    for name, path in FONTS.items():
        try:
            (OUT / name).write_bytes(get("https://raw.githubusercontent.com/google/fonts/main/" + path, timeout=60))
            print(f"[fetch] font {name}")
        except RuntimeError:
            print(f"[fetch] font {name} missing")


if __name__ == "__main__":
    for step in (fonts, saudi, places, roads):
        try:
            step()
        except Exception as exc:  # noqa: BLE001
            print(f"[fetch] {step.__name__} failed: {exc}")

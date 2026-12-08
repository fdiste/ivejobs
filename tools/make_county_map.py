"""One-time helper: build the Michigan county map outlines used by the site's "Openings by county" tab.

Reads the US Census Bureau's cartographic boundary file for counties (1:5,000,000, clipped to the shoreline):
  https://www2.census.gov/geo/tiger/GENZ2023/shp/cb_2023_us_county_5m.zip
and writes data/mi_county_paths.json: an SVG viewBox and one simplified SVG path per county.

Usage:  py -m pip install pyshp
        py tools/make_county_map.py path/to/cb_2023_us_county_5m.zip
Only needs re-running if county boundaries change (they essentially never do).
"""
import io
import json
import math
import sys
import zipfile
from pathlib import Path

import shapefile  # pyshp

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ivejobs.geo import MI_COUNTIES  # noqa: E402
from ivejobs.paths import DATA_DIR  # noqa: E402

WIDTH = 600          # viewBox width; height follows from the state's shape
TOLERANCE = 0.6      # simplification tolerance in viewBox units (~0.1% of the width)
MIN_RING_AREA = 1.5  # drop islands smaller than this many square viewBox units


def read_shapes(zip_path):
    z = zipfile.ZipFile(zip_path)
    name = next(n[:-4] for n in z.namelist() if n.endswith(".shp"))
    r = shapefile.Reader(shp=io.BytesIO(z.read(name + ".shp")), shx=io.BytesIO(z.read(name + ".shx")),
                         dbf=io.BytesIO(z.read(name + ".dbf")))
    for sr in r.iterShapeRecords():
        if sr.record["STATEFP"] == "26":  # Michigan
            yield sr.record["NAME"], sr.shape


def rings(shape):
    parts = list(shape.parts) + [len(shape.points)]
    return [shape.points[parts[i]:parts[i + 1]] for i in range(len(parts) - 1)]


def simplify(pts, tol):
    """Douglas-Peucker line simplification."""
    if len(pts) < 3:
        return pts
    (x1, y1), (x2, y2) = pts[0], pts[-1]
    dx, dy = x2 - x1, y2 - y1
    norm = math.hypot(dx, dy) or 1e-9
    i_max, d_max = 0, -1.0
    for i in range(1, len(pts) - 1):
        x, y = pts[i]
        d = abs(dy * x - dx * y + x2 * y1 - y2 * x1) / norm if (dx or dy) else math.hypot(x - x1, y - y1)
        if d > d_max:
            i_max, d_max = i, d
    if d_max <= tol:
        return [pts[0], pts[-1]]
    return simplify(pts[:i_max + 1], tol)[:-1] + simplify(pts[i_max:], tol)


def area(pts):
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]))) / 2


def main(zip_path):
    shapes = dict(read_shapes(zip_path))
    missing = set(MI_COUNTIES) - set(shapes)
    if missing:
        raise SystemExit(f"county names not found in the boundary file: {sorted(missing)}")
    all_pts = [p for s in shapes.values() for p in s.points]
    lon0, lon1 = min(p[0] for p in all_pts), max(p[0] for p in all_pts)
    lat0, lat1 = min(p[1] for p in all_pts), max(p[1] for p in all_pts)
    kx = math.cos(math.radians((lat0 + lat1) / 2))  # equirectangular, scaled at the state's middle latitude
    scale = WIDTH / ((lon1 - lon0) * kx)
    height = math.ceil((lat1 - lat0) * scale)

    def proj(lon, lat):
        return ((lon - lon0) * kx * scale, (lat1 - lat) * scale)

    out = {}
    for name in MI_COUNTIES:
        d = []
        for ring in rings(shapes[name]):
            pts = simplify([proj(*p) for p in ring], TOLERANCE)
            if len(pts) < 4 or area(pts) < MIN_RING_AREA:
                continue
            d.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts[:-1]) + "Z")
        out[name] = "".join(d)
    data = {"source": "US Census Bureau cartographic boundary file cb_2023_us_county_5m",
            "viewBox": f"0 0 {WIDTH} {height}", "counties": out}
    path = DATA_DIR / "mi_county_paths.json"
    path.write_text(json.dumps(data, indent=0), encoding="utf-8")
    print(f"Wrote {path} ({path.stat().st_size // 1024} KB, {len(out)} counties, viewBox {data['viewBox']})")


if __name__ == "__main__":
    main(sys.argv[1])

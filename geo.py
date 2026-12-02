import json, math

def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))

def point_in_ring(x, y, ring):
    """Ray casting: cast a ray to the right, count edge crossings (odd = inside)."""
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside

def point_in_polygon(x, y, polygon):
    """polygon = [outer_ring, hole1, hole2, ...] in GeoJSON [lon, lat] order."""
    if not point_in_ring(x, y, polygon[0]):
        return False
    return not any(point_in_ring(x, y, hole) for hole in polygon[1:])

def load_precincts(path="cache/boundaries/precincts.geojson"):
    """Returns a list of dicts: {'precinct': int, 'polygons': [...], 'bbox': (minx, miny, maxx, maxy)}"""
    gj = json.load(open(path, encoding="utf-8"))
    out = []
    for f in gj["features"]:
        props = {k.lower(): v for k, v in f["properties"].items()}
        pid = int(float(props["precinct"]))
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        xs = [p[0] for poly in polys for p in poly[0]]
        ys = [p[1] for poly in polys for p in poly[0]]
        out.append({"precinct": pid, "polygons": polys,
                    "bbox": (min(xs), min(ys), max(xs), max(ys))})
    return out

def find_precinct(lat, lon, precincts):
    for pr in precincts:
        minx, miny, maxx, maxy = pr["bbox"]
        if not (minx <= lon <= maxx and miny <= lat <= maxy):
            continue                      # cheap bounding-box skip
        if any(point_in_polygon(lon, lat, poly) for poly in pr["polygons"]):
            return pr["precinct"]
    return None
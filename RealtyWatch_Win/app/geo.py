"""Геозона и классификация объявлений:
A — внутри выделенной зоны (круг или полигон), B — остальная территория города,
C — пригороды / посёлки в пределах внешней границы.
Объявления за пределами внешней границы C помечаются как outside (если включена фильтрация)."""
import json
import math
import re
from functools import lru_cache
from pathlib import Path

_HERE = Path(__file__).resolve().parent

# Населённые пункты Ялтинского округа, которые не относятся к самому городу
_SETTLEMENTS = [
    "кореиз", "гаспра", "ливадия", "массандра", "гурзуф", "алупка", "симеиз", "форос", "восход",
    "никита", "виноградное", "отрадное", "куйбышево", "береговое", "кацивели", "понизовка",
    "партизанское", "санаторное", "краснокаменка", "даниловка", "загорское", "охотничье",
    "советское", "запрудное", "голубой залив", "оползневое", "парковое", "олива", "николаевка",
    "мисхор", "ореанда", "горное", "дачное", "курпаты", "семидворье", "соколиное", "партенит",
]
_SETTLEMENT_RE = re.compile(
    r"\b(?:п\.?\s?г\.?\s?т\.?|посёлок|поселок|село|пос\.|с\.)\s*[\w\-]+|\b(" + "|".join(_SETTLEMENTS) + r")\b", re.I)
_CITY_RE = re.compile(r"\bг\.?\s*Ялта\b|\bЯлта\s+г\b|город\s+Ялта|(?:^|,)\s*Ялта\s*(?:,|$)", re.I)


@lru_cache(maxsize=None)
def _polygon(name):
    try:
        return json.loads((_HERE / name).read_text(encoding="utf-8"))["polygon"]
    except (OSError, ValueError, KeyError):
        return None


def _bbox(poly):
    lats = [p[0] for p in poly]
    lons = [p[1] for p in poly]
    return (min(lats), max(lats), min(lons), max(lons))


@lru_cache(maxsize=None)
def _polygon_with_bbox(name):
    """Полигон и его ограничивающий прямоугольник (min_lat, max_lat, min_lon, max_lon)."""
    poly = _polygon(name)
    if not poly:
        return None
    return poly, _bbox(poly)


def haversine_m(lat1, lon1, lat2, lon2):
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _in_polygon(lat, lon, poly, bbox=None):
    if bbox is None and poly:
        bbox = _bbox(poly)
    if bbox is not None and (lat < bbox[0] or lat > bbox[1] or lon < bbox[2] or lon > bbox[3]):
        return False
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        yi, xi = poly[i]
        yj, xj = poly[j]
        if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def _pt_seg_dist_m(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    if dx == 0 and dy == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def simplify_polygon(points, tolerance_m=100.0, max_points=60):
    """Упрощение полигона (Дуглас-Пекер) в метрах с сохранением замкнутой формы."""
    if not points or len(points) <= 4:
        return [[round(float(p[0]), 6), round(float(p[1]), 6)] for p in (points or [])]
    pts = [(float(p[0]), float(p[1])) for p in points]
    if len(pts) > 1 and haversine_m(pts[0][0], pts[0][1], pts[-1][0], pts[-1][1]) < 1.0:
        pts = pts[:-1]
    if len(pts) <= 4:
        return [[round(p[0], 6), round(p[1], 6)] for p in pts]
    lat0 = sum(p[0] for p in pts) / len(pts)
    lon0 = sum(p[1] for p in pts) / len(pts)
    cos_lat = max(0.1, math.cos(math.radians(lat0)))
    xy = [((p[1] - lon0) * 111320.0 * cos_lat, (p[0] - lat0) * 110540.0) for p in pts]

    def _rdp(idxs, tol):
        if len(idxs) <= 2:
            return list(idxs)
        keep = [False] * len(idxs)
        keep[0] = keep[-1] = True
        stack = [(0, len(idxs) - 1)]
        while stack:
            s, e = stack.pop()
            if e - s <= 1:
                continue
            ax, ay = xy[idxs[s]]
            bx, by = xy[idxs[e]]
            best_d, best_i = -1.0, -1
            for k in range(s + 1, e):
                px, py = xy[idxs[k]]
                d = _pt_seg_dist_m(px, py, ax, ay, bx, by)
                if d > best_d:
                    best_d, best_i = d, k
            if best_d > tol and best_i > 0:
                keep[best_i] = True
                stack.append((s, best_i))
                stack.append((best_i, e))
        return [idxs[i] for i in range(len(idxs)) if keep[i]]

    far_i = max(range(1, len(xy)), key=lambda i: math.hypot(xy[i][0] - xy[0][0], xy[i][1] - xy[0][1]))
    h1 = list(range(0, far_i + 1))
    h2 = list(range(far_i, len(pts))) + [0]
    tol = float(tolerance_m)
    res = []
    for _ in range(18):
        r1 = _rdp(h1, tol)
        r2 = _rdp(h2, tol)
        res = r1[:-1] + r2[:-1]
        if max_points is None or len(res) <= max_points or tol > 50_000:
            break
        tol *= 1.45
    if len(res) < 3:
        step = max(1, len(pts) // max(3, min(max_points or 16, 16)))
        res = list(range(0, len(pts), step))
    return [[round(pts[i][0], 6), round(pts[i][1], 6)] for i in res]


def circle_to_polygon(center, radius_m, segments=16):
    """Аппроксимация круга правильным N-угольником [[lat, lon], ...]."""
    lat, lon = float(center[0]), float(center[1])
    r = float(radius_m)
    cos_lat = max(0.1, math.cos(math.radians(lat)))
    out = []
    n = max(6, int(segments))
    for i in range(n):
        ang = 2.0 * math.pi * i / n
        dlat = (r * math.sin(ang)) / 110540.0
        dlon = (r * math.cos(ang)) / (111320.0 * cos_lat)
        out.append([round(lat + dlat, 6), round(lon + dlon, 6)])
    return out


def resolve_boundary(bdef):
    """Превращает описание границы (zone_a / zone_b / zone_c) в нормализованный объект для проверки и карты."""
    if not isinstance(bdef, dict):
        return None
    poly = bdef.get("polygon")
    if not poly and bdef.get("polygon_file"):
        poly = _polygon(bdef["polygon_file"])
    mode = bdef.get("mode")
    if mode not in ("circle", "polygon"):
        mode = "polygon" if (isinstance(poly, list) and len(poly) >= 3) else "circle"
    center = bdef.get("center")
    radius_m = bdef.get("radius_m")
    if mode == "polygon" and isinstance(poly, list) and len(poly) >= 3:
        return {"mode": "polygon", "polygon": poly, "bbox": _bbox(poly), "center": center, "radius_m": radius_m}
    if center and radius_m is not None:
        return {"mode": "circle", "center": [float(center[0]), float(center[1])], "radius_m": float(radius_m), "polygon": None}
    return None


def in_boundary(lat, lon, bdef):
    """True, если точка (lat, lon) находится внутри указанной границы."""
    if lat is None or lon is None or not bdef:
        return False
    rb = resolve_boundary(bdef)
    if not rb:
        return False
    if rb["mode"] == "polygon" and rb.get("polygon"):
        return _in_polygon(lat, lon, rb["polygon"], rb.get("bbox"))
    c = rb["center"]
    return haversine_m(lat, lon, c[0], c[1]) <= rb["radius_m"]


def in_zone(lat, lon, zone):
    if lat is None or lon is None or not zone:
        return False
    mode = zone.get("mode")
    if mode == "circle":
        c = zone.get("center")
        if not c:
            return False
        return haversine_m(lat, lon, c[0], c[1]) <= zone.get("radius_m", 0)
    if zone.get("polygon"):
        return _in_polygon(lat, lon, zone["polygon"])
    c = zone.get("center")
    if not c:
        return False
    return haversine_m(lat, lon, c[0], c[1]) <= zone.get("radius_m", 0)


def _is_yalta_region(region):
    return region is None or (region.get("preset_id") or "yalta") == "yalta"


def other_settlement(address):
    """Название посёлка, если адрес явно не в городе Ялта."""
    if not address:
        return None
    m = _SETTLEMENT_RE.search(address)
    return m.group(0).strip() if m else None


def outside_district(item, region=None):
    """True, если координаты вне внешней границы C (сайты иногда подмешивают соседние города)."""
    if region is not None and not region.get("filter_outside_c", True):
        return False
    lat, lon = item.get("lat"), item.get("lon")
    if region is not None:
        zc = region.get("zone_c")
        if zc:
            rb = resolve_boundary(zc)
            if rb:
                if lat is None or lon is None:
                    if _is_yalta_region(region):
                        return "алушта" in (item.get("address") or "").lower()
                    return False
                return not in_boundary(lat, lon, rb)
        if not _is_yalta_region(region):
            return False
    pb = _polygon_with_bbox("yalta_district.json")
    if lat is None or lon is None or not pb:
        return "алушта" in (item.get("address") or "").lower()
    return not _in_polygon(lat, lon, *pb)


def _city_regex(region):
    if _is_yalta_region(region):
        return _CITY_RE
    name = (region.get("short_name") or region.get("display_name") or "").strip()
    if not name:
        return None
    esc = re.escape(name)
    return re.compile(rf"\bг\.?\s*{esc}\b|\b{esc}\s+г\b|город\s+{esc}|(?:^|,)\s*{esc}\s*(?:,|$)", re.I)


def classify(item, zone, region=None):
    za = (region or {}).get("zone_a") if isinstance(region, dict) and region.get("zone_a") else zone
    if za and in_boundary(item.get("lat"), item.get("lon"), za):
        return "A"
    if region is not None and zone is not None and zone is not za and not (isinstance(region, dict) and region.get("zone_a")):
        if in_zone(item.get("lat"), item.get("lon"), zone):
            return "A"

    lat, lon = item.get("lat"), item.get("lon")
    address = item.get("address") or ""
    zb = (region or {}).get("zone_b") if isinstance(region, dict) else None
    zb_manual = isinstance(zb, dict) and zb.get("source") == "manual"

    if zb_manual and lat is not None and lon is not None:
        rb = resolve_boundary(zb)
        if rb:
            return "B" if in_boundary(lat, lon, rb) else "C"

    is_yalta = _is_yalta_region(region)
    if is_yalta:
        if item.get("settlement_outside") or other_settlement(address):
            return "C"
        if _CITY_RE.search(address):
            return "B"
        if lat is not None and lon is not None:
            if zb:
                rb = resolve_boundary(zb)
                if rb:
                    return "B" if in_boundary(lat, lon, rb) else "C"
            pb = _polygon_with_bbox("yalta_city.json")
            if pb:
                return "B" if _in_polygon(lat, lon, *pb) else "C"
        return "B"

    if item.get("settlement_outside"):
        return "C"
    if zb and lat is not None and lon is not None:
        rb = resolve_boundary(zb)
        if rb:
            return "B" if in_boundary(lat, lon, rb) else "C"
    rx = _city_regex(region)
    if rx and rx.search(address):
        return "B"
    return "B"


def region_polygons_payload(cfg):
    """Готовый JSON-объект со всеми тремя границами (A/B/C) для отрисовки и редактирования на карте."""
    reg = (cfg or {}).get("region") or {}
    fallback_z = (cfg or {}).get("zone") or {}
    out = {
        "preset_id": reg.get("preset_id") or "yalta",
        "display_name": reg.get("display_name") or "Ялта",
        "short_name": reg.get("short_name") or "Ялта",
        "genitive_name": reg.get("genitive_name") or "Ялтинского округа",
        "in_name": reg.get("in_name") or "Ялте",
        "center": list(reg.get("center") or fallback_z.get("center") or [44.4952, 34.1663]),
        "zoom": int(reg.get("zoom") or 13),
        "filter_outside_c": bool(reg.get("filter_outside_c", True)),
        "zones": {},
    }
    defaults_map = {
        "zone_a": {"label": fallback_z.get("name") or "Зона A", "short_label": "Круг", "mode": fallback_z.get("mode") or "circle",
                   "center": fallback_z.get("center"), "radius_m": fallback_z.get("radius_m", 1035), "polygon": fallback_z.get("polygon")},
        "zone_b": {"label": "Город", "short_label": "Город", "mode": "polygon", "source": "osm", "polygon_file": "yalta_city.json"},
        "zone_c": {"label": "Пригороды", "short_label": "Пригород", "mode": "polygon", "source": "osm", "polygon_file": "yalta_district.json"},
    }
    for key, letter in (("zone_a", "A"), ("zone_b", "B"), ("zone_c", "C")):
        raw = dict(defaults_map[key])
        if isinstance(reg.get(key), dict):
            raw.update(reg[key])
        poly = raw.get("polygon")
        if not poly and raw.get("polygon_file"):
            poly = _polygon(raw["polygon_file"])
        mode = raw.get("mode")
        if mode not in ("circle", "polygon"):
            mode = "polygon" if (isinstance(poly, list) and len(poly) >= 3) else "circle"
        edit_poly = poly
        if isinstance(poly, list) and len(poly) > 80:
            edit_poly = simplify_polygon(poly, tolerance_m=80.0 if letter == "B" else 150.0, max_points=60)
        out["zones"][letter] = {
            "key": key,
            "label": raw.get("label") or letter,
            "short_label": raw.get("short_label") or letter,
            "mode": mode,
            "source": raw.get("source") or ("manual" if key == "zone_a" else "osm"),
            "center": list(raw["center"]) if raw.get("center") else list(out["center"]),
            "radius_m": float(raw["radius_m"]) if raw.get("radius_m") is not None else (1000.0 if letter == "A" else 3500.0 if letter == "B" else 20000.0),
            "polygon": poly if isinstance(poly, list) and len(poly) >= 3 else None,
            "edit_polygon": edit_poly if isinstance(edit_poly, list) and len(edit_poly) >= 3 else None,
            "point_count": len(poly) if isinstance(poly, list) else 0,
            "has_polygon_file": bool(raw.get("polygon_file")),
        }
    return out

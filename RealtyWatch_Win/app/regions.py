"""Пресеты городов, поиск границ в OpenStreetMap (Nominatim) и разбор ссылок ЦИАН/Авито/Яндекс."""
import json
import math
import re
import urllib.parse
import urllib.request

from . import geo, geo_catalog, settings

USER_AGENT = "RealtyWatch/1.9.11 (desktop region setup)"
_REVERSE_CACHE = {}
_REVERSE_CACHE_MAX = 256

CITY_PRESETS = [
    {
        "id": "yalta",
        "display_name": "Ялта",
        "short_name": "Ялта",
        "genitive_name": "Ялтинского округа",
        "in_name": "Ялте",
        "center": [44.4952, 34.1663],
        "zoom": 13,
        "address_strip_terms": list(settings.YALTA_STRIP_TERMS),
        "zone_a": {"label": "Зона (красный круг)", "short_label": "Круг", "mode": "circle", "center": [44.483823, 34.143353], "radius_m": 1035, "polygon": None},
        "zone_b": {"label": "Остальная Ялта", "short_label": "Ялта", "mode": "polygon", "source": "osm", "center": [44.4952, 34.1663], "radius_m": 3500, "polygon": None, "polygon_file": "yalta_city.json"},
        "zone_c": {"label": "Посёлки Большой Ялты", "short_label": "Посёлок", "mode": "polygon", "source": "osm", "center": [44.4952, 34.1663], "radius_m": 20000, "polygon": None, "polygon_file": "yalta_district.json"},
        "sites": {
            "cian": {"region": 184739, "host": "krym.cian.ru"},
            "avito": {"search_url": "https://www.avito.ru/yalta/kvartiry/prodam-ASgBAgICAUSSA8YQ", "strict_prefix": True},
            "yandex": {"region_path": "yalta", "city_rgid": "682310"},
        },
    },
    {
        "id": "simferopol",
        "display_name": "Симферополь",
        "short_name": "Симферополь",
        "genitive_name": "Симферопольского округа",
        "in_name": "Симферополе",
        "center": [44.9521, 34.1024],
        "zoom": 12,
        "address_strip_terms": ["россия", "республика крым", "крым республика", "респ. крым", "городской округ симферополь", "г. симферополь", "симферополь"],
        "zone_a_radius_m": 1500, "zone_b_radius_m": 6000, "zone_c_radius_m": 20000,
        "sites": {
            "cian": {"region": 184734, "host": "krym.cian.ru"},
            "avito": {"search_url": "https://www.avito.ru/simferopol/kvartiry/prodam-ASgBAgICAUSSA8YQ", "strict_prefix": True},
            "yandex": {"region_path": "simferopol", "city_rgid": ""},
        },
    },
    {
        "id": "sevastopol",
        "display_name": "Севастополь",
        "short_name": "Севастополь",
        "genitive_name": "Севастополя",
        "in_name": "Севастополе",
        "center": [44.6166, 33.5254],
        "zoom": 12,
        "address_strip_terms": ["россия", "город федерального значения севастополь", "г. севастополь", "севастополь"],
        "zone_a_radius_m": 2000, "zone_b_radius_m": 8000, "zone_c_radius_m": 25000,
        "sites": {
            "cian": {"region": 184723, "host": "sevastopol.cian.ru"},
            "avito": {"search_url": "https://www.avito.ru/sevastopol/kvartiry/prodam-ASgBAgICAUSSA8YQ", "strict_prefix": True},
            "yandex": {"region_path": "sevastopol", "city_rgid": ""},
        },
    },
    {
        "id": "alushta",
        "display_name": "Алушта",
        "short_name": "Алушта",
        "genitive_name": "Алуштинского округа",
        "in_name": "Алуште",
        "center": [44.6764, 34.4100],
        "zoom": 13,
        "address_strip_terms": ["россия", "республика крым", "городской округ алушта", "г. алушта", "алушта"],
        "zone_a_radius_m": 1200, "zone_b_radius_m": 3500, "zone_c_radius_m": 18000,
        "sites": {
            "cian": {"region": 184725, "host": "krym.cian.ru"},
            "avito": {"search_url": "https://www.avito.ru/alushta/kvartiry/prodam-ASgBAgICAUSSA8YQ", "strict_prefix": True},
            "yandex": {"region_path": "alushta", "city_rgid": ""},
        },
    },
    {
        "id": "evpatoria",
        "display_name": "Евпатория",
        "short_name": "Евпатория",
        "genitive_name": "Евпаторийского округа",
        "in_name": "Евпатории",
        "center": [45.1904, 33.3669],
        "zoom": 13,
        "address_strip_terms": ["россия", "республика крым", "городской округ евпатория", "г. евпатория", "евпатория"],
        "zone_a_radius_m": 1500, "zone_b_radius_m": 4500, "zone_c_radius_m": 15000,
        "sites": {
            "cian": {"region": 184730, "host": "krym.cian.ru"},
            "avito": {"search_url": "https://www.avito.ru/evpatoriya/kvartiry/prodam-ASgBAgICAUSSA8YQ", "strict_prefix": True},
            "yandex": {"region_path": "evpatoriya", "city_rgid": ""},
        },
    },
    {
        "id": "feodosia",
        "display_name": "Феодосия",
        "short_name": "Феодосия",
        "genitive_name": "Феодосийского округа",
        "in_name": "Феодосии",
        "center": [45.0319, 35.3824],
        "zoom": 13,
        "address_strip_terms": ["россия", "республика крым", "городской округ феодосия", "г. феодосия", "феодосия"],
        "zone_a_radius_m": 1500, "zone_b_radius_m": 4500, "zone_c_radius_m": 18000,
        "sites": {
            "cian": {"region": 184737, "host": "krym.cian.ru"},
            "avito": {"search_url": "https://www.avito.ru/feodosiya/kvartiry/prodam-ASgBAgICAUSSA8YQ", "strict_prefix": True},
            "yandex": {"region_path": "feodosiya", "city_rgid": ""},
        },
    },
    {
        "id": "kerch",
        "display_name": "Керчь",
        "short_name": "Керчь",
        "genitive_name": "Керчи",
        "in_name": "Керчи",
        "center": [45.3573, 36.4683],
        "zoom": 12,
        "address_strip_terms": ["россия", "республика крым", "городской округ керчь", "г. керчь", "керчь"],
        "zone_a_radius_m": 1800, "zone_b_radius_m": 6000, "zone_c_radius_m": 18000,
        "sites": {
            "cian": {"region": 184731, "host": "krym.cian.ru"},
            "avito": {"search_url": "https://www.avito.ru/kerch/kvartiry/prodam-ASgBAgICAUSSA8YQ", "strict_prefix": True},
            "yandex": {"region_path": "kerch", "city_rgid": ""},
        },
    },
    {
        "id": "sochi",
        "display_name": "Сочи",
        "short_name": "Сочи",
        "genitive_name": "Большого Сочи",
        "in_name": "Сочи",
        "center": [43.5855, 39.7231],
        "zoom": 12,
        "address_strip_terms": ["россия", "краснодарский край", "городской округ сочи", "г. сочи", "сочи"],
        "zone_a_radius_m": 2000, "zone_b_radius_m": 8000, "zone_c_radius_m": 30000,
        "sites": {
            "cian": {"region": 4998, "host": "sochi.cian.ru"},
            "avito": {"search_url": "https://www.avito.ru/sochi/kvartiry/prodam-ASgBAgICAUSSA8YQ", "strict_prefix": True},
            "yandex": {"region_path": "sochi", "city_rgid": ""},
        },
    },
    {
        "id": "krasnodar",
        "display_name": "Краснодар",
        "short_name": "Краснодар",
        "genitive_name": "Краснодара",
        "in_name": "Краснодаре",
        "center": [45.0355, 38.9753],
        "zoom": 12,
        "address_strip_terms": ["россия", "краснодарский край", "городской округ краснодар", "г. краснодар", "краснодар"],
        "zone_a_radius_m": 2000, "zone_b_radius_m": 9000, "zone_c_radius_m": 25000,
        "sites": {
            "cian": {"region": 4820, "host": "krasnodar.cian.ru"},
            "avito": {"search_url": "https://www.avito.ru/krasnodar/kvartiry/prodam-ASgBAgICAUSSA8YQ", "strict_prefix": True},
            "yandex": {"region_path": "krasnodar", "city_rgid": ""},
        },
    },
    {
        "id": "anapa",
        "display_name": "Анапа",
        "short_name": "Анапа",
        "genitive_name": "Анапы",
        "in_name": "Анапе",
        "center": [44.8950, 37.3162],
        "zoom": 13,
        "address_strip_terms": ["россия", "краснодарский край", "г. анапа", "анапа"],
        "zone_a_radius_m": 1500, "zone_b_radius_m": 4500, "zone_c_radius_m": 20000,
        "sites": {
            "cian": {"region": 174191, "host": "anapa.cian.ru"},
            "avito": {"search_url": "https://www.avito.ru/anapa/kvartiry/prodam-ASgBAgICAUSSA8YQ", "strict_prefix": True},
            "yandex": {"region_path": "anapa", "city_rgid": ""},
        },
    },
    {
        "id": "gelendzhik",
        "display_name": "Геленджик",
        "short_name": "Геленджик",
        "genitive_name": "Геленджика",
        "in_name": "Геленджике",
        "center": [44.5610, 38.0768],
        "zoom": 13,
        "address_strip_terms": ["россия", "краснодарский край", "г. геленджик", "геленджик"],
        "zone_a_radius_m": 1500, "zone_b_radius_m": 4500, "zone_c_radius_m": 20000,
        "sites": {
            "cian": {"region": 4717, "host": "gelendzhik.cian.ru"},
            "avito": {"search_url": "https://www.avito.ru/gelendzhik/kvartiry/prodam-ASgBAgICAUSSA8YQ", "strict_prefix": True},
            "yandex": {"region_path": "gelendzhik", "city_rgid": ""},
        },
    },
    {
        "id": "novorossiysk",
        "display_name": "Новороссийск",
        "short_name": "Новороссийск",
        "genitive_name": "Новороссийска",
        "in_name": "Новороссийске",
        "center": [44.7239, 37.7689],
        "zoom": 12,
        "address_strip_terms": ["россия", "краснодарский край", "г. новороссийск", "новороссийск"],
        "zone_a_radius_m": 1800, "zone_b_radius_m": 6000, "zone_c_radius_m": 20000,
        "sites": {
            "cian": {"region": 4896, "host": "novorossiysk.cian.ru"},
            "avito": {"search_url": "https://www.avito.ru/novorossiysk/kvartiry/prodam-ASgBAgICAUSSA8YQ", "strict_prefix": True},
            "yandex": {"region_path": "novorossiysk", "city_rgid": ""},
        },
    },
    {
        "id": "moscow",
        "display_name": "Москва",
        "short_name": "Москва",
        "genitive_name": "Москвы",
        "in_name": "Москве",
        "center": [55.7558, 37.6173],
        "zoom": 11,
        "address_strip_terms": ["россия", "город москва", "г. москва", "москва"],
        "zone_a_radius_m": 2500, "zone_b_radius_m": 15000, "zone_c_radius_m": 35000,
        "sites": {
            "cian": {"region": 1, "host": "www.cian.ru"},
            "avito": {"search_url": "https://www.avito.ru/moskva/kvartiry/prodam-ASgBAgICAUSSA8YQ", "strict_prefix": True},
            "yandex": {"region_path": "moskva", "city_rgid": ""},
        },
    },
    {
        "id": "spb",
        "display_name": "Санкт-Петербург",
        "short_name": "СПб",
        "genitive_name": "Санкт-Петербурга",
        "in_name": "Санкт-Петербурге",
        "center": [59.9343, 30.3351],
        "zoom": 11,
        "address_strip_terms": ["россия", "санкт-петербург", "г. санкт-петербург", "спб"],
        "zone_a_radius_m": 2500, "zone_b_radius_m": 14000, "zone_c_radius_m": 35000,
        "sites": {
            "cian": {"region": 2, "host": "spb.cian.ru"},
            "avito": {"search_url": "https://www.avito.ru/sankt-peterburg/kvartiry/prodam-ASgBAgICAUSSA8YQ", "strict_prefix": True},
            "yandex": {"region_path": "sankt-peterburg", "city_rgid": ""},
        },
    },
    {
        "id": "tver",
        "display_name": "Тверь",
        "short_name": "Тверь",
        "genitive_name": "Твери",
        "in_name": "Твери",
        "center": [56.8587, 35.9176],
        "zoom": 12,
        "address_strip_terms": ["россия", "тверская область", "городской округ тверь", "г. тверь", "тверь"],
        "zone_a_radius_m": 1500, "zone_b_radius_m": 6000, "zone_c_radius_m": 20000,
        "sites": {
            "cian": {"region": 176083, "host": "tver.cian.ru"},
            "avito": {"search_url": "https://www.avito.ru/tver/kvartiry/prodam-ASgBAgICAUSSA8YQ", "strict_prefix": True},
            "yandex": {"region_path": "tver", "city_rgid": ""},
        },
    },
]

_PRESET_MAP = {p["id"]: p for p in CITY_PRESETS}


def get_preset(preset_id):
    pid = str(preset_id or "").strip().lower()
    return _PRESET_MAP.get(pid) or geo_catalog.get_entry(pid)


def build_region_from_preset(preset):
    """Формирует словарь cfg['region'] из пресета."""
    c = list(preset["center"])
    if "zone_a" in preset and "zone_b" in preset and "zone_c" in preset:
        return {
            "preset_id": preset["id"],
            "display_name": preset["display_name"],
            "short_name": preset["short_name"],
            "genitive_name": preset.get("genitive_name") or preset["display_name"],
            "in_name": preset.get("in_name") or preset["display_name"],
            "center": c,
            "zoom": int(preset.get("zoom") or 12),
            "address_strip_terms": list(preset.get("address_strip_terms") or []),
            "filter_outside_c": True,
            "zone_a": dict(preset["zone_a"]),
            "zone_b": dict(preset["zone_b"]),
            "zone_c": dict(preset["zone_c"]),
        }
    ra = float(preset.get("zone_a_radius_m") or 1500)
    rb = float(preset.get("zone_b_radius_m") or 5000)
    rc = float(preset.get("zone_c_radius_m") or 20000)
    return {
        "preset_id": preset["id"],
        "display_name": preset["display_name"],
        "short_name": preset["short_name"],
        "genitive_name": preset.get("genitive_name") or preset["display_name"],
        "in_name": preset.get("in_name") or preset["display_name"],
        "center": c,
        "zoom": int(preset.get("zoom") or 12),
        "address_strip_terms": list(preset.get("address_strip_terms") or ["россия", preset["short_name"].lower()]),
        "filter_outside_c": True,
        "zone_a": {"label": "Выделенная зона", "short_label": "Зона A", "mode": "circle", "center": c, "radius_m": round(ra), "polygon": None},
        "zone_b": {"label": preset["display_name"], "short_label": preset["short_name"], "mode": "circle", "source": "preset", "center": c, "radius_m": round(rb), "polygon": None},
        "zone_c": {"label": f"Пригороды ({preset['short_name']})", "short_label": "Пригород", "mode": "circle", "source": "preset", "center": c, "radius_m": round(rc), "polygon": None},
    }


def _http_get_json(url, timeout=10):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _largest_ring_latlon(geojson):
    """Извлекает самый большой внешний контур из GeoJSON Polygon / MultiPolygon в формате [[lat, lon], ...]."""
    if not isinstance(geojson, dict):
        return None
    gtype = geojson.get("type")
    coords = geojson.get("coordinates")
    if not coords:
        return None
    rings = []
    if gtype == "Polygon" and coords:
        rings.append(coords[0])
    elif gtype == "MultiPolygon":
        for poly in coords:
            if poly and poly[0]:
                rings.append(poly[0])
    if not rings:
        return None
    best = max(rings, key=len)
    if len(best) < 3:
        return None
    return [[round(float(p[1]), 6), round(float(p[0]), 6)] for p in best]


def search_osm_city(query, limit=6):
    q = str(query or "").strip()
    if not q:
        return []
    params = urllib.parse.urlencode({
        "q": q,
        "format": "jsonv2",
        "polygon_geojson": 0,
        "addressdetails": 1,
        "accept-language": "ru",
        "limit": max(1, min(15, int(limit))),
    })
    raw = _http_get_json(f"https://nominatim.openstreetmap.org/search?{params}")
    out = []
    for item in raw if isinstance(raw, list) else []:
        try:
            lat, lon = float(item["lat"]), float(item["lon"])
        except (KeyError, TypeError, ValueError):
            continue
        addr = item.get("address") or {}
        short = (
            item.get("name")
            or addr.get("city")
            or addr.get("town")
            or addr.get("village")
            or addr.get("municipality")
            or str(item.get("display_name") or "").split(",")[0].strip()
        )
        out.append({
            "osm_id": int(item.get("osm_id") or 0),
            "osm_type": str(item.get("osm_type") or "relation"),
            "display_name": str(item.get("display_name") or short),
            "short_name": short,
            "subject": str(addr.get("state") or addr.get("region") or ""),
            "lat": round(lat, 6),
            "lon": round(lon, 6),
            "boundingbox": item.get("boundingbox") or [],
            "class": item.get("class") or "",
            "type": item.get("type") or "",
            "source": "osm",
        })
    return out


def _lookup_cian_region(city_name, subject_name=None):
    """Определяет numeric region_id ЦИАН: сначала по проверенному каталогу РФ, затем через geosuggest; при сбое None."""
    name_low = str(city_name or "").strip().lower()
    subj_low = str(subject_name or "").strip().lower()
    if name_low:
        for e in geo_catalog.CATALOG_ENTRIES:
            if e.get("is_region"):
                continue
            if e["short_name"].lower() != name_low and e["display_name"].lower() != name_low:
                continue
            if subj_low and e.get("subject"):
                e_subj = e["subject"].lower()
                if subj_low not in e_subj and e_subj not in subj_low:
                    continue
            rid = (e.get("sites") or {}).get("cian", {}).get("region")
            if rid is not None and str(rid).isdigit() and int(rid) > 0:
                return int(rid)
    try:
        q = urllib.parse.urlencode({"query": city_name})
        data = _http_get_json(f"https://www.cian.ru/api/geo/geosuggest/?{q}", timeout=6)
        items = data.get("data") if isinstance(data, dict) else (data if isinstance(data, list) else [])
        best = None
        for it in items or []:
            if not isinstance(it, dict):
                continue
            rid = it.get("id") or it.get("locationId")
            txt = str(it.get("fullName") or it.get("text") or it.get("name") or "").lower()
            if not rid or not str(rid).isdigit():
                continue
            if name_low in txt:
                if subj_low and subj_low in txt:
                    return int(rid)
                if best is None:
                    best = int(rid)
        return best
    except Exception:
        return None


def _reverse_osm(lat, lon):
    """Обратное геокодирование координат через Nominatim OSM (с небольшим кэшем); возвращает dict или None."""
    try:
        key = (round(float(lat), 3), round(float(lon), 3))
    except (TypeError, ValueError):
        return None
    if key in _REVERSE_CACHE:
        return _REVERSE_CACHE[key]
    try:
        params = urllib.parse.urlencode({
            "lat": f"{float(lat):.6f}",
            "lon": f"{float(lon):.6f}",
            "format": "jsonv2",
            "addressdetails": 1,
            "accept-language": "ru",
        })
        data = _http_get_json(f"https://nominatim.openstreetmap.org/reverse?{params}", timeout=6)
        if isinstance(data, dict):
            if len(_REVERSE_CACHE) >= _REVERSE_CACHE_MAX:
                _REVERSE_CACHE.pop(next(iter(_REVERSE_CACHE)), None)
            _REVERSE_CACHE[key] = data
            return data
        return None
    except Exception:
        return None


def _buffered_bbox(union_bbox, span_m):
    """Расширяет bbox зоны с безопасным запасом (минимум ±5 км или ±25% размаха), чтобы не терять объекты на границе."""
    min_lat, max_lat, min_lon, max_lon = [float(x) for x in union_bbox]
    buf_m = max(5000.0, 0.25 * float(span_m or 0.0))
    mid_lat = (min_lat + max_lat) / 2.0
    dlat = buf_m / 110540.0
    dlon = buf_m / max(1.0, 111320.0 * max(0.1, abs(math.cos(math.radians(mid_lat)))))
    return (
        [
            round(min_lat - dlat, 6),
            round(max_lat + dlat, 6),
            round(min_lon - dlon, 6),
            round(max_lon + dlon, 6),
        ],
        round(buf_m / 1000.0, 1),
    )


def _zone_probe_points(rbs, eval_keys, clat, clon, limit=8):
    """Отбирает реальные вершины/границы полигонов и окружностей A/B/C (без пустых углов bbox).
    Первой точкой всегда идёт опорный центр (clat, clon)."""
    pts = [(float(clat), float(clon))]
    raw = []
    for k in eval_keys:
        rb = rbs.get(k)
        if not rb:
            continue
        if rb.get("mode") == "polygon" and rb.get("polygon"):
            for v in rb["polygon"]:
                try:
                    raw.append((float(v[0]), float(v[1])))
                except (TypeError, ValueError, IndexError):
                    continue
        elif rb.get("mode") == "circle" and rb.get("center"):
            c = rb["center"]
            r = float(rb.get("radius_m") or 0.0)
            if r <= 0:
                continue
            lat0, lon0 = float(c[0]), float(c[1])
            dlat = r / 110540.0
            dlon = r / max(1.0, 111320.0 * max(0.1, abs(math.cos(math.radians(lat0)))))
            for i in range(8):
                ang = i * math.pi / 4.0
                raw.append((lat0 + dlat * math.sin(ang), lon0 + dlon * math.cos(ang)))

    ordered = []
    if raw:
        ordered.extend([
            max(raw, key=lambda p: p[0]),             # N
            min(raw, key=lambda p: p[0]),             # S
            max(raw, key=lambda p: p[1]),             # E
            min(raw, key=lambda p: p[1]),             # W
            max(raw, key=lambda p: p[0] + p[1]),      # NE
            min(raw, key=lambda p: p[0] + p[1]),      # SW
            max(raw, key=lambda p: p[0] - p[1]),      # NW
            min(raw, key=lambda p: p[0] - p[1]),      # SE
            *raw,
        ])
    seen = set()
    out = []
    for plat, plon in pts + ordered:
        pk = (round(float(plat), 3), round(float(plon), 3))
        if pk in seen:
            continue
        seen.add(pk)
        out.append((round(float(plat), 6), round(float(plon), 6)))
        if len(out) >= limit:
            break
    return out


def _probe_area_osm(clat, clon, search_bbox_or_pts):
    """Проверяет центр и реальные границы зон (или 4 угла bbox для обратной совместимости) через Nominatim OSM."""
    is_bbox = (
        isinstance(search_bbox_or_pts, (list, tuple))
        and len(search_bbox_or_pts) == 4
        and all(isinstance(x, (int, float)) for x in search_bbox_or_pts)
    )
    if is_bbox:
        min_lat, max_lat, min_lon, max_lon = search_bbox_or_pts
        candidates = [
            (clat, clon),
            (min_lat, min_lon),
            (min_lat, max_lon),
            (max_lat, min_lon),
            (max_lat, max_lon),
        ]
        round_ndigits = 2
        cap = 5
    else:
        candidates = list(search_bbox_or_pts or [(clat, clon)])
        if not candidates:
            candidates = [(clat, clon)]
        round_ndigits = 3
        cap = 8

    seen_pts = set()
    sample_pts = []
    for plat, plon in candidates:
        pk = (round(float(plat), round_ndigits), round(float(plon), round_ndigits))
        if pk not in seen_pts:
            seen_pts.add(pk)
            sample_pts.append((float(plat), float(plon)))
        if len(sample_pts) >= cap:
            break

    center_rev = None
    subjects = []
    seen_subj = set()
    districts = []
    seen_dist = set()
    settlements = []
    seen_settle = set()

    for idx, (plat, plon) in enumerate(sample_pts):
        rev = _reverse_osm(plat, plon)
        if idx == 0:
            center_rev = rev
        if not isinstance(rev, dict):
            continue
        addr = rev.get("address") or {}
        st_name = str(addr.get("state") or addr.get("region") or "").strip()
        if st_name:
            found_s = geo_catalog.find_subject(st_name)
            if found_s and found_s["key"] not in seen_subj:
                seen_subj.add(found_s["key"])
                subjects.append(found_s)
        for dk in ("county", "district", "municipality"):
            dv = str(addr.get(dk) or "").strip()
            if dv and dv.lower() not in seen_dist:
                seen_dist.add(dv.lower())
                districts.append(dv)
        for sk in ("city", "town", "village"):
            sv = str(addr.get(sk) or "").strip()
            if sv and sv.lower() not in seen_settle:
                seen_settle.add(sv.lower())
                settlements.append(sv)

    return {
        "center_rev": center_rev,
        "subjects": subjects,
        "districts": districts,
        "settlements": settlements,
    }


def search_catalog(query, include_osm=True, limit=12):
    """Объединённый поиск: мгновенно по каталогу РФ + (по желанию) добор из Nominatim OSM."""
    q = str(query or "").strip()
    lim = max(1, min(25, int(limit or 12)))
    cat_hits = geo_catalog.search_entries(q, limit=lim)
    results = [
        {
            "id": e["id"],
            "catalog_id": e["id"],
            "short_name": e["short_name"],
            "display_name": e["display_name"],
            "subject": e.get("subject") or "",
            "lat": e["center"][0],
            "lon": e["center"][1],
            "zoom": e.get("zoom") or 12,
            "is_region": bool(e.get("is_region")),
            "source": "catalog",
        }
        for e in cat_hits
    ]
    seen_names = {r["display_name"].lower().split(",")[0].strip() for r in results}
    if include_osm and len(q) >= 2 and len(results) < lim:
        try:
            params = urllib.parse.urlencode({
                "q": q,
                "countrycodes": "ru",
                "format": "jsonv2",
                "polygon_geojson": 0,
                "addressdetails": 1,
                "accept-language": "ru",
                "limit": max(3, lim - len(results)),
            })
            raw = _http_get_json(f"https://nominatim.openstreetmap.org/search?{params}", timeout=8)
            for item in raw if isinstance(raw, list) else []:
                try:
                    lat, lon = round(float(item["lat"]), 6), round(float(item["lon"]), 6)
                except (KeyError, TypeError, ValueError):
                    continue
                addr = item.get("address") or {}
                short = (
                    item.get("name")
                    or addr.get("city")
                    or addr.get("town")
                    or addr.get("village")
                    or addr.get("municipality")
                    or str(item.get("display_name") or "").split(",")[0].strip()
                )
                if not short:
                    continue
                # Отсеиваем явный дубликат того же города по имени и близости
                if short.lower() in seen_names and any(
                    geo.haversine_m(lat, lon, r["lat"], r["lon"]) < 25000 for r in results
                ):
                    continue
                seen_names.add(short.lower())
                results.append({
                    "id": f"osm-{item.get('osm_id') or geo_catalog.yandex_slug(short)}",
                    "osm_id": int(item.get("osm_id") or 0),
                    "osm_type": str(item.get("osm_type") or "relation"),
                    "short_name": short,
                    "display_name": short,
                    "full_name": str(item.get("display_name") or short),
                    "subject": str(addr.get("state") or addr.get("region") or ""),
                    "lat": lat,
                    "lon": lon,
                    "zoom": 12,
                    "source": "osm",
                })
                if len(results) >= lim:
                    break
        except Exception:
            pass
    return results


def resolve_location(payload):
    """Формирует полную конфигурацию region + sites + boundaries для любой записи каталога или OSM."""
    p = payload if isinstance(payload, dict) else {}
    catalog_id = str(p.get("catalog_id") or p.get("preset_id") or "").strip().lower()
    fetch_osm_poly = bool(p.get("fetch_osm", True))
    osm_poly_ok = False
    cian_mode = "subject"
    subj = None

    preset = get_preset(catalog_id) if catalog_id else None
    if preset:
        reg = build_region_from_preset(preset)
        sites = {
            "cian": dict((preset.get("sites") or {}).get("cian") or {}),
            "avito": dict((preset.get("sites") or {}).get("avito") or {}),
            "yandex": dict((preset.get("sites") or {}).get("yandex") or {}),
        }
        subj = geo_catalog.FEDERAL_SUBJECTS.get(preset.get("subject_key") or "")
        cian_mode = "exact" if sites["cian"].get("region") else "subject"
        if fetch_osm_poly and preset["id"] != "yalta" and not preset.get("is_region"):
            try:
                osm_reg = fetch_osm_boundaries(preset["display_name"])
                if osm_reg["zone_b"].get("polygon"):
                    reg["zone_b"]["polygon"] = osm_reg["zone_b"]["polygon"]
                    reg["zone_b"]["osm_polygon"] = osm_reg["zone_b"]["polygon"]
                    reg["zone_b"]["mode"] = "polygon"
                    reg["zone_b"]["source"] = "osm"
                    osm_poly_ok = True
            except Exception:
                pass
    else:
        osm_id = str(p.get("osm_id") or "").strip()
        osm_type = str(p.get("osm_type") or "relation").strip()
        query = str(p.get("query") or p.get("short_name") or p.get("display_name") or "").strip()
        subj_name = str(p.get("subject") or "").strip()

        reg = None
        if osm_id or (query and fetch_osm_poly):
            try:
                reg = fetch_osm_boundaries(osm_id or query, osm_type=osm_type)
                osm_poly_ok = reg["zone_b"].get("mode") == "polygon"
            except Exception:
                reg = None
        if reg is None:
            lat = float(p.get("lat") if p.get("lat") is not None else 55.7558)
            lon = float(p.get("lon") if p.get("lon") is not None else 37.6173)
            short = query or "Выбранный город"
            reg = {
                "preset_id": f"custom-{geo_catalog.yandex_slug(short) or 'zone'}",
                "display_name": short,
                "short_name": short,
                "genitive_name": f"округа {short}",
                "in_name": short,
                "center": [round(lat, 6), round(lon, 6)],
                "zoom": 12,
                "address_strip_terms": ["россия", short.lower(), *([subj_name.lower()] if subj_name else [])],
                "filter_outside_c": True,
                "zone_a": {"label": "Выделенная зона", "short_label": "Зона A", "mode": "circle", "center": [round(lat, 6), round(lon, 6)], "radius_m": 1500, "polygon": None},
                "zone_b": {"label": short, "short_label": short, "mode": "circle", "source": "fallback", "center": [round(lat, 6), round(lon, 6)], "radius_m": 5000, "polygon": None},
                "zone_c": {"label": f"Пригороды ({short})", "short_label": "Пригород", "mode": "circle", "source": "fallback", "center": [round(lat, 6), round(lon, 6)], "radius_m": 20000, "polygon": None},
            }

        short = reg["short_name"]
        cat_match = geo_catalog.search_entries(short, limit=1)
        if cat_match and cat_match[0]["short_name"].lower() == short.lower():
            m = cat_match[0]
            subj = geo_catalog.FEDERAL_SUBJECTS.get(m.get("subject_key") or "")
            sites = {
                "cian": dict(m["sites"]["cian"]),
                "avito": dict(m["sites"]["avito"]),
                "yandex": dict(m["sites"]["yandex"]),
            }
            cian_mode = "exact"
        else:
            if not subj_name:
                rev = _reverse_osm(reg["center"][0], reg["center"][1])
                subj_name = str(((rev or {}).get("address") or {}).get("state") or "")
            subj = geo_catalog.find_subject(subj_name) or geo_catalog.nearest_subject(reg["center"][0], reg["center"][1])
            cian_rid = _lookup_cian_region(short, subj["name"] if subj else subj_name)
            if cian_rid:
                cian_mode = "exact"
                c_host = subj["cian_host"] if subj else "www.cian.ru"
            else:
                cian_rid = subj["cian_region"] if subj else 1
                c_host = subj["cian_host"] if subj else "www.cian.ru"
                cian_mode = "subject"
            a_slug = geo_catalog.avito_slug(short)
            y_slug = geo_catalog.yandex_slug(short)
            sites = {
                "cian": {"region": cian_rid, "host": c_host},
                "avito": {"search_url": f"https://www.avito.ru/{a_slug}/kvartiry/prodam", "strict_prefix": False, "auto_max_pages": True},
                "yandex": {"region_path": y_slug, "city_rgid": ""},
            }

    boundaries = geo.region_polygons_payload({"region": reg, "zone": reg["zone_a"]})
    return {
        "region": reg,
        "sites": sites,
        "boundaries": boundaries,
        "resolution": {
            "cian_mode": cian_mode,
            "subject": subj["name"] if subj else "",
            "osm_polygon": osm_poly_ok,
        },
    }


def _boundary_bbox_and_span(bdef):
    rb = geo.resolve_boundary(bdef)
    if not rb:
        return None, 0.0
    if rb["mode"] == "polygon" and rb.get("polygon"):
        min_lat, max_lat, min_lon, max_lon = rb["bbox"]
        span = geo.haversine_m(min_lat, min_lon, max_lat, max_lon)
        return (min_lat, max_lat, min_lon, max_lon), span
    c = rb["center"]
    r = float(rb["radius_m"] or 0)
    dlat = r / 110540.0
    dlon = r / max(1.0, 111320.0 * max(0.1, abs(math.cos(math.radians(c[0])))))
    return (c[0] - dlat, c[0] + dlat, c[1] - dlon, c[1] + dlon), r * 2.0


def _zone_inside(inner_rb, outer_rb):
    if not inner_rb or not outer_rb:
        return False
    ic = inner_rb.get("center")
    if not ic:
        return False
    ilat, ilon = float(ic[0]), float(ic[1])
    if outer_rb["mode"] == "polygon" and outer_rb.get("polygon"):
        return geo._in_polygon(ilat, ilon, outer_rb["polygon"])
    oc = outer_rb.get("center")
    if not oc:
        return False
    return geo.haversine_m(ilat, ilon, float(oc[0]), float(oc[1])) <= float(outer_rb.get("radius_m") or 0) * 1.15


def _format_sources_summary(display_name, subject_name, sites, buf_km=None):
    c = sites.get("cian") or {}
    c_reg = f"[{', '.join(str(x) for x in c['regions'])}]" if isinstance(c.get("regions"), list) and c["regions"] else str(c.get("region") or "")
    c_bbox = f", bbox ±{buf_km:g} км" if c.get("bbox") and buf_km else (", bbox" if c.get("bbox") else "")
    c_txt = f"{c.get('host') or 'www.cian.ru'} ({c_reg}{c_bbox})"
    a_url = str((sites.get("avito") or {}).get("search_url") or "")
    a_slug = a_url.split("avito.ru/")[-1].split("/")[0] if "avito.ru/" in a_url else a_url
    a_mode = "строго город" if (sites.get("avito") or {}).get("strict_prefix") is not False else "регион, фильтр по C"
    y = sites.get("yandex") or {}
    y_path = str(y.get("region_path") or "")
    y_bbox = f" (bbox ±{buf_km:g} км)" if y.get("bbox") and buf_km else (" (bbox)" if y.get("bbox") else "")
    loc = f"{display_name} ({subject_name})" if subject_name and subject_name.lower() not in display_name.lower() else display_name
    mp_vals = [
        (sites.get("cian") or {}).get("max_pages"),
        (sites.get("avito") or {}).get("max_pages"),
        (sites.get("yandex") or {}).get("max_pages"),
    ]
    mp_sfx = ""
    if any(mp_vals):
        mp_sfx = " · лимит стр. " + "/".join(str(x or "—") for x in mp_vals)
    return f"✓ {loc} · ЦИАН {c_txt} · Авито {a_slug} ({a_mode}) · Яндекс {y_path}{y_bbox}{mp_sfx}"


def resolve_from_map(payload):
    """Подбирает регион и параметры источников под произвольную комбинацию кругов/полигонов A/B/C на карте."""
    p = payload if isinstance(payload, dict) else {}
    za = dict(p.get("zone_a") or {"label": "Зона A", "short_label": "Зона A", "mode": "circle", "center": p.get("center") or [44.95, 34.10], "radius_m": 2000, "polygon": None})
    zb = dict(p.get("zone_b") or {"label": "Основная зона", "short_label": "Город", "mode": "circle", "source": "manual", "center": p.get("center") or za["center"], "radius_m": 8000, "polygon": None})
    zc = dict(p.get("zone_c") or {"label": "Внешний контур", "short_label": "Контур C", "mode": "circle", "source": "manual", "center": p.get("center") or za["center"], "radius_m": 20000, "polygon": None})
    zb["source"] = "manual"
    zc["source"] = "manual"

    zones_map = {"A": za, "B": zb, "C": zc}
    rbs = {k: geo.resolve_boundary(z) for k, z in zones_map.items()}

    touched = [k for k in (p.get("touched_zones") or []) if k in ("A", "B", "C") and rbs.get(k)]
    active_zone = str(p.get("active_zone") or "").strip().upper()
    if touched and "C" not in touched and rbs.get("C") and not any(_zone_inside(rbs[k], rbs["C"]) for k in touched):
        # Пользователь изменил зону A/B в другом регионе, а дефолтная зона C осталась на прежнем городе — игнорируем её
        eval_keys = list(touched)
        disjoint_untouched = [k for k in ("A", "B", "C") if k not in touched]
    else:
        eval_keys = [k for k in ("A", "B", "C") if rbs.get(k)]
        disjoint_untouched = []

    if not eval_keys:
        eval_keys = ["C"]

    bboxes = []
    spans = []
    for k in eval_keys:
        bb, sp = _boundary_bbox_and_span(zones_map[k])
        if bb is not None:
            bboxes.append(bb)
            spans.append(sp)
    if bboxes:
        union_bbox = (
            min(b[0] for b in bboxes),
            max(b[1] for b in bboxes),
            min(b[2] for b in bboxes),
            max(b[3] for b in bboxes),
        )
        union_span = geo.haversine_m(union_bbox[0], union_bbox[2], union_bbox[1], union_bbox[3])
        span_m = max([*spans, union_span])
    else:
        c_fb = p.get("center") or zc.get("center") or zb.get("center") or za.get("center") or [44.95, 34.10]
        union_bbox = (float(c_fb[0]) - 0.1, float(c_fb[0]) + 0.1, float(c_fb[1]) - 0.15, float(c_fb[1]) + 0.15)
        span_m = 20000.0

    # Опорный центр: активная зона (если входит в eval_keys) -> первая изменённая -> A -> середина union_bbox
    c_src = None
    if active_zone in eval_keys and rbs.get(active_zone) and rbs[active_zone].get("center"):
        c_src = rbs[active_zone]["center"]
    elif touched and touched[0] in eval_keys and rbs.get(touched[0]) and rbs[touched[0]].get("center"):
        c_src = rbs[touched[0]]["center"]
    elif "A" in eval_keys and rbs.get("A") and rbs["A"].get("center"):
        c_src = rbs["A"]["center"]
    else:
        c_src = [(union_bbox[0] + union_bbox[1]) / 2.0, (union_bbox[2] + union_bbox[3]) / 2.0]
    clat, clon = round(float(c_src[0]), 6), round(float(c_src[1]), 6)

    matched = []
    seen_ids = set()
    for k in eval_keys:
        rb = rbs.get(k)
        bb, _ = _boundary_bbox_and_span(zones_map[k])
        if not rb or bb is None:
            continue
        hits = geo_catalog.cities_in_bounds(
            bb[0], bb[1], bb[2], bb[3],
            poly=(rb["polygon"] if rb["mode"] == "polygon" else None),
            center=(rb["center"] if rb["mode"] == "circle" else None),
            radius_m=(rb["radius_m"] if rb["mode"] == "circle" else None),
        )
        for m in hits:
            if m["id"] not in seen_ids:
                seen_ids.add(m["id"])
                matched.append(m)

    search_bbox, buf_km = _buffered_bbox(union_bbox, span_m)
    # Проверка пересечения субъектов РФ идёт по РЕАЛЬНЫМ вершинам полигонов / окружностей A/B/C,
    # а НЕ по углам описанного прямоугольника (иначе пустой угол bbox может зацепить чужой субъект).
    probe_pts = _zone_probe_points(rbs, eval_keys, clat, clon, limit=8)
    probe = _probe_area_osm(clat, clon, probe_pts)
    rev = probe["center_rev"]
    addr = (rev or {}).get("address") or {}
    state_name = str(addr.get("state") or addr.get("region") or "").strip()
    rev_city = str(addr.get("city") or addr.get("town") or addr.get("municipality") or addr.get("village") or "").strip()
    rev_subj = geo_catalog.find_subject(state_name) if state_name else None

    if not matched:
        if rev_city:
            rc_low = rev_city.lower()
            for e in geo_catalog.CATALOG_ENTRIES:
                if e.get("is_region"):
                    continue
                if e["short_name"].lower() == rc_low or e["display_name"].lower() == rc_low:
                    if not rev_subj or e.get("subject_key") == rev_subj["key"]:
                        matched.append(e)
                        seen_ids.add(e["id"])
                        break
        if not matched and span_m <= 20000.0:
            near_e, _ = geo_catalog.nearest_city(clat, clon, max_dist_m=max(8000.0, span_m * 0.6))
            if near_e is not None:
                matched.append(near_e)
                seen_ids.add(near_e["id"])

    matched_names = [m["display_name"] for m in matched]

    subj = rev_subj
    if subj is None and matched:
        subj = geo_catalog.FEDERAL_SUBJECTS.get(matched[0].get("subject_key") or "")
    if subj is None and probe["subjects"]:
        subj = probe["subjects"][0]
    if subj is None:
        subj = geo_catalog.nearest_subject(clat, clon)

    touched_subj_keys = []
    if subj and subj.get("key"):
        touched_subj_keys.append(subj["key"])
    for ps in probe["subjects"]:
        if ps["key"] not in touched_subj_keys:
            touched_subj_keys.append(ps["key"])
    for m in matched:
        sk = m.get("subject_key")
        if sk and sk not in touched_subj_keys:
            touched_subj_keys.append(sk)

    warnings = []
    wide_or_multi = len(matched) >= 2 or len(touched_subj_keys) >= 2 or span_m > 24000.0 or not matched
    use_bbox = search_bbox if (wide_or_multi and span_m <= 120000.0) else None
    if not wide_or_multi and len(matched) == 1:
        m = matched[0]
        display_name = str(p.get("name") or m["display_name"]).strip()
        short_name = m["short_name"]
        sites = {
            "cian": {**dict(m["sites"]["cian"]), "bbox": None},
            "avito": dict(m["sites"]["avito"]),
            "yandex": {**dict(m["sites"]["yandex"]), "bbox": None},
        }
        if span_m > 12000.0:
            sites["avito"]["strict_prefix"] = False
        cian_mode = "exact"
    else:
        if len(matched_names) >= 2:
            default_lbl = " — ".join(matched_names[:2])
        elif rev_city and span_m <= 20000.0:
            default_lbl = rev_city
        else:
            default_lbl = subj["name"] if subj else "Выбранная зона"
        display_name = str(p.get("name") or default_lbl).strip()
        short_name = matched_names[0] if len(matched_names) == 1 else (display_name[:22])

        c_reg = subj["cian_region"] if subj else 1
        c_host = subj["cian_host"] if subj else "www.cian.ru"
        if len(touched_subj_keys) >= 2:
            subj_regs = sorted({
                int(geo_catalog.FEDERAL_SUBJECTS[sk]["cian_region"])
                for sk in touched_subj_keys
                if sk in geo_catalog.FEDERAL_SUBJECTS
            })
            cian_cfg = {"region": c_reg, "host": c_host}
            if len(subj_regs) >= 2:
                cian_cfg["regions"] = subj_regs
            cian_mode = "multi_subject"
        elif not matched and rev_city and span_m <= 15000.0:
            found_rid = _lookup_cian_region(rev_city, subj["name"] if subj else state_name)
            if found_rid:
                cian_cfg = {"region": int(found_rid), "host": c_host}
                cian_mode = "exact"
            else:
                cian_cfg = {"region": c_reg, "host": c_host}
                cian_mode = "subject"
        else:
            cian_cfg = {"region": c_reg, "host": c_host}
            cian_mode = "subject"

        if use_bbox is not None and cian_mode != "exact":
            cian_cfg["bbox"] = list(use_bbox)
        elif cian_mode == "subject":
            warnings.append(
                f"ЦИАН: зона слишком широкая (>{round(span_m / 1000.0)} км) — поиск идёт по субъекту «{subj['name'] if subj else ''}» с локальным фильтром по контуру C."
            )

        a_slug = subj["avito_slug"] if subj else geo_catalog.avito_slug(short_name)
        subj_set = set(touched_subj_keys)
        if subj_set == {"moscow", "mosobl"}:
            y_slug = "moskva_i_moskovskaya_oblast"
        elif subj_set == {"spb", "lenobl"}:
            y_slug = "sankt-peterburg_i_leningradskaya_oblast"
        else:
            y_slug = subj["yandex_path"] if subj else geo_catalog.yandex_slug(short_name)
        y_cfg = {"region_path": y_slug, "city_rgid": ""}
        if use_bbox is not None:
            y_cfg["bbox"] = list(use_bbox)
        if len(touched_subj_keys) >= 2 and y_slug not in ("moskva_i_moskovskaya_oblast", "sankt-peterburg_i_leningradskaya_oblast"):
            other_names = [
                geo_catalog.FEDERAL_SUBJECTS[sk]["name"]
                for sk in touched_subj_keys[1:]
                if sk in geo_catalog.FEDERAL_SUBJECTS
            ]
            if other_names:
                warnings.append(
                    f"Яндекс: поиск идёт по основному субъекту «{subj['name'] if subj else ''}» — объявления из соседнего субъекта ({', '.join(other_names)}) лучше собирать отдельной сессией."
                )

        sites = {
            "cian": {**cian_cfg, "max_pages": 80},
            "avito": {"search_url": f"https://www.avito.ru/{a_slug}/kvartiry/prodam", "strict_prefix": False, "max_pages": 60, "auto_max_pages": True},
            "yandex": {**y_cfg, "max_pages": 80},
        }
        subj_label = subj["name"] if subj else "регион"
        warnings.append(
            f"Авито: поиск идёт по субъекту «{subj_label}» без сужения по координатам (в выдаче Авито часть объявлений не содержит координат) — объекты вне внешнего контура C отсеиваются локально."
        )

    adjusted_zones = []
    if disjoint_untouched:
        if "B" in disjoint_untouched:
            zb = {
                "label": display_name,
                "short_label": short_name,
                "mode": "circle",
                "source": "manual",
                "center": [clat, clon],
                "radius_m": max(6000, round(span_m * 0.75)),
                "polygon": None,
            }
            adjusted_zones.append("B")
        if "C" in disjoint_untouched:
            zc = {
                "label": f"Пригороды ({display_name})",
                "short_label": "Пригород",
                "mode": "circle",
                "source": "manual",
                "center": [clat, clon],
                "radius_m": max(20000, round(span_m * 1.4)),
                "polygon": None,
            }
            adjusted_zones.append("C")

    strip = ["россия", short_name.lower(), *[n.lower() for n in matched_names]]
    if rev_city:
        strip.append(rev_city.lower())
    if subj:
        strip.append(subj["name"].lower())
    reg = {
        "preset_id": f"map-{geo_catalog.yandex_slug(display_name)[:24] or 'zone'}",
        "display_name": display_name,
        "short_name": short_name,
        "genitive_name": f"зоны «{display_name}»",
        "in_name": display_name,
        "center": [clat, clon],
        "zoom": 10 if span_m > 35000 else 11 if span_m > 16000 else 12,
        "address_strip_terms": list(dict.fromkeys(strip)),
        "filter_outside_c": True,
        "zone_a": za,
        "zone_b": zb,
        "zone_c": zc,
    }
    subj_name = subj["name"] if subj else ""
    summary = _format_sources_summary(display_name, subj_name, sites, buf_km=(buf_km if use_bbox is not None else None))
    return {
        "region": reg,
        "sites": sites,
        "boundaries": geo.region_polygons_payload({"region": reg, "zone": za}),
        "matched_cities": matched_names,
        "subject": subj_name,
        "adjusted_zones": adjusted_zones,
        "resolution": {
            "cian_mode": cian_mode,
            "subject": subj_name,
            "wide_or_multi": wide_or_multi,
            "span_km": round(span_m / 1000.0, 1),
            "districts": probe["districts"],
            "search_bbox": list(use_bbox) if use_bbox is not None else None,
            "bbox_buffer_km": buf_km if use_bbox is not None else None,
            "warnings": warnings,
            "summary": summary,
        },
    }


def fetch_osm_boundaries(query_or_osm_id, osm_type="relation"):
    """Получает городскую границу (B) и запасной внешний круг (C) из Nominatim OSM."""
    val = str(query_or_osm_id or "").strip()
    if not val:
        raise ValueError("укажите название города или osm_id")
    if val.isdigit():
        prefix = {"relation": "R", "way": "W", "node": "N"}.get(str(osm_type or "relation").lower(), "R")
        params = urllib.parse.urlencode({
            "osm_ids": f"{prefix}{val}",
            "format": "jsonv2",
            "polygon_geojson": 1,
            "addressdetails": 1,
            "accept-language": "ru",
        })
        raw = _http_get_json(f"https://nominatim.openstreetmap.org/lookup?{params}")
    else:
        params = urllib.parse.urlencode({
            "q": val,
            "format": "jsonv2",
            "polygon_geojson": 1,
            "addressdetails": 1,
            "accept-language": "ru",
            "limit": 1,
        })
        raw = _http_get_json(f"https://nominatim.openstreetmap.org/search?{params}")
    if not isinstance(raw, list) or not raw:
        raise ValueError(f"OSM не нашёл территорию «{val}»")
    item = raw[0]
    lat, lon = round(float(item["lat"]), 6), round(float(item["lon"]), 6)
    addr = item.get("address") or {}
    short = (
        item.get("name")
        or addr.get("city")
        or addr.get("town")
        or addr.get("village")
        or str(item.get("display_name") or val).split(",")[0].strip()
    )
    ring = _largest_ring_latlon(item.get("geojson"))
    poly_b = geo.simplify_polygon(ring, tolerance_m=80.0, max_points=60) if ring else None
    strip_terms = ["россия", short.lower()]
    if addr.get("state"):
        strip_terms.append(str(addr["state"]).lower())
    if addr.get("county"):
        strip_terms.append(str(addr["county"]).lower())

    zone_b = {
        "label": short,
        "short_label": short,
        "mode": "polygon" if poly_b else "circle",
        "source": "osm" if poly_b else "fallback",
        "center": [lat, lon],
        "radius_m": 5000,
        "polygon": poly_b,
        "osm_polygon": poly_b,
    }
    zone_c = {
        "label": f"Пригороды ({short})",
        "short_label": "Пригород",
        "mode": "circle",
        "source": "fallback",
        "center": [lat, lon],
        "radius_m": 20000,
        "polygon": None,
    }
    return {
        "preset_id": f"osm-{item.get('osm_id') or re.sub(r'[^a-z0-9]+', '-', short.lower())}",
        "display_name": short,
        "short_name": short,
        "genitive_name": f"округа {short}",
        "in_name": short,
        "center": [lat, lon],
        "zoom": 12,
        "address_strip_terms": list(dict.fromkeys(strip_terms)),
        "filter_outside_c": True,
        "zone_a": {
            "label": "Выделенная зона",
            "short_label": "Зона A",
            "mode": "circle",
            "center": [lat, lon],
            "radius_m": 1500,
            "polygon": None,
        },
        "zone_b": zone_b,
        "zone_c": zone_c,
    }


def parse_site_url(site, raw_url):
    """Разбирает ссылку поиска ЦИАН / Авито / Яндекс Недвижимости в параметры сайта."""
    s = str(site or "").strip().lower()
    url = str(raw_url or "").strip()
    if not url:
        raise ValueError("пустая ссылка")
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    parts = urllib.parse.urlsplit(url)
    host = parts.netloc.lower()
    qs = urllib.parse.parse_qs(parts.query)

    if s == "cian":
        reg_vals = qs.get("region") or []
        if not reg_vals or not str(reg_vals[0]).isdigit():
            raise ValueError("В ссылке ЦИАН не найден параметр region=...")
        return {
            "site": "cian",
            "region": int(reg_vals[0]),
            "host": host if host.endswith("cian.ru") else "www.cian.ru",
        }
    if s == "avito":
        if "avito.ru" not in host:
            raise ValueError("Ожидается ссылка на avito.ru")
        segs = [p for p in parts.path.strip("/").split("/") if p]
        if not segs:
            raise ValueError("В ссылке Авито не найден путь города")
        clean_path = "/" + "/".join(segs)
        clean_url = urllib.parse.urlunsplit(("https", host, clean_path, "", ""))
        return {
            "site": "avito",
            "search_url": clean_url,
            "region_slug": segs[0],
            "strict_prefix": True,
        }
    if s == "yandex":
        if "yandex" not in host:
            raise ValueError("Ожидается ссылка на realty.yandex.ru")
        segs = [p for p in parts.path.strip("/").split("/") if p]
        if not segs:
            raise ValueError("В ссылке Яндекса не найден город в пути URL")
        rgid = (qs.get("rgid") or [""])[0]
        return {
            "site": "yandex",
            "region_path": segs[0],
            "city_rgid": str(rgid) if str(rgid).isdigit() else "",
        }
    raise ValueError(f"неизвестный сайт: {site}")

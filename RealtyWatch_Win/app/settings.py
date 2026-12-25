"""Настройки: значения по умолчанию + пользовательский data/settings.json."""
import copy
import hashlib
import json
import os
import socket
import threading
import uuid

from .paths import DATA, DB_DIR

SETTINGS_FILE = DB_DIR / "settings.json"
DEVICE_FILE = DATA / "device.json"

PROPERTY_TYPES = ("flat", "house", "townhouse", "dacha", "land")

SESSION_KEYS = ("session_id", "session_name", "region", "filters", "zone", "sites")
DEVICE_KEYS = ("lan", "updates", "ui", "browser", "server")

YALTA_STRIP_TERMS = [
    "россия", "республика крым", "крым республика", "респ. крым",
    "муниципальный округ ялта", "городской округ ялта", "г. о. ялта",
    "ялта г.", "г. ялта", "ялта",
]

DEFAULTS = {
    "session_id": "yalta-default",
    "session_name": "Ялта · квартиры",
    "region": {
        "preset_id": "yalta",
        "display_name": "Ялта",
        "short_name": "Ялта",
        "genitive_name": "Ялтинского округа",
        "in_name": "Ялте",
        "center": [44.4952, 34.1663],
        "zoom": 13,
        "address_strip_terms": list(YALTA_STRIP_TERMS),
        "filter_outside_c": True,
        "zone_a": {
            "label": "Зона (красный круг)",
            "short_label": "Круг",
            "mode": "circle",
            "center": [44.483823, 34.143353],
            "radius_m": 1035,
            "polygon": None,
        },
        "zone_b": {
            "label": "Остальная Ялта",
            "short_label": "Ялта",
            "mode": "polygon",
            "source": "osm",
            "center": [44.4952, 34.1663],
            "radius_m": 3500,
            "polygon": None,
            "polygon_file": "yalta_city.json",
        },
        "zone_c": {
            "label": "Посёлки Большой Ялты",
            "short_label": "Посёлок",
            "mode": "polygon",
            "source": "osm",
            "center": [44.4952, 34.1663],
            "radius_m": 20000,
            "polygon": None,
            "polygon_file": "yalta_district.json",
        },
    },
    "filters": {
        "property_types": ["flat"],
        "rooms": [1, 2, 3],
        "area_min": 40,
        "area_max": None,
        "floor_min": None,
        "floor_max": None,
        "plot_area_min": None,
        "plot_area_max": None,
        "price_min": 8_000_000,
        "price_max": 13_000_000,
        "exclude_encumbrance": True,
        "exclude_share": True,
        "exclude_auction": True,
        "exclude_apartments": False,
        # off — не проверять; exclude_none — отсеять явно «без ремонта/отделки»;
        # strict — оставить только объявления с явно указанным ремонтом
        "renovation": "exclude_none",
    },
    # Зона 1: красный круг с GeoZone_v1.jpg (калибровка по Ливадийскому дворцу,
    # Белой даче и «Атлантиде», точность ~50–70 м). polygon — [[lat, lon], ...], если задан.
    "zone": {"name": "Зона (красный круг)", "center": [44.483823, 34.143353], "radius_m": 1035, "polygon": None, "mode": "circle"},
    "sites": {
        "cian": {"enabled": True, "mode": "auto", "region": 184739, "host": "krym.cian.ru", "delay": [2.5, 6.0], "max_pages": 80},
        "avito": {
            "enabled": True,
            "mode": "auto",
            "search_url": "https://www.avito.ru/yalta/kvartiry/prodam-ASgBAgICAUSSA8YQ",
            "strict_prefix": True,
            "details": True,
            # Авито ограничивает IP при частых запросах: первичная загрузка растягивается на несколько прогонов
            "max_details": 150,
            "delay": [6.0, 10.0], "delay_base": [6.0, 10.0], "max_verify": 20,
            "max_pages": 60,
            "auto_max_pages": True,
        },
        "yandex": {"enabled": True, "mode": "auto", "region_path": "yalta", "city_rgid": "682310", "delay": [2.5, 6.0], "max_pages": 80},
    },
    # window: hidden — окно за пределами экрана (появляется только при капче); visible; headless
    # auto_captcha — пазл-капчу Авито (GeeTest) программа проходит сама, остальные — человек
    "browser": {"window": "hidden", "captcha_wait_min": 10, "auto_captcha": True},
    # ui: tray_on_close — «Закрыть» убирает окно в трей, программа продолжает работать; выключено —
    # «Закрыть» закрывает программу (значок в трее и уведомления показываются, пока включена опция или расписание).
    "ui": {"tray_on_close": True, "tray_hint_shown": False},
    "server": {"port": 8765},
    "lan": {"enabled": False, "port": 8766, "auto_discovery": True, "device_id": "", "device_name": "", "machine_fp": ""},
    "updates": {"auto_check": True, "interval": "day"},
}

_lock = threading.Lock()
_id_lock = threading.Lock()
_watchers = []


def on_change(fn):
    """Кого позвать, когда настройки сохранили: значок в трее появляется и исчезает сразу."""
    _watchers.append(fn)


def _merge(base, over):
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _merge(base[k], v)
        else:
            base[k] = v
    return base


def _zone_a_view(za):
    mode = za.get("mode") or ("polygon" if za.get("polygon") else "circle")
    return {
        "name": za.get("label") or "Зона A",
        "center": list(za["center"]) if za.get("center") else [44.483823, 34.143353],
        "radius_m": za.get("radius_m", 1035),
        "polygon": za.get("polygon") if (mode == "polygon" and za.get("polygon")) else None,
        "mode": mode,
    }


def sync_zone_fields(cfg, prefer="region"):
    """Поддерживает согласованность legacy cfg['zone'] и cfg['region']['zone_a']."""
    reg = cfg.setdefault("region", copy.deepcopy(DEFAULTS["region"]))
    za = reg.setdefault("zone_a", copy.deepcopy(DEFAULTS["region"]["zone_a"]))
    z = cfg.setdefault("zone", copy.deepcopy(DEFAULTS["zone"]))
    if prefer == "zone":
        if "name" in z and z["name"]:
            za["label"] = z["name"]
        if z.get("center"):
            za["center"] = list(z["center"])
        if z.get("radius_m") is not None:
            za["radius_m"] = z["radius_m"]
        poly = z.get("polygon")
        mode = z.get("mode")
        if mode not in ("circle", "polygon"):
            mode = "polygon" if (isinstance(poly, list) and len(poly) >= 3) else "circle"
        za["mode"] = mode
        if isinstance(poly, list) and len(poly) >= 3:
            za["polygon"] = poly
        elif mode == "circle" and poly is None and "polygon" in z:
            # Сохраняем "спящий" полигон только если переключение шло явно через zone_a
            pass
        z["mode"] = mode
    else:
        mode = za.get("mode") or ("polygon" if za.get("polygon") else "circle")
        za["mode"] = mode
        z["name"] = za.get("label") or z.get("name") or "Зона A"
        if za.get("center"):
            z["center"] = list(za["center"])
        if za.get("radius_m") is not None:
            z["radius_m"] = za["radius_m"]
        z["mode"] = mode
        z["polygon"] = za.get("polygon") if (mode == "polygon" and za.get("polygon")) else None
    return cfg


def _read_json(path):
    if path and path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}
    return {}


def _opt_num(val, cast=float):
    if val is None or val == "":
        return None
    try:
        v = cast(val)
    except (TypeError, ValueError):
        return None
    return v


def normalize_filters(f):
    """Нормализует фильтры: пустые значения -> None (без ограничений), property_types -> валидный список."""
    out = dict(f or {})
    out["price_min"] = _opt_num(out.get("price_min"), int)
    out["price_max"] = _opt_num(out.get("price_max"), int)
    out["area_min"] = _opt_num(out.get("area_min"), float)
    out["area_max"] = _opt_num(out.get("area_max"), float)
    out["floor_min"] = _opt_num(out.get("floor_min"), int)
    out["floor_max"] = _opt_num(out.get("floor_max"), int)
    if out["floor_min"] is not None and out["floor_min"] <= 0:
        out["floor_min"] = None
    if out["floor_max"] is not None and out["floor_max"] <= 0:
        out["floor_max"] = None
    if out["floor_min"] is not None and out["floor_max"] is not None and out["floor_min"] > out["floor_max"]:
        out["floor_min"], out["floor_max"] = out["floor_max"], out["floor_min"]
    out["exclude_apartments"] = bool(out.get("exclude_apartments", False))
    out["plot_area_min"] = _opt_num(out.get("plot_area_min"), float)
    out["plot_area_max"] = _opt_num(out.get("plot_area_max"), float)
    rooms = out.get("rooms")
    if rooms is None or rooms == "":
        out["rooms"] = []
    elif isinstance(rooms, list):
        clean_r = []
        for x in rooms:
            try:
                clean_r.append(int(x))
            except (TypeError, ValueError):
                pass
        out["rooms"] = clean_r
    pts = out.get("property_types")
    if isinstance(pts, list):
        clean_pts = [p for p in dict.fromkeys(str(x).strip().lower() for x in pts) if p in PROPERTY_TYPES]
        out["property_types"] = clean_pts or ["flat"]
    else:
        out["property_types"] = ["flat"]
    return out


def load(settings_file=None, device_file=None):
    sf = settings_file if settings_file is not None else SETTINGS_FILE
    df = device_file if device_file is not None else DEVICE_FILE
    with _lock:
        cfg = copy.deepcopy(DEFAULTS)
        raw_s = _read_json(sf)
        raw_d = _read_json(df)
        if raw_s:
            _merge(cfg, raw_s)
        if raw_d:
            for k in DEVICE_KEYS:
                if k in raw_d:
                    if isinstance(raw_d[k], dict) and isinstance(cfg.get(k), dict):
                        _merge(cfg[k], raw_d[k])
                    else:
                        cfg[k] = raw_d[k]
        # Миграция legacy settings.json: если задан zone, но region отсутствует в файле — копируем в zone_a
        if raw_s and "zone" in raw_s and "region" not in raw_s:
            sync_zone_fields(cfg, prefer="zone")
        else:
            sync_zone_fields(cfg, prefer="region")
        cfg["filters"] = normalize_filters(cfg.get("filters"))
        return cfg


def save(cfg, settings_file=None, device_file=None):
    sf = settings_file if settings_file is not None else SETTINGS_FILE
    df = device_file if device_file is not None else DEVICE_FILE
    with _lock:
        old_s = _read_json(sf)
        prefer = "region"
        if "zone" in cfg and "region" in cfg:
            old_z = old_s.get("zone") or DEFAULTS["zone"]
            old_za = (old_s.get("region") or {}).get("zone_a") or DEFAULTS["region"]["zone_a"]
            cur_z = cfg.get("zone") or {}
            cur_za = (cfg.get("region") or {}).get("zone_a") or {}
            if cur_z != old_z and (cur_za == old_za or not old_za):
                prefer = "zone"
        elif "zone" in cfg and "region" not in cfg:
            prefer = "zone"
        sync_zone_fields(cfg, prefer=prefer)
        if "filters" in cfg and isinstance(cfg["filters"], dict):
            cfg["filters"] = normalize_filters(cfg["filters"])

        sf.parent.mkdir(parents=True, exist_ok=True)
        session_data = {k: cfg[k] for k in SESSION_KEYS if k in cfg}
        # Сохраняем прочие неизвестные ключи сессии, если были (но не DEVICE_KEYS)
        for k, v in cfg.items():
            if k not in session_data and k not in DEVICE_KEYS:
                session_data[k] = v
        sf.write_text(json.dumps(session_data, ensure_ascii=False, indent=2), encoding="utf-8")

        device_data = _read_json(df)
        # Флаг однократного уведомления о сворачивании в трей не должен сбрасываться устаревшим фронтендом
        if (device_data.get("ui") or {}).get("tray_hint_shown") and isinstance(cfg.get("ui"), dict):
            cfg["ui"]["tray_hint_shown"] = True
        for k in DEVICE_KEYS:
            if k in cfg:
                device_data[k] = cfg[k]
        df.parent.mkdir(parents=True, exist_ok=True)
        df.write_text(json.dumps(device_data, ensure_ascii=False, indent=2), encoding="utf-8")
    for fn in _watchers:  # вне замка: слушатель сам читает настройки
        try:
            fn(cfg)
        except Exception:
            pass


def mark_tray_hint_shown(device_file=None):
    """Запоминает в device.json, что подсказка о сворачивании в трей уже была показана один раз."""
    df = device_file if device_file is not None else DEVICE_FILE
    with _lock:
        device_data = _read_json(df)
        ui = dict(device_data.get("ui") or {})
        if ui.get("tray_hint_shown"):
            return
        ui["tray_hint_shown"] = True
        device_data["ui"] = ui
        df.parent.mkdir(parents=True, exist_ok=True)
        df.write_text(json.dumps(device_data, ensure_ascii=False, indent=2), encoding="utf-8")


def machine_fingerprint() -> str:
    """Короткий отпечаток текущей ОС/машины (Windows MachineGuid / hostname), чтобы обнаруживать перенос папки или БД на другой ПК."""
    raw = ""
    if os.name == "nt":
        try:
            import winreg

            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography") as k:
                val, _ = winreg.QueryValueEx(k, "MachineGuid")
                raw = str(val or "").strip().lower()
        except OSError:
            raw = ""
    if not raw:
        raw = f"{(socket.gethostname() or '').strip().lower()}:{uuid.getnode()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def ensure_device_identity(con=None):
    """Гарантирует наличие постоянного уникального UUID (device_id) для этого ПК.
    Если папка или settings.json были скопированы с другого компьютера (machine_fp не совпал),
    автоматически генерирует новый device_id, чтобы две машины не считали друг друга «самим собой»."""
    with _id_lock:
        cfg = load()
        lan = cfg.setdefault("lan", {})
        cur_fp = machine_fingerprint()
        saved_fp = str(lan.get("machine_fp") or "").strip()
        host_name = (socket.gethostname() or "").strip() or "RealtyWatch"
        cloned_from_other_pc = bool(saved_fp and cur_fp and saved_fp != cur_fp)

        dev_id = "" if cloned_from_other_pc else str(lan.get("device_id") or "").strip()
        if not dev_id and not cloned_from_other_pc and con is not None:
            row = con.execute("SELECT value FROM meta WHERE key='device_id'").fetchone()
            if row and row[0]:
                dev_id = str(row[0]).strip()
        if not dev_id:
            dev_id = str(uuid.uuid4())

        dev_name = str(lan.get("device_name") or "").strip()
        if not dev_name or cloned_from_other_pc:
            dev_name = host_name

        if (
            lan.get("device_id") != dev_id
            or lan.get("device_name") != dev_name
            or lan.get("machine_fp") != cur_fp
        ):
            lan["device_id"] = dev_id
            lan["device_name"] = dev_name
            lan["machine_fp"] = cur_fp
            save(cfg)

        if con is not None:
            if cloned_from_other_pc:
                try:
                    con.execute("DELETE FROM sync_peers")
                    con.execute("DELETE FROM sync_outbox")
                except Exception:
                    pass
            row = con.execute("SELECT value FROM meta WHERE key='device_id'").fetchone()
            if not row or str(row[0] or "") != dev_id or cloned_from_other_pc:
                con.execute("INSERT OR REPLACE INTO meta VALUES('device_id', ?)", (dev_id,))
                con.commit()
        return {"device_id": dev_id, "device_name": dev_name}


def rotate_device_id(con=None) -> dict:
    """Принудительно назначает этому компьютеру новый уникальный device_id (при обнаружении клона ID в локальной сети)."""
    with _id_lock:
        cfg = load()
        lan = cfg.setdefault("lan", {})
        new_id = str(uuid.uuid4())
        cur_fp = machine_fingerprint()
        dev_name = str(lan.get("device_name") or "").strip() or (socket.gethostname() or "").strip() or "RealtyWatch"
        lan["device_id"] = new_id
        lan["device_name"] = dev_name
        lan["machine_fp"] = cur_fp
        save(cfg)
        if con is not None:
            con.execute("INSERT OR REPLACE INTO meta VALUES('device_id', ?)", (new_id,))
            con.commit()
        return {"device_id": new_id, "device_name": dev_name}

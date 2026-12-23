"""Мультисессии: реестр независимых баз данных (каждая со своим городом, границами A/B/C, фильтрами и фото)."""
import copy
import json
import re
import shutil
import threading
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

from . import db, images, paths, regions, runlog, runner, scheduler, settings, transfer

SESSIONS_FILE = paths.DATA / "sessions.json"
BASE_DB_DIR = paths.DB_DIR
BASE_LOGS_DIR = paths.LOGS
BASE_DATA_DIR = paths.DATA
LEGACY_ID = "yalta-default"


def _now_iso():
    return datetime.now().isoformat(timespec="seconds")


def _slugify(text):
    s = re.sub(r"[^a-zA-Z0-9а-яА-ЯёЁ_-]+", "-", str(text or "").strip().lower()).strip("-")
    # Простая транслитерация для аккуратных имён папок Windows
    tbl = {
        "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "zh", "з": "z",
        "и": "i", "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r",
        "с": "s", "т": "t", "у": "u", "ф": "f", "х": "h", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sch",
        "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
    }
    out = "".join(tbl.get(ch, ch) for ch in s)
    out = re.sub(r"[^a-z0-9_-]+", "-", out).strip("-")
    return (out or "session")[:40]


@dataclass
class SessionContext:
    id: str
    name: str
    slug: str
    dir: str  # "." для legacy database/, иначе "sessions/<slug>"
    region_summary: str = "Ялта"
    created_at: str = ""
    last_used_at: str = ""

    def to_dict(self):
        return asdict(self)


class SessionManager:
    def __init__(self):
        self._lock = threading.RLock()
        self._active_id = LEGACY_ID
        self._sessions = {}  # id -> SessionContext
        self._loaded_file = None

    def _registry_path(self):
        return SESSIONS_FILE

    def _save_registry(self):
        rf = self._registry_path()
        rf.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "active_id": self._active_id,
            "sessions": [ctx.to_dict() for ctx in self._sessions.values()],
        }
        rf.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def _load_or_init(self):
        rf = self._registry_path()
        if self._loaded_file == str(rf) and self._sessions:
            return
        self._sessions = {}
        self._active_id = LEGACY_ID
        if rf.exists():
            try:
                raw = json.loads(rf.read_text(encoding="utf-8"))
                for item in raw.get("sessions") or []:
                    if item.get("id") and item.get("dir"):
                        ctx = SessionContext(
                            id=str(item["id"]),
                            name=str(item.get("name") or item["id"]),
                            slug=str(item.get("slug") or _slugify(item.get("name") or item["id"])),
                            dir=str(item["dir"]),
                            region_summary=str(item.get("region_summary") or "Ялта"),
                            created_at=str(item.get("created_at") or _now_iso()),
                            last_used_at=str(item.get("last_used_at") or _now_iso()),
                        )
                        self._sessions[ctx.id] = ctx
                act = str(raw.get("active_id") or "")
                if act in self._sessions:
                    self._active_id = act
                elif self._sessions:
                    self._active_id = next(iter(self._sessions))
            except (OSError, ValueError):
                self._sessions = {}

        if not self._sessions:
            now = _now_iso()
            # Подхватываем legacy database/settings.json, если он есть
            name = "Ялта · квартиры"
            reg_sum = "Ялта"
            legacy_sf = BASE_DB_DIR / "settings.json"
            if legacy_sf.exists():
                try:
                    raw_s = json.loads(legacy_sf.read_text(encoding="utf-8"))
                    if raw_s.get("session_name"):
                        name = str(raw_s["session_name"])
                    r = raw_s.get("region") or {}
                    if r.get("display_name"):
                        reg_sum = str(r["display_name"])
                except (OSError, ValueError):
                    pass
            legacy = SessionContext(
                id=LEGACY_ID,
                name=name,
                slug="default",
                dir=".",
                region_summary=reg_sum,
                created_at=now,
                last_used_at=now,
            )
            self._sessions[legacy.id] = legacy
            self._active_id = legacy.id
            self._save_registry()

        self._loaded_file = str(rf)

    def reset_cache(self):
        """Для изоляции в тестах после перенаправления SESSIONS_FILE / BASE_DB_DIR."""
        with self._lock:
            self._loaded_file = None
            self._sessions = {}
            self._active_id = LEGACY_ID

    def ensure_initialized(self, apply_paths=True):
        with self._lock:
            self._load_or_init()
            ctx = self._sessions[self._active_id]
            if apply_paths:
                self._apply_paths(ctx)
            return ctx

    def session_dir(self, ctx):
        return BASE_DB_DIR if ctx.dir == "." else (BASE_DB_DIR / ctx.dir)

    def get_active(self):
        with self._lock:
            self._load_or_init()
            return self._sessions[self._active_id]

    def get_session(self, sid):
        with self._lock:
            self._load_or_init()
            return self._sessions.get(str(sid))

    def _unique_slug(self, base):
        s = _slugify(base)
        used = {ctx.slug for ctx in self._sessions.values()}
        if s not in used:
            return s
        n = 2
        while f"{s}-{n}" in used:
            n += 1
        return f"{s}-{n}"

    def _session_stats(self, ctx):
        sd = self.session_dir(ctx)
        dbf = sd / "realty.db"
        sf = sd / "settings.json"
        stats = {"listings": 0, "likes": 0, "dislikes": 0, "notes": 0, "region_name": ctx.region_summary}
        if sf.exists():
            try:
                raw_s = json.loads(sf.read_text(encoding="utf-8"))
                reg = raw_s.get("region") or {}
                if reg.get("display_name"):
                    stats["region_name"] = str(reg["display_name"])
            except (OSError, ValueError):
                pass
        if dbf.exists():
            try:
                import sqlite3
                con = sqlite3.connect(str(dbf), timeout=5)
                try:
                    for tbl, key in (("listings", "listings"), ("likes", "likes"), ("dislikes", "dislikes"), ("notes", "notes")):
                        try:
                            stats[key] = int(con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0])
                        except sqlite3.Error:
                            pass
                finally:
                    con.close()
            except Exception:
                pass
        return stats

    def list_sessions(self):
        with self._lock:
            self._load_or_init()
            out = []
            for ctx in self._sessions.values():
                d = ctx.to_dict()
                d["active"] = ctx.id == self._active_id
                d.update(self._session_stats(ctx))
                out.append(d)
            return {"active_id": self._active_id, "sessions": out}

    def create_session(
        self,
        name,
        *,
        preset_id=None,
        region=None,
        filters=None,
        sites=None,
        session_id=None,
        slug=None,
        switch=False,
    ):
        clean_name = str(name or "").strip()
        if not clean_name:
            raise ValueError("Укажите название сессии")
        with self._lock:
            self._load_or_init()
            sid = str(session_id or uuid.uuid4()).strip()
            if sid in self._sessions:
                raise ValueError(f"Сессия с ID {sid} уже существует")
            final_slug = self._unique_slug(slug or clean_name)
            rel_dir = f"sessions/{final_slug}"
            sd = BASE_DB_DIR / rel_dir
            for sub in ("", "images", "backups", "logs"):
                (sd / sub).mkdir(parents=True, exist_ok=True)

            # Собираем настройки новой сессии
            cfg = copy.deepcopy(settings.DEFAULTS)
            cfg["session_id"] = sid
            cfg["session_name"] = clean_name
            reg_sum = "Ялта"
            if preset_id:
                preset = regions.get_preset(preset_id)
                if not preset:
                    raise ValueError(f"Неизвестный пресет города: {preset_id}")
                cfg["region"] = regions.build_region_from_preset(preset)
                reg_sum = preset["display_name"]
                if isinstance(preset.get("sites"), dict):
                    for sn, sv in preset["sites"].items():
                        if sn in cfg["sites"]:
                            cfg["sites"][sn].update(sv)
            if isinstance(region, dict):
                cfg["region"] = copy.deepcopy(region)
                reg_sum = str(region.get("display_name") or region.get("short_name") or reg_sum)
            if isinstance(filters, dict):
                cfg["filters"].update(filters)
            if isinstance(sites, dict):
                for sn, sv in sites.items():
                    if sn in cfg["sites"] and isinstance(sv, dict):
                        cfg["sites"][sn].update(sv)
                        if "bbox" in sv and not sv.get("bbox"):
                            cfg["sites"][sn].pop("bbox", None)
                        if sn == "cian" and "regions" in sv and not sv.get("regions"):
                            cfg["sites"]["cian"].pop("regions", None)
            settings.sync_zone_fields(cfg, prefer="region")

            # Сохраняем только session keys в settings.json новой сессии (не перезаписывая DEVICE_FILE)
            s_only = {k: cfg[k] for k in settings.SESSION_KEYS if k in cfg}
            (sd / "settings.json").write_text(json.dumps(s_only, ensure_ascii=False, indent=2), encoding="utf-8")

            # Инициализируем пустую схему БД новой сессии
            con = db.connect(db_file=sd / "realty.db")
            con.close()

            now = _now_iso()
            ctx = SessionContext(
                id=sid,
                name=clean_name,
                slug=final_slug,
                dir=rel_dir,
                region_summary=reg_sum,
                created_at=now,
                last_used_at=now,
            )
            self._sessions[ctx.id] = ctx
            self._save_registry()

            if switch:
                return self.switch_session(ctx.id)
            return ctx

    def _apply_paths(self, ctx):
        sd = self.session_dir(ctx)
        sd.mkdir(parents=True, exist_ok=True)
        (sd / "images").mkdir(parents=True, exist_ok=True)
        (sd / "backups").mkdir(parents=True, exist_ok=True)

        db.DB_FILE = sd / "realty.db"
        db.reset()
        settings.SETTINGS_FILE = sd / "settings.json"
        images.IMAGES = sd / "images"
        transfer.DB_DIR = sd
        transfer.IMAGES = sd / "images"
        transfer.BACKUPS = sd / "backups"

        if ctx.dir == ".":
            BASE_LOGS_DIR.mkdir(parents=True, exist_ok=True)
            runlog.redirect_logs_dir(BASE_LOGS_DIR)
            sched_path = BASE_DATA_DIR / "schedule.json"
        else:
            s_logs = sd / "logs"
            s_logs.mkdir(parents=True, exist_ok=True)
            runlog.redirect_logs_dir(s_logs)
            sched_path = sd / "schedule.json"

        scheduler.FILE = sched_path
        runner.manager.reset_for_session(ctx.id)

        # Обновляем расписание в server, если уже инициализировано
        try:
            from . import server
            if getattr(server, "_scheduler", None) is not None:
                server._scheduler.reload_file(sched_path)
        except Exception:
            pass

        # Синхронизируем LAN (зеркало пиров, history, уведомление)
        try:
            from . import lan_sync
            if hasattr(lan_sync, "on_session_switched"):
                lan_sync.on_session_switched(ctx)
        except Exception:
            pass

    def switch_session(self, sid):
        with self._lock:
            self._load_or_init()
            if runner.manager.any_running():
                raise RuntimeError("Идёт сбор данных — переключить сессию можно после его окончания")
            ctx = self._sessions.get(str(sid))
            if not ctx:
                raise KeyError(f"Сессия не найдена: {sid}")
            self._active_id = ctx.id
            ctx.last_used_at = _now_iso()
            self._apply_paths(ctx)
            self._save_registry()
            return ctx

    def rename_session(self, sid, new_name):
        clean = str(new_name or "").strip()
        if not clean:
            raise ValueError("Название сессии не может быть пустым")
        with self._lock:
            self._load_or_init()
            ctx = self._sessions.get(str(sid))
            if not ctx:
                raise KeyError(f"Сессия не найдена: {sid}")
            ctx.name = clean
            sf = self.session_dir(ctx) / "settings.json"
            if sf.exists():
                try:
                    raw = json.loads(sf.read_text(encoding="utf-8"))
                    raw["session_name"] = clean
                    sf.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
                except (OSError, ValueError):
                    pass
            self._save_registry()
            return ctx

    def delete_session(self, sid, *, delete_files=True):
        with self._lock:
            self._load_or_init()
            sid_s = str(sid)
            ctx = self._sessions.get(sid_s)
            if not ctx:
                raise KeyError(f"Сессия не найдена: {sid}")
            if len(self._sessions) <= 1:
                raise ValueError("Нельзя удалить единственную сессию")
            if sid_s == self._active_id:
                if runner.manager.any_running():
                    raise RuntimeError("Идёт сбор данных — удалить активную сессию можно после его окончания")
                other_id = next(k for k in self._sessions if k != sid_s)
                self.switch_session(other_id)
            sd = self.session_dir(ctx)
            del self._sessions[sid_s]
            self._save_registry()
            # Legacy папку database/ не удаляем целиком ради безопасности
            if delete_files and ctx.dir != "." and sd.exists():
                shutil.rmtree(sd, ignore_errors=True)
            return True


manager = SessionManager()

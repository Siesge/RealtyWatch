"""Экспорт и импорт базы одним .zip: realty.db + images/ + settings.json + manifest.json.

Импорт:
  new_session — создать новую независимую сессию со всеми границами, фильтрами и настройками из архива;
  merge       — объединить с текущей сессией: настройки текущей сессии сохраняются, новые объявления добавляются,
                по существующим берётся более свежая версия без затирания заполненных полей, история цен, события,
                прогоны и отметки объединяются, зоны и отсев пересчитываются по текущим границам;
  replace     — заменить текущую сессию целиком (с сохранением локального device_id и session_id).
Перед изменением текущей сессии (merge/replace) её база копируется в backups/.
"""
import copy
import json
import re
import shutil
import sqlite3
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

from . import db, dedupe, geo, history, rules, settings, trash
from .paths import BACKUPS, DB_DIR, IMAGES

FORMAT = "realtywatch-db"
VERSION = 1
_TEXT_PRESERVE_COLS = frozenset({"address", "description", "photo", "renovation", "renovation_raw", "building_type"})
_NUM_PRESERVE_COLS = frozenset({"lat", "lon", "build_year", "floors", "kitchen_area", "living_area", "plot_area"})


def _stamp():
    return datetime.now().strftime("%Y-%m-%d_%H%M")


def _sanitize_session_settings(raw: dict | None) -> dict:
    """Оставляет строго сессионные ключи (settings.SESSION_KEYS), отбрасывая устройство/LAN/браузер/сервер."""
    if not isinstance(raw, dict):
        return {}
    out = {}
    for k in settings.SESSION_KEYS:
        if k in raw:
            out[k] = copy.deepcopy(raw[k])
    for dk in settings.DEVICE_KEYS:
        out.pop(dk, None)
    if "filters" in out and isinstance(out["filters"], dict):
        out["filters"] = settings.normalize_filters(out["filters"])
    if "region" in out or "zone" in out:
        prefer = "zone" if ("zone" in raw and "region" not in raw) else "region"
        settings.sync_zone_fields(out, prefer=prefer)
    return out


def _active_session_ctx():
    """Возвращает активный SessionContext, только если его папка совпадает с текущим transfer.DB_DIR."""
    try:
        from . import sessions

        ctx = sessions.manager.get_active()
        if sessions.manager.session_dir(ctx).resolve() == DB_DIR.resolve():
            return ctx
    except Exception:
        pass
    return None


def _current_session_meta(s_cfg: dict | None, has_settings: bool) -> dict:
    ctx = _active_session_ctx()
    cfg = s_cfg or {}
    reg = cfg.get("region") if isinstance(cfg.get("region"), dict) else {}
    reg_sum = str(
        reg.get("display_name")
        or reg.get("short_name")
        or (ctx.region_summary if ctx else "")
        or ""
    )
    return {
        "id": str(ctx.id if ctx else (cfg.get("session_id") or "")).strip() or None,
        "name": str(ctx.name if ctx else (cfg.get("session_name") or "")).strip(),
        "slug": str(ctx.slug if ctx else "").strip(),
        "region_summary": reg_sum,
        "created_at": str(ctx.created_at if ctx else "").strip(),
        "has_settings": bool(has_settings),
    }


def _reclassify_all(con, cfg: dict):
    """Пересчитывает zone, excluded и flags для всех объявлений по ТЕКУЩИМ границам и фильтрам сессии."""
    updates = []
    reg = cfg.get("region")
    for r in con.execute("SELECT * FROM listings").fetchall():
        item = dict(r)
        item["flags"] = {}
        item["zone"] = geo.classify(item, cfg["zone"], region=reg)
        reasons = rules.evaluate(item, cfg["filters"], region=reg)
        updates.append((
            item["zone"],
            "; ".join(reasons) or None,
            json.dumps(item["flags"], ensure_ascii=False),
            item["source"],
            item["source_id"],
        ))
    if updates:
        con.executemany(
            "UPDATE listings SET zone=?, excluded=?, flags=? WHERE source=? AND source_id=?",
            updates,
        )
        con.commit()
    return len(updates)


def default_name():
    ctx = _active_session_ctx()
    if ctx and ctx.slug and ctx.slug != "default":
        safe_slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", str(ctx.slug)).strip("-")[:40]
        if safe_slug:
            return f"RealtyWatch_{safe_slug}_{_stamp()}.zip"
    return f"RealtyWatch_база_{_stamp()}.zip"


def _snapshot(dest):
    """Согласованная копия базы (даже во время записи) через backup API SQLite."""
    src = db.connect()
    history.ensure_snapshots_fresh(src)
    out = sqlite3.connect(dest)
    src.backup(out)
    out.close()
    src.close()


def _safe_size(p: Path) -> int:
    try:
        return p.stat().st_size
    except OSError:
        return 0


def stats():
    con = db.connect()
    r = con.execute("""SELECT COUNT(*) n, COUNT(DISTINCT object_id) objects, SUM(excluded IS NULL AND active=1) passing,
                       (SELECT COUNT(*) FROM likes) likes FROM listings""").fetchone()
    manual_merges = len(dedupe.active_manual_merges(con)[0])
    con.close()
    img_files = [p for p in IMAGES.rglob("*") if p.is_file() and p.suffix != ".part"]
    db_size = sum(_safe_size(p) for p in DB_DIR.glob("realty.db*") if not p.name.lower().endswith(".tmp"))
    backups = sorted(BACKUPS.glob("*.zip"), key=lambda p: p.stat().st_mtime) if BACKUPS.exists() else []
    last = backups[-1] if backups else None
    return {"listings": r["n"], "objects": r["objects"], "passing": r["passing"] or 0, "likes": r["likes"],
            "manual_merges": manual_merges,
            "images": len(img_files), "size_mb": round((db_size + sum(_safe_size(p) for p in img_files)) / 2**20, 1),
            "folder": str(DB_DIR), "backups": len(backups),
            "last_backup": {"name": last.name, "ts": datetime.fromtimestamp(last.stat().st_mtime).isoformat(timespec="seconds"),
                            "mb": round(last.stat().st_size / 2**20, 1)} if last else None}


def export_zip(dest, with_images=True):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    ctx = _active_session_ctx()
    raw_cfg = settings.load(settings_file=DB_DIR / "settings.json")
    s_only = _sanitize_session_settings(raw_cfg)
    if ctx is not None:
        s_only["session_id"] = ctx.id
        s_only["session_name"] = ctx.name
    session_meta = _current_session_meta(s_only, has_settings=True)
    with tempfile.TemporaryDirectory() as tmp:
        snap = Path(tmp) / "realty.db"
        _snapshot(snap)
        with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
            z.write(snap, "realty.db")
            z.writestr("settings.json", json.dumps(s_only, ensure_ascii=False, indent=2))
            if with_images:
                for p in IMAGES.rglob("*"):
                    if p.is_file() and p.suffix != ".part":
                        # фото уже сжаты — не тратим время на повторное сжатие
                        z.write(p, "images/" + p.relative_to(IMAGES).as_posix(), compress_type=zipfile.ZIP_STORED)
            z.writestr(
                "manifest.json",
                json.dumps(
                    {
                        "format": FORMAT,
                        "version": VERSION,
                        "exported_at": datetime.now().isoformat(timespec="seconds"),
                        "session": session_meta,
                        **{k: v for k, v in stats().items() if k != "folder"},
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
            )
    return str(dest)


def backup(reason, with_images=False):
    """Резервная копия базы в database/backups перед опасной операцией (импорт, очистка)."""
    BACKUPS.mkdir(parents=True, exist_ok=True)
    return export_zip(BACKUPS / f"{reason}_{_stamp()}.zip", with_images=with_images)


def _label(name):
    """«перед_очисткой_2026-11-07_1130.zip» → «перед очисткой»."""
    return re.sub(r"_\d{4}-\d{2}-\d{2}_\d{4}\.zip$", "", name).replace("_", " ")


def _peek(path):
    """Что внутри копии: годится ли она для восстановления и есть ли в ней фотографии."""
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
    except (OSError, zipfile.BadZipFile):
        return {"ok": False, "images": False}
    return {"ok": "realty.db" in names, "images": any(n.startswith("images/") and not n.endswith("/") for n in names)}


def backups():
    """Резервные копии, новые сверху: сколько их, сколько занимают и что в каждой."""
    items = []
    for p in sorted(BACKUPS.glob("*.zip"), key=lambda x: x.stat().st_mtime, reverse=True) if BACKUPS.exists() else []:
        st = p.stat()
        items.append({"name": p.name, "label": _label(p.name), "bytes": st.st_size,
                      "mb": round(st.st_size / 2**20, 1),
                      "ts": datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"), **_peek(p)})
    total = sum(i["bytes"] for i in items)
    return {"items": items, "count": len(items), "bytes": total, "mb": round(total / 2**20, 1),
            "folder": str(BACKUPS), "trash": trash.available(BACKUPS if BACKUPS.exists() else DB_DIR)}


def backup_path(name):
    """Путь копии по имени файла. Только файл .zip из database/backups — чужого пути сюда не передать."""
    p = (BACKUPS / name).resolve()
    if p.parent != BACKUPS.resolve() or p.suffix.lower() != ".zip" or not p.is_file():
        raise ValueError(f"нет такой резервной копии: {name}")
    return p


def delete_backups(names=None):
    """Удаляет резервные копии (по умолчанию все) — в корзину, если на диске она есть, иначе насовсем."""
    chosen = [i for i in backups()["items"] if names is None or i["name"] in set(names)]
    paths = [backup_path(i["name"]) for i in chosen]
    n, trashed = trash.delete(paths)
    freed = sum(i["bytes"] for i, p in zip(chosen, paths) if not p.exists())
    return {"deleted": n, "mb": round(freed / 2**20, 1), "trash": trashed, "left": backups()["count"]}


def restore(name):
    """Восстановление из резервной копии: база, настройки поиска и фото из неё заменяют нынешние.
    Нынешнее состояние перед заменой тоже уходит в копию, так что откатиться можно и обратно."""
    res = import_zip(backup_path(name), mode="replace", before="перед_восстановлением")
    res["restored"] = name
    return res


def _check(z):
    names = set(z.namelist())
    if "realty.db" not in names:
        raise ValueError("В архиве нет realty.db — это не экспорт RealtyWatch")
    if "manifest.json" in names:
        m = json.loads(z.read("manifest.json"))
        if m.get("format") != FORMAT:
            raise ValueError("Неизвестный формат архива")
        return m
    return {}


def _extract_images(z, overwrite, dest_dir=None):
    base = Path(dest_dir) if dest_dir is not None else IMAGES
    base_res = base.resolve()
    n = 0
    for name in z.namelist():
        if name.startswith("images/") and not name.endswith("/"):
            rel = name[len("images/"):].replace("\\", "/")
            if not rel or rel.startswith("/") or ".." in Path(rel).parts:
                continue
            target = (base / rel).resolve()
            if base_res not in target.parents:
                continue
            if target.exists() and not overwrite:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(name) as src, open(target, "wb") as out:
                shutil.copyfileobj(src, out)
            n += 1
    return n


def _suggest_session_name(base_name: str, existing_names_low: set[str]) -> str:
    clean = str(base_name or "").strip() or f"Импорт {datetime.now():%Y-%m-%d}"
    if clean.lower() not in existing_names_low:
        return clean
    cand = f"{clean} (импорт)"
    if cand.lower() not in existing_names_low:
        return cand
    idx = 2
    while f"{clean} (импорт {idx})".lower() in existing_names_low:
        idx += 1
    return f"{clean} (импорт {idx})"


def _read_zip_settings(z) -> tuple[dict, bool]:
    if "settings.json" not in z.namelist():
        return {}, False
    try:
        raw = json.loads(z.read("settings.json"))
    except (ValueError, UnicodeDecodeError):
        return {}, False
    if not isinstance(raw, dict):
        return {}, False
    return _sanitize_session_settings(raw), True


def inspect_zip(path):
    """Безопасный предпросмотр архива базы (строго чтение — работает даже во время сбора)."""
    from . import sessions

    p = Path(path)
    if not p.is_file():
        raise ValueError(f"Файл не найден: {p}")
    size_mb = round(_safe_size(p) / 2**20, 2)
    with zipfile.ZipFile(p) as z:
        manifest = _check(z)
        img_n = sum(1 for n in z.namelist() if n.startswith("images/") and not n.endswith("/"))
        imp_s, has_settings = _read_zip_settings(z)
        with tempfile.TemporaryDirectory() as tmp:
            z.extract("realty.db", tmp)
            db_path = Path(tmp) / "realty.db"
            rcon = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
            try:
                listings_n = 0
                objects_n = 0
                likes_n = 0
                try:
                    listings_n = int(rcon.execute("SELECT COUNT(*) FROM listings").fetchone()[0])
                    cols = {r[1] for r in rcon.execute("PRAGMA table_info(listings)")}
                    if "object_id" in cols:
                        objects_n = int(rcon.execute("SELECT COUNT(DISTINCT object_id) FROM listings").fetchone()[0])
                    else:
                        objects_n = listings_n
                except sqlite3.Error:
                    pass
                try:
                    likes_n = int(rcon.execute("SELECT COUNT(*) FROM likes").fetchone()[0])
                except sqlite3.Error:
                    likes_n = 0
            finally:
                rcon.close()

    m_sess = manifest.get("session") if isinstance(manifest.get("session"), dict) else {}
    reg = imp_s.get("region") if isinstance(imp_s.get("region"), dict) else {}
    sess_id = str(m_sess.get("id") or imp_s.get("session_id") or "").strip() or None
    sess_name = str(m_sess.get("name") or imp_s.get("session_name") or "").strip()
    sess_slug = str(m_sess.get("slug") or "").strip()
    sess_reg = str(
        m_sess.get("region_summary")
        or reg.get("display_name")
        or reg.get("short_name")
        or ""
    ).strip()
    sess_info = {
        "id": sess_id,
        "name": sess_name,
        "slug": sess_slug,
        "region_summary": sess_reg,
        "created_at": str(m_sess.get("created_at") or "").strip(),
        "has_settings": bool(m_sess.get("has_settings", has_settings)),
    }

    all_info = sessions.manager.list_sessions()
    act_ctx = sessions.manager.get_active()
    active_session = {
        "id": act_ctx.id,
        "name": act_ctx.name,
        "slug": act_ctx.slug,
        "region_summary": act_ctx.region_summary,
    }
    sess_list = all_info.get("sessions") or []
    existing_by_id = None
    existing_by_name = None
    existing_names_low = set()
    for it in sess_list:
        nm_low = str(it.get("name") or "").strip().lower()
        if nm_low:
            existing_names_low.add(nm_low)
        if sess_id and it.get("id") == sess_id and existing_by_id is None:
            existing_by_id = {"id": it["id"], "name": it["name"]}
        if sess_name and nm_low == sess_name.lower() and existing_by_name is None:
            existing_by_name = {"id": it["id"], "name": it["name"]}

    matches_active = bool(sess_id and sess_id == act_ctx.id)

    base_name = sess_name or sess_reg
    if not base_name:
        stem = p.stem
        stem = re.sub(r"^RealtyWatch_", "", stem, flags=re.I)
        stem = re.sub(r"_\d{4}-\d{2}-\d{2}_\d{4}$", "", stem)
        stem = stem.strip(" _-")
        if stem and stem.lower() not in ("база", "database", "export"):
            base_name = stem
    suggested_new_name = _suggest_session_name(base_name, existing_names_low)

    if matches_active:
        recommended_mode = "merge"
    elif sess_id or sess_name or has_settings:
        recommended_mode = "new_session"
    else:
        recommended_mode = "merge"

    return {
        "format": manifest.get("format") or FORMAT,
        "version": manifest.get("version") or VERSION,
        "exported_at": manifest.get("exported_at"),
        "listings": listings_n,
        "objects": objects_n,
        "likes": likes_n,
        "images": img_n,
        "size_mb": size_mb,
        "session": sess_info,
        "active_session": active_session,
        "matches_active": matches_active,
        "existing_by_id": existing_by_id,
        "existing_by_name": existing_by_name,
        "suggested_new_name": suggested_new_name,
        "recommended_mode": recommended_mode,
    }


def _import_as_new_session(path, new_session_name=None, switch=True):
    from . import sessions

    p = Path(path)
    info = inspect_zip(p)
    prev_active_id = sessions.manager.get_active().id
    local_ident = settings.ensure_device_identity()
    target_name = str(new_session_name or "").strip() or info["suggested_new_name"]

    with zipfile.ZipFile(p) as z:
        manifest = _check(z)
        imp_s, _ = _read_zip_settings(z)
        # Создаём новую сессию строго с новым уникальным session_id (session_id=None)
        new_ctx = sessions.manager.create_session(
            target_name,
            region=imp_s.get("region"),
            filters=imp_s.get("filters"),
            sites=imp_s.get("sites"),
            slug=info["session"].get("slug") or None,
            switch=False,
        )
        switched = False
        try:
            new_sd = sessions.manager.session_dir(new_ctx)
            # Сохраняем полные санитизированные сессионные настройки с новым session_id / session_name
            final_cfg = copy.deepcopy(settings.DEFAULTS)
            for k in settings.SESSION_KEYS:
                if k in imp_s and k not in ("session_id", "session_name"):
                    if isinstance(imp_s[k], dict) and isinstance(final_cfg.get(k), dict):
                        final_cfg[k].update(copy.deepcopy(imp_s[k]))
                    else:
                        final_cfg[k] = copy.deepcopy(imp_s[k])
            if isinstance(imp_s.get("sites"), dict):
                final_cfg["sites"] = copy.deepcopy(final_cfg.get("sites") or {})
                for sn, sv in imp_s["sites"].items():
                    if sn in final_cfg["sites"] and isinstance(sv, dict):
                        final_cfg["sites"][sn].update(copy.deepcopy(sv))
            final_cfg["session_id"] = new_ctx.id
            final_cfg["session_name"] = new_ctx.name
            s_only = _sanitize_session_settings(final_cfg)
            (new_sd / "settings.json").write_text(
                json.dumps(s_only, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            reg_disp = str((s_only.get("region") or {}).get("display_name") or "").strip()
            if reg_disp:
                new_ctx.region_summary = reg_disp
                sessions.manager._save_registry()

            with tempfile.TemporaryDirectory() as tmp:
                z.extract("realty.db", tmp)
                imported = Path(tmp) / "realty.db"
                src = sqlite3.connect(imported)
                dst = sqlite3.connect(new_sd / "realty.db")
                try:
                    src.backup(dst)
                finally:
                    dst.close()
                    src.close()

            ncon = db.connect(db_file=new_sd / "realty.db")
            try:
                db.migrate(ncon)
                ncon.execute("INSERT OR REPLACE INTO meta VALUES('device_id', ?)", (local_ident["device_id"],))
                try:
                    ncon.execute("DELETE FROM sync_peers")
                    ncon.execute("DELETE FROM sync_outbox")
                except sqlite3.Error:
                    pass
                ncon.commit()
            finally:
                ncon.close()

            img_n = _extract_images(z, overwrite=True, dest_dir=new_sd / "images")

            if switch:
                sessions.manager.switch_session(new_ctx.id)
                switched = True
                con = db.connect()
                try:
                    objects = dedupe.rebuild(con)
                    history.rebuild_snapshots(con)
                    history.backfill(con)
                    con.execute("INSERT OR REPLACE INTO meta VALUES('dedupe_rules', ?)", (str(dedupe.RULES_VERSION),))
                    con.commit()
                    added = int(con.execute("SELECT COUNT(*) FROM listings").fetchone()[0])
                finally:
                    con.close()
            else:
                orig_sf = settings.SETTINGS_FILE
                settings.SETTINGS_FILE = new_sd / "settings.json"
                con = db.connect(db_file=new_sd / "realty.db")
                try:
                    objects = dedupe.rebuild(con)
                    history.rebuild_snapshots(con)
                    history.backfill(con)
                    con.execute("INSERT OR REPLACE INTO meta VALUES('dedupe_rules', ?)", (str(dedupe.RULES_VERSION),))
                    con.commit()
                    added = int(con.execute("SELECT COUNT(*) FROM listings").fetchone()[0])
                finally:
                    con.close()
                    settings.SETTINGS_FILE = orig_sf
        except Exception:
            if switched:
                try:
                    sessions.manager.switch_session(prev_active_id)
                except Exception:
                    pass
            try:
                sessions.manager.delete_session(new_ctx.id, delete_files=True)
            except Exception:
                pass
            raise

    return {
        "mode": "new_session",
        "session": new_ctx.to_dict(),
        "switched": bool(switch),
        "added": added,
        "updated": 0,
        "images": img_n,
        "objects": objects,
        "backup": None,
        "exported_at": manifest.get("exported_at"),
    }


def import_zip(path, mode="merge", before="перед_импортом", new_session_name=None, switch=True):
    if mode not in ("merge", "replace", "new_session"):
        raise ValueError(f"Неизвестный режим импорта: {mode}")
    if mode == "new_session":
        return _import_as_new_session(path, new_session_name=new_session_name, switch=switch)
    path = Path(path)
    with zipfile.ZipFile(path) as z:
        manifest = _check(z)
        saved = backup(before)  # фото при импорте не удаляются — копируем только базу
        with tempfile.TemporaryDirectory() as tmp:
            z.extract("realty.db", tmp)
            imported = Path(tmp) / "realty.db"
            icon = sqlite3.connect(imported)
            db.migrate(icon)  # старый экспорт → текущая схема
            icon.close()
            if mode == "replace":
                result = _replace(imported, z)
            else:
                result = _merge(imported)
        result["images"] = _extract_images(z, overwrite=mode == "replace")
    con = db.connect()
    try:
        if mode == "merge":
            _reclassify_all(con, settings.load())
        result["objects"] = dedupe.rebuild(con)
        history.rebuild_snapshots(con)
        history.backfill(con)
        con.execute("INSERT OR REPLACE INTO meta VALUES('dedupe_rules', ?)", (str(dedupe.RULES_VERSION),))
        con.commit()
    finally:
        con.close()
    result.update(backup=saved, mode=mode, exported_at=manifest.get("exported_at"))
    return result


def _replace(imported, z):
    # Сохраняем собственную сетевую идентичность, сопряжённые устройства ЭТОГО компьютера
    # и session_id/session_name текущей сессии!
    prev_cfg = settings.load()
    prev_lan = dict(prev_cfg.get("lan") or {})
    prev_srv = dict(prev_cfg.get("server") or {})
    prev_sid = prev_cfg.get("session_id")
    prev_sname = prev_cfg.get("session_name")
    prev_con = db.connect()
    try:
        prev_ident = settings.ensure_device_identity(prev_con)
        try:
            prev_peers = [dict(r) for r in prev_con.execute("SELECT * FROM sync_peers")]
        except sqlite3.Error:
            prev_peers = []
    finally:
        prev_con.close()

    src = sqlite3.connect(imported)
    dst = db.connect()
    try:
        src.backup(dst)  # перезаписывает текущую базу содержимым импортируемой
    finally:
        dst.close()
        src.close()
    db.reset()
    imp_s, has_s = _read_zip_settings(z)
    if has_s:
        merged_cfg = copy.deepcopy(prev_cfg)
        for k in settings.SESSION_KEYS:
            if k in imp_s and k not in ("session_id", "session_name"):
                merged_cfg[k] = copy.deepcopy(imp_s[k])
        if prev_sid:
            merged_cfg["session_id"] = prev_sid
        if prev_sname:
            merged_cfg["session_name"] = prev_sname
        elif imp_s.get("session_name"):
            merged_cfg["session_name"] = imp_s["session_name"]
        merged_lan = dict(merged_cfg.get("lan") or {})
        merged_lan.update({
            "enabled": bool(prev_lan.get("enabled", merged_lan.get("enabled", False))),
            "port": prev_lan.get("port", merged_lan.get("port", 8766)),
            "auto_discovery": bool(prev_lan.get("auto_discovery", merged_lan.get("auto_discovery", True))),
            "device_id": prev_ident["device_id"],
            "device_name": prev_ident["device_name"],
            "machine_fp": settings.machine_fingerprint(),
        })
        merged_cfg["lan"] = merged_lan
        if prev_srv:
            merged_cfg["server"] = prev_srv
        settings.save(merged_cfg)
        ctx = _active_session_ctx()
        if ctx is not None:
            reg_disp = str((merged_cfg.get("region") or {}).get("display_name") or "").strip()
            if reg_disp:
                from . import sessions

                ctx.region_summary = reg_disp
                sessions.manager._save_registry()

    con = db.connect()
    try:
        con.execute("INSERT OR REPLACE INTO meta VALUES('device_id', ?)", (prev_ident["device_id"],))
        try:
            con.execute("DELETE FROM sync_peers")
            con.execute("DELETE FROM sync_outbox")
            for p in prev_peers:
                cols = [k for k in p.keys()]
                ph = ",".join("?" * len(cols))
                con.execute(f"INSERT OR REPLACE INTO sync_peers({','.join(cols)}) VALUES({ph})", [p[c] for c in cols])
        except sqlite3.Error:
            pass
        con.commit()
        n = con.execute("SELECT COUNT(*) FROM listings").fetchone()[0]
    finally:
        con.close()
    return {"added": n, "updated": 0}


def _merge(imported):
    con = db.connect()
    try:
        con.execute("ATTACH DATABASE ? AS imp", (str(imported),))
        main_cols = [r[1] for r in con.execute("PRAGMA main.table_info(listings)")]
        imp_cols = {r[1] for r in con.execute("PRAGMA imp.table_info(listings)")}
        cols = [c for c in main_cols if c in imp_cols and c != "object_id"]
        col_list = ",".join(cols)
        added = con.execute(f"""INSERT INTO listings({col_list}) SELECT {col_list} FROM imp.listings i
            WHERE NOT EXISTS (SELECT 1 FROM listings m WHERE m.source=i.source AND m.source_id=i.source_id)""").rowcount
        upd_cols = [c for c in cols if c not in ("source", "source_id", "first_seen", "imported_only")]
        set_exprs = []
        for c in upd_cols:
            if c in _TEXT_PRESERVE_COLS:
                set_exprs.append(
                    f"{c}=(SELECT CASE WHEN i.{c} IS NOT NULL AND TRIM(CAST(i.{c} AS TEXT)) != '' "
                    f"THEN i.{c} ELSE listings.{c} END "
                    f"FROM imp.listings i WHERE i.source=listings.source AND i.source_id=listings.source_id)"
                )
            elif c in _NUM_PRESERVE_COLS:
                set_exprs.append(
                    f"{c}=(SELECT COALESCE(i.{c}, listings.{c}) "
                    f"FROM imp.listings i WHERE i.source=listings.source AND i.source_id=listings.source_id)"
                )
            elif c == "details_fetched":
                set_exprs.append(
                    f"details_fetched=(SELECT MAX(COALESCE(listings.details_fetched, 0), COALESCE(i.details_fetched, 0)) "
                    f"FROM imp.listings i WHERE i.source=listings.source AND i.source_id=listings.source_id)"
                )
            else:
                set_exprs.append(
                    f"{c}=(SELECT i.{c} FROM imp.listings i WHERE i.source=listings.source AND i.source_id=listings.source_id)"
                )
        updated = con.execute(
            f"""UPDATE listings SET {",".join(set_exprs)}
            WHERE EXISTS (SELECT 1 FROM imp.listings i WHERE i.source=listings.source AND i.source_id=listings.source_id
                          AND i.last_seen > listings.last_seen)"""
        ).rowcount
        # Если в импортируемой записи уже есть details_fetched=1, а в текущей ещё 0 (даже при более старом last_seen),
        # аккуратно добираем недостающие детальные поля и поднимаем флаг details_fetched=1.
        if "details_fetched" in imp_cols:
            fill_exprs = []
            for c in upd_cols:
                if c in _TEXT_PRESERVE_COLS:
                    fill_exprs.append(
                        f"{c}=(SELECT CASE WHEN listings.{c} IS NULL OR TRIM(CAST(listings.{c} AS TEXT)) = '' "
                        f"THEN i.{c} ELSE listings.{c} END "
                        f"FROM imp.listings i WHERE i.source=listings.source AND i.source_id=listings.source_id)"
                    )
                elif c in _NUM_PRESERVE_COLS:
                    fill_exprs.append(
                        f"{c}=(SELECT COALESCE(listings.{c}, i.{c}) "
                        f"FROM imp.listings i WHERE i.source=listings.source AND i.source_id=listings.source_id)"
                    )
            fill_exprs.append("details_fetched=1")
            con.execute(
                f"""UPDATE listings SET {",".join(fill_exprs)}
                WHERE COALESCE(details_fetched, 0) = 0
                  AND EXISTS (SELECT 1 FROM imp.listings i WHERE i.source=listings.source AND i.source_id=listings.source_id
                              AND COALESCE(i.details_fetched, 0) = 1)"""
            )
        if "imported_only" in imp_cols:
            con.execute("""UPDATE listings SET imported_only=0
                WHERE COALESCE(imported_only, 0) != 0
                  AND EXISTS (SELECT 1 FROM imp.listings i
                              WHERE i.source=listings.source AND i.source_id=listings.source_id
                                AND COALESCE(i.imported_only, 0)=0)""")
        con.execute("""UPDATE listings SET first_seen = (SELECT MIN(i.first_seen) FROM imp.listings i
            WHERE i.source=listings.source AND i.source_id=listings.source_id AND i.first_seen < listings.first_seen)
            WHERE EXISTS (SELECT 1 FROM imp.listings i WHERE i.source=listings.source AND i.source_id=listings.source_id
                          AND i.first_seen < listings.first_seen)""")
        con.execute("""INSERT INTO price_history SELECT * FROM imp.price_history i WHERE NOT EXISTS
            (SELECT 1 FROM price_history p WHERE p.source=i.source AND p.source_id=i.source_id AND p.ts=i.ts AND p.price=i.price)""")
        con.execute("""INSERT INTO runs(source, mode, started, finished, status, pages, found, new, changed, removed, message,
                                         declared, collected, requests)
            SELECT source, mode, started, finished, status, pages, found, new, changed, removed, message,
                   declared, collected, requests FROM imp.runs i
            WHERE NOT EXISTS (SELECT 1 FROM runs r WHERE r.source=i.source AND r.started=i.started)""")
        if con.execute("SELECT 1 FROM imp.sqlite_master WHERE type='table' AND name='events'").fetchone():
            con.execute("""INSERT INTO events(ts, run_id, source, source_id, kind, old_value, new_value, note, baseline)
                SELECT i.ts,
                       (SELECT r.id FROM runs r JOIN imp.runs ir ON r.source=ir.source AND r.started=ir.started
                        WHERE ir.id=i.run_id LIMIT 1),
                       i.source, i.source_id, i.kind, i.old_value, i.new_value, i.note, COALESCE(i.baseline, 0)
                FROM imp.events i
                WHERE NOT EXISTS (
                    SELECT 1 FROM events e
                    WHERE e.source=i.source AND e.source_id=i.source_id AND e.kind=i.kind AND e.ts=i.ts
                      AND COALESCE(e.old_value, -1)=COALESCE(i.old_value, -1)
                      AND COALESCE(e.new_value, -1)=COALESCE(i.new_value, -1)
                )""")
        con.execute("INSERT OR IGNORE INTO likes SELECT * FROM imp.likes")
        if con.execute("SELECT 1 FROM imp.sqlite_master WHERE type='table' AND name='dislikes'").fetchone():
            con.execute("INSERT OR IGNORE INTO dislikes SELECT * FROM imp.dislikes")  # в старых архивах таблицы нет
        if con.execute("SELECT 1 FROM imp.sqlite_master WHERE type='table' AND name='notes'").fetchone():
            con.execute("""INSERT INTO notes(source, source_id, text, ts) SELECT i.source, i.source_id, i.text, i.ts FROM imp.notes i
                WHERE COALESCE(i.text, '') != ''
                  AND (NOT EXISTS (SELECT 1 FROM notes m WHERE m.source=i.source AND m.source_id=i.source_id)
                       OR COALESCE(i.ts, '') > COALESCE((SELECT m.ts FROM notes m WHERE m.source=i.source AND m.source_id=i.source_id), ''))
                ON CONFLICT(source, source_id) DO UPDATE SET text=excluded.text, ts=excluded.ts""")
        if con.execute("SELECT 1 FROM imp.sqlite_master WHERE type='table' AND name='imported_notes'").fetchone():
            con.execute("""INSERT INTO imported_notes(source, source_id, origin_id, origin_name, text, ts, updated_at, batch_id)
                SELECT i.source, i.source_id, i.origin_id, i.origin_name, i.text, i.ts, i.updated_at, NULL
                FROM imp.imported_notes i
                WHERE COALESCE(i.text, '') != ''
                  AND (NOT EXISTS (SELECT 1 FROM imported_notes m
                                   WHERE m.source=i.source AND m.source_id=i.source_id AND m.origin_id=i.origin_id)
                       OR COALESCE(i.updated_at, i.ts, '') > COALESCE(
                           (SELECT COALESCE(m.updated_at, m.ts, '') FROM imported_notes m
                            WHERE m.source=i.source AND m.source_id=i.source_id AND m.origin_id=i.origin_id), ''))
                ON CONFLICT(source, source_id, origin_id) DO UPDATE SET
                    origin_name=excluded.origin_name, text=excluded.text, ts=excluded.ts, updated_at=excluded.updated_at""")
        if con.execute("SELECT 1 FROM imp.sqlite_master WHERE type='table' AND name='manual_merges'").fetchone():
            _merge_manual_merges(con)
        con.commit()
        con.execute("DETACH DATABASE imp")
        return {"added": added, "updated": updated}
    finally:
        con.close()


def _merge_manual_merges(con):
    """Объединяет таблицы manual_merges основной и импортируемой баз без разрыва пересекающихся связок."""
    main_rows = [dict(r) for r in con.execute("SELECT source, source_id, group_id, is_primary, ts FROM manual_merges")]
    imp_rows = [dict(r) for r in con.execute("SELECT source, source_id, group_id, is_primary, ts FROM imp.manual_merges")]
    if not imp_rows:
        return
    if not main_rows:
        con.executemany(
            "INSERT OR IGNORE INTO manual_merges(source, source_id, group_id, is_primary, ts) VALUES(?,?,?,?,?)",
            [(r["source"], r["source_id"], r["group_id"], r["is_primary"], r["ts"]) for r in imp_rows],
        )
        dedupe.clean_manual_merges(con)
        return
    by_key, by_tag, info = {}, {}, {}
    for side, src_rows in (("main", main_rows), ("imp", imp_rows)):
        for r in src_rows:
            k = (r["source"], str(r["source_id"]))
            tag = (side, r["group_id"])
            by_key.setdefault(k, set()).add(tag)
            by_tag.setdefault(tag, set()).add(k)
            info.setdefault(k, []).append((side, r))
    seen_k, used_gids, out = set(), set(), []
    for k0 in sorted(by_key):
        if k0 in seen_k:
            continue
        comp_keys, comp_tags = set(), set()
        stack = [k0]
        seen_k.add(k0)
        while stack:
            k = stack.pop()
            comp_keys.add(k)
            for tag in by_key[k]:
                if tag in comp_tags:
                    continue
                comp_tags.add(tag)
                for nk in by_tag[tag]:
                    if nk not in seen_k:
                        seen_k.add(nk)
                        stack.append(nk)
        if len(comp_keys) < 2:
            continue
        cands = [(1 if r["is_primary"] else 0, r["ts"] or "", 1 if side == "main" else 0, k, r["group_id"])
                 for k in comp_keys for side, r in info[k]]
        _, win_ts, _, prim_key, win_gid = max(cands)
        if win_gid in used_gids:
            win_gid = f"{prim_key[0]}:{prim_key[1]}"
        used_gids.add(win_gid)
        ts = max((r["ts"] or "" for k in comp_keys for _, r in info[k]), default=win_ts)
        for src, sid in sorted(comp_keys):
            out.append((src, sid, win_gid, 1 if (src, sid) == prim_key else 0, ts))
    con.execute("DELETE FROM manual_merges")
    con.executemany(
        "INSERT OR REPLACE INTO manual_merges(source, source_id, group_id, is_primary, ts) VALUES(?,?,?,?,?)", out
    )
    dedupe.clean_manual_merges(con)

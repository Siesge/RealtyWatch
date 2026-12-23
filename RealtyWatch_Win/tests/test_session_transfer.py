"""Тесты сессионного экспорта и импорта баз данных (.zip) — RealtyWatch v1.9.5:
- export_zip: санитизация settings.json (только SESSION_KEYS), manifest.session, slug в default_name;
- inspect_zip: новая сессия, совпадение по ID, совпадение по имени, legacy-архив без manifest.session;
- import_zip(mode="new_session"): полная изоляция, перенос настроек/БД/фото, сохранение device_id,
  очистка sync_peers/sync_outbox, откат при сбое;
- import_zip(mode="merge"): сценарий двух пользователей с разными границами A/B/C и фильтрами —
  настройки текущей сессии не перезаписываются, непустые поля и details_fetched сохраняются,
  events объединяются без дублей, zone и excluded пересчитываются по текущим границам;
- Playwright UI-тест: #btnImport -> предпросмотр -> «Создать новую сессию» и «Объединить с текущей сессией».
"""
import copy
import json
import socket
import sqlite3
import tempfile
import threading
import time
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import uvicorn

from app import db, dedupe, images, lan_sync, server, sessions, settings, tiles, transfer
from tests.support import Case, LocalBrowser, con, has_browser


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _simf_region(za_center, za_radius_m=1500, display_name="Симферополь — Саки"):
    return {
        "preset_id": "simf-custom",
        "display_name": display_name,
        "short_name": "Симферополь",
        "genitive_name": "Симферополя",
        "in_name": "Симферополе",
        "center": list(za_center),
        "zoom": 11,
        "address_strip_terms": ["россия", "республика крым", "симферополь"],
        "filter_outside_c": True,
        "zone_a": {
            "label": "Центр A",
            "short_label": "Центр A",
            "mode": "circle",
            "center": list(za_center),
            "radius_m": za_radius_m,
            "polygon": None,
        },
        "zone_b": {
            "label": "Город B",
            "short_label": "Город B",
            "mode": "circle",
            "source": "manual",
            "center": [44.952, 34.102],
            "radius_m": 15000,
            "polygon": None,
        },
        "zone_c": {
            "label": "Коридор C",
            "short_label": "Коридор C",
            "mode": "circle",
            "source": "manual",
            "center": [45.02, 33.88],
            "radius_m": 60000,
            "polygon": None,
        },
    }


def _seed_listing(c, source, sid, *, price=10_000_000, lat=44.952, lon=34.102, address="Симферополь, ул. Кирова, 1",
                  description="Евроремонт", zone="B", excluded=None, last_seen="2026-12-20T10:00:00",
                  first_seen="2026-12-01T10:00:00", details_fetched=0, renovation="euro", rooms=2, area=55.0):
    c.execute(
        """INSERT OR REPLACE INTO listings(
               source, source_id, url, title, price, price_m2, rooms, area, floor, floors,
               address, lat, lon, zone, renovation, description, excluded, details_fetched,
               property_type, first_seen, last_seen, active, imported_only
           ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1,0)""",
        (
            source, sid, f"https://example.test/{source}/{sid}", f"{rooms}-к, {area} м²",
            price, round(price / area), rooms, area, 3, 9,
            address, lat, lon, zone, renovation, description, excluded, details_fetched,
            "flat", first_seen, last_seen,
        ),
    )
    c.execute(
        "INSERT INTO price_history(source, source_id, ts, price) VALUES(?,?,?,?)",
        (source, sid, last_seen, price),
    )


class SessionTransferCoreTests(Case):
    def setUp(self):
        super().setUp()
        sessions.manager.ensure_initialized(apply_paths=True)

    def _start_server(self):
        lan_sync.stop()
        port = _free_port()
        uv_srv = uvicorn.Server(uvicorn.Config(server.app, host="127.0.0.1", port=port, log_level="error"))
        patcher = patch.object(tiles, "_fetch_url", return_value=(404, b""))
        patcher.start()
        self.addCleanup(patcher.stop)
        t = threading.Thread(target=uv_srv.run, daemon=True)
        t.start()
        self.addCleanup(lambda: setattr(uv_srv, "should_exit", True) or t.join(timeout=5.0))
        deadline = time.time() + 8.0
        while not uv_srv.started and time.time() < deadline:
            time.sleep(0.05)
        self.assertTrue(uv_srv.started)
        return port

    def test_export_sanitizes_settings_writes_manifest_session_and_slug_default_name(self):
        ctx = sessions.manager.create_session(
            "Симферополь — Саки",
            region=_simf_region([44.952, 34.102]),
            filters={"price_min": 5_000_000, "price_max": 12_000_000},
            switch=True,
        )
        cfg = settings.load()
        cfg["lan"] = {
            "enabled": True, "port": 8799, "auto_discovery": True,
            "device_id": "secret-dev-id", "device_name": "MyPC", "machine_fp": "deadbeef",
        }
        cfg["browser"] = {"window": "visible", "captcha_wait_min": 5, "auto_captcha": False}
        cfg["server"] = {"port": 9999}
        cfg["ui"] = {"tray_on_close": False, "tray_hint_shown": True}
        cfg["updates"] = {"auto_check": False, "interval": "month"}
        settings.save(cfg)

        # Записываем device ключи также прямо в settings.json, чтобы убедиться, что экспорт их вырезает
        raw_disk_before = json.loads(settings.SETTINGS_FILE.read_text(encoding="utf-8"))
        raw_disk_before["lan"] = cfg["lan"]
        raw_disk_before["browser"] = cfg["browser"]
        raw_disk_before["server"] = cfg["server"]
        settings.SETTINGS_FILE.write_text(json.dumps(raw_disk_before, ensure_ascii=False), encoding="utf-8")
        disk_text_before = settings.SETTINGS_FILE.read_text(encoding="utf-8")

        c = con()
        _seed_listing(c, "cian", "1001")
        c.commit()
        c.close()

        dname = transfer.default_name()
        self.assertTrue(dname.startswith(f"RealtyWatch_{ctx.slug}_"), dname)
        self.assertTrue(dname.endswith(".zip"), dname)

        zpath = self.dir / dname
        transfer.export_zip(zpath, with_images=False)

        # Файл settings.json на диске не трогался
        self.assertEqual(settings.SETTINGS_FILE.read_text(encoding="utf-8"), disk_text_before)

        with zipfile.ZipFile(zpath) as z:
            s_zip = json.loads(z.read("settings.json"))
            m_zip = json.loads(z.read("manifest.json"))

        self.assertTrue(set(s_zip.keys()).issubset(set(settings.SESSION_KEYS)), set(s_zip.keys()))
        for forbidden in ("lan", "device_id", "machine_fp", "browser", "server", "ui", "updates"):
            self.assertNotIn(forbidden, s_zip)
        self.assertEqual(s_zip["session_id"], ctx.id)
        self.assertEqual(s_zip["session_name"], "Симферополь — Саки")
        self.assertEqual(s_zip["filters"]["price_max"], 12_000_000)

        ms = m_zip["session"]
        self.assertEqual(ms["id"], ctx.id)
        self.assertEqual(ms["name"], "Симферополь — Саки")
        self.assertEqual(ms["slug"], ctx.slug)
        self.assertEqual(ms["region_summary"], "Симферополь — Саки")
        self.assertTrue(ms["has_settings"])

    def test_inspect_zip_modes_active_new_duplicate_name_and_legacy(self):
        act = sessions.manager.get_active()
        c = con()
        _seed_listing(c, "cian", "1")
        c.execute("INSERT INTO likes VALUES('cian', '1', '2026-12-20T10:00:00')")
        c.commit()
        dedupe.rebuild(c)
        c.close()

        # (a) совпадение с активной сессией
        zip_active = self.dir / "active.zip"
        transfer.export_zip(zip_active, with_images=False)
        info_a = transfer.inspect_zip(zip_active)
        self.assertTrue(info_a["matches_active"])
        self.assertEqual(info_a["recommended_mode"], "merge")
        self.assertEqual(info_a["existing_by_id"]["id"], act.id)
        self.assertEqual((info_a["listings"], info_a["objects"], info_a["likes"]), (1, 1, 1))

        # (b) другая сессия
        zip_other = self.dir / "other.zip"
        with zipfile.ZipFile(zip_active) as zin, zipfile.ZipFile(zip_other, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename == "manifest.json":
                    m = json.loads(data)
                    m["session"].update({"id": "foreign-sess-1", "name": "Тверь · дома", "slug": "tver-doma", "region_summary": "Тверь"})
                    data = json.dumps(m, ensure_ascii=False).encode("utf-8")
                elif item.filename == "settings.json":
                    s = json.loads(data)
                    s["session_id"] = "foreign-sess-1"
                    s["session_name"] = "Тверь · дома"
                    data = json.dumps(s, ensure_ascii=False).encode("utf-8")
                zout.writestr(item.filename, data)
        info_b = transfer.inspect_zip(zip_other)
        self.assertFalse(info_b["matches_active"])
        self.assertIsNone(info_b["existing_by_id"])
        self.assertIsNone(info_b["existing_by_name"])
        self.assertEqual(info_b["recommended_mode"], "new_session")
        self.assertEqual(info_b["suggested_new_name"], "Тверь · дома")

        # (c) совпадает по имени с существующей сессией (без учёта регистра), но другой ID
        zip_dupname = self.dir / "dupname.zip"
        with zipfile.ZipFile(zip_active) as zin, zipfile.ZipFile(zip_dupname, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename == "manifest.json":
                    m = json.loads(data)
                    m["session"].update({"id": "foreign-sess-2", "name": act.name.upper()})
                    data = json.dumps(m, ensure_ascii=False).encode("utf-8")
                elif item.filename == "settings.json":
                    s = json.loads(data)
                    s["session_id"] = "foreign-sess-2"
                    s["session_name"] = act.name.upper()
                    data = json.dumps(s, ensure_ascii=False).encode("utf-8")
                zout.writestr(item.filename, data)
        info_c = transfer.inspect_zip(zip_dupname)
        self.assertFalse(info_c["matches_active"])
        self.assertIsNotNone(info_c["existing_by_name"])
        self.assertEqual(info_c["recommended_mode"], "new_session")
        self.assertEqual(info_c["suggested_new_name"], f"{act.name.upper()} (импорт)")

        # (d) legacy-архив без manifest.session и без session_id/session_name
        zip_legacy = self.dir / "RealtyWatch_база_2026-11-01_1200.zip"
        with zipfile.ZipFile(zip_active) as zin, zipfile.ZipFile(zip_legacy, "w", zipfile.ZIP_DEFLATED) as zout:
            zout.writestr("realty.db", zin.read("realty.db"))
            zout.writestr("manifest.json", json.dumps({"format": transfer.FORMAT, "version": 1}, ensure_ascii=False))
        info_d = transfer.inspect_zip(zip_legacy)
        self.assertIsNone(info_d["session"]["id"])
        self.assertEqual(info_d["session"]["name"], "")
        self.assertFalse(info_d["session"]["has_settings"])
        self.assertFalse(info_d["matches_active"])
        self.assertEqual(info_d["recommended_mode"], "merge")

    def test_import_new_session_full_isolation_device_id_and_rollback(self):
        # Готовим сессию A с кастомными границами, фото и чужими sync_peers / sync_outbox / device_id
        ctx_a = sessions.manager.create_session(
            "Воронеж тест",
            region=_simf_region([51.66, 39.20], za_radius_m=2200, display_name="Воронеж"),
            filters={"price_min": 3_000_000, "price_max": 7_000_000},
            sites={"cian": {"region": 4713, "host": "voronezh.cian.ru"}},
            switch=True,
        )
        c = con()
        _seed_listing(c, "cian", "501", price=5_000_000, lat=51.66, lon=39.20, address="Воронеж, ул. Мира, 5")
        c.execute("INSERT OR REPLACE INTO meta VALUES('device_id', 'foreign-pc-uuid')")
        c.execute("INSERT OR REPLACE INTO sync_peers(device_id, name) VALUES('peer-x', 'AlienPeer')")
        c.execute("INSERT INTO sync_outbox(peer_id, kind, event_id) VALUES('peer-x', 'fav', 'e1')")
        c.commit()
        c.close()
        (images.IMAGES / "cian").mkdir(parents=True, exist_ok=True)
        (images.IMAGES / "cian" / "501.jpg").write_bytes(b"\xff\xd8\xff" + b"A" * 1600)

        zip_a = self.dir / "voronezh.zip"
        transfer.export_zip(zip_a, with_images=True)

        # Переключаемся на сессию B со своим device_id и объявлениями
        ctx_b = sessions.manager.create_session("Сессия Б", switch=True)
        cb = con()
        local_dev = settings.rotate_device_id(cb)["device_id"]
        _seed_listing(cb, "avito", "901", price=9_000_000)
        cb.commit()
        cb.close()

        res = transfer.import_zip(zip_a, mode="new_session", new_session_name="Воронеж (копия)", switch=True)
        self.assertEqual(res["mode"], "new_session")
        self.assertTrue(res["switched"])
        new_id = res["session"]["id"]
        self.assertNotEqual(new_id, ctx_a.id)
        self.assertNotEqual(new_id, ctx_b.id)
        self.assertEqual(res["session"]["name"], "Воронеж (копия)")
        self.assertEqual(res["added"], 1)
        self.assertEqual(res["images"], 1)

        # Проверяем перенесённые настройки, БД, фото, device_id и очищенные sync_peers / sync_outbox
        new_cfg = settings.load()
        self.assertEqual(new_cfg["session_id"], new_id)
        self.assertEqual(new_cfg["region"]["display_name"], "Воронеж")
        self.assertEqual(new_cfg["filters"]["price_max"], 7_000_000)
        self.assertEqual(new_cfg["sites"]["cian"]["region"], 4713)
        self.assertTrue((images.IMAGES / "cian" / "501.jpg").is_file())
        cn = con()
        self.assertEqual(cn.execute("SELECT value FROM meta WHERE key='device_id'").fetchone()[0], local_dev)
        self.assertEqual(cn.execute("SELECT COUNT(*) FROM sync_peers").fetchone()[0], 0)
        self.assertEqual(cn.execute("SELECT COUNT(*) FROM sync_outbox").fetchone()[0], 0)
        cn.close()

        # Старая сессия Б не затронута
        sessions.manager.switch_session(ctx_b.id)
        cb2 = con()
        self.assertEqual([r[0] for r in cb2.execute("SELECT source_id FROM listings").fetchall()], ["901"])
        cb2.close()

        # Откат при ошибке внутри импорта новой сессии
        before_ids = {s["id"] for s in sessions.manager.list_sessions()["sessions"]}
        with patch.object(dedupe, "rebuild", side_effect=RuntimeError("boom during import")):
            with self.assertRaises(RuntimeError):
                transfer.import_zip(zip_a, mode="new_session", new_session_name="Сломанная", switch=True)
        after_ids = {s["id"] for s in sessions.manager.list_sessions()["sessions"]}
        self.assertEqual(after_ids, before_ids)
        self.assertEqual(sessions.manager.get_active().id, ctx_b.id)

    def test_import_merge_different_zones_reclassifies_preserves_fields_and_merges_events(self):
        # Пользователь 2 (архив): зона A в Саках, price_max = 15 млн
        ctx_u2 = sessions.manager.create_session(
            "Симферополь — Саки",
            region=_simf_region([45.130, 33.600], za_radius_m=1500),
            filters={"price_min": 5_000_000, "price_max": 15_000_000},
            switch=True,
        )
        c2 = con()
        # 1) более свежая цена, но пустые address/lat/lon/description и details_fetched=0
        _seed_listing(
            c2, "avito", "10", price=9_800_000, lat=None, lon=None, address="", description=None,
            zone="C", excluded=None, last_seen="2026-12-22T12:00:00", details_fetched=0,
        )
        # 2) новое объявление внутри зоны A пользователя 1 (в базе 2 было zone='B')
        # Отличается по комнатам/площади от avito:10, чтобы manual_merges не схлопнулось как авто-дубль
        _seed_listing(
            c2, "cian", "20", price=10_000_000, lat=44.9525, lon=34.1025, address="Симферополь, пр. Кирова, 10",
            zone="B", excluded=None, last_seen="2026-12-22T12:00:00", rooms=3, area=68.0,
        )
        # 3) новое объявление дороже лимита пользователя 1 (13.5 млн > 11 млн; в базе 2 excluded=None)
        _seed_listing(
            c2, "yandex", "30", price=13_500_000, lat=44.9525, lon=34.1025, address="Симферополь, ул. Ленина, 20",
            zone="B", excluded=None, last_seen="2026-12-22T12:00:00",
        )
        # События: 1 дубликат + 1 новое
        c2.execute("INSERT INTO runs(source, mode, started, finished, status, pages, found, new, changed, removed, message) "
                   "VALUES('avito', 'auto', '2026-12-22T11:55:00', '2026-12-22T12:00:00', 'done', 1, 3, 2, 1, 0, 'ok')")
        c2.execute("INSERT INTO events(ts, source, source_id, kind, old_value, new_value, note, baseline) "
                   "VALUES('2026-12-20T10:00:00', 'avito', '10', 'new', NULL, 10000000, NULL, 0)")
        c2.execute("INSERT INTO events(ts, source, source_id, kind, old_value, new_value, note, baseline) "
                   "VALUES('2026-12-22T12:00:00', 'avito', '10', 'price', 10000000, 9800000, 'снижение', 0)")
        c2.execute("INSERT INTO likes VALUES('cian', '20', '2026-12-22T12:00:00')")
        c2.execute("INSERT INTO dislikes VALUES('yandex', '30', '2026-12-22T12:00:00')")
        c2.execute("INSERT INTO notes VALUES('cian', '20', 'Заметка от партнёра', '2026-12-22T12:00:00')")
        c2.execute("INSERT INTO manual_merges VALUES('avito', '10', 'g1', 1, '2026-12-22T12:00:00')")
        c2.execute("INSERT INTO manual_merges VALUES('cian', '20', 'g1', 0, '2026-12-22T12:00:00')")
        c2.commit()
        c2.close()

        zip_u2 = self.dir / "user2.zip"
        transfer.export_zip(zip_u2, with_images=False)

        # Пользователь 1 (активная сессия): зона A в Симферополе, price_max = 11 млн
        ctx_u1 = sessions.manager.create_session(
            "Симферополь — Саки",
            region=_simf_region([44.952, 34.102], za_radius_m=1500),
            filters={"price_min": 5_000_000, "price_max": 11_000_000},
            switch=True,
        )
        c1 = con()
        _seed_listing(
            c1, "avito", "10", price=10_000_000, lat=44.9521, lon=34.1021,
            address="Симферополь, ул. Пушкина, 7", description="Полное описание со страницы",
            zone="A", excluded=None, last_seen="2026-12-20T10:00:00", details_fetched=1,
        )
        c1.execute("INSERT INTO events(ts, source, source_id, kind, old_value, new_value, note, baseline) "
                   "VALUES('2026-12-20T10:00:00', 'avito', '10', 'new', NULL, 10000000, NULL, 0)")
        c1.commit()
        c1.close()

        res = transfer.import_zip(zip_u2, mode="merge")
        self.assertEqual(res["added"], 2)
        self.assertEqual(res["updated"], 1)
        self.assertTrue(Path(res["backup"]).is_file())

        # Настройки пользователя 1 НЕ изменились
        u1_cfg = settings.load()
        self.assertEqual(u1_cfg["session_id"], ctx_u1.id)
        self.assertEqual(u1_cfg["region"]["zone_a"]["center"], [44.952, 34.102])
        self.assertEqual(u1_cfg["filters"]["price_max"], 11_000_000)

        c = con()
        r10 = dict(c.execute("SELECT * FROM listings WHERE source='avito' AND source_id='10'").fetchone())
        r20 = dict(c.execute("SELECT * FROM listings WHERE source='cian' AND source_id='20'").fetchone())
        r30 = dict(c.execute("SELECT * FROM listings WHERE source='yandex' AND source_id='30'").fetchone())
        evs = c.execute("SELECT source_id, kind, old_value, new_value FROM events ORDER BY ts, id").fetchall()
        c.close()

        # Непустые поля и details_fetched сохранены, новая цена применена
        self.assertEqual(r10["price"], 9_800_000)
        self.assertEqual(r10["address"], "Симферополь, ул. Пушкина, 7")
        self.assertAlmostEqual(r10["lat"], 44.9521, places=4)
        self.assertAlmostEqual(r10["lon"], 34.1021, places=4)
        self.assertEqual(r10["description"], "Полное описание со страницы")
        self.assertEqual(r10["details_fetched"], 1)

        # Переклассификация по ТЕКУЩИМ границам и фильтрам пользователя 1
        self.assertEqual(r20["zone"], "A")
        self.assertIsNone(r20["excluded"])
        self.assertEqual(r30["zone"], "A")
        self.assertTrue(r30["excluded"] and "цена" in r30["excluded"].lower(), r30["excluded"])

        # События объединены без дублей (было 1 общее + 1 новое = 2)
        self.assertEqual(len(evs), 2)
        self.assertEqual(evs[1]["kind"], "price")
        self.assertEqual(evs[1]["new_value"], 9_800_000)

        # Отметки и склейки сохранены
        c = con()
        self.assertEqual(c.execute("SELECT COUNT(*) FROM likes").fetchone()[0], 1)
        self.assertEqual(c.execute("SELECT COUNT(*) FROM dislikes").fetchone()[0], 1)
        self.assertEqual(c.execute("SELECT text FROM notes WHERE source='cian' AND source_id='20'").fetchone()[0], "Заметка от партнёра")
        self.assertEqual(c.execute("SELECT COUNT(*) FROM manual_merges").fetchone()[0], 2)
        self.assertGreaterEqual(c.execute("SELECT COUNT(*) FROM snapshots").fetchone()[0], 1)
        c.close()

        # Не трогали сессию u2
        self.assertNotEqual(ctx_u2.id, ctx_u1.id)

    @unittest.skipUnless(has_browser(), "Chromium не установлен (setup.bat)")
    def test_ui_db_import_preview_new_session_and_merge(self):
        # Экспортируем две сессии в .zip:
        # 1) другая сессия "Тверь импорт" (для проверки создания новой сессии)
        ctx_tver = sessions.manager.create_session(
            "Тверь импорт",
            region=_simf_region([56.8587, 35.9176], za_radius_m=2000, display_name="Тверь"),
            filters={"price_min": 3_000_000, "price_max": 10_000_000},
            switch=True,
        )
        ct = con()
        _seed_listing(ct, "cian", "7001", price=6_000_000, lat=56.859, lon=35.918, address="Тверь, ул. Советская, 1")
        ct.commit()
        ct.close()
        zip_tver = self.dir / "tver.zip"
        transfer.export_zip(zip_tver, with_images=False)

        # 2) архив со вторыми границами для merge (объявление внутри зоны A исходной сессии)
        ctx_merge = sessions.manager.create_session(
            "Симферополь-Саки партнёр",
            region=_simf_region([45.130, 33.600], za_radius_m=1500),
            filters={"price_min": 5_000_000, "price_max": 15_000_000},
            switch=True,
        )
        cm = con()
        _seed_listing(cm, "avito", "8002", price=9_500_000, lat=44.4838, lon=34.1434, address="Ялта, ул. Тест, 2", zone="C")
        cm.commit()
        cm.close()
        zip_merge = self.dir / "partner_merge.zip"
        transfer.export_zip(zip_merge, with_images=False)

        # Возвращаемся на базовую сессию (Ялта, красный круг 44.483823, 34.143353)
        orig_ctx = sessions.manager.get_session("yalta-default")
        sessions.manager.switch_session(orig_ctx.id)

        port = self._start_server()
        b = LocalBrowser("v195-session-transfer", lambda h, u: False, lambda m: None, None, window="hidden")
        self.addCleanup(b.close)
        b.start()
        page = b.page
        js_errors = []
        page.on("pageerror", lambda err: js_errors.append(str(err)))
        page.on(
            "console",
            lambda msg: js_errors.append(msg.text)
            if msg.type == "error" and "/tiles/" not in ((msg.location or {}).get("url") or "")
            else None,
        )

        next_prompt = {"path": str(zip_tver)}
        page.on("dialog", lambda d: d.accept(next_prompt["path"]))

        page.goto(f"http://127.0.0.1:{port}/", wait_until="domcontentloaded")
        page.wait_for_selector('#sessionName', timeout=8000)
        page.wait_for_function("""() => !document.querySelector('#view-dashboard').classList.contains('hidden')""", timeout=8000)
        page.click('.nav button[data-view="settings"]')
        page.wait_for_selector("#btnImport", timeout=8000)

        # 1) Импорт -> предпросмотр -> «Создать новую сессию» с новым именем
        page.click("#btnImport")
        page.wait_for_selector("#dbImpModal", timeout=8000)
        self.assertTrue(page.is_checked('#dbImpModal input[name="dbImpMode"][value="new_session"]'))
        page.fill("#dbImpNewName", "Тверь из архива")
        page.click("#btnDbImpGo")
        page.wait_for_function("""() => document.querySelector('#sessionName')?.textContent?.includes('Тверь из архива')""", timeout=8000)
        self.assertNotEqual(sessions.manager.get_active().id, ctx_tver.id)

        # 2) Переключаемся обратно на исходную сессию -> импорт -> выбрать «Объединить с текущей»
        sessions.manager.switch_session(orig_ctx.id)
        page.reload(wait_until="load")
        page.wait_for_function(
            """(nm) => document.querySelector('#sessionName')?.textContent?.trim() === nm""",
            arg=orig_ctx.name,
            timeout=8000,
        )
        page.wait_for_timeout(300)
        page.click('.nav button[data-view="settings"]')
        page.wait_for_selector("#btnImport", timeout=8000)

        next_prompt["path"] = str(zip_merge)
        page.click("#btnImport")
        page.wait_for_selector("#dbImpModal", timeout=8000)
        page.click('#dbImpModal input[name="dbImpMode"][value="merge"]')
        page.click("#btnDbImpGo")
        page.wait_for_function("""() => document.querySelector('#modal').classList.contains('hidden')""", timeout=8000)

        c = con()
        row_8002 = c.execute("SELECT zone FROM listings WHERE source='avito' AND source_id='8002'").fetchone()
        c.close()
        self.assertIsNotNone(row_8002)
        self.assertEqual(row_8002["zone"], "A", "после merge объявление должно пересчитаться под круг A текущей сессии")
        self.assertNotEqual(ctx_merge.id, orig_ctx.id)
        self.assertEqual(js_errors, [], f"ошибки JS: {js_errors}")


if __name__ == "__main__":
    unittest.main()

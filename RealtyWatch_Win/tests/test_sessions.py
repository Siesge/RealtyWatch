"""Тесты мультисессий: миграция legacy database/, изоляция БД и настроек, переключение, блокировка при сборе."""
import threading
import unittest
from pathlib import Path
from unittest import mock

from fastapi import HTTPException

from app import db, runner, scheduler, server, sessions, settings
from tests import support


class TestSessions(support.Case):
    def test_legacy_migration_preserves_existing_data(self):
        c = db.connect()
        try:
            c.execute(
                "INSERT INTO listings(source, source_id, title, price, rooms, area, zone, active) "
                "VALUES('cian', '101', 'Тестовая Ялта', 9500000, 2, 55, 'A', 1)"
            )
            c.execute("INSERT INTO likes(source, source_id, ts) VALUES('cian', '101', '2026-12-01T10:00:00')")
            c.commit()
        finally:
            c.close()

        ctx = sessions.manager.ensure_initialized(apply_paths=True)
        self.assertEqual(ctx.id, "yalta-default")
        self.assertEqual(ctx.dir, ".")

        listed = server.list_sessions()
        self.assertEqual(listed["active_id"], "yalta-default")
        self.assertEqual(len(listed["sessions"]), 1)
        s0 = listed["sessions"][0]
        self.assertEqual(s0["listings"], 1)
        self.assertEqual(s0["likes"], 1)
        self.assertTrue(s0["active"])

    def test_create_and_switch_isolates_db_settings_and_shares_device(self):
        # Заполняем Ялту и device.json
        cfg_y = settings.load()
        cfg_y["lan"]["device_name"] = "MAIN-PC"
        cfg_y["lan"]["device_id"] = "dev-shared-001"
        cfg_y["updates"]["interval"] = "week"
        settings.save(cfg_y)

        c = db.connect()
        try:
            c.execute(
                "INSERT INTO listings(source, source_id, title, price, rooms, area, zone, active) "
                "VALUES('cian', '1', 'Ялта объект', 10000000, 2, 50, 'A', 1)"
            )
            c.commit()
        finally:
            c.close()

        sessions.manager.ensure_initialized(apply_paths=True)

        # Создаём сессию Симферополь и переключаемся на неё
        res = server.create_session({
            "name": "Симферополь · 2-3к",
            "preset_id": "simferopol",
            "filters": {"rooms": [2, 3], "price_max": 9_000_000},
            "switch": True,
        })
        simf_id = res["session"]["id"]
        self.assertNotEqual(simf_id, "yalta-default")
        self.assertEqual(res["active_id"], simf_id)
        self.assertEqual(runner.manager.snapshot()["session_id"], simf_id)

        # В Симферополе база пустая, настройки региона и фильтров — новые, а device_id — общий
        cfg_s = settings.load()
        self.assertEqual(cfg_s["session_id"], simf_id)
        self.assertEqual(cfg_s["region"]["preset_id"], "simferopol")
        self.assertEqual(cfg_s["filters"]["rooms"], [2, 3])
        self.assertEqual(cfg_s["lan"]["device_id"], "dev-shared-001")
        self.assertEqual(cfg_s["lan"]["device_name"], "MAIN-PC")
        self.assertEqual(cfg_s["updates"]["interval"], "week")

        c = db.connect()
        try:
            self.assertEqual(c.execute("SELECT COUNT(*) FROM listings").fetchone()[0], 0)
            c.execute(
                "INSERT INTO listings(source, source_id, title, price, rooms, area, zone, active) "
                "VALUES('avito', '999', 'Симферополь объект', 8000000, 2, 48, 'B', 1)"
            )
            c.commit()
        finally:
            c.close()

        # У каждой сессии свой schedule.json внутри TEMP
        self.assertIn("sessions", str(scheduler.FILE))
        self.assertTrue(support.TMP_ROOT in Path(scheduler.FILE).parents)

        # Возвращаемся в Ялту — данные и регион сохранились, schedule.json вернулся в BASE_DATA_DIR
        server.switch_session("yalta-default")
        self.assertEqual(runner.manager.snapshot()["session_id"], "yalta-default")
        self.assertEqual(settings.load()["region"]["preset_id"], "yalta")
        self.assertEqual(scheduler.FILE, sessions.BASE_DATA_DIR / "schedule.json")
        c = db.connect()
        try:
            rows = c.execute("SELECT source, source_id FROM listings").fetchall()
            self.assertEqual([(r[0], r[1]) for r in rows], [("cian", "1")])
        finally:
            c.close()

        # В Симферополе по-прежнему своё объявление
        listed = server.list_sessions()
        by_id = {s["id"]: s for s in listed["sessions"]}
        self.assertEqual(by_id["yalta-default"]["listings"], 1)
        self.assertEqual(by_id[simf_id]["listings"], 1)

    def test_switch_blocked_while_scraping(self):
        sessions.manager.ensure_initialized(apply_paths=True)
        simf_id = server.create_session({"name": "Тверь", "preset_id": "tver"})["session"]["id"]

        with mock.patch.object(runner.manager, "any_running", return_value=True):
            with self.assertRaises(HTTPException) as ctx:
                server.switch_session(simf_id)
            self.assertEqual(ctx.exception.status_code, 409)

    def test_rename_and_delete_session_guards(self):
        sessions.manager.ensure_initialized(apply_paths=True)
        # Нельзя удалить единственную сессию
        with self.assertRaises(HTTPException) as e_last:
            server.delete_session("yalta-default")
        self.assertEqual(e_last.exception.status_code, 400)

        simf_id = server.create_session({"name": "Тест", "preset_id": "alushta", "switch": True})["session"]["id"]
        simf_dir = sessions.manager.session_dir(sessions.manager.get_session(simf_id))
        self.assertTrue(simf_dir.exists())

        ren = server.rename_session(simf_id, {"name": "Алушта у моря"})
        self.assertEqual(ren["session"]["name"], "Алушта у моря")
        self.assertEqual(settings.load()["session_name"], "Алушта у моря")

        # Удаление активной сессии сначала переключает на оставшуюся и удаляет папку
        del_res = server.delete_session(simf_id, {"delete_files": True})
        self.assertTrue(del_res["ok"])
        self.assertEqual(del_res["active_id"], "yalta-default")
        self.assertEqual(len(del_res["sessions"]), 1)
        self.assertFalse(simf_dir.exists())


if __name__ == "__main__":
    unittest.main()

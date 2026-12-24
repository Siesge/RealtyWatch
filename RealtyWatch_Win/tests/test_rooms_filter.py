"""Тесты динамического фильтра по количеству комнат (v1.9.8):
метаданные /api/filters/meta, фильтр rooms в /api/listings и поведение UI в браузере."""
import threading
import unittest
from unittest.mock import patch

import uvicorn

from app import db, lan_sync, server, tiles
from tests.support import Case, LocalBrowser, con, has_browser


def _insert(c, sid, rooms, pt="flat", price=9_000_000, area=45.0, zone="A", source="cian"):
    item = {
        "source": source,
        "source_id": str(sid),
        "url": f"https://example.test/{sid}",
        "title": f"{'Дом' if pt != 'flat' else ('Студия' if rooms == 0 else f'{rooms}-к')} {sid}",
        "price": price,
        "rooms": rooms,
        "area": area,
        "floor": 2 if pt == "flat" else None,
        "floors": 5 if pt == "flat" else None,
        "address": f"Симферополь, ул. Тестовая, {sid}",
        "lat": 44.952 + (int(sid) % 20) * 0.001,
        "lon": 34.102 + (int(sid) % 20) * 0.001,
        "zone": zone,
        "property_type": pt,
    }
    db.upsert(c, item, None, 1)
    oid = f"{source}:{sid}"
    c.execute("UPDATE listings SET object_id=?, excluded=NULL WHERE source=? AND source_id=?", (oid, source, str(sid)))


class RoomsFilterBackendTests(Case):
    def test_filters_meta_empty_and_without_null(self):
        meta_empty = server.filters_meta()
        self.assertEqual(meta_empty["rooms"], [])
        self.assertEqual(meta_empty["available_rooms"], [])
        self.assertEqual(meta_empty["raw_rooms"], [])
        self.assertFalse(meta_empty["has_null_rooms"])
        self.assertEqual(meta_empty["total"], 0)

        c = con()
        _insert(c, 1, 1)
        _insert(c, 2, 2)
        _insert(c, 3, 2)
        _insert(c, 4, 4)
        c.commit()
        c.close()

        meta = server.filters_meta()
        self.assertEqual(meta["available_rooms"], ["1", "2", "4"])
        self.assertEqual(meta["raw_rooms"], [1, 2, 4])
        self.assertFalse(meta["has_null_rooms"])
        self.assertEqual(meta["total"], 4)
        self.assertEqual([(b["value"], b["label"], b["count"]) for b in meta["rooms"]], [
            ("1", "1 к", 1),
            ("2", "2 к", 2),
            ("4", "4 к", 1),
        ])

    def test_filters_meta_groups_0_to_10_and_null(self):
        c = con()
        _insert(c, 100, 0)
        for r in range(1, 11):
            _insert(c, 100 + r, r)
        _insert(c, 200, None, pt="house")
        _insert(c, 201, None, pt="land")
        c.commit()
        c.close()

        meta = server.filters_meta()
        self.assertEqual(meta["available_rooms"], ["0", "1", "2", "3", "4", "5", "6+", "none"])
        self.assertEqual(meta["raw_rooms"], list(range(0, 11)))
        self.assertTrue(meta["has_null_rooms"])
        self.assertEqual(meta["total"], 13)
        by_val = {b["value"]: b for b in meta["rooms"]}
        self.assertEqual(by_val["0"]["label"], "Ст.")
        self.assertEqual(by_val["0"]["title"], "Студии")
        self.assertEqual(by_val["5"]["label"], "5 к")
        self.assertEqual(by_val["6+"]["label"], "6+ к")
        self.assertEqual(by_val["6+"]["count"], 5)  # 6, 7, 8, 9, 10
        self.assertEqual(by_val["none"]["label"], "Б/к")
        self.assertEqual(by_val["none"]["count"], 2)

    def test_listings_rooms_filter_and_backward_compat(self):
        c = con()
        _insert(c, 10, 0)
        _insert(c, 11, 1)
        _insert(c, 12, 2)
        _insert(c, 13, 3)
        _insert(c, 15, 5)
        _insert(c, 16, 6)
        _insert(c, 18, 8)
        _insert(c, 20, None, pt="house")
        c.commit()
        c.close()

        # Без параметра rooms — возвращаются все (обратная совместимость)
        all_ids = {r["source_id"] for r in server.listings()}
        self.assertEqual(all_ids, {"10", "11", "12", "13", "15", "16", "18", "20"})

        self.assertEqual({r["source_id"] for r in server.listings(rooms="0")}, {"10"})
        self.assertEqual({r["source_id"] for r in server.listings(rooms="1,2,3")}, {"11", "12", "13"})
        self.assertEqual({r["source_id"] for r in server.listings(rooms=[1, 2, 3])}, {"11", "12", "13"})
        self.assertEqual({r["source_id"] for r in server.listings(rooms="6+")}, {"16", "18"})
        self.assertEqual({r["source_id"] for r in server.listings(rooms="none")}, {"20"})
        self.assertEqual({r["source_id"] for r in server.listings(rooms="null")}, {"20"})
        self.assertEqual({r["source_id"] for r in server.listings(rooms="0,6+,none")}, {"10", "16", "18", "20"})


class RoomsFilterBrowserUITests(Case):
    def _serve(self):
        lan_sync.stop()
        cfg = uvicorn.Config(server.app, host="127.0.0.1", port=0, log_level="error")
        srv = uvicorn.Server(cfg)
        t = threading.Thread(target=srv.run, daemon=True)
        t.start()
        while not srv.started:
            pass
        port = srv.servers[0].sockets[0].getsockname()[1]
        self.addCleanup(lambda: (setattr(srv, "should_exit", True), t.join(timeout=5)))
        return f"http://127.0.0.1:{port}"

    @unittest.skipUnless(has_browser(), "Chromium не установлен")
    def test_dynamic_chips_empty_fallback_selection_persistence_and_new_room_auto_include(self):
        url = self._serve()
        console_errors = []
        tiny_png = (
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
            b"\x08\x06\x00\x00\x00\x1f\x15c\x84\x00\x00\x00\rIDATx\x9cc`\x00\x00"
            b"\x00\x02\x00\x01H\xaf\xa4q\x00\x00\x00\x00IEND\xaeB`\x82"
        )
        tile_patch = patch.object(tiles, "_fetch_url", return_value=(200, tiny_png))
        tile_patch.start()
        self.addCleanup(tile_patch.stop)

        b = LocalBrowser("ui-rooms-filter", lambda h, u: False, lambda m: None, None, window="hidden")
        self.addCleanup(b.close)
        b.start()
        page = b.page
        page.on("pageerror", lambda e: console_errors.append(str(e)))

        # 1) Пустая БД — безопасный fallback: 1 к, 2 к, 3 к и все отмечены
        page.goto(url, wait_until="domcontentloaded")
        page.wait_for_function("() => document.querySelectorAll('#fRooms input[name=\"rooms\"]').length === 3", timeout=10000)
        page.click('button[data-view="cards"]')
        page.wait_for_timeout(150)
        empty_chips = page.evaluate("""() => [...document.querySelectorAll('#fRooms label')].map(l => ({
            v: l.querySelector('input').value,
            txt: l.querySelector('span').textContent,
            chk: l.querySelector('input').checked,
        }))""")
        self.assertEqual(empty_chips, [
            {"v": "1", "txt": "1 к", "chk": True},
            {"v": "2", "txt": "2 к", "chk": True},
            {"v": "3", "txt": "3 к", "chk": True},
        ])

        # 2) Наполняем БД: студии, 1..5, 6, 9, NULL — при «выбраны все» новые варианты подхватываются автоматически
        c = con()
        _insert(c, 1, 0)
        _insert(c, 2, 1)
        _insert(c, 3, 2)
        _insert(c, 4, 3)
        _insert(c, 5, 4)
        _insert(c, 6, 5)
        _insert(c, 7, 6)
        _insert(c, 8, 9)
        _insert(c, 9, None, pt="house")
        c.commit()
        c.close()

        page.reload(wait_until="domcontentloaded")
        page.wait_for_function("() => document.querySelectorAll('#fRooms input[name=\"rooms\"]').length === 8", timeout=10000)
        page.click('button[data-view="cards"]')
        page.wait_for_function("() => document.querySelectorAll('#cardsList .card').length === 9", timeout=10000)
        full_chips = page.evaluate("""() => [...document.querySelectorAll('#fRooms label')].map(l => ({
            v: l.querySelector('input').value,
            txt: l.querySelector('span').textContent,
            chk: l.querySelector('input').checked,
        }))""")
        self.assertEqual([x["v"] for x in full_chips], ["0", "1", "2", "3", "4", "5", "6+", "none"])
        self.assertEqual([x["txt"] for x in full_chips], ["Ст.", "1 к", "2 к", "3 к", "4 к", "5 к", "6+ к", "Б/к"])
        self.assertTrue(all(x["chk"] for x in full_chips))

        # 3) Пользователь оставляет только Ст., 6+ к и Б/к (4 карточки: id 1, 7, 8, 9)
        for v in ("1", "2", "3", "4", "5"):
            page.click(f'#fRooms label:has(input[value="{v}"])')
        page.wait_for_function("() => document.querySelectorAll('#cardsList .card').length === 4", timeout=5000)

        # Выбор сохраняется после перезагрузки
        page.reload(wait_until="domcontentloaded")
        page.wait_for_function("() => document.querySelectorAll('#fRooms input[name=\"rooms\"]').length === 8", timeout=10000)
        page.click('button[data-view="cards"]')
        page.wait_for_function("() => document.querySelectorAll('#cardsList .card').length === 4", timeout=10000)
        checked_after = page.evaluate(
            """() => [...document.querySelectorAll('#fRooms input[name="rooms"]:checked')].map(i => i.value)"""
        )
        self.assertEqual(checked_after, ["0", "6+", "none"])

        # 4) Сохраняем пресет и проверяем его имя
        page.click("#btnPresetNew")
        preset_val = page.input_value("#presetName")
        self.assertIn("Ст.", preset_val)
        self.assertIn("6+к", preset_val)
        self.assertIn("Б/к", preset_val)
        page.click("#presetSave")

        # 5) Кнопка «Сбросить» снова выбирает все доступные комнаты
        page.click("#btnReset")
        page.wait_for_function("() => document.querySelectorAll('#cardsList .card').length === 9", timeout=5000)
        all_chk = page.evaluate(
            """() => [...document.querySelectorAll('#fRooms input[name="rooms"]')].every(i => i.checked)"""
        )
        self.assertTrue(all_chk)

        # 6) Применение пресета возвращает узкий выбор
        page.click(".preset-go")
        page.wait_for_function("() => document.querySelectorAll('#cardsList .card').length === 4", timeout=5000)

        # 7) Миграция старого формата localStorage (v1.9.7: ["1","2","3"] без roomsAll) -> считаем «выбраны все»
        page.evaluate("""() => {
            const raw = localStorage.getItem("rw.filters");
            const obj = raw ? JSON.parse(raw) : {};
            obj.rooms = ["1", "2", "3"];
            delete obj.roomsAll;
            localStorage.setItem("rw.filters", JSON.stringify(obj));
        }""")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_function("() => document.querySelectorAll('#fRooms input[name=\"rooms\"]').length === 8", timeout=10000)
        page.click('button[data-view="cards"]')
        page.wait_for_function("() => document.querySelectorAll('#cardsList .card').length === 9", timeout=10000)
        self.assertTrue(page.evaluate(
            """() => [...document.querySelectorAll('#fRooms input[name="rooms"]')].every(i => i.checked)"""
        ))

        self.assertEqual(console_errors, [])


if __name__ == "__main__":
    unittest.main()

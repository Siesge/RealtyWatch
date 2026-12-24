"""Тесты оптимизаций производительности v1.9.9 (P0/P1/P2)."""
import gzip
import json
import threading
import time
import unittest
import urllib.parse
import urllib.request
from unittest.mock import patch

import uvicorn

from app import db, images, lan_sync, runner, server, tiles
from tests.support import Case, LocalBrowser, con, has_browser


def _insert(c, sid, price=9_000_000, desc="Короткое описание", zone="A", source="cian", rooms=2, lat=44.952, lon=34.102):
    item = {
        "source": source,
        "source_id": str(sid),
        "url": f"https://example.test/{source}/{sid}",
        "title": f"{rooms}-к. квартира, 50 м²",
        "price": price,
        "rooms": rooms,
        "area": 50.0,
        "floor": 3,
        "floors": 9,
        "address": f"Симферополь, ул. Ленина, {sid}",
        "lat": lat,
        "lon": lon,
        "zone": zone,
        "property_type": "flat",
        "description": desc,
    }
    db.upsert(c, item, None, 1)
    oid = f"{source}:{sid}"
    c.execute("UPDATE listings SET object_id=?, excluded=NULL WHERE source=? AND source_id=?", (oid, source, str(sid)))
    return oid


def _serve(tc):
    lan_sync.stop()
    cfg = uvicorn.Config(server.app, host="127.0.0.1", port=0, log_level="error")
    srv = uvicorn.Server(cfg)
    t = threading.Thread(target=srv.run, daemon=True)
    t.start()
    deadline = time.time() + 8.0
    while not srv.started and time.time() < deadline:
        time.sleep(0.03)
    port = srv.servers[0].sockets[0].getsockname()[1]
    tc.addCleanup(lambda: (setattr(srv, "should_exit", True), t.join(timeout=5)))
    return f"http://127.0.0.1:{port}"


class BackendPerfV199Tests(Case):
    def test_db_indexes_created(self):
        c = con()
        idxs = {r[1] for r in c.execute("PRAGMA index_list('listings')").fetchall()}
        c.close()
        self.assertIn("ix_listings_first_seen", idxs)
        self.assertIn("ix_listings_active", idxs)

    def test_images_existing_set_caches_and_detects_add_and_remove(self):
        images._invalidate_existing_cache()
        self.assertEqual(images.existing_set(), set())

        folder = images.IMAGES / "cian"
        folder.mkdir(parents=True, exist_ok=True)
        f1 = folder / "101.jpg"
        f1.write_bytes(b"img1")
        with patch.object(images.os, "scandir", wraps=images.os.scandir) as spy:
            s1 = images.existing_set(["cian"])
            calls_after_first = spy.call_count
            s2 = images.existing_set(["cian"])
            calls_after_second = spy.call_count
        self.assertEqual(s1, {("cian", "101")})
        self.assertEqual(s2, {("cian", "101")})
        self.assertEqual(calls_after_first, 1)
        self.assertEqual(calls_after_second, 1, "повторный вызов без изменений должен идти из кэша")

        # Добавляем файл и удаляем — кэш видит изменения (invalidate при изменении mtime / явный сброс)
        f2 = folder / "102.webp"
        f2.write_bytes(b"img2")
        # Гарантируем, что mtime папки отличается даже на ФС с грубым шагом времени
        st = images.os.stat(folder)
        images.os.utime(folder, ns=(st.st_atime_ns, st.st_mtime_ns + 1_000_000))
        self.assertEqual(images.existing_set(["cian"]), {("cian", "101"), ("cian", "102")})

        f1.unlink()
        st = images.os.stat(folder)
        images.os.utime(folder, ns=(st.st_atime_ns, st.st_mtime_ns + 2_000_000))
        self.assertEqual(images.existing_set(["cian"]), {("cian", "102")})

    def test_snapshot_limits_journal_to_100_when_after_is_zero(self):
        mgr = runner.RunManager()
        for i in range(150):
            mgr.log("cian", f"line {i}")
        s0 = mgr.snapshot(after=0)
        self.assertEqual(len(s0["journal"]), 100)
        self.assertEqual(s0["journal"][0]["msg"], "line 50")
        self.assertEqual(s0["journal"][-1]["msg"], "line 149")

        # При after > 0 возвращаются все новые записи
        after_n = s0["journal"][0]["n"] - 11  # т.е. n = 40
        s_inc = mgr.snapshot(after=after_n)
        self.assertEqual(len(s_inc["journal"]), 110)

    def test_listings_preview_full_details_search_and_gzip(self):
        long_desc = ("А" * 400) + " СЕКРЕТНОЕ_СЛОВО_ИЗ_ХВОСТА " + ("Б" * 300)
        short_desc = "Простое короткое описание"
        c = con()
        _insert(c, 1, desc=long_desc)
        _insert(c, 2, desc=short_desc)
        # Добавляем ещё строк, чтобы ответ гарантированно был > 1024 байт для GZip
        for i in range(10, 22):
            _insert(c, i, desc="Длинный текст для проверки сжатия gzip " * 10)
        c.commit()
        c.close()

        # Прямые Python-вызовы по-прежнему возвращают list[dict]
        rows_prev = server.listings()
        self.assertIsInstance(rows_prev, list)
        by_id = {r["source_id"]: r for r in rows_prev}
        self.assertEqual(len(by_id["1"]["description"]), server.DESC_PREVIEW_LEN)
        self.assertTrue(by_id["1"]["desc_truncated"])
        self.assertEqual(by_id["2"]["description"], short_desc)
        self.assertFalse(by_id["2"]["desc_truncated"])

        rows_full = server.listings(full=1)
        by_id_full = {r["source_id"]: r for r in rows_full}
        self.assertEqual(by_id_full["1"]["description"], long_desc)
        self.assertFalse(by_id_full["1"]["desc_truncated"])

        # Проверка HTTP: GZip, /api/listings/details, /api/listings/search
        url = _serve(self)
        req = urllib.request.Request(f"{url}/api/listings", headers={"Accept-Encoding": "gzip"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            self.assertEqual(resp.headers.get("Content-Encoding"), "gzip")
            body = gzip.decompress(resp.read())
        parsed = json.loads(body.decode("utf-8"))
        self.assertEqual(len(parsed), 14)

        with urllib.request.urlopen(f"{url}/api/listings/details?keys=cian:1,cian:2", timeout=5) as resp:
            det = json.loads(resp.read().decode("utf-8"))
        self.assertEqual(det["items"]["cian:1"]["description"], long_desc)
        self.assertEqual(det["items"]["cian:2"]["description"], short_desc)

        q_enc = urllib.parse.quote("секретное_слово")
        with urllib.request.urlopen(f"{url}/api/listings/search?q={q_enc}", timeout=5) as resp:
            sr = json.loads(resp.read().decode("utf-8"))
        self.assertEqual(sr["keys"], ["cian:1"])


class FrontendPerfV199UITests(Case):
    @unittest.skipUnless(has_browser(), "Chromium не установлен")
    def test_canvas_map_table_pagination_lazy_desc_search_and_single_flight(self):
        long_desc = ("Квартира у парка. " * 30) + "УНИКАЛЬНЫЙ_КАМИН_В_ГОСТИНОЙ"
        c = con()
        # 230 объектов (> TABLE_PAGE=200 и > CARDS_PAGE=120)
        for i in range(1, 231):
            d = long_desc if i == 1 else f"Обычная квартира №{i}"
            _insert(c, i, price=5_000_000 + i * 10_000, desc=d,
                    lat=44.950 + (i % 20) * 0.001, lon=34.100 + (i // 20) * 0.001,
                    source="cian" if (i in (1, 10) or i % 3 == 0) else ("avito" if i % 3 == 1 else "yandex"))
        # Один объект на всех трёх сайтах (ALL3 halo на Canvas)
        oid_all3 = "cian:10"
        _insert(c, 10001, source="avito", lat=44.955, lon=34.105, desc="dup avito")
        _insert(c, 10002, source="yandex", lat=44.955, lon=34.105, desc="dup yandex")
        c.execute("UPDATE listings SET object_id=? WHERE source_id IN ('10', '10001', '10002')", (oid_all3,))
        c.commit()
        c.close()

        tiny_png = (
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
            b"\x08\x06\x00\x00\x00\x1f\x15c\x84\x00\x00\x00\rIDATx\x9cc`\x00\x00"
            b"\x00\x02\x00\x01H\xaf\xa4q\x00\x00\x00\x00IEND\xaeB`\x82"
        )
        tile_patch = patch.object(tiles, "_fetch_url", return_value=(200, tiny_png))
        tile_patch.start()
        self.addCleanup(tile_patch.stop)

        url = _serve(self)
        js_errors = []
        b = LocalBrowser("ui-perf-v199", lambda h, u: False, lambda m: None, None, window="hidden")
        self.addCleanup(b.close)
        b.start()
        page = b.page
        page.on("pageerror", lambda e: js_errors.append(str(e)))

        page.goto(url, wait_until="domcontentloaded")
        page.wait_for_function(
            "() => (document.getElementById('viewSub')?.textContent || '').includes('230')",
            timeout=15000,
        )
        page.click('button[data-view="cards"]')

        # 1) Карточки: лимит 120 + кнопка «Показать ещё» + decoding="async"
        page.wait_for_function("() => document.querySelectorAll('#cardsList .card').length === 120", timeout=15000)
        self.assertGreater(page.locator(".zone-more .more-btn").count(), 0)
        page.click(".zone-more .more-btn")
        page.wait_for_function("() => document.querySelectorAll('#cardsList .card').length === 230", timeout=10000)
        # Проверка атрибутов lazy/async на карточках (app.js)
        self.assertIn('loading="lazy" decoding="async"', (server.WEB / "app.js").read_text(encoding="utf-8"))

        # 2) Ленивая подгрузка полного description в модалке объекта cian:1 (клик по реальной карточке)
        page.locator('#cardsList .card[data-id="cian:1"] .body').click()
        page.wait_for_function(
            "() => (document.getElementById('objFullDesc')?.textContent || '').includes('УНИКАЛЬНЫЙ_КАМИН_В_ГОСТИНОЙ')",
            timeout=10000,
        )
        page.click("#modalX")

        # 3) Таблица: пагинация 200 строк + «Показать ещё» + делегирование клика по строке и заголовку
        page.click('button[data-view="table"]')
        page.wait_for_function("() => document.querySelectorAll('#view-table tbody tr').length === 200", timeout=10000)
        page.click("#tblMoreBtn")
        page.wait_for_function("() => document.querySelectorAll('#view-table tbody tr').length === 230", timeout=10000)
        # Клик по заголовку цены сортирует (и сбрасывает пагинацию к 200)
        page.click('#view-table thead th[data-k="price"]')
        page.wait_for_function("() => document.querySelectorAll('#view-table tbody tr').length === 200", timeout=10000)

        # 4) Карта Leaflet работает на Canvas (<canvas> есть, 230 SVG-маркеров нет)
        page.click('button[data-view="map"]')
        page.wait_for_selector("#map canvas.leaflet-zoom-animated", timeout=10000)
        page.wait_for_function("() => document.getElementById('map')?.dataset.markers === '230'", timeout=10000)
        svg_marker_paths = page.evaluate("() => document.querySelectorAll('#map svg path.leaflet-interactive').length")
        self.assertEqual(svg_marker_paths, 0, f"маркеры должны рисоваться на Canvas, а не SVG: {svg_marker_paths}")
        halo_cnt = page.evaluate("() => document.getElementById('map')?.dataset.halos")
        self.assertEqual(halo_cnt, "1", f"маркер на всех трёх сайтах должен иметь halo на Canvas: {halo_cnt}")

        # 5) Single-flight loadData() коалесцирует параллельные вызовы (<= 2 запросов на 5 вызовов)
        listings_hits = {"n": 0}
        page.on("request", lambda r: listings_hits.__setitem__("n", listings_hits["n"] + 1) if "/api/listings" in r.url and "/details" not in r.url and "/search" not in r.url else None)
        page.evaluate("""() => {
            const s = document.createElement('script');
            s.textContent = "Promise.all([loadData(), loadData(), loadData(), loadData(), loadData()]).then(() => { document.body.dataset.sfDone = '1'; });";
            document.body.appendChild(s);
        }""")
        page.wait_for_function("() => document.body.dataset.sfDone === '1'", timeout=10000)
        self.assertLessEqual(listings_hits["n"], 2, f"single-flight должен склеить параллельные loadData(): {listings_hits['n']}")

        # 6) Поиск по тексту за пределами 320 символов находит объект cian:1
        page.click('button[data-view="cards"]')
        page.fill("#fText", "УНИКАЛЬНЫЙ_КАМИН")
        page.wait_for_function("() => document.querySelectorAll('#cardsList .card').length === 1", timeout=10000)
        self.assertEqual(page.locator('#cardsList .card[data-id="cian:1"]').count(), 1)

        # 7) Фильтрация журнала по источникам и тревожным сообщениям (независимые фильтры по И)
        runner.manager.journal.clear()
        page.evaluate("() => { document.getElementById('jBody').innerHTML = ''; }")
        runner.manager.log("cian", "обычное сообщение циан")
        runner.manager.log("avito", "обычное сообщение авито")
        runner.manager.log("avito", "⚠ тревожное сообщение авито")
        runner.manager.log("yandex", "⛔ ограничение яндекс")
        runner.manager.log("db", "обновление индекса")
        runner.manager.log("lan", "пир в сети")
        page.click("#jToggle")
        page.wait_for_function("() => document.querySelectorAll('#jBody .jl').length >= 6", timeout=10000)

        page.click('#jFilters [data-j-src="avito"]')
        av_vis = page.evaluate("() => [...document.querySelectorAll('#jBody .jl:not(.hidden)')].map(e => e.dataset.src)")
        self.assertTrue(av_vis and all(s == "avito" for s in av_vis), av_vis)
        self.assertEqual(len(av_vis), 2)

        # Включаем одновременно «⚠ Тревожные» -> только тревожные Авито (1 строка)
        page.click("#jWarnOnly")
        av_warn = page.evaluate("() => [...document.querySelectorAll('#jBody .jl:not(.hidden)')].map(e => e.textContent)")
        self.assertEqual(len(av_warn), 1)
        self.assertIn("тревожное сообщение авито", av_warn[0])

        # Добавляем Яндекс -> тревожные Авито И Яндекс (2 строки)
        page.click('#jFilters [data-j-src="yandex"]')
        ay_warn = page.evaluate("() => [...document.querySelectorAll('#jBody .jl:not(.hidden)')].map(e => e.dataset.src)")
        self.assertEqual(sorted(ay_warn), ["avito", "yandex"])

        # Снимаем источники -> все тревожные (2 строки)
        page.click('#jFilters [data-j-src="avito"]')
        page.click('#jFilters [data-j-src="yandex"]')
        all_warn = page.evaluate("() => [...document.querySelectorAll('#jBody .jl:not(.hidden)')].map(e => e.dataset.warn)")
        self.assertEqual(all_warn, ["1", "1"])

        # Снимаем «⚠ Тревожные» -> снова все строки (6+)
        page.click("#jWarnOnly")
        all_vis = page.evaluate("() => document.querySelectorAll('#jBody .jl:not(.hidden)').length")
        self.assertGreaterEqual(all_vis, 6)

        self.assertEqual(js_errors, [])


if __name__ == "__main__":
    unittest.main()

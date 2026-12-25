"""Тесты v1.9.11: автоподгонка max_pages и бисекция по цене pmin/pmax в Авито,
докачка хвоста после pass_finished, пропуск пустых автоповторов при таймауте ручной проверки
и переключатель #aAutoPages в настройках."""
import json
import threading
import time
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import uvicorn

from app import lan_sync, runner, server, settings, tiles
from app.net import Blocked
from app.scrapers.avito import Avito
from tests.support import Case, LocalBrowser, avito_page, con, has_browser, listings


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


def _wait_idle(mgr, timeout=15.0):
    deadline = time.time() + timeout
    while mgr.any_running() and time.time() < deadline:
        time.sleep(0.02)
    assert not mgr.any_running(), "RunManager не завершился вовремя"


class AvitoAutoPagesAndBisectionTests(Case):
    def _make_cfg(self, max_pages=60, auto_max_pages=True, price_min=0, price_max=6_000_000, prop_types=None):
        cfg = settings.load()
        cfg["sites"]["avito"]["max_pages"] = max_pages
        cfg["sites"]["avito"]["auto_max_pages"] = auto_max_pages
        cfg["sites"]["avito"]["search_url"] = "https://www.avito.ru/simferopol/kvartiry/prodam?f=USER_FILTER_TOKEN"
        cfg["filters"]["price_min"] = price_min
        cfg["filters"]["price_max"] = price_max
        cfg["filters"]["property_types"] = prop_types or ["flat"]
        settings.save(cfg)
        return cfg

    def test_settings_default_auto_max_pages_true_and_legacy_file(self):
        cfg = settings.load()
        self.assertIs(cfg["sites"]["avito"]["auto_max_pages"], True)

        # Старый settings.json без ключа auto_max_pages
        raw = {"sites": {"avito": {"max_pages": 60, "search_url": "https://www.avito.ru/yalta/kvartiry/prodam"}}}
        settings.SETTINGS_FILE.write_text(json.dumps(raw), encoding="utf-8")
        cfg_old = settings.load()
        self.assertIs(cfg_old["sites"]["avito"]["auto_max_pages"], True)

    def test_auto_raise_max_pages_from_60_to_72(self):
        cfg = self._make_cfg(max_pages=60, auto_max_pages=True, prop_types=["house"])
        logs = []
        pages_loaded = []
        rows = listings("avito", 72, seed=11)

        class ARaise(Avito):
            def wait(self):
                pass

            def _load_page(self, page, base_url=None, pmin=None, pmax=None):
                pages_loaded.append(page)
                sid = f"99000{page:03d}"
                r = dict(rows[page - 1], source_id=sid)
                return 72 * 50, [(sid, None, None)], {"dom": 1, "raw": 1}

        sc = ARaise(cfg, logs.append, None, lambda **k: None)
        list(sc.listings())
        self.assertEqual(len(pages_loaded), 72)
        self.assertEqual(pages_loaded[-1], 72)
        self.assertTrue(sc.complete)
        self.assertTrue(any("60 → 72" in m for m in logs), logs)

    def test_price_bisection_preserves_f_root_declared_and_resumes_checkpoint(self):
        cfg = self._make_cfg(max_pages=60, auto_max_pages=True, price_min=0, price_max=6_000_000)
        cfg["sites"]["avito"]["strict_prefix"] = False
        tc = self
        logs = []
        reqs = []
        ctl = {"fail_once": True}

        def serve_range(pmin, pmax, page):
            # Корень 0..6M -> 10500 шт (210 стр > 100) -> делится на 0..3M и 3M+1..6M
            # Каждый потомок: 100 шт (2 стр.)
            if pmin == 0 and pmax == 6_000_000:
                return 10500, [(f"root_{page}_{i}", None, None) for i in range(5)], {"dom": 5, "raw": 5}
            base = 100000 if pmin == 0 else 200000
            return 100, [(str(base + page * 10 + i), None, None) for i in range(5)], {"dom": 5, "raw": 5}

        class ABisect(Avito):
            def wait(self):
                pass

            def _get_search_html(self, url, page=1):
                qs = parse_qs(urlsplit(url).query)
                tc.assertEqual(qs.get("f"), ["USER_FILTER_TOKEN"])
                pmin = int(qs["pmin"][0])
                pmax = int(qs["pmax"][0])
                reqs.append((pmin, pmax, page))
                if pmin == 3_000_001 and page == 2 and ctl["fail_once"]:
                    ctl["fail_once"] = False
                    raise IOError("temporary glitch mid-subrange")
                cnt, ents, _ = serve_range(pmin, pmax, page)
                rows_p = listings("avito", len(ents), seed=10 + page)
                for r, (sid, _, _) in zip(rows_p, ents):
                    r["source_id"] = sid
                html = avito_page(rows_p, cnt)
                self.http.last_text = html
                return html

        sc1 = ABisect(cfg, logs.append, None, lambda **k: None)
        items_1 = []
        with self.assertRaises(IOError):
            for it in sc1.listings():
                items_1.append(it)
        self.assertTrue(items_1, "до сбоя должны быть получены объявления из дочерних окон")
        saved_ck = dict(sc1.checkpoint)
        self.assertTrue(saved_ck["split_active"])
        self.assertEqual(saved_ck["root_declared"], 10500)

        # Продолжаем с чекпоинта: корень и 0..3M не перекачиваются, идём прямо в 3M+1..6M стр. 2!
        reqs.clear()
        sc2 = ABisect(cfg, logs.append, None, lambda **k: None)
        sc2.set_checkpoint(saved_ck)
        items_2 = list(sc2.listings())
        self.assertEqual(len(items_2), 5, "после продолжения должна быть собрана 2-я страница 3M+1..6M")
        self.assertEqual(reqs, [(3_000_001, 6_000_000, 2)])
        self.assertTrue(sc2.complete)
        self.assertEqual(sc2.declared, 10500, "root_declared не должен удваиваться дочерними окнами")

    def test_without_price_max_logs_hint_and_caps_at_100(self):
        cfg = self._make_cfg(max_pages=60, auto_max_pages=True, price_min=0, price_max=None)
        logs = []
        pages = []

        class ANoMax(Avito):
            def wait(self):
                pass

            def _load_page(self, page, base_url=None, pmin=None, pmax=None):
                pages.append(page)
                return 10500, [(f"nm_{page}", None, None)], {"dom": 1, "raw": 1}

        sc = ANoMax(cfg, logs.append, None, lambda **k: None)
        list(sc.listings())
        self.assertEqual(len(pages), Avito.AVITO_HARD_PAGE_CAP)
        self.assertFalse(sc.complete)
        self.assertTrue(any("верхнюю границу цены" in m for m in logs), logs)

    def test_auto_max_pages_false_strictly_obeys_limit_and_resume_continues_tail(self):
        cfg = self._make_cfg(max_pages=60, auto_max_pages=False, price_min=0, price_max=6_000_000)
        pages_1 = []

        class ATail(Avito):
            def wait(self):
                pass

            def _load_page(self, page, base_url=None, pmin=None, pmax=None):
                pages_1.append(page)
                return 72 * 50, [(f"t_{page}", None, None)], {"dom": 1, "raw": 1}

        sc1 = ATail(cfg, lambda m: None, None, lambda **k: None)
        list(sc1.listings())
        self.assertEqual(len(pages_1), 60)
        self.assertFalse(sc1.complete)
        self.assertTrue(sc1.checkpoint.get("pass_finished"))
        ck_after_60 = dict(sc1.checkpoint)

        # Поднимаем max_pages=80 (или включаем auto_max_pages=True) и продолжаем -> докачивает 61..72!
        cfg2 = dict(cfg)
        cfg2["sites"] = dict(cfg["sites"])
        cfg2["sites"]["avito"] = dict(cfg["sites"]["avito"], max_pages=80)
        pages_2 = []

        class ATail2(Avito):
            def wait(self):
                pass

            def _load_page(self, page, base_url=None, pmin=None, pmax=None):
                pages_2.append(page)
                return 72 * 50, [(f"t_{page}", None, None)], {"dom": 1, "raw": 1}

        sc2 = ATail2(cfg2, lambda m: None, None, lambda **k: None)
        sc2.set_checkpoint(ck_after_60)
        list(sc2.listings())
        self.assertEqual(pages_2, list(range(61, 73)), f"ожидалась докачка хвоста 61..72, получено: {pages_2}")
        self.assertTrue(sc2.complete)

    def test_multi_category_resume_skips_complete_flat_and_continues_house_tail(self):
        cfg = self._make_cfg(max_pages=60, auto_max_pages=False, prop_types=["flat", "house"])
        calls = []

        class AMultiTail(Avito):
            def wait(self):
                pass

            def _load_page(self, page, base_url=None, pmin=None, pmax=None):
                cat = "house" if "doma_dachi_kottedzhi" in (base_url or "") else "flat"
                calls.append((cat, page))
                total = 2 * 50 if cat == "flat" else 65 * 50
                return total, [(f"{cat}_{page}", None, None)], {"dom": 1, "raw": 1}

        sc1 = AMultiTail(cfg, lambda m: None, None, lambda **k: None)
        list(sc1.listings())
        self.assertFalse(sc1.complete)
        saved_ck = dict(sc1.checkpoint)

        cfg2 = dict(cfg)
        cfg2["sites"] = dict(cfg["sites"])
        cfg2["sites"]["avito"] = dict(cfg["sites"]["avito"], auto_max_pages=True)
        calls.clear()
        sc2 = AMultiTail(cfg2, lambda m: None, None, lambda **k: None)
        sc2.set_checkpoint(saved_ck)
        list(sc2.listings())
        self.assertEqual([c for c in calls if c[0] == "flat"], [], "полная категория flat должна пропускаться")
        self.assertEqual([c[1] for c in calls if c[0] == "house"], list(range(61, 66)))
        self.assertTrue(sc2.complete)

    def test_legacy_v1910_checkpoint_without_cat_cks_bisects_flat_and_resumes_house_tail(self):
        cfg = self._make_cfg(max_pages=60, auto_max_pages=True, price_min=0, price_max=6_000_000, prop_types=["flat", "house"])
        legacy_ck = {
            "pass_finished": True,
            "active_category": "done",
            "done_categories": ["flat", "house"],
            "cat_stats": {
                "flat": {"page": 61, "pages": 207, "limit": 60, "found": 3000, "declared": 10350},
                "house": {"page": 61, "pages": 72, "limit": 60, "found": 600, "declared": 3600},
            },
            "seen_all": ["legacy_1", "legacy_2"],
        }
        calls = []

        class ALegacy(Avito):
            def wait(self):
                pass

            def _load_page(self, page, base_url=None, pmin=None, pmax=None):
                cat = "house" if "doma_dachi_kottedzhi" in (base_url or "") else "flat"
                calls.append((cat, pmin, pmax, page))
                if cat == "flat":
                    if pmin is None and pmax is None:
                        return 10350, [(f"f_root_{page}", None, None)], {"dom": 1, "raw": 1}
                    return 100, [(f"f_{pmin}_{page}", None, None)], {"dom": 1, "raw": 1}
                return 72 * 50, [(f"h_{page}", None, None)], {"dom": 1, "raw": 1}

        sc = ALegacy(cfg, lambda m: None, None, lambda **k: None)
        sc.set_checkpoint(legacy_ck)
        list(sc.listings())

        flat_calls = [c for c in calls if c[0] == "flat"]
        house_calls = [c for c in calls if c[0] == "house"]
        self.assertTrue(any(c[1] is not None and c[2] is not None for c in flat_calls), "flat должен пойти через бисекцию по цене")
        self.assertEqual([c[3] for c in house_calls], list(range(61, 73)), "house должен докачать хвост 61..72")
        self.assertTrue(sc.complete)


class RunnerManualTimeoutTests(Case):
    def test_manual_captcha_timeout_skips_auto_retries_and_keeps_checkpoint(self):
        calls = {"n": 0}

        class ATimeout(Avito):
            def wait(self):
                pass

            def close(self):
                pass

            def listings(self):
                calls["n"] += 1
                self.save_checkpoint(page=33, pages=72, seen=["1", "2"])
                raise Blocked("капча не пройдена вовремя (10 мин)")

        orig_scrapers = dict(runner.SCRAPERS)
        runner.SCRAPERS["avito"] = ATimeout
        try:
            mgr = runner.RunManager()
            mgr._retry_pause = lambda retry_num, stop: None
            mgr.start(["avito"])
            _wait_idle(mgr)
        finally:
            runner.SCRAPERS.clear()
            runner.SCRAPERS.update(orig_scrapers)

        self.assertEqual(calls["n"], 1, "при таймауте ручной проверки автоповторы должны пропускаться")
        st = mgr.snapshot()["status"]["avito"]
        self.assertEqual(st["state"], "blocked")
        self.assertTrue(st["can_continue"])
        self.assertIn("нажмите «Продолжить»", st["message"])
        c = con()
        row = c.execute("SELECT status, resume_state FROM runs WHERE source='avito' ORDER BY id DESC LIMIT 1").fetchone()
        c.close()
        self.assertEqual(row["status"], "blocked")
        self.assertEqual(json.loads(row["resume_state"])["scraper"]["page"], 33)

    def test_regular_blocked_error_still_auto_retries(self):
        calls = {"n": 0}

        class ATempBlock(Avito):
            def wait(self):
                pass

            def close(self):
                pass

            def details(self, item):
                return {}

            def listings(self):
                calls["n"] += 1
                if calls["n"] == 1:
                    self.save_checkpoint(page=5, pages=10, seen=["1"])
                    raise Blocked("временная блокировка страницы")
                self.complete = True
                self.declared = 1
                row = dict(listings("avito", 1, seed=77)[0], source="avito", source_id="1", details_fetched=1)
                yield row

        orig_scrapers = dict(runner.SCRAPERS)
        runner.SCRAPERS["avito"] = ATempBlock
        try:
            mgr = runner.RunManager()
            mgr._retry_pause = lambda retry_num, stop: None
            mgr.start(["avito"])
            _wait_idle(mgr)
        finally:
            runner.SCRAPERS.clear()
            runner.SCRAPERS.update(orig_scrapers)

        self.assertEqual(calls["n"], 2, "обычный Blocked должен по-прежнему автоповторяться")
        self.assertEqual(mgr.snapshot()["status"]["avito"]["state"], "done")


class AvitoAutoPagesUITests(Case):
    @unittest.skipUnless(has_browser(), "Chromium не установлен")
    def test_settings_auto_max_pages_toggle_default_and_persist(self):
        # Старый settings.json без auto_max_pages
        raw = {"sites": {"avito": {"max_pages": 60, "search_url": "https://www.avito.ru/yalta/kvartiry/prodam"}}}
        settings.SETTINGS_FILE.write_text(json.dumps(raw), encoding="utf-8")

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
        b = LocalBrowser("ui-v1911", lambda h, u: False, lambda m: None, None, window="hidden")
        self.addCleanup(b.close)
        b.start()
        page = b.page
        page.on("pageerror", lambda e: js_errors.append(str(e)))

        page.goto(url, wait_until="domcontentloaded")
        page.wait_for_function("() => (document.getElementById('viewSub')?.textContent || '').includes('Сводка')", timeout=10000)
        page.click('.nav button[data-view="settings"]')
        page.wait_for_selector("#aAutoPages", timeout=10000)
        self.assertTrue(page.evaluate("() => document.getElementById('aAutoPages').checked"))

        page.evaluate("() => { document.getElementById('aAutoPages').checked = false; }")
        page.click("#btnSave")
        page.wait_for_timeout(400)
        self.assertIs(settings.load()["sites"]["avito"]["auto_max_pages"], False)

        page.reload(wait_until="domcontentloaded")
        page.wait_for_function("() => (document.getElementById('viewSub')?.textContent || '').includes('Сводка')", timeout=10000)
        page.click('.nav button[data-view="settings"]')
        page.wait_for_selector("#aAutoPages", timeout=10000)
        self.assertFalse(page.evaluate("() => document.getElementById('aAutoPages').checked"))
        self.assertEqual(js_errors, [])


if __name__ == "__main__":
    unittest.main()

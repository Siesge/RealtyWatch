"""Тесты фильтров уровня скачивания v1.9.10:
отсев апартаментов (exclude_apartments) и выбор этажей (floor_min / floor_max для квартир)."""
import json
import threading
import time
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import uvicorn

from app import db, lan_sync, rules, runner, server, settings, tiles
from app.scrapers.avito import Avito
from app.scrapers.cian import Cian
from app.scrapers.yandex import Yandex
from tests.support import Case, LocalBrowser, con, has_browser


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


class SettingsAndRulesV1910Tests(Case):
    def test_settings_defaults_and_normalization(self):
        cfg = settings.load()
        f = cfg["filters"]
        self.assertIs(f["exclude_apartments"], False)
        self.assertIsNone(f["floor_min"])
        self.assertIsNone(f["floor_max"])
        self.assertIn("filters", settings.SESSION_KEYS)

        norm = settings.normalize_filters({
            "floor_min": "5",
            "floor_max": "2",
            "exclude_apartments": 1,
        })
        self.assertEqual(norm["floor_min"], 2)
        self.assertEqual(norm["floor_max"], 5)
        self.assertIs(norm["exclude_apartments"], True)

        norm_empty = settings.normalize_filters({
            "floor_min": "",
            "floor_max": None,
        })
        self.assertIsNone(norm_empty["floor_min"])
        self.assertIsNone(norm_empty["floor_max"])
        self.assertIs(norm_empty["exclude_apartments"], False)

        # Неположительные значения этажей приводятся к None
        norm_neg = settings.normalize_filters({"floor_min": 0, "floor_max": -2})
        self.assertIsNone(norm_neg["floor_min"])
        self.assertIsNone(norm_neg["floor_max"])

    def test_reclassify_applies_floor_and_apartments_to_existing_db(self):
        cfg = settings.load()
        cfg["filters"].update(
            property_types=["flat", "house"],
            floor_min=1,
            floor_max=2,
            exclude_apartments=True,
            renovation="off",
            price_min=None,
            price_max=None,
            area_min=None,
            rooms=[],
        )
        settings.save(cfg)

        c = con()
        rows = [
            {
                "source": "cian", "source_id": "a1", "url": "https://example.test/a1",
                "title": "1-к. квартира, 45 м²", "price": 9_000_000, "rooms": 1, "area": 45.0,
                "floor": 1, "floors": 9, "address": "Ялта, ул. Ленина, 1",
                "lat": 44.4838, "lon": 34.1433, "property_type": "flat",
                "raw": {"apartments": True},
            },
            {
                "source": "cian", "source_id": "f5", "url": "https://example.test/f5",
                "title": "2-к. квартира, 55 м²", "price": 9_500_000, "rooms": 2, "area": 55.0,
                "floor": 5, "floors": 9, "address": "Ялта, ул. Ленина, 2",
                "lat": 44.4838, "lon": 34.1433, "property_type": "flat",
            },
            {
                "source": "cian", "source_id": "f2", "url": "https://example.test/f2",
                "title": "2-к. квартира, 55 м²", "price": 9_500_000, "rooms": 2, "area": 55.0,
                "floor": 2, "floors": 9, "address": "Ялта, ул. Ленина, 3",
                "lat": 44.4838, "lon": 34.1433, "property_type": "flat",
            },
            {
                "source": "avito", "source_id": "h3", "url": "https://example.test/h3",
                "title": "Дом 120 м²", "price": 12_000_000, "rooms": None, "area": 120.0,
                "floor": 3, "floors": 3, "address": "Ялта, ул. Ленина, 4",
                "lat": 44.4838, "lon": 34.1433, "property_type": "house",
            },
        ]
        for r in rows:
            db.upsert(c, r, None, 1)
        c.commit()
        c.close()

        server.reclassify()

        c = con()
        res = {r["source_id"]: r["excluded"] for r in c.execute("SELECT source_id, excluded FROM listings").fetchall()}
        c.close()
        self.assertIn("апартаменты", res["a1"] or "")
        self.assertIn("этаж 5", res["f5"] or "")
        self.assertIsNone(res["f2"])
        self.assertIsNone(res["h3"])

    def test_rules_exclude_apartments(self):
        base_f = dict(settings.DEFAULTS["filters"], exclude_apartments=True, renovation="off",
                      price_min=None, price_max=None, area_min=None, rooms=[])

        # По флагу is_apartments
        it1 = {"property_type": "flat", "title": "1-к квартира", "is_apartments": True, "flags": {}}
        self.assertIn("апартаменты", rules.evaluate(it1, base_f))
        self.assertIs(it1["flags"]["apartments"], True)

        # По raw dict apartments=True
        it2 = {"property_type": "flat", "title": "1-к квартира", "raw": {"apartments": True}, "flags": {}}
        self.assertIn("апартаменты", rules.evaluate(it2, base_f))

        # По raw JSON string isApartments=true
        it3 = {"property_type": "flat", "title": "2-к квартира", "raw": json.dumps({"isApartments": True}), "flags": {}}
        self.assertIn("апартаменты", rules.evaluate(it3, base_f))

        # По заголовку «Апартаменты…»
        it4 = {"property_type": "flat", "title": "Апартаменты 45 м² у моря", "flags": {}}
        self.assertIn("апартаменты", rules.evaluate(it4, base_f))

        # Отрицание «не апартаменты» не должно ложно отсеиваться
        it5 = {"property_type": "flat", "title": "Квартира, не апартаменты, 45 м²", "flags": {}}
        self.assertNotIn("апартаменты", rules.evaluate(it5, base_f))

        # Дом не отсеивается как апартаменты
        it6 = {"property_type": "house", "title": "Дом как апартаменты", "is_apartments": True, "flags": {}}
        self.assertNotIn("апартаменты", rules.evaluate(it6, base_f))

        # При exclude_apartments=False проходит, но флаг apartments сохраняется
        f_off = dict(base_f, exclude_apartments=False)
        it7 = {"property_type": "flat", "title": "Апартаменты 45 м²", "flags": {}}
        self.assertNotIn("апартаменты", rules.evaluate(it7, f_off))
        self.assertIs(it7["flags"]["apartments"], True)

    def test_rules_floor_min_max_only_for_flats(self):
        f = dict(settings.DEFAULTS["filters"], property_types=["flat", "house", "land"],
                 floor_min=1, floor_max=2, renovation="off",
                 price_min=None, price_max=None, area_min=None, rooms=[])

        self.assertEqual(rules.evaluate({"property_type": "flat", "floor": 1}, f), [])
        self.assertEqual(rules.evaluate({"property_type": "flat", "floor": 2}, f), [])
        self.assertIn("этаж 3", rules.evaluate({"property_type": "flat", "floor": 3}, f))
        self.assertIn("этаж 5", rules.evaluate({"property_type": "flat", "floor": 5}, f))
        self.assertIn("этаж 10", rules.evaluate({"property_type": "flat", "floor": 10}, f))

        # Квартира без указанного этажа и дома/участки не отсеиваются
        self.assertEqual(rules.evaluate({"property_type": "flat", "floor": None}, f), [])
        self.assertEqual(rules.evaluate({"property_type": "house", "floor": 3}, f), [])
        self.assertEqual(rules.evaluate({"property_type": "house", "floor": None}, f), [])
        self.assertEqual(rules.evaluate({"property_type": "land", "floor": None}, f), [])


class ScrapersAndRunnerV1910Tests(Case):
    def test_yandex_page_url_floor_and_apartments_only_for_flat(self):
        cfg = settings.load()
        cfg["filters"].update(floor_min=1, floor_max=2, exclude_apartments=True)
        y = Yandex(cfg, lambda m: None, None, lambda **k: None)

        q_flat = parse_qs(urlsplit(y._page_url(0, category="flat")).query)
        self.assertEqual(q_flat.get("floorMin"), ["1"])
        self.assertEqual(q_flat.get("floorMax"), ["2"])
        self.assertEqual(q_flat.get("apartments"), ["NO"])

        for cat in ("house", "land"):
            q_other = parse_qs(urlsplit(y._page_url(0, category=cat)).query)
            self.assertNotIn("floorMin", q_other)
            self.assertNotIn("floorMax", q_other)
            self.assertNotIn("apartments", q_other)

        norm_item = y._normalize({
            "offerId": "555", "offerCategory": "APARTMENT", "offerType": "SELL",
            "price": {"value": 9_000_000}, "area": {"value": 45}, "apartments": True,
            "floorsOffered": [2], "floorsTotal": 9,
        })
        self.assertIs(norm_item["is_apartments"], True)

    def test_cian_query_and_url_floor_only_for_flat_and_no_is_apartments_param(self):
        cfg = settings.load()
        cfg["filters"].update(floor_min=1, floor_max=3, exclude_apartments=True)
        c = Cian(cfg, lambda m: None, None, lambda **k: None)

        jq = c._json_query(1, kind="flat")
        self.assertEqual(jq["floor"], {"type": "range", "value": {"gte": 1, "lte": 3}})
        self.assertEqual(jq["only_flat"], {"type": "term", "value": True})
        self.assertNotIn("is_apartments", jq)
        self.assertNotIn("isApartments", jq)

        q_url = parse_qs(urlsplit(c._page_url(1, kind="flat")).query)
        self.assertEqual(q_url.get("minfloor"), ["1"])
        self.assertEqual(q_url.get("maxfloor"), ["3"])
        self.assertEqual(q_url.get("only_flat"), ["1"])

        jq_sub = c._json_query(1, kind="suburban", object_types=[1])
        self.assertNotIn("floor", jq_sub)
        self.assertNotIn("only_flat", jq_sub)
        q_sub_url = parse_qs(urlsplit(c._page_url(1, kind="suburban", object_types=[1])).query)
        self.assertNotIn("minfloor", q_sub_url)
        self.assertNotIn("maxfloor", q_sub_url)
        self.assertNotIn("only_flat", q_sub_url)

        # При exclude_apartments=False only_flat не передаётся
        cfg["filters"]["exclude_apartments"] = False
        c_off = Cian(cfg, lambda m: None, None, lambda **k: None)
        self.assertNotIn("only_flat", c_off._json_query(1, kind="flat"))
        self.assertNotIn("only_flat", parse_qs(urlsplit(c_off._page_url(1, kind="flat")).query))

        norm_item = c._normalize({
            "cianId": 777, "category": "flatSale", "isApartments": True,
            "bargainTerms": {"priceRur": 9_500_000}, "totalArea": 42, "floorNumber": 2,
            "building": {"floorsCount": 5}, "geo": {"userInput": "Ялта"},
        })
        self.assertIs(norm_item["is_apartments"], True)

    def test_runner_prefilter_skips_enrich_for_filtered_floor_and_apartments(self):
        cfg = settings.load()
        cfg["filters"].update(floor_min=1, floor_max=2, exclude_apartments=True, renovation="off",
                              price_min=None, price_max=None, area_min=None, rooms=[])
        settings.save(cfg)

        enriched = []

        class FakeAvito(Avito):
            def wait(self):
                pass

            def enrich(self, item):
                enriched.append(item["source_id"])

        sc = FakeAvito(cfg, lambda m: None, None, lambda **k: None)
        mgr = runner.RunManager()
        c = con()
        counts = {"found": 0, "new": 0, "changed": 0, "excluded": 0, "details": 0}
        base_item = {
            "source": "avito", "url": "https://example.test/1", "price": 9_000_000,
            "rooms": 2, "area": 50.0, "floors": 9, "address": "Ялта, ул. Ленина, 1",
            "lat": 44.4838, "lon": 34.1433, "property_type": "flat", "flags": {},
        }
        items = [
            dict(base_item, source_id="1", title="2-к. квартира, 50 м², 2/9 эт.", floor=2, is_apartments=False),
            dict(base_item, source_id="2", title="2-к. квартира, 50 м², 5/9 эт.", floor=5, is_apartments=False),
            dict(base_item, source_id="3", title="Апартаменты, 50 м², 1/9 эт.", floor=1, is_apartments=True),
        ]
        for it in items:
            mgr._process(c, sc, cfg, it, counts, None, 1)
        c.close()

        self.assertEqual(enriched, ["1"], "enrich должен вызываться только для подходящей квартиры на 2 этаже")

    def test_avito_page_url_preserves_user_query_params_like_f(self):
        cfg = settings.load()
        cfg["filters"].update(price_min=8_000_000, price_max=13_000_000)
        cfg["sites"]["avito"]["search_url"] = (
            "https://www.avito.ru/simferopol/kvartiry/prodam-ASgBAgICAUSSA8YQ"
            "?f=ASgBAQICAkSSA8YQwMENuv03&context=H4sIAAA&pmin=100&pmax=200&s=1&p=5"
        )
        av = Avito(cfg, lambda m: None, None, lambda **k: None)
        u2 = av._page_url(2)
        qs = parse_qs(urlsplit(u2).query)
        self.assertEqual(qs.get("f"), ["ASgBAQICAkSSA8YQwMENuv03"])
        self.assertEqual(qs.get("context"), ["H4sIAAA"])
        self.assertEqual(qs.get("pmin"), ["8000000"])
        self.assertEqual(qs.get("pmax"), ["13000000"])
        self.assertEqual(qs.get("s"), ["104"])
        self.assertEqual(qs.get("p"), ["2"])


class FiltersV1910BrowserUITests(Case):
    @unittest.skipUnless(has_browser(), "Chromium не установлен")
    def test_settings_and_session_wizard_floor_and_apartments_persist(self):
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
        b = LocalBrowser("ui-v1910", lambda h, u: False, lambda m: None, None, window="hidden")
        self.addCleanup(b.close)
        b.start()
        page = b.page
        page.on("pageerror", lambda e: js_errors.append(str(e)))

        page.goto(url, wait_until="domcontentloaded")
        page.wait_for_function("() => (document.getElementById('viewSub')?.textContent || '').includes('Сводка')", timeout=10000)

        # 1) Настройки -> заполняем этаж 1..2 и включаем «Исключать апартаменты», сохраняем и перегружаем
        page.click('.nav button[data-view="settings"]')
        page.wait_for_selector("#sFloorMin", timeout=10000)
        page.fill("#sFloorMin", "1")
        page.fill("#sFloorMax", "2")
        page.evaluate("() => { const cb = document.getElementById('sAparts'); cb.checked = true; }")
        page.click("#btnSave")
        page.wait_for_timeout(400)

        saved_cfg = settings.load()
        self.assertEqual(saved_cfg["filters"]["floor_min"], 1)
        self.assertEqual(saved_cfg["filters"]["floor_max"], 2)
        self.assertIs(saved_cfg["filters"]["exclude_apartments"], True)

        page.reload(wait_until="domcontentloaded")
        page.wait_for_function("() => (document.getElementById('viewSub')?.textContent || '').includes('Сводка')", timeout=10000)
        page.click('.nav button[data-view="settings"]')
        page.wait_for_selector("#sFloorMin", timeout=10000)
        self.assertEqual(page.input_value("#sFloorMin"), "1")
        self.assertEqual(page.input_value("#sFloorMax"), "2")
        self.assertTrue(page.evaluate("() => document.getElementById('sAparts').checked"))

        # 2) Редактор текущей сессии -> поля smFloorMin, smFloorMax, smAparts подтянуты
        page.click("#btnOpenSessionMgr")
        page.wait_for_selector('.wiz-tabs button[data-wtab="filters"]', timeout=10000)
        page.click('.wiz-tabs button[data-wtab="filters"]')
        page.wait_for_selector("#smFloorMin", timeout=10000)
        self.assertEqual(page.input_value("#smFloorMin"), "1")
        self.assertEqual(page.input_value("#smFloorMax"), "2")
        self.assertTrue(page.evaluate("() => document.getElementById('smAparts').checked"))
        page.click("#modalX")

        # 3) Мастер новой сессии -> поля nsFloorMin, nsFloorMax, nsAparts присутствуют и пустые по умолчанию
        page.click("#sessionBtn")
        page.click("#btnNewSession")
        page.wait_for_selector('.wiz-tabs button[data-wtab="filters"]', timeout=10000)
        page.click('.wiz-tabs button[data-wtab="filters"]')
        page.wait_for_selector("#nsFloorMin", timeout=10000)
        self.assertEqual(page.input_value("#nsFloorMin"), "")
        self.assertEqual(page.input_value("#nsFloorMax"), "")
        self.assertFalse(page.evaluate("() => document.getElementById('nsAparts').checked"))

        self.assertEqual(js_errors, [])


if __name__ == "__main__":
    unittest.main()

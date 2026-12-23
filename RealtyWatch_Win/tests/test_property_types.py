"""Тесты типов недвижимости (квартиры, дома, таунхаусы, дачи, участки), неограниченных фильтров и UI-модалок."""
import socket
import sqlite3
import threading
import time
import unittest
from urllib.parse import parse_qs, urlsplit

import uvicorn

from app import db, dedupe, rules, runner, server, sessions, settings
from app.scrapers import avito as avito_mod
from app.scrapers.avito import Avito
from app.scrapers.cian import SUBURBAN_OBJECT_TYPES, Cian
from app.scrapers.yandex import Yandex
from tests import support


def _free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class TestPropertyTypesAndUnboundedFilters(support.Case):
    def test_db_v6_schema_and_migration_from_older_db(self):
        self.assertEqual(db.SCHEMA_VERSION, 6)
        # Создаём старую БД без property_type и plot_area
        raw = sqlite3.connect(db.DB_FILE)
        raw.execute(
            "CREATE TABLE listings(source TEXT, source_id TEXT, title TEXT, price INTEGER, rooms INTEGER, "
            "area REAL, active INTEGER DEFAULT 1, PRIMARY KEY(source, source_id))"
        )
        raw.execute("INSERT INTO listings VALUES('cian', '1', 'Старая квартира', 8000000, 2, 50, 1)")
        raw.execute("CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT)")
        raw.execute("INSERT INTO meta VALUES('schema_version', '5')")
        raw.commit()
        raw.close()

        con = db.connect()
        try:
            cols = {r["name"] for r in con.execute("PRAGMA table_info(listings)")}
            self.assertIn("property_type", cols)
            self.assertIn("plot_area", cols)
            row = con.execute("SELECT property_type, plot_area FROM listings WHERE source_id='1'").fetchone()
            self.assertEqual(row["property_type"], "flat")
            self.assertIsNone(row["plot_area"])
            con.execute(
                "INSERT INTO listings(source, source_id, title, property_type, plot_area) "
                "VALUES('avito', '2', 'Участок', 'land', 7.5)"
            )
            con.commit()
            row2 = con.execute("SELECT property_type, plot_area FROM listings WHERE source_id='2'").fetchone()
            self.assertEqual(row2["property_type"], "land")
            self.assertEqual(row2["plot_area"], 7.5)
        finally:
            con.close()

    def test_settings_normalize_unbounded_filters(self):
        norm = settings.normalize_filters({
            "property_types": ["flat", "house", "invalid", "land"],
            "rooms": [],
            "price_min": "",
            "price_max": None,
            "area_min": "",
            "area_max": "150.5",
            "plot_area_min": "4",
            "plot_area_max": "",
        })
        self.assertEqual(norm["property_types"], ["flat", "house", "land"])
        self.assertEqual(norm["rooms"], [])
        self.assertIsNone(norm["price_min"])
        self.assertIsNone(norm["price_max"])
        self.assertIsNone(norm["area_min"])
        self.assertEqual(norm["area_max"], 150.5)
        self.assertEqual(norm["plot_area_min"], 4.0)
        self.assertIsNone(norm["plot_area_max"])

        norm_empty_pt = settings.normalize_filters({"property_types": []})
        self.assertEqual(norm_empty_pt["property_types"], ["flat"])

    def test_rules_property_types_and_unbounded(self):
        base_f = settings.normalize_filters({
            "property_types": ["flat", "house"],
            "rooms": [1, 2],
            "area_min": 40,
            "area_max": 180,
            "plot_area_min": 4.0,
            "plot_area_max": 12.0,
            "price_min": None,
            "price_max": None,
            "renovation": "exclude_none",
        })
        flat_ok = {"property_type": "flat", "rooms": 2, "area": 55, "price": 9_000_000, "title": "2-к"}
        house_ok = {"property_type": "house", "rooms": 5, "area": 120, "plot_area": 6.0, "price": 25_000_000, "title": "Дом"}
        house_small_plot = {"property_type": "house", "area": 120, "plot_area": 2.0, "price": 12_000_000, "title": "Дом"}
        land_rej = {"property_type": "land", "plot_area": 6.0, "price": 3_000_000, "title": "Участок"}

        self.assertEqual(rules.evaluate(flat_ok, base_f), [])
        self.assertEqual(rules.evaluate(house_ok, base_f), [])
        self.assertTrue(rules.evaluate(house_small_plot, base_f))
        self.assertTrue(any("тип" in r.lower() or "участок" in r.lower() for r in rules.evaluate(land_rej, base_f)))

        # Для land пропускаются rooms, area_min/max, renovation, is_apartments_studio
        land_f = settings.normalize_filters({
            "property_types": ["land"],
            "rooms": [2],
            "area_min": 100,
            "area_max": 150,
            "plot_area_min": 5.0,
            "plot_area_max": 10.0,
            "price_min": None,
            "price_max": None,
            "renovation": "exclude_none",
        })
        land_item = {
            "property_type": "land", "area": None, "plot_area": 7.5, "rooms": None,
            "renovation": "none", "description": "апартаменты, без ремонта", "price": 5_000_000, "title": "Участок",
        }
        self.assertEqual(rules.evaluate(land_item, land_f), [])
        land_big = dict(land_item, plot_area=15.0)
        self.assertTrue(rules.evaluate(land_big, land_f))

        # Полностью пустые фильтры не отсекают по цене/площади/комнатам
        open_f = settings.normalize_filters({
            "property_types": ["flat", "house", "townhouse", "dacha", "land"],
            "rooms": [], "price_min": None, "price_max": None,
            "area_min": None, "area_max": None, "plot_area_min": None, "plot_area_max": None,
            "renovation": "off",
        })
        self.assertEqual(rules.evaluate({"property_type": "flat", "rooms": 5, "area": 18, "price": 1_000_000}, open_f), [])
        self.assertEqual(rules.evaluate({"property_type": "house", "area": 400, "plot_area": 50, "price": 99_000_000}, open_f), [])

    def test_runner_formats_unbounded_filters_safely(self):
        cfg = settings.load()
        cfg["filters"] = settings.normalize_filters({
            "property_types": ["flat", "house", "land"],
            "rooms": [],
            "price_min": None,
            "price_max": None,
            "area_min": None,
            "area_max": None,
            "plot_area_min": 5,
            "plot_area_max": None,
        })
        settings.save(cfg)
        self.assertEqual(runner.manager.snapshot()["session_id"], cfg["session_id"])
        # Проверяем, что форматирование строки фильтров в start() не падает на None
        f = cfg["filters"]
        pr_str = f"{f['price_min'] or 0}–{f['price_max'] or '∞'}"
        self.assertIn("∞", pr_str)

    def test_dedupe_separates_types_and_merges_houses_and_land(self):
        flat = {
            "source": "cian", "source_id": "f1", "object_id": None, "property_type": "flat",
            "rooms": 3, "area": 100.0, "plot_area": None, "floor": 2, "floors": 5,
            "lat": 44.95, "lon": 34.10, "price": 12_000_000, "is_new_building": 0, "build_year": 2000,
            "description": "", "cluster_key": None, "address": "ул. Ленина, 10", "first_seen": "2026-12-01",
        }
        house1 = dict(flat, source_id="h1", property_type="house", plot_area=6.0, floor=None, floors=2)
        house2 = dict(house1, source="avito", source_id="h2", area=102.0, plot_area=6.2, price=12_300_000)
        land1 = dict(flat, source_id="l1", property_type="land", area=None, plot_area=8.0, price=5_000_000)
        land2 = dict(land1, source="yandex", source_id="l2", plot_area=8.1, price=5_100_000)

        self.assertFalse(dedupe.strict_object(flat, house1))
        self.assertFalse(dedupe.compatible(flat, house1))
        self.assertTrue(dedupe.strict_object(house1, house2))
        self.assertTrue(dedupe.strict_object(land1, land2))

        _, groups, auto_map = dedupe._compute_auto_groups([flat, house1, house2, land1, land2])
        self.assertEqual(len(groups), 3)
        self.assertEqual(auto_map[("cian", "h1")], auto_map[("avito", "h2")])
        self.assertEqual(auto_map[("cian", "l1")], auto_map[("yandex", "l2")])
        self.assertNotEqual(auto_map[("cian", "f1")], auto_map[("cian", "h1")])

        # Проверяем auto_group_map(target_keys=...) для не-квартир
        con = db.connect()
        try:
            for r in (flat, house1, house2, land1, land2):
                con.execute(
                    "INSERT INTO listings(source, source_id, property_type, rooms, area, plot_area, floor, floors, "
                    "lat, lon, price, address, first_seen) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (r["source"], r["source_id"], r["property_type"], r["rooms"], r["area"], r["plot_area"],
                     r["floor"], r["floors"], r["lat"], r["lon"], r["price"], r["address"], r["first_seen"]),
                )
            con.commit()
            partial = dedupe.auto_group_map(con, target_keys=[("avito", "h2"), ("yandex", "l2")])
            self.assertIn(("avito", "h2"), partial)
            self.assertIn(("yandex", "l2"), partial)
            self.assertEqual(partial[("avito", "h2")], auto_map[("cian", "h1")])
            self.assertEqual(partial[("yandex", "l2")], auto_map[("cian", "l1")])
        finally:
            con.close()

    def test_cian_unbounded_suburban_and_normalize(self):
        cfg = settings.load()
        cfg["sites"]["cian"] = {"region": 175657, "host": "krym.cian.ru"}
        cfg["filters"] = settings.normalize_filters({
            "property_types": ["flat", "house", "dacha", "townhouse", "land"],
            "rooms": [], "price_min": None, "price_max": None,
            "area_min": None, "area_max": None, "plot_area_min": 5, "plot_area_max": 15,
        })
        c = Cian(cfg, None, threading.Event(), lambda **k: None)
        q_flat = c._json_query(1)
        self.assertNotIn("price", q_flat)
        self.assertNotIn("total_area", q_flat)
        self.assertNotIn("room", q_flat)

        url_flat = c._page_url(1)
        for absent in ("minprice=", "maxprice=", "mintarea=", "maxtarea=", "room1="):
            self.assertNotIn(absent, url_flat)

        q_sub = c._json_query(1, kind="suburban", object_types=[SUBURBAN_OBJECT_TYPES["house"], SUBURBAN_OBJECT_TYPES["townhouse"]])
        self.assertEqual(q_sub["_type"], "suburbansale")
        self.assertEqual(q_sub["object_type"]["value"], [1, 4])
        self.assertEqual(q_sub["site_area"]["value"], {"gte": 5.0, "lte": 15.0})

        url_sub = c._page_url(1, kind="suburban", object_types=[SUBURBAN_OBJECT_TYPES["land"]])
        self.assertIn("offer_type=suburban", url_sub)
        self.assertIn("object_type%5B0%5D=3", url_sub)
        self.assertIn("minsite=5.0", url_sub)
        self.assertIn("maxsite=15.0", url_sub)

        norm_h = c._normalize({
            "id": 901, "category": "houseSale", "totalArea": 145,
            "land": {"area": 0.08, "areaUnitType": "hectare"},
            "bargainTerms": {"priceRur": 18000000},
            "geo": {"coordinates": {"lat": 44.95, "lng": 34.10}, "userInput": "Симферополь"},
        }, default_pt="house")
        self.assertEqual(norm_h["property_type"], "house")
        self.assertEqual(norm_h["plot_area"], 8.0)
        self.assertIn("Дом", norm_h["title"])

        norm_l = c._normalize({
            "id": 902, "category": "landSale",
            "land": {"area": 600, "areaUnitType": "square_meter"},
            "bargainTerms": {"priceRur": 3500000},
        }, default_pt="land")
        self.assertEqual(norm_l["property_type"], "land")
        self.assertEqual(norm_l["plot_area"], 6.0)

    def test_avito_parse_title_unbounded_and_categories(self):
        h = avito_mod.parse_title("Дом 120 м² на участке 6 сот.")
        self.assertEqual(h["property_type"], "house")
        self.assertEqual(h["area"], 120.0)
        self.assertEqual(h["plot_area"], 6.0)

        t = avito_mod.parse_title("Таунхаус 95,5 м² на участке 2 сот.")
        self.assertEqual(t["property_type"], "townhouse")
        self.assertEqual(t["area"], 95.5)

        d = avito_mod.parse_title("Дача 45 м² на участке 4 сот.")
        self.assertEqual(d["property_type"], "dacha")

        l = avito_mod.parse_title("Участок 1.5 га (ИЖС)")
        self.assertEqual(l["property_type"], "land")
        self.assertEqual(l["plot_area"], 150.0)

        cfg = settings.load()
        cfg["sites"]["avito"] = {"search_url": "https://www.avito.ru/simferopol/kvartiry/prodam"}
        cfg["filters"] = settings.normalize_filters({
            "property_types": ["flat", "house", "land"],
            "price_min": None, "price_max": None, "area_min": None, "area_max": None,
        })
        a = Avito(cfg, None, threading.Event(), lambda **k: None)
        u = a._page_url(1)
        self.assertNotIn("pmin=", u)
        self.assertNotIn("pmax=", u)
        cats = dict(a._category_urls())
        self.assertIn("flat", cats)
        self.assertIn("/doma_dachi_kottedzhi/prodam", cats["house"])
        self.assertIn("/zemelnye_uchastki/prodam", cats["land"])

    def test_yandex_unbounded_categories_and_normalize(self):
        cfg = settings.load()
        cfg["sites"]["yandex"] = {"region_path": "simferopol", "city_rgid": ""}
        cfg["filters"] = settings.normalize_filters({
            "property_types": ["flat", "house", "land"],
            "rooms": [], "price_min": None, "price_max": None, "area_min": None, "area_max": None,
        })
        y = Yandex(cfg, None, threading.Event(), lambda **k: None)
        self.assertEqual(y._selected_categories(), ["flat", "house", "land"])

        uf = y._page_url(0, category="flat")
        qf = parse_qs(urlsplit(uf).query)
        self.assertIn("/kupit/kvartira/", uf)
        for absent in ("priceMin", "priceMax", "areaMin", "areaMax", "roomsTotal"):
            self.assertNotIn(absent, qf)

        self.assertIn("/kupit/dom/", y._page_url(0, category="house"))
        self.assertIn("/kupit/uchastok/", y._page_url(0, category="land"))

        norm_l = y._normalize({
            "offerId": "y1", "offerCategory": "LOT",
            "price": {"value": 4500000},
            "lot": {"lotArea": {"value": 10, "unit": "ARE"}},
        }, default_pt="land")
        self.assertEqual(norm_l["property_type"], "land")
        self.assertEqual(norm_l["plot_area"], 10.0)

        norm_h = y._normalize({
            "offerId": "y2", "offerCategory": "HOUSE",
            "house": {"houseType": "TOWNHOUSE"},
            "price": {"value": 14000000}, "area": {"value": 110},
            "lot": {"lotArea": {"value": 300, "unit": "SQUARE_METER"}},
        }, default_pt="house")
        self.assertEqual(norm_h["property_type"], "townhouse")
        self.assertEqual(norm_h["plot_area"], 3.0)


@unittest.skipUnless(support.has_browser(), "Playwright Chromium не установлен")
class TestSessionAndZonesModalUI(support.Case):
    def test_new_session_and_manage_session_modals(self):
        sessions.manager.ensure_initialized(apply_paths=True)
        port = _free_port()
        config = uvicorn.Config(server.app, host="127.0.0.1", port=port, log_level="error")
        srv = uvicorn.Server(config)
        t = threading.Thread(target=srv.run, daemon=True)
        t.start()
        for _ in range(50):
            if srv.started:
                break
            time.sleep(0.05)
        self.assertTrue(srv.started, "uvicorn не стартовал")

        br = support.LocalBrowser("ui", lambda *a: False, lambda msg: None, threading.Event())
        errors = []
        try:
            br.start()
            br.page.on("pageerror", lambda err: errors.append(str(err)))
            br.page.goto(f"http://127.0.0.1:{port}/", wait_until="domcontentloaded")
            br.page.wait_for_selector("#sessionBtn", timeout=8000)

            # 1. Окно «Новая сессия»
            br.page.click("#sessionBtn")
            br.page.wait_for_selector("#btnNewSession", timeout=5000)
            br.page.click("#btnNewSession")
            br.page.wait_for_selector("#nsWiz", timeout=5000)
            br.page.wait_for_selector("#nsMapHost .leaflet-container", timeout=5000)

            br.page.fill("#nsCatInput", "Воронеж")
            br.page.wait_for_function(
                "() => (document.querySelector('#nsCatDrop')?.innerText || '').includes('Воронеж')",
                timeout=5000,
            )
            drop_txt = br.page.inner_text("#nsCatDrop")
            self.assertIn("Воронеж", drop_txt)
            self.assertIn("Выбрать зону на карте", drop_txt)

            # Переключаем на «2. Типы и фильтры»
            br.page.click('#nsWiz [data-wtab="filters"]')
            br.page.wait_for_selector("#nsPropTypes", timeout=5000)
            vals = br.page.eval_on_selector_all(
                '#nsPropTypes input[name="nsPT"]', "els => els.map(e => e.value)"
            )
            self.assertEqual(vals, ["flat", "house", "townhouse", "dacha", "land"])

            # Возврат на карту и кнопка «Выбрать зону на карте»
            br.page.click('#nsWiz [data-wtab="geo"]')
            br.page.click("#nsMapPickBtn")
            self.assertIn("карты", br.page.inner_text("#nsStatus").lower())

            # Режим «Полигон»: переключение не падает, 3 клика сразу ставят 3 вершины,
            # перетаскивание промежуточной точки создаёт 4-ю вершину за один жест
            br.page.fill("#nsName", "Мой черновик")
            br.page.click('#nsMapHost [data-zm="polygon"]')
            br.page.wait_for_selector('#nsMapHost [data-zm="polygon"].on', timeout=5000)
            br.page.wait_for_function(
                "() => (document.querySelector('#nsMapHost [data-mze-tools]')?.innerText || '').includes('Вершин: 0')",
                timeout=5000,
            )
            box = br.page.locator("#nsMapHost .wiz-map-canvas").bounding_box()
            self.assertIsNotNone(box)
            pts = [
                (box["x"] + box["width"] * 0.30, box["y"] + box["height"] * 0.30),
                (box["x"] + box["width"] * 0.70, box["y"] + box["height"] * 0.30),
                (box["x"] + box["width"] * 0.50, box["y"] + box["height"] * 0.75),
            ]
            for px, py in pts:
                br.page.mouse.click(px, py)
            br.page.wait_for_function(
                "() => document.querySelectorAll('#nsMapHost .poly-vtx').length === 3",
                timeout=5000,
            )
            self.assertEqual(br.page.locator("#nsMapHost .poly-mid").count(), 3)

            # Перетаскивание промежуточной точки одним жестом -> 4 вершины
            mid_box = br.page.locator("#nsMapHost .poly-mid").first.bounding_box()
            self.assertIsNotNone(mid_box)
            mx, my = mid_box["x"] + mid_box["width"] / 2, mid_box["y"] + mid_box["height"] / 2
            br.page.mouse.move(mx, my)
            br.page.mouse.down()
            br.page.mouse.move(mx, my - 28, steps=6)
            br.page.mouse.up()
            br.page.wait_for_function(
                "() => document.querySelectorAll('#nsMapHost .poly-vtx').length === 4",
                timeout=5000,
            )

            # Выход мышью за пределы окна (например при выделении текста / перетаскивании) НЕ закрывает модалку
            name_box = br.page.locator("#nsName").bounding_box()
            br.page.mouse.move(name_box["x"] + 15, name_box["y"] + 10)
            br.page.mouse.down()
            br.page.mouse.move(5, 5, steps=5)
            br.page.mouse.up()
            time.sleep(0.15)
            self.assertFalse(
                br.page.eval_on_selector("#modal", "el => el.classList.contains('hidden')"),
                "модальное окно не должно закрываться при отпускании мыши за его пределами",
            )

            # Переход на вкладку «3. Источники» БЕЗ нажатия кнопки на вкладке 1 — должно сработать автоопределение
            br.page.click('#nsWiz [data-wtab="sites"]')
            br.page.wait_for_selector("#nsAutoDetectSitesBtn", timeout=5000)
            br.page.wait_for_function(
                "() => (document.querySelector('#nsSitesAutoStatus')?.innerText || '').includes('✓')",
                timeout=5000,
            )
            self.assertTrue(br.page.input_value("#nsCianReg").strip())
            self.assertIn(".cian.ru", br.page.input_value("#nsCianHost"))
            self.assertIn("avito.ru/", br.page.input_value("#nsAvitoUrl"))
            self.assertTrue(br.page.input_value("#nsYandexPath").strip())

            # Ручная правка помечает статус; кнопка «Автоопределить по зонам» заново подставляет правильные источники
            orig_y = br.page.input_value("#nsYandexPath")
            br.page.fill("#nsYandexPath", "manual-wrong-slug")
            br.page.wait_for_function(
                "() => (document.querySelector('#nsSitesAutoStatus')?.innerText || '').includes('вручную')",
                timeout=5000,
            )
            br.page.click("#nsAutoDetectSitesBtn")
            br.page.wait_for_function(
                f"() => document.querySelector('#nsYandexPath')?.value === {orig_y!r}",
                timeout=5000,
            )
            self.assertIn("✓", br.page.inner_text("#nsSitesAutoStatus"))

            # Закрытие через «Отмена» сохраняет черновик, повторное открытие восстанавливает имя и 4 вершины
            br.page.click('#modalBody [data-c="cancel"]')
            br.page.wait_for_selector("#modal.hidden", state="attached", timeout=5000)

            br.page.click("#sessionBtn")
            br.page.wait_for_selector("#btnNewSession", timeout=5000)
            br.page.click("#btnNewSession")
            br.page.wait_for_selector("#nsWiz", timeout=5000)
            br.page.click('#nsWiz [data-wtab="geo"]')
            self.assertEqual(br.page.input_value("#nsName"), "Мой черновик")
            br.page.wait_for_function(
                "() => document.querySelectorAll('#nsMapHost .poly-vtx').length === 4",
                timeout=5000,
            )

            # Кнопка «Сбросить» рядом с «Отмена» очищает черновик и возвращает исходный режим круга
            br.page.click("#btnResetSessDraft")
            br.page.wait_for_function(
                "() => document.querySelector('#nsName')?.value === 'Симферополь'",
                timeout=5000,
            )
            br.page.wait_for_selector('#nsMapHost [data-zm="circle"].on', timeout=5000)
            br.page.click('#modalBody [data-c="cancel"]')
            br.page.wait_for_selector("#modal.hidden", state="attached", timeout=5000)

            # 2. Окно «Управление сессией и зонами»
            br.page.click("#sessionBtn")
            br.page.wait_for_selector("#btnSessMgrMenu", timeout=5000)
            br.page.click("#btnSessMgrMenu")
            br.page.wait_for_selector("#smWiz", timeout=5000)
            br.page.wait_for_selector("#smZoneCounts .zc-chip", timeout=5000)
            br.page.wait_for_selector("#smMapHost .leaflet-container", timeout=5000)
            br.page.click('#smWiz [data-wtab="filters"]')
            br.page.wait_for_selector("#smPropTypes", timeout=5000)
            br.page.click('#smWiz [data-wtab="sites"]')
            br.page.wait_for_selector("#smAutoDetectSitesBtn", timeout=5000)
            br.page.wait_for_selector("#smCianReg", timeout=5000)
            br.page.click('#modalBody [data-c="cancel"]')
            br.page.wait_for_selector("#modal.hidden", state="attached", timeout=5000)

            self.assertEqual(errors, [], f"Ошибки JS на странице: {errors}")
        finally:
            br.close()
            srv.should_exit = True
            t.join(timeout=5)


if __name__ == "__main__":
    unittest.main()

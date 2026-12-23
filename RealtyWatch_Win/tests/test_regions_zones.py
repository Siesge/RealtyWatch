"""Тесты универсальных регионов, редактируемых границ A/B/C (круг/полигон) и динамического парсинга адресов."""
import json
import unittest

from fastapi import HTTPException

from app import dedupe, geo, regions, rules, server, settings, share
from app.scrapers.avito import Avito
from app.scrapers.cian import Cian
from app.scrapers.yandex import Yandex
from tests import support


class TestRegionsAndZones(support.Case):
    def test_legacy_defaults_and_yalta_backward_compat(self):
        cfg = settings.load()
        self.assertEqual(cfg["session_id"], "yalta-default")
        self.assertEqual(cfg["region"]["preset_id"], "yalta")
        self.assertEqual(cfg["region"]["zone_a"]["mode"], "circle")
        # Внутри старого красного круга Ялты
        item_a = {"lat": 44.483823, "lon": 34.143353, "address": "Ялта, ул. Чехова, 10"}
        self.assertEqual(geo.classify(item_a, cfg["zone"]), "A")
        self.assertEqual(geo.classify(item_a, cfg["zone"], region=cfg["region"]), "A")
        # Вне Ялтинского округа (Алушта)
        item_out = {"lat": 44.676, "lon": 34.410, "address": "Алушта, ул. Ленина, 1"}
        self.assertTrue(geo.outside_district(item_out))
        self.assertIn("вне Ялтинского округа", rules.evaluate(item_out, cfg["filters"]))
        # Посёлок Большой Ялты
        item_c = {"lat": 44.43, "lon": 34.09, "address": "пгт Гаспра, ул. Севастопольское шоссе, 5"}
        self.assertEqual(geo.classify(item_c, cfg["zone"]), "C")

    def test_simplify_polygon_and_circle_to_polygon(self):
        raw = geo._polygon("yalta_district.json")
        self.assertGreater(len(raw), 500)
        simp = geo.simplify_polygon(raw, tolerance_m=150.0, max_points=60)
        self.assertGreaterEqual(len(simp), 3)
        self.assertLessEqual(len(simp), 60)

        circ = geo.circle_to_polygon([44.9521, 34.1024], 2000, segments=16)
        self.assertEqual(len(circ), 16)
        self.assertTrue(geo._in_polygon(44.9521, 34.1024, circ))
        self.assertFalse(geo._in_polygon(45.10, 34.1024, circ))

    def test_zone_a_circle_polygon_toggle_preserves_circle(self):
        cfg = settings.load()
        cfg["region"]["preset_id"] = "simferopol"
        cfg["region"]["display_name"] = "Симферополь"
        cfg["region"]["short_name"] = "Симферополь"
        cfg["region"]["genitive_name"] = "Симферополя"
        cfg["region"]["zone_a"] = {
            "label": "Центр", "short_label": "Центр", "mode": "circle",
            "center": [44.9521, 34.1024], "radius_m": 1500, "polygon": None,
        }
        cfg["region"]["zone_b"] = {
            "label": "Симферополь", "short_label": "Город", "mode": "circle",
            "source": "manual", "center": [44.9521, 34.1024], "radius_m": 5000, "polygon": None,
        }
        cfg["region"]["zone_c"] = {
            "label": "Пригороды", "short_label": "Пригород", "mode": "circle",
            "source": "manual", "center": [44.9521, 34.1024], "radius_m": 20000, "polygon": None,
        }
        settings.save(cfg)

        # Переводим A в полигон (квадрат вокруг [44.96, 34.11], НЕ включающий старый центр [44.9521, 34.1024])
        poly = [[44.958, 34.108], [44.965, 34.108], [44.965, 34.115], [44.958, 34.115]]
        r = server.set_region_boundary({"zone": "A", "mode": "polygon", "polygon": poly})
        self.assertEqual(r["zone"], "A")
        reloaded = settings.load()
        self.assertEqual(reloaded["region"]["zone_a"]["mode"], "polygon")
        self.assertEqual(geo.classify({"lat": 44.961, "lon": 34.111, "address": "ул. А"}, reloaded["zone"], reloaded["region"]), "A")
        self.assertEqual(geo.classify({"lat": 44.9521, "lon": 34.1024, "address": "ул. Б"}, reloaded["zone"], reloaded["region"]), "B")

        # Выключаем полигон (возвращаем круг) — старый центр снова в A
        r2 = server.set_region_boundary({"zone": "A", "mode": "circle", "center": [44.9521, 34.1024], "radius_m": 1500})
        self.assertEqual(r2["zone"], "A")
        reloaded2 = settings.load()
        self.assertEqual(reloaded2["region"]["zone_a"]["mode"], "circle")
        self.assertEqual(geo.classify({"lat": 44.9521, "lon": 34.1024, "address": "ул. Б"}, reloaded2["zone"], reloaded2["region"]), "A")
        # Спящий полигон сохранился в zone_a
        self.assertEqual(reloaded2["region"]["zone_a"]["polygon"], poly)

    def test_manual_zone_b_overrides_settlement_hint(self):
        cfg = settings.load()
        # Вручную расширяем зону B на Кореиз/Гаспру
        big_b = [[44.40, 34.05], [44.55, 34.05], [44.55, 34.25], [44.40, 34.25]]
        cfg["region"]["zone_b"] = {
            "label": "Ялта + Кореиз", "short_label": "Ялта+", "mode": "polygon",
            "source": "manual", "center": [44.48, 34.14], "radius_m": 10000, "polygon": big_b,
        }
        item = {"lat": 44.43, "lon": 34.09, "address": "пгт Гаспра, ул. Севастопольское шоссе, 5", "settlement_outside": True}
        self.assertEqual(geo.classify(item, cfg["zone"], region=cfg["region"]), "B")

    def test_filter_outside_c_toggle(self):
        cfg = settings.load()
        cfg["region"]["preset_id"] = "simferopol"
        cfg["region"]["genitive_name"] = "Симферопольского округа"
        cfg["region"]["zone_c"] = {
            "label": "Пригороды", "short_label": "Пригород", "mode": "circle",
            "source": "manual", "center": [44.9521, 34.1024], "radius_m": 5000, "polygon": None,
        }
        far = {"lat": 45.5, "lon": 34.5, "address": "Джанкой, ул. Ленина, 1", "rooms": 2, "area": 50, "price": 10_000_000}
        self.assertIn("вне Симферопольского округа", rules.evaluate(far, cfg["filters"], region=cfg["region"]))
        cfg["region"]["filter_outside_c"] = False
        self.assertEqual(rules.evaluate(far, cfg["filters"], region=cfg["region"]), [])

    def test_boundary_api_validation(self):
        with self.assertRaises(HTTPException) as e1:
            server.set_region_boundary({"zone": "Z", "mode": "circle"})
        self.assertEqual(e1.exception.status_code, 400)
        with self.assertRaises(HTTPException) as e2:
            server.set_region_boundary({"zone": "A", "mode": "circle", "center": [44.5, 34.1], "radius_m": 60000})
        self.assertEqual(e2.exception.status_code, 400)
        ok_c = server.set_region_boundary({"zone": "C", "mode": "circle", "center": [44.5, 34.1], "radius_m": 120000})
        self.assertEqual(ok_c["zone"], "C")
        with self.assertRaises(HTTPException) as e3:
            server.set_region_boundary({"zone": "B", "mode": "polygon", "polygon": [[44.5, 34.1], [44.6, 34.2]]})
        self.assertEqual(e3.exception.status_code, 400)

    def test_dedupe_address_key_dynamic_strip_terms(self):
        k_yalta = dedupe.address_key("Крым Республика, Ялта г., Киевская ул., д.9")
        self.assertEqual(k_yalta, "киевская|9")
        k_simf = dedupe.address_key(
            "Республика Крым, г. Симферополь, ул. Пушкина, д. 12",
            strip_terms=["республика крым", "симферополь"],
        )
        self.assertEqual(k_simf, "пушкина|12")

    def test_scrapers_dehardcoded(self):
        import threading
        cfg = settings.load()
        cfg["sites"]["cian"]["region"] = 1
        cfg["sites"]["cian"]["host"] = "www.cian.ru"
        stop = threading.Event()
        prog = lambda **k: None
        c = Cian(cfg, None, stop, prog)
        self.assertEqual(c._page_host(), "www.cian.ru")

        cfg["sites"]["avito"]["search_url"] = "https://www.avito.ru/simferopol/kvartiry/prodam-ASgBAgICAUSSA8YQ"
        cfg["sites"]["avito"]["strict_prefix"] = True
        a = Avito(cfg, None, stop, prog)
        self.assertEqual(a._region_prefix(), "/simferopol/")
        cfg["sites"]["avito"]["strict_prefix"] = False
        self.assertEqual(a._region_prefix(), "/")

        cfg["sites"]["yandex"]["region_path"] = "simferopol"
        cfg["sites"]["yandex"]["city_rgid"] = "999111"
        y = Yandex(cfg, None, stop, prog)
        norm_in = y._normalize({"offerId": "1", "location": {"settlementRgid": "999111"}, "price": {"value": 9000000}, "area": {"value": 50}, "roomsTotal": 2})
        norm_out = y._normalize({"offerId": "2", "location": {"settlementRgid": "111222"}, "price": {"value": 9000000}, "area": {"value": 50}, "roomsTotal": 2})
        self.assertFalse(norm_in["settlement_outside"])
        self.assertTrue(norm_out["settlement_outside"])
        # Если city_rgid пуст и не Ялта — не помечать чужой город как посёлок по старому RGID Ялты
        cfg["sites"]["yandex"]["city_rgid"] = ""
        norm_no_rgid = y._normalize({"offerId": "3", "location": {"settlementRgid": "111222"}, "price": {"value": 9000000}, "area": {"value": 50}, "roomsTotal": 2})
        self.assertFalse(norm_no_rgid["settlement_outside"])

    def test_settings_device_session_split(self):
        cfg = settings.load()
        cfg["lan"]["device_name"] = "OFFICE-PC"
        cfg["updates"]["interval"] = "month"
        cfg["session_name"] = "Моя сессия"
        settings.save(cfg)

        s_raw = json.loads(settings.SETTINGS_FILE.read_text(encoding="utf-8"))
        d_raw = json.loads(settings.DEVICE_FILE.read_text(encoding="utf-8"))
        self.assertIn("session_name", s_raw)
        self.assertNotIn("lan", s_raw)
        self.assertNotIn("updates", s_raw)
        self.assertEqual(d_raw["lan"]["device_name"], "OFFICE-PC")
        self.assertEqual(d_raw["updates"]["interval"], "month")

    def test_share_uses_dynamic_region_labels(self):
        cfg = settings.load()
        cfg["region"]["in_name"] = "Симферополе"
        cfg["region"]["zone_a"]["short_label"] = "Центр"
        settings.save(cfg)
        con = support.con()
        try:
            html = share.page(con, [])
        finally:
            con.close()
        self.assertIn("Избранные квартиры — Симферополе", html)

    def test_region_presets_list_and_apply(self):
        presets = server.get_region_presets()["presets"]
        ids = {p["id"] for p in presets}
        self.assertTrue({"yalta", "simferopol", "tver", "moscow", "spb"}.issubset(ids))
        res = server.apply_region_osm({"preset_id": "simferopol"})
        self.assertEqual(res["region"]["preset_id"], "simferopol")
        cfg = settings.load()
        self.assertEqual(cfg["region"]["short_name"], "Симферополь")
        self.assertEqual(cfg["sites"]["avito"]["search_url"], "https://www.avito.ru/simferopol/kvartiry/prodam-ASgBAgICAUSSA8YQ")
        self.assertEqual(cfg["sites"]["yandex"]["region_path"], "simferopol")

    def test_osm_search_and_fetch_mocked(self):
        orig = regions._http_get_json
        self.addCleanup(setattr, regions, "_http_get_json", orig)

        def fake_get(url, timeout=10):
            if "/search?" in url and "polygon_geojson=0" in url:
                return [{
                    "osm_id": 123456, "osm_type": "relation",
                    "name": "Тверь", "display_name": "Тверь, Тверская область, Россия",
                    "lat": "56.8587", "lon": "35.9176",
                    "address": {"city": "Тверь", "state": "Тверская область"},
                }]
            return [{
                "osm_id": 123456, "osm_type": "relation",
                "name": "Тверь", "display_name": "Тверь, Тверская область, Россия",
                "lat": "56.8587", "lon": "35.9176",
                "address": {"city": "Тверь", "state": "Тверская область"},
                "geojson": {
                    "type": "Polygon",
                    "coordinates": [[[35.8, 56.8], [36.0, 56.8], [36.0, 56.9], [35.8, 56.9], [35.8, 56.8]]],
                },
            }]

        regions._http_get_json = fake_get
        found = server.search_region_osm(q="Тверь", limit=5)["results"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["osm_id"], 123456)
        self.assertEqual(found[0]["short_name"], "Тверь")

        applied = server.apply_region_osm({"osm_id": "123456", "osm_type": "relation"})
        self.assertEqual(applied["region"]["display_name"], "Тверь")
        self.assertEqual(applied["region"]["zone_b"]["mode"], "polygon")
        self.assertEqual(len(applied["region"]["zone_b"]["polygon"]), 4)
        self.assertEqual(applied["region"]["zone_c"]["mode"], "circle")
        self.assertEqual(applied["region"]["zone_c"]["radius_m"], 20000)

    def test_parse_site_urls(self):
        c = server.parse_region_site_url({"site": "cian", "url": "https://tver.cian.ru/cat.php?deal_type=sale&region=5013&p=2"})
        self.assertEqual(c["region"], 5013)
        self.assertEqual(c["host"], "tver.cian.ru")

        a = server.parse_region_site_url({"site": "avito", "url": "https://www.avito.ru/tver/kvartiry/prodam-ASgBAgICAUSSA8YQ?p=3&pmin=5000000"})
        self.assertEqual(a["region_slug"], "tver")
        self.assertEqual(a["search_url"], "https://www.avito.ru/tver/kvartiry/prodam-ASgBAgICAUSSA8YQ")

        y = server.parse_region_site_url({"site": "yandex", "url": "https://realty.yandex.ru/tver/kupit/kvartira/?rgid=420123&page=2"})
        self.assertEqual(y["region_path"], "tver")
        self.assertEqual(y["city_rgid"], "420123")

    def test_catalog_search_offline_russian_cities(self):
        for q, expected in [
            ("Воронеж", "Воронеж"),
            ("Анадырь", "Анадырь"),
            ("Уренгой", "Новый Уренгой"),
            ("Саки", "Саки"),
        ]:
            hits = server.search_region_catalog(q=q, osm=0, limit=10)["results"]
            self.assertTrue(hits, f"ожидался результат каталога для {q}")
            names = [h["short_name"] for h in hits]
            self.assertIn(expected, names)
            row = next(h for h in hits if h["short_name"] == expected)
            self.assertEqual(row["source"], "catalog")
            self.assertIsInstance(row["lat"], float)
            self.assertIsInstance(row["lon"], float)

    def test_catalog_search_and_resolve_osm_fallback_mocked(self):
        orig_http = regions._http_get_json
        orig_cian = regions._lookup_cian_region
        orig_rev = regions._reverse_osm
        self.addCleanup(setattr, regions, "_http_get_json", orig_http)
        self.addCleanup(setattr, regions, "_lookup_cian_region", orig_cian)
        self.addCleanup(setattr, regions, "_reverse_osm", orig_rev)

        def fake_get(url, timeout=10):
            if "polygon_geojson=0" in url:
                return [{
                    "osm_id": 998877, "osm_type": "relation",
                    "name": "Приморский",
                    "display_name": "посёлок Приморский, Республика Крым, Россия",
                    "lat": "45.115", "lon": "35.485",
                    "address": {"village": "Приморский", "state": "Республика Крым"},
                }]
            return [{
                "osm_id": 998877, "osm_type": "relation",
                "name": "Приморский",
                "display_name": "посёлок Приморский, Республика Крым, Россия",
                "lat": "45.115", "lon": "35.485",
                "address": {"village": "Приморский", "state": "Республика Крым"},
                "geojson": {
                    "type": "Polygon",
                    "coordinates": [[[35.46, 45.10], [35.51, 45.10], [35.51, 45.13], [35.46, 45.13], [35.46, 45.10]]],
                },
            }]

        regions._http_get_json = fake_get
        regions._lookup_cian_region = lambda name, subj="": None
        regions._reverse_osm = lambda lat, lon: {"address": {"state": "Республика Крым"}}

        hits = server.search_region_catalog(q="посёлок Приморский", osm=1, limit=8)["results"]
        osm_hits = [h for h in hits if h["source"] == "osm"]
        self.assertTrue(osm_hits)
        self.assertEqual(osm_hits[0]["short_name"], "Приморский")

        resolved = server.resolve_region_location({
            "osm_id": osm_hits[0]["osm_id"],
            "osm_type": osm_hits[0]["osm_type"],
            "short_name": "Приморский",
            "subject": "Республика Крым",
            "lat": 45.115,
            "lon": 35.485,
            "fetch_osm": True,
        })
        self.assertEqual(resolved["region"]["short_name"], "Приморский")
        self.assertEqual(resolved["region"]["zone_b"]["mode"], "polygon")
        self.assertEqual(resolved["resolution"]["cian_mode"], "subject")
        self.assertEqual(resolved["sites"]["cian"]["host"], "krym.cian.ru")
        self.assertIn("avito.ru/", resolved["sites"]["avito"]["search_url"])
        self.assertTrue(resolved["sites"]["yandex"]["region_path"])
        self.assertIn("B", resolved["boundaries"]["zones"])

    def test_resolve_from_map_simferopol_saki_corridor(self):
        orig_rev = regions._reverse_osm
        self.addCleanup(setattr, regions, "_reverse_osm", orig_rev)
        regions._reverse_osm = lambda lat, lon: {"address": {"state": "Республика Крым"}}

        # Коридор, охватывающий Симферополь (44.95, 34.10) и Саки (45.13, 33.60)
        corridor = [
            [44.88, 33.50], [45.20, 33.50], [45.20, 34.20], [44.88, 34.20],
        ]
        res = server.resolve_region_from_map({
            "center": [45.04, 33.85],
            "zone_a": {"label": "Старт", "short_label": "A", "mode": "circle", "center": [44.9521, 34.1024], "radius_m": 2000, "polygon": None},
            "zone_b": {"label": "Трасса", "short_label": "B", "mode": "polygon", "center": [45.04, 33.85], "radius_m": 15000, "polygon": corridor},
            "zone_c": {"label": "Коридор", "short_label": "C", "mode": "polygon", "center": [45.04, 33.85], "radius_m": 25000, "polygon": corridor},
        })
        self.assertIn("Симферополь", res["matched_cities"])
        self.assertIn("Саки", res["matched_cities"])
        self.assertEqual(res["subject"], "Республика Крым")
        self.assertFalse(res["sites"]["avito"]["strict_prefix"])
        self.assertTrue(res["region"]["filter_outside_c"])
        self.assertEqual(res["sites"]["cian"]["host"], "krym.cian.ru")
        self.assertEqual(res["sites"]["cian"]["region"], 181462)
        self.assertNotIn("regions", res["sites"]["cian"])
        self.assertIsInstance(res["sites"]["cian"].get("bbox"), list)
        self.assertEqual(len(res["sites"]["cian"]["bbox"]), 4)
        self.assertIsInstance(res["sites"]["yandex"].get("bbox"), list)
        self.assertEqual(len(res["sites"]["yandex"]["bbox"]), 4)
        self.assertIn("/respublika_krym/", res["sites"]["avito"]["search_url"])
        self.assertEqual(res["sites"]["yandex"]["region_path"], "krym")
        self.assertIn("summary", res["resolution"])
        self.assertTrue(any("Авито" in w for w in res["resolution"].get("warnings", [])))

    def test_resolve_from_map_disjoint_touched_zone_and_slugs(self):
        from app import geo_catalog
        orig_rev = regions._reverse_osm
        orig_cian = regions._lookup_cian_region
        self.addCleanup(setattr, regions, "_reverse_osm", orig_rev)
        self.addCleanup(setattr, regions, "_lookup_cian_region", orig_cian)
        regions._reverse_osm = lambda lat, lon: {"address": {"state": "Воронежская область", "city": "Воронеж"}}
        regions._lookup_cian_region = lambda name, subj="": None

        # Пользователь изменил только зону A (поставил в Воронеже), а зоны B/C остались на Симферополе
        res = server.resolve_region_from_map({
            "active_zone": "A",
            "touched_zones": ["A"],
            "zone_a": {"label": "A", "short_label": "A", "mode": "circle", "center": [51.6608, 39.2003], "radius_m": 2500, "polygon": None},
            "zone_b": {"label": "Симферополь", "short_label": "B", "mode": "circle", "center": [44.9521, 34.1024], "radius_m": 6000, "polygon": None},
            "zone_c": {"label": "Пригороды", "short_label": "C", "mode": "circle", "center": [44.9521, 34.1024], "radius_m": 20000, "polygon": None},
        })
        self.assertEqual(res["matched_cities"], ["Воронеж"])
        self.assertEqual(res["sites"]["cian"]["region"], 4713)
        self.assertEqual(res["sites"]["cian"]["host"], "voronezh.cian.ru")
        self.assertIsNone(res["sites"]["cian"].get("bbox"))
        self.assertIsNone(res["sites"]["yandex"].get("bbox"))
        self.assertIn("/voronezh/", res["sites"]["avito"]["search_url"])
        self.assertEqual(res["sites"]["yandex"]["region_path"], "voronezh")
        self.assertEqual(sorted(res["adjusted_zones"]), ["B", "C"])
        self.assertAlmostEqual(res["region"]["zone_c"]["center"][0], 51.6608, places=2)

        # Небольшой полигон рядом с Ялтой (город не внутри полигона) — всё равно определяет Ялту
        regions._reverse_osm = lambda lat, lon: {"address": {"state": "Республика Крым"}}
        sub_poly = [[44.480, 34.140], [44.488, 34.140], [44.488, 34.152], [44.480, 34.152]]
        res_y = server.resolve_region_from_map({
            "active_zone": "A",
            "touched_zones": ["A"],
            "zone_a": {"mode": "polygon", "center": [44.484, 34.146], "radius_m": 1000, "polygon": sub_poly},
            "zone_b": {"mode": "circle", "center": [44.484, 34.146], "radius_m": 3000, "polygon": None},
            "zone_c": {"mode": "circle", "center": [44.484, 34.146], "radius_m": 8000, "polygon": None},
        })
        self.assertEqual(res_y["matched_cities"], ["Ялта"])
        self.assertEqual(res_y["sites"]["cian"]["region"], 184739)
        self.assertEqual(res_y["sites"]["yandex"]["region_path"], "yalta")
        self.assertIsNone(res_y["sites"]["cian"].get("bbox"))
        self.assertIsNone(res_y["sites"]["yandex"].get("bbox"))

        # Удалённая точка в Тверской области (вне городов каталога) -> уровень субъекта РФ
        regions._reverse_osm = lambda lat, lon: {"address": {"state": "Тверская область"}}
        res_tv = server.resolve_region_from_map({
            "zone_a": {"mode": "circle", "center": [57.50, 36.50], "radius_m": 5000, "polygon": None},
            "zone_b": {"mode": "circle", "center": [57.50, 36.50], "radius_m": 15000, "polygon": None},
            "zone_c": {"mode": "circle", "center": [57.50, 36.50], "radius_m": 40000, "polygon": None},
        })
        self.assertEqual(res_tv["sites"]["cian"]["region"], 4619)
        self.assertEqual(res_tv["sites"]["cian"]["host"], "tver.cian.ru")
        self.assertIn("/tverskaya_oblast/", res_tv["sites"]["avito"]["search_url"])
        self.assertFalse(res_tv["sites"]["avito"]["strict_prefix"])
        self.assertEqual(res_tv["sites"]["yandex"]["region_path"], "tverskaya_oblast")

        # Проверка слагов Яндекс Недвижимости для составных названий и областей
        self.assertEqual(geo_catalog.yandex_slug("Нижний Новгород"), "nizhniy_novgorod")
        self.assertEqual(geo_catalog.yandex_slug("Ростов-на-Дону"), "rostov-na-donu")
        self.assertEqual(geo_catalog.FEDERAL_SUBJECTS["mosobl"]["yandex_path"], "moskva_i_moskovskaya_oblast")
        self.assertEqual(geo_catalog.FEDERAL_SUBJECTS["lenobl"]["yandex_path"], "sankt-peterburg_i_leningradskaya_oblast")

    def test_update_session_full_reclassifies_and_updates_registry(self):
        from app import db, sessions
        sessions.manager.ensure_initialized(apply_paths=True)
        con = db.connect()
        try:
            con.execute(
                "INSERT INTO listings(source, source_id, title, price, rooms, area, lat, lon, property_type, active) "
                "VALUES('cian', '771', 'Квартира', 9000000, 2, 55, 44.961, 34.111, 'flat', 1)"
            )
            con.execute(
                "INSERT INTO listings(source, source_id, title, price, area, plot_area, lat, lon, property_type, active) "
                "VALUES('avito', '772', 'Дом 120 м²', 15000000, 120, 6.0, 44.952, 34.102, 'house', 1)"
            )
            con.execute(
                "INSERT INTO listings(source, source_id, title, price, plot_area, lat, lon, property_type, active) "
                "VALUES('yandex', '773', 'Участок 8 сот.', 4000000, 8.0, 44.952, 34.102, 'land', 1)"
            )
            con.commit()
        finally:
            con.close()

        poly_a = [[44.958, 34.108], [44.965, 34.108], [44.965, 34.115], [44.958, 34.115]]
        res = server.update_session_full({
            "session_name": "Симферополь и пригороды",
            "region": {
                "preset_id": "simferopol",
                "display_name": "Симферополь",
                "short_name": "Симферополь",
                "genitive_name": "Симферополя",
                "filter_outside_c": True,
                "zone_a": {"label": "Квартал A", "short_label": "A", "mode": "polygon", "center": [44.961, 34.111], "radius_m": 1000, "polygon": poly_a},
                "zone_b": {"label": "Город B", "short_label": "B", "mode": "circle", "source": "manual", "center": [44.952, 34.102], "radius_m": 5000, "polygon": None},
                "zone_c": {"label": "Пригород C", "short_label": "C", "mode": "circle", "source": "manual", "center": [44.952, 34.102], "radius_m": 20000, "polygon": None},
            },
            "filters": {
                "property_types": ["flat", "house"],
                "rooms": [],
                "area_min": None,
                "area_max": None,
                "price_min": None,
                "price_max": None,
            },
            "sites": {
                "cian": {"region": 184734, "host": "krym.cian.ru", "regions": None},
                "avito": {"search_url": "https://www.avito.ru/simferopol/kvartiry/prodam", "strict_prefix": False},
                "yandex": {"region_path": "simferopol", "city_rgid": ""},
            },
        })
        self.assertEqual(res["settings"]["session_name"], "Симферополь и пригороды")
        self.assertEqual(res["settings"]["filters"]["property_types"], ["flat", "house"])
        self.assertIsNone(res["settings"]["filters"]["price_min"])
        self.assertIsNone(res["settings"]["filters"]["area_min"])
        self.assertNotIn("regions", res["settings"]["sites"]["cian"])
        self.assertEqual(res["updated"], 3)

        con = db.connect()
        try:
            rows = {r["source_id"]: dict(r) for r in con.execute("SELECT source_id, zone, excluded FROM listings")}
        finally:
            con.close()
        self.assertEqual(rows["771"]["zone"], "A")
        self.assertFalse(rows["771"]["excluded"])
        self.assertEqual(rows["772"]["zone"], "B")
        self.assertFalse(rows["772"]["excluded"])
        self.assertTrue(rows["773"]["excluded"])

        active_sess = next(s for s in res["sessions"]["sessions"] if s["active"])
        self.assertEqual(active_sess["name"], "Симферополь и пригороды")

    def test_geo_catalog_cian_ids_integrity(self):
        from app import geo_catalog

        seen = {}
        for skey, subj in geo_catalog.FEDERAL_SUBJECTS.items():
            rid = subj.get("cian_region")
            if rid is not None:
                self.assertNotIn(rid, seen, f"дубль cian_region={rid} у {seen.get(rid)} и {skey}")
                seen[rid] = skey

        self.assertEqual(geo_catalog.FEDERAL_SUBJECTS["krym"]["cian_region"], 181462)
        self.assertNotEqual(geo_catalog.FEDERAL_SUBJECTS["krym"]["cian_region"], 4591)
        self.assertEqual(geo_catalog.FEDERAL_SUBJECTS["mariel"]["cian_region"], 4591)
        self.assertEqual(geo_catalog.FEDERAL_SUBJECTS["sevastopol"]["cian_region"], 184723)
        self.assertEqual(geo_catalog.get_entry("krym-region")["sites"]["cian"]["region"], 181462)

        expected_crimea = {
            "yalta": 184739,
            "simferopol": 184734,
            "saki": 184733,
            "sevastopol": 184723,
            "alushta": 184725,
            "evpatoria": 184730,
            "feodosia": 184737,
            "kerch": 184731,
            "bakhchisaray": 184727,
            "sudak": 184736,
            "dzhankoy": 184729,
            "krym-region": 181462,
        }
        for cid, exp_rid in expected_crimea.items():
            self.assertEqual(geo_catalog.get_entry(cid)["sites"]["cian"]["region"], exp_rid, cid)

        for p in regions.CITY_PRESETS:
            entry = geo_catalog.get_entry(p["id"])
            self.assertIsNotNone(entry, f"нет записи каталога для пресета {p['id']}")
            self.assertEqual(
                p["sites"]["cian"]["region"],
                entry["sites"]["cian"]["region"],
                f"рассинхрон CITY_PRESETS и geo_catalog для {p['id']}",
            )

    def test_resolve_from_map_small_polygon_buffered_bbox_no_clipping(self):
        orig_rev = regions._reverse_osm
        self.addCleanup(setattr, regions, "_reverse_osm", orig_rev)
        calls = []

        def fake_rev(lat, lon):
            calls.append((lat, lon))
            county = "Сакский район" if lon < 33.64 else "Симферопольский район"
            return {"address": {"state": "Республика Крым", "county": county}}

        regions._reverse_osm = fake_rev

        poly = [
            [45.005108, 33.588638],
            [44.991027, 33.693009],
            [44.951193, 33.693695],
            [44.941959, 33.599625],
        ]
        res = server.resolve_region_from_map({
            "zone_a": {"label": "A", "short_label": "A", "mode": "polygon", "center": [44.972, 33.644], "radius_m": 4000, "polygon": poly},
            "zone_b": {"label": "B", "short_label": "B", "mode": "polygon", "center": [44.972, 33.644], "radius_m": 4500, "polygon": poly},
            "zone_c": {"label": "C", "short_label": "C", "mode": "polygon", "center": [44.972, 33.644], "radius_m": 5000, "polygon": poly},
        })
        self.assertLessEqual(len(calls), 5)
        self.assertEqual(res["sites"]["cian"]["region"], 181462)
        self.assertIn("/respublika_krym/", res["sites"]["avito"]["search_url"])
        self.assertFalse(res["sites"]["avito"]["strict_prefix"])
        self.assertEqual(res["sites"]["yandex"]["region_path"], "krym")

        for site_key in ("cian", "yandex"):
            bb = res["sites"][site_key]["bbox"]
            self.assertIsInstance(bb, list)
            self.assertEqual(len(bb), 4)
            min_lat, max_lat, min_lon, max_lon = bb
            for vlat, vlon in poly:
                self.assertGreater(geo.haversine_m(vlat, vlon, min_lat, vlon), 4500.0)
                self.assertGreater(geo.haversine_m(vlat, vlon, max_lat, vlon), 4500.0)
                self.assertGreater(geo.haversine_m(vlat, vlon, vlat, min_lon), 4500.0)
                self.assertGreater(geo.haversine_m(vlat, vlon, vlat, max_lon), 4500.0)

        self.assertIn("Сакский район", res["resolution"]["districts"])
        self.assertIn("Симферопольский район", res["resolution"]["districts"])
        self.assertTrue(any("Авито" in w for w in res["resolution"]["warnings"]))

    def test_resolve_from_map_cross_subject_border_sets_multi_region(self):
        orig_rev = regions._reverse_osm
        self.addCleanup(setattr, regions, "_reverse_osm", orig_rev)

        def fake_rev(lat, lon):
            if lat < 44.62:
                return {"address": {"state": "Севастополь", "county": "Балаклавский район"}}
            return {"address": {"state": "Республика Крым", "county": "Бахчисарайский район"}}

        regions._reverse_osm = fake_rev

        poly = [[44.58, 33.55], [44.68, 33.55], [44.68, 33.70], [44.58, 33.70]]
        res = server.resolve_region_from_map({
            "zone_a": {"mode": "polygon", "center": [44.64, 33.62], "radius_m": 3000, "polygon": poly},
            "zone_b": {"mode": "polygon", "center": [44.64, 33.62], "radius_m": 5000, "polygon": poly},
            "zone_c": {"mode": "polygon", "center": [44.64, 33.62], "radius_m": 7000, "polygon": poly},
        })
        self.assertEqual(res["sites"]["cian"]["regions"], [181462, 184723])
        self.assertIsInstance(res["sites"]["cian"]["bbox"], list)
        self.assertTrue(any("Яндекс" in w for w in res["resolution"]["warnings"]))
        self.assertTrue(any("Авито" in w for w in res["resolution"]["warnings"]))

    def test_resolve_from_map_does_not_pull_distant_neighbor_subject_via_search_bbox(self):
        orig_rev = regions._reverse_osm
        self.addCleanup(setattr, regions, "_reverse_osm", orig_rev)

        def fake_rev(lat, lon):
            if lat < 44.70:
                return {"address": {"state": "Севастополь", "county": "Балаклавский район"}}
            return {"address": {"state": "Республика Крым", "county": "Симферопольский район"}}

        regions._reverse_osm = fake_rev

        poly = [[44.786, 33.55], [45.22, 33.55], [45.22, 34.18], [44.786, 34.18]]
        res = server.resolve_region_from_map({
            "zone_a": {"mode": "circle", "center": [44.952, 34.102], "radius_m": 2500, "polygon": None},
            "zone_b": {"mode": "polygon", "center": [45.00, 33.86], "radius_m": 15000, "polygon": poly},
            "zone_c": {"mode": "polygon", "center": [45.00, 33.86], "radius_m": 25000, "polygon": poly},
        })
        self.assertEqual(res["sites"]["cian"]["region"], 181462)
        self.assertNotIn("regions", res["sites"]["cian"])
        self.assertLess(res["sites"]["cian"]["bbox"][0], 44.70)
        self.assertEqual(res["sites"]["cian"]["max_pages"], 80)
        self.assertEqual(res["sites"]["avito"]["max_pages"], 60)
        self.assertEqual(res["sites"]["yandex"]["max_pages"], 80)

    def test_server_merge_preserves_higher_user_max_pages_and_clamps_300(self):
        cfg = settings.load()
        cfg["sites"]["cian"]["max_pages"] = 120
        settings.save(cfg)

        out = server.update_session_full({
            "sites": {
                "cian": {"max_pages": 80},
                "avito": {"max_pages": 500},
            }
        })
        self.assertEqual(out["settings"]["sites"]["cian"]["max_pages"], 120)
        self.assertEqual(out["settings"]["sites"]["avito"]["max_pages"], 300)

    def test_simferopol_saki_real_octagon_does_not_pull_sevastopol(self):
        orig_rev = regions._reverse_osm
        self.addCleanup(setattr, regions, "_reverse_osm", orig_rev)
        queried = []

        def fake_rev(lat, lon):
            queried.append((lat, lon))
            # Пустой ЮЗ-угол описанного прямоугольника (~44.759, 33.410) и зона Севастополя
            if lat < 44.78 or (lat < 44.84 and lon < 33.55):
                return {"address": {"state": "Севастополь", "county": "Балаклавский район"}}
            return {"address": {"state": "Республика Крым", "county": "Симферопольский район"}}

        regions._reverse_osm = fake_rev

        zone_c_poly = [
            [45.168484, 33.447876],
            [45.261355, 33.612661],
            [45.17042, 34.129022],
            [45.085157, 34.365221],
            [44.941473, 34.392693],
            [44.816916, 34.318549],
            [44.785734, 34.134517],
            [44.853922, 33.505552],
        ]
        zone_b_poly = [
            [45.045389, 33.570097], [45.056061, 33.710173], [44.998796, 33.873597],
            [45.003166, 33.940202], [45.038597, 34.00062], [45.047815, 34.098815],
            [45.010448, 34.211429], [44.957996, 34.226535], [44.909387, 34.230655],
            [44.869496, 34.16885], [44.859763, 34.07684], [44.879228, 33.975217],
            [44.898687, 33.793947], [44.904523, 33.589326],
        ]
        zone_a_poly = [
            [45.005108, 33.588638], [44.991027, 33.693009],
            [44.951193, 33.693695], [44.941959, 33.599625],
        ]
        res = server.resolve_region_from_map({
            "zone_a": {"mode": "polygon", "center": [44.972322, 33.643742], "radius_m": 1500, "polygon": zone_a_poly},
            "zone_b": {"mode": "polygon", "center": [44.962811, 33.961879], "radius_m": 6000, "polygon": zone_b_poly},
            "zone_c": {"mode": "polygon", "center": [45.010433, 33.988261], "radius_m": 38786, "polygon": zone_c_poly},
        })
        self.assertFalse(any(lat < 44.78 and lon < 33.50 for lat, lon in queried),
                         f"пустой ЮЗ-угол bbox не должен опрашиваться: {queried}")
        self.assertLessEqual(len(queried), 8)
        self.assertEqual(res["sites"]["cian"]["region"], 181462)
        self.assertNotIn("regions", res["sites"]["cian"])
        # Расширенный search_bbox (±25%) сохранён без изменений
        self.assertLess(res["sites"]["cian"]["bbox"][0], 44.70)
        self.assertIn("лимит стр. 80/60/80", res["resolution"]["summary"])


if __name__ == "__main__":
    unittest.main()

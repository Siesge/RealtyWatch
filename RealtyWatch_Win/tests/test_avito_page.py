"""Выдача Авито: все объявления страницы берутся из данных для поисковиков, даже если браузер дорисовал
только часть карточек; карусель рекомендаций не собирается; у объявления без карточки адрес остаётся из базы."""
from app import runner, settings
from app.scrapers.avito import Avito
from tests.support import Case, avito_page, con, last_run, listings, run


def avito(pages_fn):
    class A(Avito):
        def _get_search_html(self, url, page=1):
            return pages_fn(int(url.split("&p=")[1]) if "&p=" in url else 1)

        def enrich(self, item):
            return item
    return A


class AvitoPage(Case):
    def setUp(self):
        super().setUp()
        self.rows = listings("avito", 100)
        self.reco = listings("avito", 5, seed=9)
        for i, r in enumerate(self.reco):
            r["source_id"] = str(5_000_000_000 + i)

    def page(self, p, drawn=None):
        return avito_page(self.rows[(p - 1) * 50: p * 50], len(self.rows), ld=True, drawn=drawn, carousel=self.reco)

    def ids(self):
        return {r[0] for r in con().execute("SELECT source_id FROM listings WHERE source='avito'")}

    def test_all_listings_even_if_cards_not_drawn(self):
        run("avito", avito(lambda p: self.page(p, drawn=12)))
        self.assertEqual(self.ids(), {r["source_id"] for r in self.rows})
        r = last_run()
        self.assertEqual((r["status"], r["collected"]), ("done", 100))

    def test_carousel_is_not_collected(self):
        run("avito", avito(lambda p: self.page(p)))
        self.assertFalse(self.ids() & {r["source_id"] for r in self.reco})

    def test_address_kept_when_card_not_drawn(self):
        run("avito", avito(lambda p: self.page(p)))           # все карточки — адреса записаны
        run("avito", avito(lambda p: self.page(p, drawn=0)))  # ни одной карточки — только данные для поисковиков
        c = con()
        missing = c.execute("SELECT COUNT(*) FROM listings WHERE source='avito' AND (address IS NULL OR address='')").fetchone()[0]
        self.assertEqual(missing, 0)
        self.assertEqual(c.execute("SELECT COUNT(*) FROM listings WHERE source='avito' AND active=0").fetchone()[0], 0)

    def test_fallback_without_schema_data(self):
        run("avito", avito(lambda p: avito_page(self.rows[(p - 1) * 50: p * 50], len(self.rows), carousel=self.reco)))
        self.assertEqual(self.ids(), {r["source_id"] for r in self.rows})


class AvitoFarCityPrefilterTests(Case):
    def _corridor_cfg(self, strict_prefix=False):
        cfg = settings.load()
        cfg["sites"]["avito"]["strict_prefix"] = strict_prefix
        cfg["sites"]["avito"]["search_url"] = "https://www.avito.ru/respublika_krym/kvartiry/prodam"
        cfg["region"] = {
            "zone_a": {"mode": "circle", "center": [44.952, 34.102], "radius_m": 2500, "polygon": None},
            "zone_b": {"mode": "circle", "center": [44.952, 34.102], "radius_m": 8000, "polygon": None},
            "zone_c": {
                "mode": "polygon",
                "center": [45.04, 33.85],
                "radius_m": 25000,
                "polygon": [[44.88, 33.50], [45.20, 33.50], [45.20, 34.20], [44.88, 34.20]],
            },
            "filter_outside_c": True,
        }
        return cfg

    def test_should_skip_details_policy(self):
        cfg = self._corridor_cfg(strict_prefix=False)
        sc = Avito(cfg, lambda m: None, None, lambda **k: None)
        reg = cfg["region"]

        for far_slug in ("kerch", "feodosiya", "dzhankoy", "yalta"):
            skip, got = sc.should_skip_details({"url": f"https://www.avito.ru/{far_slug}/kvartiry/123_1"}, region=reg)
            self.assertEqual((skip, got), (True, far_slug))

        for keep_slug in ("simferopol", "saki", "mirnoe", "gvardeyskoe", "zhavoronki"):
            skip, got = sc.should_skip_details({"url": f"https://www.avito.ru/{keep_slug}/kvartiry/123_2"}, region=reg)
            self.assertEqual((skip, got), (False, None), keep_slug)

        # Для зоны только вокруг Симферополя (без Сак) Евпатория тоже > 35 км и пропускается
        simf_only = {
            "zone_c": {"mode": "circle", "center": [44.9521, 34.1024], "radius_m": 15000, "polygon": None}
        }
        self.assertEqual(
            sc.should_skip_details({"url": "https://www.avito.ru/evpatoriya/kvartiry/123_3"}, region=simf_only),
            (True, "evpatoriya"),
        )

        # При отсутствии zone_c не пропускаем ничего
        self.assertEqual(
            sc.should_skip_details({"url": "https://www.avito.ru/kerch/kvartiry/123_4"}, region={}),
            (False, None),
        )

        # При strict_prefix=True пред-фильтр выключен
        sc_strict = Avito(self._corridor_cfg(strict_prefix=True), lambda m: None, None, lambda **k: None)
        self.assertEqual(
            sc_strict.should_skip_details({"url": "https://www.avito.ru/kerch/kvartiry/123_5"}, region=reg),
            (False, None),
        )

    def test_runner_skips_far_city_details_and_logs_count(self):
        cfg = self._corridor_cfg(strict_prefix=False)
        settings.save(cfg)

        rows = listings("avito", 3, seed=404)
        rows[0]["source_id"] = "9001"
        rows[0]["url"] = "https://www.avito.ru/kerch/kvartiry/2-k_60_m_9001"
        rows[0]["address"] = "Керчь, ул. Ленина, 1"
        rows[1]["source_id"] = "9002"
        rows[1]["url"] = "https://www.avito.ru/mirnoe/kvartiry/2-k_60_m_9002"
        rows[1]["address"] = "Мирное, ул. Садовая, 2"
        rows[2]["source_id"] = "9003"
        rows[2]["url"] = "https://www.avito.ru/simferopol/kvartiry/2-k_60_m_9003"
        rows[2]["address"] = "Симферополь, ул. Кирова, 3"
        for r in rows:
            r["source"] = "avito"
            r["lat"] = None
            r["lon"] = None
            r["details_fetched"] = 0
            r["price"] = 10_000_000
            r["rooms"] = 2
            r["area"] = 60.0
            r["property_type"] = "flat"
            r["renovation"] = "euro"
            r["is_share"] = False
            r["is_encumbrance"] = False
            r["is_auction"] = False

        enriched_ids = []
        logs = []

        class ASpy(Avito):
            def wait(self):
                pass

            def close(self):
                pass

            def _get_search_html(self, url, page=1):
                return avito_page(rows, 3, ld=False)

            def _load_page(self, page, base_url=None):
                return 3, [(r["source_id"], None, None) for r in rows], {"dom": 3, "raw": 3}

            def _from_list(self, it, prefix, default_pt="flat"):
                return None

            def listings(self):
                for r in rows:
                    yield dict(r)
                self.finish(2, 1, 60, 3, 3)

            def enrich(self, item):
                enriched_ids.append(item["source_id"])
                item["details_fetched"] = 1
                return item

        orig_scrapers = dict(runner.SCRAPERS)
        runner.SCRAPERS["avito"] = ASpy
        try:
            mgr = runner.RunManager()
            orig_log = mgr._log
            mgr._log = lambda src, msg: (logs.append(msg), orig_log(src, msg))[1]
            mgr.start(["avito"])
            import time
            deadline = time.time() + 10.0
            while mgr.any_running() and time.time() < deadline:
                time.sleep(0.02)
            self.assertFalse(mgr.any_running())
        finally:
            runner.SCRAPERS.clear()
            runner.SCRAPERS.update(orig_scrapers)

        self.assertEqual(sorted(enriched_ids), ["9002", "9003"])
        self.assertTrue(any("пропущены детали далёких городов: 1" in m for m in logs), f"нет лога пропуска: {logs}")

    def test_finish_message_includes_coverage_percent_and_max_pages_hint(self):
        sc = Avito(self._corridor_cfg(strict_prefix=False), lambda m: None, None, lambda **k: None)
        sc.finish(61, 100, 60, 3000, 5000)
        self.assertFalse(sc.complete)
        self.assertIn("~60%", sc.incomplete_reason)
        self.assertIn("Макс. страниц", sc.incomplete_reason)
        self.assertIn("60", sc.incomplete_reason)

    def test_should_skip_details_new_crimean_towns(self):
        cfg = self._corridor_cfg(strict_prefix=False)
        sc = Avito(cfg, lambda m: None, None, lambda **k: None)
        reg = cfg["region"]
        for far_slug in ("krasnoperekopsk", "armyansk", "schelkino"):
            skip, got = sc.should_skip_details({"url": f"https://www.avito.ru/{far_slug}/kvartiry/123_9"}, region=reg)
            self.assertEqual((skip, got), (True, far_slug), far_slug)

    def test_multi_category_checkpoint_resumes_house_page_3_without_restarting_flat(self):
        from app.net import Blocked

        cfg = self._corridor_cfg(strict_prefix=False)
        cfg["filters"]["property_types"] = ["flat", "house"]
        cfg["sites"]["avito"]["max_pages"] = 60
        settings.save(cfg)

        flat_rows = listings("avito", 100, seed=51)
        house_rows = listings("avito", 200, seed=52)
        for i, r in enumerate(house_rows):
            r["source_id"] = str(6_000_000_000 + i)

        calls = []
        ctl = {"failed": False}

        class AMulti(Avito):
            def wait(self):
                pass

            def close(self):
                pass

            def enrich(self, item):
                return item

            def _get_search_html(self, url, page=1):
                cat = "house" if "doma_dachi_kottedzhi" in url else "flat"
                calls.append((cat, page))
                if cat == "house" and page == 3 and not ctl["failed"]:
                    ctl["failed"] = True
                    raise Blocked("сбой на house стр. 3")
                pool = flat_rows if cat == "flat" else house_rows
                chunk = pool[(page - 1) * 50: page * 50]
                html = avito_page(chunk, len(pool))
                self.http.last_text = html
                return html

        orig_scrapers = dict(runner.SCRAPERS)
        runner.SCRAPERS["avito"] = AMulti
        try:
            mgr = runner.RunManager()
            mgr._retry_pause = lambda retry_num, stop: None
            mgr.start(["avito"])
            import time
            deadline = time.time() + 10.0
            while mgr.any_running() and time.time() < deadline:
                time.sleep(0.02)
            self.assertFalse(mgr.any_running())
        finally:
            runner.SCRAPERS.clear()
            runner.SCRAPERS.update(orig_scrapers)

        self.assertTrue(ctl["failed"])
        self.assertEqual(calls.count(("flat", 1)), 1, f"flat перекачался с нуля: {calls}")
        self.assertEqual(calls.count(("flat", 2)), 1)
        self.assertEqual(calls.count(("house", 1)), 1)
        self.assertEqual(calls.count(("house", 2)), 1)
        self.assertEqual(calls.count(("house", 3)), 2, f"ожидался повтор ровно с house стр. 3: {calls}")
        self.assertEqual(calls.count(("house", 4)), 1)
        r = last_run()
        self.assertEqual(r["status"], "done")

    def test_multi_category_finish_prints_per_category_breakdown(self):
        cfg = self._corridor_cfg(strict_prefix=False)
        cfg["filters"]["property_types"] = ["flat", "house"]
        cfg["sites"]["avito"]["max_pages"] = 60
        settings.save(cfg)

        sc = Avito(cfg, lambda m: None, None, lambda **k: None)
        sc.runlog = type("_RL", (), {"line": lambda *a: None, "snapshot": lambda *a: None})()

        def fake_gen(url, default_pt="flat", **kw):
            ro = kw.get("result_out")
            if default_pt == "flat":
                ro.update(page=61, pages=210, limit=60, found=3000, declared=10500)
            else:
                ro.update(page=61, pages=72, limit=60, found=3000, declared=3600)
            return iter(())

        sc._listings_for_url = fake_gen
        list(sc.listings())
        self.assertFalse(sc.complete)
        self.assertIn("flat 60/210 (~29%)", sc.incomplete_reason)
        self.assertIn("house 60/72 (~83%)", sc.incomplete_reason)
        self.assertIn("Макс. страниц", sc.incomplete_reason)

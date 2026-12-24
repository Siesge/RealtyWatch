"""Тесты Яндекс Недвижимости: извлечение состояния в режиме браузера (raw_html / evaluate / DOM)
и автоматическое дробление ценового диапазона при превышении потолка 25 страниц / 500 объявлений."""
import json
import math
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit
import unittest

from app import runner, server, settings
from app.net import Blocked
from app.scrapers.yandex import ITEM_CAP, PAGE_CAP, PER_PAGE, Yandex, parse_state
from tests.support import Case, con, counts, last_run, listings, run, yandex_offer


def _wait_idle(mgr: runner.RunManager, timeout: float = 10.0):
    import time
    deadline = time.time() + timeout
    while mgr.any_running() and time.time() < deadline:
        time.sleep(0.02)
    assert not mgr.any_running(), "фоновый поток сбора не завершился вовремя"


def _make_state(offers, total_items, total_pages=None):
    if total_pages is None:
        total_pages = min(PAGE_CAP, math.ceil(total_items / PER_PAGE)) if total_items > 0 else 0
    return {
        "search": {
            "offers": {
                "entities": offers,
                "pager": {"totalItems": total_items, "totalPages": total_pages},
            }
        }
    }


class YandexBrowserStateTests(Case):
    """Задача 2: в браузере клиентские скрипты Яндекса удаляют <script>window.INITIAL_STATE</script> из DOM."""

    def setUp(self):
        super().setUp()
        self.log = []
        self.y = Yandex(settings.load(), self.log.append, None, lambda **k: None)
        self.sample_offer = yandex_offer(listings("yandex", 1)[0])
        self.st = _make_state([self.sample_offer], 1, 1)

    def test_is_ready_handles_post_hydration_dom_and_blocks_captcha_or_blank(self):
        url = "https://realty.yandex.ru/yalta/kupit/kvartira/?page=2"
        stripped_dom = (
            "<html><head><title>Купить квартиру от 40 м² в Ялте | Страница 2 из 25</title></head>"
            '<body><a href="/offer/12345/">1-к.</a><script>window.__ROUTER_SNAPSHOT__={};</script></body></html>'
        )
        self.assertTrue(self.y.is_ready(stripped_dom, url))
        self.assertTrue(self.y.is_ready('<script>window.INITIAL_STATE={"a":1};</script>', url))
        self.assertFalse(self.y.is_ready("<html><body>Перенаправление…</body></html>", url))
        self.assertFalse(self.y.is_ready(stripped_dom, "https://realty.yandex.ru/showcaptcha?retpath=x"))
        self.assertFalse(self.y.is_ready("<html>SmartCaptcha</html>", url))

    def test_browser_extracts_state_in_priority_raw_html_then_evaluate_then_dom(self):
        stripped_dom = (
            "<html><head><title>Яндекс Недвижимость</title></head>"
            '<body><a href="/offer/12345/">Объявление</a><script>window.__ROUTER_SNAPSHOT__={};</script></body></html>'
        )
        raw_ssr = f'<script nonce="xyz">window.INITIAL_STATE={json.dumps(self.st)};window.__OTHER__=1;</script>'

        # 1) HTTP кидает showcaptcha -> переключение на браузер; DOM уже без INITIAL_STATE, берём из raw_html()
        self.y.http.get = lambda url, **kw: (_ for _ in ()).throw(Blocked("HTTP 200 https://realty.yandex.ru/showcaptcha"))
        eval_called = {"n": 0}
        fake_b1 = SimpleNamespace(
            goto=lambda url: stripped_dom,
            raw_html=lambda: raw_ssr,
            evaluate=lambda js: (eval_called.__setitem__("n", eval_called["n"] + 1), None)[1],
        )
        self.y.get_browser = lambda: fake_b1
        offers, pager = self.y._load(1)
        self.assertTrue(self.y.use_browser)
        self.assertEqual(len(offers), 1)
        self.assertEqual(pager["totalItems"], 1)
        self.assertEqual(eval_called["n"], 0, "при наличии INITIAL_STATE в raw_html() вызов evaluate() не нужен")

        # 2) raw_html() пустой -> берём объект из window.INITIAL_STATE через evaluate()
        fake_b2 = SimpleNamespace(
            goto=lambda url: stripped_dom,
            raw_html=lambda: None,
            evaluate=lambda js: self.st if "window.INITIAL_STATE" in js else None,
        )
        self.y.get_browser = lambda: fake_b2
        offers2, _ = self.y._load(1)
        self.assertEqual(len(offers2), 1)

        # 3) raw_html() и evaluate() пусты, но состояние осталось в DOM -> берём из DOM
        fake_b3 = SimpleNamespace(
            goto=lambda url: raw_ssr,
            raw_html=lambda: None,
            evaluate=lambda js: None,
        )
        self.y.get_browser = lambda: fake_b3
        offers3, _ = self.y._load(1)
        self.assertEqual(len(offers3), 1)

        # 4) Ни в одном источнике состояния нет -> снимок и IOError
        snaps = []
        self.y.runlog = SimpleNamespace(
            request=lambda *a: None, line=lambda *a: None,
            snapshot=lambda body, reason, ext="html": snaps.append((body, reason)),
        )
        page_ns = SimpleNamespace(content=lambda: stripped_dom, url="https://realty.yandex.ru/yalta/kupit/kvartira/")
        fake_b4 = SimpleNamespace(page=page_ns, goto=lambda url: stripped_dom, raw_html=lambda: None, evaluate=lambda js: None)
        self.y.browser = fake_b4
        self.y.get_browser = lambda: fake_b4
        with self.assertRaises(IOError) as ctx:
            self.y._load(1)
        self.assertIn("нет INITIAL_STATE", str(ctx.exception))
        self.assertEqual(len(snaps), 1)
        self.assertEqual(snaps[0][1], "нет INITIAL_STATE")
        self.assertIsNone(parse_state(None))
        self.assertIsNone(parse_state("<html></html>"))


class YandexPaginationSplitTests(Case):
    """Задача 3: обход потолка 25 страниц / 500 объявлений дроблением ценового диапазона [lo, hi]."""

    def setUp(self):
        super().setUp()
        self._orig_scrapers = dict(runner.SCRAPERS)
        self._orig_mgr = server.manager
        self.mgr = runner.RunManager()
        server.manager = self.mgr
        self.addCleanup(self._restore)

    def _restore(self):
        runner.SCRAPERS.clear()
        runner.SCRAPERS.update(self._orig_scrapers)
        server.manager = self._orig_mgr

    def _build_671_catalog(self):
        """671 квартира в диапазоне 8 000 000 .. 14 000 000 ₽:
        - 520 шт. в [8 000 000 .. 11 000 000] (вызывает рекурсивное второе деление на [8M..9.5M] и [9.5M+1..11M]),
        - явные квартиры ровно на стыках 9 500 000, 9 500 001, 11 000 000, 11 000 001,
        - 151 шт. в [11 000 001 .. 12 500 000], и 0 шт. в пустом хвосте (если бы дробился дальше)."""
        rows = listings("yandex", 671, seed=101)
        boundary_prices = [8_000_000, 9_500_000, 9_500_001, 11_000_000, 11_000_001, 14_000_000]
        for idx, r in enumerate(rows):
            if idx < len(boundary_prices):
                r["price"] = boundary_prices[idx]
            elif idx < 260:
                r["price"] = 8_010_000 + idx * 4_000          # <= 9 500 000
            elif idx < 520:
                r["price"] = 9_510_000 + (idx - 260) * 5_000  # 9 510 000 .. 10 805 000 (в сумме 520 > 500 в [8M..11M])
            else:
                r["price"] = 11_010_000 + (idx - 520) * 15_000
            r["source_id"] = str(50_000_000 + idx)
            r["url"] = f"https://realty.yandex.ru/offer/{r['source_id']}/"
        return [yandex_offer(r) for r in rows]

    @staticmethod
    def _serve_yandex_cap(catalog, lo, hi, page_idx, duplicate_probe_offer=None):
        matched = [o for o in catalog if lo <= int(o["price"]["value"]) <= hi]
        total_items = len(matched)
        total_pages = min(PAGE_CAP, math.ceil(total_items / PER_PAGE)) if total_items > 0 else 0
        capped = matched[: PAGE_CAP * PER_PAGE]
        chunk = list(capped[page_idx * PER_PAGE: (page_idx + 1) * PER_PAGE])
        if duplicate_probe_offer is not None and page_idx == 0 and chunk and lo > 11_000_000:
            # Имитируем объявление, которое продавец переоценил прямо во время сбора (попало в оба поддиапазона)
            chunk = [duplicate_probe_offer] + chunk
        return _make_state(chunk, total_items, total_pages)

    def test_recursive_price_split_collects_all_671_verifies_missing_and_keeps_monotonic_progress(self):
        cfg = settings.load()
        cfg["filters"]["rooms"] = [1]  # фиксируем 1 комнатность, чтобы проверять чистую бисекцию цены
        cfg["filters"]["price_min"] = 8_000_000
        cfg["filters"]["price_max"] = 14_000_000
        settings.save(cfg)

        catalog = self._build_671_catalog()
        gone_row = listings("yandex", 1, seed=999)[0]
        gone_row["source_id"] = "99999999"
        gone_row["price"] = 10_200_000
        gone_offer = yandex_offer(gone_row)

        # Первичный прогон с 672 квартирами (671 + 1, которая затем исчезнет и должна быть проверена через verify!)
        full_initial = catalog + [gone_offer]
        verified_ids = []
        progress_log = []

        class YSplit(Yandex):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                orig_pr = self.progress

                def tracked_progress(**pkw):
                    if "page" in pkw and "pages" in pkw:
                        progress_log.append((pkw["page"], pkw["pages"], pkw.get("total")))
                    return orig_pr(**pkw)

                self.progress = tracked_progress

            def wait(self):
                pass

            def close(self):
                pass

            def verify(self, row):
                verified_ids.append(str(row["source_id"]))
                return "removed", "на Яндексе объявление снято с публикации", None

        def make_http_get(pool, inject_dup=False):
            def fake_get(url, **kw):
                qs = parse_qs(urlsplit(url).query)
                lo = int(qs["priceMin"][0])
                hi = int(qs["priceMax"][0])
                p = int(qs.get("page", ["1"])[0]) - 1
                st = self._serve_yandex_cap(pool, lo, hi, p, duplicate_probe_offer=pool[0] if inject_dup else None)
                return SimpleNamespace(text=f"<script>window.INITIAL_STATE = {json.dumps(st)};</script>", status_code=200, url=url)
            return fake_get

        class YRun1(YSplit):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                self.http.get = make_http_get(full_initial)

        run("yandex", YRun1)
        r1 = last_run()
        self.assertEqual((r1["status"], r1["declared"], r1["collected"]), ("done", 672, 672))
        self.assertEqual(counts("yandex")["total"], 672)

        # Второй прогон: 671 квартира осталась (> 500!), 1 квартира пропала + дубль на стыке диапазонов
        progress_log.clear()

        class YRun2(YSplit):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                self.http.get = make_http_get(catalog, inject_dup=True)

        run("yandex", YRun2)
        r2 = last_run()
        self.assertEqual((r2["status"], r2["declared"], r2["collected"]), ("done", 671, 671))
        self.assertEqual(verified_ids, ["99999999"], "при полном обходе через дробление _handle_missing обязан запуститься")
        self.assertEqual(counts("yandex")["removed"], 1)

        # Проверяем все граничные цены (ни одно объявление на mid / mid+1 не потеряно)
        c = con()
        active_ids = {r[0] for r in c.execute("SELECT source_id FROM listings WHERE source='yandex' AND active=1")}
        c.close()
        self.assertEqual(len(active_ids), 671)
        for idx in range(6):
            self.assertIn(str(50_000_000 + idx), active_ids)

        # Прогресс-бар монотонно растёт без откатов и завершается на 100%
        self.assertGreater(len(progress_log), 30)
        pages_seq = [p for p, _, _ in progress_log]
        ratios = [p / tot_p for p, tot_p, _ in progress_log]
        self.assertEqual(pages_seq, sorted(pages_seq), "номер шага прогресса не должен откатываться назад")
        for i in range(1, len(ratios)):
            self.assertGreaterEqual(ratios[i] + 1e-9, ratios[i - 1], f"откат доли прогресса на шаге {i}: {progress_log[i-1]} -> {progress_log[i]}")
        self.assertEqual(progress_log[-1][0], progress_log[-1][1], "финальный шаг прогресса должен быть 100%")

    def test_split_checkpoint_resumes_exact_subrange_and_page_on_retry_and_manual_continue(self):
        cfg = settings.load()
        cfg["filters"]["price_min"] = 8_000_000
        cfg["filters"]["price_max"] = 14_000_000
        settings.save(cfg)

        catalog = self._build_671_catalog()
        req_log = []
        ctl = {"fail_hi_p3_left": 2, "hard_block_hi_p5": True}
        serve_fn = self._serve_yandex_cap

        class YResumable(Yandex):
            def wait(self):
                pass

            def close(self):
                pass

            def _load(self, index, price_min=None, price_max=None):
                lo = self.cfg["filters"]["price_min"] if price_min is None else price_min
                hi = self.cfg["filters"]["price_max"] if price_max is None else price_max
                req_log.append((lo, hi, index))
                if lo == 11_000_001 and index == 2 and ctl["fail_hi_p3_left"] > 0:
                    ctl["fail_hi_p3_left"] -= 1
                    raise IOError("curl timeout on subrange page 3")
                if lo == 11_000_001 and index == 4 and ctl["hard_block_hi_p5"]:
                    raise Blocked("капча на 5-й странице последнего поддиапазона")
                st = serve_fn(catalog, lo, hi, index)
                so = st["search"]["offers"]
                return so["entities"], so["pager"]

        self.mgr._retry_pause = lambda retry_num, stop: None
        runner.SCRAPERS["yandex"] = YResumable
        self.mgr.start(["yandex"])
        _wait_idle(self.mgr)

        # На index=2 во втором полуинтервале сработали 2 автоповтора, а на index=4 все 5 автопопыток упёрлись в капчу
        st_mid = self.mgr.snapshot()["status"]["yandex"]
        self.assertEqual(st_mid["state"], "blocked")
        self.assertTrue(st_mid["can_continue"])
        self.assertEqual(req_log.count((8_000_000, 14_000_000, 0)), 1, "корневой диапазон запрашивался ровно 1 раз")
        self.assertEqual(req_log.count((8_000_000, 9_500_000, 0)), 1, "первый завершённый поддиапазон не перекачивался")
        self.assertEqual(req_log.count((9_500_001, 11_000_000, 0)), 1, "второй завершённый поддиапазон не перекачивался")
        self.assertEqual(req_log.count((11_000_001, 14_000_000, 0)), 1, "первые страницы текущего поддиапазона не перекачивались")
        self.assertEqual(req_log.count((11_000_001, 14_000_000, 2)), 3, "1 попытка + 2 автоповтора на стр. 3")
        self.assertEqual(req_log.count((11_000_001, 14_000_000, 4)), 6, "1 попытка + 5 автоповторов на стр. 5")

        # Снимаем блокировку и нажимаем «Продолжить» -> возобновляется ровно с (11_000_001, 14_000_000, index=4)
        ctl["hard_block_hi_p5"] = False
        server.run_continue({"source": "yandex"})
        _wait_idle(self.mgr)

        st_fin = self.mgr.snapshot()["status"]["yandex"]
        self.assertEqual(st_fin["state"], "done")
        self.assertEqual(req_log.count((8_000_000, 14_000_000, 0)), 1)
        self.assertEqual(req_log.count((11_000_001, 14_000_000, 3)), 1)
        self.assertEqual(req_log.count((11_000_001, 14_000_000, 4)), 7)

        c = con()
        r = c.execute("SELECT status, declared, collected FROM runs WHERE id=?", (st_fin["run_id"],)).fetchone()
        c.close()
        self.assertEqual((r["status"], r["declared"], r["collected"]), ("done", 671, 671))

    def test_degenerate_identical_price_over_500_stops_splitting_and_marks_partial(self):
        """Защита от зацикливания: если >500 объявлений имеют строго одну и ту же цену (lo == hi),
        дробление останавливается, а finish() честно помечает прогон partial (500 < 90% от 600)."""
        cfg = settings.load()
        cfg["filters"]["price_min"] = 10_000_000
        cfg["filters"]["price_max"] = 10_000_004  # узкий интервал: за 3 шага доходит до lo == hi == 10_000_000
        settings.save(cfg)

        rows = listings("yandex", 600, seed=77)
        for idx, r in enumerate(rows):
            r["price"] = 10_000_000
            r["source_id"] = str(80_000_000 + idx)
        same_price_catalog = [yandex_offer(r) for r in rows]
        serve_fn = self._serve_yandex_cap

        class YDegenerate(Yandex):
            def wait(self):
                pass

            def close(self):
                pass

            def verify(self, row):
                raise AssertionError("при неполном покрытии 500/600 снятие проверяться не должно")

            def _load(self, index, price_min=None, price_max=None):
                lo = self.cfg["filters"]["price_min"] if price_min is None else price_min
                hi = self.cfg["filters"]["price_max"] if price_max is None else price_max
                st = serve_fn(same_price_catalog, lo, hi, index)
                so = st["search"]["offers"]
                return so["entities"], so["pager"]

        run("yandex", YDegenerate)
        r = last_run()
        self.assertEqual(r["status"], "partial")
        self.assertEqual(r["declared"], 600)
        self.assertEqual(r["collected"], 500)

    def test_fuzzy_relaxed_price_bounds_stops_bisecting_and_reaches_house(self):
        """Живая релаксация Яндекса: узкое окно возвращает размытые цены (±250 тыс. ₽) и totalItems=999.
        Скрапер прекращает дробление без depth=12 и успевает дойти до категории house."""
        cfg = settings.load()
        cfg["filters"]["property_types"] = ["flat", "house"]
        cfg["filters"]["price_min"] = 4_600_000
        cfg["filters"]["price_max"] = 4_900_000
        settings.save(cfg)

        flat_reqs = []
        house_reqs = []
        logs = []

        house_rows = listings("yandex", 5, seed=321)
        for i, hr in enumerate(house_rows):
            hr["source_id"] = str(91_000_000 + i)
            hr["price"] = 4_750_000
            hr["property_type"] = "house"
        house_offers = []
        for hr in house_rows:
            ho = yandex_offer(hr)
            ho["offerCategory"] = "HOUSE"
            ho["house"] = {"houseType": "HOUSE"}
            house_offers.append(ho)

        def make_fuzzy_offers(tag):
            out = []
            # 10 объявлений по 4.75M + 10 размытых за пределами [4.6M, 4.9M] (4.4M..5.1M)
            fuzzy_prices = [4_400_000, 4_420_000, 4_450_000, 4_480_000, 4_500_000,
                            5_000_000, 5_020_000, 5_050_000, 5_080_000, 5_100_000]
            for i in range(20):
                row = listings("yandex", 1, seed=500 + i)[0]
                row["source_id"] = f"70{tag}{i:02d}"
                row["price"] = 4_750_000 if i < 10 else fuzzy_prices[i - 10]
                out.append(yandex_offer(row))
            return out

        class YFuzzy(Yandex):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                orig_log = self.log
                self.log = lambda m: (logs.append(m), orig_log(m))[1]

            def wait(self):
                pass

            def close(self):
                pass

            def _load(self, index, price_min=None, price_max=None, category="flat"):
                lo = self.cfg["filters"]["price_min"] if price_min is None else price_min
                hi = self.cfg["filters"]["price_max"] if price_max is None else price_max
                if category == "house":
                    house_reqs.append((lo, hi, index))
                    return house_offers, {"totalItems": 5, "totalPages": 1}
                flat_reqs.append((lo, hi, index))
                return make_fuzzy_offers(len(flat_reqs)), {"totalItems": 999, "totalPages": 25}

        run("yandex", YFuzzy)
        self.assertLess(len(flat_reqs), 10, f"слишком много запросов по flat: {flat_reqs}")
        self.assertTrue(all((hi - lo) >= 50_000 for lo, hi, _ in flat_reqs), f"дошло до узкого окна: {flat_reqs}")
        self.assertTrue(any("⚠" in m and "цены вне диапазона" in m for m in logs), f"нет предупреждения в логе: {logs}")
        self.assertTrue(house_reqs, "категория house не была запущена")

        c = con()
        h_cnt = c.execute("SELECT COUNT(*) FROM listings WHERE source='yandex' AND property_type='house'").fetchone()[0]
        c.close()
        self.assertEqual(h_cnt, 5)

    def test_plateau_and_stale_pages_stop_splitting_and_avoid_25_duplicate_pages(self):
        """Плато totalItems (2 деления подряд без снижения) останавливает деление,
        а stale_pages в размытом/плато-окне завершает диапазон после 4 повторных страниц (5 стр. вместо 25)."""
        cfg = settings.load()
        cfg["filters"]["price_min"] = 8_000_000
        cfg["filters"]["price_max"] = 12_000_000
        settings.save(cfg)

        reqs = []
        logs = []
        dup_rows = listings("yandex", 20, seed=611)
        for i, dr in enumerate(dup_rows):
            dr["source_id"] = str(61_000_000 + i)
            dr["price"] = 8_200_000 + i * 10_000
        dup_offers = [yandex_offer(dr) for dr in dup_rows]

        right_rows = listings("yandex", 10, seed=612)
        for i, rr in enumerate(right_rows):
            rr["source_id"] = str(62_000_000 + i)
            rr["price"] = 11_000_000 + i * 20_000
        right_offers = [yandex_offer(rr) for rr in right_rows]

        class YPlateau(Yandex):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                orig_log = self.log
                self.log = lambda m: (logs.append(m), orig_log(m))[1]

            def wait(self):
                pass

            def close(self):
                pass

            def _load(self, index, price_min=None, price_max=None):
                lo = self.cfg["filters"]["price_min"] if price_min is None else price_min
                hi = self.cfg["filters"]["price_max"] if price_max is None else price_max
                reqs.append((lo, hi, index))
                if lo >= 10_000_001:
                    return right_offers, {"totalItems": 10, "totalPages": 1}
                if lo >= 9_000_001:
                    return [], {"totalItems": 0, "totalPages": 0}
                return dup_offers, {"totalItems": 502, "totalPages": 25}

        run("yandex", YPlateau)
        left_plateau_reqs = [(lo, hi, idx) for lo, hi, idx in reqs if lo == 8_000_000 and hi == 9_000_000]
        self.assertEqual([idx for _, _, idx in left_plateau_reqs], [0, 1, 2, 3, 4],
                         f"ожидалась остановка на 5-й странице из-за 4 дублей подряд, а не 25 стр.: {left_plateau_reqs}")
        self.assertTrue(any("плато" in m for m in logs), f"нет предупреждения о плато: {logs}")
        self.assertTrue(any("уже собраны" in m for m in logs), f"нет лога о досрочном завершении stale-диапазона: {logs}")

        c = con()
        collected_ids = {r[0] for r in c.execute("SELECT source_id FROM listings WHERE source='yandex'")}
        c.close()
        self.assertTrue({str(62_000_000 + i) for i in range(10)}.issubset(collected_ids), "правая половина не собралась")

    def test_normal_range_with_duplicate_first_two_pages_reads_all_pages(self):
        """Обычный (не размытый) диапазон с дублирующимися свежими DATE_DESC на стр. 1–2
        НЕ обрывается преждевременно — уникальные объявления со стр. 3–6 собираются полностью."""
        cfg = settings.load()
        cfg["filters"]["price_min"] = 8_000_000
        cfg["filters"]["price_max"] = 14_000_000
        settings.save(cfg)

        dup_rows = listings("yandex", 20, seed=901)
        for i, dr in enumerate(dup_rows):
            dr["source_id"] = str(93_000_000 + i)
            dr["price"] = 9_000_000 + i * 10_000
        dup_offers = [yandex_offer(dr) for dr in dup_rows]

        deep_rows = listings("yandex", 4, seed=902)
        for i, dr in enumerate(deep_rows):
            dr["source_id"] = str(94_000_000 + i)
            dr["price"] = 9_500_000 + i * 20_000
        deep_offers = [yandex_offer(dr) for dr in deep_rows]

        right_pages = []

        class YNormalDup(Yandex):
            def wait(self):
                pass

            def close(self):
                pass

            def _load(self, index, price_min=None, price_max=None):
                lo = self.cfg["filters"]["price_min"] if price_min is None else price_min
                hi = self.cfg["filters"]["price_max"] if price_max is None else price_max
                if (lo, hi) == (8_000_000, 14_000_000):
                    return dup_offers, {"totalItems": 600, "totalPages": 25}
                if lo == 8_000_000:
                    return [], {"totalItems": 0, "totalPages": 0}
                right_pages.append(index)
                if index in (0, 1, 2):
                    return dup_offers, {"totalItems": 120, "totalPages": 6}
                if index == 5:
                    return deep_offers, {"totalItems": 120, "totalPages": 6}
                return dup_offers, {"totalItems": 120, "totalPages": 6}

        run("yandex", YNormalDup)
        self.assertEqual(right_pages, [0, 1, 2, 3, 4, 5])
        c = con()
        got_ids = {r[0] for r in c.execute("SELECT source_id FROM listings WHERE source='yandex'")}
        c.close()
        self.assertTrue({str(94_000_000 + i) for i in range(4)}.issubset(got_ids))

    def test_dense_1room_splits_by_area_and_bbox_with_checkpoint_resume(self):
        """Густое 1-к окно > 500 дополнительно делится по площади (areaMin/areaMax) и bbox,
        собирая объекты сверх потолка 500 с дедупликацией и сохранением чекпоинта."""
        cfg = settings.load()
        cfg["filters"]["rooms"] = [1]
        cfg["filters"]["price_min"] = 5_760_000
        cfg["filters"]["price_max"] = 6_000_000
        cfg["filters"]["area_min"] = 30
        cfg["filters"]["area_max"] = 70
        cfg["sites"]["yandex"]["bbox"] = [44.80, 45.25, 33.45, 34.40]
        settings.save(cfg)

        def make_o(oid, price, area=40.0):
            row = listings("yandex", 1, seed=910 + int(oid) % 40)[0]
            row["source_id"] = str(oid)
            row["price"] = price
            row["rooms"] = 1
            row["area"] = area
            o = yandex_offer(row)
            o["roomsTotal"] = 1
            return o

        shared = make_o("950000", 5_850_000, 45.0)
        area_small = [shared, make_o("950001", 5_820_000, 32.0), make_o("950002", 5_840_000, 38.0)]
        bbox_left = [shared, make_o("950003", 5_880_000, 55.0)]
        bbox_right = [make_o("950004", 5_900_000, 62.0)]
        dense = [make_o(f"9510{i:02d}", 5_800_000 + i * 5000, 40.0) for i in range(20)]

        reqs = []
        fail_state = {"done": False}
        logs = []

        class YAreaBbox(Yandex):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                orig_log = self.log
                self.log = lambda m: (logs.append(m), orig_log(m))[1]

                def fake_get(url, **gkw):
                    qs = parse_qs(urlsplit(url).query)
                    amin = int(float(qs["areaMin"][0])) if "areaMin" in qs else None
                    amax = int(float(qs["areaMax"][0])) if "areaMax" in qs else None
                    left_lon = float(qs["leftLongitude"][0]) if "leftLongitude" in qs else None
                    right_lon = float(qs["rightLongitude"][0]) if "rightLongitude" in qs else None
                    reqs.append((amin, amax, left_lon, right_lon))
                    # Делим цену до узкого окна -> area 30–50 (ok) и 50–70 (всё ещё >500 -> делит bbox!)
                    if (amin, amax) == (30, 50):
                        st = _make_state(area_small, len(area_small), 1)
                    elif (amin, amax) == (50, 70) and left_lon is not None and right_lon is not None and (right_lon - left_lon) < 0.6:
                        if left_lon < 33.8:
                            if not fail_state["done"]:
                                fail_state["done"] = True
                                raise Blocked("сбой на левой половине bbox")
                            st = _make_state(bbox_left, len(bbox_left), 1)
                        else:
                            st = _make_state(bbox_right, len(bbox_right), 1)
                    else:
                        st = _make_state(dense, 1500, 25)
                    return SimpleNamespace(text=f"<script>window.INITIAL_STATE={json.dumps(st)};</script>", status_code=200, url=url)

                self.http.get = fake_get

            def wait(self):
                pass

            def close(self):
                pass

        self.mgr._retry_pause = lambda retry_num, stop: None
        runner.SCRAPERS["yandex"] = YAreaBbox
        self.mgr.start(["yandex"])
        _wait_idle(self.mgr)

        self.assertTrue(fail_state["done"])
        self.assertTrue(any("делю по площади" in m for m in logs), f"нет лога деления по площади: {logs}")
        self.assertTrue(any("делю bbox пополам" in m for m in logs), f"нет лога деления bbox: {logs}")
        c = con()
        got_ids = {r[0] for r in c.execute("SELECT source_id FROM listings WHERE source='yandex'")}
        c.close()
        self.assertTrue({"950000", "950001", "950002", "950003", "950004"}.issubset(got_ids))

    def test_multi_category_checkpoint_skips_completed_flat_on_retry(self):
        """Мультикатегорийный чекпоинт Яндекса: при сбое на house повтор НЕ перекачивает flat."""
        cfg = settings.load()
        cfg["filters"]["property_types"] = ["flat", "house"]
        settings.save(cfg)

        flat_o = yandex_offer(listings("yandex", 1, seed=920)[0])
        flat_o["offerId"] = "960001"
        house_o = yandex_offer(listings("yandex", 1, seed=921)[0])
        house_o["offerId"] = "960002"
        house_o["offerCategory"] = "HOUSE"
        house_o["house"] = {"houseType": "HOUSE"}

        calls = []
        ctl = {"failed": False}

        class YMulti(Yandex):
            def wait(self):
                pass

            def close(self):
                pass

            def _load(self, index, price_min=None, price_max=None, category="flat", rooms=None,
                      area_min=None, area_max=None, bbox=None):
                calls.append((category, index))
                if category == "house" and not ctl["failed"]:
                    ctl["failed"] = True
                    raise Blocked("временный сбой на house")
                if category == "flat":
                    return [flat_o], {"totalItems": 1, "totalPages": 1}
                return [house_o], {"totalItems": 1, "totalPages": 1}

        self.mgr._retry_pause = lambda retry_num, stop: None
        runner.SCRAPERS["yandex"] = YMulti
        self.mgr.start(["yandex"])
        _wait_idle(self.mgr)

        self.assertEqual(calls.count(("flat", 0)), 1, f"flat перекачивалась повторно: {calls}")
        self.assertEqual(calls.count(("house", 0)), 2, f"house должна повториться ровно 1 раз: {calls}")
        c = con()
        got = {r[0]: r[1] for r in c.execute("SELECT source_id, property_type FROM listings WHERE source='yandex'")}
        c.close()
        self.assertEqual(got, {"960001": "flat", "960002": "house"})

    def test_single_outlier_price_does_not_trigger_relaxed_skip(self):
        """Одиночное объявление с ценой вне поддиапазона не должно ложно отбрасывать весь поддиапазон."""
        cfg = settings.load()
        cfg["filters"]["price_min"] = 8_000_000
        cfg["filters"]["price_max"] = 14_000_000
        settings.save(cfg)

        logs = []
        sub_rows = listings("yandex", 20, seed=711)
        for i, sr in enumerate(sub_rows):
            sr["source_id"] = str(71_000_000 + i)
            sr["price"] = 9_000_000 + i * 50_000
        sub_rows[0]["price"] = 12_000_000  # одиночный выброс
        sub_offers_p1 = [yandex_offer(sr) for sr in sub_rows]

        page2_rows = listings("yandex", 5, seed=712)
        for i, sr in enumerate(page2_rows):
            sr["source_id"] = str(72_000_000 + i)
            sr["price"] = 9_100_000 + i * 20_000
        sub_offers_p2 = [yandex_offer(sr) for sr in page2_rows]

        class YOutlier(Yandex):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                orig_log = self.log
                self.log = lambda m: (logs.append(m), orig_log(m))[1]

            def wait(self):
                pass

            def close(self):
                pass

            def _load(self, index, price_min=None, price_max=None):
                lo = self.cfg["filters"]["price_min"] if price_min is None else price_min
                hi = self.cfg["filters"]["price_max"] if price_max is None else price_max
                if (lo, hi) == (8_000_000, 14_000_000):
                    return sub_offers_p1, {"totalItems": 600, "totalPages": 25}
                if (lo, hi) == (8_000_000, 11_000_000):
                    if index == 0:
                        return sub_offers_p1, {"totalItems": 520, "totalPages": 25}
                    if index == 1:
                        return sub_offers_p2, {"totalItems": 25, "totalPages": 2}
                    return [], {"totalItems": 0, "totalPages": 0}
                return [], {"totalItems": 0, "totalPages": 0}

        # На первом делении [8M, 11M] получает totalItems=520 (не плато: 520 < 600*0.98) с 1 выбросом -> делит дальше, а не пропускает
        run("yandex", YOutlier)
        self.assertFalse(any("цены вне диапазона" in m for m in logs), f"одиночный выброс вызвал ложный пропуск: {logs}")
        c = con()
        cnt = c.execute("SELECT COUNT(*) FROM listings WHERE source='yandex'").fetchone()[0]
        c.close()
        self.assertEqual(cnt, 20)

    def test_rooms_total_split_in_dense_fuzzy_band_and_checkpoint_resume(self):
        """В густом размытом окне > 500 при нескольких выбранных комнатностях (1, 2, 3)
        выдача разбивается по roomsTotal, поддерживает чекпоинт/продолжение и дедуплицирует пересечения."""
        cfg = settings.load()
        cfg["filters"]["rooms"] = [1, 2, 3]
        cfg["filters"]["price_min"] = 4_600_000
        cfg["filters"]["price_max"] = 4_900_000
        settings.save(cfg)

        def make_offer(oid, price, rooms):
            row = listings("yandex", 1, seed=800 + int(oid) % 50)[0]
            row["source_id"] = str(oid)
            row["price"] = price
            row["rooms"] = rooms
            o = yandex_offer(row)
            o["roomsTotal"] = rooms
            return o

        shared_offer = make_offer("880000", 4_750_000, 2)
        room_data = {
            "1": [make_offer(f"8810{i:02d}", 4_700_000 + i * 5000, 1) for i in range(4)],
            "2": [shared_offer] + [make_offer(f"8820{i:02d}", 4_720_000 + i * 5000, 2) for i in range(3)],
            "3": [shared_offer] + [make_offer(f"8830{i:02d}", 4_780_000 + i * 5000, 3) for i in range(2)],
        }
        fuzzy_prices = [4_400_000, 4_450_000, 4_750_000, 5_050_000, 5_100_000]
        combined_offers = [make_offer(f"8890{i:02d}", fuzzy_prices[i % len(fuzzy_prices)], 2) for i in range(20)]

        req_rooms = []
        fail_state = {"failed_r2": False}
        logs = []

        class YRooms(Yandex):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                orig_log = self.log
                self.log = lambda m: (logs.append(m), orig_log(m))[1]

                def fake_get(url, **gkw):
                    qs = parse_qs(urlsplit(url).query)
                    rt = tuple(qs.get("roomsTotal", []))
                    req_rooms.append(rt)
                    if len(rt) == 1:
                        r = rt[0]
                        if r == "2" and not fail_state["failed_r2"]:
                            fail_state["failed_r2"] = True
                            raise Blocked("временный сбой на 2-к")
                        items = room_data[r]
                        st = _make_state(items, len(items), 1)
                    else:
                        st = _make_state(combined_offers, 999, 25)
                    return SimpleNamespace(text=f"<script>window.INITIAL_STATE={json.dumps(st)};</script>", status_code=200, url=url)

                self.http.get = fake_get

            def wait(self):
                pass

            def close(self):
                pass

        self.mgr._retry_pause = lambda retry_num, stop: None
        runner.SCRAPERS["yandex"] = YRooms
        self.mgr.start(["yandex"])
        _wait_idle(self.mgr)

        self.assertTrue(fail_state["failed_r2"])
        self.assertIn(("1",), req_rooms)
        self.assertIn(("2",), req_rooms)
        self.assertIn(("3",), req_rooms)
        self.assertGreaterEqual(req_rooms.count(("2",)), 2, "после сбоя 2-к должна повториться из чекпоинта")
        self.assertTrue(any("разбиваю по комнатности" in m for m in logs), f"нет лога о делении по комнатности: {logs}")

        c = con()
        got_ids = {r[0] for r in c.execute("SELECT source_id FROM listings WHERE source='yandex'")}
        c.close()
        expected_room_ids = {str(o["offerId"]) for items in room_data.values() for o in items}
        self.assertTrue(expected_room_ids.issubset(got_ids))
        self.assertEqual(len([x for x in got_ids if x == "880000"]), 1, "пересечение должно дедуплицироваться")

    def test_price_split_thresholds_raised_for_v197(self):
        """Пороги бисекции цены подняты до 300 000 ₽ и 8% от верхней границы окна."""
        self.assertEqual(Yandex.MIN_PRICE_SPAN, 300_000)
        self.assertEqual(Yandex.MIN_PRICE_REL, 0.08)

        cfg = settings.load()
        cfg["filters"]["rooms"] = [1]
        cfg["filters"]["price_min"] = 5_000_000
        cfg["filters"]["price_max"] = 5_600_000  # ширина 600 000 -> два окна по ~300 000 (< 8% от 5.3M = 424 000)
        cfg["filters"]["area_min"] = None
        cfg["filters"]["area_max"] = None
        cfg["sites"]["yandex"]["bbox"] = None
        settings.save(cfg)

        calls = []

        class YThresh(Yandex):
            def wait(self):
                pass

            def close(self):
                pass

            def _load(self, index, price_min=None, price_max=None):
                lo = self.cfg["filters"]["price_min"] if price_min is None else price_min
                hi = self.cfg["filters"]["price_max"] if price_max is None else price_max
                calls.append((lo, hi, index))
                offers = []
                for i in range(20):
                    row = listings("yandex", 1, seed=400 + i)[0]
                    row["source_id"] = f"t{lo}_{index}_{i}"
                    row["price"] = (lo + hi) // 2
                    offers.append(yandex_offer(row))
                return offers, {"totalItems": 800, "totalPages": 25}

        run("yandex", YThresh)
        self.assertTrue(all((hi - lo) >= 299_999 for lo, hi, _ in calls), f"бисекция ушла ниже нового порога: {calls}")
        self.assertEqual(calls[0], (5_000_000, 5_600_000, 0))
        self.assertIn((5_000_000, 5_300_000, 0), calls)
        self.assertIn((5_300_001, 5_600_000, 0), calls)
        # Повторного дробления [5_000_000, 5_300_000] на [5_000_000, 5_150_000] быть не должно
        self.assertFalse(any((hi - lo) < 250_000 for lo, hi, _ in calls), calls)

    def test_rooms_total_splits_first_before_price_bisection_and_keeps_non_fuzzy_children(self):
        """Для flat при нескольких выбранных комнатностях (1, 2, 3) и r_total > 500
        сначала идёт точный фильтр roomsTotal, а уже внутри него при необходимости — бисекция цены."""
        cfg = settings.load()
        cfg["filters"]["rooms"] = [1, 2, 3]
        cfg["filters"]["price_min"] = 4_000_000
        cfg["filters"]["price_max"] = 10_000_000
        settings.save(cfg)

        def make_o(oid, price, rooms):
            row = listings("yandex", 1, seed=300 + int(oid) % 50)[0]
            row["source_id"] = str(oid)
            row["price"] = price
            row["rooms"] = rooms
            o = yandex_offer(row)
            o["roomsTotal"] = rooms
            return o

        req_log = []

        class YRoomsFirst(Yandex):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)

                def fake_get(url, **gkw):
                    qs = parse_qs(urlsplit(url).query)
                    lo = int(qs["priceMin"][0])
                    hi = int(qs["priceMax"][0])
                    rt = tuple(qs.get("roomsTotal", []))
                    p = int(qs.get("page", ["1"])[0]) - 1
                    req_log.append((lo, hi, rt, p))
                    if len(rt) > 1:
                        items = [make_o(f"10{i:02d}", 5_000_000 + i * 100_000, (i % 3) + 1) for i in range(20)]
                        st = _make_state(items, 1200, 25)
                    elif rt == ("1",):
                        if (lo, hi) == (4_000_000, 10_000_000):
                            items = [make_o(f"11{i:02d}", 4_500_000 + i * 100_000, 1) for i in range(20)]
                            st = _make_state(items, 620, 25)
                        elif hi == 7_000_000:
                            items = [make_o(f"12{i:02d}", 5_000_000 + i * 50_000, 1) for i in range(3)]
                            st = _make_state(items, 3, 1)
                        else:
                            items = [make_o(f"13{i:02d}", 8_000_000 + i * 50_000, 1) for i in range(2)]
                            st = _make_state(items, 2, 1)
                    elif rt == ("2",):
                        items = [make_o(f"21{i:02d}", 6_000_000 + i * 50_000, 2) for i in range(2)]
                        st = _make_state(items, 2, 1)
                    else:
                        items = [make_o(f"31{i:02d}", 7_000_000 + i * 50_000, 3) for i in range(2)]
                        st = _make_state(items, 2, 1)
                    return SimpleNamespace(text=f"<script>window.INITIAL_STATE={json.dumps(st)};</script>", status_code=200, url=url)

                self.http.get = fake_get

            def wait(self):
                pass

            def close(self):
                pass

        run("yandex", YRoomsFirst)
        # Первое деление — строго по roomsTotal на полном ценовом диапазоне, БЕЗ предварительной бисекции цены
        self.assertEqual(req_log[0], (4_000_000, 10_000_000, ("1", "2", "3"), 0))
        self.assertEqual(req_log[1], (4_000_000, 10_000_000, ("1",), 0))
        # Внутри 1-к (не размытого) бисекция цены по-прежнему работает!
        self.assertIn((4_000_000, 7_000_000, ("1",), 0), req_log)
        self.assertIn((7_000_001, 10_000_000, ("1",), 0), req_log)
        self.assertIn((4_000_000, 10_000_000, ("2",), 0), req_log)
        self.assertIn((4_000_000, 10_000_000, ("3",), 0), req_log)

    def test_fuzzy_window_skips_price_bisection_and_goes_orthogonal(self):
        """Если окно уже помечено fuzzy=True, оно НЕ бисектится по цене, а сразу идёт в area/bbox."""
        cfg = settings.load()
        cfg["filters"]["rooms"] = [1]
        cfg["filters"]["price_min"] = 4_000_000
        cfg["filters"]["price_max"] = 12_000_000  # широкий диапазон: по цене ещё можно было бы делить
        cfg["filters"]["area_min"] = 30
        cfg["filters"]["area_max"] = 70
        settings.save(cfg)

        calls = []

        class YAlreadyFuzzy(Yandex):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)

                def fake_get(url, **gkw):
                    qs = parse_qs(urlsplit(url).query)
                    lo = int(qs["priceMin"][0])
                    hi = int(qs["priceMax"][0])
                    amin = int(float(qs["areaMin"][0]))
                    amax = int(float(qs["areaMax"][0]))
                    calls.append((lo, hi, amin, amax))
                    row = listings("yandex", 1, seed=555 + amin)[0]
                    row["source_id"] = f"f_{lo}_{hi}_{amin}_{amax}"
                    row["price"] = 6_000_000
                    row["area"] = (amin + amax) / 2
                    o = yandex_offer(row)
                    if (amin, amax) == (30, 70):
                        st = _make_state([o] * 20, 900, 25)
                    else:
                        st = _make_state([o], 1, 1)
                    return SimpleNamespace(text=f"<script>window.INITIAL_STATE={json.dumps(st)};</script>", status_code=200, url=url)

                self.http.get = fake_get

            def wait(self):
                pass

            def close(self):
                pass

        y = YAlreadyFuzzy(cfg, lambda m: None, None, lambda **k: None)
        y.set_checkpoint({
            "ranges": [[4_000_000, 12_000_000, 1, 1, None, None, None, 0]],
            "range_meta": {"4000000:12000000:r1": {"parent_total": 1000, "plateau_streak": 0, "fuzzy": True}},
            "split_active": True,
            "index": 0,
            "pages": 1,
            "total": 1000,
            "done_steps": 1,
            "planned_steps": 10,
            "ids": [],
        })
        list(y.listings())
        # Не должно быть ни одного ценового деления [4M..8M] / [8M..12M] — только area 30–50 и 50–70!
        self.assertEqual(calls, [
            (4_000_000, 12_000_000, 30, 70),
            (4_000_000, 12_000_000, 30, 50),
            (4_000_000, 12_000_000, 50, 70),
        ])

    def test_partial_continue_skips_completed_house_category_and_fresh_start_runs_all(self):
        """При продолжении partial-прогона полностью собранная категория house (100%, truncated=False)
        пропускается, докачивается только неполный flat. При новом start() собираются обе категории."""
        cfg = settings.load()
        cfg["filters"]["property_types"] = ["flat", "house"]
        settings.save(cfg)

        flat_rows = listings("yandex", 20, seed=940)
        for i, r in enumerate(flat_rows):
            r["source_id"] = f"9700{i:02d}"
        flat_offers = [yandex_offer(r) for r in flat_rows]

        house_rows = listings("yandex", 5, seed=941)
        for i, r in enumerate(house_rows):
            r["source_id"] = f"9800{i:02d}"
            r["property_type"] = "house"
        house_offers = []
        for r in house_rows:
            ho = yandex_offer(r)
            ho["offerCategory"] = "HOUSE"
            ho["house"] = {"houseType": "HOUSE"}
            house_offers.append(ho)

        ctl = {"flat_incomplete": True}
        calls = []

        class YPartialCat(Yandex):
            def wait(self):
                pass

            def close(self):
                pass

            def _load(self, index, price_min=None, price_max=None, category="flat", rooms=None,
                      area_min=None, area_max=None, bbox=None):
                calls.append((category, index))
                if category == "house":
                    return house_offers, {"totalItems": 5, "totalPages": 1}
                if ctl["flat_incomplete"]:
                    return flat_offers[:17], {"totalItems": 20, "totalPages": 1}  # 85% < 90% -> partial
                return flat_offers, {"totalItems": 20, "totalPages": 1}

        runner.SCRAPERS["yandex"] = YPartialCat
        self.mgr.start(["yandex"])
        _wait_idle(self.mgr)

        st1 = self.mgr.snapshot()["status"]["yandex"]
        self.assertEqual(st1["state"], "partial")
        self.assertTrue(st1["can_continue"])
        self.assertEqual(calls.count(("flat", 0)), 1)
        self.assertEqual(calls.count(("house", 0)), 1)

        # Продолжаем partial-прогон: flat докачивается, house пропускается!
        calls.clear()
        ctl["flat_incomplete"] = False
        server.run_continue({"run_id": st1["run_id"]})
        _wait_idle(self.mgr)

        st2 = self.mgr.snapshot()["status"]["yandex"]
        self.assertEqual(st2["state"], "done")
        self.assertEqual(calls.count(("flat", 0)), 1)
        self.assertEqual(calls.count(("house", 0)), 0, f"house 5/5 не должен перекачиваться: {calls}")

        # Новый обычный start(): обе категории собираются заново с нуля
        calls.clear()
        self.mgr.start(["yandex"])
        _wait_idle(self.mgr)
        self.assertEqual(calls.count(("flat", 0)), 1)
        self.assertEqual(calls.count(("house", 0)), 1)

    def test_yandex_min_coverage_is_090(self):
        """Яндекс: MIN_COVERAGE = 0.90 (94/100 -> done, 85/100 -> partial)."""
        self.assertEqual(Yandex.MIN_COVERAGE, 0.90)
        cfg = settings.load()
        cfg["filters"]["rooms"] = [1]
        cfg["filters"]["price_min"] = 4_000_000
        cfg["filters"]["price_max"] = 10_000_000
        settings.save(cfg)

        rows = listings("yandex", 100, seed=960)
        for i, r in enumerate(rows):
            r["source_id"] = f"9600{i:03d}"
        offers = [yandex_offer(r) for r in rows]

        ctl = {"n": 94}

        class YCov(Yandex):
            def wait(self):
                pass

            def close(self):
                pass

            def _load(self, index, price_min=None, price_max=None):
                return offers[:ctl["n"]], {"totalItems": 100, "totalPages": 1}

        run("yandex", YCov)
        self.assertEqual(last_run()["status"], "done")

        ctl["n"] = 85
        run("yandex", YCov)
        self.assertEqual(last_run()["status"], "partial")

    def test_honest_split_progress_estimates_windows_without_n_plus_one_creep(self):
        """При split_active=True знаменатель прогресса оценивается по окнам очереди
        (без постоянного N/N+1), остаётся монотонным и передаёт note со счётчиком окон."""
        cfg = settings.load()
        cfg["filters"]["rooms"] = [1]
        cfg["filters"]["price_min"] = 4_000_000
        cfg["filters"]["price_max"] = 12_000_000
        settings.save(cfg)

        progress_log = []

        class YProg(Yandex):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                orig = self.progress

                def track(**pkw):
                    if "page" in pkw and "pages" in pkw:
                        progress_log.append((pkw["page"], pkw["pages"], pkw.get("note", "")))
                    return orig(**pkw)

                self.progress = track

            def wait(self):
                pass

            def close(self):
                pass

            def _load(self, index, price_min=None, price_max=None):
                lo = self.cfg["filters"]["price_min"] if price_min is None else price_min
                hi = self.cfg["filters"]["price_max"] if price_max is None else price_max
                if (lo, hi) == (4_000_000, 12_000_000):
                    o = yandex_offer(listings("yandex", 1, seed=1)[0])
                    return [o] * 20, {"totalItems": 600, "totalPages": 25}
                # Каждый из 2 дочерних диапазонов: 5 страниц (100 объявлений)
                items = []
                for i in range(20):
                    row = listings("yandex", 1, seed=200 + i)[0]
                    row["source_id"] = f"p{lo}_{index}_{i}"
                    row["price"] = (lo + hi) // 2
                    items.append(yandex_offer(row))
                return items, {"totalItems": 100, "totalPages": 5}

        run("yandex", YProg)
        self.assertGreaterEqual(len(progress_log), 10)
        # Первый split сразу оценивает >= 10 шагов (а не len(queue)=2 -> 3)
        self.assertGreaterEqual(progress_log[0][1], 10, f"слишком малая оценка: {progress_log[0]}")
        self.assertTrue(any("окон:" in note for _, _, note in progress_log), progress_log)
        pages_seq = [p for p, _, _ in progress_log]
        ratios = [p / tot for p, tot, _ in progress_log]
        self.assertEqual(pages_seq, sorted(pages_seq))
        for i in range(1, len(ratios)):
            self.assertGreaterEqual(ratios[i] + 1e-9, ratios[i - 1], f"{progress_log[i-1]} -> {progress_log[i]}")
        self.assertEqual(progress_log[-1][0], progress_log[-1][1])

    def test_repeat_pass_idle_detector_stops_early_without_affecting_fresh_run(self):
        """На повторном проходе (pass_finished -> continue) 4 окна подряд без новых offerId
        досрочно завершают проход. На обычном первом проходе (без prior_ids) детектор НЕ срабатывает."""
        cfg = settings.load()
        cfg["filters"]["rooms"] = [1]
        cfg["filters"]["price_min"] = 4_000_000
        cfg["filters"]["price_max"] = 10_000_000
        settings.save(cfg)

        rows = listings("yandex", 50, seed=970)
        for i, r in enumerate(rows):
            r["source_id"] = f"7700{i:03d}"
            r["price"] = 4_500_000 + i * 100_000
        dup_pool = [yandex_offer(r) for r in rows]
        prior_ids = [r["source_id"] for r in rows]
        logs = []
        calls = []

        class YRepeat(Yandex):
            def wait(self):
                pass

            def close(self):
                pass

            def _load(self, index, price_min=None, price_max=None):
                lo = self.cfg["filters"]["price_min"] if price_min is None else price_min
                hi = self.cfg["filters"]["price_max"] if price_max is None else price_max
                calls.append((lo, hi, index))
                return dup_pool[:5], {"totalItems": 52, "totalPages": 1}

        # Повторный проход с очередью из 8 окон, каждое возвращает уже известные offerId
        y = YRepeat(cfg, logs.append, None, lambda **k: None)
        queue_8 = [[4_000_000 + i * 500_000, 4_499_999 + i * 500_000, 2] for i in range(8)]
        y.set_checkpoint({
            "ranges": queue_8,
            "split_active": True,
            "index": 0,
            "pages": 1,
            "total": 52,
            "done_steps": 0,
            "planned_steps": 8,
            "ids": [],
            "prior_ids": prior_ids,
        })
        list(y.listings())
        self.assertEqual(len(calls), Yandex.REPEAT_IDLE_WINDOWS, f"должно остановиться ровно после 4 пустых окон: {calls}")
        self.assertTrue(any("досрочно" in m for m in logs), logs)
        self.assertTrue(y.complete, f"50/52 (~96% >= 90%) должно считаться done: {y.incomplete_reason}")

        # Обычный первый проход (без prior_ids): те же 8 окон проходятся ПОЛНОСТЬЮ
        logs.clear()
        calls.clear()
        y_fresh = YRepeat(cfg, logs.append, None, lambda **k: None)
        y_fresh.set_checkpoint({
            "ranges": queue_8,
            "split_active": True,
            "index": 0,
            "pages": 1,
            "total": 52,
            "done_steps": 0,
            "planned_steps": 8,
            "ids": [],
        })
        list(y_fresh.listings())
        self.assertEqual(len(calls), 8, "обычный первый проход не должен обрываться детектором холостого хода")
        self.assertFalse(any("досрочно" in m for m in logs), logs)


class YandexBboxTests(Case):
    def test_optional_bbox_in_page_url_and_backward_compat(self):
        cfg = settings.load()
        cfg["sites"]["yandex"] = {"region_path": "krym", "city_rgid": ""}
        y_no = Yandex(cfg, lambda m: None, None, lambda **k: None)
        q_no = parse_qs(urlsplit(y_no._page_url(0)).query)
        for absent in ("leftLongitude", "rightLongitude", "bottomLatitude", "topLatitude"):
            self.assertNotIn(absent, q_no)

        cfg["sites"]["yandex"]["bbox"] = [44.896815, 45.050339, 33.525093, 33.757240]
        y_bb = Yandex(cfg, lambda m: None, None, lambda **k: None)
        for cat in ("flat", "house", "land"):
            q = parse_qs(urlsplit(y_bb._page_url(2, price_min=5_000_000, price_max=15_000_000, category=cat)).query)
            self.assertEqual(q["leftLongitude"], ["33.525093"])
            self.assertEqual(q["rightLongitude"], ["33.757240"])
            self.assertEqual(q["bottomLatitude"], ["44.896815"])
            self.assertEqual(q["topLatitude"], ["45.050339"])
            self.assertEqual(q["page"], ["3"])
            self.assertEqual(q["priceMin"], ["5000000"])
            self.assertEqual(q["priceMax"], ["15000000"])
            self.assertEqual(q["sort"], ["DATE_DESC"])


if __name__ == "__main__":
    unittest.main()

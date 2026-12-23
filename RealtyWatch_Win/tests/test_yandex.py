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
        дробление останавливается, а finish() честно помечает прогон partial (500 < 95% от 600)."""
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

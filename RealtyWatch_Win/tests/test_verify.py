"""Распознавание статуса объявления по его странице (синтетические страницы с теми же признаками, что у сайтов)."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
from types import SimpleNamespace
import unittest

from app import runlog, settings
from app.net import Blocked
from app.scrapers.avito import Avito
from app.scrapers.cian import Cian
from app.scrapers.yandex import Yandex
from tests.support import fast_timing, isolate

ROW = {"source_id": "8283902753", "url": "https://www.avito.ru/yalta/kvartiry/1-k._kvartira_38_m_15_et._8283902753"}


def avito_item(closed):
    return (f'<html><body><h1 data-marker="item-view/title-info">1-к. квартира</h1>'
            f'<span data-marker="item-view/item-price">8 500 000 ₽</span><span data-marker="item-view/item-id">№ 8283902753</span>'
            f'<script>window.__state__ = "{{\\"closedItem\\":{"true" if closed else "false"}}}"</script></body></html>')


class Resp:
    def __init__(self, text):
        self.text = text


def scraper(cls):
    s = cls(settings.load(), lambda m: None, None, lambda **k: None)
    return s


class AvitoVerify(unittest.TestCase):
    def setUp(self):
        isolate(self)
        self.a = scraper(Avito)

    def check(self, html, url, status):
        self.a._fetch_once = lambda h, b: (html, url, status)
        return self.a.verify(ROW)[0]

    def test_open(self):
        self.a._fetch_once = lambda h, b: (avito_item(False), ROW["url"], 200)
        state, _, price = self.a.verify(ROW)
        self.assertEqual((state, price), ("active", 8_500_000))

    def test_closed(self):
        self.assertEqual(self.check(avito_item(True), ROW["url"], 200), "removed")

    def test_404(self):
        self.assertEqual(self.check("<html></html>", ROW["url"], 404), "removed")

    def test_redirect_to_catalog(self):
        cat = '<html><span data-marker="page-title/count">2 754</span><div data-marker="item"></div></html>'
        self.assertEqual(self.check(cat, "https://www.avito.ru/yalta/kvartiry/prodam/1-komnatnye", 200), "removed")

    def test_unknown_pages_are_not_removed(self):
        self.assertIsNone(self.check("<html><body>Что-то пошло не так</body></html>", ROW["url"], 200))
        self.assertIsNone(self.check("<html><body>Вход</body></html>", "https://www.avito.ru/login", 200))
        self.assertIsNone(self.check(avito_item(False).replace("8283902753", "1111111111"), ROW["url"], 200))

    def test_captcha_aborts_checking(self):
        def raise_blocked(h, b):
            raise Blocked("капча")
        self.a._fetch_once = raise_blocked
        with self.assertRaises(Blocked):
            self.a.verify(ROW)

    def test_repeated_unknown_pages_save_one_snapshot_and_abort(self):
        snaps = []
        self.a.runlog = type("RL", (), {"snapshot": lambda _s, body, reason, ext="html": snaps.append((body, reason))})()
        stub = "<html><body><div>Заглушка без карточки</div></body></html>"
        for _ in range(3):
            self.assertIsNone(self.check(stub, ROW["url"], 200))
        self.assertEqual(len(snaps), 1, "диагностический снимок пишется один раз за прогон")
        # Успешная проверка сбрасывает счётчик неузнанных страниц
        self.assertEqual(self.check(avito_item(False), ROW["url"], 200), "active")
        for _ in range(3):
            self.assertIsNone(self.check(stub, ROW["url"], 200))
        with self.assertRaises(Blocked):
            self.check(stub, ROW["url"], 200)
        self.assertEqual(len(snaps), 1)

    def test_http_200_closed_stub_with_nbsp_and_negative_cases(self):
        """Реальная заглушка удалённого объявления Авито (HTTP 200, тот же URL, <title>Ошибка 404</title> и \\xa0 в <h1>)."""
        closed_200 = (
            '<!DOCTYPE html><html lang="ru"><head><title>Ошибка 404. Страница не найдена</title></head>'
            '<body><div data-marker="header/login-button">Вход</div>'
            '<h1>Объявление\xa0не\xa0посмотреть</h1><p>Объявление закрыто.</p>'
            '<div data-marker="portals-container"></div></body></html>'
        )
        self.assertTrue(self.a.is_ready(closed_200, ROW["url"]))

        # После 3 нераспознанных страниц подряд заглушка 200-404 не вызывает Blocked, а сбрасывает счётчик и возвращает removed
        unknown_stub = "<html><body><div>Пустая оболочка</div></body></html>"
        for _ in range(3):
            self.assertIsNone(self.check(unknown_stub, ROW["url"], 200))
        self.assertEqual(self.a._verify_unknown, 3)

        for _ in range(6):
            state, reason, price = self.a._fetch_once and (None, None, None)
            self.a._fetch_once = lambda h, b: (closed_200, ROW["url"], 200)
            state, reason, price = self.a.verify(ROW)
            self.assertEqual(state, "removed")
            self.assertIn("404", reason)
            self.assertIsNone(price)
            self.assertEqual(self.a._verify_unknown, 0)

        # Редирект без sid в URL на ту же заглушку 404 также распознаётся как removed
        self.assertEqual(self.check(closed_200, "https://www.avito.ru/yalta/kvartiry", 200), "removed")

        # Вариант с формулировкой «Объявление удалено» / «Нет такого объявления»
        deleted_200 = '<html><head><title>Страница не найдена</title></head><body><h1>Нет\xa0такого\xa0объявления</h1></body></html>'
        self.assertEqual(self.check(deleted_200, ROW["url"], 200), "removed")

        # Негативные кейсы: 404 без признака закрытого объявления, текст без 404 в <title>, страница блокировки -> None
        only_404 = "<html><head><title>Ошибка 404. Страница не найдена</title></head><body><h1>Страница не найдена</h1></body></html>"
        only_phrase = "<html><head><title>Авито — объявления</title></head><body><p>Объявление закрыто.</p></body></html>"
        blocked_404 = '<html><head><title>Доступ ограничен — Ошибка 404</title></head><body><div id="firewall-container">Объявление закрыто</div></body></html>'
        self.assertIsNone(self.check(only_404, ROW["url"], 200))
        self.assertIsNone(self.check(only_phrase, ROW["url"], 200))
        self.assertIsNone(self.check(blocked_404, ROW["url"], 200))


class CianVerify(unittest.TestCase):
    def setUp(self):
        isolate(self)
        self.c = scraper(Cian)
        self.row = {"source_id": "324868665", "url": "https://krym.cian.ru/sale/flat/324868665/"}

    def page(self, status, archived=False):
        return (f'{{"offer":{{"category":"flatSale","status":"{status}","cianId":324868665,"isArchived":{"true" if archived else "false"},'
                f'"bargainTerms":{{"price":9450000,"priceType":"all","currency":"rur","saleType":"free"}}}}}}')

    def verify(self, text=None, error=None):
        def get(url, **kw):
            if error:
                raise error
            return Resp(text)
        self.c.http.get = get
        return self.c.verify(self.row)

    def test_published(self):
        self.assertEqual(self.verify(self.page("published"))[::2], ("active", 9_450_000))

    def test_removed_statuses(self):
        for st in ("deactivated", "removed", "sold", "draft", "blocked", "refused"):
            self.assertEqual(self.verify(self.page(st))[0], "removed", st)
        self.assertEqual(self.verify(self.page("published", archived=True))[0], "removed")

    def test_moderation_and_unknown_are_not_removed(self):
        self.assertIsNone(self.verify(self.page("moderate"))[0])
        self.assertIsNone(self.verify(self.page("somethingNew"))[0])
        self.assertIsNone(self.verify("<html>заглушка</html>")[0])

    def test_404_and_network_errors(self):
        self.assertEqual(self.verify(error=IOError("HTTP 404 x"))[0], "removed")
        self.assertIsNone(self.verify(error=IOError("HTTP 503 x"))[0])
        self.assertIsNone(self.verify(error=IOError("timeout"))[0])
        # В режиме http блокировка пробрасывается напрямую без запуска браузера
        self.c.mode = "http"
        self.c.get_browser = lambda: self.fail("в режиме http браузер открываться не должен")
        with self.assertRaises(Blocked):
            self.verify(error=Blocked("капча"))

    def test_servicepipe_on_verify_falls_back_to_browser_without_poisoning_next_http_run(self):
        """В режиме auto блокировка ServicePipe на прямом GET объявления переключает verify() на браузер,
        проходит проверку карточки (включая raw_html / _cianConfig / 404) и не ломает HTTP API следующего прогона."""
        self.assertEqual(self.c.mode, "auto")
        self.assertFalse(self.c.use_browser)
        offer_html = self.page("deactivated")
        self.assertTrue(self.c.is_ready(offer_html, self.row["url"]))
        self.assertTrue(self.c.is_ready("<html><body><h1>Страница не найдена</h1></body></html>", self.row["url"]))

        # 1) HTTP кидает Blocked (ServicePipe <js-challenge-loader>) -> переход в браузер -> removed
        fake_b = SimpleNamespace(
            goto=lambda url: offer_html,
            raw_html=lambda: None,
            evaluate=lambda js: None,
            last_status=200,
        )
        self.c.get_browser = lambda: fake_b
        self.c.http.get = lambda url, **kw: (_ for _ in ()).throw(Blocked("HTTP 200 servicepipe"))
        st, reason, price = self.c.verify(self.row)
        self.assertEqual((st, price), ("removed", 9_450_000))
        self.assertIn("снято с публикации", reason)
        self.assertTrue(self.c.use_browser)
        self.assertFalse(self.c._http_state_file().exists(), "verify() не должен помечать поисковый JSON API заблокированным на 12 ч")

        # 2) В браузере DOM без inline JSON, но _cianConfig в памяти возвращает карточку published
        cfg_offer = json.dumps({
            "offer": {
                "category": "flatSale", "status": "published", "cianId": 324868665, "isArchived": False,
                "bargainTerms": {"price": 10_100_000, "priceType": "all", "currency": "rur"},
            }
        })
        fake_b2 = SimpleNamespace(
            goto=lambda url: "<html><body>hydrated dom</body></html>",
            raw_html=lambda: None,
            evaluate=lambda js: cfg_offer,
            last_status=200,
        )
        self.c.get_browser = lambda: fake_b2
        self.assertEqual(self.c.verify(self.row)[::2], ("active", 10_100_000))

        # 3) В браузере карточка отдала HTTP 404 -> removed
        fake_b404 = SimpleNamespace(goto=lambda url: "<html>404</html>", raw_html=lambda: None, evaluate=lambda js: None, last_status=404)
        self.c.get_browser = lambda: fake_b404
        self.assertEqual(self.c.verify(self.row)[0], "removed")

        # 4) Если блокировка случилась уже в самом браузере — Blocked пробрасывается штатно
        fake_b_blocked = SimpleNamespace(goto=lambda url: (_ for _ in ()).throw(Blocked("капча не пройдена")))
        self.c.get_browser = lambda: fake_b_blocked
        with self.assertRaises(Blocked):
            self.c.verify(self.row)

        # 5) Чекпоинт завершённого прогона (pass_finished=True, use_browser=True) не отключает быстрый HTTP API на новом проходе
        c_next = scraper(Cian)
        c_next.set_checkpoint({"pass_finished": True, "use_browser": True})
        self.assertFalse(c_next.use_browser)
        c_next._load = lambda page, repair=None: ([], 0)
        list(c_next.listings())
        self.assertFalse(c_next.use_browser)


class YandexVerify(unittest.TestCase):
    def setUp(self):
        isolate(self)
        self.y = scraper(Yandex)
        self.row = {"source_id": "1", "url": "https://realty.yandex.ru/offer/1/"}

    def verify(self, card):
        st = {"offerCard": {"card": card}} if card is not None else {}
        self.y.http.get = lambda url, **kw: Resp(f"<script>window.INITIAL_STATE = {json.dumps(st)};</script>")
        return self.y.verify(self.row)[0]

    def test_states(self):
        self.assertEqual(self.verify({"active": True, "price": {"value": 1}}), "active")
        self.assertEqual(self.verify({"active": False}), "removed")
        self.assertEqual(self.verify({"active": True, "obsolete": True}), "removed")
        self.assertIsNone(self.verify(None))


class Quiet404InVerifyTests(unittest.TestCase):
    """Штатные HTTP 404/410 в verify() не логируются как «ошибка сервера» и не создают снимки *_http_404.html,
    тогда как при обычном обходе выдачи HTTP 404 по-прежнему сохраняет диагностический снимок."""

    def setUp(self):
        isolate(self)
        fast_timing(self)

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                code = 410 if self.path.endswith("/gone") else 404
                body = b"<html><head><title>Not Found</title></head><body>404</body></html>"
                self.send_response(code)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        self.base = f"http://127.0.0.1:{self.srv.server_port}"

    def test_verify_404_and_410_are_quiet_while_normal_get_keeps_snapshot(self):
        cfg = settings.load()
        cfg["sites"]["avito"]["mode"] = "http"
        cfg["sites"]["cian"]["mode"] = "auto"
        cfg["sites"]["yandex"]["mode"] = "auto"

        rl = runlog.RunLog(901, "cian")
        self.addCleanup(rl.close)

        for cls, slug in ((Cian, "/flat/1"), (Avito, "/item/2"), (Yandex, "/offer/3/gone")):
            s = cls(cfg, lambda m: None, None, lambda **k: None)
            s.runlog = rl
            self.addCleanup(s.close)
            st, _, _ = s.verify({"source_id": "123", "url": self.base + slug})
            self.assertEqual(st, "removed", cls.name)

        rl.close()
        log_txt = runlog.run_log_path(901).read_text(encoding="utf-8")
        self.assertIn("GET 404", log_txt)
        self.assertIn("GET 410", log_txt)
        self.assertNotIn("ошибка сервера", log_txt)
        self.assertEqual(list(runlog.SNAP_DIR.glob("000901_*")), [], "verify() не должен плодить снимки http_404/410")

        # Обычный поисковый запрос без quiet_statuses по-прежнему пишет «ошибка сервера» и снимок http 404
        rl_search = runlog.RunLog(902, "cian")
        s_search = Cian(cfg, lambda m: None, None, lambda **k: None)
        s_search.runlog = rl_search
        self.addCleanup(s_search.close)
        with self.assertRaises(IOError):
            s_search.http.get(self.base + "/cat.php")
        rl_search.close()
        search_log = runlog.run_log_path(902).read_text(encoding="utf-8")
        self.assertIn("ошибка сервера", search_log)
        self.assertEqual(len(list(runlog.SNAP_DIR.glob("000902_*_http_404.html"))), 1)


if __name__ == "__main__":
    unittest.main()

"""Playwright UI-тесты v1.9.4:
1. Перенос max_pages из автоопределения через _applyResolvedToWiz / _readWizSites в /api/session/update-full.
2. Перенос выбора/предпросмотра/удаления прогонов прямо в экран «Прогоны» + переход с #btnPickRuns в Настройках.
3. Визуальное переключение кнопок #btnRun и #btnStop (Вариант 1: покой жёлтая/серая -> сбор серая/жёлтая -> покой жёлтая/серая).
"""
import socket
import threading
import time
import unittest
from unittest.mock import patch

import uvicorn

from app import db, lan_sync, runner, server, settings, tiles
from app.scrapers.yandex import Yandex
from tests.support import Case, LocalBrowser, con, has_browser, listings, yandex_offer


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _wait_idle(mgr: runner.RunManager, timeout: float = 10.0):
    deadline = time.time() + timeout
    while mgr.any_running() and time.time() < deadline:
        time.sleep(0.02)
    assert not mgr.any_running(), "фоновый поток сбора не завершился вовремя"


class V194BrowserUITests(Case):
    def _start_server(self):
        lan_sync.stop()
        port = _free_port()
        uv_srv = uvicorn.Server(uvicorn.Config(server.app, host="127.0.0.1", port=port, log_level="error"))
        patcher = patch.object(tiles, "_fetch_url", return_value=(404, b""))
        patcher.start()
        self.addCleanup(patcher.stop)

        t = threading.Thread(target=uv_srv.run, daemon=True)
        t.start()
        self.addCleanup(lambda: setattr(uv_srv, "should_exit", True) or t.join(timeout=5.0))
        deadline = time.time() + 8.0
        while not uv_srv.started and time.time() < deadline:
            time.sleep(0.05)
        self.assertTrue(uv_srv.started)
        return port

    @unittest.skipUnless(has_browser(), "Chromium не установлен (setup.bat)")
    def test_wizard_transfers_max_pages_to_read_wiz_sites(self):
        from app import regions

        cfg = settings.load()
        cfg["sites"]["cian"]["max_pages"] = 40
        cfg["sites"]["avito"]["max_pages"] = 40
        cfg["sites"]["yandex"]["max_pages"] = 40
        settings.save(cfg)

        fake_resolved = {
            "region": {
                **(cfg.get("region") or {}),
                "display_name": "Симферополь — Саки",
            },
            "sites": {
                "cian": {"region": 181462, "host": "krym.cian.ru", "bbox": [44.7, 45.3, 33.4, 34.4], "max_pages": 80},
                "avito": {"search_url": "https://www.avito.ru/respublika_krym/kvartiry/prodam", "strict_prefix": False, "max_pages": 60},
                "yandex": {"region_path": "krym", "city_rgid": "", "bbox": [44.7, 45.3, 33.4, 34.4], "max_pages": 80},
            },
            "resolution": {
                "subject": "Республика Крым",
                "warnings": [],
                "summary": "✓ Симферополь — Саки · лимит стр. 80/60/80",
            },
        }
        with patch.object(regions, "resolve_from_map", return_value=fake_resolved):
            port = self._start_server()
            b = LocalBrowser("v194-max-pages", lambda h, u: False, lambda m: None, None, window="hidden")
            self.addCleanup(b.close)
            b.start()
            page = b.page
            js_errors = []
            page.on("pageerror", lambda err: js_errors.append(str(err)))
            page.on(
                "console",
                lambda msg: js_errors.append(msg.text)
                if msg.type == "error" and "/tiles/" not in ((msg.location or {}).get("url") or "")
                else None,
            )

            page.goto(f"http://127.0.0.1:{port}/", wait_until="domcontentloaded")
            page.wait_for_selector("#sessionBtn", timeout=8000)
            page.click("#sessionBtn")
            page.wait_for_selector("#btnSessMgrMenu", timeout=8000)
            page.click("#btnSessMgrMenu")
            page.wait_for_selector('#smWiz [data-wtab="sites"]', timeout=8000)
            page.click('#smWiz [data-wtab="sites"]')
            page.wait_for_selector("#smAutoDetectSitesBtn", timeout=8000)
            page.click("#smAutoDetectSitesBtn")

            page.wait_for_function(
                """() => {
                    const c = document.querySelector('#smCianReg')?.dataset?.maxPages;
                    const a = document.querySelector('#smAvitoUrl')?.dataset?.maxPages;
                    const y = document.querySelector('#smYandexPath')?.dataset?.maxPages;
                    return c === '80' && a === '60' && y === '80';
                }""",
                timeout=8000,
            )
            status_txt = page.inner_text("#smSitesAutoStatus")
            self.assertIn("80/60/80", status_txt)

            page.click("#btnSaveSessFull")
            page.wait_for_function("""() => document.querySelector('#modal').classList.contains('hidden')""", timeout=8000)

        saved_cfg = settings.load()
        self.assertEqual(saved_cfg["sites"]["cian"]["max_pages"], 80)
        self.assertEqual(saved_cfg["sites"]["avito"]["max_pages"], 60)
        self.assertEqual(saved_cfg["sites"]["yandex"]["max_pages"], 80)
        self.assertEqual(js_errors, [], f"ошибки JS: {js_errors}")

    @unittest.skipUnless(has_browser(), "Chromium не установлен (setup.bat)")
    def test_runs_tab_inline_selection_preview_delete_and_settings_redirect(self):
        c = con()
        c.execute(
            "INSERT INTO runs(source, mode, started, finished, status, pages, found, new, changed, removed, message, launch_key) "
            "VALUES('cian', 'auto', '2026-12-20T10:00:00', '2026-12-20T10:05:00', 'done', 5, 100, 10, 0, 0, 'ok', 'lk-good')"
        )
        good_id = c.execute("SELECT last_insert_rowid()").fetchone()[0]
        c.execute(
            "INSERT INTO runs(source, mode, started, finished, status, pages, found, new, changed, removed, message, launch_key) "
            "VALUES('yandex', 'auto', '2026-12-21T11:00:00', '2026-12-21T11:01:00', 'error', 1, 0, 0, 0, 0, 'boom', 'lk-bad')"
        )
        bad_id = c.execute("SELECT last_insert_rowid()").fetchone()[0]
        c.commit()
        c.close()

        port = self._start_server()
        b = LocalBrowser("v194-runs-tab", lambda h, u: False, lambda m: None, None, window="hidden")
        self.addCleanup(b.close)
        b.start()
        page = b.page
        js_errors = []
        page.on("pageerror", lambda err: js_errors.append(str(err)))
        page.on("console", lambda msg: js_errors.append(msg.text) if msg.type == "error" else None)

        page.goto(f"http://127.0.0.1:{port}/", wait_until="domcontentloaded")
        page.wait_for_selector('.nav button[data-view="settings"]', timeout=8000)

        # Из Настроек кликаем #btnPickRuns -> должен переключить на вкладку «Прогоны»
        page.click('.nav button[data-view="settings"]')
        page.wait_for_selector("#btnPickRuns", timeout=8000)
        page.click("#btnPickRuns")
        page.wait_for_selector("#view-runs #rpBad", timeout=8000)

        self.assertTrue(page.evaluate("""() => !document.querySelector('#view-runs').classList.contains('hidden')"""))
        self.assertTrue(page.evaluate("""() => document.querySelector('#rpGo').disabled"""))

        # «Отметить неудачные» выбирает только ошибочный прогон
        page.click("#rpBad")
        sel_vals = page.evaluate("""() => [...document.querySelectorAll('#view-runs .rp-run:checked')].map(x => +x.value)""")
        self.assertEqual(sel_vals, [bad_id])
        self.assertFalse(page.evaluate("""() => document.querySelector('#rpGo').disabled"""))

        # Предпросмотр и подтверждение удаления
        page.click("#rpGo")
        page.wait_for_selector('#modalBody [data-c="yes"]', timeout=5000)
        modal_txt = page.inner_text("#modalBody")
        self.assertIn("Будет удалено", modal_txt)
        page.click('#modalBody [data-c="yes"]')

        page.wait_for_function(
            """(bid) => !document.querySelector(`#view-runs .rp-run[value="${bid}"]`)""",
            arg=bad_id,
            timeout=8000,
        )
        c = con()
        left_ids = [r[0] for r in c.execute("SELECT id FROM runs ORDER BY id").fetchall()]
        c.close()
        self.assertEqual(left_ids, [good_id])
        self.assertEqual(js_errors, [], f"ошибки JS: {js_errors}")

    @unittest.skipUnless(has_browser(), "Chromium не установлен (setup.bat)")
    def test_run_and_stop_buttons_visual_swap(self):
        orig_scrapers = dict(runner.SCRAPERS)
        orig_mgr = server.manager
        mgr = runner.RunManager()
        server.manager = mgr

        def restore():
            runner.SCRAPERS.clear()
            runner.SCRAPERS.update(orig_scrapers)
            server.manager = orig_mgr

        self.addCleanup(restore)

        gate = threading.Event()
        rows = listings("yandex", 10)

        class YSlow(Yandex):
            def wait(self):
                pass

            def close(self):
                pass

            def _load(self, index):
                gate.wait(timeout=8.0)
                return [yandex_offer(r) for r in rows], {"totalPages": 1, "totalItems": 10}

        runner.SCRAPERS["yandex"] = YSlow
        port = self._start_server()
        b = LocalBrowser("v194-run-stop", lambda h, u: False, lambda m: None, None, window="hidden")
        self.addCleanup(b.close)
        b.start()
        page = b.page
        js_errors = []
        page.on("pageerror", lambda err: js_errors.append(str(err)))
        page.on("console", lambda msg: js_errors.append(msg.text) if msg.type == "error" else None)

        page.goto(f"http://127.0.0.1:{port}/", wait_until="domcontentloaded")
        page.wait_for_selector("#btnRun", timeout=8000)

        # Покой: #btnRun жёлтая активная, #btnStop серая неактивная
        idle_st = page.evaluate("""() => {
            const r = document.querySelector('#btnRun'), s = document.querySelector('#btnStop');
            return {
                rDis: r.disabled, rBusy: r.classList.contains('is-busy'), rBg: getComputedStyle(r).backgroundImage,
                sDis: s.disabled, sAct: s.classList.contains('is-active'), sBg: getComputedStyle(s).backgroundImage,
            };
        }""")
        self.assertFalse(idle_st["rDis"])
        self.assertFalse(idle_st["rBusy"])
        self.assertIn("gradient", idle_st["rBg"])
        self.assertTrue(idle_st["sDis"])
        self.assertFalse(idle_st["sAct"])
        self.assertEqual(idle_st["sBg"], "none")

        # Запускаем медленный сбор -> #btnRun серая disabled, #btnStop жёлтая активная
        mgr.start(["yandex"])
        page.wait_for_function(
            """() => document.querySelector('#btnRun').disabled && document.querySelector('#btnStop').classList.contains('is-active')""",
            timeout=8000,
        )
        busy_st = page.evaluate("""() => {
            const r = document.querySelector('#btnRun'), s = document.querySelector('#btnStop');
            return {
                rDis: r.disabled, rBusy: r.classList.contains('is-busy'), rBg: getComputedStyle(r).backgroundImage,
                sDis: s.disabled, sAct: s.classList.contains('is-active'), sBg: getComputedStyle(s).backgroundImage,
            };
        }""")
        self.assertTrue(busy_st["rDis"])
        self.assertTrue(busy_st["rBusy"])
        self.assertEqual(busy_st["rBg"], "none")
        self.assertFalse(busy_st["sDis"])
        self.assertTrue(busy_st["sAct"])
        self.assertIn("gradient", busy_st["sBg"])

        # Отпускаем сбор -> кнопки возвращаются в состояние покоя
        gate.set()
        _wait_idle(mgr)
        page.wait_for_function(
            """() => !document.querySelector('#btnRun').disabled && document.querySelector('#btnStop').disabled""",
            timeout=8000,
        )
        self.assertEqual(js_errors, [], f"ошибки JS: {js_errors}")


if __name__ == "__main__":
    unittest.main()

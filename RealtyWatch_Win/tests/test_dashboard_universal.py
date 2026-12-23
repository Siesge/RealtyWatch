"""Тесты универсального Dashboard (v1.9.2): динамические группы в history.py,
отсутствие уклона в «только квартиры», единое форматирование objTitle/objShort и выделенная линия «Все»."""
import json
import socket
import threading
import time
import unittest

import uvicorn

from app import db, history, regions, server, sessions, settings
from tests import support


def _free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _seed_mixed_market(con, ts="2026-12-20T12:00:00"):
    rows = [
        # (source, sid, pt, rooms, area, plot_area, floor, floors, price, zone, addr, liked)
        ("cian", "f0", "flat", 0, 28.0, None, 2, 5, 4_500_000, "A", "Симферополь, ул. Пушкина, 1", 0),
        ("cian", "f1a", "flat", 1, 38.0, None, 3, 9, 6_000_000, "A", "Симферополь, ул. Гоголя, 2", 0),
        ("avito", "f1b", "flat", 1, 40.0, None, 4, 9, 6_200_000, "B", "Симферополь, ул. Ленина, 3", 0),
        ("cian", "f2", "flat", 2, 55.0, None, 5, 9, 8_500_000, "B", "Симферополь, ул. Кирова, 4", 0),
        ("cian", "f3", "flat", 3, 75.0, None, 6, 9, 11_000_000, "B", "Симферополь, ул. Толстого, 5", 0),
        ("cian", "f4", "flat", 4, 95.0, None, 2, 5, 13_500_000, "B", "Симферополь, ул. Севастопольская, 6", 0),
        ("yandex", "f5", "flat", 5, 130.0, None, 4, 9, 18_000_000, "B", "Симферополь, пр. Победы, 7", 1),
        ("avito", "h1", "house", 3, 180.0, 6.0, None, 2, 18_000_000, "B", "Симферополь, пер. Садовый, 1", 0),
        ("avito", "h2", "house", None, 200.0, 8.0, None, 2, 20_000_000, "B", "Симферополь, пер. Садовый, 2", 0),
        ("cian", "h3", "house", None, 220.0, 8.0, None, 2, 26_000_000, "B", "Симферополь, пер. Садовый, 3", 0),
        ("yandex", "h4", "house", None, 200.0, 7.5, None, 2, 14_000_000, "B", "Симферополь, пер. Садовый, 4", 1),
        ("cian", "t1", "townhouse", 3, 120.0, 2.0, None, 2, 14_500_000, "B", "Симферополь, ул. Луговая, 1", 0),
        ("avito", "d1", "dacha", None, 50.0, 4.0, None, 1, 4_200_000, "B", "Симферополь, СНТ Рассвет, 1", 0),
        ("cian", "l1", "land", None, None, 10.0, None, None, 3_000_000, "B", "Симферополь, ул. Полевая, 1", 0),
        ("avito", "l2", "land", None, None, 10.0, None, None, 3_200_000, "B", "Симферополь, ул. Полевая, 2", 0),
        ("yandex", "l3", "land", None, None, 10.0, None, None, 3_400_000, "B", "Симферополь, ул. Полевая, 3", 0),
        ("avito", "l4", "land", None, None, 10.0, None, None, 2_000_000, "B", "Симферополь, ул. Полевая, 4", 1),
    ]
    for src, sid, pt, rooms, area, plot, fl, fls, price, zone, addr, liked in rows:
        oid = f"{src}:{sid}"
        con.execute(
            "INSERT INTO listings(source, source_id, object_id, property_type, title, price, rooms, area, plot_area, "
            "floor, floors, address, zone, active, excluded, first_seen, last_seen, url) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,1,NULL,?,?,?)",
            (src, sid, oid, pt, f"Объект {sid}", price, rooms, area, plot, fl, fls, addr, zone, ts, ts,
             f"https://example.test/{src}/{sid}"),
        )
        con.execute(
            "INSERT INTO price_history(source, source_id, ts, price) VALUES(?,?,?,?)",
            (src, sid, ts, price),
        )
        if liked:
            con.execute("INSERT INTO likes(source, source_id, ts) VALUES(?,?,?)", (src, sid, ts))
    con.commit()


class TestHistoryDynamicGroups(support.Case):
    def test_compute_and_write_snapshots_parity_and_groups(self):
        con = db.connect()
        try:
            _seed_mixed_market(con, "2026-12-20T12:00:00")
            con.execute(
                "INSERT INTO runs(source, mode, started, finished, status) "
                "VALUES('cian', 'auto', '2026-12-20T11:55:00', '2026-12-20T12:00:00', 'done')"
            )
            con.commit()

            # Добавляем вторую точку для линии на графике
            pts = [("2026-12-20T12:00:00", 1)]
            history._write_snapshots(con, pts)
            raw_snap = con.execute("SELECT data FROM snapshots ORDER BY id DESC LIMIT 1").fetchone()["data"]
            got = json.loads(raw_snap)

            live = [
                dict(r) for r in con.execute(
                    "SELECT source, source_id, object_id, price, area, plot_area, "
                    "COALESCE(property_type, 'flat') AS property_type, rooms, zone "
                    "FROM listings WHERE active=1 AND excluded IS NULL"
                )
            ]
            ref = history.compute(
                live,
                history._event_counts(con, None, "2026-12-20T12:00:00"),
                history._event_counts(con, None, "2026-12-20T12:00:00", zone="A"),
            )
            self.assertEqual(got, ref)

            # Обратная совместимость со старыми ключами
            for legacy_key in ("city", "all", "zones", "rooms", "sources", "multi", "a"):
                self.assertIn(legacy_key, got)
            # Дом с rooms=3 НЕ должен попадать в rooms["3"] квартир
            self.assertEqual(got["rooms"]["3"]["count"], 1)

            # Динамические группы
            groups = got["groups"]
            for gk in ("flat:0", "flat:1", "flat:2", "flat:3", "flat:4", "flat:5+", "house", "townhouse", "dacha", "land"):
                self.assertIn(gk, groups, f"ожидалась группа {gk}")
            self.assertEqual(groups["flat:0"]["count"], 1)
            self.assertEqual(groups["flat:5+"]["count"], 1)
            self.assertEqual(groups["house"]["count"], 4)
            self.assertEqual(groups["land"]["count"], 4)
            self.assertIsNone(groups["land"]["median_ppm"])
            self.assertEqual(groups["land"]["median_plot_area"], 10)
            self.assertEqual(groups["land"]["median_pps"], 310_000)

            # Зона A содержит только flat:0 и flat:1
            self.assertEqual(sorted(got["a"]["groups"].keys()), ["flat:0", "flat:1"])
        finally:
            con.close()

    def test_ensure_snapshots_fresh_rebuilds_legacy_snapshot_without_groups(self):
        con = db.connect()
        try:
            _seed_mixed_market(con, "2026-12-20T12:00:00")
            legacy_payload = {
                "city": {"count": 1},
                "all": {"count": 1},
                "zones": {"A": {"count": 1}, "B": {"count": 0}, "C": {"count": 0}},
                "rooms": {"1": {"count": 1}, "2": {"count": 0}, "3": {"count": 0}},
                "sources": {"cian": 1, "avito": 0, "yandex": 0},
                "multi": 0,
                "a": {"all": {"count": 1}, "rooms": {"1": {"count": 1}, "2": {"count": 0}, "3": {"count": 0}},
                      "sources": {"cian": 1, "avito": 0, "yandex": 0}, "multi": 0},
            }
            con.execute(
                "INSERT INTO snapshots(ts, run_id, data) VALUES('2026-12-20T12:05:00', NULL, ?)",
                (json.dumps(legacy_payload),),
            )
            con.commit()

            history.ensure_snapshots_fresh(con)
            rebuilt = json.loads(
                con.execute("SELECT data FROM snapshots ORDER BY id DESC LIMIT 1").fetchone()["data"]
            )
            self.assertIn("groups", rebuilt)
            self.assertIn("land", rebuilt["groups"])
            self.assertIn("house", rebuilt["groups"])
            self.assertIn("flat:5+", rebuilt["groups"])
        finally:
            con.close()


@unittest.skipUnless(support.has_browser(), "Playwright Chromium не установлен")
class TestUniversalDashboardUI(support.Case):
    def test_dashboard_mixed_types_dynamic_slices_bold_all_and_no_yalta_hardcode(self):
        sessions.manager.ensure_initialized(apply_paths=True)
        cfg = settings.load()
        cfg["session_name"] = "Симферополь · микс"
        cfg["region"] = regions.build_region_from_preset(regions.get_preset("simferopol"))
        cfg["filters"] = settings.normalize_filters({
            "property_types": ["flat", "house", "townhouse", "dacha", "land"],
            "rooms": [], "price_min": None, "price_max": None,
            "area_min": None, "area_max": None,
            "plot_area_min": None, "plot_area_max": None,
        })
        settings.save(cfg)

        con = db.connect()
        try:
            _seed_mixed_market(con, "2026-12-20T10:00:00")
            history._write_snapshots(con, [("2026-12-20T10:00:00", None), ("2026-12-20T14:00:00", None)])
        finally:
            con.close()

        port = _free_port()
        config = uvicorn.Config(server.app, host="127.0.0.1", port=port, log_level="error")
        srv = uvicorn.Server(config)
        t = threading.Thread(target=srv.run, daemon=True)
        t.start()
        for _ in range(50):
            if srv.started:
                break
            time.sleep(0.05)
        self.assertTrue(srv.started)

        br = support.LocalBrowser("ui", lambda *a: False, lambda msg: None, threading.Event())
        errors = []
        try:
            br.start()
            br.page.on("pageerror", lambda err: errors.append(str(err)))
            br.page.goto(f"http://127.0.0.1:{port}/", wait_until="domcontentloaded")
            br.page.wait_for_selector("#view-dashboard .dash-grid", timeout=10000)

            sub_txt = br.page.inner_text("#viewSub")
            self.assertIn("Симферополь", sub_txt)
            self.assertNotIn("Ялт", sub_txt)

            dash_txt = br.page.inner_text("#view-dashboard")
            for bad in ("null-к", "undefined-к", "?-к", "null м²", "?/? эт."):
                self.assertNotIn(bad, dash_txt, f"в Dashboard не должно быть '{bad}'")
            self.assertIn("тип / комнаты", dash_txt.lower())
            self.assertIn("Медианная цена по типам и комнатам", dash_txt)
            for lbl in ("Студии", "1-комнатные", "5+ комнатные", "Дома", "Таунхаусы", "Дачи", "Участки"):
                self.assertIn(lbl, dash_txt, f"в срезе рынка ожидалась строка {lbl}")
            self.assertIn("₽/сот.", dash_txt)
            self.assertIn("10 сот.", dash_txt)

            # Колонки «Объект» вместо «Квартира» в «Самые выгодные сейчас» и «♥ Избранное»
            headers = br.page.eval_on_selector_all(
                "#view-dashboard table.grid thead th", "els => els.map(e => e.textContent.trim())"
            )
            self.assertNotIn("Квартира", headers)
            self.assertGreaterEqual(headers.count("Объект"), 2)

            # Проверка objTitle/objShort, отсутствия смешивания дом <-> участок и графика chRooms
            # (patchright evaluate работает в изолированном мире, поэтому читаем main-world через <script> в DOM)
            br.page.evaluate("""() => {
              const s = document.createElement('script');
              s.textContent = `(() => {
                const h4 = OBJS.find(o => o.items.some(i => i.source_id === 'h4'));
                const l4 = OBJS.find(o => o.items.some(i => i.source_id === 'l4'));
                const f5 = OBJS.find(o => o.items.some(i => i.source_id === 'f5'));
                const ch = charts.chRooms;
                const ds = ch ? ch.data.datasets.map(d => ({ label: d.label, bw: d.borderWidth, col: d.borderColor, order: d.order })) : [];
                const out = {
                  h4Title: objTitle(h4),
                  l4Title: objTitle(l4, { full: true }),
                  f5Title: objTitle(f5, { full: true }),
                  h4Market: marketMetric(h4),
                  l4Market: marketMetric(l4),
                  ds,
                };
                document.body.dataset.rwDashCheck = JSON.stringify(out);
              })()`;
              document.head.appendChild(s);
              s.remove();
            }""")
            check = json.loads(br.page.get_attribute("body", "data-rw-dash-check"))
            self.assertEqual(check["h4Title"], "Дом, 200 м², уч. 7,5 сот., 2 эт.")
            self.assertEqual(check["l4Title"], "Участок, 10 соток")
            self.assertEqual(check["f5Title"], "Квартира, 5 комнат, 130 м², этаж 4 из 9")
            # У домов price_m2: 100k, 100k, 118.2k, 70k -> медиана 100k (не смешана с участками!)
            self.assertAlmostEqual(check["h4Market"], 100_000, delta=100)
            # У участков price_sot: 300k, 320k, 340k, 200k -> медиана 310k
            self.assertAlmostEqual(check["l4Market"], 310_000, delta=100)

            ds = check["ds"]
            labels = [d["label"] for d in ds]
            for expected_lbl in ("Все", "Студии", "1-комн.", "5+ комн.", "Дома", "Участки"):
                self.assertIn(expected_lbl, labels, f"на графике chRooms нет серии {expected_lbl}")
            all_ds = next(d for d in ds if d["label"] == "Все")
            others = [d for d in ds if d["label"] != "Все"]
            self.assertEqual(all_ds["bw"], 4)
            self.assertTrue(all(d["bw"] == 2 for d in others))
            self.assertEqual(all_ds["order"], -1)
            self.assertEqual(len({d["col"] for d in ds}), len(ds), "цвета серий не должны дублироваться")

            self.assertEqual(errors, [], f"Ошибки JS на странице: {errors}")
        finally:
            br.close()
            srv.should_exit = True
            t.join(timeout=5)


if __name__ == "__main__":
    unittest.main()

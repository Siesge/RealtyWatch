"""Яндекс Недвижимость: window.INITIAL_STATE из выдачи (HTTP и браузер) + автодробление диапазона цены > 500 шт."""
import inspect
import json
import math
import re
from urllib.parse import urlencode

from .. import rules
from ..net import Blocked, IpBanned
from .base import Scraper, to_float, to_int

YALTA_CITY_RGID = "682310"
PAGE_CAP = 25          # жёсткий потолок пагинации Яндекс Недвижимости (25 стр. × 20 = 500 объявлений)
ITEM_CAP = 500
PER_PAGE = 20
_STATE_RE = re.compile(r"window\.INITIAL_STATE\s*=\s*")

RENOVATION = {
    "DESIGNER_RENOVATION": "design", "PRIME_RENOVATION": "design",
    "EURO": "euro",
    "COSMETIC_DONE": "cosmetic", "NON_GRANDMOTHER": "cosmetic",
    "GRANDMOTHER": "old",
    "TURNKEY": "finish", "CLEAN": "finish",
    "NEEDS_RENOVATION": "none", "COSMETIC_REQUIRED": "none", "NO_RENOVATION": "none",
    "ROUGH": "none", "PRE_CLEAN": "none", "BEFORE_CLEAN": "none", "WHITE_BOX": "none",
}
SELLER = {"OWNER": "owner", "AGENCY": "agent", "AGENT": "agent", "DEVELOPER": "developer"}


def parse_state(html):
    if not html:
        return None
    m = _STATE_RE.search(html)
    if not m:
        return None
    pos = m.end()
    n = len(html)
    while pos < n and html[pos].isspace():
        pos += 1
    try:
        data, _ = json.JSONDecoder().raw_decode(html, pos)
        return data if isinstance(data, dict) else None
    except ValueError:
        b = html.find("</script>", pos)
        if b < 0:
            return None
        try:
            data = json.loads(html[pos:b].strip().rstrip(";"))
            return data if isinstance(data, dict) else None
        except ValueError:
            return None


def _abs(u):
    return ("https:" + u) if u and u.startswith("//") else u


class Yandex(Scraper):
    name = "yandex"
    label = "Яндекс"
    # totalItems Яндекса нечёткий/завышенный (полные прогоны сходятся к ~94% от declared),
    # поэтому 0.90 исключает ложный partial при сохранении защиты от реальных обрывов (< 90%).
    MIN_COVERAGE = 0.90
    MAX_SPLIT_DEPTH = 12
    MAX_SUB_DEPTH = 4         # предел вложенного деления по площади / bbox внутри одной ценовой полосы
    MIN_PRICE_SPAN = 300_000  # Яндекс нечётко расширяет узкие priceMin/priceMax (±10%) — мельче 300 тыс. ₽ дробить бессмысленно
    MIN_PRICE_REL = 0.08      # минимум 8% от верхней границы окна
    MIN_AREA_SPAN = 10        # минимум 10 м² для деления по areaMin/areaMax
    MIN_BBOX_SPAN_M = 10_000  # минимум 10 км по длинной стороне для деления по bbox
    PLATEAU_RATIO = 0.98      # если totalItems после деления не падает ниже 98% родительского — это плато
    STALE_PAGES_FUZZY = 4     # только для размытых/плато-окон: подряд страниц без новых offerId после 1-й страницы
    REPEAT_IDLE_WINDOWS = 4   # на повторном проходе: столько окон подряд без новых offerId -> досрочный выход
    REPEAT_IDLE_PAGES = 10    # на повторном проходе: столько страниц подряд без новых offerId -> досрочный выход

    def is_blocked(self, html, url):
        return "showcaptcha" in (url or "") or "smartcaptcha" in (html or "")[:20000].lower()

    def is_ready(self, html, url):
        # В браузере к моменту завершения загрузки клиентские скрипты Яндекса удаляют <script> с INITIAL_STATE из DOM,
        # но оставляют __ROUTER_SNAPSHOT__ и карточки /offer/
        if not html or self.is_blocked(html, url):
            return False
        return (
            "window.INITIAL_STATE" in html
            or "__ROUTER_SNAPSHOT__" in html
            or "/offer/" in html
            or "OffersSerp" in html
        )

    def _normalized_bbox(self):
        raw = self.site.get("bbox")
        if not isinstance(raw, (list, tuple)) or len(raw) != 4:
            return None
        try:
            min_lat, max_lat, min_lon, max_lon = [float(x) for x in raw]
        except (TypeError, ValueError):
            return None
        if not (min_lat < max_lat and min_lon < max_lon):
            return None
        return (min_lat, max_lat, min_lon, max_lon)

    def _page_url(self, index, price_min=None, price_max=None, category="flat", rooms=None,
                  area_min=None, area_max=None, bbox=None):
        f = self.cfg["filters"]
        lo = f.get("price_min") if price_min is None else price_min
        hi = f.get("price_max") if price_max is None else price_max
        p = []
        if lo is not None:
            p.append(("priceMin", lo))
        if hi is not None:
            p.append(("priceMax", hi))
        if category != "land":
            eff_amin = f.get("area_min") if area_min is None else area_min
            eff_amax = f.get("area_max") if area_max is None else area_max
            if eff_amin is not None:
                p.append(("areaMin", eff_amin))
            if eff_amax is not None:
                p.append(("areaMax", eff_amax))
        if category in ("house", "land"):
            if f.get("plot_area_min") is not None:
                p.append(("lotAreaMin", f["plot_area_min"]))
            if f.get("plot_area_max") is not None:
                p.append(("lotAreaMax", f["plot_area_max"]))
        if category == "flat":
            r_list = rooms if rooms is not None else f.get("rooms")
            if r_list:
                p += [("roomsTotal", r) for r in r_list]
            fl_min, fl_max = f.get("floor_min"), f.get("floor_max")
            if fl_min is not None and fl_min > 0:
                p.append(("floorMin", fl_min))
            if fl_max is not None and fl_max > 0:
                p.append(("floorMax", fl_max))
            if f.get("exclude_apartments"):
                p.append(("apartments", "NO"))
        bb = bbox if bbox is not None else self._normalized_bbox()
        if bb is not None:
            p += [
                ("leftLongitude", f"{bb[2]:.6f}"),
                ("rightLongitude", f"{bb[3]:.6f}"),
                ("bottomLatitude", f"{bb[0]:.6f}"),
                ("topLatitude", f"{bb[1]:.6f}"),
            ]
        # Сортировка по дате обязательна: в выдаче «по релевантности» платные объявления повторяются
        # на каждой странице (одно и то же до 14 раз) и вытесняют ~15% обычных — они терялись и считались снятыми
        p.append(("sort", "DATE_DESC"))
        if index > 0:
            p.append(("page", index + 1))  # в URL нумерация с 1, page=2 — вторая страница
        cat_path = {"flat": "kvartira", "house": "dom", "land": "uchastok"}.get(category, "kvartira")
        return f"https://realty.yandex.ru/{self.site['region_path']}/kupit/{cat_path}/?" + urlencode(p)

    def _selected_categories(self):
        pts = list((self.cfg.get("filters") or {}).get("property_types") or ["flat"])
        cats = []
        if "flat" in pts:
            cats.append("flat")
        if any(x in pts for x in ("house", "townhouse", "dacha")):
            cats.append("house")
        if "land" in pts:
            cats.append("land")
        return cats or ["flat"]

    def _fetch_state(self, url):
        def via_http():
            return parse_state(self.http.get(url).text)

        def via_browser(b):
            html = b.goto(url)
            st = parse_state(b.raw_html()) if hasattr(b, "raw_html") else None
            if not st and hasattr(b, "evaluate"):
                try:
                    ev = b.evaluate("() => window.INITIAL_STATE || null")
                    if isinstance(ev, dict):
                        st = ev
                except Exception:
                    st = None
            if not st:
                st = parse_state(html)
            return st

        return self.fetch(via_http, via_browser)

    def _load(self, index, price_min=None, price_max=None, category="flat", rooms=None,
              area_min=None, area_max=None, bbox=None):
        url = self._page_url(
            index, price_min=price_min, price_max=price_max, category=category,
            rooms=rooms, area_min=area_min, area_max=area_max, bbox=bbox,
        )
        st = self._fetch_state(url)
        if not st:
            self.snapshot_last("нет INITIAL_STATE")
            raise IOError("Яндекс: нет INITIAL_STATE на странице")
        so = (st.get("search") or {}).get("offers") or {}
        pager = so.get("pager") or {}
        if not pager.get("totalPages") and so.get("entities"):
            self.snapshot_last("нет числа страниц")
            raise IOError("Яндекс: на странице нет данных о числе страниц выдачи")
        return so.get("entities") or [], pager

    @staticmethod
    def _bbox_span_m(bb):
        min_lat, max_lat, min_lon, max_lon = [float(x) for x in bb]
        mid_lat = (min_lat + max_lat) / 2.0
        lat_m = (max_lat - min_lat) * 110540.0
        lon_m = (max_lon - min_lon) * 111320.0 * max(0.1, abs(math.cos(math.radians(mid_lat))))
        return lat_m, lon_m

    def _split_bbox_halves(self, bb):
        if bb is None:
            return None
        lat_m, lon_m = self._bbox_span_m(bb)
        if max(lat_m, lon_m) < self.MIN_BBOX_SPAN_M:
            return None
        min_lat, max_lat, min_lon, max_lon = [float(x) for x in bb]
        if lat_m >= lon_m:
            mid = round((min_lat + max_lat) / 2.0, 6)
            return [[min_lat, mid, min_lon, max_lon], [mid, max_lat, min_lon, max_lon]]
        mid = round((min_lon + max_lon) / 2.0, 6)
        return [[min_lat, max_lat, min_lon, mid], [min_lat, max_lat, mid, max_lon]]

    def _split_area_buckets(self, cur_amin, cur_amax, cfg_amin, cfg_amax):
        eff_lo = cur_amin if cur_amin is not None else cfg_amin
        eff_hi = cur_amax if cur_amax is not None else cfg_amax
        if cur_amin is not None or cur_amax is not None:
            if eff_lo is None or eff_hi is None:
                return None
            if (eff_hi - eff_lo) < self.MIN_AREA_SPAN:
                return None
            mid = int((float(eff_lo) + float(eff_hi)) // 2)
            if mid <= eff_lo or mid >= eff_hi:
                return None
            return [(eff_lo, mid), (mid, eff_hi)]
        if eff_lo is not None and eff_hi is not None:
            if (eff_hi - eff_lo) < self.MIN_AREA_SPAN:
                return None
            mid = int((float(eff_lo) + float(eff_hi)) // 2)
            if mid <= eff_lo or mid >= eff_hi:
                return None
            return [(eff_lo, mid), (mid, eff_hi)]
        # Начальные бакеты площади, когда одна или обе границы не заданы
        lo0 = float(eff_lo) if eff_lo is not None else 0.0
        hi0 = float(eff_hi) if eff_hi is not None else 200.0
        if hi0 - lo0 < self.MIN_AREA_SPAN:
            return None
        cuts = [c for c in (35, 50, 75, 110) if lo0 + 4 < c < hi0 - 4]
        if not cuts:
            mid = int((lo0 + hi0) // 2)
            if mid <= lo0 or mid >= hi0:
                return None
            return [(int(lo0) if lo0 == int(lo0) else lo0, mid), (mid, int(hi0) if hi0 == int(hi0) else hi0)]
        edges = [int(lo0) if lo0 == int(lo0) else lo0, *cuts, int(hi0) if hi0 == int(hi0) else hi0]
        # Берём 2–3 компактных бакета: < 35, 35–50, 50+ (или отфильтрованные по lo0/hi0)
        if len(edges) > 4:
            edges = [edges[0], edges[1], edges[2], edges[-1]]
        return [(edges[i], edges[i + 1]) for i in range(len(edges) - 1) if edges[i + 1] > edges[i]]

    def _cat_complete(self, st):
        if not isinstance(st, dict) or st.get("truncated"):
            return False
        decl = st.get("declared")
        if decl is None:
            return True
        found = int(st.get("found") or 0)
        return not (self.MIN_COVERAGE and decl and found < self.MIN_COVERAGE * decl)

    def listings(self):
        cats = self._selected_categories()
        if len(cats) == 1 and cats[0] == "flat":
            yield from self._listings_category("flat", use_checkpoint=True)
            return
        if self.checkpoint.get("pass_finished"):
            prev_stats = dict(self.checkpoint.get("cat_stats") or {})
            prev_all_ids = list(self.checkpoint.get("all_ids") or ())
            prev_cat_ids = {k: list(v or ()) for k, v in (self.checkpoint.get("cat_ids") or {}).items()}
            prev_prior_cat_ids = {k: list(v or ()) for k, v in (self.checkpoint.get("prior_cat_ids") or {}).items()}
            keep_cats = [c for c in cats if c in prev_stats and self._cat_complete(prev_stats[c])]
            next_prior_cat_ids = {}
            next_prior_has_exact = {}
            for c in cats:
                if c in keep_cats:
                    continue
                merged_c = sorted(set(prev_cat_ids.get(c) or ()) | set(prev_prior_cat_ids.get(c) or ()))
                if merged_c:
                    next_prior_cat_ids[c] = merged_c
                    next_prior_has_exact[c] = True
                elif prev_all_ids:
                    next_prior_cat_ids[c] = list(prev_all_ids)
                    next_prior_has_exact[c] = False
            self.checkpoint.clear()
            if keep_cats and len(keep_cats) < len(cats):
                self.checkpoint["done_categories"] = keep_cats
                self.checkpoint["cat_stats"] = {c: dict(prev_stats[c]) for c in keep_cats}
                self.checkpoint["cat_ids"] = {c: list(prev_cat_ids[c]) for c in keep_cats if c in prev_cat_ids}
                self.checkpoint["all_ids"] = prev_all_ids
                self.checkpoint["active_category"] = None
                self.checkpoint["cat_ck"] = {}
            if next_prior_cat_ids:
                self.checkpoint["prior_cat_ids"] = next_prior_cat_ids
                self.checkpoint["prior_cat_exact"] = next_prior_has_exact
        done_cats = list(self.checkpoint.get("done_categories") or [])
        active_cat = self.checkpoint.get("active_category")
        cat_ck = dict(self.checkpoint.get("cat_ck") or {})
        cat_stats = dict(self.checkpoint.get("cat_stats") or {})
        cat_ids = {k: list(v or ()) for k, v in (self.checkpoint.get("cat_ids") or {}).items()}
        prior_cat_ids = {k: list(v or ()) for k, v in (self.checkpoint.get("prior_cat_ids") or {}).items()}
        prior_cat_exact = dict(self.checkpoint.get("prior_cat_exact") or {})
        all_ids = set(self.checkpoint.get("all_ids") or ())
        limit = self.site.get("max_pages", 80)

        def _persist_multi(next_active, next_cat_ck):
            self.save_checkpoint(
                done_categories=list(done_cats),
                active_category=next_active,
                cat_ck=dict(next_cat_ck),
                cat_stats=dict(cat_stats),
                cat_ids={k: list(v) for k, v in cat_ids.items()},
                prior_cat_ids={k: list(v) for k, v in prior_cat_ids.items()},
                prior_cat_exact=dict(prior_cat_exact),
                all_ids=sorted(all_ids),
            )

        for cat in cats:
            if cat in done_cats:
                self.log(f"категория Яндекс: {cat} — уже собрана, пропускаю")
                continue
            if active_cat != cat:
                cat_ck = {}
                active_cat = cat
                _persist_multi(active_cat, cat_ck)
            self.log(f"категория Яндекс: {cat}")
            res_holder = {}
            ext_prior = prior_cat_ids.get(cat) or None
            prior_exact = bool(prior_cat_exact.get(cat, False)) if ext_prior else False
            for item in self._listings_category(
                cat,
                use_checkpoint=True,
                ck_state=cat_ck,
                on_save=lambda st, c=cat: _persist_multi(c, st),
                defer_finish=True,
                result_out=res_holder,
                external_prior_ids=ext_prior,
                prior_for_count=prior_exact,
            ):
                all_ids.add(str(item["source_id"]))
                yield item
            saved_cat_ids = res_holder.pop("ids", None)
            if saved_cat_ids is not None:
                cat_ids[cat] = list(saved_cat_ids)
                all_ids.update(saved_cat_ids)
            cat_stats[cat] = dict(res_holder)
            done_cats.append(cat)
            active_cat = None
            cat_ck = {}
            _persist_multi(None, {})

        # Итоговый статус покрытия по всем категориям
        bad_parts = []
        total_decl = 0
        has_decl = False
        for cat in cats:
            st = cat_stats.get(cat) or {}
            decl = st.get("declared")
            found = int(st.get("found") or 0)
            if decl is not None:
                has_decl = True
                total_decl += int(decl)
            if st.get("truncated"):
                bad_parts.append(f"{cat}: ограничение {st.get('limit', limit)} стр.")
            elif decl is None:
                bad_parts.append(f"{cat}: нет числа объявлений")
            elif found == 0 and decl > 0:
                bad_parts.append(f"{cat}: 0/{decl}")
            elif self.MIN_COVERAGE and decl and found < self.MIN_COVERAGE * decl:
                pct = round(100.0 * found / decl)
                bad_parts.append(f"{cat} {found}/{decl} (~{pct}%)")
        self.declared = total_decl if has_decl else None
        if bad_parts:
            self.complete = False
            self.incomplete_reason = ", ".join(bad_parts)
            self.log(f"⚠ выдача неполная: {self.incomplete_reason} — снятие объявлений не проверяется")
        else:
            self.complete = True
            self.incomplete_reason = ""
        self.checkpoint["pass_finished"] = True

    def _listings_category(self, category="flat", use_checkpoint=True, ck_state=None,
                           on_save=None, defer_finish=False, result_out=None,
                           external_prior_ids=None, prior_for_count=True):
        ck = ck_state if ck_state is not None else (self.checkpoint if use_checkpoint else {})
        if ck_state is None and use_checkpoint and ck.get("pass_finished"):
            prev_prior = sorted(set(ck.get("ids") or ()) | set(ck.get("prior_ids") or ()))
            ck.clear()
            if prev_prior:
                ck["prior_ids"] = prev_prior
        f = self.cfg["filters"]
        root_lo = int(f["price_min"]) if f.get("price_min") is not None else 0
        root_hi = int(f["price_max"]) if f.get("price_max") is not None else 500_000_000
        cfg_amin = f.get("area_min")
        cfg_amax = f.get("area_max")
        root_bb = self._normalized_bbox()
        limit = self.site.get("max_pages", 80)

        load_params = inspect.signature(self._load).parameters
        sig_params = list(load_params.values())
        accepts_bounds = (
            len(sig_params) >= 3
            or any(p.kind == inspect.Parameter.VAR_POSITIONAL for p in sig_params)
        )
        accepts_cat = "category" in load_params
        accepts_rooms = "rooms" in load_params
        accepts_area = "area_min" in load_params and "area_max" in load_params
        accepts_bbox = "bbox" in load_params
        cfg_rooms = list(f.get("rooms") or []) if category == "flat" else []

        def call_load(idx, lo, hi, room=None, amin=None, amax=None, bb=None):
            kw = {}
            if accepts_cat and category != "flat":
                kw["category"] = category
            if accepts_rooms and room is not None:
                kw["rooms"] = [room]
            if accepts_area and (amin is not None or amax is not None):
                kw["area_min"] = amin
                kw["area_max"] = amax
            if accepts_bbox and bb is not None:
                kw["bbox"] = tuple(bb)
            if (not split_active and room is None and amin is None and amax is None and bb is None
                    and (lo, hi) == (root_lo, root_hi)) or not accepts_bounds:
                return self._load(idx, **kw)
            return self._load(idx, lo, hi, **kw)

        def _parse_entry(r):
            r_room = r[3] if len(r) >= 4 else None
            r_amin = r[4] if len(r) >= 5 else None
            r_amax = r[5] if len(r) >= 6 else None
            r_bb = list(r[6]) if len(r) >= 7 and r[6] is not None else None
            r_sub = int(r[7]) if len(r) >= 8 else 0
            return [int(r[0]), int(r[1]), int(r[2]), r_room, r_amin, r_amax, r_bb, r_sub]

        def _ser_queue(q):
            out = []
            for e in q:
                if e[4] is not None or e[5] is not None or e[6] is not None or e[7]:
                    out.append(list(e))
                elif e[3] is not None:
                    out.append([e[0], e[1], e[2], e[3]])
                else:
                    out.append([e[0], e[1], e[2]])
            return out

        if "ranges" in ck:
            queue = [_parse_entry(r) for r in ck["ranges"]]
        else:
            queue = [[root_lo, root_hi, 0, None, None, None, None, 0]]
        split_active = bool(ck.get("split_active", False))
        index = int(ck.get("index", 0))
        pages = int(ck.get("pages", 1))
        total = ck.get("total")
        ids = set(ck.get("ids") or ())
        prior_ids = set(ck.get("prior_ids") or ())
        if external_prior_ids:
            prior_ids.update(str(x) for x in external_prior_ids)
        repeat_mode = bool(prior_ids)
        idle_pages = int(ck.get("idle_pages", 0))
        idle_windows = int(ck.get("idle_windows", 0))
        repeat_early_stop = False
        done_steps = int(ck.get("done_steps", index))
        planned_steps = int(ck.get("planned_steps", min(pages, limit)))
        if queue:
            planned_steps = max(planned_steps, done_steps + 1)
        truncated_by_limit = bool(ck.get("truncated_by_limit", False))
        last_single_pages = int(ck.get("last_single_pages", pages))
        prev_ratio = (done_steps / planned_steps) if (split_active and planned_steps > 0 and done_steps <= planned_steps) else 0.0
        range_meta = dict(ck.get("range_meta") or {})

        def _rkey(a, b, room=None, amin=None, amax=None, bb=None):
            parts = [f"{a}:{b}"]
            if room is not None:
                parts.append(f"r{room}")
            if amin is not None or amax is not None:
                parts.append(f"a{'' if amin is None else amin}-{'' if amax is None else amax}")
            if bb is not None:
                parts.append("b" + ",".join(f"{float(x):.4f}" for x in bb))
            return ":".join(parts)

        def _entry_key(e):
            return _rkey(e[0], e[1], e[3], e[4], e[5], e[6])

        def _estimate_child_pages(r_tot, n_kids, child_fuzzy):
            if not r_tot:
                return min(PAGE_CAP, limit, 8)
            per_kid = math.ceil(r_tot / max(1, n_kids * PER_PAGE))
            if child_fuzzy:
                return max(2, min(PAGE_CAP, limit, max(6, math.ceil(per_kid * 0.5))))
            return max(2, min(limit * 2, math.ceil(per_kid * 1.2)))

        def _est_queue_pages(q_rest):
            s = 0
            for e in q_rest:
                em = range_meta.get(_entry_key(e)) or {}
                s += max(1, int(em.get("est_pages") or 6))
            return s

        def _sync_split_progress(cur_rem, q_rest):
            nonlocal planned_steps, prev_ratio
            est_rem = max(0, int(cur_rem)) + _est_queue_pages(q_rest)
            if est_rem == 0:
                planned_steps = max(1, done_steps)
            else:
                est_total = done_steps + est_rem
                if not q_rest and est_total <= planned_steps:
                    planned_steps = max(done_steps + 1, est_total)
                elif est_total > planned_steps:
                    if prev_ratio > 0:
                        max_p = int(done_steps / prev_ratio)
                        if max_p > planned_steps:
                            planned_steps = min(est_total, max_p)
                    else:
                        planned_steps = est_total
                else:
                    planned_steps = max(planned_steps, done_steps)
            prog_page = min(done_steps, planned_steps)
            prev_ratio = max(prev_ratio, prog_page / max(1, planned_steps))
            rem_windows = len(q_rest) + (1 if cur_rem > 0 else 0)
            note_txt = f"окон: {rem_windows}" if rem_windows > 1 else ""
            self.progress(page=prog_page, pages=max(1, planned_steps), total=total, note=note_txt)
            return prog_page

        def _room_lbl(room):
            if room is None:
                return ""
            return "студии" if str(room).upper() == "STUDIO" or room == 0 else f"{room}-к"

        def _range_sfx(room, amin, amax, bb):
            ps = []
            if room is not None:
                ps.append(_room_lbl(room))
            if amin is not None or amax is not None:
                ps.append(f"{'' if amin is None else amin}–{'' if amax is None else amax} м²")
            if bb is not None:
                ps.append("bbox")
            return (", " + ", ".join(ps)) if ps else ""

        def _save_ck(next_q, **extra):
            if not use_checkpoint:
                return
            payload = dict(
                ranges=_ser_queue(next_q),
                range_meta=range_meta,
                split_active=extra.get("split_active", split_active),
                index=extra.get("index", index),
                pages=extra.get("pages", pages),
                total=total,
                done_steps=done_steps,
                planned_steps=planned_steps,
                truncated_by_limit=truncated_by_limit,
                last_single_pages=last_single_pages,
                ids=sorted(ids),
                prior_ids=sorted(prior_ids) if prior_ids else [],
                idle_pages=idle_pages,
                idle_windows=idle_windows,
            )
            if on_save is not None:
                ck.clear()
                ck.update(payload)
                ck["_steps"] = 1
                on_save(ck)
            else:
                self.save_checkpoint(**payload)

        def _idle_hit():
            return repeat_mode and (idle_windows >= self.REPEAT_IDLE_WINDOWS or idle_pages >= self.REPEAT_IDLE_PAGES)

        def _trigger_idle_stop():
            nonlocal repeat_early_stop, queue, planned_steps
            repeat_early_stop = True
            self.log(
                f"повторный проход не находит новых объявлений "
                f"({idle_pages} стр. / {idle_windows} окон подряд без новинок) — завершаю досрочно"
            )
            planned_steps = max(1, done_steps)
            self.progress(page=planned_steps, pages=planned_steps, total=total, note="")
            queue = []
            _save_ck([], split_active=split_active, index=0, pages=1)

        if done_steps > 0 and queue:
            if not split_active:
                self.log(f"продолжение со страницы {index + 1}" + (f" из {min(pages, limit)}" if pages > 1 else ""))
                self.progress(page=index, pages=min(pages, limit), total=total)
            else:
                cur_lo, cur_hi, _, cur_room, cur_amin, cur_amax, cur_bb, _ = queue[0]
                sfx = _range_sfx(cur_room, cur_amin, cur_amax, cur_bb)
                self.log(f"продолжение сбора (диапазон {cur_lo:,}–{cur_hi:,} ₽{sfx}, страница {index + 1})".replace(",", " "))
                self.progress(page=min(done_steps, max(done_steps, planned_steps)), pages=max(done_steps, planned_steps), total=total)

        while queue:
            lo, hi, depth, room, amin, amax, bb, sub_depth = queue[0]
            rkey = _rkey(lo, hi, room, amin, amax, bb)
            rmeta = range_meta.get(rkey) or {}
            rm_sfx = _range_sfx(room, amin, amax, bb)
            range_lbl = f"[{lo:,}–{hi:,} ₽{rm_sfx}] ".replace(",", " ") if (split_active or room is not None or amin is not None or amax is not None or bb is not None) else ""
            is_fuzzy = bool(rmeta.get("fuzzy"))
            win_had_offers = False
            win_had_new = False
            prefetched = None
            if index == 0:
                offers, pager = call_load(0, lo, hi, room=room, amin=amin, amax=amax, bb=bb)
                r_total = pager.get("totalItems")
                r_pages = pager.get("totalPages")
                if not split_active:
                    pages = r_pages or pages or 1
                    if r_total is not None:
                        total = r_total
                else:
                    if not offers and not r_pages:
                        done_steps += 1
                        queue.pop(0)
                        range_meta.pop(rkey, None)
                        pages = 1
                        _sync_split_progress(0, queue)
                        self.log(f"{range_lbl}объявлений нет")
                        _save_ck(queue, split_active=True, index=0, pages=1)
                        if queue:
                            self.wait()
                        continue
                    pages = r_pages or 1

                if pages >= PAGE_CAP and (r_total or 0) > ITEM_CAP:
                    prices_p1 = [p for p in (to_int((o.get("price") or {}).get("value")) for o in offers) if p]
                    all_out = split_active and bool(prices_p1) and all(p < lo or p > hi for p in prices_p1)
                    span_cur = max(1, hi - lo)
                    dev_tol = max(self.MIN_PRICE_SPAN, span_cur)
                    out_exact = sum(1 for p in prices_p1 if p < lo or p > hi)
                    out_far = sum(1 for p in prices_p1 if p < lo - dev_tol or p > hi + dev_tol)
                    out_strict = sum(1 for p in prices_p1 if p < lo * 0.98 or p > hi * 1.02)
                    out_wide = sum(1 for p in prices_p1 if p < lo * 0.95 or p > hi * 1.05)
                    relaxed = split_active and bool(prices_p1) and (
                        out_strict > len(prices_p1) * 0.5
                        or out_wide >= max(2, math.ceil(len(prices_p1) * 0.2))
                        or (out_exact >= max(3, math.ceil(len(prices_p1) * 0.25)) and out_far >= 2)
                    )
                    can_room_split = (category == "flat" and room is None and len(cfg_rooms) > 1 and accepts_rooms)

                    def _enqueue_children(children, child_meta_map, log_msg):
                        nonlocal split_active, queue, done_steps, planned_steps, prev_ratio
                        was_split = split_active
                        split_active = True
                        range_meta.pop(rkey, None)
                        range_meta.update(child_meta_map)
                        queue = children + queue[1:]
                        done_steps += 1
                        if not was_split:
                            est = math.ceil((total or r_total or 0) / PER_PAGE) + 2
                            q_est = done_steps + _est_queue_pages(queue)
                            planned_steps = max(planned_steps, est, q_est)
                        _sync_split_progress(0, queue)
                        self.log(log_msg.replace(",", " "))
                        _save_ck(queue, split_active=True, index=0, pages=1)
                        self.wait()

                    def _split_by_rooms(reason_txt):
                        room_entries = [[lo, hi, depth, r, amin, amax, bb, sub_depth] for r in cfg_rooms]
                        child_est = _estimate_child_pages(r_total, len(cfg_rooms), is_fuzzy)
                        cmap = {
                            _rkey(lo, hi, r, amin, amax, bb): {
                                "parent_total": r_total, "plateau_streak": 0, "fuzzy": is_fuzzy, "est_pages": child_est
                            }
                            for r in cfg_rooms
                        }
                        r_names = ", ".join(_room_lbl(r) for r in cfg_rooms)
                        _enqueue_children(
                            room_entries,
                            cmap,
                            f"⚠ диапазон {lo:,}–{hi:,} ₽ ({reason_txt}, total={r_total}) — разбиваю по комнатности ({r_names})",
                        )

                    def _plan_sub_split(reason_txt):
                        if sub_depth >= self.MAX_SUB_DEPTH:
                            return None

                        def _make_area_plan():
                            if category == "land" or not accepts_area:
                                return None
                            buckets = self._split_area_buckets(amin, amax, cfg_amin, cfg_amax)
                            if not buckets:
                                return None
                            kids = [[lo, hi, depth, room, a0, a1, bb, sub_depth + 1] for a0, a1 in buckets]
                            child_est = _estimate_child_pages(r_total, len(buckets), is_fuzzy)
                            cmap = {
                                _rkey(lo, hi, room, a0, a1, bb): {
                                    "parent_total": r_total, "plateau_streak": 0, "fuzzy": is_fuzzy, "est_pages": child_est
                                }
                                for a0, a1 in buckets
                            }
                            b_lbl = ", ".join(f"{a0}–{a1}" for a0, a1 in buckets)
                            return (
                                kids,
                                cmap,
                                f"диапазон {lo:,}–{hi:,} ₽{rm_sfx} ({reason_txt}, total={r_total}) — делю по площади ({b_lbl} м²)",
                            )

                        def _make_bbox_plan():
                            cur_bb = bb if bb is not None else root_bb
                            if not accepts_bbox or cur_bb is None:
                                return None
                            halves = self._split_bbox_halves(cur_bb)
                            if not halves:
                                return None
                            kids = [[lo, hi, depth, room, amin, amax, hbb, sub_depth + 1] for hbb in halves]
                            child_est = _estimate_child_pages(r_total, len(halves), is_fuzzy)
                            cmap = {
                                _rkey(lo, hi, room, amin, amax, hbb): {
                                    "parent_total": r_total, "plateau_streak": 0, "fuzzy": is_fuzzy, "est_pages": child_est
                                }
                                for hbb in halves
                            }
                            return (
                                kids,
                                cmap,
                                f"диапазон {lo:,}–{hi:,} ₽{rm_sfx} ({reason_txt}, total={r_total}) — делю bbox пополам",
                            )

                        # Чередуем площадь -> bbox -> площадь -> bbox, чтобы не резать только одну ось
                        order = (_make_bbox_plan, _make_area_plan) if (sub_depth % 2 == 1) else (_make_area_plan, _make_bbox_plan)
                        for fn in order:
                            plan = fn()
                            if plan is not None:
                                return plan
                        return None

                    if relaxed or all_out:
                        is_fuzzy = True
                        new_vs_prior = 0
                        for o in offers:
                            oid = str(o.get("offerId"))
                            if oid in ids:
                                continue
                            pv = to_int((o.get("price") or {}).get("value"))
                            if pv is not None and (pv < root_lo or pv > root_hi):
                                continue
                            if oid not in prior_ids:
                                new_vs_prior += 1
                            ids.add(oid)
                            if o.get("offerType") == "SELL" and (category != "flat" or o.get("offerCategory") in (None, "APARTMENT")):
                                yield self._normalize(o, default_pt=category)
                        if new_vs_prior > 0:
                            win_had_new = True
                            idle_pages = 0
                            idle_windows = 0
                        if offers:
                            win_had_offers = True
                        p_span = f"{min(prices_p1):,}–{max(prices_p1):,} ₽" if prices_p1 else "—"
                        if can_room_split:
                            _split_by_rooms(f"цены вне диапазона {p_span}")
                            continue
                        sub_plan = _plan_sub_split(f"цены вне диапазона {p_span}")
                        if sub_plan is not None:
                            _enqueue_children(*sub_plan)
                            continue
                        if repeat_mode and offers:
                            if new_vs_prior == 0:
                                idle_pages += 1
                                idle_windows += 1
                            if _idle_hit():
                                done_steps += 1
                                _trigger_idle_stop()
                                break
                        self.log(
                            f"⚠ диапазон {lo:,}–{hi:,} ₽{rm_sfx}: Яндекс вернул цены вне диапазона ({p_span}), total={r_total} — "
                            f"пропускаю дальнейшее дробление и иду дальше".replace(",", " ")
                        )
                        done_steps += 1
                        queue.pop(0)
                        range_meta.pop(rkey, None)
                        pages = 1
                        _sync_split_progress(0, queue)
                        _save_ck(queue, split_active=True, index=0, pages=1)
                        if queue:
                            self.wait()
                        continue

                    parent_total = rmeta.get("parent_total")
                    prev_streak = int(rmeta.get("plateau_streak") or 0)
                    if split_active and parent_total and r_total and r_total >= parent_total * self.PLATEAU_RATIO:
                        streak = prev_streak + 1
                    else:
                        streak = 0
                    min_span = max(self.MIN_PRICE_SPAN, int(hi * self.MIN_PRICE_REL))
                    span_narrow = split_active and (hi - lo) < min_span
                    plateau_hit = split_active and streak >= 2
                    if span_narrow or plateau_hit:
                        is_fuzzy = True

                    # Для квартир при нескольких выбранных комнатностях делим по roomsTotal ПЕРВЫМ делом —
                    # до глубокой бисекции цены, чтобы отделить плотные 1-к от 2-к/3-к точным фильтром.
                    if can_room_split:
                        for o in offers:
                            oid = str(o.get("offerId"))
                            if oid in ids:
                                continue
                            if oid not in prior_ids:
                                idle_pages = 0
                                idle_windows = 0
                            ids.add(oid)
                            if o.get("offerType") == "SELL" and (category != "flat" or o.get("offerCategory") in (None, "APARTMENT")):
                                yield self._normalize(o, default_pt=category)
                        room_why = (
                            f"ширина окна < {min_span:,} ₽" if span_narrow
                            else ("плато totalItems (2 деления подряд без снижения)" if plateau_hit
                                  else ("окно уже размыто" if is_fuzzy else f"потолок {PAGE_CAP} стр. / {ITEM_CAP} шт."))
                        )
                        _split_by_rooms(room_why)
                        continue

                    if not is_fuzzy and lo < hi and depth < self.MAX_SPLIT_DEPTH and not span_narrow and not plateau_hit:
                        for o in offers:
                            oid = str(o.get("offerId"))
                            if oid in ids:
                                continue
                            if oid not in prior_ids:
                                idle_pages = 0
                                idle_windows = 0
                            ids.add(oid)
                            if o.get("offerType") == "SELL" and (category != "flat" or o.get("offerCategory") in (None, "APARTMENT")):
                                yield self._normalize(o, default_pt=category)
                        mid = (lo + hi) // 2
                        child_est = _estimate_child_pages(r_total, 2, is_fuzzy)
                        child_meta = {"parent_total": r_total, "plateau_streak": streak, "fuzzy": is_fuzzy, "est_pages": child_est}
                        cmap = {
                            _rkey(lo, mid, room, amin, amax, bb): dict(child_meta),
                            _rkey(mid + 1, hi, room, amin, amax, bb): dict(child_meta),
                        }
                        kids = [
                            [lo, mid, depth + 1, room, amin, amax, bb, sub_depth],
                            [mid + 1, hi, depth + 1, room, amin, amax, bb, sub_depth],
                        ]
                        _enqueue_children(
                            kids,
                            cmap,
                            f"диапазон {lo:,}–{hi:,} ₽{rm_sfx}: заявлено {r_total} объявлений (потолок {PAGE_CAP} стр. / {ITEM_CAP} шт.) — "
                            f"делю на {lo:,}–{mid:,} и {mid + 1:,}–{hi:,} ₽",
                        )
                        continue
                    stop_why = (
                        f"ширина окна < {min_span:,} ₽" if span_narrow
                        else ("плато totalItems (2 деления подряд без снижения)" if plateau_hit
                              else ("окно уже размыто" if is_fuzzy else "максимальная глубина дробления"))
                    )
                    sub_plan = _plan_sub_split(stop_why)
                    if sub_plan is not None:
                        for o in offers:
                            oid = str(o.get("offerId"))
                            if oid in ids:
                                continue
                            if oid not in prior_ids:
                                idle_pages = 0
                                idle_windows = 0
                            ids.add(oid)
                            if o.get("offerType") == "SELL" and (category != "flat" or o.get("offerCategory") in (None, "APARTMENT")):
                                yield self._normalize(o, default_pt=category)
                        _enqueue_children(*sub_plan)
                        continue
                    self.log(
                        f"⚠ диапазон {lo:,}–{hi:,} ₽{rm_sfx} содержит {r_total} объявлений, но дальше дробить нельзя ({stop_why}) — "
                        f"читаю доступные {min(pages, limit)} стр.".replace(",", " ")
                    )
                prefetched = (offers, pager)

            stale_pages = 0
            while index < pages and index < limit:
                if prefetched is not None:
                    offers, pager = prefetched
                    prefetched = None
                else:
                    offers, pager = call_load(index, lo, hi, room=room, amin=amin, amax=amax, bb=bb)
                pages = pager.get("totalPages") or pages or 1
                if not split_active:
                    total = pager.get("totalItems", total)
                if not offers and index + 1 < pages:
                    self.log(f"{range_lbl}страница {index + 1}/{pages} пустая — повторяю")
                    self.wait()
                    offers, pager = call_load(index, lo, hi, room=room, amin=amin, amax=amax, bb=bb)
                    if not offers:
                        self.empty_page(index + 1, pages)
                done_steps += 1
                rem_cur = max(0, min(pages, limit) - (index + 1))
                if not split_active:
                    planned_steps = min(pages, limit)
                    self.progress(page=index + 1, pages=max(1, planned_steps), total=total, note="")
                else:
                    _sync_split_progress(rem_cur, queue[1:])
                self.log(f"{range_lbl}страница {index + 1}/{pages}: {len(offers)} объявлений")
                new_in_page = 0
                new_vs_prior = 0
                for o in offers:
                    oid = str(o.get("offerId"))
                    if oid in ids:
                        continue
                    if oid not in prior_ids:
                        new_vs_prior += 1
                    ids.add(oid)
                    new_in_page += 1
                    if o.get("offerType") == "SELL" and (category != "flat" or o.get("offerCategory") in (None, "APARTMENT")):
                        yield self._normalize(o, default_pt=category)
                if offers:
                    win_had_offers = True
                    if new_vs_prior > 0:
                        win_had_new = True
                        idle_pages = 0
                        idle_windows = 0
                    elif repeat_mode:
                        idle_pages += 1
                # Раннее завершение по дубликатам работает ТОЛЬКО в явно размытых/плато-окнах и с порогом >= 4 стр. подряд,
                # чтобы не обрывать обычные окна DATE_DESC на 2–3 странице.
                if split_active and is_fuzzy and index >= 1 and offers:
                    stale_pages = (stale_pages + 1) if new_in_page == 0 else 0
                stale_stop = split_active and is_fuzzy and stale_pages >= self.STALE_PAGES_FUZZY
                if stale_stop:
                    self.log(f"{range_lbl}страница {index + 1}/{pages}: все объявления уже собраны ({stale_pages} стр. подряд) — завершаю диапазон")
                index += 1
                is_range_done = stale_stop or not (index < pages and index < limit)
                if is_range_done and repeat_mode and win_had_offers and not win_had_new:
                    idle_windows += 1
                if _idle_hit():
                    _trigger_idle_stop()
                    break
                if is_range_done:
                    if not stale_stop and index < pages:
                        truncated_by_limit = True
                    last_single_pages = pages
                    range_meta.pop(rkey, None)
                    next_queue = queue[1:]
                    _save_ck(next_queue, split_active=split_active,
                             index=0 if split_active else index,
                             pages=1 if split_active else pages)
                else:
                    _save_ck(queue, split_active=split_active, index=index, pages=pages)
                if stale_stop:
                    if len(queue) > 1:
                        self.wait()
                    break
                if not is_range_done or len(queue) > 1:
                    self.wait()
            if repeat_early_stop:
                break
            queue.pop(0)
            range_meta.pop(rkey, None)
            if split_active:
                index = 0
                pages = 1

        eff_ids = (ids | prior_ids) if (prior_for_count and prior_ids) else ids
        eff_found = len(eff_ids)
        is_truncated = False if repeat_early_stop else (truncated_by_limit or (not split_active and index < last_single_pages))
        if result_out is not None:
            result_out.update(
                found=eff_found,
                declared=total,
                truncated=is_truncated,
                limit=limit,
                ids=sorted(eff_ids),
            )
        if not defer_finish:
            if repeat_early_stop:
                self.finish(done_steps + 1, max(1, done_steps), limit, eff_found, total)
            elif not split_active:
                self.finish(index + 1, last_single_pages, limit, eff_found, total)
            elif truncated_by_limit:
                self.finish(done_steps + 1, max(done_steps + 1, limit + 1), limit, eff_found, total)
            else:
                self.finish(done_steps + 1, max(1, done_steps), limit, eff_found, total)
            ck["ids"] = sorted(eff_ids)
            ck["pass_finished"] = True

    def verify(self, row):
        """Страница объявления: offerCard.card.active / obsolete."""
        try:
            st = parse_state(self.http.get(row["url"], quiet_statuses=(404, 410)).text)
        except (Blocked, IpBanned):
            raise
        except IOError as e:
            if "HTTP 404" in str(e) or "HTTP 410" in str(e):
                return "removed", "на Яндексе страница объявления не найдена (404)", None
            return None, None, None
        except Exception:
            return None, None, None
        card = ((st or {}).get("offerCard") or {}).get("card") or {}
        if "active" not in card:
            return None, None, None
        price = to_int((card.get("price") or {}).get("value"))
        if card.get("active") and not card.get("obsolete"):
            return "active", "на Яндексе объявление активно, но не попало в поиск (цена или параметры вне фильтра)", price
        return "removed", "на Яндексе объявление снято с публикации", price

    def _normalize(self, o, default_pt="flat"):
        loc = o.get("location") or {}
        pt = loc.get("point") or {}
        b = o.get("building") or {}
        ap = o.get("apartment") or {}
        lot = o.get("lot") or {}
        price = to_int((o.get("price") or {}).get("value"))
        area = to_float((o.get("area") or {}).get("value"))
        plot_area = None
        la = lot.get("lotArea") if isinstance(lot, dict) else None
        if isinstance(la, dict) and la.get("value") is not None:
            pv = to_float(la.get("value"))
            if pv is not None:
                unit = str(la.get("unit") or "").upper()
                plot_area = round(pv * 100.0, 2) if unit == "HECTARE" else (round(pv / 100.0, 2) if unit == "SQUARE_METER" else pv)
        off_cat = str(o.get("offerCategory") or "").upper()
        htype = str((o.get("house") or {}).get("houseType") or "").upper()
        if off_cat == "LOT" or default_pt == "land":
            prop_type = "land"
        elif off_cat == "HOUSE" or default_pt == "house":
            if htype == "TOWNHOUSE":
                prop_type = "townhouse"
            elif htype in ("PARTHOUSE", "DACHA"):
                prop_type = "dacha"
            else:
                prop_type = "house"
        else:
            prop_type = "flat"
        rt = o.get("roomsTotal")
        rooms = 0 if str(rt).upper() == "STUDIO" or o.get("studio") else to_int(rt)
        raw_reno = ap.get("renovation") or o.get("decoration")
        desc = o.get("description") or ""
        reno = RENOVATION.get(raw_reno) or rules.renovation_from_text(desc)
        floors_offered = o.get("floorsOffered") or []
        settlement = str(loc.get("settlementRgid") or "")
        images = o.get("mainImages") or o.get("fullImages") or []
        author = o.get("author") or {}
        city_rgid = str(self.site.get("city_rgid") or "").strip()
        if not city_rgid and self.site.get("region_path") == "yalta":
            city_rgid = YALTA_CITY_RGID
        if prop_type == "land":
            title = f"Участок {plot_area} сот." if plot_area else "Земельный участок"
        elif prop_type != "flat":
            lbl_pt = {"house": "Дом", "townhouse": "Таунхаус", "dacha": "Дача"}.get(prop_type, "Дом")
            parts_t = [lbl_pt]
            if area:
                parts_t.append(f"{area} м²")
            if plot_area:
                parts_t.append(f"уч. {plot_area} сот.")
            title = ", ".join(parts_t)
        else:
            title = (f"{'Студия' if rooms == 0 else f'{rooms}-к. квартира'}, {area} м², "
                     f"{floors_offered[0] if floors_offered else '?'}/{o.get('floorsTotal') or '?'} эт.")
        return {
            "source": self.name,
            "source_id": str(o["offerId"]),
            "url": o.get("shareUrl") or f"https://realty.yandex.ru/offer/{o['offerId']}",
            "title": title,
            "price": price,
            "price_m2": round(price / area) if price and area else None,
            "rooms": rooms,
            "area": area,
            "plot_area": plot_area,
            "property_type": prop_type,
            "living_area": to_float((o.get("livingSpace") or {}).get("value")),
            "kitchen_area": to_float((o.get("kitchenSpace") or {}).get("value")),
            "floor": floors_offered[0] if floors_offered else None,
            "floors": o.get("floorsTotal"),
            "address": loc.get("geocoderAddress") or loc.get("address"),
            "lat": pt.get("latitude"),
            "lon": pt.get("longitude"),
            "settlement_outside": bool(settlement) and bool(city_rgid) and settlement != city_rgid,
            "renovation": reno,
            "renovation_raw": raw_reno,
            "building_type": b.get("buildingType"),
            "build_year": b.get("builtYear"),
            "is_new_building": int(bool(o.get("newBuilding") or o.get("flatType") == "NEW_FLAT")),
            "is_apartments": bool(o.get("apartments")),
            "seller_type": SELLER.get(author.get("category")),
            "description": desc,
            "photo": _abs(images[0]) if images else None,
            "published_at": o.get("creationDate"),
            "fetch_mode": self.last_mode,
            "cluster_key": o.get("clusterId"),
            "raw": {"flatType": o.get("flatType"), "clusterId": o.get("clusterId"), "clusterSize": o.get("clusterSize"),
                    "updateDate": o.get("updateDate"), "predictedPrice": ((o.get("predictions") or {}).get("predictedPrice") or {}).get("value"),
                    "partnerName": o.get("partnerName"), "apartments": o.get("apartments")},
        }

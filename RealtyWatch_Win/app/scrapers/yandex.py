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
    MAX_SPLIT_DEPTH = 12
    MIN_PRICE_SPAN = 50_000   # Яндекс нечётко расширяет узкие priceMin/priceMax — мельче 50 тыс. ₽ дробить бессмысленно
    MIN_PRICE_REL = 0.01      # минимум 1% от верхней границы окна
    PLATEAU_RATIO = 0.98      # если totalItems после деления не падает ниже 98% родительского — это плато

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

    def _page_url(self, index, price_min=None, price_max=None, category="flat", rooms=None):
        f = self.cfg["filters"]
        lo = f.get("price_min") if price_min is None else price_min
        hi = f.get("price_max") if price_max is None else price_max
        p = []
        if lo is not None:
            p.append(("priceMin", lo))
        if hi is not None:
            p.append(("priceMax", hi))
        if category != "land":
            if f.get("area_min") is not None:
                p.append(("areaMin", f["area_min"]))
            if f.get("area_max") is not None:
                p.append(("areaMax", f["area_max"]))
        if category in ("house", "land"):
            if f.get("plot_area_min") is not None:
                p.append(("lotAreaMin", f["plot_area_min"]))
            if f.get("plot_area_max") is not None:
                p.append(("lotAreaMax", f["plot_area_max"]))
        if category == "flat":
            r_list = rooms if rooms is not None else f.get("rooms")
            if r_list:
                p += [("roomsTotal", r) for r in r_list]
        bb = self._normalized_bbox()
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

    def _load(self, index, price_min=None, price_max=None, category="flat", rooms=None):
        url = self._page_url(index, price_min=price_min, price_max=price_max, category=category, rooms=rooms)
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

    def listings(self):
        cats = self._selected_categories()
        if len(cats) == 1 and cats[0] == "flat":
            yield from self._listings_category("flat", use_checkpoint=True)
            return
        for cat in cats:
            self.log(f"категория Яндекс: {cat}")
            yield from self._listings_category(cat, use_checkpoint=False)

    def _listings_category(self, category="flat", use_checkpoint=True):
        ck = self.checkpoint if use_checkpoint else {}
        if use_checkpoint and ck.get("pass_finished"):
            ck.clear()
        f = self.cfg["filters"]
        root_lo = int(f["price_min"]) if f.get("price_min") is not None else 0
        root_hi = int(f["price_max"]) if f.get("price_max") is not None else 500_000_000
        limit = self.site.get("max_pages", 80)

        load_params = inspect.signature(self._load).parameters
        sig_params = list(load_params.values())
        accepts_bounds = (
            len(sig_params) >= 3
            or any(p.kind == inspect.Parameter.VAR_POSITIONAL for p in sig_params)
        )
        accepts_cat = "category" in load_params
        accepts_rooms = "rooms" in load_params
        cfg_rooms = list(f.get("rooms") or []) if category == "flat" else []

        def call_load(idx, lo, hi, room=None):
            kw = {}
            if accepts_cat and category != "flat":
                kw["category"] = category
            if accepts_rooms and room is not None:
                kw["rooms"] = [room]
            if (not split_active and room is None and (lo, hi) == (root_lo, root_hi)) or not accepts_bounds:
                return self._load(idx, **kw)
            return self._load(idx, lo, hi, **kw)

        def _parse_entry(r):
            r_room = r[3] if len(r) >= 4 else None
            return [int(r[0]), int(r[1]), int(r[2]), r_room]

        def _ser_queue(q):
            return [[e[0], e[1], e[2]] if e[3] is None else [e[0], e[1], e[2], e[3]] for e in q]

        if "ranges" in ck:
            queue = [_parse_entry(r) for r in ck["ranges"]]
        else:
            queue = [[root_lo, root_hi, 0, None]]
        split_active = bool(ck.get("split_active", False))
        index = int(ck.get("index", 0))
        pages = int(ck.get("pages", 1))
        total = ck.get("total")
        ids = set(ck.get("ids") or ())
        done_steps = int(ck.get("done_steps", index))
        planned_steps = int(ck.get("planned_steps", min(pages, limit)))
        truncated_by_limit = bool(ck.get("truncated_by_limit", False))
        last_single_pages = int(ck.get("last_single_pages", pages))
        prev_ratio = (done_steps / planned_steps) if (split_active and planned_steps > 0 and done_steps <= planned_steps) else 0.0
        range_meta = dict(ck.get("range_meta") or {})

        def _rkey(a, b, room=None):
            return f"{a}:{b}" if room is None else f"{a}:{b}:r{room}"

        def _room_lbl(room):
            if room is None:
                return ""
            return "студии" if str(room).upper() == "STUDIO" or room == 0 else f"{room}-к"

        def _save_ck(next_q, **extra):
            if not use_checkpoint:
                return
            self.save_checkpoint(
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
            )

        if done_steps > 0 and queue:
            if not split_active:
                self.log(f"продолжение со страницы {index + 1}" + (f" из {min(pages, limit)}" if pages > 1 else ""))
                self.progress(page=index, pages=min(pages, limit), total=total)
            else:
                cur_lo, cur_hi, _, cur_room = queue[0]
                rm_sfx = f", {_room_lbl(cur_room)}" if cur_room is not None else ""
                self.log(f"продолжение сбора (диапазон {cur_lo:,}–{cur_hi:,} ₽{rm_sfx}, страница {index + 1})".replace(",", " "))
                self.progress(page=min(done_steps, max(done_steps, planned_steps)), pages=max(done_steps, planned_steps), total=total)

        while queue:
            lo, hi, depth, room = queue[0]
            rkey = _rkey(lo, hi, room)
            rmeta = range_meta.get(rkey) or {}
            rm_sfx = f", {_room_lbl(room)}" if room is not None else ""
            range_lbl = f"[{lo:,}–{hi:,} ₽{rm_sfx}] ".replace(",", " ") if (split_active or room is not None) else ""
            prefetched = None
            if index == 0:
                offers, pager = call_load(0, lo, hi, room=room)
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
                        planned_steps = done_steps if not queue else max(planned_steps, done_steps + len(queue))
                        prev_ratio = max(prev_ratio, done_steps / max(1, planned_steps))
                        self.progress(page=min(done_steps, planned_steps), pages=max(1, planned_steps), total=total)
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

                    def _split_by_rooms(reason_txt):
                        nonlocal split_active, queue, done_steps, planned_steps, prev_ratio
                        was_split = split_active
                        split_active = True
                        range_meta.pop(rkey, None)
                        room_entries = [[lo, hi, depth, r] for r in cfg_rooms]
                        for r in cfg_rooms:
                            range_meta[_rkey(lo, hi, r)] = {"parent_total": r_total, "plateau_streak": 0}
                        queue = room_entries + queue[1:]
                        done_steps += 1
                        if not was_split:
                            est = math.ceil((total or r_total or 0) / PER_PAGE) + 2
                            planned_steps = max(planned_steps, est, done_steps + len(queue))
                        else:
                            planned_steps = max(planned_steps + len(room_entries) - 1, done_steps + len(queue))
                        prev_ratio = max(prev_ratio, done_steps / max(1, planned_steps))
                        self.progress(page=min(done_steps, planned_steps), pages=max(1, planned_steps), total=total)
                        r_names = ", ".join(_room_lbl(r) for r in cfg_rooms)
                        self.log(
                            f"⚠ диапазон {lo:,}–{hi:,} ₽ ({reason_txt}, total={r_total}) — "
                            f"разбиваю по комнатности ({r_names})".replace(",", " ")
                        )
                        _save_ck(queue, split_active=True, index=0, pages=1)
                        self.wait()

                    if relaxed or all_out:
                        for o in offers:
                            oid = str(o.get("offerId"))
                            if oid in ids:
                                continue
                            pv = to_int((o.get("price") or {}).get("value"))
                            if pv is not None and (pv < root_lo or pv > root_hi):
                                continue
                            ids.add(oid)
                            if o.get("offerType") == "SELL" and (category != "flat" or o.get("offerCategory") in (None, "APARTMENT")):
                                yield self._normalize(o, default_pt=category)
                        p_span = f"{min(prices_p1):,}–{max(prices_p1):,} ₽" if prices_p1 else "—"
                        if can_room_split:
                            _split_by_rooms(f"цены вне диапазона {p_span}")
                            continue
                        self.log(
                            f"⚠ диапазон {lo:,}–{hi:,} ₽{rm_sfx}: Яндекс вернул цены вне диапазона ({p_span}), total={r_total} — "
                            f"пропускаю дальнейшее дробление и иду дальше".replace(",", " ")
                        )
                        done_steps += 1
                        queue.pop(0)
                        range_meta.pop(rkey, None)
                        pages = 1
                        planned_steps = done_steps if not queue else max(planned_steps, done_steps + len(queue))
                        prev_ratio = max(prev_ratio, done_steps / max(1, planned_steps))
                        self.progress(page=min(done_steps, planned_steps), pages=max(1, planned_steps), total=total)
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

                    if lo < hi and depth < self.MAX_SPLIT_DEPTH and not span_narrow and not plateau_hit:
                        for o in offers:
                            oid = str(o.get("offerId"))
                            if oid in ids:
                                continue
                            ids.add(oid)
                            if o.get("offerType") == "SELL" and (category != "flat" or o.get("offerCategory") in (None, "APARTMENT")):
                                yield self._normalize(o, default_pt=category)
                        mid = (lo + hi) // 2
                        was_split = split_active
                        split_active = True
                        range_meta.pop(rkey, None)
                        child_meta = {"parent_total": r_total, "plateau_streak": streak}
                        range_meta[_rkey(lo, mid, room)] = dict(child_meta)
                        range_meta[_rkey(mid + 1, hi, room)] = dict(child_meta)
                        queue = [[lo, mid, depth + 1, room], [mid + 1, hi, depth + 1, room]] + queue[1:]
                        done_steps += 1
                        if not was_split:
                            est = math.ceil((total or r_total or 0) / PER_PAGE) + 2
                            planned_steps = max(planned_steps, est, done_steps + len(queue))
                        else:
                            planned_steps = max(planned_steps + 1, done_steps + 1)
                        prev_ratio = max(prev_ratio, done_steps / max(1, planned_steps))
                        self.progress(page=min(done_steps, planned_steps), pages=max(1, planned_steps), total=total)
                        self.log(
                            f"диапазон {lo:,}–{hi:,} ₽{rm_sfx}: заявлено {r_total} объявлений (потолок {PAGE_CAP} стр. / {ITEM_CAP} шт.) — "
                            f"делю на {lo:,}–{mid:,} и {mid + 1:,}–{hi:,} ₽".replace(",", " ")
                        )
                        _save_ck(queue, split_active=True, index=0, pages=1)
                        self.wait()
                        continue
                    stop_why = (
                        f"ширина окна < {min_span:,} ₽" if span_narrow
                        else ("плато totalItems (2 деления подряд без снижения)" if plateau_hit else "максимальная глубина дробления")
                    )
                    if can_room_split:
                        for o in offers:
                            oid = str(o.get("offerId"))
                            if oid in ids:
                                continue
                            ids.add(oid)
                            if o.get("offerType") == "SELL" and (category != "flat" or o.get("offerCategory") in (None, "APARTMENT")):
                                yield self._normalize(o, default_pt=category)
                        _split_by_rooms(stop_why)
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
                    offers, pager = call_load(index, lo, hi, room=room)
                pages = pager.get("totalPages") or pages or 1
                if not split_active:
                    total = pager.get("totalItems", total)
                if not offers and index + 1 < pages:
                    self.log(f"{range_lbl}страница {index + 1}/{pages} пустая — повторяю")
                    self.wait()
                    offers, pager = call_load(index, lo, hi, room=room)
                    if not offers:
                        self.empty_page(index + 1, pages)
                done_steps += 1
                rem_cur = max(0, min(pages, limit) - (index + 1))
                rem_other = len(queue) - 1
                if not split_active:
                    planned_steps = min(pages, limit)
                    prog_page = index + 1
                else:
                    if rem_cur == 0 and rem_other == 0:
                        planned_steps = done_steps
                    else:
                        min_needed = done_steps + rem_cur + rem_other
                        if min_needed > planned_steps and (done_steps / min_needed) >= prev_ratio:
                            planned_steps = min_needed
                        else:
                            planned_steps = max(planned_steps, done_steps + 1)
                    prog_page = min(done_steps, planned_steps)
                    prev_ratio = max(prev_ratio, prog_page / max(1, planned_steps))
                self.progress(page=prog_page, pages=max(1, planned_steps), total=total)
                self.log(f"{range_lbl}страница {index + 1}/{pages}: {len(offers)} объявлений")
                new_in_page = 0
                for o in offers:
                    oid = str(o.get("offerId"))
                    if oid in ids:
                        continue
                    ids.add(oid)
                    new_in_page += 1
                    if o.get("offerType") == "SELL" and (category != "flat" or o.get("offerCategory") in (None, "APARTMENT")):
                        yield self._normalize(o, default_pt=category)
                if split_active and index >= 1 and offers:
                    stale_pages = (stale_pages + 1) if new_in_page == 0 else 0
                stale_stop = split_active and stale_pages >= 2
                if stale_stop:
                    self.log(f"{range_lbl}страница {index + 1}/{pages}: все объявления уже собраны — завершаю диапазон")
                index += 1
                is_range_done = stale_stop or not (index < pages and index < limit)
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
            queue.pop(0)
            range_meta.pop(rkey, None)
            if split_active:
                index = 0
                pages = 1

        if not split_active:
            self.finish(index + 1, last_single_pages, limit, len(ids), total)
        elif truncated_by_limit:
            self.finish(done_steps + 1, max(done_steps + 1, limit + 1), limit, len(ids), total)
        else:
            self.finish(done_steps + 1, max(1, done_steps), limit, len(ids), total)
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

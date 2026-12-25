"""Авито: разбор HTML выдачи + страницы объявлений (координаты, ремонт, полное описание).
Страницы объявлений запрашиваются только для новых подходящих объявлений и кэшируются в базе.

Авито блокирует быстрый HTTP-клиент, поэтому в режиме «авто» всё идёт через браузер, как у человека:
выдача листается кнопкой «Следующая страница», объявления открываются в новой вкладке кликом по карточке.
Пазл-капчу GeeTest программа проходит сама (app.captcha), другие виды — человек.

Объявления страницы — карточки выдачи. Они берутся и из HTML, который прислал сервер, и со страницы после
работы её скриптов: если скрипты уберут или не дорисуют часть карточек, объявления не потеряются. Данные для
поисковиков (schema.org) в отфильтрованной выдаче Авито не отдаёт (только в общем каталоге) — используются,
если появятся. Сервер иногда присылает на странице меньше 50 карточек; первая такая страница прогона
сохраняется в logs/snapshots для разбора. Карусель рекомендаций в результаты поиска не входит."""
import json
import math
import re
from functools import lru_cache
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import lxml.html

from .. import captcha, geo, geo_catalog, rules
from ..net import Blocked, IpBanned
from .base import Scraper, to_float, to_int

BASE = "https://www.avito.ru"
FAR_CITY_MARGIN_M = 35_000.0  # не открывать вкладки известных городов дальше 35 км от внешнего контура zone_c


@lru_cache(maxsize=1)
def _avito_city_centers():
    """Словарь avito_slug -> (lat, lon) для однозначно известных городов из geo_catalog."""
    out = {}
    for e in geo_catalog.CATALOG_ENTRIES:
        if e.get("is_region"):
            continue
        c = e.get("center")
        if not c or len(c) != 2:
            continue
        latlon = (float(c[0]), float(c[1]))
        su = ((e.get("sites") or {}).get("avito") or {}).get("search_url") or ""
        segs = [p for p in urlsplit(su).path.strip("/").split("/") if p]
        if segs:
            out.setdefault(segs[0].lower(), latlon)
        slug = geo_catalog.avito_slug(e.get("display_name") or "")
        if slug:
            out.setdefault(slug.lower(), latlon)
    return out


def _dist_to_boundary_m(lat, lon, rb):
    """Расстояние (м) от точки до границы zone_c; 0.0 если точка внутри."""
    if not rb:
        return 0.0
    if rb["mode"] == "circle" and rb.get("center"):
        oc = rb["center"]
        return max(0.0, geo.haversine_m(lat, lon, float(oc[0]), float(oc[1])) - float(rb.get("radius_m") or 0.0))
    poly = rb.get("polygon")
    if rb["mode"] == "polygon" and poly:
        if geo._in_polygon(lat, lon, poly, rb.get("bbox")):
            return 0.0
        cos_lat = max(0.1, math.cos(math.radians(lat)))
        best = 1e18
        n = len(poly)
        for i in range(n):
            ay, ax = float(poly[i][0]), float(poly[i][1])
            by, bx = float(poly[(i + 1) % n][0]), float(poly[(i + 1) % n][1])
            d = geo._pt_seg_dist_m(
                0.0, 0.0,
                (ax - lon) * 111320.0 * cos_lat, (ay - lat) * 110540.0,
                (bx - lon) * 111320.0 * cos_lat, (by - lat) * 110540.0,
            )
            if d < best:
                best = d
        return best
    return 0.0

RENOVATION = {
    "дизайнерский": "design", "евро": "euro", "косметический": "cosmetic", "требует ремонта": "none",
    "без отделки": "none", "черновая": "none", "предчистовая": "none", "чистовая": "finish", "под ключ": "finish",
}

# Состояние страницы объявления: closedItem=true — объявление закрыто (снято с публикации, продано, истёк срок)
_CLOSED = re.compile(r'closedItem\\?"\s*:\s*(true|false)')
# Заглушка закрытого/удалённого объявления, которую Авито отдаёт с HTTP 200 и тем же URL без карточки
_CLOSED_STUB_TITLES = ("ошибка 404", "страница не найдена")
_CLOSED_STUB_PHRASES = (
    "объявление не посмотреть",
    "объявление закрыто",
    "объявление удалено",
    "нет такого объявления",
    "такого объявления нет",
    "объявление снято с публикации",
)

_LD_ID = re.compile(r"_(\d+)/?$")
# Карточки вне результатов поиска: карусели рекомендаций («Вам может понравиться» и т.п.)
_SERP_CARDS = '//*[@data-marker="item"][not(ancestor::*[contains(@data-marker, "arousel")])]'
PER_PAGE = 50
VERIFY_UNKNOWN_LIMIT = 4  # сколько пустых/неузнанных страниц подряд допускаем при проверке снятия
# Открыта страница выдачи номер N (текущая страница в переключателе — не ссылка)
_ON_PAGE_JS = """() => document.readyState !== 'loading' && !!document.querySelector('[data-marker="pagination-button/page(%d)"]:not(a)')"""


def _arrived_js(page):
    """Открылась страница выдачи номер page, страница проверки или окно проверки поверх страницы."""
    return ("() => document.readyState !== 'loading' && (!!document.querySelector('[data-marker=\"pagination-button/page(%d)\"]:not(a)')"
            " || !!document.querySelector('.js-firewall-form') || document.title.indexOf('Доступ ограничен') >= 0"
            " || (%s)())" % (page, captcha.OVERLAY_JS))

_TITLE = re.compile(r"(?:(\d+)-к\.|(студия)|(своб\. планировка))[^,]*,\s*([\d\s,\.]+)\s*м²(?:,\s*(\d+)/(\d+)\s*эт)?", re.I)
_HOUSE_AREA = re.compile(r"([\d\s,\.]+)\s*м²", re.I)
_PLOT_AREA = re.compile(r"([\d\s,\.]+)\s*(сот\.?|соток|сотки|га)\b", re.I)


def _txt(el):
    return re.sub(r"\s+", " ", el.text_content()).strip() if el is not None else ""


def _photo_from_list(it):
    """Фото подгружаются лениво: у дальних карточек нет <img src>, но адрес есть в data-marker слайдера."""
    for m in it.xpath('.//*[starts-with(@data-marker, "slider-image/image-")]/@data-marker'):
        url = m[len("slider-image/image-"):]
        if url.startswith("http"):
            return url
    for src in it.xpath(".//img/@src | .//img/@data-src"):
        if src.startswith("http"):
            return src
    return None


def ld_offers(doc):
    """Объявления страницы выдачи из данных для поисковиков (schema.org Product → offers) или None."""
    for s in doc.xpath('//script[@type="application/ld+json"]'):
        try:
            j = json.loads(s.text or "")
        except ValueError:
            continue
        nodes = (j.get("@graph") or [j]) if isinstance(j, dict) else (j if isinstance(j, list) else [])
        for node in nodes:
            offers = node.get("offers") if isinstance(node, dict) else None
            if isinstance(offers, dict):
                offers = offers.get("offers")
            if isinstance(offers, list) and offers and isinstance(offers[0], dict) and "url" in offers[0]:
                return offers
    return None


def _clean_address(s):
    return re.sub(r"\s*·\s*\d+\s+отзыв\w*.*$", "", s or "").strip()


def parse_title(title):
    t = rules.fix_homoglyphs(title or "").replace("\xa0", " ")
    low = t.lower()
    out = {"is_share": low.startswith("доля"), "is_apartments": "апартамент" in low}
    m = _TITLE.search(t)
    if m:
        out["property_type"] = "flat"
        out["rooms"] = int(m.group(1)) if m.group(1) else (0 if m.group(2) else None)
        out["area"] = to_float(m.group(4))
        out["floor"] = to_int(m.group(5))
        out["floors"] = to_int(m.group(6))
        return out
    if "таунхаус" in low:
        out["property_type"] = "townhouse"
    elif "дача" in low:
        out["property_type"] = "dacha"
    elif "участок" in low or "земл" in low:
        out["property_type"] = "land"
    elif any(w in low for w in ("дом", "коттедж", "дуплекс", "вилла")):
        out["property_type"] = "house"
    else:
        out["property_type"] = "flat"
    pm = _PLOT_AREA.search(t)
    if pm:
        val = to_float(pm.group(1))
        if val is not None:
            unit = pm.group(2).lower()
            out["plot_area"] = round(val * 100.0, 2) if unit.startswith("га") else val
    if out["property_type"] != "land":
        hm = _HOUSE_AREA.search(t)
        if hm:
            out["area"] = to_float(hm.group(1))
    return out


class Avito(Scraper):
    name = "avito"
    label = "Авито"
    # Счётчик «N объявлений» у Авито включает соседние города и не совпадает с выдачей — по нему полноту не проверяем
    MIN_COVERAGE = None
    AUTO_BROWSER = True
    # Окно «Доступ ограничен» поверх выдачи (страница приходит с кодом 439): по HTML не отличить от заготовки
    BLOCKED_JS = captcha.OVERLAY_JS
    detail_fields = ("lat", "lon", "address", "description", "renovation", "renovation_raw", "building_type",
                     "build_year", "floors", "living_area", "kitchen_area", "details_fetched", "published_at")
    AVITO_HARD_PAGE_CAP = 100  # реальный потолок пагинации Авито на один поисковый запрос
    MAX_PRICE_SPLIT_DEPTH = 8
    MIN_PRICE_SPAN = 200_000

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self._sparse_saved = False  # неполная страница выдачи уже сохранена в этом прогоне
        self._verify_unknown = 0
        self._verify_snapped = False
        self._last_html = (None, None)

    def captcha_solver(self):
        return captcha.AvitoCaptcha(enabled=self.cfg.get("browser", {}).get("auto_captcha", True))

    def is_ip_banned(self, html, url):
        # «Доступ ограничен: проблема с IP» без формы проверки — нужна пауза. С формой — это капча, её можно пройти
        return "проблема с IP" in (html or "")[:30000] and "js-firewall-form" not in (html or "")

    def is_ready(self, html, url):
        # выдача, страница объявления, каталог или заглушка закрытого объявления (404 с кодом 200)
        if any(m in html for m in ('data-marker="item"', 'data-marker="page-title/count"', 'data-marker="item-view/')):
            return True
        if not html or self.is_blocked(html, url) or self.is_ip_banned(html, url):
            return False
        head_low = rules.fix_homoglyphs(html[:12000]).lower()
        if not any(t in head_low for t in _CLOSED_STUB_TITLES):
            return False
        try:
            return self._is_closed_stub(lxml.html.fromstring(html), html, url)
        except Exception:
            return False

    def is_blocked(self, html, url):
        head = (html or "")[:6000]
        return "Доступ ограничен" in head or "firewall-container" in (html or "")[:50000] or "/blocked" in url

    def _page_url(self, page, base_url=None, pmin=None, pmax=None):
        f = self.cfg["filters"]
        parts = urlsplit(base_url or self.site["search_url"])
        # Сохраняем пользовательские параметры готовой ссылки из браузера (например, f=... для этажа/апартаментов),
        # обновляя только управляемые программой pmin, pmax, s и p.
        q = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k not in ("pmin", "pmax", "s", "p")]
        eff_pmin = f.get("price_min") if pmin is None else pmin
        eff_pmax = f.get("price_max") if pmax is None else pmax
        if eff_pmin is not None:
            q.append(("pmin", eff_pmin))
        if eff_pmax is not None:
            q.append(("pmax", eff_pmax))
        q.append(("s", 104))  # s=104 — по дате
        if page > 1:
            q.append(("p", page))
        return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(q), ""))

    def _category_urls(self):
        pts = list((self.cfg.get("filters") or {}).get("property_types") or ["flat"])
        base_parts = [p for p in urlsplit(self.site["search_url"]).path.strip("/").split("/") if p]
        slug = base_parts[0] if base_parts else "rossiya"
        extra_urls = self.site.get("urls") or {}
        out = []
        if "flat" in pts:
            out.append(("flat", self.site["search_url"]))
        if any(p in pts for p in ("house", "townhouse", "dacha")):
            out.append(("house", extra_urls.get("house") or f"{BASE}/{slug}/doma_dachi_kottedzhi/prodam"))
        if "land" in pts:
            out.append(("land", extra_urls.get("land") or f"{BASE}/{slug}/zemelnye_uchastki/prodam"))
        return out or [("flat", self.site["search_url"])]

    def _region_prefix(self):
        if self.site.get("strict_prefix") is False:
            return "/"
        parts = [p for p in urlsplit(self.site["search_url"]).path.strip("/").split("/") if p]
        return ("/" + parts[0] + "/") if parts else "/"

    @staticmethod
    def city_slug_from_url(url):
        if not url:
            return ""
        parts = urlsplit(str(url))
        if parts.netloc and "avito" not in parts.netloc.lower():
            return ""
        segs = [p for p in parts.path.strip("/").split("/") if p]
        return segs[0].lower() if segs else ""

    def should_skip_details(self, item, region=None):
        """Безопасный пред-фильтр вкладок Авито при поиске по всему субъекту РФ (strict_prefix=False).
        Пропускает ТОЛЬКО города, однозначно найденные в geo_catalog, чей центр дальше 35 км от zone_c."""
        if self.site.get("strict_prefix") is not False:
            return False, None
        zc = (region or {}).get("zone_c") if isinstance(region, dict) else None
        rb_c = geo.resolve_boundary(zc)
        if not rb_c:
            return False, None
        slug = self.city_slug_from_url(item.get("url"))
        if not slug:
            return False, None
        center = _avito_city_centers().get(slug)
        if center is None:
            return False, None
        if _dist_to_boundary_m(center[0], center[1], rb_c) > FAR_CITY_MARGIN_M:
            return True, slug
        return False, None

    def _get_item_html(self, item):
        """Страница объявления — в новой вкладке кликом по его карточке в выдаче, как человек;
        если карточки на открытой странице нет — новая вкладка по адресу."""
        sel = f'[data-marker="catalog-serp"] [data-item-id="{item["source_id"]}"] a[data-marker="item-title"]'
        return self.fetch(lambda: self.http.get(item["url"]).text, lambda b: b.open_tab(sel, item["url"]))

    def _get_search_html(self, url, page=1):
        """Страница выдачи: (HTML после загрузки и просмотра страницы, HTML из ответа сервера или None)."""
        def via_browser(b):
            if page > 1 and b.page is not None and self._showing(b, page - 1):
                # человек листает выдачу кнопкой «Следующая страница», а не набирает адрес
                b.click_through('a[data-marker="pagination-button/nextPage"]', url, _arrived_js(page))
            else:
                b.goto(url)
            raw = b.raw_html()
            b.scroll_through()  # просмотреть выдачу до конца, как человек
            b.clear_overlay(url)  # окно проверки может появиться и посреди просмотра
            return b.page.content(), raw
        return self.fetch(lambda: (self.http.get(url).text, None), via_browser)

    @staticmethod
    def _showing(b, page):
        try:
            return bool(b.page.evaluate(_ON_PAGE_JS % page))
        except Exception:
            return False

    @staticmethod
    def _cards(doc):
        return {it.get("data-item-id"): it for it in doc.xpath(_SERP_CARDS) if it.get("data-item-id")} if doc is not None else {}

    def _load_page(self, page, base_url=None, pmin=None, pmax=None):
        """Страница выдачи: (заявлено сайтом, [(номер, данные для поисковиков или None, карточка или None)], сводка).
        Карточки — со страницы после загрузки и из ответа сервера: что есть хоть где-то, то и берётся."""
        res = self._get_search_html(self._page_url(page, base_url=base_url, pmin=pmin, pmax=pmax), page)
        dom_html, raw_html = res if isinstance(res, tuple) else (res, None)
        self._last_html = (dom_html, raw_html)
        doc = lxml.html.fromstring(dom_html)
        raw = lxml.html.fromstring(raw_html) if raw_html else None
        count = None
        for d in (doc, raw):
            if d is not None and count is None:
                count = to_int(_txt(next(iter(d.xpath('//*[@data-marker="page-title/count"]')), None)))
        cards, raw_cards = self._cards(doc), self._cards(raw)
        offers = {}
        for d in (raw, doc):
            for o in (ld_offers(d) if d is not None else None) or []:
                m = _LD_ID.search(urlsplit(o.get("url") or "").path)
                if m:
                    offers.setdefault(m.group(1), o)
        order = list(cards) + [sid for sid in raw_cards if sid not in cards] + [sid for sid in offers if sid not in cards and sid not in raw_cards]
        entries = [(sid, offers.get(sid), cards.get(sid) if sid in cards else raw_cards.get(sid)) for sid in order]
        return count, entries, {"dom": len(cards), "raw": len(raw_cards) if raw is not None else None}

    def listings(self):
        cats = self._category_urls()
        if len(cats) == 1 and cats[0][0] == "flat":
            yield from self._listings_for_url(cats[0][1], "flat")
            return
        limit = int(self.site.get("max_pages", 60))
        auto_pages = bool(self.site.get("auto_max_pages", True))
        if self.checkpoint.get("pass_finished"):
            prev_stats = dict(self.checkpoint.get("cat_stats") or {})
            prev_cks = {k: dict(v) for k, v in (self.checkpoint.get("cat_cks") or {}).items() if isinstance(v, dict)}
            prev_seen_all = list(self.checkpoint.get("seen_all") or ())
            keep_done = []
            keep_stats = {}
            keep_cks = {}
            resume_cks = {}
            for kind, _ in cats:
                st = prev_stats.get(kind)
                if not isinstance(st, dict):
                    continue
                pg_next = int(st.get("page") or 1)
                pgs = int(st.get("pages") or 1)
                lim = int(st.get("limit") or limit)
                decl = st.get("declared")
                found = int(st.get("found") or 0)
                is_complete = (
                    not st.get("truncated_by_cap")
                    and pg_next > pgs
                    and (decl is None or found > 0 or decl == 0)
                )
                if is_complete:
                    keep_done.append(kind)
                    keep_stats[kind] = dict(st)
                    if kind in prev_cks:
                        keep_cks[kind] = prev_cks[kind]
                elif (
                    not st.get("split_active")
                    and pg_next > 1
                    and pg_next <= pgs <= self.AVITO_HARD_PAGE_CAP
                    and (auto_pages or limit > lim)
                    and (kind in prev_cks or prev_seen_all)
                ):
                    if kind in prev_cks:
                        rck = dict(prev_cks[kind])
                        rck.pop("pass_finished", None)
                    else:
                        rck = {
                            "page": pg_next,
                            "pages": pgs,
                            "declared": decl,
                            "root_declared": decl,
                            "seen": list(prev_seen_all),
                            "last_limit": lim,
                            "auto_logged_lim": lim,
                        }
                    resume_cks[kind] = rck
            self.checkpoint.clear()
            if keep_done or resume_cks:
                self.checkpoint["done_categories"] = keep_done
                self.checkpoint["cat_stats"] = keep_stats
                self.checkpoint["cat_cks"] = {**keep_cks, **resume_cks}
                self.checkpoint["seen_all"] = prev_seen_all
                self.checkpoint["active_category"] = None
                self.checkpoint["cat_ck"] = {}
        done_cats = list(self.checkpoint.get("done_categories") or [])
        active_cat = self.checkpoint.get("active_category")
        cat_ck = dict(self.checkpoint.get("cat_ck") or {})
        cat_stats = dict(self.checkpoint.get("cat_stats") or {})
        cat_cks = {k: dict(v) for k, v in (self.checkpoint.get("cat_cks") or {}).items() if isinstance(v, dict)}
        seen_all = set(self.checkpoint.get("seen_all") or ())

        def _persist_multi(next_active, next_cat_ck):
            self.save_checkpoint(
                done_categories=list(done_cats),
                active_category=next_active,
                cat_ck=dict(next_cat_ck),
                cat_stats=dict(cat_stats),
                cat_cks={k: dict(v) for k, v in cat_cks.items()},
                seen_all=sorted(seen_all),
            )

        for kind, url in cats:
            if kind in done_cats:
                self.log(f"категория Авито: {kind} — уже собрана, пропускаю")
                continue
            if active_cat != kind:
                cat_ck = dict(cat_cks.get(kind) or {})
                active_cat = kind
                _persist_multi(active_cat, cat_ck)
            self.log(f"категория Авито: {kind}")
            res_holder = {}
            for item in self._listings_for_url(
                url,
                kind,
                use_checkpoint=True,
                external_seen=seen_all,
                ck_state=cat_ck,
                on_save=lambda st, k=kind: _persist_multi(k, st),
                defer_finish=True,
                result_out=res_holder,
            ):
                yield item
            cat_stats[kind] = dict(res_holder)
            cat_cks[kind] = dict(cat_ck)
            done_cats.append(kind)
            active_cat = None
            cat_ck = {}
            _persist_multi(None, {})

        # Информативный отчёт о покрытии по каждой категории
        incomplete_parts = []
        all_parts = []
        total_decl = 0
        has_decl = False
        has_limit_trunc = False
        max_lim = limit
        for kind, _ in cats:
            st = cat_stats.get(kind) or {}
            pg_next = int(st.get("page") or 1)
            pgs = int(st.get("pages") or 1)
            lim = int(st.get("limit") or limit)
            read = min(max(0, pg_next - 1), pgs)
            decl = st.get("declared")
            found = int(st.get("found") or 0)
            max_lim = max(max_lim, lim)
            if decl is not None:
                has_decl = True
                total_decl += int(decl)
            pct = round(100.0 * read / pgs) if pgs else 0
            part = f"{kind} {read}/{pgs} (~{pct}%)"
            all_parts.append(part)
            if pg_next <= pgs or st.get("truncated_by_cap"):
                incomplete_parts.append(part)
                if pgs > lim or st.get("truncated_by_cap"):
                    has_limit_trunc = True
            elif decl is None:
                incomplete_parts.append(f"{kind}: нет числа объявлений")
            elif found == 0 and decl > 0:
                incomplete_parts.append(f"{kind}: 0/{decl}")

        self.declared = total_decl if has_decl else None
        self.runlog.line(f"выдача по категориям: {', '.join(all_parts)}; собрано уникальных {len(seen_all)}")
        if incomplete_parts:
            self.complete = False
            self.incomplete_reason = (
                ", ".join(incomplete_parts)
                + (f" — увеличьте «Макс. страниц» (сейчас {max_lim}) для полного покрытия" if has_limit_trunc else "")
            )
            self.log(f"⚠ выдача неполная: {self.incomplete_reason} — снятие объявлений не проверяется")
        else:
            self.complete = True
            self.incomplete_reason = ""
        self.save_checkpoint(pass_finished=True, active_category="done")

    def _listings_for_url(self, base_url, default_pt="flat", use_checkpoint=True, external_seen=None,
                          ck_state=None, on_save=None, defer_finish=False, result_out=None):
        ck = ck_state if ck_state is not None else (self.checkpoint if use_checkpoint else {})
        limit = int(self.site.get("max_pages", 60))
        auto_pages = bool(self.site.get("auto_max_pages", True))
        if ck_state is None and use_checkpoint and ck.get("pass_finished"):
            prev_pg = int(ck.get("page", 1))
            prev_pgs = int(ck.get("pages", 1))
            prev_lim = int(ck.get("last_limit") or limit)
            can_cont_tail = (
                not ck.get("split_active")
                and prev_pg <= prev_pgs <= self.AVITO_HARD_PAGE_CAP
                and (auto_pages or limit > prev_lim)
            )
            if can_cont_tail:
                ck.pop("pass_finished", None)
            else:
                ck.clear()

        f = self.cfg["filters"]
        root_lo = f.get("price_min")
        root_hi = f.get("price_max")
        if "ranges" in ck and ck["ranges"]:
            ranges = [[r[0], r[1], int(r[2])] for r in ck["ranges"]]
        else:
            ranges = [[root_lo, root_hi, 0]]
        split_active = bool(ck.get("split_active", False))
        page = int(ck.get("page", 1))
        pages = int(ck.get("pages", 1))
        seen = set(ck.get("seen") or ())
        if external_seen is not None and not seen:
            seen = set()
        range_seen = set(ck.get("range_seen") or ())
        declared = ck.get("declared")
        root_declared = ck.get("root_declared", declared)
        done_ranges = int(ck.get("done_ranges", 0))
        truncated_by_cap = bool(ck.get("truncated_by_cap", False))
        total_steps_done = int(ck.get("total_steps_done", 0))
        eff_limit = max(limit, min(pages, self.AVITO_HARD_PAGE_CAP)) if (auto_pages and pages > limit) else limit
        auto_logged_lim = int(ck.get("auto_logged_lim", limit))
        prefix = self._region_prefix()

        def _save_cat(p_val, pgs_val, decl_val, seen_set, rngs=None, r_seen=None):
            if not use_checkpoint:
                return
            payload = dict(
                page=p_val,
                pages=pgs_val,
                declared=decl_val,
                root_declared=root_declared,
                seen=sorted(seen_set),
                range_seen=sorted(r_seen if r_seen is not None else range_seen),
                ranges=[list(r) for r in (rngs if rngs is not None else ranges)],
                split_active=split_active,
                done_ranges=done_ranges,
                truncated_by_cap=truncated_by_cap,
                total_steps_done=total_steps_done,
                last_limit=eff_limit,
                auto_logged_lim=auto_logged_lim,
            )
            if on_save is not None:
                ck.clear()
                ck.update(payload)
                ck["_steps"] = 1
                on_save(ck)
            else:
                self.save_checkpoint(**payload)

        def _call_load(pg, pmin, pmax):
            if split_active:
                return self._load_page(pg, base_url=base_url, pmin=pmin, pmax=pmax)
            return self._load_page(pg, base_url=base_url)

        if page > 1 and not split_active:
            show_lim = min(pages, eff_limit) if pages > 1 else eff_limit
            self.log(f"продолжение со страницы {page}" + (f" из {show_lim}" if pages > 1 else ""))
            self.progress(page=page - 1, pages=show_lim, total=declared)
        elif split_active and ranges:
            c_lo, c_hi, _ = ranges[0]
            self.log(f"продолжение Авито ({default_pt}, {c_lo if c_lo is not None else 0:,}–{c_hi if c_hi is not None else '∞'} ₽, стр. {page})".replace(",", " "))

        final_page = page
        final_pages = pages
        while ranges:
            cur_pmin, cur_pmax, cur_depth = ranges[0]
            cur_lim = self.AVITO_HARD_PAGE_CAP if (split_active and auto_pages) else eff_limit
            did_split = False
            rng_lbl = (
                f"[{cur_pmin if cur_pmin is not None else 0:,}–{cur_pmax if cur_pmax is not None else '∞'} ₽] ".replace(",", " ")
                if split_active else ""
            )
            while page <= pages and page <= cur_lim:
                count, entries, got = _call_load(page, cur_pmin, cur_pmax)
                stale_set = range_seen if split_active else seen
                stale = entries and all(sid in stale_set for sid, _, _ in entries)
                if count is None and not entries or (not entries and page < pages) or (stale and page < pages):
                    what = "без списка объявлений" if not entries else "с объявлениями прошлых страниц"
                    self.log(f"{rng_lbl}страница {page}/{pages} пришла {what} — повторяю")
                    self.snapshot_last(f"страница {page} {what}")
                    self.wait()
                    count, entries, got = _call_load(page, cur_pmin, cur_pmax)
                    stale = entries and all(sid in stale_set for sid, _, _ in entries)
                    if count is None and not entries or (not entries and page < pages) or (stale and page < pages):
                        self.snapshot_last(f"страница {page} {what} повторно")
                        raise IOError(f"страница {page} выдачи пришла {what} дважды — прогон неполный, снятие объявлений не выполняется")
                if count:
                    pages = max(1, math.ceil(count / PER_PAGE))
                    if not split_active:
                        declared = count
                        root_declared = count
                    elif root_declared is None:
                        root_declared = count

                # Автоподгонка лимита страниц и бисекция по цене при auto_max_pages=True
                if auto_pages and count:
                    if pages > self.AVITO_HARD_PAGE_CAP:
                        if page == 1:
                            lo_i = int(cur_pmin) if cur_pmin is not None else 0
                            hi_i = int(cur_pmax) if cur_pmax is not None else None
                            can_split = (
                                hi_i is not None
                                and lo_i < hi_i
                                and cur_depth < self.MAX_PRICE_SPLIT_DEPTH
                                and (hi_i - lo_i) >= self.MIN_PRICE_SPAN
                            )
                            if can_split:
                                mid = (lo_i + hi_i) // 2
                                if not split_active:
                                    root_declared = count
                                split_active = True
                                did_split = True
                                ranges = [[lo_i, mid, cur_depth + 1], [mid + 1, hi_i, cur_depth + 1]] + ranges[1:]
                                page = 1
                                pages = 1
                                range_seen = set()
                                self.log(
                                    f"Авито: выдача {default_pt} превышает потолок {self.AVITO_HARD_PAGE_CAP} стр. "
                                    f"({math.ceil(count / PER_PAGE)} стр., ~{count} шт.) — делю по цене на "
                                    f"{lo_i:,}–{mid:,} и {mid + 1:,}–{hi_i:,} ₽".replace(",", " ")
                                )
                                _save_cat(1, 1, root_declared, seen, rngs=ranges, r_seen=range_seen)
                                self.wait()
                                break
                            if hi_i is None and not split_active:
                                self.log(
                                    f"⚠ Авито: выдача {default_pt} превышает потолок {self.AVITO_HARD_PAGE_CAP} стр. "
                                    f"({pages} стр.) — укажите верхнюю границу цены для полного обхода через бисекцию"
                                )
                        cur_lim = self.AVITO_HARD_PAGE_CAP
                        eff_limit = self.AVITO_HARD_PAGE_CAP
                        auto_logged_lim = max(auto_logged_lim, self.AVITO_HARD_PAGE_CAP)
                    elif pages > cur_lim and pages <= self.AVITO_HARD_PAGE_CAP:
                        new_lim = min(pages, self.AVITO_HARD_PAGE_CAP)
                        if new_lim > auto_logged_lim:
                            self.log(f"Авито: автоподгонка лимита страниц для {default_pt}: {auto_logged_lim} → {new_lim} (покрытие 100%)")
                            auto_logged_lim = new_lim
                        cur_lim = new_lim
                        eff_limit = new_lim

                if page < pages and len(entries) < PER_PAGE and not self._sparse_saved:
                    self._sparse_saved = True
                    dom_html, raw_html = self._last_html
                    self.runlog.snapshot(dom_html, f"страница {page} — {len(entries)} из {PER_PAGE}, после загрузки")
                    if raw_html:
                        self.runlog.snapshot(raw_html, f"страница {page} — {len(entries)} из {PER_PAGE}, ответ сервера")
                page_seen = set(seen)
                batch = []
                for sid, offer, card in entries:
                    item = (self._from_list(card, prefix, default_pt=default_pt) if card is not None else None) or (self._from_ld(offer, prefix, default_pt=default_pt) if offer else None)
                    if item and offer and not item.get("price"):
                        item["price"] = to_int(offer.get("price"))
                    if item and item["source_id"] not in page_seen and (external_seen is None or item["source_id"] not in external_seen):
                        batch.append(item)
                    page_seen.add(sid)
                    range_seen.add(sid)
                total_steps_done += 1
                if split_active:
                    est_total = total_steps_done + max(0, min(pages, cur_lim) - page) + max(0, len(ranges) - 1) * 10
                    self.progress(page=total_steps_done, pages=max(total_steps_done, est_total), total=root_declared,
                                  note=f"окон: {len(ranges)}" if len(ranges) > 1 else "")
                else:
                    self.progress(page=page, pages=min(pages, cur_lim), total=count or declared)
                src = (f"в ответе сервера {got['raw']}, на странице {got['dom']}" if got["raw"] is not None
                       else f"карточек на странице {got['dom']}")
                self.log(f"{rng_lbl}страница {page}/{pages}: {len(entries)} объявлений ({src}), новых в прогоне {len(batch)}")
                yield from batch
                if external_seen is not None:
                    external_seen.update(page_seen)
                seen = page_seen
                if not entries:
                    page = pages + 1
                    _save_cat(page, pages, root_declared if split_active else declared, seen)
                    break
                page += 1
                _save_cat(page, pages, root_declared if split_active else declared, seen)
                if page <= pages and page <= cur_lim:
                    self.wait()

            if did_split:
                continue
            final_page, final_pages = page, pages
            if page <= pages:
                truncated_by_cap = True
            done_ranges += 1
            ranges.pop(0)
            if ranges:
                page = 1
                pages = 1
                range_seen = set()
                _save_cat(1, 1, root_declared if split_active else declared, seen, rngs=ranges, r_seen=range_seen)
                self.wait()

        final_decl = root_declared if split_active else declared
        if split_active:
            final_limit = self.AVITO_HARD_PAGE_CAP
            if truncated_by_cap:
                final_pages = max(1, total_steps_done + 1)
                final_page = total_steps_done + 1
            else:
                final_pages = max(1, total_steps_done)
                final_page = final_pages + 1
        else:
            final_limit = eff_limit

        if result_out is not None:
            result_out.update(
                page=final_page, pages=final_pages, limit=final_limit,
                found=len(seen), declared=final_decl,
                truncated_by_cap=truncated_by_cap, split_active=split_active,
            )
        if not defer_finish and use_checkpoint:
            self.finish(final_page, final_pages, final_limit, len(seen), final_decl)
            ck["pass_finished"] = True

    def _is_closed_stub(self, doc, html, url):
        """Заглушка удалённого/закрытого объявления Авито (HTTP 200 без item-view/item-id и без closedItem)."""
        if not html or doc is None or self.is_blocked(html, url) or self.is_ip_banned(html, url):
            return False
        if (doc.xpath('//*[@data-marker="item-view/item-id"]')
                or doc.xpath('//*[@data-marker="page-title/count"]')
                or doc.xpath('//*[@data-marker="item"]')):
            return False
        title_txt = re.sub(r"[\s\xa0]+", " ", rules.fix_homoglyphs(" ".join(_txt(t) for t in doc.xpath("//title")))).strip().lower()
        if not any(t in title_txt for t in _CLOSED_STUB_TITLES):
            return False
        body_els = doc.xpath("//h1 | //h2 | //p | //*[@data-marker='error-page']")
        body_raw = " ".join(_txt(el) for el in body_els) if body_els else _txt(doc)
        body_txt = re.sub(r"[\s\xa0]+", " ", rules.fix_homoglyphs(body_raw)).strip().lower()
        return any(p in body_txt for p in _CLOSED_STUB_PHRASES)

    def _unknown_verify(self, html, sid):
        if html and not self._verify_snapped:
            self._verify_snapped = True
            self.runlog.snapshot(html, f"проверка объявления {sid} — страница не распознана")
        self._verify_unknown += 1
        if self._verify_unknown >= VERIFY_UNKNOWN_LIMIT:
            raise Blocked(f"Авито: {self._verify_unknown} страницы объявлений подряд без данных карточки — проверка остановлена")
        return None, None, None

    def verify(self, row):
        """Страница объявления. Снято — только по явному признаку: closedItem=true на странице,
        заглушка 404 («Объявление не посмотреть» / «Объявление закрыто»), HTTP 404/410
        или редирект со страницы объявления в каталог (объявления с таким номером больше нет)."""
        sid = str(row["source_id"])

        def via_http():
            r = self.http.get(row["url"], quiet_statuses=(404, 410))
            return r.text, str(r.url), getattr(r, "status_code", 200)

        def via_browser(b):
            html = b.open_tab(None, row["url"])  # новая вкладка: выдача в первой остаётся открытой
            return html, b.last_url, b.last_status

        try:
            html, url, status = self._fetch_once(via_http, via_browser)
        except (Blocked, IpBanned):
            raise
        except IOError as e:
            if "HTTP 404" in str(e) or "HTTP 410" in str(e):
                self._verify_unknown = 0
                return "removed", "на Авито страница объявления не найдена (404)", None
            return None, None, None
        except Exception:
            return None, None, None
        if status in (404, 410):
            self._verify_unknown = 0
            return "removed", f"на Авито страница объявления не найдена ({status})", None
        doc = lxml.html.fromstring(html)
        if sid not in url:
            # Сайт увёл со страницы объявления: в каталог — объявления больше нет; куда-то ещё — неизвестно
            if doc.xpath('//*[@data-marker="page-title/count"]') or doc.xpath('//*[@data-marker="item"]'):
                self._verify_unknown = 0
                return "removed", "на Авито объявления больше нет: ссылка ведёт в каталог", None
            if self._is_closed_stub(doc, html, url):
                self._verify_unknown = 0
                return "removed", "на Авито объявление закрыто или удалено (страница 404)", None
            return self._unknown_verify(html, sid)
        id_el = doc.xpath('//*[@data-marker="item-view/item-id"]')
        m = _CLOSED.search(html)
        if not id_el or sid not in _txt(id_el[0]) or not m:
            if not id_el and self._is_closed_stub(doc, html, url):
                self._verify_unknown = 0
                return "removed", "на Авито объявление закрыто или удалено (страница 404)", None
            return self._unknown_verify(html, sid)  # не распознана страница объявления — статус неизвестен
        self._verify_unknown = 0
        if m.group(1) == "true":
            return "removed", "на Авито объявление закрыто (снято с публикации)", None
        price = to_int(re.sub(r"\D", "", _txt(next(iter(doc.xpath('//*[@data-marker="item-view/item-price"]')), None))))
        return "active", "на Авито объявление открыто, но не попало в поиск (цена или параметры вне фильтра)", price

    def _from_list(self, it, prefix, default_pt="flat"):
        a = next(iter(it.xpath('.//a[@data-marker="item-title"]')), None)
        if a is None:
            return None
        href = a.get("href", "")
        if not href.startswith(prefix):  # блок «объявления в соседних городах»
            return None
        title = _txt(a)
        t = parse_title(title)
        pt = t.get("property_type") or default_pt
        if pt == "flat" and default_pt != "flat":
            pt = default_pt
        price = to_int(next(iter(it.xpath('.//meta[@itemprop="price"]/@content')), None))
        area = t.get("area")
        paras = [_txt(p) for p in it.xpath(".//p")]
        desc = max(paras, key=len) if paras else ""
        img = _photo_from_list(it)
        address = _clean_address(_txt(next(iter(it.xpath('.//*[@data-marker="item-address"]')), None)))
        return {
            "source": self.name,
            "source_id": it.get("data-item-id"),
            "url": BASE + href.split("?")[0],
            "title": rules.fix_homoglyphs(title),
            "price": price,
            "price_m2": round(price / area) if price and area else None,
            "rooms": t.get("rooms"),
            "area": area,
            "plot_area": t.get("plot_area"),
            "property_type": pt,
            "floor": t.get("floor"),
            "floors": t.get("floors"),
            "address": address,
            "is_share": t["is_share"],
            "is_apartments": bool(t["is_apartments"]),
            "is_apartments_studio": t["is_apartments"] and t.get("rooms") == 0,
            "renovation": rules.renovation_from_text(desc),
            "description": rules.fix_homoglyphs(desc),
            "photo": img,
            "fetch_mode": self.last_mode,
            "raw": {"apartments": t["is_apartments"]},
        }

    def _from_ld(self, offer, prefix, default_pt="flat"):
        """Объявление из данных для поисковиков, когда карточку браузер не дорисовал: название, цена, фото.
        Адрес и описание берутся из базы, если объявление уже было, иначе — со страницы объявления (enrich)."""
        path = urlsplit(offer.get("url") or "").path
        m = _LD_ID.search(path)
        if not m or not path.startswith(prefix):
            return None
        title = rules.fix_homoglyphs((offer.get("name") or "").replace("\xa0", " "))
        t = parse_title(title)
        pt = t.get("property_type") or default_pt
        if pt == "flat" and default_pt != "flat":
            pt = default_pt
        price, area = to_int(offer.get("price")), t.get("area")
        img = offer.get("image")
        return {
            "source": self.name,
            "source_id": m.group(1),
            "url": BASE + path,
            "title": title,
            "price": price,
            "price_m2": round(price / area) if price and area else None,
            "rooms": t.get("rooms"),
            "area": area,
            "plot_area": t.get("plot_area"),
            "property_type": pt,
            "floor": t.get("floor"),
            "floors": t.get("floors"),
            "address": None,
            "is_share": t["is_share"],
            "is_apartments": bool(t["is_apartments"]),
            "is_apartments_studio": t["is_apartments"] and t.get("rooms") == 0,
            "renovation": None,
            "description": None,
            "photo": img if isinstance(img, str) and img.startswith("http") else None,
            "fetch_mode": self.last_mode,
            "raw": {"apartments": t["is_apartments"], "from": "schema.org"},
            # чего нет в данных для поисковиков — оставить из базы
            "_keep": ("address", "description", "renovation", "renovation_raw", "photo"),
        }

    def enrich(self, item):
        """Страница объявления: координаты, параметры квартиры и дома, полное описание."""
        html = self._get_item_html(item)
        doc = lxml.html.fromstring(html)
        m = doc.xpath("//*[@data-map-lat]")
        if m:
            item["lat"] = to_float(m[0].get("data-map-lat"))
            item["lon"] = to_float(m[0].get("data-map-lon"))
        params = {}
        for li in doc.xpath('//*[starts-with(@data-marker, "item-view/")]//li | //*[contains(@class, "params")]//li'):
            t = _txt(li)
            if ":" in t:
                k, v = t.split(":", 1)
                params.setdefault(k.strip().lower(), v.strip())
        raw_reno = params.get("ремонт") or params.get("отделка")
        if raw_reno:
            item["renovation_raw"] = raw_reno
            item["renovation"] = RENOVATION.get(raw_reno.lower()) or rules.renovation_from_text(raw_reno)
        item["living_area"] = to_float((params.get("жилая площадь") or "").replace("м²", ""))
        item["kitchen_area"] = to_float((params.get("площадь кухни") or "").replace("м²", ""))
        if not item.get("area") and params.get("площадь дома"):
            item["area"] = to_float(params["площадь дома"].replace("м²", ""))
        if params.get("площадь участка"):
            raw_pa = params["площадь участка"].lower()
            pv = to_float(re.sub(r"[^\d,\.]", "", raw_pa))
            if pv is not None:
                item["plot_area"] = round(pv * 100.0, 2) if "га" in raw_pa else pv
        item["building_type"] = params.get("тип дома") or params.get("материал стен")
        item["build_year"] = to_int(params.get("год постройки"))
        item["floors"] = to_int(params.get("этажей в доме")) or item.get("floors")
        if item.get("rooms") is None and params.get("количество комнат"):
            item["rooms"] = to_int(params["количество комнат"])
        if params.get("способ продажи"):
            item.setdefault("raw", {})["sale_method"] = params["способ продажи"]
        addr = doc.xpath('//h2[normalize-space(.)="Расположение"]/following::span[normalize-space(.)][1]')
        if addr and _txt(addr[0]):
            item["address"] = _clean_address(_txt(addr[0]))
        desc = doc.xpath('//*[@data-marker="item-view/item-description"]')
        if desc:
            item["description"] = rules.fix_homoglyphs(_txt(desc[0]))
            if not item.get("renovation"):
                item["renovation"] = rules.renovation_from_text(item["description"])
        if not item.get("photo"):
            og = doc.xpath('//meta[@property="og:image"]/@content')
            if og and og[0].startswith("http"):
                item["photo"] = og[0]
        date = doc.xpath('//*[@data-marker="item-view/item-date"]')
        if date:
            item.setdefault("raw", {})["date_text"] = _txt(date[0]).strip(" ·")
        item["details_fetched"] = 1
        item["fetch_mode"] = self.last_mode
        return item

"""ЦИАН: JSON API поиска (HTTP) или состояние страницы выдачи (браузер)."""
import json
import logging
import math
import re
import sqlite3
import statistics
import time
from datetime import datetime
from urllib.parse import urlencode

from .. import db, geo, net, rules
from ..net import Blocked, IpBanned
from .base import Scraper, to_float, to_int, ts_to_iso

log = logging.getLogger("realtywatch")

API = "https://api.cian.ru/search-offers/v2/search-offers-desktop/"
PAGE_SIZE = 28
HTTP_BLOCK_TTL = 12 * 3600  # сколько не повторять заведомо заблокированный HTTP-поиск в режиме auto
REPAIR_TTL = 24 * 3600      # как часто обновлять виды ремонта для всей выдачи (полный проход 1..4)
IN_MAIN_VER = "1"           # версия разметки raw.in_main в meta.cian_in_main_ver после полного сбора

DECORATION = {"without": "none", "rough": "none", "preFine": "none", "fine": "finish"}
# Вид ремонта из раздела «О квартире». В выдаче поиска ЦИАН его нет (проверено на ответе API 11 ноября 2026:
# ни repairType, ни другого поля о ремонте), зато поиск умеет по нему фильтровать. Поэтому вид ремонта
# узнаётся отдельными выдачами «только без ремонта», «только косметический» и т. д.: всё, что пришло
# в такой выдаче, этот вид ремонта и имеет. Код фильтра ЦИАН → (код программы, как написано на сайте).
# Код 1 = «без ремонта» проверен: в этой выдаче была квартира 336007473, у которой на сайте «Без ремонта».
REPAIR = {1: ("none", "без ремонта"), 2: ("cosmetic", "косметический"),
          3: ("euro", "евроремонт"), 4: ("design", "дизайнерский")}
# Порядок выдачи. Без явной сортировки ЦИАН ранжирует объявления моделью и между запросами страниц
# переставляет их: одни приходят дважды, другие ни разу (11 ноября: заявлено 418, собрано 371).
# По цене порядок для всех страниц один и тот же.
SORT = "price_object_order"
# Коды типов загородной недвижимости ЦИАН (suburbansale / object_type)
SUBURBAN_OBJECT_TYPES = {"house": 1, "dacha": 2, "land": 3, "townhouse": 4}
_CATEGORY_TO_PT = {
    "flatSale": "flat",
    "newBuildingFlatSale": "flat",
    "flatShareSale": "flat",
    "houseSale": "house",
    "cottageSale": "house",
    "houseShareSale": "house",
    "townhouseSale": "townhouse",
    "dachaSale": "dacha",
    "landSale": "land",
}
# Статусы страницы объявления, которые однозначно означают «не в продаже»
STATUS = {"deactivated": "снято с публикации", "removed": "удалено", "draft": "черновик", "blocked": "заблокировано",
          "refused": "отклонено модерацией", "sold": "продано"}
# Временные статусы: объявление может вернуться — это не снятие
STATUS_PENDING = {"moderate", "onModeration"}

_CONFIG_RE = re.compile(
    r"_cianConfig\[(['\"])(?P<key>[^'\"]+)\1\]"
    r"(?:\s*=\s*\(?\s*(?:window\.)?_cianConfig\[[^\]]+\]\s*\|\|\s*\[\]\s*\)?)?"
    r"\s*(?:\.concat\s*\(|=\s*)"
)


def _find_results(obj, depth=0):
    """Ищет словарь results со списком объявлений offers в состоянии страницы ЦИАН."""
    if depth > 4:
        return None
    if isinstance(obj, dict):
        res = obj.get("results")
        if isinstance(res, dict) and isinstance(res.get("offers"), list):
            return res
        for v in obj.values():
            hit = _find_results(v, depth + 1)
            if hit is not None:
                return hit
    elif isinstance(obj, list):
        for item in obj:
            hit = _find_results(item, depth + 1)
            if hit is not None:
                return hit
    return None


def _decode_config_arg(html, pos, dec):
    n = len(html)
    while pos < n and html[pos].isspace():
        pos += 1
    if html.startswith(("[", "{"), pos):
        data, _ = dec.raw_decode(html, pos)
        return data
    if html.startswith("JSON.parse(", pos):
        p2 = pos + len("JSON.parse(")
        while p2 < n and html[p2].isspace():
            p2 += 1
        if p2 < n and html[p2] == '"':
            raw_str, _ = dec.raw_decode(html, p2)
            return json.loads(raw_str)
    return None


def parse_state(html):
    """Извлекает offers / total / aggregated из HTML страницы поиска ЦИАН или None."""
    if not html:
        return None
    dec = json.JSONDecoder()
    hits = []
    for m in _CONFIG_RE.finditer(html):
        try:
            data = _decode_config_arg(html, m.end(), dec)
        except Exception:
            continue
        res = _find_results(data) if data is not None else None
        if res is not None:
            prio = 0 if m.group("key") == "frontend-serp" else 1
            hits.append((prio, res))
    if not hits:
        nm = re.search(r'<script[^>]+id=["\']__NEXT_DATA__["\'][^>]*>(.*?)</script>', html, re.I | re.S)
        if nm:
            try:
                res = _find_results(json.loads(nm.group(1)))
                if res is not None:
                    hits.append((2, res))
            except Exception:
                pass
    if not hits:
        for m in re.finditer(r'"results"\s*:\s*\{', html):
            try:
                res, _ = dec.raw_decode(html, m.end() - 1)
            except Exception:
                continue
            if isinstance(res, dict) and isinstance(res.get("offers"), list):
                hits.append((3, res))
                break
    if not hits:
        return None
    hits.sort(key=lambda h: (h[0], not bool(h[1].get("offers")),
                             "totalOffers" not in h[1] and "aggregatedOffers" not in h[1]))
    res = hits[0][1]
    return {"offers": res["offers"], "total": res.get("totalOffers"), "aggregated": res.get("aggregatedOffers")}


_JS_STATE = """() => {
  const cfg = window._cianConfig;
  if (!cfg) return null;
  const findResults = (obj, depth = 0) => {
    if (!obj || typeof obj !== 'object' || depth > 4) return null;
    if (obj.results && Array.isArray(obj.results.offers)) return obj.results;
    for (const v of (Array.isArray(obj) ? obj : Object.values(obj))) {
      const hit = findResults(v, depth + 1);
      if (hit) return hit;
    }
    return null;
  };
  const bundles = cfg['frontend-serp'] ? [cfg['frontend-serp'], ...Object.values(cfg)] : Object.values(cfg);
  for (const b of bundles) {
    const res = findResults(b);
    if (res) return {offers: res.offers, total: res.totalOffers, aggregated: res.aggregatedOffers};
  }
  return null;
}"""


_OFFER_STATUS_RE = re.compile(r'"offer"\s*:\s*\{[^{}]*?"status"\s*:\s*"(\w+)"')
_ARCHIVED_RE = re.compile(r'"isArchived"\s*:\s*true')
_OFFER_PRICE_RE = re.compile(r'"bargainTerms"\s*:\s*\{[^{}]*?"price"\s*:\s*(\d+)[^{}]*?"currency"\s*:\s*"rur"')

_JS_OFFER_STATE = """() => {
  const cfg = window._cianConfig;
  if (!cfg) return null;
  const findOffer = (obj, depth = 0) => {
    if (!obj || typeof obj !== 'object' || depth > 5) return null;
    if (obj.offer && typeof obj.offer === 'object' && typeof obj.offer.status === 'string') return JSON.stringify({offer: obj.offer});
    for (const v of (Array.isArray(obj) ? obj : Object.values(obj))) {
      const hit = findOffer(v, depth + 1);
      if (hit) return hit;
    }
    return null;
  };
  return findOffer(cfg);
}"""


class Cian(Scraper):
    name = "cian"
    label = "ЦИАН"
    # В основной выдаче ЦИАН постранично схлопывает часть дублей от разных агентов: на 28 слотов
    # приходится 22–27 карточек, поэтому за все страницы набирается ~88–90% от aggregatedOffers
    MIN_COVERAGE = 0.85

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self._api_blocked = False
        self._known_extra_ids = set()
        self._active_region = None

    def is_blocked(self, html, url):
        u = (url or "").lower()
        if "captcha" in u or "/xpvnsulc/" in u:
            return True
        head = (html or "")[:16000]
        m = re.search(r"<title[^>]*>(.*?)</title>", head, re.I | re.S)
        if m and ("captcha" in m.group(1).lower() or "вы не робот" in m.group(1).lower()):
            return True
        return ('id="form_captcha"' in head or 'id="captcha-container"' in head
                or 'id="id_captcha_frame_div"' in head or "<js-challenge-loader" in head)

    def is_ip_banned(self, html, url):
        head = (html or "")[:8000]
        return 'id="REQUEST-IP"' in head and "Forbidden" in head

    def is_ready(self, html, url):
        if not html or self.is_blocked(html, url):
            return False
        if parse_state(html) is not None or _OFFER_STATUS_RE.search(html) is not None:
            return True
        return "/sale/" in (url or "") and ("Страница не найдена" in html or "Объявление удалено" in html)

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

    def _regions_list(self):
        regs = []
        raw = self.site.get("regions")
        if isinstance(raw, list) and raw:
            for x in raw:
                if x is not None and str(x).strip().isdigit() and int(x) > 0:
                    regs.append(int(x))
        if not regs:
            r = self.site.get("region")
            if r is not None and str(r).strip().isdigit() and int(r) > 0:
                regs.append(int(r))
        if not regs:
            raise ValueError(
                "ЦИАН: не задан region (ID региона) в настройках сессии — "
                "откройте «Управление сессией → 3. Источники» и нажмите «Автоопределить по зонам»."
            )
        return list(dict.fromkeys(regs))

    def _effective_regions(self, region_id=None):
        if region_id is not None:
            return [int(region_id)]
        if self._active_region is not None:
            return [int(self._active_region)]
        return self._regions_list()

    def _json_query(self, page, repair=None, kind="flat", object_types=None, region_id=None):
        f = self.cfg["filters"]
        regs = self._effective_regions(region_id)
        bb = self._normalized_bbox()
        if kind == "suburban":
            q = {
                "_type": "suburbansale",
                "engine_version": {"type": "term", "value": 2},
                "region": {"type": "terms", "value": regs},
                "currency": {"type": "term", "value": 2},
                "page": {"type": "term", "value": page},
                "sort": {"type": "term", "value": SORT},
            }
            if bb is not None:
                q["bbox"] = {"type": "term", "value": [[round(bb[2], 6), round(bb[0], 6)], [round(bb[3], 6), round(bb[1], 6)]]}
            if object_types:
                q["object_type"] = {"type": "terms", "value": list(object_types)}
            pr_rng = {}
            if f.get("price_min") is not None:
                pr_rng["gte"] = f["price_min"]
            if f.get("price_max") is not None:
                pr_rng["lte"] = f["price_max"]
            if pr_rng:
                q["price"] = {"type": "range", "value": pr_rng}
            if object_types != [SUBURBAN_OBJECT_TYPES["land"]]:
                ar_rng = {}
                if f.get("area_min") is not None:
                    ar_rng["gte"] = f["area_min"]
                if f.get("area_max") is not None:
                    ar_rng["lte"] = f["area_max"]
                if ar_rng:
                    q["total_area"] = {"type": "range", "value": ar_rng}
            st_rng = {}
            if f.get("plot_area_min") is not None:
                st_rng["gte"] = f["plot_area_min"]
            if f.get("plot_area_max") is not None:
                st_rng["lte"] = f["plot_area_max"]
            if st_rng:
                q["site_area"] = {"type": "range", "value": st_rng}
            return q

        q = {
            "_type": "flatsale",
            "engine_version": {"type": "term", "value": 2},
            "region": {"type": "terms", "value": regs},
            "currency": {"type": "term", "value": 2},
            "page": {"type": "term", "value": page},
            "sort": {"type": "term", "value": SORT},
        }
        if bb is not None:
            q["bbox"] = {"type": "term", "value": [[round(bb[2], 6), round(bb[0], 6)], [round(bb[3], 6), round(bb[1], 6)]]}
        pr_rng = {}
        if f.get("price_min") is not None:
            pr_rng["gte"] = f["price_min"]
        if f.get("price_max") is not None:
            pr_rng["lte"] = f["price_max"]
        if pr_rng:
            q["price"] = {"type": "range", "value": pr_rng}
        if f.get("rooms"):
            q["room"] = {"type": "terms", "value": list(f["rooms"])}
        ar_rng = {}
        if f.get("area_min") is not None:
            ar_rng["gte"] = f["area_min"]
        if f.get("area_max") is not None:
            ar_rng["lte"] = f["area_max"]
        if ar_rng:
            q["total_area"] = {"type": "range", "value": ar_rng}
        fl_rng = {}
        if f.get("floor_min") is not None and f["floor_min"] > 0:
            fl_rng["gte"] = f["floor_min"]
        if f.get("floor_max") is not None and f["floor_max"] > 0:
            fl_rng["lte"] = f["floor_max"]
        if fl_rng:
            q["floor"] = {"type": "range", "value": fl_rng}
        if f.get("exclude_apartments"):
            # Живая проверка api.cian.ru: only_flat=true отрезает апартаменты и сохраняет квартиры с isApartments=null
            q["only_flat"] = {"type": "term", "value": True}
        if repair:
            q["repair"] = {"type": "terms", "value": [repair]}
        # Основная выдача идёт без фильтра по ремонту: иначе пропали бы квартиры, где вид ремонта не указан.
        # Раньше здесь стоял постоянный фильтр repair [1, 2, 3] в расчёте на «косметический, евро,
        # дизайнерский», а код 1 оказался «без ремонта», дизайнерский (4) же не запрашивался вовсе.
        return q

    def _page_host(self):
        host = str(self.site.get("host") or "").strip()
        if host:
            return host
        return "krym.cian.ru" if self.site.get("region") == 184739 else "www.cian.ru"

    def _page_url(self, page, repair=None, kind="flat", object_types=None, region_id=None):
        f = self.cfg["filters"]
        regs = self._effective_regions(region_id)
        bb = self._normalized_bbox()
        if kind == "suburban":
            p = [("deal_type", "sale"), ("engine_version", 2), ("offer_type", "suburban"), *[("region", r) for r in regs]]
            if bb is not None:
                p.append(("bbox", f"{bb[0]:.6f},{bb[2]:.6f},{bb[1]:.6f},{bb[3]:.6f}"))
            for idx, ot in enumerate(object_types or []):
                p.append((f"object_type[{idx}]", ot))
            if f.get("price_min") is not None:
                p.append(("minprice", f["price_min"]))
            if f.get("price_max") is not None:
                p.append(("maxprice", f["price_max"]))
            if object_types != [SUBURBAN_OBJECT_TYPES["land"]]:
                if f.get("area_min") is not None:
                    p.append(("mintarea", f["area_min"]))
                if f.get("area_max") is not None:
                    p.append(("maxtarea", f["area_max"]))
            if f.get("plot_area_min") is not None:
                p.append(("minsite", f["plot_area_min"]))
            if f.get("plot_area_max") is not None:
                p.append(("maxsite", f["plot_area_max"]))
            p.append(("sort", SORT))
            if page > 1:
                p.append(("p", page))
            return f"https://{self._page_host()}/cat.php?" + urlencode(p)

        p = [("deal_type", "sale"), ("engine_version", 2), ("offer_type", "flat"), *[("region", r) for r in regs]]
        if bb is not None:
            p.append(("bbox", f"{bb[0]:.6f},{bb[2]:.6f},{bb[1]:.6f},{bb[3]:.6f}"))
        if f.get("price_min") is not None:
            p.append(("minprice", f["price_min"]))
        if f.get("price_max") is not None:
            p.append(("maxprice", f["price_max"]))
        if f.get("area_min") is not None:
            p.append(("mintarea", f["area_min"]))
        if f.get("area_max") is not None:
            p.append(("maxtarea", f["area_max"]))
        if f.get("rooms"):
            p += [(f"room{r}", 1) for r in f["rooms"]]
        if f.get("floor_min") is not None and f["floor_min"] > 0:
            p.append(("minfloor", f["floor_min"]))
        if f.get("floor_max") is not None and f["floor_max"] > 0:
            p.append(("maxfloor", f["floor_max"]))
        if f.get("exclude_apartments"):
            p.append(("only_flat", 1))
        p.append(("sort", SORT))
        if repair:
            p.append(("repair[0]", repair))
        if page > 1:
            p.append(("p", page))
        return f"https://{self._page_host()}/cat.php?" + urlencode(p)

    def _load(self, page, repair=None, kind="flat", object_types=None):
        url = self._page_url(page, repair) if kind == "flat" else self._page_url(page, repair, kind=kind, object_types=object_types)
        ref = f"https://{self._page_host()}/"

        def via_http():
            if not self._api_blocked:
                try:
                    jq = self._json_query(page, repair) if kind == "flat" else self._json_query(page, repair, kind=kind, object_types=object_types)
                    r = self.http.post(API, json={"jsonQuery": jq},
                                       headers={"Origin": "https://www.cian.ru", "Referer": "https://www.cian.ru/"})
                    d = r.json().get("data") or {}
                    if "offersSerialized" not in d:
                        if self.mode == "http":
                            self.snapshot_last("нет списка в ответе API")
                        raise Blocked("ЦИАН: в ответе API нет списка объявлений")
                    self._clear_http_blocked()
                    # aggregatedCount — уникальные объекты (offerCount включает дубли от разных агентов)
                    return d["offersSerialized"], d["aggregatedCount"] if "aggregatedCount" in d else d["offerCount"]
                except Blocked as e:
                    self._api_blocked = True
                    self.log(f"API поиска ЦИАН заблокирован ({e}) — пробую страницу поиска по HTTP")
            try:
                r = self.http.get(url, headers={"Referer": ref})
            except Blocked:
                if self.mode == "auto":
                    self._mark_http_blocked()
                raise
            st = parse_state(r.text)
            if not st:
                if self.mode == "http":
                    self.snapshot_last("нет состояния страницы (HTTP)")
                else:
                    self._mark_http_blocked()
                raise Blocked(f"ЦИАН: страница поиска по HTTP без состояния ({len(r.text)} Б)")
            self._clear_http_blocked()
            agg, tot = st.get("aggregated"), st.get("total")
            return st["offers"], agg if agg is not None else tot

        def via_browser(b):
            for attempt in range(2):
                html = b.goto(url)
                st = b.evaluate(_JS_STATE)
                if not st:
                    st = parse_state(b.raw_html()) or parse_state(html)
                if not st and hasattr(b, "_wait_js"):
                    if b._wait_js("() => !!(window._cianConfig && Object.keys(window._cianConfig).length)", 8):
                        cur = b.content() if hasattr(b, "content") else html
                        st = b.evaluate(_JS_STATE) or parse_state(b.raw_html()) or parse_state(cur)
                if st:
                    agg, tot = st.get("aggregated"), st.get("total")
                    return st["offers"], agg if agg is not None else tot
                if attempt == 0:
                    self.log("страница ЦИАН пришла без данных выдачи — повторяю загрузку")
                    self.wait()
            self.snapshot_last("нет состояния страницы")
            raise IOError("ЦИАН: не найдено состояние страницы")

        return self.fetch(via_http, via_browser)

    def _pages(self, repair, label, first, start_page=1):
        """Все страницы одной выдачи по очереди: (страница, всего страниц, заявлено сайтом, объявления).
        first — уже загруженная первая страница (объявления, заявлено сайтом). После последней страницы
        в self.last_pages — (следующая страница, всего страниц, ограничение) для finish()."""
        page, limit = max(1, int(start_page)), self.site.get("max_pages", 80)
        offers, total = first
        pages = self._count(total)
        if page > pages or page > limit:
            self.last_pages = (page, pages, limit)
            return
        while True:
            if page > 1:
                offers, total = self._load(page, repair)
                pages = self._count(total)
            if not offers and page < pages:
                self.log(f"{label}страница {page}/{pages} пустая — повторяю")
                self.wait()
                offers, total = self._load(page, repair)
                if not offers:
                    self.empty_page(page, pages)
            self.log(f"{label}страница {page}/{pages}: {len(offers)} объявлений")
            self.step()
            yield page, pages, total, offers
            page += 1
            if page > pages or page > limit:
                break
            self.wait()
        self.last_pages = (page, pages, limit)

    @staticmethod
    def _count(total):
        return max(1, math.ceil((total or 0) / PAGE_SIZE))

    def step(self):
        """Одна прочитанная страница — шаг общего прогресса по всем выдачам сбора."""
        self.done += 1
        self.progress(page=min(self.done, self.planned), pages=self.planned, total=self.declared_main)

    def _http_state_file(self):
        return net.PROFILES / self.name / "http_state.json"

    def _http_recently_blocked(self):
        try:
            d = json.loads(self._http_state_file().read_text(encoding="utf-8"))
            return (time.time() - float(d.get("blocked_at", 0))) < HTTP_BLOCK_TTL
        except (OSError, ValueError, TypeError):
            return False

    def _mark_http_blocked(self):
        try:
            p = self._http_state_file()
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps({"blocked_at": time.time()}), encoding="utf-8")
        except OSError:
            pass

    def _clear_http_blocked(self):
        try:
            self._http_state_file().unlink(missing_ok=True)
        except OSError:
            pass

    def _known_repairs(self):
        """Виды ремонта из базы, если полное обновление проходило недавно (< REPAIR_TTL), иначе None."""
        try:
            con = db.connect()
        except sqlite3.Error:
            return None
        try:
            ver_row = con.execute("SELECT value FROM meta WHERE key='cian_in_main_ver'").fetchone()
            if not ver_row or ver_row["value"] != IN_MAIN_VER:
                return None  # разметка in_main ещё не завершена успешным полным сбором
            row = con.execute("SELECT value FROM meta WHERE key='cian_repairs_ts'").fetchone()
            ts = None
            if row:
                try:
                    ts = float(row["value"])
                except (TypeError, ValueError):
                    ts = None
            known = {}
            extra_ids = set()
            for r in con.execute("SELECT source_id, active, raw FROM listings WHERE source='cian'"):
                try:
                    raw = json.loads(r["raw"]) if r["raw"] else None
                except (TypeError, ValueError):
                    raw = None
                # Отдельные active-строки без "repair"/"in_main" (например, ушедшие с поиска или за границу
                # цены, которые verify() оставляет active=1 без upsert) не должны блокировать ускоренный режим
                if isinstance(raw, dict) and "repair" in raw:
                    sid = str(r["source_id"])
                    known[sid] = raw["repair"]
                    if r["active"] and raw.get("in_main") is False:
                        extra_ids.add(sid)
            if ts is None and any(v in REPAIR for v in known.values()):
                last = con.execute("SELECT finished FROM runs WHERE source='cian' AND status='done' ORDER BY id DESC LIMIT 1").fetchone()
                if last and last["finished"]:
                    try:
                        ts = datetime.fromisoformat(last["finished"]).timestamp()
                    except ValueError:
                        ts = None
            if not known or ts is None or (time.time() - ts) >= REPAIR_TTL:
                return None
            self._known_extra_ids = extra_ids
            return known
        except sqlite3.Error:
            return None
        finally:
            con.close()

    def _save_repairs_ts(self):
        con = None
        try:
            con = db.connect()

            def _write():
                con.execute("INSERT OR REPLACE INTO meta VALUES('cian_repairs_ts', ?)", (str(time.time()),))
                con.execute("INSERT OR REPLACE INTO meta VALUES('cian_in_main_ver', ?)", (IN_MAIN_VER,))
                con.commit()

            db.retry_locked(con, _write)
        except sqlite3.Error as e:
            log.warning("ЦИАН: не удалось сохранить cian_repairs_ts в meta: %s", e)
            if con is not None:
                try:
                    con.rollback()
                except sqlite3.Error:
                    pass
        finally:
            if con is not None:
                con.close()

    def _check_geo_sanity(self, coord_samples, regs):
        """После сбора проверяет, не ушли ли все объявления далеко от зоны поиска (признак неверного region ID)."""
        if len(coord_samples) < 10:
            return
        reg = self.cfg.get("region") or {}
        rb_c = geo.resolve_boundary(reg.get("zone_c"))
        if rb_c and rb_c.get("mode") == "polygon" and rb_c.get("bbox"):
            bb = rb_c["bbox"]
            clat, clon = (bb[0] + bb[1]) / 2.0, (bb[2] + bb[3]) / 2.0
        elif rb_c and rb_c.get("center"):
            clat, clon = float(rb_c["center"][0]), float(rb_c["center"][1])
        elif reg.get("center"):
            clat, clon = float(reg["center"][0]), float(reg["center"][1])
        elif (self.cfg.get("zone") or {}).get("center"):
            zc = self.cfg["zone"]["center"]
            clat, clon = float(zc[0]), float(zc[1])
        else:
            return

        if rb_c is not None and any(geo.in_boundary(lat, lon, rb_c) for lat, lon, _ in coord_samples):
            return
        dists_km = [geo.haversine_m(lat, lon, clat, clon) / 1000.0 for lat, lon, _ in coord_samples]
        med_km = statistics.median(dists_km)
        if med_km > 300.0:
            sample_addr = next((str(a)[:90] for _, _, a in coord_samples if a), "без адреса")
            self.log(
                f"⚠ ЦИАН: все {len(coord_samples)} объявлений с координатами находятся в ~{med_km:.0f} км от зоны поиска "
                f"(region={regs}, пример: «{sample_addr}»). Вероятно, указан неверный ID региона ЦИАН — "
                "откройте «Управление сессией → 3. Источники» и нажмите «Автоопределить по зонам»."
            )

    def _record_coord(self, item, samples):
        lat, lon = item.get("lat"), item.get("lon")
        if lat is None or lon is None:
            return
        try:
            samples.append((float(lat), float(lon), item.get("address") or ""))
        except (TypeError, ValueError):
            pass

    def listings(self):
        try:
            regs = self._regions_list()
        except ValueError as e:
            self.log(f"⚠ {e}")
            raise
        ck = self.checkpoint
        if ck.get("pass_finished"):
            ck.clear()
            if self.mode == "auto" and not self._http_recently_blocked():
                self.use_browser = False
        if self.mode == "auto" and not self.use_browser and (ck.get("use_browser") or self._http_recently_blocked()):
            self.use_browser = True
            if not ck.get("use_browser"):
                self.log("HTTP ЦИАН блокировался менее 12 ч назад — сразу открываю браузер")
        limit = self.site.get("max_pages", 80)
        pts = list((self.cfg.get("filters") or {}).get("property_types") or ["flat"])
        want_flat = "flat" in pts
        sub_types = [SUBURBAN_OBJECT_TYPES[p] for p in pts if p in SUBURBAN_OBJECT_TYPES]
        coord_samples = []
        try:
            if len(regs) > 1:
                yield from self._listings_multi_region(regs, limit, want_flat, sub_types, coord_samples)
            else:
                if want_flat:
                    if ck.get("flat_done"):
                        self.complete = bool(ck.get("flat_complete", True))
                        self.incomplete_reason = ck.get("flat_incomplete_reason", "")
                        self.declared = ck.get("flat_declared")
                        self.skip_missing_ids = set(ck.get("flat_skip_missing") or ())
                    else:
                        mode_kind = ck.get("cian_mode")
                        if mode_kind == "incremental":
                            known = ck.get("known") or self._known_repairs() or {}
                            self._known_extra_ids = set(ck.get("known_extra_ids") or ())
                            gen = self._listings_incremental(limit, known)
                        elif mode_kind == "full":
                            gen = self._listings_full(limit)
                        else:
                            known = self._known_repairs()
                            if known:
                                ck["cian_mode"] = "incremental"
                                ck["known"] = known
                                ck["known_extra_ids"] = sorted(getattr(self, "_known_extra_ids", set()))
                                gen = self._listings_incremental(limit, known)
                            else:
                                ck["cian_mode"] = "full"
                                gen = self._listings_full(limit)
                        for item in gen:
                            self._record_coord(item, coord_samples)
                            yield item
                        if sub_types:
                            self.save_checkpoint(
                                flat_done=True,
                                flat_complete=self.complete,
                                flat_incomplete_reason=self.incomplete_reason,
                                flat_declared=self.declared,
                                flat_skip_missing=sorted(self.skip_missing_ids),
                                active_category="suburban",
                                done_categories=["flat"],
                            )
                if sub_types:
                    for item in self._listings_suburban(limit, sub_types, finish_run=not want_flat):
                        self._record_coord(item, coord_samples)
                        yield item
        finally:
            if coord_samples:
                self._check_geo_sanity(coord_samples, regs)
        self.save_checkpoint(pass_finished=True, active_category="done")

    def _listings_multi_region(self, regs, limit, want_flat, sub_types, coord_samples):
        """Последовательно обходит несколько region ID (на стыке субъектов РФ), дедуплицируя объявления."""
        ck = self.checkpoint
        mck = dict(ck.get("multi") or {})
        seen = set(mck.get("seen") or ())
        total_sum = int(mck.get("total_sum", 0))
        total_known = bool(mck.get("total_known", True))
        any_truncated = bool(mck.get("any_truncated", False))
        max_pages_hit = int(mck.get("max_pages_hit", 1))
        max_next_page = int(mck.get("max_next_page", 1))
        done_flat_regs = [str(x) for x in (mck.get("done_flat_regs") or [])]
        done_sub_regs = [str(x) for x in (mck.get("done_sub_regs") or [])]
        cur_flat = dict(mck.get("cur_flat") or {})
        cur_sub = dict(mck.get("cur_sub") or {})

        def _save_multi(active_cat="flat"):
            mck.update(
                seen=sorted(seen),
                total_sum=total_sum,
                total_known=total_known,
                any_truncated=any_truncated,
                max_pages_hit=max_pages_hit,
                max_next_page=max_next_page,
                done_flat_regs=list(done_flat_regs),
                done_sub_regs=list(done_sub_regs),
                cur_flat=dict(cur_flat) if cur_flat else None,
                cur_sub=dict(cur_sub) if cur_sub else None,
            )
            done_cats = [f"flat:{x}" for x in done_flat_regs] + [f"sub:{x}" for x in done_sub_regs]
            self.save_checkpoint(multi=dict(mck), active_category=active_cat, done_categories=done_cats)

        if want_flat:
            self.repairs = {}
            self.skip_missing_ids = set()
            for rid in regs:
                rid_s = str(rid)
                if rid_s in done_flat_regs:
                    continue
                self._active_region = rid
                try:
                    if cur_flat and str(cur_flat.get("rid")) == rid_s:
                        page = max(1, int(cur_flat.get("next_page", 1)))
                        pages = max(1, int(cur_flat.get("pages", 1)))
                        r_total = cur_flat.get("r_total")
                        if page > 1:
                            self.log(f"продолжение региона {rid}: страница {page}/{pages}")
                    else:
                        page = 1
                        pages = 1
                        r_total = None
                    while page <= pages and page <= limit:
                        offers, tot = self._load(page, None)
                        if tot is not None:
                            r_total = tot
                            pages = self._count(tot)
                        else:
                            total_known = False
                        self.log(f"регион {rid}, страница {page}/{pages}: {len(offers)} объявлений")
                        for o in offers:
                            item = self._normalize(o, in_main=True)
                            sid = str(item["source_id"])
                            if sid not in seen:
                                seen.add(sid)
                                self._record_coord(item, coord_samples)
                                yield item
                        if not offers:
                            break
                        page += 1
                        cur_flat = {"rid": rid_s, "next_page": page, "pages": pages, "r_total": r_total}
                        _save_multi(active_cat=f"flat:{rid_s}")
                        if page <= pages and page <= limit:
                            self.wait()
                    if page <= pages:
                        any_truncated = True
                    max_pages_hit = max(max_pages_hit, pages)
                    max_next_page = max(max_next_page, page)
                    if r_total is not None:
                        total_sum += int(r_total)
                    if rid_s not in done_flat_regs:
                        done_flat_regs.append(rid_s)
                    cur_flat = {}
                    _save_multi(active_cat="suburban" if sub_types else "flat_done")
                finally:
                    self._active_region = None

        if sub_types:
            for rid in regs:
                rid_s = str(rid)
                if rid_s in done_sub_regs:
                    continue
                self._active_region = rid
                init_sub = dict(cur_sub.get("state") or {}) if cur_sub and str(cur_sub.get("rid")) == rid_s else {}

                def _save_sub_for_reg(st, r_key=rid_s):
                    nonlocal cur_sub
                    cur_sub = {"rid": r_key, "state": dict(st)}
                    _save_multi(active_cat=f"sub:{r_key}")

                try:
                    for item in self._listings_suburban(
                        limit, sub_types, finish_run=False, state_init=init_sub, on_save=_save_sub_for_reg
                    ):
                        sid = str(item["source_id"])
                        if sid not in seen:
                            seen.add(sid)
                            self._record_coord(item, coord_samples)
                            yield item
                    if rid_s not in done_sub_regs:
                        done_sub_regs.append(rid_s)
                    cur_sub = {}
                    _save_multi(active_cat="sub_done")
                finally:
                    self._active_region = None

        if want_flat:
            fin_next = limit + 1 if any_truncated else max_next_page
            fin_pages = max(max_pages_hit, limit + 1) if any_truncated else max_pages_hit
            self.finish(fin_next, fin_pages, limit, len(seen), total_sum if total_known else None)
        elif sub_types:
            self.finish(max_next_page, max_pages_hit, limit, len(seen), None)

    def _listings_suburban(self, limit, object_types, finish_run=False, ck_key="suburban", state_init=None, on_save=None):
        st = dict(state_init if state_init is not None else (self.checkpoint.get(ck_key) or {}))
        page = max(1, int(st.get("next_page", 1)))
        pages = max(1, int(st.get("pages", 1)))
        seen = set(st.get("seen") or ())
        total = st.get("total")
        if st.get("done"):
            if finish_run:
                self.finish(page, pages, limit, len(seen), total)
            return

        def _persist(next_p, done=False):
            payload = {
                "next_page": next_p,
                "pages": pages,
                "seen": sorted(seen),
                "total": total,
                "done": bool(done),
            }
            if on_save is not None:
                on_save(payload)
            else:
                kw = {ck_key: payload, "active_category": "suburban"}
                if done:
                    kw["done_categories"] = ["suburban"]
                self.save_checkpoint(**kw)

        if page > 1:
            self.log(f"продолжение загородной ЦИАН: страница {page}/{pages}")
            if finish_run:
                self.progress(page=min(page - 1, pages), pages=min(pages, limit), total=total)
        while page <= pages and page <= limit:
            offers, tot = self._load(page, kind="suburban", object_types=object_types)
            if tot is not None:
                total = tot
                pages = self._count(tot)
            self.log(f"загородная ЦИАН, страница {page}/{pages}: {len(offers)} объявлений")
            for o in offers:
                sid = str(o.get("cianId") or o.get("id"))
                if sid not in seen:
                    seen.add(sid)
                    yield self._normalize(o, in_main=True, default_pt="house")
            if finish_run:
                self.progress(page=min(page, min(pages, limit)), pages=min(pages, limit), total=total)
            if not offers:
                break
            page += 1
            _persist(page, done=False)
            if page <= pages and page <= limit:
                self.wait()
        _persist(page, done=True)
        if finish_run:
            self.finish(page, pages, limit, len(seen), total)

    def _listings_full(self, limit):
        ck = self.checkpoint
        self.skip_missing_ids = set()
        queries = [(code, f"ремонт «{name}», ") for code, (_, name) in REPAIR.items()] + [(None, "")]
        # 0. Первые страницы всех выдач — по ним известно, сколько страниц всего, и полоса прогресса
        # идёт одна на весь сбор, а не заново для каждой выдачи
        saved_first = ck.setdefault("first", {})
        first = {}
        for n, (code, _) in enumerate(queries):
            k = "main" if code is None else str(code)
            if k in saved_first:
                first[code] = (saved_first[k][0], saved_first[k][1])
                continue
            first[code] = self._load(1, code)
            saved_first[k] = [first[code][0], first[code][1]]
            self.save_checkpoint(first=saved_first)
            if n < len(queries) - 1:
                self.wait()
        self.declared_main = first[None][1]
        self.planned = sum(min(self._count(t), limit) for _, t in first.values())
        self.done = int(ck.get("done", 0))
        if not ck.get("logged_plan"):
            self.log(f"выдачи по виду ремонта и основная: страниц всего {self.planned}")
            self.progress(page=0, pages=self.planned, total=self.declared_main)
            ck["logged_plan"] = True
        else:
            self.log(f"продолжение сбора ЦИАН: шаг {self.done} из {self.planned}")
            self.progress(page=min(self.done, self.planned), pages=self.planned, total=self.declared_main)
        # 1. Вид ремонта — по выдаче на каждый вид; запоминается, у какого объявления какой
        self.repairs = {sid: int(c) for sid, c in (ck.get("repairs") or {}).items()}
        extra = dict(ck.get("extra") or {})
        done_repairs = set(ck.get("done_repairs") or ())
        cur_rep = ck.get("cur_rep") or {}
        for code, label in queries[:-1]:
            if code in done_repairs:
                continue
            start_p = int(cur_rep["next_page"]) if cur_rep.get("code") == code else 1
            for _page, _pages, _total, offers in self._pages(code, label, first[code], start_page=start_p):
                for o in offers:
                    sid = str(o.get("cianId") or o.get("id"))
                    self.repairs[sid] = code
                    extra[sid] = o
                self.save_checkpoint(
                    done=self.done, repairs=self.repairs, extra=extra,
                    cur_rep={"code": code, "next_page": _page + 1},
                )
            done_repairs.add(code)
            ck["done_repairs"] = sorted(done_repairs)
            ck.pop("cur_rep", None)
            self.save_checkpoint(
                done_repairs=sorted(done_repairs),
                done_categories=[f"repair:{c}" for c in sorted(done_repairs)],
            )
        # 2. Основная выдача — все квартиры, в том числе те, где вид ремонта не указан
        ids = set(ck.get("main_ids") or ())
        total = ck.get("main_total", first[None][1])
        main_start = int(ck.get("main_next_page", 1))
        if not ck.get("main_done"):
            for _page, _pages, total, offers in self._pages(None, "", first[None], start_page=main_start):
                for o in offers:
                    item = self._normalize(o, in_main=True)
                    if item["source_id"] not in ids:
                        ids.add(item["source_id"])
                        yield item
                self.save_checkpoint(
                    done=self.done, main_ids=sorted(ids), main_total=total,
                    main_next_page=_page + 1, last_pages=[_page + 1, _pages, limit],
                )
            ck["main_done"] = True
            ck["last_pages"] = list(self.last_pages)
            self.save_checkpoint(main_done=True, last_pages=list(self.last_pages), active_category="main_done")
        last = tuple(ck.get("last_pages") or self.last_pages)
        # Пришло в выдаче по ремонту, но не в основной: в поиске объявление есть, терять его незачем
        for sid, o in extra.items():
            if sid not in ids:
                ids.add(sid)
                yield self._normalize(o, in_main=False)
        self._log_repairs(ids)
        self.finish(*last, len(ids), total)
        if self.complete and self.repairs:
            self._save_repairs_ts()

    def _listings_incremental(self, limit, known):
        """Ускоренный сбор: основная выдача; выдачи по ремонту — только если встретились новые объявления."""
        ck = self.checkpoint
        self.skip_missing_ids = set()
        if "first_main" in ck:
            first_main = (ck["first_main"][0], ck["first_main"][1])
        else:
            first_main = self._load(1, None)
            ck["first_main"] = [first_main[0], first_main[1]]
            self.save_checkpoint(first_main=ck["first_main"])
        self.declared_main = first_main[1]
        self.planned = max(int(ck.get("planned", 0)), min(self._count(self.declared_main), limit))
        self.done = int(ck.get("done", 0))
        if not ck.get("logged_inc"):
            self.progress(page=0, pages=self.planned, total=self.declared_main)
            ck["logged_inc"] = True
        else:
            self.log(f"продолжение ускоренного сбора ЦИАН: шаг {self.done} из {self.planned}")
            self.progress(page=min(self.done, self.planned), pages=self.planned, total=self.declared_main)
        main_offers = [(x[0], x[1]) for x in (ck.get("main_offers") or [])]
        seen_ids = set(ck.get("seen_ids") or ())
        main_total = ck.get("main_total", first_main[1])
        main_start = int(ck.get("main_next_page", 1))
        if not ck.get("main_done"):
            for _page, _pages, main_total, offers in self._pages(None, "", first_main, start_page=main_start):
                for o in offers:
                    sid = str(o.get("cianId") or o.get("id"))
                    if sid not in seen_ids:
                        seen_ids.add(sid)
                        main_offers.append((sid, o))
                self.save_checkpoint(
                    done=self.done, planned=self.planned, main_offers=main_offers,
                    seen_ids=sorted(seen_ids), main_total=main_total,
                    main_next_page=_page + 1, last_pages=[_page + 1, _pages, limit],
                )
            ck["main_done"] = True
            ck["last_pages"] = list(self.last_pages)
            self.save_checkpoint(main_done=True, last_pages=list(self.last_pages), active_category="main_done")
        last = tuple(ck.get("last_pages") or self.last_pages)
        self.repairs = {sid: int(code) for sid, code in known.items() if code in REPAIR}
        inc_repairs = {sid: int(code) for sid, code in (ck.get("inc_repairs") or {}).items()}
        self.repairs.update(inc_repairs)
        extra_offers = dict(ck.get("extra_offers") or {})
        done_rep_codes = set(ck.get("inc_done_repairs") or ())
        cur_rep = ck.get("inc_cur_rep") or {}
        unknown = [(sid, o) for sid, o in main_offers if sid not in known]
        if not unknown:
            self.log(f"выдачи по виду ремонта пропущены: все {len(main_offers)} объявлений уже есть в базе")
        else:
            unknown_ids = {sid for sid, _ in unknown}
            prices = [to_int((o.get("bargainTerms") or {}).get("priceRur") or (o.get("bargainTerms") or {}).get("price"))
                      for _, o in unknown]
            max_price = max(prices) if prices and all(prices) else None
            if not ck.get("logged_unknown"):
                self.log(f"новых объявлений ЦИАН без известного ремонта: {len(unknown_ids)} — уточняю вид ремонта")
                ck["logged_unknown"] = True
            for code, (_, name) in REPAIR.items():
                if code in done_rep_codes:
                    continue
                if unknown_ids <= self.repairs.keys():
                    break
                label = f"ремонт «{name}», "
                r_page = int(cur_rep["next_page"]) if cur_rep.get("code") == code else 1
                r_pages = int(cur_rep.get("r_pages", r_page))
                while r_page <= r_pages:
                    self.wait()
                    offers, r_total = self._load(r_page, code)
                    r_pages = min(self._count(r_total), limit)
                    self.planned = max(self.planned, self.done + 1)
                    self.log(f"{label}страница {r_page}/{self._count(r_total)}: {len(offers)} объявлений")
                    self.step()
                    for o in offers:
                        r_sid = str(o.get("cianId") or o.get("id"))
                        self.repairs[r_sid] = code
                        inc_repairs[r_sid] = code
                        extra_offers[r_sid] = o
                    self.save_checkpoint(
                        done=self.done, planned=self.planned, inc_repairs=inc_repairs,
                        extra_offers=extra_offers,
                        inc_cur_rep={"code": code, "next_page": r_page + 1, "r_pages": r_pages},
                    )
                    if unknown_ids <= self.repairs.keys():
                        break
                    if max_price is not None and offers:
                        page_prices = [to_int((o.get("bargainTerms") or {}).get("priceRur") or (o.get("bargainTerms") or {}).get("price"))
                                       for o in offers]
                        if all(page_prices) and min(page_prices) > max_price * 1.05 + 50_000:
                            break
                    r_page += 1
                done_rep_codes.add(code)
                ck["inc_done_repairs"] = sorted(done_rep_codes)
                ck.pop("inc_cur_rep", None)
                self.save_checkpoint(
                    inc_done_repairs=sorted(done_rep_codes),
                    done_categories=[f"inc_repair:{c}" for c in sorted(done_rep_codes)],
                )
        for _, o in main_offers:
            yield self._normalize(o, in_main=True)
        for sid, o in extra_offers.items():
            if sid not in seen_ids:
                seen_ids.add(sid)
                yield self._normalize(o, in_main=False)
        self.skip_missing_ids = getattr(self, "_known_extra_ids", set()) - seen_ids
        self._log_repairs(seen_ids)
        self.finish(*last, len(seen_ids), main_total)

    def _log_repairs(self, ids):
        """Итог по виду ремонта — в журнал прогона: по нему видно, что выдачи по ремонту сработали."""
        counts = {}
        for sid in ids:
            code = self.repairs.get(sid)
            counts[code] = counts.get(code, 0) + 1
        if not ids:
            return
        if set(counts) == {None}:
            self.log(f"⚠ вид ремонта ЦИАН не определён ни у одного из {len(ids)} объявлений — выдачи по ремонту "
                     "пришли пустыми, ремонт берётся только из описания")
            return
        parts = [f"{name} {counts[code]}" for code, (_, name) in REPAIR.items() if counts.get(code)]
        if counts.get(None):
            parts.append(f"не указан {counts[None]}")
        self.log(f"вид ремонта: {', '.join(parts)}")

    def verify(self, row):
        """Страница объявления: offer.status — published (активно), статус снятия или 404.
        В режиме auto/browser при блокировке ServicePipe на серии прямых HTTP GET переключается на браузер."""
        def via_http():
            r = self.http.get(row["url"], quiet_statuses=(404, 410))
            return r.text, None, getattr(r, "status_code", 200)

        def via_browser(b):
            html = b.goto(row["url"])
            raw = b.raw_html() if hasattr(b, "raw_html") else None
            st_code = getattr(b, "last_status", None)
            if st_code not in (404, 410) and not _OFFER_STATUS_RE.search(html or "") and not _OFFER_STATUS_RE.search(raw or ""):
                if hasattr(b, "evaluate"):
                    try:
                        ev = b.evaluate(_JS_OFFER_STATE)
                        if isinstance(ev, str) and ev:
                            raw = ev
                    except Exception:
                        pass
            return html, raw, st_code

        try:
            h, raw_h, st_code = self._fetch_once(via_http, via_browser)
        except (Blocked, IpBanned):
            raise
        except IOError as e:
            if "HTTP 404" in str(e) or "HTTP 410" in str(e):
                return "removed", "на ЦИАН страница объявления не найдена (404)", None
            return None, None, None
        except Exception:
            return None, None, None
        if st_code in (404, 410):
            return "removed", f"на ЦИАН страница объявления не найдена ({st_code})", None
        src = h if (h and _OFFER_STATUS_RE.search(h)) else (raw_h or h or "")
        m = _OFFER_STATUS_RE.search(src)
        if not m or str(row["source_id"]) not in src:
            return None, None, None  # не страница этого объявления (заглушка, редирект) — статус неизвестен
        status = m.group(1)
        if status in STATUS_PENDING:
            return None, None, None
        archived = bool(_ARCHIVED_RE.search(src[:2_000_000]))
        pm = _OFFER_PRICE_RE.search(src)
        price = int(pm.group(1)) if pm else None
        if status == "published" and not archived:
            return "active", "на ЦИАН объявление опубликовано, но не попало в поиск (дубль другого агента или цена вне фильтра)", price
        if status in STATUS or archived:
            return "removed", f"на ЦИАН статус объявления «{STATUS.get(status) or 'в архиве'}»", price
        return None, None, None  # незнакомый статус — не гадаем

    def _normalize(self, o, in_main=True, default_pt="flat"):
        bt = o.get("bargainTerms") or {}
        geo = o.get("geo") or {}
        c = geo.get("coordinates") or {}
        b = o.get("building") or {}
        desc = o.get("description") or ""
        cat = str(o.get("category") or "")
        prop_type = _CATEGORY_TO_PT.get(cat, default_pt)
        rooms = 0 if o.get("flatType") == "studio" else o.get("roomsCount")
        area = to_float(o.get("totalArea"))
        plot_area = None
        land = o.get("land")
        if isinstance(land, dict) and land.get("area") is not None:
            lv = to_float(land.get("area"))
            if lv is not None:
                unit = str(land.get("areaUnitType") or "").lower()
                plot_area = round(lv * 100.0, 2) if "hectar" in unit or "га" in unit else (round(lv / 100.0, 2) if "meter" in unit or "м" in unit else lv)
        price = to_int(bt.get("priceRur") or bt.get("price"))
        sid = str(o.get("cianId") or o.get("id"))
        repair = (getattr(self, "repairs", None) or {}).get(sid)
        if repair in REPAIR:
            # Вид ремонта из «О квартире» — его указывает продавец, и он точнее описания:
            # «хороший ремонт в санузлах» не значит, что ремонт есть во всей квартире
            reno, reno_raw = REPAIR[repair]
        else:
            reno, reno_raw = DECORATION.get(o.get("decoration")), o.get("decoration")
            text_reno = rules.renovation_from_text(desc)
            if text_reno == "none" or not reno:
                reno = text_reno or reno
        address = geo.get("userInput") or ", ".join(a.get("fullName") or a.get("name", "") for a in geo.get("address") or [])
        user = o.get("user") or {}
        seller = "owner" if o.get("isByHomeowner") else ("developer" if o.get("fromDeveloper") else ("agent" if user.get("isAgent") else None))
        photos = o.get("photos") or []
        if prop_type == "land":
            title = f"Участок {plot_area} сот." if plot_area else "Земельный участок"
        elif prop_type != "flat":
            lbl_pt = {"house": "Дом", "townhouse": "Таунхаус", "dacha": "Дача"}.get(prop_type, "Дом")
            tparts = [lbl_pt]
            if area:
                tparts.append(f"{area} м²")
            if plot_area:
                tparts.append(f"уч. {plot_area} сот.")
            title = ", ".join(tparts)
        else:
            title = f"{'Студия' if rooms == 0 else f'{rooms}-к. квартира'}, {area} м², {o.get('floorNumber')}/{b.get('floorsCount')} эт."
        return {
            "source": self.name,
            "source_id": sid,
            "url": (o.get("fullUrl") or "").split("?")[0],
            "title": title,
            "price": price,
            "price_m2": round(price / area) if price and area else None,
            "rooms": rooms,
            "area": area,
            "plot_area": plot_area,
            "property_type": prop_type,
            "living_area": to_float(o.get("livingArea")),
            "kitchen_area": to_float(o.get("kitchenArea")),
            "floor": o.get("floorNumber"),
            "floors": b.get("floorsCount"),
            "address": address,
            "lat": c.get("lat"),
            "lon": c.get("lng"),
            "renovation": reno,
            "renovation_raw": reno_raw,
            "building_type": b.get("materialType"),
            "build_year": b.get("buildYear"),
            "is_new_building": int(o.get("category") == "newBuildingFlatSale"),
            "is_share": o.get("category") == "flatShareSale",
            "is_apartments": bool(o.get("isApartments")),
            "seller_type": seller,
            "description": desc,
            "photo": (photos[0].get("fullUrl") or photos[0].get("thumbnailUrl")) if photos else None,
            "published_at": ts_to_iso(o.get("addedTimestamp")),
            "fetch_mode": self.last_mode,
            "raw": {"category": o.get("category"), "flatType": o.get("flatType"), "decoration": o.get("decoration"),
                    "repair": repair, "in_main": bool(in_main), "apartments": bool(o.get("isApartments")),
                    "isApartments": o.get("isApartments"), "creationDate": o.get("creationDate")},
        }

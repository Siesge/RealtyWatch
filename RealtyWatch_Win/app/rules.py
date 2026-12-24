"""Нормализация текста и правила отсева (обременение, доля, аукцион, ремонт)."""
import json
import re

from . import geo

# Авито подмешивает латиницу, похожую на кириллицу: «Квapтиpа»
_HOMO = str.maketrans("aeopcxyKMHTBAEOPCX", "аеорсхуКМНТВАЕОРСХ")
_WORD = re.compile(r"[A-Za-zА-Яа-яЁё]+")


def fix_homoglyphs(text):
    if not text:
        return text
    return _WORD.sub(lambda m: m.group(0).translate(_HOMO) if re.search("[А-Яа-яЁё]", m.group(0)) else m.group(0), text)


def norm(text):
    return fix_homoglyphs(text or "").lower().replace("ё", "е")


_NEG_BEFORE = re.compile(r"\b(без|нет|не|отсутств\w*|снят\w*|никаких)[\s,:\-]*(\w+[\s,]+)?$")
_NEG_AFTER = re.compile(r"^\w*[\s,:\-]*(нет|отсутств|не\s+имеет|сняты?)")


def _hits(text, pattern):
    """Совпадения без отрицания рядом («без обременений», «обременений нет»)."""
    out = []
    for m in re.finditer(pattern, text):
        before = text[max(0, m.start() - 25):m.start()]
        after = text[m.end():m.end() + 25]
        if _NEG_BEFORE.search(before) or _NEG_AFTER.search(after):
            continue
        out.append(text[max(0, m.start() - 30):m.end() + 30].strip())
    return out


ENCUMBRANCE = r"обремен\w*|под\s+арест\w*|арестован\w*|в\s+залоге|залог\s+у\s+банка|под\s+залог\w*"
SHARE = r"\bдол(я|ю|и)\b|\d+\s*/\s*\d+\s+дол|долев\w+\s+собственност"
AUCTION = r"аукцион\w*|\bторг(и|ах|ов)\b|банкрот\w*|конкурсн\w+\s+управляющ"
APARTMENTS = r"апартамент\w*"

RENOVATION_LABELS = {
    "design": "дизайнерский",
    "euro": "евроремонт",
    "cosmetic": "косметический",
    "old": "старый («бабушкин»)",
    "finish": "чистовая отделка",
    "none": "без ремонта / требует",
}

_RENO_TEXT = [
    ("none", r"требует\s+(капитального\s+)?ремонт|без\s+ремонта|без\s+отделки|под\s+ремонт|черновая|предчистовая|white\s*box|вайт\s*бокс"),
    ("design", r"дизайнерск\w+\s+ремонт"),
    ("euro", r"евроремонт|евро\s+ремонт"),
    ("finish", r"чистов\w+\s+отделк|под\s+ключ"),
    ("cosmetic", r"косметическ\w+\s+ремонт|свежий\s+ремонт|с\s+ремонтом|хороший\s+ремонт|современный\s+ремонт"),
]


def renovation_from_text(text):
    t = norm(text)
    for code, pat in _RENO_TEXT:
        if re.search(pat, t):
            return code
    return None


PROPERTY_TYPE_LABELS = {
    "flat": "квартира",
    "house": "дом",
    "townhouse": "таунхаус",
    "dacha": "дача",
    "land": "участок",
}


def evaluate(item, f, region=None):
    """Возвращает список причин отсева (пустой — объявление проходит)."""
    reasons = []
    pt = (item.get("property_type") or "flat").lower()
    allowed_pts = f.get("property_types")
    if allowed_pts and pt not in allowed_pts:
        reasons.append(f"тип: {PROPERTY_TYPE_LABELS.get(pt, pt)}")

    if pt == "flat" and item.get("rooms") is not None and f.get("rooms") and item["rooms"] not in f["rooms"]:
        reasons.append(f"комнат: {item['rooms']}")

    floor = item.get("floor")
    if pt == "flat" and floor is not None:
        fl_min, fl_max = f.get("floor_min"), f.get("floor_max")
        if fl_min is not None and fl_min > 0 and floor < fl_min:
            reasons.append(f"этаж {floor}")
        elif fl_max is not None and fl_max > 0 and floor > fl_max:
            reasons.append(f"этаж {floor}")

    area = item.get("area")
    area_min, area_max = f.get("area_min"), f.get("area_max")
    if pt != "land" and area is not None:
        if area_min is not None and area_min > 0 and area < area_min:
            reasons.append(f"площадь {area} м²")
        if area_max is not None and area_max > 0 and area > area_max:
            reasons.append(f"площадь {area} м²")

    plot_area = item.get("plot_area")
    pmin, pmax = f.get("plot_area_min"), f.get("plot_area_max")
    if pt in ("house", "townhouse", "dacha", "land") and plot_area is not None:
        if pmin is not None and pmin > 0 and plot_area < pmin:
            reasons.append(f"участок {plot_area} сот.")
        if pmax is not None and pmax > 0 and plot_area > pmax:
            reasons.append(f"участок {plot_area} сот.")

    p = item.get("price")
    pr_min, pr_max = f.get("price_min"), f.get("price_max")
    if p is not None:
        if (pr_min is not None and p < pr_min) or (pr_max is not None and p > pr_max):
            reasons.append(f"цена {p:,}".replace(",", " "))
    if geo.outside_district(item, region=region):
        if region is None or (region.get("preset_id") or "yalta") == "yalta":
            reasons.append("вне Ялтинского округа")
        else:
            gen = region.get("genitive_name") or region.get("display_name") or "выбранного региона"
            reasons.append(f"вне {gen}")
    if item.get("is_share"):
        reasons.append("доля")
    if pt == "flat" and item.get("is_apartments_studio"):
        reasons.append("студия/апартаменты-студия")

    text = norm(" ".join(filter(None, [item.get("title"), item.get("description")])))
    flags = item.setdefault("flags", {})
    raw_val = item.get("raw")
    if isinstance(raw_val, str):
        try:
            raw = json.loads(raw_val)
            if not isinstance(raw, dict):
                raw = {}
        except (TypeError, ValueError):
            raw = {}
    elif isinstance(raw_val, dict):
        raw = raw_val
    else:
        raw = {}
    title_norm = norm(item.get("title") or "")
    is_apart = bool(
        item.get("is_apartments")
        or item.get("is_apartments_studio")
        or raw.get("apartments")
        or raw.get("isApartments")
        or _hits(title_norm, APARTMENTS)
    )
    if is_apart:
        flags["apartments"] = True
    if f.get("exclude_apartments") and pt == "flat" and is_apart:
        reasons.append("апартаменты")
    enc, share, auc = _hits(text, ENCUMBRANCE), _hits(text, SHARE), _hits(text, AUCTION)
    if enc:
        flags["encumbrance"] = enc[:2]
    if share:
        flags["share"] = share[:2]
    if auc:
        flags["auction"] = auc[:2]
    if f.get("exclude_encumbrance") and enc:
        reasons.append("обременение")
    if f.get("exclude_share") and share and "доля" not in reasons:
        reasons.append("доля")
    if f.get("exclude_auction") and auc:
        reasons.append("аукцион/торги")

    if pt != "land":
        mode = f.get("renovation", "exclude_none")
        reno = item.get("renovation")
        if mode != "off":
            if reno == "none":
                reasons.append("без ремонта")
            elif mode == "strict" and not reno:
                reasons.append("ремонт не указан")
    return reasons

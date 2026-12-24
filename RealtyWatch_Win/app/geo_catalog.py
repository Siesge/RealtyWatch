"""Универсальный каталог городов и субъектов РФ для автоподбора регионов и источников (ЦИАН / Авито / Яндекс)."""
import math
import re

from . import geo

_TRANSLIT_AVITO = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "zh", "з": "z",
    "и": "i", "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r",
    "с": "s", "т": "t", "у": "u", "ф": "f", "х": "h", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sch",
    "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
}


def avito_slug(name: str) -> str:
    """Транслитерация названия города/региона в формат URL Авито (нижний регистр, пробелы/дефисы -> '_')."""
    s = str(name or "").strip().lower()
    s = re.sub(r"^(?:г\.|город|пгт|пос\.|с\.)\s+", "", s)
    out = "".join(_TRANSLIT_AVITO.get(ch, ch) for ch in s)
    out = re.sub(r"[\s\-]+", "_", out)
    out = re.sub(r"[^a-z0-9_]", "", out)
    return re.sub(r"_+", "_", out).strip("_")


def yandex_slug(name: str) -> str:
    """Транслитерация названия города/региона в формат URL Яндекс Недвижимости (пробелы -> '_', дефисы сохраняются)."""
    s = str(name or "").strip().lower()
    s = re.sub(r"^(?:г\.|город|пгт|пос\.|с\.)\s+", "", s)
    out = "".join(_TRANSLIT_AVITO.get(ch, ch) for ch in s)
    out = re.sub(r"[\s_]+", "_", out)
    out = re.sub(r"[^a-z0-9_\-]", "", out)
    out = re.sub(r"_+", "_", out)
    return re.sub(r"\-+", "-", out).strip("_-")


#Основные субъекты РФ: (key, name, aliases, cian_region, cian_host, avito_slug, yandex_path, lat, lon, zoom)
_SUBJECT_TUPLES = [
    ("krym", "Республика Крым", ["крым", "респ. крым", "crimea"], 181462, "krym.cian.ru", "respublika_krym", "krym", 44.95, 34.10, 9),
    ("sevastopol", "Севастополь", ["г. севастополь", "город федерального значения севастополь"], 184723, "sevastopol.cian.ru", "sevastopol", "sevastopol", 44.6166, 33.5254, 11),
    ("krasnodar", "Краснодарский край", ["кубань"], 4584, "krasnodar.cian.ru", "krasnodarskiy_kray", "krasnodarskiy_kray", 45.0355, 38.9753, 8),
    ("moscow", "Москва", ["г. москва", "город москва"], 1, "www.cian.ru", "moskva", "moskva", 55.7558, 37.6173, 10),
    ("mosobl", "Московская область", ["подмосковье", "мо"], 4593, "www.cian.ru", "moskovskaya_oblast", "moskva_i_moskovskaya_oblast", 55.75, 37.62, 8),
    ("spb", "Санкт-Петербург", ["спб", "питер", "г. санкт-петербург"], 2, "spb.cian.ru", "sankt-peterburg", "sankt-peterburg", 59.9343, 30.3351, 10),
    ("lenobl", "Ленинградская область", ["ло", "ленобласть"], 4588, "spb.cian.ru", "leningradskaya_oblast", "sankt-peterburg_i_leningradskaya_oblast", 59.93, 30.34, 8),
    ("voronezh", "Воронежская область", ["воронежская"], 4567, "voronezh.cian.ru", "voronezhskaya_oblast", "voronezhskaya_oblast", 51.6608, 39.2003, 9),
    ("yanao", "Ямало-Ненецкий АО", ["янао", "ямало-ненецкий автономный округ", "ямал"], 4635, "yanao.cian.ru", "yamalo-nenetskiy_ao", "yamalo-nenetskiy_ao", 66.53, 66.61, 6),
    ("chukotka", "Чукотский АО", ["чукотка", "чукотский автономный округ"], 4634, "chukotka.cian.ru", "chukotskiy_ao", "chukotskiy_ao", 64.7337, 177.5103, 6),
    ("tver", "Тверская область", [], 4619, "tver.cian.ru", "tverskaya_oblast", "tverskaya_oblast", 56.8587, 35.9176, 9),
    ("rostov", "Ростовская область", [], 4606, "rostov.cian.ru", "rostovskaya_oblast", "rostovskaya_oblast", 47.2357, 39.7015, 8),
    ("tatarstan", "Республика Татарстан", ["татарстан"], 4618, "kazan.cian.ru", "tatarstan", "tatarstan", 55.7961, 49.1064, 8),
    ("sverdlovsk", "Свердловская область", [], 4612, "ekb.cian.ru", "sverdlovskaya_oblast", "sverdlovskaya_oblast", 56.8389, 60.6057, 8),
    ("novosibirsk", "Новосибирская область", [], 4598, "nsk.cian.ru", "novosibirskaya_oblast", "novosibirskaya_oblast", 55.0084, 82.9357, 8),
    ("nizhny", "Нижегородская область", [], 4596, "nn.cian.ru", "nizhegorodskaya_oblast", "nizhegorodskaya_oblast", 56.3269, 44.0059, 8),
    ("samara", "Самарская область", [], 4608, "samara.cian.ru", "samarskaya_oblast", "samarskaya_oblast", 53.1959, 50.1002, 8),
    ("bashkortostan", "Республика Башкортостан", ["башкортостан", "башкирия"], 4560, "ufa.cian.ru", "bashkortostan", "bashkortostan", 54.7388, 55.9721, 8),
    ("perm", "Пермский край", [], 4603, "perm.cian.ru", "permskiy_kray", "permskiy_kray", 58.0105, 56.2502, 8),
    ("volgograd", "Волгоградская область", [], 4565, "volgograd.cian.ru", "volgogradskaya_oblast", "volgogradskaya_oblast", 48.7080, 44.5133, 8),
    ("krasnoyarsk", "Красноярский край", [], 4585, "krasnoyarsk.cian.ru", "krasnoyarskiy_kray", "krasnoyarskiy_kray", 56.0153, 92.8932, 7),
    ("chelyabinsk", "Челябинская область", [], 4630, "chelyabinsk.cian.ru", "chelyabinskaya_oblast", "chelyabinskaya_oblast", 55.1644, 61.4368, 8),
    ("omsk", "Омская область", [], 4599, "omsk.cian.ru", "omskaya_oblast", "omskaya_oblast", 54.9885, 73.3242, 8),
    ("tyumen", "Тюменская область", [], 4623, "tyumen.cian.ru", "tyumenskaya_oblast", "tyumenskaya_oblast", 57.1522, 65.5272, 8),
    ("hmao", "Ханты-Мансийский АО", ["хмао", "югра", "ханты-мансийский автономный округ"], 4629, "hmao.cian.ru", "hanty-mansiyskiy_ao", "hanty-mansiyskiy_ao", 61.0032, 69.0189, 7),
    ("kaliningrad", "Калининградская область", [], 4574, "kaliningrad.cian.ru", "kaliningradskaya_oblast", "kaliningradskaya_oblast", 54.7104, 20.4522, 9),
    ("primorye", "Приморский край", [], 4604, "vladivostok.cian.ru", "primorskiy_kray", "primorskiy_kray", 43.1155, 131.8855, 8),
    ("khabarovsk", "Хабаровский край", [], 4627, "khabarovsk.cian.ru", "habarovskiy_kray", "habarovskiy_kray", 48.4827, 135.0838, 7),
    ("irkutsk", "Иркутская область", [], 4572, "irkutsk.cian.ru", "irkutskaya_oblast", "irkutskaya_oblast", 52.2869, 104.3050, 7),
    ("sakha", "Республика Саха (Якутия)", ["якутия", "саха"], 4610, "yakutia.cian.ru", "saha_yakutiya", "yakutiya", 62.0397, 129.7422, 6),
    ("magadan", "Магаданская область", [], 4590, "magadan.cian.ru", "magadanskaya_oblast", "magadanskaya_oblast", 59.5612, 150.8301, 7),
    ("kamchatka", "Камчатский край", [], 4577, "kamchatka.cian.ru", "kamchatskiy_kray", "kamchatskiy_kray", 53.0370, 158.6559, 7),
    ("murmansk", "Мурманская область", [], 4594, "murmansk.cian.ru", "murmanskaya_oblast", "murmanskaya_oblast", 68.9707, 33.0749, 7),
    ("arkhangelsk", "Архангельская область", [], 4557, "arkhangelsk.cian.ru", "arhangelskaya_oblast", "arhangelskaya_oblast", 64.5399, 40.5158, 7),
    ("sakhalin", "Сахалинская область", [], 4611, "sakhalin.cian.ru", "sahalinskaya_oblast", "sahalinskaya_oblast", 46.9591, 142.7381, 7),
    ("stavropol", "Ставропольский край", [], 4615, "stavropol.cian.ru", "stavropolskiy_kray", "stavropolskiy_kray", 45.0445, 41.9691, 8),
    ("altai", "Алтайский край", [], 4555, "barnaul.cian.ru", "altayskiy_kray", "altayskiy_kray", 53.3548, 83.7698, 8),
    ("kemerovo", "Кемеровская область", ["кузбасс"], 4580, "kemerovo.cian.ru", "kemerovskaya_oblast", "kemerovskaya_oblast", 55.3547, 86.0873, 8),
    ("tomsk", "Томская область", [], 4620, "tomsk.cian.ru", "tomskaya_oblast", "tomskaya_oblast", 56.4846, 84.9476, 8),
    ("yaroslavl", "Ярославская область", [], 4636, "yaroslavl.cian.ru", "yaroslavskaya_oblast", "yaroslavskaya_oblast", 57.6261, 39.8845, 9),
    ("tula", "Тульская область", [], 4621, "tula.cian.ru", "tulskaya_oblast", "tulskaya_oblast", 54.1931, 37.6173, 9),
    ("kaluga", "Калужская область", [], 4576, "kaluga.cian.ru", "kaluzhskaya_oblast", "kaluzhskaya_oblast", 54.5138, 36.2612, 9),
    ("ryazan", "Рязанская область", [], 4607, "ryazan.cian.ru", "ryazanskaya_oblast", "ryazanskaya_oblast", 54.6292, 39.7364, 9),
    ("vladimir", "Владимирская область", [], 4564, "vladimir.cian.ru", "vladimirskaya_oblast", "vladimirskaya_oblast", 56.1290, 40.4066, 9),
    ("belgorod", "Белгородская область", [], 4561, "belgorod.cian.ru", "belgorodskaya_oblast", "belgorodskaya_oblast", 50.5954, 36.5873, 9),
    ("kursk", "Курская область", [], 4587, "kursk.cian.ru", "kurskaya_oblast", "kurskaya_oblast", 51.7304, 36.1926, 9),
    ("lipetsk", "Липецкая область", [], 4589, "lipetsk.cian.ru", "lipetskaya_oblast", "lipetskaya_oblast", 52.6122, 39.5981, 9),
    ("tambov", "Тамбовская область", [], 4617, "tambov.cian.ru", "tambovskaya_oblast", "tambovskaya_oblast", 52.7212, 41.4523, 9),
    ("penza", "Пензенская область", [], 4602, "penza.cian.ru", "penzenskaya_oblast", "penzenskaya_oblast", 53.1959, 45.0183, 9),
    ("saratov", "Саратовская область", [], 4609, "saratov.cian.ru", "saratovskaya_oblast", "saratovskaya_oblast", 51.5336, 46.0343, 8),
    ("astrakhan", "Астраханская область", [], 4558, "astrakhan.cian.ru", "astrahanskaya_oblast", "astrahanskaya_oblast", 46.3497, 48.0408, 9),
    ("orenburg", "Оренбургская область", [], 4600, "orenburg.cian.ru", "orenburgskaya_oblast", "orenburgskaya_oblast", 51.7682, 55.0970, 8),
    ("ulyanovsk", "Ульяновская область", [], 4625, "ulyanovsk.cian.ru", "ulyanovskaya_oblast", "ulyanovskaya_oblast", 54.3142, 48.4031, 9),
    ("kurgan", "Курганская область", [], 4586, "kurgan.cian.ru", "kurganskaya_oblast", "kurganskaya_oblast", 55.4410, 65.3411, 8),
    ("kirov", "Кировская область", [], 4581, "kirov.cian.ru", "kirovskaya_oblast", "kirovskaya_oblast", 58.6036, 49.6680, 8),
    ("udmurtia", "Удмуртская Республика", ["удмуртия"], 4624, "izhevsk.cian.ru", "udmurtiya", "udmurtiya", 56.8526, 53.2114, 9),
    ("chuvashia", "Чувашская Республика", ["чувашия"], 4633, "cheboksary.cian.ru", "chuvashiya", "chuvashiya", 56.1439, 47.2489, 9),
    ("mariel", "Республика Марий Эл", ["марий эл"], 4591, "yoshkar-ola.cian.ru", "mariy_el", "mariy_el", 56.6316, 47.8862, 9),
    ("mordovia", "Республика Мордовия", ["мордовия"], 4592, "saransk.cian.ru", "mordoviya", "mordoviya", 54.1874, 45.1839, 9),
    ("komi", "Республика Коми", ["коми"], 4582, "syktyvkar.cian.ru", "komi", "komi", 61.6688, 50.8365, 7),
    ("karelia", "Республика Карелия", ["карелия"], 4579, "petrozavodsk.cian.ru", "kareliya", "kareliya", 61.7850, 34.3469, 8),
    ("pskov", "Псковская область", [], 4605, "pskov.cian.ru", "pskovskaya_oblast", "pskovskaya_oblast", 57.8194, 28.3318, 9),
    ("novgorod", "Новгородская область", [], 4597, "vnovgorod.cian.ru", "novgorodskaya_oblast", "novgorodskaya_oblast", 58.5228, 31.2698, 9),
    ("vologda", "Вологодская область", [], 4566, "vologda.cian.ru", "vologodskaya_oblast", "vologodskaya_oblast", 59.2205, 39.8915, 8),
    ("kostroma", "Костромская область", [], 4583, "kostroma.cian.ru", "kostromskaya_oblast", "kostromskaya_oblast", 57.7679, 40.9269, 9),
    ("ivanovo", "Ивановская область", [], 4570, "ivanovo.cian.ru", "ivanovskaya_oblast", "ivanovskaya_oblast", 56.9998, 40.9728, 9),
    ("smolensk", "Смоленская область", [], 4614, "smolensk.cian.ru", "smolenskaya_oblast", "smolenskaya_oblast", 54.7826, 32.0453, 9),
    ("bryansk", "Брянская область", [], 4562, "bryansk.cian.ru", "bryanskaya_oblast", "bryanskaya_oblast", 53.2436, 34.3634, 9),
    ("orel", "Орловская область", [], 4601, "orel.cian.ru", "orlovskaya_oblast", "orlovskaya_oblast", 52.9708, 36.0643, 9),
    ("buryatia", "Республика Бурятия", ["бурятия"], 4563, "ulan-ude.cian.ru", "buryatiya", "buryatiya", 51.8335, 107.5841, 8),
    ("zabaykalye", "Забайкальский край", [], 5053, "chita.cian.ru", "zabaykalskiy_kray", "zabaykalskiy_kray", 52.0340, 113.4995, 7),
    ("amur", "Амурская область", [], 4556, "blagoveschensk.cian.ru", "amurskaya_oblast", "amurskaya_oblast", 50.2907, 127.5272, 7),
    ("dagestan", "Республика Дагестан", ["дагестан"], 4568, "mahachkala.cian.ru", "dagestan", "dagestan", 42.9849, 47.5047, 8),
    ("chechnya", "Чеченская Республика", ["чечня"], 4631, "grozny.cian.ru", "chechenskaya_respublika", "chechenskaya_respublika", 43.3178, 45.6982, 9),
    ("ossetia", "Северная Осетия — Алания", ["северная осетия", "рсо-алания"], 4613, "vladikavkaz.cian.ru", "severnaya_osetiya", "severnaya_osetiya", 43.0205, 44.6819, 9),
    ("kbr", "Кабардино-Балкария", ["кабардино-балкарская республика", "кбр"], 4573, "nalchik.cian.ru", "kabardino-balkariya", "kabardino-balkariya", 43.4853, 43.6071, 9),
    ("adygea", "Республика Адыгея", ["адыгея"], 4553, "adygea.cian.ru", "adygeya", "adygeya", 44.6098, 40.1007, 9),
    ("kchr", "Карачаево-Черкесия", ["карачаево-черкесская республика", "кчр"], 4578, "kchr.cian.ru", "karachaevo-cherkesiya", "karachaevo-cherkesiya", 44.2269, 42.0483, 9),
    ("kalmykia", "Республика Калмыкия", ["калмыкия"], 4575, "elista.cian.ru", "kalmykiya", "kalmykiya", 46.3078, 44.2701, 8),
    ("nao", "Ненецкий АО", ["нао", "ненецкий автономный округ"], 4595, "nao.cian.ru", "nenetskiy_ao", "nenetskiy_ao", 67.6380, 53.0069, 7),
    ("eao", "Еврейская АО", ["еао", "еврейская автономная область"], 4569, "eao.cian.ru", "evreyskaya_ao", "evreyskaya_ao", 48.7946, 132.9218, 8),
    ("khakassia", "Республика Хакасия", ["хакасия"], 4628, "abakan.cian.ru", "hakasiya", "hakasiya", 53.7212, 91.4424, 8),
    ("tyva", "Республика Тыва", ["тыва", "тува"], 4622, "kyzyl.cian.ru", "tyva", "tyva", 51.7191, 94.4378, 8),
]

FEDERAL_SUBJECTS = {
    k: {
        "key": k,
        "name": name,
        "aliases": [name.lower(), *[a.lower() for a in aliases]],
        "cian_region": c_reg,
        "cian_host": c_host,
        "avito_slug": a_slug,
        "yandex_path": y_path,
        "center": [lat, lon],
        "zoom": zoom,
    }
    for (k, name, aliases, c_reg, c_host, a_slug, y_path, lat, lon, zoom) in _SUBJECT_TUPLES
}


# (id, display_name, subject_key, lat, lon, zoom, cian_region, cian_host, avito_slug, yandex_path, ra, rb, rc, extra_kwargs)
_CITY_TUPLES = [
    # --- Крым и Севастополь ---
    ("yalta", "Ялта", "krym", 44.4952, 34.1663, 13, 184739, "krym.cian.ru", "yalta", "yalta", 1035, 3500, 20000, {"genitive_name": "Ялтинского округа", "in_name": "Ялте", "yandex_rgid": "682310"}),
    ("simferopol", "Симферополь", "krym", 44.9521, 34.1024, 12, 184734, "krym.cian.ru", "simferopol", "simferopol", 1500, 6000, 20000, {"genitive_name": "Симферопольского округа", "in_name": "Симферополе"}),
    ("saki", "Саки", "krym", 45.1336, 33.5772, 13, 184733, "krym.cian.ru", "saki", "saki", 1000, 3500, 15000, {"genitive_name": "Сакского района", "in_name": "Саках"}),
    ("sevastopol", "Севастополь", "sevastopol", 44.6166, 33.5254, 12, 184723, "sevastopol.cian.ru", "sevastopol", "sevastopol", 2000, 8000, 25000, {"genitive_name": "Севастополя", "in_name": "Севастополе"}),
    ("alushta", "Алушта", "krym", 44.6764, 34.4100, 13, 184725, "krym.cian.ru", "alushta", "alushta", 1200, 3500, 18000, {"genitive_name": "Алуштинского округа", "in_name": "Алуште"}),
    ("evpatoria", "Евпатория", "krym", 45.1904, 33.3669, 13, 184730, "krym.cian.ru", "evpatoriya", "evpatoriya", 1500, 4500, 15000, {"genitive_name": "Евпаторийского округа", "in_name": "Евпатории"}),
    ("feodosia", "Феодосия", "krym", 45.0319, 35.3824, 13, 184737, "krym.cian.ru", "feodosiya", "feodosiya", 1500, 4500, 18000, {"genitive_name": "Феодосийского округа", "in_name": "Феодосии"}),
    ("kerch", "Керчь", "krym", 45.3573, 36.4683, 12, 184731, "krym.cian.ru", "kerch", "kerch", 1800, 6000, 18000, {"genitive_name": "Керчи", "in_name": "Керчи"}),
    ("bakhchisaray", "Бахчисарай", "krym", 44.7528, 33.8608, 13, 184727, "krym.cian.ru", "bahchisaray", "bahchisaray", 1000, 3500, 15000, {"genitive_name": "Бахчисарайского района", "in_name": "Бахчисарае"}),
    ("sudak", "Судак", "krym", 44.8505, 34.9762, 13, 184736, "krym.cian.ru", "sudak", "sudak", 1000, 3500, 15000, {"genitive_name": "Судакского округа", "in_name": "Судаке"}),
    ("dzhankoy", "Джанкой", "krym", 45.7091, 34.3936, 13, 184729, "krym.cian.ru", "dzhankoy", "dzhankoy", 1000, 3500, 15000, {}),
    ("krasnoperekopsk", "Красноперекопск", "krym", 45.9519, 33.7942, 13, 181462, "krym.cian.ru", "krasnoperekopsk", "krasnoperekopsk", 1000, 3000, 10000, {}),
    ("armyansk", "Армянск", "krym", 46.1072, 33.6947, 13, 181462, "krym.cian.ru", "armyansk", "armyansk", 1000, 3000, 10000, {}),
    ("belogorsk", "Белогорск", "krym", 45.0545, 34.6019, 13, 181462, "krym.cian.ru", "belogorsk", "belogorsk", 1000, 3000, 10000, {}),
    ("schelkino", "Щёлкино", "krym", 45.4292, 35.8224, 13, 181462, "krym.cian.ru", "schelkino", "schelkino", 1000, 3000, 10000, {}),
    ("staryy-krym", "Старый Крым", "krym", 45.0289, 35.0875, 13, 181462, "krym.cian.ru", "staryy_krym", "staryy-krym", 1000, 3000, 10000, {}),
    ("alupka", "Алупка", "krym", 44.4197, 34.0431, 13, 181462, "krym.cian.ru", "alupka", "alupka", 1000, 3000, 10000, {}),
    ("inkerman", "Инкерман", "sevastopol", 44.6094, 33.6108, 13, 184723, "sevastopol.cian.ru", "inkerman", "inkerman", 1000, 3000, 10000, {}),
    ("balaklava", "Балаклава", "sevastopol", 44.5028, 33.6003, 13, 184723, "sevastopol.cian.ru", "balaklava", "balaklava", 1000, 3000, 10000, {}),
    ("chernomorskoe", "Черноморское", "krym", 45.5050, 32.7019, 13, 181462, "krym.cian.ru", "chernomorskoe", "chernomorskoe", 1000, 3000, 10000, {}),
    ("razdolnoe", "Раздольное", "krym", 45.7697, 33.4892, 13, 181462, "krym.cian.ru", "razdolnoe", "razdolnoe", 1000, 3000, 10000, {}),
    ("pervomayskoe", "Первомайское", "krym", 45.7161, 33.8586, 13, 181462, "krym.cian.ru", "pervomayskoe", "pervomayskoe", 1000, 3000, 10000, {}),
    ("sovetskiy", "Советский", "krym", 45.3469, 34.9333, 13, 181462, "krym.cian.ru", "sovetskiy", "sovetskiy", 1000, 3000, 10000, {}),
    ("nizhnegorskiy", "Нижнегорский", "krym", 45.4425, 34.7381, 13, 181462, "krym.cian.ru", "nizhnegorskiy", "nizhnegorskiy", 1000, 3000, 10000, {}),
    ("kirovskoe", "Кировское", "krym", 45.2225, 35.2044, 13, 181462, "krym.cian.ru", "kirovskoe", "kirovskoe", 1000, 3000, 10000, {}),
    ("lenino", "Ленино", "krym", 45.2975, 35.7781, 13, 181462, "krym.cian.ru", "lenino", "lenino", 1000, 3000, 10000, {}),
    ("krasnogvardeyskoe", "Красногвардейское", "krym", 45.4950, 34.2947, 13, 181462, "krym.cian.ru", "krasnogvardeyskoe", "krasnogvardeyskoe", 1000, 3000, 10000, {}),
    ("krym-region", "Республика Крым (весь регион)", "krym", 44.9521, 34.1024, 9, 181462, "krym.cian.ru", "respublika_krym", "krym", 5000, 35000, 120000, {"is_region": True, "short_name": "Крым", "in_name": "Крыму", "genitive_name": "Республики Крым"}),

    # --- Краснодарский край ---
    ("sochi", "Сочи", "krasnodar", 43.5855, 39.7231, 12, 4998, "sochi.cian.ru", "sochi", "sochi", 2000, 8000, 30000, {"genitive_name": "Большого Сочи", "in_name": "Сочи"}),
    ("krasnodar", "Краснодар", "krasnodar", 45.0355, 38.9753, 12, 4820, "krasnodar.cian.ru", "krasnodar", "krasnodar", 2000, 9000, 25000, {"genitive_name": "Краснодара", "in_name": "Краснодаре"}),
    ("anapa", "Анапа", "krasnodar", 44.8950, 37.3162, 13, 174191, "anapa.cian.ru", "anapa", "anapa", 1500, 4500, 20000, {"genitive_name": "Анапы", "in_name": "Анапе"}),
    ("gelendzhik", "Геленджик", "krasnodar", 44.5610, 38.0768, 13, 4717, "gelendzhik.cian.ru", "gelendzhik", "gelendzhik", 1500, 4500, 20000, {"genitive_name": "Геленджика", "in_name": "Геленджике"}),
    ("novorossiysk", "Новороссийск", "krasnodar", 44.7239, 37.7689, 12, 4896, "novorossiysk.cian.ru", "novorossiysk", "novorossiysk", 1800, 6000, 20000, {"genitive_name": "Новороссийска", "in_name": "Новороссийске"}),
    ("tuapse", "Туапсе", "krasnodar", 44.1046, 39.0772, 13, 4584, "krasnodar.cian.ru", "tuapse", "tuapse", 1200, 4000, 18000, {}),
    ("armavir", "Армавир", "krasnodar", 44.9978, 41.1286, 13, 4584, "krasnodar.cian.ru", "armavir", "armavir", 1500, 4500, 15000, {}),
    ("adler", "Адлер", "krasnodar", 43.4285, 39.9239, 13, 4998, "sochi.cian.ru", "sochi", "sochi", 1500, 4500, 15000, {}),
    ("goryachiy-klyuch", "Горячий Ключ", "krasnodar", 44.6339, 39.1361, 13, 4584, "krasnodar.cian.ru", "goryachiy_klyuch", "goryachiy_klyuch", 1000, 3500, 15000, {}),

    # --- Столицы и ЦФО ---
    ("moscow", "Москва", "moscow", 55.7558, 37.6173, 11, 1, "www.cian.ru", "moskva", "moskva", 2500, 15000, 35000, {"genitive_name": "Москвы", "in_name": "Москве"}),
    ("spb", "Санкт-Петербург", "spb", 59.9343, 30.3351, 11, 2, "spb.cian.ru", "sankt-peterburg", "sankt-peterburg", 2500, 14000, 35000, {"short_name": "СПб", "genitive_name": "Санкт-Петербурга", "in_name": "Санкт-Петербурге"}),
    ("voronezh", "Воронеж", "voronezh", 51.6608, 39.2003, 12, 4713, "voronezh.cian.ru", "voronezh", "voronezh", 2000, 8000, 25000, {"genitive_name": "Воронежа", "in_name": "Воронеже"}),
    ("tver", "Тверь", "tver", 56.8587, 35.9176, 12, 176083, "tver.cian.ru", "tver", "tver", 1500, 6000, 20000, {"genitive_name": "Твери", "in_name": "Твери"}),
    ("yaroslavl", "Ярославль", "yaroslavl", 57.6261, 39.8845, 12, 5075, "yaroslavl.cian.ru", "yaroslavl", "yaroslavl", 1800, 7000, 20000, {"in_name": "Ярославле"}),
    ("tula", "Тула", "tula", 54.1931, 37.6173, 12, 5020, "tula.cian.ru", "tula", "tula", 1800, 6500, 20000, {"in_name": "Туле"}),
    ("kaluga", "Калуга", "kaluga", 54.5138, 36.2612, 12, 4780, "kaluga.cian.ru", "kaluga", "kaluga", 1500, 6000, 20000, {"in_name": "Калуге"}),
    ("ryazan", "Рязань", "ryazan", 54.6292, 39.7364, 12, 4963, "ryazan.cian.ru", "ryazan", "ryazan", 1800, 6500, 20000, {"in_name": "Рязани"}),
    ("vladimir", "Владимир", "vladimir", 56.1290, 40.4066, 12, 4703, "vladimir.cian.ru", "vladimir", "vladimir", 1500, 5500, 18000, {"in_name": "Владимире"}),
    ("belgorod", "Белгород", "belgorod", 50.5954, 36.5873, 12, 4671, "belgorod.cian.ru", "belgorod", "belgorod", 1500, 5500, 18000, {"in_name": "Белгороде"}),
    ("kursk", "Курск", "kursk", 51.7304, 36.1926, 12, 4835, "kursk.cian.ru", "kursk", "kursk", 1500, 6000, 18000, {"in_name": "Курске"}),
    ("lipetsk", "Липецк", "lipetsk", 52.6122, 39.5981, 12, 4847, "lipetsk.cian.ru", "lipetsk", "lipetsk", 1800, 6500, 20000, {"in_name": "Липецке"}),
    ("tambov", "Тамбов", "tambov", 52.7212, 41.4523, 12, 5011, "tambov.cian.ru", "tambov", "tambov", 1500, 5500, 18000, {"in_name": "Тамбове"}),
    ("smolensk", "Смоленск", "smolensk", 54.7826, 32.0453, 12, 4987, "smolensk.cian.ru", "smolensk", "smolensk", 1500, 6000, 18000, {"in_name": "Смоленске"}),
    ("bryansk", "Брянск", "bryansk", 53.2436, 34.3634, 12, 4691, "bryansk.cian.ru", "bryansk", "bryansk", 1800, 7000, 20000, {"in_name": "Брянске"}),
    ("orel", "Орёл", "orel", 52.9708, 36.0643, 12, 175604, "orel.cian.ru", "orel", "orel", 1500, 5500, 18000, {"in_name": "Орле"}),
    ("kostroma", "Кострома", "kostroma", 57.7679, 40.9269, 12, 175050, "kostroma.cian.ru", "kostroma", "kostroma", 1500, 5500, 18000, {"in_name": "Костроме"}),
    ("ivanovo", "Иваново", "ivanovo", 56.9998, 40.9728, 12, 4767, "ivanovo.cian.ru", "ivanovo", "ivanovo", 1500, 5500, 18000, {"in_name": "Иваново"}),
    ("balashikha", "Балашиха", "mosobl", 55.7963, 37.9382, 12, 174292, "www.cian.ru", "balashiha", "balashiha", 1500, 6000, 18000, {}),
    ("khimki", "Химки", "mosobl", 55.8894, 37.4450, 13, 5044, "www.cian.ru", "himki", "himki", 1500, 5000, 15000, {}),
    ("podolsk", "Подольск", "mosobl", 55.4312, 37.5447, 13, 4935, "www.cian.ru", "podolsk", "podolsk", 1500, 5500, 18000, {}),
    ("mytishchi", "Мытищи", "mosobl", 55.9105, 37.7364, 13, 175378, "www.cian.ru", "mytischi", "mytischi", 1500, 5000, 15000, {}),
    ("korolev", "Королёв", "mosobl", 55.9162, 37.8545, 13, 4813, "www.cian.ru", "korolev", "korolev", 1500, 5000, 15000, {}),

    # --- Север, Ямал, Чукотка, Дальний Восток ---
    ("novy-urengoy", "Новый Уренгой", "yanao", 66.0839, 76.6810, 12, 4635, "yanao.cian.ru", "novyy_urengoy", "novyy_urengoy", 1500, 5000, 20000, {"genitive_name": "Нового Уренгоя", "in_name": "Новом Уренгое"}),
    ("anadyr", "Анадырь", "chukotka", 64.7337, 177.5103, 13, 4648, "chukotka.cian.ru", "anadyr", "anadyr", 1000, 3500, 15000, {"genitive_name": "Анадыря", "in_name": "Анадыре"}),
    ("salekhard", "Салехард", "yanao", 66.5299, 66.6145, 13, 4965, "yanao.cian.ru", "salehard", "salehard", 1200, 4000, 15000, {"in_name": "Салехарде"}),
    ("noyabrsk", "Ноябрьск", "yanao", 63.2016, 75.4517, 12, 4635, "yanao.cian.ru", "noyabrsk", "noyabrsk", 1500, 5000, 18000, {"in_name": "Ноябрьске"}),
    ("nadym", "Надым", "yanao", 65.5333, 72.5167, 13, 4635, "yanao.cian.ru", "nadym", "nadym", 1200, 4000, 15000, {}),
    ("surgut", "Сургут", "hmao", 61.2540, 73.3962, 12, 5003, "hmao.cian.ru", "surgut", "surgut", 2000, 7000, 20000, {"in_name": "Сургуте"}),
    ("khanty-mansiysk", "Ханты-Мансийск", "hmao", 61.0032, 69.0189, 13, 5041, "hmao.cian.ru", "hanty-mansiysk", "hanty-mansiysk", 1500, 5000, 18000, {}),
    ("nizhnevartovsk", "Нижневартовск", "hmao", 60.9385, 76.5589, 12, 4629, "hmao.cian.ru", "nizhnevartovsk", "nizhnevartovsk", 1500, 6000, 18000, {}),
    ("murmansk", "Мурманск", "murmansk", 68.9707, 33.0749, 12, 4871, "murmansk.cian.ru", "murmansk", "murmansk", 1800, 6500, 20000, {"in_name": "Мурманске"}),
    ("arkhangelsk", "Архангельск", "arkhangelsk", 64.5399, 40.5158, 12, 4658, "arkhangelsk.cian.ru", "arhangelsk", "arhangelsk", 1800, 7000, 20000, {"in_name": "Архангельске"}),
    ("syktyvkar", "Сыктывкар", "komi", 61.6688, 50.8365, 12, 5006, "syktyvkar.cian.ru", "syktyvkar", "syktyvkar", 1500, 6000, 18000, {"in_name": "Сыктывкаре"}),
    ("petrozavodsk", "Петрозаводск", "karelia", 61.7850, 34.3469, 12, 4930, "petrozavodsk.cian.ru", "petrozavodsk", "petrozavodsk", 1500, 6000, 18000, {"in_name": "Петрозаводске"}),
    ("naryan-mar", "Нарьян-Мар", "nao", 67.6380, 53.0069, 13, 4876, "nao.cian.ru", "naryan-mar", "naryan-mar", 1000, 3500, 15000, {}),
    ("yakutsk", "Якутск", "sakha", 62.0397, 129.7422, 12, 5073, "yakutia.cian.ru", "yakutsk", "yakutsk", 1800, 7000, 20000, {"in_name": "Якутске"}),
    ("magadan", "Магадан", "magadan", 59.5612, 150.8301, 13, 4852, "magadan.cian.ru", "magadan", "magadan", 1200, 4500, 15000, {"in_name": "Магадане"}),
    ("petropavlovsk-kamchatsky", "Петропавловск-Камчатский", "kamchatka", 53.0370, 158.6559, 12, 4931, "kamchatka.cian.ru", "petropavlovsk-kamchatskiy", "petropavlovsk-kamchatskiy", 1500, 6000, 20000, {}),
    ("yuzhno-sakhalinsk", "Южно-Сахалинск", "sakhalin", 46.9591, 142.7381, 12, 5069, "sakhalin.cian.ru", "yuzhno-sahalinsk", "yuzhno-sahalinsk", 1500, 6000, 18000, {}),
    ("vladivostok", "Владивосток", "primorye", 43.1155, 131.8855, 12, 4701, "vladivostok.cian.ru", "vladivostok", "vladivostok", 2000, 8000, 25000, {"in_name": "Владивостоке"}),
    ("khabarovsk", "Хабаровск", "khabarovsk", 48.4827, 135.0838, 12, 5039, "khabarovsk.cian.ru", "habarovsk", "habarovsk", 2000, 8000, 25000, {"in_name": "Хабаровске"}),
    ("blagoveshchensk", "Благовещенск", "amur", 50.2907, 127.5272, 12, 4683, "blagoveschensk.cian.ru", "blagoveschensk", "blagoveschensk", 1500, 5500, 18000, {}),
    ("birobidzhan", "Биробиджан", "eao", 48.7946, 132.9218, 13, 4682, "eao.cian.ru", "birobidzhan", "birobidzhan", 1200, 4000, 15000, {}),

    # --- Миллионники, Поволжье, Юг, Урал, Сибирь ---
    ("rostov-na-donu", "Ростов-на-Дону", "rostov", 47.2357, 39.7015, 12, 4959, "rostov.cian.ru", "rostov-na-donu", "rostov-na-donu", 2000, 8500, 25000, {"in_name": "Ростове-на-Дону"}),
    ("kazan", "Казань", "tatarstan", 55.7961, 49.1064, 12, 4777, "kazan.cian.ru", "kazan", "kazan", 2000, 9000, 25000, {"in_name": "Казани"}),
    ("ekaterinburg", "Екатеринбург", "sverdlovsk", 56.8389, 60.6057, 12, 4743, "ekb.cian.ru", "ekaterinburg", "ekaterinburg", 2000, 9000, 25000, {"in_name": "Екатеринбурге"}),
    ("novosibirsk", "Новосибирск", "novosibirsk", 55.0084, 82.9357, 12, 4897, "nsk.cian.ru", "novosibirsk", "novosibirsk", 2000, 9500, 25000, {"in_name": "Новосибирске"}),
    ("nizhny-novgorod", "Нижний Новгород", "nizhny", 56.3269, 44.0059, 12, 4885, "nn.cian.ru", "nizhniy_novgorod", "nizhniy_novgorod", 2000, 9000, 25000, {"in_name": "Нижнем Новгороде"}),
    ("samara", "Самара", "samara", 53.1959, 50.1002, 12, 4966, "samara.cian.ru", "samara", "samara", 2000, 8500, 25000, {"in_name": "Самаре"}),
    ("tolyatti", "Тольятти", "samara", 53.5078, 49.4204, 12, 5015, "samara.cian.ru", "tolyatti", "tolyatti", 1800, 7500, 20000, {}),
    ("ufa", "Уфа", "bashkortostan", 54.7388, 55.9721, 12, 176245, "ufa.cian.ru", "ufa", "ufa", 2000, 9000, 25000, {"in_name": "Уфе"}),
    ("perm", "Пермь", "perm", 58.0105, 56.2502, 12, 4927, "perm.cian.ru", "perm", "perm", 2000, 8500, 25000, {"in_name": "Перми"}),
    ("volgograd", "Волгоград", "volgograd", 48.7080, 44.5133, 12, 4704, "volgograd.cian.ru", "volgograd", "volgograd", 2000, 9000, 25000, {"in_name": "Волгограде"}),
    ("krasnoyarsk", "Красноярск", "krasnoyarsk", 56.0153, 92.8932, 12, 4827, "krasnoyarsk.cian.ru", "krasnoyarsk", "krasnoyarsk", 2000, 8500, 25000, {"in_name": "Красноярске"}),
    ("chelyabinsk", "Челябинск", "chelyabinsk", 55.1644, 61.4368, 12, 5048, "chelyabinsk.cian.ru", "chelyabinsk", "chelyabinsk", 2000, 8500, 25000, {"in_name": "Челябинске"}),
    ("omsk", "Омск", "omsk", 54.9885, 73.3242, 12, 4914, "omsk.cian.ru", "omsk", "omsk", 2000, 8500, 25000, {"in_name": "Омске"}),
    ("tyumen", "Тюмень", "tyumen", 57.1522, 65.5272, 12, 5024, "tyumen.cian.ru", "tyumen", "tyumen", 2000, 8000, 25000, {"in_name": "Тюмени"}),
    ("kaliningrad", "Калининград", "kaliningrad", 54.7104, 20.4522, 12, 4778, "kaliningrad.cian.ru", "kaliningrad", "kaliningrad", 1800, 6500, 22000, {"in_name": "Калининграде"}),
    ("saratov", "Саратов", "saratov", 51.5336, 46.0343, 12, 4969, "saratov.cian.ru", "saratov", "saratov", 2000, 8000, 22000, {"in_name": "Саратове"}),
    ("penza", "Пенза", "penza", 53.1959, 45.0183, 12, 4923, "penza.cian.ru", "penza", "penza", 1500, 6500, 20000, {"in_name": "Пензе"}),
    ("astrakhan", "Астрахань", "astrakhan", 46.3497, 48.0408, 12, 4660, "astrakhan.cian.ru", "astrahan", "astrahan", 1800, 6500, 20000, {"in_name": "Астрахани"}),
    ("orenburg", "Оренбург", "orenburg", 51.7682, 55.0970, 12, 4915, "orenburg.cian.ru", "orenburg", "orenburg", 1800, 6500, 20000, {"in_name": "Оренбурге"}),
    ("ulyanovsk", "Ульяновск", "ulyanovsk", 54.3142, 48.4031, 12, 5027, "ulyanovsk.cian.ru", "ulyanovsk", "ulyanovsk", 1800, 7000, 20000, {"in_name": "Ульяновске"}),
    ("kurgan", "Курган", "kurgan", 55.4410, 65.3411, 12, 4834, "kurgan.cian.ru", "kurgan", "kurgan", 1500, 5500, 18000, {"in_name": "Кургане"}),
    ("kirov", "Киров", "kirov", 58.6036, 49.6680, 12, 4800, "kirov.cian.ru", "kirov", "kirov", 1500, 6000, 20000, {"in_name": "Кирове"}),
    ("izhevsk", "Ижевск", "udmurtia", 56.8526, 53.2114, 12, 4770, "izhevsk.cian.ru", "izhevsk", "izhevsk", 1800, 6500, 20000, {"in_name": "Ижевске"}),
    ("cheboksary", "Чебоксары", "chuvashia", 56.1439, 47.2489, 12, 5047, "cheboksary.cian.ru", "cheboksary", "cheboksary", 1500, 6000, 18000, {"in_name": "Чебоксарах"}),
    ("yoshkar-ola", "Йошкар-Ола", "mariel", 56.6316, 47.8862, 12, 4776, "yoshkar-ola.cian.ru", "yoshkar-ola", "yoshkar-ola", 1500, 5500, 18000, {}),
    ("saransk", "Саранск", "mordovia", 54.1874, 45.1839, 12, 4967, "saransk.cian.ru", "saransk", "saransk", 1500, 5500, 18000, {}),
    ("pskov", "Псков", "pskov", 57.8194, 28.3318, 12, 4946, "pskov.cian.ru", "pskov", "pskov", 1500, 5500, 18000, {"in_name": "Пскове"}),
    ("veliky-novgorod", "Великий Новгород", "novgorod", 58.5228, 31.2698, 12, 4694, "vnovgorod.cian.ru", "velikiy_novgorod", "velikiy_novgorod", 1500, 5500, 18000, {}),
    ("vologda", "Вологда", "vologda", 59.2205, 39.8915, 12, 4708, "vologda.cian.ru", "vologda", "vologda", 1500, 5500, 18000, {"in_name": "Вологде"}),
    ("cherepovets", "Череповец", "vologda", 59.1266, 37.9092, 12, 5050, "vologda.cian.ru", "cherepovets", "cherepovets", 1500, 6000, 18000, {}),
    ("stavropol", "Ставрополь", "stavropol", 45.0445, 41.9691, 12, 5001, "stavropol.cian.ru", "stavropol", "stavropol", 1800, 6500, 20000, {"in_name": "Ставрополе"}),
    ("pyatigorsk", "Пятигорск", "stavropol", 44.0486, 43.0594, 13, 4615, "stavropol.cian.ru", "pyatigorsk", "pyatigorsk", 1500, 5000, 18000, {}),
    ("kislovodsk", "Кисловодск", "stavropol", 43.9055, 42.7168, 13, 4615, "stavropol.cian.ru", "kislovodsk", "kislovodsk", 1200, 4000, 15000, {}),
    ("barnaul", "Барнаул", "altai", 53.3548, 83.7698, 12, 4668, "barnaul.cian.ru", "barnaul", "barnaul", 1800, 7000, 20000, {"in_name": "Барнауле"}),
    ("kemerovo", "Кемерово", "kemerovo", 55.3547, 86.0873, 12, 4795, "kemerovo.cian.ru", "kemerovo", "kemerovo", 1800, 7000, 20000, {}),
    ("novokuznetsk", "Новокузнецк", "kemerovo", 53.7575, 87.1360, 12, 4894, "kemerovo.cian.ru", "novokuznetsk", "novokuznetsk", 1800, 7500, 20000, {}),
    ("tomsk", "Томск", "tomsk", 56.4846, 84.9476, 12, 5016, "tomsk.cian.ru", "tomsk", "tomsk", 1800, 6500, 20000, {"in_name": "Томске"}),
    ("irkutsk", "Иркутск", "irkutsk", 52.2869, 104.3050, 12, 4774, "irkutsk.cian.ru", "irkutsk", "irkutsk", 1800, 7000, 22000, {"in_name": "Иркутске"}),
    ("ulan-ude", "Улан-Удэ", "buryatia", 51.8335, 107.5841, 12, 5026, "ulan-ude.cian.ru", "ulan-ude", "ulan-ude", 1800, 6500, 20000, {}),
    ("chita", "Чита", "zabaykalye", 52.0340, 113.4995, 12, 5053, "chita.cian.ru", "chita", "chita", 1500, 6000, 20000, {}),
    ("abakan", "Абакан", "khakassia", 53.7212, 91.4424, 12, 4638, "abakan.cian.ru", "abakan", "abakan", 1500, 5000, 18000, {}),
    ("kyzyl", "Кызыл", "tyva", 51.7191, 94.4378, 13, 4837, "kyzyl.cian.ru", "kyzyl", "kyzyl", 1200, 4500, 15000, {}),
    ("makhachkala", "Махачкала", "dagestan", 42.9849, 47.5047, 12, 4857, "mahachkala.cian.ru", "mahachkala", "mahachkala", 1800, 6500, 20000, {}),
    ("grozny", "Грозный", "chechnya", 43.3178, 45.6982, 12, 4723, "grozny.cian.ru", "groznyy", "groznyy", 1800, 6000, 20000, {}),
    ("vladikavkaz", "Владикавказ", "ossetia", 43.0205, 44.6819, 12, 4702, "vladikavkaz.cian.ru", "vladikavkaz", "vladikavkaz", 1500, 5500, 18000, {}),
    ("nalchik", "Нальчик", "kbr", 43.4853, 43.6071, 13, 4875, "nalchik.cian.ru", "nalchik", "nalchik", 1500, 5000, 18000, {}),
    ("maykop", "Майкоп", "adygea", 44.6098, 40.1007, 13, 4855, "adygea.cian.ru", "maykop", "maykop", 1500, 5000, 18000, {}),
    ("cherkessk", "Черкесск", "kchr", 44.2269, 42.0483, 13, 5051, "kchr.cian.ru", "cherkessk", "cherkessk", 1200, 4500, 15000, {}),
    ("elista", "Элиста", "kalmykia", 46.3078, 44.2701, 13, 5065, "elista.cian.ru", "elista", "elista", 1200, 4500, 15000, {}),
]


def _make_entry(t):
    cid, name, skey, lat, lon, zoom, c_reg, c_host, a_slug, y_path, ra, rb, rc, extra = t
    subj = FEDERAL_SUBJECTS.get(skey)
    subj_name = subj["name"] if subj else ""
    short = extra.get("short_name") or name
    is_region = bool(extra.get("is_region", False))
    strip = ["россия", short.lower()]
    if subj_name and subj_name.lower() not in strip:
        strip.append(subj_name.lower())
    entry = {
        "id": cid,
        "display_name": name,
        "short_name": short,
        "subject_key": skey,
        "subject": subj_name,
        "is_region": is_region,
        "genitive_name": extra.get("genitive_name") or name,
        "in_name": extra.get("in_name") or name,
        "center": [lat, lon],
        "zoom": zoom,
        "address_strip_terms": strip,
        "zone_a_radius_m": ra,
        "zone_b_radius_m": rb,
        "zone_c_radius_m": rc,
        "sites": {
            "cian": {"region": c_reg, "host": c_host},
            "avito": {"search_url": f"https://www.avito.ru/{a_slug}/kvartiry/prodam", "strict_prefix": not is_region},
            "yandex": {"region_path": y_path, "city_rgid": str(extra.get("yandex_rgid") or "")},
        },
        "source": "catalog",
    }
    return entry


CATALOG_ENTRIES = [_make_entry(t) for t in _CITY_TUPLES]
_CATALOG_MAP = {e["id"]: e for e in CATALOG_ENTRIES}


def get_entry(catalog_id: str):
    return _CATALOG_MAP.get(str(catalog_id or "").strip().lower())


def find_subject(state_name: str):
    s = str(state_name or "").strip().lower()
    if not s:
        return None
    for subj in FEDERAL_SUBJECTS.values():
        if s == subj["name"].lower() or s in subj["aliases"]:
            return subj
    for subj in FEDERAL_SUBJECTS.values():
        if any(a in s or s in a for a in subj["aliases"]):
            return subj
    return None


def nearest_subject(lat: float, lon: float):
    best, best_d = None, 1e18
    for subj in FEDERAL_SUBJECTS.values():
        clat, clon = subj["center"]
        d = geo.haversine_m(lat, lon, clat, clon)
        if d < best_d:
            best_d = d
            best = subj
    return best


def nearest_city(lat: float, lon: float, max_dist_m: float = 10000.0):
    """Возвращает (запись города, расстояние_м) для ближайшего не-регионального города в пределах max_dist_m."""
    best, best_d = None, float(max_dist_m)
    for e in CATALOG_ENTRIES:
        if e.get("is_region"):
            continue
        clat, clon = e["center"]
        d = geo.haversine_m(lat, lon, clat, clon)
        if d <= best_d:
            best_d = d
            best = e
    return (best, best_d) if best is not None else (None, None)


def cities_in_bounds(min_lat: float, max_lat: float, min_lon: float, max_lon: float, poly=None, center=None, radius_m=None):
    """Возвращает записи городов из каталога, попадающие внутрь полигона, круга или bbox."""
    out = []
    for e in CATALOG_ENTRIES:
        if e.get("is_region"):
            continue
        clat, clon = e["center"]
        if poly and len(poly) >= 3:
            if geo._in_polygon(clat, clon, poly):
                out.append(e)
        elif center is not None and radius_m is not None:
            if geo.haversine_m(clat, clon, float(center[0]), float(center[1])) <= float(radius_m):
                out.append(e)
        elif min_lat <= clat <= max_lat and min_lon <= clon <= max_lon:
            out.append(e)
    return out


def search_entries(query: str, limit: int = 12):
    q = str(query or "").strip().lower()
    if not q:
        return list(CATALOG_ENTRIES[:limit])
    scored = []
    for e in CATALOG_ENTRIES:
        dn = e["display_name"].lower()
        sn = e["short_name"].lower()
        sj = (e.get("subject") or "").lower()
        eid = e["id"].lower()
        if dn == q or sn == q or eid == q:
            rank = 0
        elif dn.startswith(q) or sn.startswith(q):
            rank = 1
        elif q in dn or q in sn:
            rank = 2
        elif q in sj:
            rank = 3
        else:
            continue
        scored.append((rank, 1 if e.get("is_region") else 0, len(dn), e))
    scored.sort(key=lambda x: (x[0], x[1], x[2]))
    return [x[3] for x in scored[:limit]]

"use strict";
const SRC = { cian: "ЦИАН", avito: "Авито", yandex: "Яндекс" };
const ZONE = { A: "Зона A", B: "Город", C: "Пригороды" };
const ZONE_SHORT = { A: "Зона A", B: "Город", C: "Пригород" };
const RENO = { design: "дизайнерский ремонт", euro: "евроремонт", cosmetic: "косметический ремонт", old: "старый ремонт",
  finish: "чистовая отделка", none: "без ремонта", any: "с ремонтом" };
const RENO_RANK = { design: 6, euro: 5, cosmetic: 4, finish: 3, old: 2, any: 1 };
const SELLER = { owner: "собственник", agent: "агент", developer: "застройщик" };
const STATE = { running: "идёт сбор", paused: "пауза", done: "готово", partial: "неполный", error: "ошибка", blocked: "блокировка", stopped: "остановлен", interrupted: "прерван" };
const STATE_TIP = {
  done: "Выдача прочитана полностью; пропавшие из поиска объявления проверены на сайте",
  partial: "Сбор закончился, но выдаче нельзя доверять полностью (не все страницы, сайт отдал меньше заявленного или из поиска пропало слишком много). Новые и изменённые цены записаны, а снятые с продажи не проверялись — подробности в итоге и журнале прогона",
  error: "Сбор прерван ошибкой (сайт не ответил, страница пришла пустой и т.п.). Снятые не проверялись. Подробности — в журнале прогона",
  blocked: "Сайт заблокировал доступ (капча не пройдена, ограничение IP). Снятые не проверялись",
  stopped: "Остановлено вручную или при закрытии программы",
  interrupted: "Сбор не доведён до конца: программа закрылась во время него. Данные, которые он успел записать, в базе есть, но выдача прочитана не вся",
};
const VIEW_TITLE = { dashboard: "Дашборд", cards: "Подборка", table: "Таблица", changes: "Изменения", map: "Карта", runs: "Прогоны", imports: "Импорт", settings: "Настройки" };
const ICON = {
  pin: '<svg viewBox="0 0 24 24"><path d="M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0 1 13 0c0 5.4-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.3"/></svg>',
  ext: '<svg viewBox="0 0 24 24"><path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/></svg>',
  noext: '<svg viewBox="0 0 24 24"><path d="M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5M14 4h6v6M4 4l16 16"/></svg>',
  map: '<svg viewBox="0 0 24 24"><circle cx="12" cy="10" r="2.5"/><path d="M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0 1 13 0c0 5.4-6.5 11-6.5 11z"/></svg>',
  heart: '<svg viewBox="0 0 24 24"><path d="M12 20s-7.5-4.6-7.5-10.2A4.3 4.3 0 0 1 12 7.2a4.3 4.3 0 0 1 7.5 2.6C19.5 15.4 12 20 12 20z"/></svg>',
  dislike: '<svg viewBox="0 0 24 24"><path d="M10 14.5v4.3a2.2 2.2 0 0 0 4 1.2l3.6-5.5V4H8.4a2 2 0 0 0-2 1.6l-1.3 6.6a2 2 0 0 0 2 2.3zM17.6 4h2.4v10.5h-2.4"/></svg>',
  refresh: '<svg viewBox="0 0 24 24"><path d="M19.5 12a7.5 7.5 0 1 1-2.2-5.3M19.5 4.5v4.3h-4.3"/></svg>',
  warn: '<svg viewBox="0 0 24 24"><path d="M12 4 2.8 19.5h18.4z"/><path d="M12 10v4.5M12 17.2v.1"/></svg>',
  ok: '<svg viewBox="0 0 24 24"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>',
  down: '<svg viewBox="0 0 24 24"><path d="M12 4v12M7 11l5 5 5-5M5 20h14"/></svg>',
  up: '<svg viewBox="0 0 24 24"><path d="M12 16V4M7 9l5-5 5 5M5 20h14"/></svg>',
  folder: '<svg viewBox="0 0 24 24"><path d="M3.5 6.5a1.5 1.5 0 0 1 1.5-1.5h4.5l2 2.5H19a1.5 1.5 0 0 1 1.5 1.5v8.5A1.5 1.5 0 0 1 19 19H5a1.5 1.5 0 0 1-1.5-1.5z"/></svg>',
  trash: '<svg viewBox="0 0 24 24"><path d="M4.5 7h15M9.5 7V5.2c0-.7.5-1.2 1.2-1.2h2.6c.7 0 1.2.5 1.2 1.2V7M6.5 7l.8 11.6c.1 1 .9 1.9 2 1.9h5.4c1.1 0 1.9-.9 2-1.9L17.5 7M10 11v6M14 11v6"/></svg>',
  bell: '<svg viewBox="0 0 24 24"><path d="M6 16.5V11a6 6 0 0 1 12 0v5.5l1.5 2h-15zM10 20.5a2.2 2.2 0 0 0 4 0"/></svg>',
  bellOff: '<svg viewBox="0 0 24 24"><path d="M6 16.5V11a6 6 0 0 1 9.4-4.9M18 11v5.5l1.5 2h-15M10 20.5a2.2 2.2 0 0 0 4 0M4 4l16 16"/></svg>',
  list: '<svg viewBox="0 0 24 24"><path d="M8 6h12M8 12h12M8 18h12M4 6h.01M4 12h.01M4 18h.01"/></svg>',
  chart: '<svg viewBox="0 0 24 24"><path d="M4 19h16M6 15l4-4 3 3 5-6"/></svg>',
  img: '<svg viewBox="0 0 24 24"><rect x="3.5" y="5" width="17" height="14" rx="2"/><circle cx="9" cy="10" r="1.6"/><path d="m4 17 5-4.5 4 3.5 3-2.5 4 3.5"/></svg>',
  share: '<svg viewBox="0 0 24 24"><path d="M12 15V4M8 8l4-4 4 4M5 15v4a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-4"/></svg>',
  note: '<svg viewBox="0 0 24 24"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/></svg>',
  merge: '<svg viewBox="0 0 24 24"><path d="M10 13a5 5 0 0 0 7.1 0l2.1-2.1a5 5 0 0 0-7.1-7.1L10.8 5"/><path d="M14 11a5 5 0 0 0-7.1 0l-2.1 2.1a5 5 0 0 0 7.1 7.1L13.2 19"/></svg>',
  unmerge: '<svg viewBox="0 0 24 24"><path d="M9.5 6.5 11 5a4.5 4.5 0 0 1 6.4 6.4L15.9 13"/><path d="M14.5 17.5 13 19a4.5 4.5 0 0 1-6.4-6.4L8.1 11"/><path d="M8 4v2.5M4 8h2.5M16 17.5V20M17.5 16H20"/></svg>',
  spot: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2.2"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3"/></svg>',
};

let LASTRUN = {}, ALL = [], OBJS = [], SETTINGS = null, BOUNDARIES = null, SESSIONS = { active_id: "yalta-default", sessions: [] }, SHOW_BC = false, view = "cards", jAfter = 0, lastStates = {};
const EXPORT_PICK = new Set();
let IMP_BATCH_ID = null, IMP_FILTER = "all", IMP_DETAIL = null, IMP_HIGHLIGHT_ID = null;
let LAN_SUM = { enabled: false, listening: false, online_peers: 0, inbox_count: 0, outbox_count: 0, history_unread: 0, history_rev: 0, data_rev: 0, newer_db_peer: null };
let lanPinTimer = null, lanDiscTimer = null, lanPollInit = false, LAN_CACHE = null, lanAfter = 0, SPOTLIGHT = null, dismissedFreshDb = "";
let LAN_HIST_ITEMS = [], LAN_HIST_OPEN = false, EVENT_FOCUS = null;
const canSpotlight = () => !!(LAN_SUM && LAN_SUM.enabled && (LAN_SUM.online_peers || 0) > 0);
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const NF_INT = new Intl.NumberFormat("ru-RU");
const NF_MLN = new Intl.NumberFormat("ru-RU", { minimumFractionDigits: 1, maximumFractionDigits: 2 });
const NF_MB = new Intl.NumberFormat("ru-RU", { maximumFractionDigits: 1 });
const DF_SHORT = new Intl.DateTimeFormat("ru-RU", { day: "numeric", month: "short" });
const DF_DTT = new Intl.DateTimeFormat("ru-RU", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
const fmt = n => n == null || !isFinite(n) ? "—" : NF_INT.format(Math.round(n));
const mln = n => n == null || !isFinite(n) ? "—" : NF_MLN.format(n / 1e6);
const api = async (url, opts) => {
  const r = await fetch(url, opts);
  const j = await r.json().catch(() => ({}));
  if (!r.ok) {
    const d = j.detail;
    const msg = (d && typeof d === "object") ? (d.message || d.code || `Ошибка ${r.status}`) : (d || `Ошибка ${r.status}`);
    const err = new Error(msg);
    if (d && typeof d === "object" && d.code) err.code = d.code;
    throw err;
  }
  return j;
};
const post = (url, body) => api(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
const dt = s => s ? DF_SHORT.format(new Date(s)) : "";
const dtt = s => s ? DF_DTT.format(new Date(s)) : "";
const fileName = p => String(p || "").split(/[\\/]/).pop();   // в уведомлении — имя файла: весь путь в него не влезает
const bkLabel = n => fileName(n).replace(/_\d{4}-\d{2}-\d{2}_\d{4}\.zip$/, "").replace(/_/g, " ");
const mbs = v => `${NF_MB.format(Number(v))} МБ`;
const localIso = (ms = Date.now()) => { const d = new Date(ms); return new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 19); };
const today = () => localIso().slice(0, 10);
const key = r => `${r.source}:${r.source_id}`;
const desktop = () => window.pywebview && window.pywebview.api;
const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : v; } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* хранилище недоступно */ } },
};
// Первый запуск: в базе нет объявлений, поэтому пуста и вкладка — коротко объясняем, что здесь будет
const TAB_ABOUT = {
  cards: "Карточки найденных объектов: фото, цена и её история по каждому сайту, адрес, параметры, ремонт. Рядом карта — наведите на карточку, и точка подсветится. Сердечком отмечают то, за чем хочется следить: такие объекты попадают на дашборд.",
  table: "Те же объекты одним списком: цена, ₽/м², комнаты, площадь, этаж, ремонт, адрес, дата находки. Клик по заголовку колонки сортирует (порядок запоминается), клик по строке открывает карточку в подборке.",
  changes: "Что изменилось на рынке между проверками: появилось новое объявление, объект сняли с продажи, продавец поднял или снизил цену. Можно выбрать период, типы изменений и отфильтровать по зоне, комнатам, цене и другим параметрам. Первичная загрузка сайта изменениями не считается.",
  runs: "История сборов: когда запускался каждый сайт, сколько страниц прочитано и объявлений собрано, сколько новых и снятых. У каждого прогона есть подробный журнал — по нему видно, где сбор споткнулся.",
  imports: "Подборки карточек (.rwcards.zip или по сети) от других устройств: новые и совпавшие объекты интегрируются без искажения статистики рынка, а уже снятые с продажи или исчезнувшие из свежей выдачи помечаются как неактуальные с указанием причины.",
};
const aboutTab = key => ALL.length ? "" : `<div class="about"><b>Краткое описание</b><p>${TAB_ABOUT[key]}</p></div>`;

// Порядок строк таблицы: колонка и направление (−1 — по убыванию). Задаётся кликом по заголовку колонки
// (выпадающей «Сортировки» в таблице нет) и помнится между запусками. По умолчанию — сначала найденные недавно.
const TSORT_DEF = ["first_seen", -1];
let tableSort = (() => { const s = String(store.get("rw.tableSort", "")).split(":"); return s.length === 2 ? [s[0], s[1] === "1" ? 1 : -1] : TSORT_DEF.slice(); })();
const median = a => { if (!a.length) return null; const s = [...a].sort((x, y) => x - y), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };
const plural = (n, one, few, many) => { const m10 = n % 10, m100 = n % 100; return m10 === 1 && m100 !== 11 ? one : m10 >= 2 && m10 <= 4 && (m100 < 10 || m100 >= 20) ? few : many; };

const PROP_ORDER = ["flat", "house", "townhouse", "dacha", "land"];
const PROP_TYPES = {
  flat: { label: "Квартиры", short: "квартира" },
  house: { label: "Дома / коттеджи", short: "дом" },
  townhouse: { label: "Таунхаусы", short: "таунхаус" },
  dacha: { label: "Дачи", short: "дача" },
  land: { label: "Участки", short: "участок" },
};
const propLabel = pt => (PROP_TYPES[pt] || PROP_TYPES.flat).short;
const fmtSot = v => v == null || !Number.isFinite(+v) ? "—" : (+v % 1 === 0 ? String(+v) : (+v).toFixed(1).replace(".", ","));
const roomsText = (n, full = false) => {
  if (n === 0 || n === "0") return "студия";
  if (n == null || n === "" || !Number.isFinite(+n)) return "";
  const r = +n;
  return full ? `${r} ${plural(r, "комната", "комнаты", "комнат")}` : `${r} комн.`;
};
const sotText = (v, full = false) => {
  if (v == null || v === "" || !Number.isFinite(+v)) return "";
  const num = +v;
  const s = fmtSot(num);
  if (!full) return `${s} сот.`;
  const word = (num % 1 !== 0) ? "сотки" : plural(Math.round(num), "сотка", "сотки", "соток");
  return `${s} ${word}`;
};
const floorsText = (floor, floors, full = false) => {
  if (floor == null && floors == null) return "";
  if (floor != null && floors != null) return full ? `этаж ${floor} из ${floors}` : `${floor}/${floors} эт.`;
  if (floor != null) return full ? `${floor} этаж` : `${floor} эт.`;
  return full ? `${floors} ${plural(+floors, "этаж", "этажа", "этажей")}` : `${floors} эт.`;
};
function objTitle(o, { full = false, includePrice = false } = {}) {
  if (!o) return "";
  const pt = String(o.property_type || "flat").trim().toLowerCase();
  const parts = [];
  if (pt === "land") {
    parts.push("Участок");
    if (o.plot_area != null) parts.push(sotText(o.plot_area, full));
  } else if (pt === "house" || pt === "townhouse" || pt === "dacha") {
    parts.push({ house: "Дом", townhouse: "Таунхаус", dacha: "Дача" }[pt]);
    if (o.rooms != null && o.rooms !== "") {
      const rt = roomsText(o.rooms, full);
      if (rt) parts.push(rt);
    }
    if (o.area != null) parts.push(`${o.area} м²`);
    if (o.plot_area != null) parts.push(`уч. ${sotText(o.plot_area, false)}`);
    if (o.floors != null) parts.push(`${o.floors} эт.`);
  } else {
    if (o.rooms === 0 || o.rooms === "0") {
      parts.push("Студия");
    } else {
      parts.push("Квартира");
      if (o.rooms != null && o.rooms !== "") {
        const rt = roomsText(o.rooms, full);
        if (rt) parts.push(rt);
      }
    }
    if (o.area != null) parts.push(`${o.area} м²`);
    const fl = floorsText(o.floor, o.floors, full);
    if (fl) parts.push(fl);
  }
  if (includePrice && o.price) parts.push(`${fmt(o.price)} ₽`);
  return parts.join(", ");
}
function objShort(o) {
  if (!o) return "";
  const pt = String(o.property_type || "flat").trim().toLowerCase();
  if (pt === "land") return o.plot_area != null ? `Участок, ${sotText(o.plot_area, false)}` : "Участок";
  if (pt === "house" || pt === "townhouse" || pt === "dacha") {
    const lbl = { house: "Дом", townhouse: "Таунхаус", dacha: "Дача" }[pt];
    return [lbl, o.area != null && `${o.area} м²`, o.plot_area != null && `уч. ${sotText(o.plot_area, false)}`].filter(Boolean).join(", ");
  }
  const r = (o.rooms === 0 || o.rooms === "0") ? "Студия" : (o.rooms != null && o.rooms !== "" ? `${o.rooms} комн.` : "Квартира");
  return [r, o.area != null && `${o.area} м²`].filter(Boolean).join(", ");
}
const typesLabel = cfg => {
  const pts = (cfg && cfg.filters && Array.isArray(cfg.filters.property_types) && cfg.filters.property_types.length)
    ? cfg.filters.property_types : ["flat"];
  if (pts.length === 1) return (PROP_TYPES[pts[0]]?.label || "объекты").toLowerCase().split(" /")[0];
  return "недвижимость";
};
const optNumVal = sel => {
  const el = $(sel);
  if (!el) return null;
  const s = String(el.value ?? "").trim().replace(",", ".");
  if (s === "") return null;
  const n = Number(s);
  return Number.isFinite(n) ? n : null;
};

const DEFAULT_ROOM_OPTIONS = [
  { value: "1", label: "1 к", title: "Однокомнатные" },
  { value: "2", label: "2 к", title: "Двухкомнатные" },
  { value: "3", label: "3 к", title: "Трёхкомнатные" },
];
const ROOM_TITLES = {
  "0": "Студии",
  "1": "Однокомнатные",
  "2": "Двухкомнатные",
  "3": "Трёхкомнатные",
  "4": "Четырёхкомнатные",
  "5": "Пятикомнатные",
  "6+": "6 и более комнат",
  "none": "Без указания комнат",
};
const ROOM_ORDER = ["0", "1", "2", "3", "4", "5", "6+", "none"];
let ROOM_OPTIONS = [], ROOMS_ALL = true, ROOMS_SELECTED = null;

const roomBucket = r => {
  if (r == null || r === "" || !Number.isFinite(+r) || +r < 0) return "none";
  const n = Math.trunc(+r);
  return n >= 6 ? "6+" : String(n);
};
const normalizeRoomToken = v => {
  if (v == null || v === "") return "none";
  const s = String(v).trim().toLowerCase();
  if (s === "6+") return "6+";
  if (s === "none" || s === "null") return "none";
  const n = Number(s);
  if (!Number.isFinite(n) || n < 0) return null;
  return n >= 6 ? "6+" : String(Math.trunc(n));
};
const roomChipLabel = v => (v === "0" ? "Ст." : v === "6+" ? "6+ к" : v === "none" ? "Б/к" : `${v} к`);
const roomChipShort = v => (v === "0" ? "Ст." : v === "6+" ? "6+к" : v === "none" ? "Б/к" : `${v}к`);
function isRoomsAllState(s) {
  if (!s || s.roomsAll === true || !Array.isArray(s.rooms) || !s.rooms.length) return true;
  if (s.roomsAll === undefined && s.rooms.length === 3) {
    const vals = s.rooms.map(x => String(x));
    if (["1", "2", "3"].every(v => vals.includes(v))) return true;
  }
  return false;
}
function computeRoomOptionsFromAll(rows) {
  const counts = {};
  for (const r of (rows || [])) {
    const b = roomBucket(r.rooms);
    counts[b] = (counts[b] || 0) + 1;
  }
  const out = [];
  for (const v of ROOM_ORDER) {
    if (!counts[v]) continue;
    out.push({ value: v, label: roomChipLabel(v), title: ROOM_TITLES[v] || roomChipLabel(v), count: counts[v] });
  }
  return out;
}
function renderRoomFilters(options) {
  const box = $("#fRooms");
  if (!box) return;
  const list = Array.isArray(options) && options.length ? options : DEFAULT_ROOM_OPTIONS;
  ROOM_OPTIONS = list;
  const sig = list.map(o => `${o.value}:${o.count ?? ""}`).join("|") + `|${ROOMS_ALL ? "A" : [...(ROOMS_SELECTED || [])].sort().join(",")}`;
  if (box.dataset.sig === sig) return;
  box.dataset.sig = sig;
  box.innerHTML = list.map(opt => {
    const isChecked = ROOMS_ALL || (ROOMS_SELECTED ? ROOMS_SELECTED.has(opt.value) : true);
    const tip = opt.title || ROOM_TITLES[opt.value] || opt.label || roomChipLabel(opt.value);
    const lbl = opt.label || roomChipLabel(opt.value);
    return `<label title="${esc(tip)}"><input type="checkbox" name="rooms" value="${esc(opt.value)}"${isChecked ? " checked" : ""}><span>${esc(lbl)}</span></label>`;
  }).join("");
  if (typeof fitToolbar === "function") fitToolbar._sig = "";
}

// ---------- данные: объявления → объекты ----------
let _loadInFlight = null, _loadPending = false, _loadTimer = null;
const MAX_JOURNAL_DOM = 250;
const J_SRCS = new Set();
let J_WARN_ONLY = false;
let SERVER_SEARCH_Q = "", SERVER_SEARCH_KEYS = null, _searchSeq = 0;

function journalRowMatches(el) {
  const srcOk = !J_SRCS.size || J_SRCS.has(el.dataset.src || "");
  const warnOk = !J_WARN_ONLY || el.dataset.warn === "1";
  return srcOk && warnOk;
}

function applyJournalFilter() {
  const body = $("#jBody");
  if (!body) return;
  let visible = 0;
  for (const el of body.querySelectorAll(".jl")) {
    const show = journalRowMatches(el);
    el.classList.toggle("hidden", !show);
    if (show) visible++;
  }
  let empty = body.querySelector(".j-empty");
  if (!visible && (J_SRCS.size || J_WARN_ONLY)) {
    if (!empty) {
      empty = document.createElement("div");
      empty.className = "j-empty";
      empty.textContent = "По выбранным фильтрам сообщений пока нет.";
      body.appendChild(empty);
    }
  } else if (empty) {
    empty.remove();
  }
}

function scheduleLoadData(delayMs = 1500) {
  if (_loadTimer) return;
  _loadTimer = setTimeout(() => {
    _loadTimer = null;
    loadData();
  }, delayMs);
}

async function _loadDataOnce() {
  const [rows, meta] = await Promise.all([
    api("/api/listings"),
    api("/api/filters/meta").catch(() => null),
  ]);
  ALL = rows;
  buildObjects();
  renderRoomFilters(meta && Array.isArray(meta.rooms) ? meta.rooms : computeRoomOptionsFromAll(ALL));
  if (view === "changes") { await renderChanges(); return; }
  if (view === "imports") {
    renderHeader([]);
    if (IMP_BATCH_ID) await openImportBatch(IMP_BATCH_ID);
    else await renderImports();
    return;
  }
  renderPresets();
  render();
  if (view === "dashboard") renderDashboard();
}

function loadData() {
  if (_loadInFlight) {
    _loadPending = true;
    return _loadInFlight;
  }
  _loadInFlight = (async () => {
    do {
      _loadPending = false;
      await _loadDataOnce();
    } while (_loadPending);
  })().finally(() => {
    _loadInFlight = null;
  });
  return _loadInFlight;
}

function applyListingUpdates(updatedRows) {
  if (!Array.isArray(updatedRows) || !updatedRows.length) return loadData();
  const upd = new Map(updatedRows.map(r => [key(r), r]));
  for (let i = 0; i < ALL.length; i++) {
    const k = key(ALL[i]);
    if (upd.has(k)) {
      ALL[i] = upd.get(k);
      upd.delete(k);
    }
  }
  for (const r of upd.values()) ALL.push(r);
  buildObjects();
  renderRoomFilters(computeRoomOptionsFromAll(ALL));
  if (typeof CH_DATA !== "undefined" && CH_DATA && Array.isArray(CH_DATA.ev)) {
    const oidByKey = new Map(updatedRows.map(r => [key(r), r.object_id]));
    for (const e of CH_DATA.ev) {
      const oid = oidByKey.get(`${e.source}:${e.source_id}`);
      if (oid) e.object_id = oid;
    }
  }
  if (view === "changes") {
    if (typeof paintChanges === "function") paintChanges();
    return;
  }
  if (view === "imports") {
    if (IMP_BATCH_ID) openImportBatch(IMP_BATCH_ID);
    else renderImports();
    return;
  }
  render();
  if (view === "dashboard" && typeof renderDashboard === "function") renderDashboard();
}
function applyRegionLabels(cfg) {
  if (!cfg) return;
  const reg = cfg.region || {};
  const za = reg.zone_a || {}, zb = reg.zone_b || {}, zc = reg.zone_c || {};
  ZONE.A = za.label || (cfg.zone && cfg.zone.name) || "Зона A";
  ZONE.B = zb.label || reg.display_name || "Город";
  ZONE.C = zc.label || "Пригороды";
  ZONE_SHORT.A = za.short_label || "Зона A";
  ZONE_SHORT.B = zb.short_label || reg.short_name || "Город";
  ZONE_SHORT.C = zc.short_label || "Пригород";
  ZONE_TIP.A = `Зона A — ${ZONE.A} (${(za.mode === "polygon" ? "полигон" : "круг")})`;
  ZONE_TIP.B = `Зона B — ${ZONE.B}`;
  ZONE_TIP.C = `Зона C — ${ZONE.C}`;
  for (const z of ["A", "B", "C"]) {
    const lbl = $(`#zl-${z}`), wrap = $(`#zl-lbl-${z}`);
    if (lbl) lbl.textContent = ZONE_SHORT[z];
    if (wrap) wrap.title = ZONE_TIP[z];
  }
  const grp = $("#btnGroup");
  if (grp) grp.title = `Разделить карточки на блоки по зонам (${ZONE_SHORT.A} / ${ZONE_SHORT.B} / ${ZONE_SHORT.C}) или показать одним списком`;
  const subDef = `${reg.short_name || "Регион"} · ${typesLabel(cfg)}`;
  const bs = $("#brandSub");
  if (bs) bs.textContent = cfg.session_name || subDef;
  const sn = $("#sessionName"), sr = $("#sessionReg");
  if (sn) sn.textContent = cfg.session_name || subDef;
  if (sr) sr.textContent = reg.display_name || reg.short_name || "Регион";
  document.title = `RealtyWatch — ${cfg.session_name || reg.display_name || "RealtyWatch"}`;
}
async function loadSettings() {
  SETTINGS = await api("/api/settings");
  try { BOUNDARIES = await api("/api/region/boundaries"); } catch { BOUNDARIES = null; }
  applyRegionLabels(SETTINGS);
}
function recenterMaps(cfg) {
  const reg = (cfg && cfg.region) || {};
  const center = Array.isArray(reg.center) ? reg.center : ((cfg && cfg.zone && cfg.zone.center) || [44.49, 34.155]);
  const zoom = Number(reg.zoom) || 12;
  for (const M of [MAIN, SIDE]) {
    if (!M || !M.map) continue;
    M._zoneSig = null;
    M.map.setView(center, zoom);
    drawZone(M);
  }
}

function relistedInfo(items, price) {
  const live = items.filter(i => i.active && !i.off_site && i.price);
  const gone = items.filter(i => (!i.active || i.off_site) && i.price);
  if (!live.length || !gone.length || !price) return null;
  const best = live.filter(i => i.price === price);
  if (!best.length) return null;
  const goneBefore = gone.filter(g => best.every(l => {
    const gf = g.first_seen || "", lf = l.first_seen || "";
    if (gf >= lf) return false;
    const t0 = Date.parse(gf), t1 = Date.parse(lf);
    return !isFinite(t0) || !isFinite(t1) || (t1 - t0) >= 6 * 3600e3;
  }));
  if (!goneBefore.length) return null;
  goneBefore.sort((a, b) => ((b.removed_at || b.last_seen || "") > (a.removed_at || a.last_seen || "") ? 1 : -1));
  const prev = goneBefore[0];
  const diff = price - prev.price;
  if (Math.abs(diff) < 50000) return null;
  return {
    old: prev.price, now: price, diff, pct: 100 * diff / prev.price,
    oldSrc: prev.source, oldSeen: prev.removed_at || prev.last_seen, newFirst: best[0].first_seen,
  };
}

function buildObjects() {
  const groups = new Map();
  for (const r of ALL) {
    if (!groups.has(r.object_id)) groups.set(r.object_id, []);
    groups.get(r.object_id).push(r);
  }
  const rank = r => (r.excluded ? 0 : 8) + (r.active ? 4 : 0) + (r.has_img ? 2 : 0) + (r.lat != null ? 1 : 0);
  OBJS = [...groups.values()].map(items => {
    // Объявление, отмеченное главным при ручном объединении (manual_primary), всегда задаёт параметры объекта
    items.sort((a, b) => (!!b.manual_primary - !!a.manual_primary) || rank(b) - rank(a) || (a.first_seen > b.first_seen ? 1 : -1));
    const p = items[0];
    const manual_merged = items.some(i => i.manual_merged);
    const live = items.filter(i => i.active);
    const prices = (live.length ? live : items).map(i => i.price).filter(Boolean);
    const reno = items.map(i => i.renovation).filter(Boolean).sort((a, b) => (RENO_RANK[b] || 0) - (RENO_RANK[a] || 0));
    const flags = {};
    items.forEach(i => Object.assign(flags, i.flags || {}));
    const noted = (manual_merged && p.note)
      ? p
      : items.filter(i => i.note).sort((a, b) => ((b.note_ts || "") > (a.note_ts || "") ? 1 : -1))[0];
    const note = noted ? noted.note : "", note_ts = noted ? (noted.note_ts || "") : "";
    const impMap = new Map();
    for (const i of items) {
      for (const n of (i.imported_notes || [])) {
        if (!n || !n.origin_id || !String(n.text || "").trim()) continue;
        const prev = impMap.get(n.origin_id);
        if (!prev || (n.ts || "") > (prev.ts || "")) impMap.set(n.origin_id, n);
      }
    }
    const imported_notes = [...impMap.values()].sort((a, b) => ((a.ts || "") > (b.ts || "") ? 1 : (a.ts || "") < (b.ts || "") ? -1 : 0));
    const _impText = imported_notes.map(n => `${n.origin_name || ""} ${n.text || ""}`).join(" ").toLowerCase();
    const price = prices.length ? Math.min(...prices) : null;
    for (const i of items) {
      const t = i.title || "", a = i.address || "", d = i.description || "";
      const sig = `${t.length}:${a.length}:${d.length}:${i.first_seen || ""}:${i.price || ""}:${d.slice(0, 16)}`;
      if (i._lcKey !== sig) {
        i._lcKey = sig;
        i._lc = `${t} ${a} ${d}`.toLowerCase();
      }
    }
    const textParts = items.map(i => i._lc);
    if (note) textParts.push(note.toLowerCase());
    if (_impText) textParts.push(_impText);
    const text = items.length === 1 && !note && !_impText ? p._lc : textParts.join(" ");
    return {
      id: p.object_id, items, p, flags, note, note_ts, imported_notes, _impText, manual_merged,
      img: (manual_merged && (p.has_img || p.photo)) ? p : (items.find(i => i.has_img) || items.find(i => i.photo)),
      sources: [...new Set(items.map(i => i.source))],
      price, priceMax: prices.length ? Math.max(...prices) : null,
      liked: items.some(i => i.liked), active: items.some(i => i.active),
      // лайк и дизлайк взаимоисключающие; если при слиянии баз квартира оказалась и там, и там — побеждает ♥
      disliked: !items.some(i => i.liked) && (manual_merged ? !!p.disliked : items.some(i => i.disliked)),
      excluded: items.every(i => i.excluded) ? p.excluded : null,
      renovation: manual_merged ? (p.renovation || reno[0] || null) : (p.excluded || !reno.length ? p.renovation : reno[0]),
      relisted: relistedInfo(items, price),
      first_seen: items.reduce((m, i) => (i.first_seen < m ? i.first_seen : m), p.first_seen),
      zone: p.zone, property_type: p.property_type || "flat", rooms: p.rooms, area: p.area,
      plot_area: p.plot_area ?? items.find(i => i.plot_area != null)?.plot_area ?? null,
      floor: p.floor, floors: p.floors, lat: p.lat, lon: p.lon,
      kitchen_area: p.kitchen_area ?? items.find(i => i.kitchen_area != null)?.kitchen_area ?? null,
      build_year: p.build_year ?? items.find(i => i.build_year != null)?.build_year ?? null,
      address: manual_merged
        ? (p.address || items.map(i => i.address).filter(Boolean)[0] || "")
        : (items.map(i => i.address).filter(Boolean).sort((a, b) => b.length - a.length)[0] || ""),
      text,
    };
  });
  OBJS.forEach(o => {
    o.price_m2 = o.price && o.area ? o.price / o.area : null;
    o.price_sot = o.price && o.plot_area ? o.price / o.plot_area : null;
    o.fresh = freshItems(o);
  });
  if (MERGE_PICK && !OBJS.some(o => o.id === MERGE_PICK)) MERGE_PICK = null;
  const liveIds = new Set(OBJS.map(o => o.id));
  for (const id of [...EXPORT_PICK]) if (!liveIds.has(id)) EXPORT_PICK.delete(id);
}

// Скрытая квартира: дизлайк ставится каждому её объявлению, поэтому объявление без дизлайка в скрытой
// карточке добавилось в неё позже — новая квартира в том же доме или та же квартира на другом сайте.
// Такие объявления подсвечиваются в «Скрытых», а их число стоит кружком на кнопке
function freshItems(o) {
  return o.disliked ? o.items.filter(i => !i.disliked) : [];
}

// ---------- фильтр просмотра ----------
const checked = name => $$(`input[name=${name}]:checked`).map(i => i.value);

function readFilters() {
  return {
    src: checked("src"), zones: checked("zone"), rooms: checked("rooms"), roomsAll: ROOMS_ALL,
    pmin: parseFloat($("#fPmin").value) * 1e6, pmax: parseFloat($("#fPmax").value) * 1e6,
    amin: parseFloat($("#fAmin").value),
    kmin: parseFloat($("#fKmin").value), kmax: parseFloat($("#fKmax").value),
    ymin: parseInt($("#fYmin").value, 10), ymax: parseInt($("#fYmax").value, 10),
    reno: $("#fReno").value, nb: $("#fNew").value, propType: $("#fPropType")?.value || "",
    st: $("#fState").value, active: $("#fActive").checked, noCoords: $("#fNoCoords").checked,
    manual: $("#fManual").checked,
    liked: $("#fLiked").checked, hiddenOnly: $("#fHidden").checked, noDis: $("#fNoDis").checked,
    text: $("#fText").value.trim().toLowerCase(), sort: $("#fSort").value,
  };
}

function matchObject(o, f, { ignoreZone = false, allowRemoved = false } = {}) {
  if (!o) return false;
  // «Скрытые» показывают только квартиры с дизлайком; иначе их убирает галочка «исключить дизлайки»
  const { hiddenOnly, noDis } = f;
  const pt = o.property_type || "flat";
  return o.sources.some(s => f.src.includes(s)) && (ignoreZone || f.zones.includes(o.zone)) &&
    (!f.propType || pt === f.propType) &&
    (f.roomsAll || !f.rooms.length || f.rooms.includes(roomBucket(o.rooms))) &&
    !(f.pmin && o.price < f.pmin) && !(f.pmax && o.price > f.pmax) && !(f.amin && o.area < f.amin) &&
    (!Number.isFinite(f.kmin) || (o.kitchen_area != null && o.kitchen_area >= f.kmin)) &&
    (!Number.isFinite(f.kmax) || (o.kitchen_area != null && o.kitchen_area <= f.kmax)) &&
    (!Number.isFinite(f.ymin) || (o.build_year != null && o.build_year >= f.ymin)) &&
    (!Number.isFinite(f.ymax) || (o.build_year != null && o.build_year <= f.ymax)) &&
    (!f.reno || (f.reno === "known" ? o.renovation && o.renovation !== "any" : o.renovation === f.reno)) &&
    (f.nb === "" || String(o.p.is_new_building ?? 0) === f.nb) &&
    (f.st === "all" || (f.st === "pass" ? !o.excluded : !!o.excluded)) &&
    (!f.active || o.active || allowRemoved) && (!f.noCoords || o.lat == null) &&
    (!f.manual || o.manual_merged) && (!f.liked || o.liked) &&
    (hiddenOnly ? o.disliked : !(noDis && o.disliked)) &&
    (!f.text || o.text.includes(f.text) || (SERVER_SEARCH_KEYS && SERVER_SEARCH_Q === f.text && o.items.some(i => SERVER_SEARCH_KEYS.has(`${i.source}:${i.source_id}`))));
}

function sortKey(o, s) {
  if (!o) return 0;
  return ({ new: o.first_seen, price: o.price, "-price": o.price, ppm: o.price_m2, "-area": o.area }[s]) ?? 0;
}

function filtered(ignoreZone = false, f = readFilters()) {
  if (EVENT_FOCUS && EVENT_FOCUS.keySet && EVENT_FOCUS.keySet.size) {
    const rows = OBJS.filter(o => o.items.some(i => EVENT_FOCUS.keySet.has(`${i.source}:${i.source_id}`)));
    if (ignoreZone) return rows;
    const dir = f.sort === "new" || f.sort.startsWith("-") ? -1 : 1;
    rows.sort((a, b) => ((sortKey(a, f.sort) > sortKey(b, f.sort)) ? 1 : (sortKey(a, f.sort) < sortKey(b, f.sort)) ? -1 : 0) * dir);
    return rows;
  }
  const rows = OBJS.filter(o => matchObject(o, f, { ignoreZone }));
  if (ignoreZone) return rows;
  const dir = f.sort === "new" || f.sort.startsWith("-") ? -1 : 1;
  rows.sort((a, b) => ((sortKey(a, f.sort) > sortKey(b, f.sort)) ? 1 : (sortKey(a, f.sort) < sortKey(b, f.sort)) ? -1 : 0) * dir);
  // в «Скрытых» первыми — карточки, в которые после скрытия добавились объявления
  if (f.hiddenOnly) rows.sort((a, b) => (b.fresh.length > 0) - (a.fresh.length > 0));
  return rows;
}

function renderHeader(rows, zoneRows = null) {
  const hideZoneCounts = zoneRows === null && ["runs", "imports", "settings", "dashboard"].includes(view);
  if (!hideZoneCounts) {
    const zr = zoneRows ?? filtered(true);
    for (const z of ["A", "B", "C"]) $(`#zc-${z}`).textContent = zr.filter(o => o.zone === z).length;
  }
  const likes = OBJS.filter(o => o.liked).length;
  $("#likeCount").textContent = likes || "";
  $("#hideCount").textContent = OBJS.filter(o => o.disliked).length || "";
  const fresh = OBJS.filter(o => o.fresh.length).length, nb = $("#hideNew");
  nb.textContent = fresh || "";
  nb.hidden = !fresh;
  nb.title = fresh ? `В ${fresh} ${plural(fresh, "скрытый объект", "скрытых объекта", "скрытых объектов")} после скрытия добавились объявления — ` +
    "это может быть новый объект рядом или тот же объект на другом сайте. Откройте «Скрытые»: эти карточки там первые, новые объявления подсвечены" : "";
  $("#fNoDisBox").classList.toggle("off", $("#fHidden").checked);  // в «Скрытых» галочка ни на что не влияет
  updateExportBtnUI();
  const hideKpis = ["runs", "imports", "settings", "dashboard", "changes"].includes(view);
  if (hideKpis) {
    $("#kpis").innerHTML = "";
  } else {
    const ppm = median(rows.map(o => o.price_m2).filter(Boolean));
    const pr = median(rows.map(o => o.price).filter(Boolean));
    const multi = rows.filter(o => o.sources.length > 1).length;
    $("#kpis").innerHTML = `
    <div class="kpi" title="Объектов по текущим фильтрам. Объявления одного объекта с разных сайтов объединены"><b>${rows.length}</b><span>${plural(rows.length, "объект", "объекта", "объектов")}</span></div>
    <div class="kpi gold" title="Медиана цены за м² по показанным объектам: половина дешевле, половина дороже"><b>${fmt(ppm)}</b><span>медиана, ₽/м²</span></div>
    <div class="kpi" title="Медианная цена показанных объектов"><b>${mln(pr)}</b><span>медиана, млн ₽</span></div>
    <div class="kpi" title="Сколько показанных объектов найдено сразу на двух или трёх сайтах"><b>${multi}</b><span>на 2+ сайтах</span></div>`;
  }
  const by = ALL.reduce((m, r) => (m[r.source] = (m[r.source] || 0) + 1, m), {});
  const regGen = (SETTINGS && SETTINGS.region && (SETTINGS.region.genitive_name || SETTINGS.region.short_name || SETTINGS.region.display_name)) || "";
  $("#viewSub").textContent = view === "runs" ? "История запусков парсеров"
    : view === "imports" ? (IMP_BATCH_ID ? "Подборка импорта" : "Импортированные подборки карточек и заметки")
    : view === "settings" ? "Параметры поиска, геозона, сбор данных и база"
    : view === "dashboard" ? `Сводка рынка${regGen ? ` ${regGen}` : ""} · в базе ${OBJS.length} ${plural(OBJS.length, "объект", "объекта", "объектов")} из ${ALL.length} объявлений`
    : view === "changes" ? "Новые, снятые, изменения цен — по каждому сайту. Первичная загрузка сайтов изменениями не считается"
    : `В базе ${OBJS.length} ${plural(OBJS.length, "объект", "объекта", "объектов")} из ${ALL.length} объявлений · ` + Object.keys(SRC).map(k => `${SRC[k]} ${by[k] || 0}`).join(" · ");
}

function render() {
  markFilters();
  if (view === "changes") {
    renderEventFocusBar([]);
    if (typeof paintChanges === "function") paintChanges();
    return;
  }
  const f = readFilters();
  const rows = filtered(false, f);
  const zoneRows = filtered(true, f);
  // «Только в видимой области карты» сужает список карточек, а карта рядом показывает всё по фильтрам:
  // иначе, сдвинув карту, вы увидели бы пустое место там, где квартиры есть
  const list = view === "cards" && !EVENT_FOCUS ? inArea(rows) : rows;
  renderEventFocusBar(rows);
  renderHeader(list, zoneRows);
  fitToolbar();
  if (view === "cards") renderCards(list, rows);
  if (view === "table") renderTable(rows);
  if (view === "map") renderMap(rows);
}

// ---------- карточки ----------
const ZONE_TIP = {
  A: "Зона A — выделенная зона (круг или полигон)",
  B: "Зона B — основная территория города вне зоны A",
  C: "Зона C — пригороды и посёлки в пределах внешней границы",
};
const SELLER_TIP = { owner: "Продаёт собственник — по отметке на сайте", agent: "Продаёт агент или агентство недвижимости",
  developer: "Продаёт застройщик (новостройка, договор с застройщиком)" };

// Последнее изменение цены объявления: [старая, новая, когда]
function lastChange(i) {
  const h = i.history || [];
  for (let k = h.length - 1; k > 0; k--) if (h[k][1] !== h[k - 1][1]) return [h[k - 1][1], h[k][1], h[k][0]];
  return null;
}

function priceTip(o) {
  const lines = o.items.filter(i => i.active).map(i => {
    const ch = lastChange(i);
    return `${SRC[i.source]}: ${fmt(i.price)} ₽` + (ch ? ` (было ${fmt(ch[0])} ₽, изменено ${dtt(ch[2])})` : "");
  });
  return "Минимальная цена среди активных объявлений объекта.\n" + lines.join("\n") + "\nКлик по карточке — график цен.";
}

function relistTip(o) {
  const rl = o.relisted;
  if (!rl) return "";
  const d = rl.diff;
  return `Квартира перевыставлена с изменением цены: раньше на ${SRC[rl.oldSrc]} она продавалась за ${fmt(rl.old)} ₽` +
    `${rl.oldSeen ? ` (снято ${dtt(rl.oldSeen)})` : ""}, сейчас — ${fmt(rl.now)} ₽ (${d > 0 ? "+" : "−"}${fmt(Math.abs(d))} ₽, ${d > 0 ? "+" : ""}${rl.pct.toFixed(1)}%).`;
}

function delta(o) {
  const i = o.items.find(x => x.active && x.price === o.price && lastChange(x)) || o.items.find(x => x.active && lastChange(x));
  if (i) {
    const [old, now, ts] = lastChange(i), d = now - old;
    return `<span class="delta ${d < 0 ? "down" : "up"}" title="${SRC[i.source]}: цена ${d < 0 ? "снижена" : "повышена"} ${dtt(ts)} — с ${fmt(old)} до ${fmt(now)} ₽ (${d > 0 ? "+" : "−"}${fmt(Math.abs(d))} ₽, ${(100 * d / old).toFixed(1)}%)">${d < 0 ? "↓" : "↑"} ${mln(Math.abs(d))} млн</span>`;
  }
  if (o.relisted) {
    const rl = o.relisted, d = rl.diff;
    return `<span class="delta ${d < 0 ? "down" : "up"}" title="${esc(relistTip(o))}">↻ ${d < 0 ? "↓" : "↑"} ${mln(Math.abs(d))} млн</span>`;
  }
  return "";
}

function oldPrice(o) {
  const i = o.items.find(x => x.active && x.price === o.price && lastChange(x));
  if (!i) return "";
  const [old, , ts] = lastChange(i);
  return `<s class="old-price" title="Прежняя цена на ${SRC[i.source]} до ${dtt(ts)}. Клик по карточке — вся история цен">${fmt(old)} ₽</s>`;
}

function renoTip(o) {
  const r = o.p;
  if (o.renovation === "any") return "Прежняя отметка ЦИАН «с ремонтом» без вида ремонта: так помечались объявления, пока программа не узнавала у ЦИАН вид ремонта. Уточнится при следующем сборе ЦИАН";
  if (!o.renovation) return "Ни сайт, ни описание не указывают вид ремонта. Объявление не отсеяно — проверьте по фото";
  return `Ремонт: ${RENO[o.renovation]}. ` + (r.renovation_raw ? `На сайте указано «${r.renovation_raw}»` : "Определено по тексту описания");
}

function goneTip(i) {
  return `снято ${dtt(i.removed_at) || "—"}. ${i.removed_reason || "Не найдено в поиске сайта"}. Последний раз в поиске: ${dtt(i.last_seen)}`;
}

// Пропало из полной выдачи, но сайт не подтвердил снятие (страницу не удалось проверить)
function missTip(i) {
  const was = `${i.missed} ${plural(i.missed, "полный сбор", "полных сбора", "полных сборов")} подряд (последний раз видели ${dtt(i.last_seen)})`;
  return `Нет в поиске ${SRC[i.source]} ${was}, и открыть страницу объявления не удалось. ` +
    "Один сбор мог и не доехать до конца, поэтому ссылку пока оставляем — но если объявление не появится и в следующем сборе, " +
    "программа решит, что на этом сайте его больше нет";
}

// Объявления на сайте нет совсем: ссылку показывать незачем — она никуда не ведёт
function offTip(i, alive) {
  return `На ${SRC[i.source]} этого объявления больше нет: ${i.missed} ${plural(i.missed, "полный сбор", "полных сбора", "полных сборов")} подряд ` +
    `его нет в поиске, а страницу открыть не удалось — попасть на него нельзя, поэтому ссылка убрана. ` +
    `Последний раз в поиске: ${dtt(i.last_seen)}, цена ${fmt(i.price)} ₽ — последняя известная.\n\n` +
    (alive ? "Квартира остаётся в продаже: её показывает другой сайт." :
      "Квартиры не осталось ни на одном сайте, поэтому она снята с продажи. " +
      "Если объявление всё же живо — «Настройки → База данных → Перепроверить снятые»");
}

// Причины отсева объекта по одной: в базе они записаны через «; »
const reasons = o => o.excluded ? String(o.excluded).split(/;\s*/).filter(Boolean) : [];
const EXCL_TIP = "Не прошло отсев по параметрам поиска (параметры — в «Настройках»)";

function tags(o) {
  const x = [], t = [], r = o.p;  // x — причины отсева (✕), идут первыми и подряд; t — остальные бэджи
  if (o.manual_merged) t.push(`<span class="tag manual" title="${esc(manualTip(o))}">${ICON.merge}объединено вручную</span>`);
  // Причина отсева, у которой есть свой бэдж (ремонт, обременение, доля, торги), показывается этим же бэджем
  // с крестиком — а не вторым бэджем рядом: «без ремонта» и «✕ без ремонта» говорили одно и то же дважды
  const why = reasons(o), shown = new Set();
  const excl = reason => why.includes(reason) && !shown.has(reason) && shown.add(reason);
  if (o.renovation === "none" && excl("без ремонта"))
    x.push(`<span class="tag bad" title="${esc(`${EXCL_TIP}: без ремонта.\n${renoTip(o)}`)}">✕ без ремонта</span>`);
  else if (!o.renovation && excl("ремонт не указан"))
    x.push(`<span class="tag bad" title="${esc(`${EXCL_TIP}: ремонт не указан, а в настройках — «только указанный ремонт».\n${renoTip(o)}`)}">✕ ремонт не указан</span>`);
  else if (o.renovation) t.push(`<span class="tag ${o.renovation === "none" ? "bad" : "good"}" title="${esc(renoTip(o))}">${RENO[o.renovation] || o.renovation}</span>`);
  else t.push(`<span class="tag warn" title="${esc(renoTip(o))}">ремонт не указан</span>`);
  if (r.is_new_building) t.push(`<span class="tag" title="Квартира в новостройке (по данным сайта)">новостройка</span>`);
  if (o.items.some(i => i.apartments || (i.raw && (i.raw.apartments || i.raw.isApartments)))) t.push(`<span class="tag warn" title="Юридически апартаменты, а не квартира: нельзя прописаться, выше налог и тарифы ЖКХ">апартаменты</span>`);
  if (o.relisted) {
    const rl = o.relisted;
    t.push(`<span class="tag ${rl.diff < 0 ? "good" : "warn"}" title="${esc(relistTip(o))}">↻ перевыставлено ${rl.diff < 0 ? "↓" : "↑"} ${mln(Math.abs(rl.diff))} млн</span>`);
  }
  const sellers = [...new Set(o.items.map(i => i.seller_type).filter(Boolean))];
  sellers.forEach(s => t.push(`<span class="tag" title="${esc(SELLER_TIP[s] || s)}">${SELLER[s] || s}</span>`));
  if (o.lat == null) t.push(`<span class="tag warn" title="Сайт не дал координаты: зона определена по адресу, на карте объекта нет">нет координат</span>`);
  for (const [k, lbl, what, reason] of [["encumbrance", "обременение?", "обременение", "обременение"], ["share", "доля?", "продажа доли", "доля"],
    ["auction", "торги?", "торги / аукцион", "аукцион/торги"]]) {
    const found = o.flags[k] ? `В тексте найдено: «${o.flags[k].join("» … «")}».` : "";
    if (excl(reason)) x.push(`<span class="tag bad" title="${esc(`${EXCL_TIP}: ${what}. ${found}`)}">✕ ${reason}</span>`);
    else if (o.flags[k]) t.push(`<span class="tag warn" title="${esc(`Возможно ${what}. ${found} Проверьте вручную`)}">${lbl}</span>`);
  }
  // остальные причины — каждая отдельным бэджем: длинная строка через «; » не помещалась в карточку
  why.filter(w => !shown.has(w)).forEach(w => x.push(`<span class="tag bad" title="${esc(`${EXCL_TIP}: ${w}`)}">✕ ${esc(w)}</span>`));
  if (!o.active) t.push(`<span class="tag bad" title="${esc("Снято со всех сайтов:\n" + o.items.map(i => `${SRC[i.source]}: ${goneTip(i)}`).join("\n"))}">снято с продажи</span>`);
  return x.concat(t).join("");
}

function offers(o, inModal = false) {
  const best = o.items.length > 1 && o.price !== o.priceMax ? o.price : null;
  const canExcl = inModal && o.manual_merged;
  const list = [...o.items].sort((a, b) => (b.active - a.active) || ((a.price || 0) - (b.price || 0)));
  return `<div class="offers">${list.map(i => {
    const ch = i.active ? lastChange(i) : null;
    const tip = i.off_site ? offTip(i, o.active)
      : i.active
        ? `Открыть объявление на ${SRC[i.source]}.\nЦена ${fmt(i.price)} ₽` + (ch ? `, до ${dtt(ch[2])} было ${fmt(ch[0])} ₽` : ", не менялась") +
          `.\nВ базе с ${dtt(i.first_seen)}, последний раз в поиске ${dtt(i.last_seen)}` + (i.seller_type ? `.\n${SELLER_TIP[i.seller_type]}` : "") +
          (i.missed ? `.\n\n${missTip(i)}` : "")
        : `Перечёркнуто — объявление считается снятым с продажи: ${goneTip(i)}.\nЕсли оно на сайте есть — «Настройки → База данных → Перепроверить снятые»`;
    const isNew = o.fresh.includes(i);
    const ag = i.auto_group || key(i);
    const mark = (canExcl && i.manual_primary ? ` <span class="tag miss manual" title="От этого объявления взяты описание, адрес и параметры карточки">основное</span>` : "") +
      (isNew ? ` <span class="tag miss fresh" title="${esc(`Добавилось в карточку после того, как вы её скрыли. В базе с ${dtt(i.first_seen)}`)}">новое</span>` : "") +
      (i.off_site ? ` <span class="tag miss" title="${esc(offTip(i, o.active))}">нет на сайте</span>`
      : i.active && i.missed ? ` <span class="tag miss" title="${esc(missTip(i))}">нет в поиске</span>` : "");
    let exclBtn = "";
    if (canExcl) {
      const peers = o.items.filter(x => (x.auto_group || key(x)) === ag);
      const exclTip = (peers.length > 1
        ? `Исключить из объединения исходную группу (${peers.length} ${plural(peers.length, "объявление", "объявления", "объявлений")}: ` +
          peers.map(p => `${SRC[p.source]} ${fmt(p.price)} ₽`).join(", ") + ").\nОни отделятся вместе в самостоятельную карточку"
        : `Исключить это объявление (${SRC[i.source]}, ${fmt(i.price)} ₽) из ручного объединения в отдельную карточку`) +
        (i.manual_primary ? "\nСейчас от него взяты описание и параметры карточки — при исключении основным станет следующее из оставшихся" : "");
      exclBtn = `<button type="button" class="offer-excl" data-src="${esc(i.source)}" data-sid="${esc(i.source_id)}" title="${esc(exclTip)}">${ICON.unmerge}<span>Исключить</span></button>`;
    }
    const body = `<i class="sdot ${i.source}"></i><span>${SRC[i.source]}${mark}${i.excluded && !o.excluded ? ` <span class="tag warn" title="${esc(`Это объявление не прошло отсев (${i.excluded}), но другое объявление этой квартиры прошло`)}">!</span>` : ""}</span>
    ${exclBtn}<span>${best && i.price === best && i.active ? '<span class="best" title="Здесь цена ниже, чем на других сайтах">дешевле</span> ' : ""}${ch ? `<s class="old-mini">${mln(ch[0])}</s> ` : ""}<b>${fmt(i.price)} ₽</b></span>`;
    const cls = `offer ${i.off_site ? "off " : ""}${i.active ? "" : "gone"} ${isNew ? "fresh" : ""} ${canExcl ? "has-excl" : ""}`.trim();
    const agAttr = canExcl ? ` data-ag="${esc(ag)}"` : "";
    // ссылки нет: объявление с сайта пропало, открывать нечего
    return i.off_site
      ? `<div class="${cls}"${agAttr} title="${esc(tip)}">${body}${ICON.noext}</div>`
      : `<a class="${cls}"${agAttr} href="${esc(i.url)}" target="_blank" rel="noopener" title="${esc(tip)}">${body}${ICON.ext}</a>`;
  }).join("")}</div>`;
}

function media(o) {
  if (!o.img) return `<div class="media noimg" title="Фото не найдено на сайте — повторная попытка при следующем сборе">`;
  return `<div class="media"><img src="/img/${encodeURIComponent(o.img.source)}/${encodeURIComponent(o.img.source_id)}" loading="lazy" decoding="async" alt=""
    onerror="this.parentNode.classList.add('noimg');this.remove()">`;
}

function cardImpNotesHtml(o) {
  const list = o.imported_notes || [];
  if (!list.length) return "";
  const first = list[0];
  const who = esc(first.origin_name || "Импорт");
  const extra = list.length > 1 ? ` (+${list.length - 1})` : "";
  const body = list.map(n => `<div class="cin-item"><div class="cin-head"><b>${esc(n.origin_name || "Импорт")}</b>${n.ts ? `<span>${dtt(n.ts)}</span>` : ""}</div><div class="cin-body">${esc(n.text)}</div></div>`).join("");
  return `<details class="card-imp-notes"><summary title="Импортированная заметка — нажмите, чтобы развернуть полностью"><span class="cin-who">💬 ${who}${extra}:</span> <span class="cin-preview">${esc(first.text)}</span></summary><div class="cin-list">${body}</div></details>`;
}

function card(o) {
  const pt = o.property_type || "flat";
  const isLand = pt === "land", isFlat = pt === "flat";
  const meta = [o.p.living_area && `жилая ${o.p.living_area} м²`, o.kitchen_area && `кухня ${o.kitchen_area} м²`, o.build_year && `${o.build_year} г.`].filter(Boolean).join(" · ");
  const rooms = o.rooms === 0 ? "студия" : o.rooms ?? "—";
  const n = o.items.length;
  const picking = MERGE_PICK === o.id;
  const expOn = EXPORT_PICK.has(o.id);
  const spOn = canSpotlight();
  const isSpot = !!(SPOTLIGHT && SPOTLIGHT.id === o.id);
  const ptBadge = !isFlat ? `<span class="pill pt-badge" title="Тип объекта: ${esc(propLabel(pt))}">${esc(propLabel(pt))}</span>` : "";
  const ppmLine = isLand
    ? (o.price_sot ? `${fmt(o.price_sot)} ₽/сотку` : "участок")
    : `${fmt(o.price_m2)} ₽/м²`;
  const factsHtml = isFlat
    ? `<div class="fact" title="Число комнат"><b>${rooms}</b><span>${o.rooms === 0 ? "" : "комнат"}</span></div>
       <div class="fact" title="Общая площадь квартиры"><b>${o.area ?? "—"}</b><span>м² общая</span></div>
       <div class="fact" title="Этаж квартиры / этажей в доме"><b>${o.floor ?? "?"}<small>/${o.floors ?? "?"}</small></b><span>этаж</span></div>`
    : isLand
      ? `<div class="fact" title="Площадь участка"><b>${fmtSot(o.plot_area)}</b><span>соток</span></div>
         <div class="fact" title="Цена за сотку"><b>${o.price_sot ? fmt(o.price_sot) : "—"}</b><span>₽/сотку</span></div>
         <div class="fact" title="Тип объекта"><b>земля</b><span>участок</span></div>`
      : `<div class="fact" title="Площадь дома"><b>${o.area ?? "—"}</b><span>м² дом</span></div>
         <div class="fact" title="Площадь участка"><b>${fmtSot(o.plot_area)}</b><span>соток</span></div>
         <div class="fact" title="Этажность"><b>${o.floors ?? "?"}</b><span>${plural(o.floors || 0, "этаж", "этажа", "этажей")}</span></div>`;
  const multiTip = (o.manual_merged ? "В карточку добавлены объявления, объединённые вручную (описание и параметры — от первой выбранной карточки).\n\n" : "") +
    `Эта квартира найдена на: ${o.sources.map(s => SRC[s]).join(", ")} — объявления объединены в одну карточку.\n` +
    "Признаки одной квартиры: те же комнаты, этаж и этажность, площадь ±1 м², адрес в пределах 150 м, цена ±10%. " +
    "Во вторичном жилье на разных сайтах допускается одно расхождение — площадь до 3 м² или этажность дома — " +
    "если дом тот же, а цена отличается не больше чем на 2%";
  return `<article class="card ${o.excluded ? "excl" : ""} ${o.active ? "" : "inactive"} ${o.disliked ? "disliked" : ""} ${o.id === PICK ? "picked" : ""} ${picking ? "merging" : ""} ${expOn ? "exporting" : ""} ${isSpot ? "spotlighted" : ""}" data-id="${esc(o.id)}">
    ${picking ? `<div class="merge-note" title="Нажмите значок объединения на второй карточке — она вольётся в эту. Повторный клик сюда или Esc — отмена">${ICON.merge}<span>Выберите вторую карточку (Esc — отмена)</span></div>` : ""}
    ${o.id === PICK ? `<div class="pick-note" title="Подсветка снимется по клику на карточку">${ICON.pin}<span>Вы перешли к этой квартире</span></div>` : ""}
    ${isSpot ? `<div class="spot-note"><span>👁 ${esc(SPOTLIGHT.from)} показывает эту квартиру</span><button type="button" class="spot-x" title="Скрыть подсветку">✕</button></div>` : ""}
    ${o.fresh.length ? freshNote(o) : ""}
    ${media(o)}
      <div class="media-top"><span class="left"><span class="pill zone-${o.zone}" title="${esc(ZONE_TIP[o.zone] || "")}">${ZONE_SHORT[o.zone] || o.zone}</span>${ptBadge}
        ${o.sources.length > 1 ? `<span class="pill multi" title="${esc(multiTip)}">${o.sources.length} ${plural(o.sources.length, "сайт", "сайта", "сайтов")}</span>`
          : o.manual_merged ? `<span class="pill manual" title="${esc(manualTip(o))}">${ICON.merge}вручную</span>` : ""}</span>
        <span class="marks"><button class="heart dis ${o.disliked ? "on" : ""}" title="${o.disliked ? "Скрыта — нажмите, чтобы вернуть в подборку" : "Не нравится — скрыть из подборки, таблицы, карты и дашборда. Сбор по ней продолжится; посмотреть и вернуть — кнопка «Скрытые»"}">${ICON.dislike}</button>
        <button class="heart ${o.liked ? "on" : ""}" title="${o.liked ? "В избранном — нажмите, чтобы убрать" : "Добавить в избранное: фильтр «Избранное» и отдельный блок на дашборде"}">${ICON.heart}</button></span></div>
      <div class="media-bottom"><div><div class="price" title="${esc(priceTip(o))}">${fmt(o.price)} ₽ ${oldPrice(o)}</div>
        <div class="ppm" title="${isLand ? "Цена за сотку участка" : "Цена за квадратный метр общей площади"}${o.priceMax > o.price ? `; на других сайтах цена до ${fmt(o.priceMax)} ₽` : ""}">${ppmLine}${o.priceMax > o.price ? ` · до ${mln(o.priceMax)} млн` : ""}</div></div>${delta(o)}</div>
    </div>
    <div class="body">
      <div class="facts">${factsHtml}</div>
      <div class="addr" title="${o.manual_merged ? "Адрес основной карточки" : "Адрес (самый подробный из объявлений объекта)"}">${ICON.pin}<span>${esc(o.address || "адрес не указан")}</span></div>
      ${meta ? `<div class="meta" title="Жилая площадь, кухня, год постройки — со страниц объявлений">${esc(meta)}</div>` : ""}
      <div class="tags">${tags(o)}</div>
      ${o.note ? `<div class="card-note" title="${esc("Личная заметка (клик по кнопке ✎ или карточке — изменить):\n" + o.note)}">${ICON.note}<span>${esc(o.note)}</span></div>` : ""}
      ${cardImpNotesHtml(o)}
      ${offers(o)}
      <p class="desc" title="Начало описания; полностью — в окне карточки (клик по карточке)">${esc((o.p.description || "").slice(0, 320))}</p>
    </div>
    <div class="card-foot"><span title="Когда объект впервые появился в базе; число объявлений на всех сайтах">с ${dt(o.first_seen)} · ${n} ${plural(n, "объявление", "объявления", "объявлений")}</span>
      <span class="acts"><button class="icon-btn export-btn ${expOn ? "on" : ""}" title="${esc(exportBtnTip(o))}">${ICON.share}</button>${o.manual_merged ? `<button class="icon-btn unmerge-btn" title="${esc(unmergeBtnTip(o))}">${ICON.unmerge}</button>` : ""}<button class="icon-btn merge-btn ${picking ? "on" : ""}" title="${esc(mergeBtnTip(o))}">${ICON.merge}</button><button class="icon-btn note-btn ${o.note ? "on" : ""}" title="${esc(o.note ? "Изменить заметку" : "Добавить заметку к квартире")}">${ICON.note}</button>${o.lat != null ? `<button class="icon-btn pin" title="Показать на карте рядом">${ICON.map}</button>` : ""}${spOn ? `<button class="icon-btn spotlight-btn" data-spot="${esc(o.id)}" title="Подсветить партнёру в открытом окне RealtyWatch">${ICON.spot}</button>` : ""}</span></div>
  </article>`;
}

// Плашка на скрытой карточке, в которую после скрытия добавились объявления
function freshNote(o) {
  const n = o.fresh.length, where = [...new Set(o.fresh.map(i => SRC[i.source]))].join(", ");
  return `<div class="fresh-note" title="${esc("Новые объявления подсвечены ниже. Если это другая квартира, которая вас интересует, — верните карточку в подборку (👎 ещё раз). " +
    "Если та же квартира на другом сайте или такая же неинтересная — «Оставить скрытой»: кружок на кнопке «Скрытые» погаснет")}">
    ${ICON.dislike}<span>После скрытия ${plural(n, "добавилось", "добавились", "добавилось")} ${n} ${plural(n, "объявление", "объявления", "объявлений")}: ${esc(where)}</span>
    <button class="keep-hidden">Оставить скрытой</button></div>`;
}

// «Оставить скрытой»: дизлайк ставится и новым объявлениям — карточка больше не считается изменившейся
async function keepHidden(id) {
  const o = OBJS.find(x => x.id === id);
  if (!o || !o.fresh.length) return;
  const keys = o.fresh.map(key);
  o.fresh.forEach(i => { i.disliked = true; i.liked = false; });
  o.fresh = [];
  try {
    await post("/api/dislike", { keys, on: true });
  } catch (e) {
    toast("warn", "Не удалось сохранить", e.message);
  }
  render();
}

const CARD_DOM = new Map();

function cardSig(o) {
  const impSig = (o.imported_notes || []).map(n => `${n.origin_id}:${n.ts}:${n.text}`).join("|");
  const spSig = SPOTLIGHT && SPOTLIGHT.id === o.id ? SPOTLIGHT.from : "";
  return `${o.id}\x01${o.zone}\x01${o.price}\x01${o.priceMax}\x01${o.liked ? 1 : 0}\x01${o.disliked ? 1 : 0}\x01${o.fresh.length}\x01${o.active ? 1 : 0}\x01${o.excluded || ""}\x01${o.manual_merged ? 1 : 0}\x01${o.renovation || ""}\x01${o.address}\x01${o.note_ts}\x01${o.note}\x01${impSig}\x01${o.p.source}:${o.p.source_id}\x01${o.id === PICK ? 1 : 0}\x01${MERGE_PICK === o.id ? 1 : 0}\x01${EXPORT_PICK.has(o.id) ? 1 : 0}\x01${canSpotlight() ? 1 : 0}\x01${spSig}\x01${o.rooms}\x01${o.area}\x01${o.kitchen_area ?? ""}\x01${o.build_year ?? ""}\x01${o.floor}/${o.floors}\x01${o.lat != null ? 1 : 0}\x01${o.img ? key(o.img) : ""}\x01${o.relisted ? o.relisted.diff : ""}\x01${o.items.map(i => `${i.source}:${i.source_id}:${i.price}:${i.active ? 1 : 0}:${i.missed || 0}:${i.off_site ? 1 : 0}:${i.manual_primary ? 1 : 0}`).join(",")}`;
}

function getCardEl(o) {
  const sig = cardSig(o);
  const hit = CARD_DOM.get(o.id);
  if (hit && hit.sig === sig) return hit.el;
  const tpl = document.createElement("template");
  tpl.innerHTML = card(o).trim();
  const el = tpl.content.firstElementChild;
  CARD_DOM.set(o.id, { el, sig });
  return el;
}

function syncCardContainer(box, objs) {
  const desired = objs.map(getCardEl);
  const keep = new Set(desired);
  for (let k = box.firstElementChild; k;) {
    const nxt = k.nextElementSibling;
    if (!keep.has(k)) k.remove();
    k = nxt;
  }
  let cur = box.firstElementChild;
  for (const node of desired) {
    if (cur === node) cur = cur.nextElementSibling;
    else box.insertBefore(node, cur);
  }
}

function _refreshCardMergeTips(el) {
  const hasPick = !!MERGE_PICK;
  if (hasPick || renderCards._hadMergePick) {
    const byId = new Map(OBJS.map(o => [o.id, o]));
    el.querySelectorAll(".card").forEach(c => {
      const o = byId.get(c.dataset.id);
      if (o) _setTip(c.querySelector(".merge-btn"), mergeBtnTip(o));
    });
  }
  renderCards._hadMergePick = hasPick;
}

function _syncMergeBanner(el, beforeNode = undefined) {
  const curBar = el.querySelector(":scope > .merge-bar");
  if (MERGE_PICK) {
    const html = mergeBannerHtml();
    if (curBar) curBar.outerHTML = html;
    else if (beforeNode) beforeNode.insertAdjacentHTML("beforebegin", html);
    else el.insertAdjacentHTML("afterbegin", html);
  } else if (curBar) {
    curBar.remove();
  }
}

function _syncExportBanner(el) {
  const curBar = el.querySelector(":scope > .export-bar");
  if (EXPORT_PICK.size) {
    const html = exportBannerHtml();
    const mergeBar = el.querySelector(":scope > .merge-bar");
    if (curBar) curBar.outerHTML = html;
    else if (mergeBar) mergeBar.insertAdjacentHTML("afterend", html);
    else el.insertAdjacentHTML("afterbegin", html);
  } else if (curBar) {
    curBar.remove();
  }
}

const CARDS_PAGE = 120;
let CARDS_LIMIT = CARDS_PAGE, _cardsFilterSig = "";

function _syncMoreBtn(parent, cls, total, shown, onMore) {
  let wrap = parent.querySelector(`:scope > .${cls}`);
  const rem = total - shown;
  if (rem <= 0) {
    if (wrap) wrap.remove();
    return;
  }
  const add = Math.min(CARDS_PAGE, rem);
  const label = `Показать ещё +${add} (осталось ${rem})`;
  if (!wrap) {
    wrap = document.createElement("div");
    wrap.className = `more-bar ${cls}`;
    wrap.innerHTML = `<button type="button" class="btn-sec more-btn"></button>`;
    parent.appendChild(wrap);
  }
  const btn = wrap.querySelector(".more-btn");
  btn.textContent = label;
  btn.onclick = onMore;
}

function renderCards(rows, mapRows = rows) {
  if (sideOn()) {
    if (!SIDE) { SIDE = makeMap("sideMap"); areaControl(SIDE).addTo(SIDE.map); }
    drawMap(SIDE, mapRows);
    hl = null;
  }
  if (CARD_DOM.size > OBJS.length + 60) {
    const liveIds = new Set(OBJS.map(o => o.id));
    for (const k of CARD_DOM.keys()) if (!liveIds.has(k)) CARD_DOM.delete(k);
  }
  const el = $("#cardsList");
  const curSig = `${groupOn() ? 1 : 0}|${JSON.stringify(serializeFilters())}|${AREA.on ? "a" : ""}`;
  if (_cardsFilterSig !== curSig) {
    _cardsFilterSig = curSig;
    CARDS_LIMIT = CARDS_PAGE;
  }
  const LIMIT = CARDS_LIMIT;
  if (PICK) {
    // выбранная квартира показывается, даже если её скрывают фильтры или лимит карточек
    const p = OBJS.find(o => o.id === PICK);
    const shown = groupOn() ? rows.filter(o => o.zone === p?.zone).slice(0, LIMIT) : rows.slice(0, LIMIT * 2);
    if (p && !shown.includes(p)) rows = [p, ...rows.filter(o => o !== p)];
  }
  if (SPOTLIGHT && SPOTLIGHT.id !== PICK) {
    // подсвеченная партнёром квартира гарантированно выводится, даже если скрыта фильтрами или лимитом
    const sp = OBJS.find(o => o.id === SPOTLIGHT.id);
    const shown = groupOn() ? rows.filter(o => o.zone === sp?.zone).slice(0, LIMIT) : rows.slice(0, LIMIT * 2);
    if (sp && !shown.includes(sp)) rows = [sp, ...rows.filter(o => o !== sp)];
  }
  if (!rows.length) {
    const liked = $("#fLiked").checked, hidden = $("#fHidden").checked, manual = $("#fManual").checked, area = areaOn() && mapRows.length;
    const [head, text] = hidden ? ["Скрытых квартир нет", "Нажмите 👎 на карточке, чтобы убрать квартиру из подборки — она появится здесь"]
      : liked ? ["В избранном пока пусто", "Нажмите ♥ на карточке, чтобы добавить объект"]
      : manual ? ["Карточек, объединённых вручную, нет", "Объединить объявления одной квартиры можно кнопкой со значком звена внизу карточки"]
      : area ? ["В видимой области карты квартир нет", "Сдвиньте или отдалите карту и нажмите «Обновить» на карте — или снимите галочку «Только в видимой области»"]
      : ALL.length ? ["Ничего не найдено", "Ослабьте фильтры или включите другие зоны"] : ["База пока пуста", "Нажмите «Запустить» слева, чтобы собрать объявления"];
    el.innerHTML = mergeBannerHtml() + exportBannerHtml() + `<div class="empty"><b>${head}</b>${text}</div>` + (liked || hidden || manual || area ? "" : aboutTab("cards"));
    return;
  }
  for (const junk of el.querySelectorAll(":scope > .empty, :scope > .about")) junk.remove();
  _syncMergeBanner(el);
  _syncExportBanner(el);
  if (!groupOn()) {
    for (const sec of el.querySelectorAll(":scope > section.zone")) sec.remove();
    let flatBox = el.querySelector(":scope > .cards.flat");
    if (!flatBox) {
      flatBox = document.createElement("div");
      flatBox.className = "cards flat";
      el.appendChild(flatBox);
    }
    const flatLimit = LIMIT * 2;
    syncCardContainer(flatBox, rows.slice(0, flatLimit));
    _syncMoreBtn(el, "flat-more", rows.length, Math.min(rows.length, flatLimit), () => {
      CARDS_LIMIT += CARDS_PAGE;
      renderCards(rows, mapRows);
    });
    _refreshCardMergeTips(el);
    return;
  }
  const oldFlat = el.querySelector(":scope > .cards.flat");
  if (oldFlat) oldFlat.remove();
  const oldFlatMore = el.querySelector(":scope > .flat-more");
  if (oldFlatMore) oldFlatMore.remove();
  const zones = Object.keys(ZONE);
  for (let zi = 0; zi < zones.length; zi++) {
    const z = zones[zi];
    const zr = rows.filter(o => o.zone === z);
    let sec = el.querySelector(`:scope > section.zone[data-zone="${z}"]`);
    if (!zr.length) {
      if (sec) sec.remove();
      continue;
    }
    const ppm = median(zr.map(o => o.price_m2).filter(Boolean)), pr = median(zr.map(o => o.price).filter(Boolean));
    const shownCnt = Math.min(zr.length, LIMIT);
    const subText = `${zr.length} ${plural(zr.length, "объект", "объекта", "объектов")} · медиана ${fmt(ppm)} ₽/м² · ${mln(pr)} млн ₽${zr.length > shownCnt ? ` · показаны первые ${shownCnt}` : ""}`;
    if (!sec) {
      const tpl = document.createElement("template");
      tpl.innerHTML = `<section class="zone" data-zone="${z}"><div class="zone-head" title="${esc(ZONE_TIP[z])}"><div class="zone-mark ${z}">${z}</div>
        <div><h2>${ZONE[z]}</h2><p>${subText}</p></div>
        <div class="rule"></div></div><div class="cards"></div></section>`;
      sec = tpl.content.firstElementChild;
      let anchor = null;
      for (let k = zi + 1; k < zones.length; k++) {
        anchor = el.querySelector(`:scope > section.zone[data-zone="${zones[k]}"]`);
        if (anchor) break;
      }
      el.insertBefore(sec, anchor);
    } else {
      const pEl = sec.querySelector(".zone-head p");
      if (pEl && pEl.textContent !== subText) pEl.textContent = subText;
    }
    syncCardContainer(sec.querySelector(".cards"), zr.slice(0, LIMIT));
    _syncMoreBtn(sec, "zone-more", zr.length, shownCnt, () => {
      CARDS_LIMIT += CARDS_PAGE;
      renderCards(rows, mapRows);
    });
  }
  _refreshCardMergeTips(el);
}

// ♥ и 👎 на карточке. Отметки взаимоисключающие: ♥ снимает 👎 и наоборот (так же и на сервере)
async function toggleLike(id, btn) { return toggleMark(id, "liked", btn); }
async function toggleDislike(id, btn) { return toggleMark(id, "disliked", btn); }

async function toggleMark(id, kind, btn) {
  const o = OBJS.find(x => x.id === id);
  if (!o) return;
  const other = kind === "liked" ? "disliked" : "liked";
  const on = !o[kind];
  o[kind] = on;
  if (on) o[other] = false;
  o.items.forEach(i => { i[kind] = on; if (on) i[other] = false; });
  o.fresh = freshItems(o);
  CARD_DOM.delete(id);
  if (btn) { btn.classList.toggle("on", on); btn.classList.add("pop"); setTimeout(() => btn.classList.remove("pop"), 400); }
  try {
    await post(kind === "liked" ? "/api/like" : "/api/dislike", { keys: o.items.map(key), on });
  } catch (e) {
    toast("warn", "Не удалось сохранить", e.message);
  }
  if (kind === "disliked") {
    // квартира уходит из списка (или возвращается из «Скрытых») — список перерисовываем сразу
    if (["cards", "table", "map", "changes"].includes(view)) render();
    else if (view === "imports" && IMP_BATCH_ID) { renderHeader([]); openImportBatch(IMP_BATCH_ID); }
    else renderHeader(filtered());
    if (view === "dashboard" && typeof paintDashboard === "function") paintDashboard();
    if (on) toast("ok", "Квартира скрыта", "Её не видно в подборке, таблице, на карте и в списках дашборда. Сбор по ней продолжается. Вернуть — кнопка «Скрытые»",
      { label: "Вернуть", fn: () => toggleDislike(id) });
    else if ($("#fHidden").checked) toast("ok", "Квартира возвращена", "Она снова в подборке");
    return;
  }
  if (($("#fLiked").checked && !on) || view === "changes") render();
  else if (view === "imports" && IMP_BATCH_ID) { renderHeader([]); openImportBatch(IMP_BATCH_ID); }
  else renderHeader(filtered());
}

// ---------- таблица ----------
const COLS = [
  ["sources", "Сайты", o => o.items.map(i => (i.off_site
    ? `<span class="off-link" title="${esc(offTip(i, o.active))}"><i class="sdot ${i.source}"></i> ${SRC[i.source]}</span>`
    : `<a href="${esc(i.url)}" target="_blank" rel="noopener" class="${i.active ? "" : "gone"}" title="${fmt(i.price)} ₽"><i class="sdot ${i.source}"></i> ${SRC[i.source]}</a>`) +
    (o.fresh.includes(i) ? ` <span class="tag miss fresh" title="Добавилось в скрытую карточку после того, как вы её скрыли">новое</span>` : "")).join("<br>")],
  ["zone", "Зона", o => `<i class="zdot ${o.zone}"></i> ${ZONE_SHORT[o.zone]}`],
  ["price", "Цена", o => fmt(o.price) + (o.priceMax > o.price ? `<br><small>до ${fmt(o.priceMax)}</small>` : ""), 1],
  ["price_m2", "₽/м²", o => (o.property_type === "land" ? (o.price_sot ? `${fmt(o.price_sot)}/сот` : "") : fmt(o.price_m2)), 1],
  ["rooms", "Комн./тип", o => (!o.property_type || o.property_type === "flat") ? (o.rooms ?? "") : esc(propLabel(o.property_type)), 1],
  ["area", "м² / сот.", o => o.property_type === "land" ? (o.plot_area != null ? `${fmtSot(o.plot_area)} сот` : "") : ((o.area ?? "") + (o.plot_area != null ? `<br><small>${fmtSot(o.plot_area)} сот</small>` : "")), 1],
  ["floor", "Этаж", o => o.property_type === "land" ? "—" : (!o.property_type || o.property_type === "flat") ? `${o.floor ?? "?"}/${o.floors ?? "?"}` : `${o.floors ?? "?"} эт.`, 1],
  ["renovation", "Ремонт", o => RENO[o.renovation] || ""], ["address", "Адрес", o => (SPOTLIGHT && SPOTLIGHT.id === o.id ? `<span class="spot-tbl-tag">👁 ${esc(SPOTLIGHT.from)}</span> ` : "") + esc(o.address || "")],
  ["note", "Заметка", o => o.note ? `<span class="tbl-note" title="${esc(o.note)}">${esc(o.note)}</span>` : ""],
  ["excluded", "Отсев", o => esc(o.excluded || "")], ["first_seen", "Найдено", o => dt(o.first_seen)],
  ["liked", "♥", o => (o.liked ? "♥" : o.disliked ? `<span class="dis-mark" title="Скрыта — отмечена «не нравится»">${ICON.dislike}</span>` : "") + (canSpotlight() ? ` <button type="button" class="icon-btn sm spotlight-btn tbl-spot" data-spot="${esc(o.id)}" title="Подсветить партнёру">${ICON.spot}</button>` : "")],
];

const TABLE_PAGE = 200;
let TABLE_LIMIT = TABLE_PAGE, _tableFilterSig = "";

function renderTable(rows) {
  const root = $("#view-table");
  if (!rows.length && !ALL.length) {
    root.innerHTML = '<div class="empty"><b>База пока пуста</b>Нажмите «Запустить» слева, чтобы собрать объявления</div>' + aboutTab("table");
    return;
  }
  if (!COLS.some(c => c[0] === tableSort[0])) tableSort = TSORT_DEF.slice();  // колонки больше нет
  const filterSig = `${tableSort.join(":")}|${JSON.stringify(serializeFilters())}`;
  if (_tableFilterSig !== filterSig) {
    _tableFilterSig = filterSig;
    TABLE_LIMIT = TABLE_PAGE;
  }
  {
    const [k, d] = tableSort;
    const v = o => (k === "sources" ? o.sources.length : o[k]) ?? "";
    rows = [...rows].sort((a, b) => (v(a) > v(b) ? 1 : v(a) < v(b) ? -1 : 0) * d);
  }
  const shown = rows.slice(0, TABLE_LIMIT);
  const rem = rows.length - shown.length;
  const moreHtml = rem > 0
    ? `<div class="more-bar tbl-more"><button type="button" class="btn-sec more-btn" id="tblMoreBtn">Показать ещё +${Math.min(TABLE_PAGE, rem)} (показано ${shown.length} из ${rows.length})</button></div>`
    : "";
  root.innerHTML = `<div class="panel"><table class="grid"><thead><tr>${COLS.map(c => `<th data-k="${c[0]}" class="${c[3] ? "num" : ""}" title="Клик — сортировать по колонке «${esc(c[1])}»; порядок запомнится">${c[1]}${tableSort[0] === c[0] ? (tableSort[1] > 0 ? " ↑" : " ↓") : ""}</th>`).join("")}</tr></thead>
    <tbody>${shown.map(o => `<tr class="${o.excluded ? "excl" : ""} ${SPOTLIGHT && SPOTLIGHT.id === o.id ? "spotlighted" : ""}" data-id="${esc(o.id)}" title="Клик — открыть карточку в подборке">${COLS.map(c => `<td class="${c[3] ? "num" : ""}">${c[2](o)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>${moreHtml}`;
  const tbody = root.querySelector("tbody");
  if (tbody) tbody.onclick = e => {
    const sb = e.target.closest(".spotlight-btn");
    if (sb) { e.stopPropagation(); spotlightObject(sb.dataset.spot); return; }
    if (e.target.closest("a, button")) return;
    const tr = e.target.closest("tr[data-id]");
    if (tr) goToCard(tr.dataset.id);
  };
  const thead = root.querySelector("thead");
  if (thead) thead.onclick = e => {
    const th = e.target.closest("th[data-k]");
    if (!th) return;
    const k = th.dataset.k;
    tableSort = tableSort[0] === k ? [k, -tableSort[1]] : [k, 1];
    store.set("rw.tableSort", tableSort.join(":"));
    render();
  };
  const moreBtn = $("#tblMoreBtn");
  if (moreBtn) moreBtn.onclick = () => {
    TABLE_LIMIT += TABLE_PAGE;
    renderTable(rows);
  };
}

// ---------- карты ----------
const COLOR = { cian: "#3E7BFA", avito: "#1FAF6A", yandex: "#F2552F" };
let MAIN = null, SIDE = null, hl = null;
let PICK = null;  // карточка, к которой перешли из таблицы/дашборда: подсвечена, пока по ней не кликнут
let MERGE_PICK = null, mergeBusy = false;  // выбранная первая (основная) карточка для ручного объединения

const objBrief = o => objTitle(o, { includePrice: true });

function manualTip(o) {
  const list = o.items.map(i => `${SRC[i.source]} · ${fmt(i.price)} ₽${i.area ? ` (${i.area} м², ${i.floor ?? "?"}/${i.floors ?? "?"} эт.)` : ""}`).join("\n");
  return "Объединено вручную: текст, описание и параметры взяты от первой выбранной карточки.\n" +
    `Вошедшие объявления (${o.items.length}):\n${list}\n\n` +
    "Разделить все ручные объединения можно в «Настройках → База данных → Разделить объединенные».";
}

function mergeBtnTip(o) {
  if (!MERGE_PICK) return "Объединить с другой карточкой вручную.\n1-й клик — выбрать эту карточку основной (её текст, описание и параметры сохранятся).\n2-й клик по другой карточке (в «Подборке» или «Изменениях») — влить её сюда.";
  if (MERGE_PICK === o.id) return "Выбрана основной для объединения.\nНажмите значок объединения на второй карточке, чтобы влить её в эту.\nПовторный клик сюда или клавиша Esc — отменить выбор.";
  const first = OBJS.find(x => x.id === MERGE_PICK);
  return `Влить эту карточку в выбранную основную${first ? ` (${objBrief(first)})` : ""}.\nОписание и параметры останутся от основной, а все объявления и цены окажутся в одной карточке.`;
}

function unmergeBtnTip() {
  return "Разделить эту объединённую карточку обратно на исходные по обычным правилам программы.\nОтметки «Избранное», «Скрытые» и заметки сохранятся";
}

function _setTip(el, text) {
  if (!el) return;
  if (el.dataset.tip !== undefined) el.dataset.tip = text;
  else el.title = text;
}

function syncMergePickUI(prevId) {
  const byId = new Map(OBJS.map(o => [o.id, o]));
  if (view === "cards") {
    const list = $("#cardsList");
    if (!list || list.querySelector(".empty")) { render(); return; }
    const bar = list.querySelector(":scope > .merge-bar");
    if (MERGE_PICK) {
      const html = mergeBannerHtml();
      if (bar) bar.outerHTML = html;
      else list.insertAdjacentHTML("afterbegin", html);
    } else if (bar) {
      bar.remove();
    }
    for (const id of new Set([prevId, MERGE_PICK].filter(Boolean))) {
      const cardEl = list.querySelector(`.card[data-id="${CSS.escape(id)}"]`);
      if (!cardEl) continue;
      const on = MERGE_PICK === id;
      cardEl.classList.toggle("merging", on);
      cardEl.querySelector(".merge-btn")?.classList.toggle("on", on);
      const note = cardEl.querySelector(":scope > .merge-note");
      if (on && !note) {
        cardEl.insertAdjacentHTML("afterbegin",
          `<div class="merge-note" title="Нажмите значок объединения на второй карточке — она вольётся в эту. Повторный клик сюда или Esc — отмена">${ICON.merge}<span>Выберите вторую карточку (Esc — отмена)</span></div>`);
      } else if (!on && note) {
        note.remove();
      }
      const cached = CARD_DOM.get(id);
      if (cached && cached.el === cardEl && byId.has(id)) cached.sig = cardSig(byId.get(id));
    }
    list.querySelectorAll(".card").forEach(cardEl => {
      const o = byId.get(cardEl.dataset.id);
      if (o) _setTip(cardEl.querySelector(".merge-btn"), mergeBtnTip(o));
    });
    renderCards._hadMergePick = !!MERGE_PICK;
    return;
  }
  if (view === "changes") {
    const root = $("#view-changes");
    const chBar = root?.querySelector(":scope > .ch-bar");
    if (!root || !chBar) { if (typeof paintChanges === "function") paintChanges(); return; }
    const bar = root.querySelector(":scope > .merge-bar");
    if (MERGE_PICK) {
      const html = mergeBannerHtml();
      if (bar) bar.outerHTML = html;
      else chBar.insertAdjacentHTML("afterend", html);
      root.querySelectorAll(".merge-cancel").forEach(b => b.onclick = cancelMerge);
    } else if (bar) {
      bar.remove();
    }
    for (const id of new Set([prevId, MERGE_PICK].filter(Boolean))) {
      const tile = root.querySelector(`.ch-tile[data-id="${CSS.escape(id)}"]`);
      if (!tile) continue;
      const on = MERGE_PICK === id;
      tile.classList.toggle("merging", on);
      tile.querySelector("[data-merge]")?.classList.toggle("on", on);
      const body = tile.querySelector(".ch-body");
      const note = body?.querySelector(":scope > .merge-note");
      if (on && body && !note) {
        body.insertAdjacentHTML("afterbegin",
          `<div class="merge-note ch" title="Нажмите значок объединения на второй карточке — она вольётся в эту. Повторный клик сюда или Esc — отмена">${ICON.merge}<span>Выберите вторую карточку (Esc — отмена)</span></div>`);
      } else if (!on && note) {
        note.remove();
      }
    }
    root.querySelectorAll(".ch-tile[data-id]").forEach(tile => {
      const o = byId.get(tile.dataset.id);
      if (o) _setTip(tile.querySelector("[data-merge]"), mergeBtnTip(o));
    });
    return;
  }
  render();
}

async function unmergeObject(id, triggerEl) {
  if (!id || mergeBusy) return;
  $("#tip")?.classList.remove("on");
  mergeBusy = true;
  const busyEl = triggerEl?.closest?.(".card, .ch-tile") || triggerEl;
  if (busyEl) busyEl.classList.add("is-busy");
  try {
    const r = await post("/api/objects/unmerge", { object_id: id, defer_snapshots: true });
    if (MERGE_PICK === id) MERGE_PICK = null;
    if (PICK === id) PICK = null;
    if (EXPORT_PICK.has(id) && Array.isArray(r.updated)) {
      EXPORT_PICK.delete(id);
      r.updated.forEach(x => x.object_id && EXPORT_PICK.add(x.object_id));
    }
    if (r.updated) applyListingUpdates(r.updated);
    else await loadData();
    if (view === "settings") renderDbInfo();
    toast("ok", "Карточка разделена", `Разошлась на ${r.parts} ${plural(r.parts, "карточку", "карточки", "карточек")}`);
  } catch (e) {
    toast("warn", "Не удалось разделить", e.message || String(e));
  } finally {
    if (busyEl) busyEl.classList.remove("is-busy");
    mergeBusy = false;
  }
}

function mergeBannerHtml() {
  if (!MERGE_PICK) return "";
  const first = OBJS.find(o => o.id === MERGE_PICK);
  const info = objBrief(first);
  return `<div class="merge-bar">${ICON.merge}<span><b>Режим объединения:</b> выберите вторую карточку — она вольётся в${info ? ` <b>${esc(info)}</b>` : " выбранную"}${first && first.address ? ` (${esc(first.address)})` : ""}. Описание и параметры останутся от первой.</span>
    <button type="button" class="btn-sec sm merge-cancel" title="Отменить выбор (Esc)">Отменить (Esc)</button></div>`;
}

function cancelMerge() {
  if (!MERGE_PICK) return;
  const prev = MERGE_PICK;
  MERGE_PICK = null;
  $("#tip")?.classList.remove("on");
  syncMergePickUI(prev);
}

async function toggleMerge(id, triggerEl) {
  if (!id || mergeBusy) return;
  $("#tip")?.classList.remove("on");
  if (!MERGE_PICK) {
    MERGE_PICK = id;
    syncMergePickUI(null);
    return;
  }
  if (MERGE_PICK === id) {
    cancelMerge();
    return;
  }
  const primaryId = MERGE_PICK;
  mergeBusy = true;
  const busyEl = triggerEl?.closest?.(".card, .ch-tile") || triggerEl;
  if (busyEl) busyEl.classList.add("is-busy");
  try {
    const r = await post("/api/objects/merge", { primary_id: primaryId, secondary_id: id, defer_snapshots: true });
    MERGE_PICK = null;
    if (PICK === primaryId || PICK === id) PICK = r.object_id;
    if (EXPORT_PICK.has(primaryId) || EXPORT_PICK.has(id)) {
      EXPORT_PICK.delete(primaryId);
      EXPORT_PICK.delete(id);
      if (r.object_id) EXPORT_PICK.add(r.object_id);
    }
    if (r.updated) applyListingUpdates(r.updated);
    else await loadData();
    if (view === "settings") renderDbInfo();
    toast("ok", "Карточки объединены", `Объявлений в объединённой карточке: ${r.items}. Описание и параметры сохранены от первой карточки`);
  } catch (e) {
    toast("warn", "Не удалось объединить", e.message || String(e));
  } finally {
    if (busyEl) busyEl.classList.remove("is-busy");
    mergeBusy = false;
  }
}

function makeMap(el) {
  const reg = (SETTINGS && SETTINGS.region) || {};
  const center = Array.isArray(reg.center) ? reg.center : ((SETTINGS && SETTINGS.zone && SETTINGS.zone.center) || [44.49, 34.155]);
  const zoom = Number(reg.zoom) || 13;
  const renderer = L.canvas({ padding: 0.5 });
  const m = L.map(el, { zoomControl: true, attributionControl: true, preferCanvas: true, renderer }).setView(center, zoom);
  L.tileLayer("/tiles/{z}/{x}/{y}.png", { maxZoom: 19, attribution: "© OpenStreetMap" }).addTo(m);
  legend().addTo(m);
  const M = { map: m, layer: L.layerGroup().addTo(m), zone: null, zoneBC: null, markers: {}, renderer };
  lockControl(M).addTo(m);
  popupFollowsMouse(M);
  return M;
}

// Подсказка точки (цена, ссылки на объявления) после клика держится, пока мышь на точке, и закрывается, как только
// мышь уходит, — чтобы не загораживать соседние точки. На саму подсказку перейти можно: по её ссылкам кликают.
// Закрывает только движение мыши: если карта сама сдвинулась, чтобы показать подсказку целиком, подсказка остаётся.
function popupFollowsMouse(M) {
  const map = M.map;
  let timer = null;
  const hold = () => { clearTimeout(timer); timer = null; };
  const drop = () => { timer = timer || setTimeout(() => { timer = null; map.closePopup(); }, 250); };
  const tracked = () => M.clicked && M.clicked.isPopupOpen();
  map.on("mousemove", e => {
    if (!tracked()) return;
    if (e.originalEvent.target.closest(".leaflet-popup")) return hold();
    const d = map.latLngToContainerPoint(M.clicked.getLatLng()).distanceTo(e.containerPoint);
    d <= M.clicked.getRadius() + 6 ? hold() : drop();
  });
  map.on("popupopen", e => {
    const el = e.popup.getElement();
    if (el && !el.rwHold) {
      el.rwHold = true;
      el.addEventListener("mouseenter", hold);
      el.addEventListener("mousemove", hold);
    }
  });
  map.on("popupclose", hold);
  map.getContainer().addEventListener("mouseleave", () => { if (tracked()) drop(); });
}

// Цвет точки — набор сайтов объекта (среди выбранных в фильтре): один сайт — его цвет, два — смешанный,
// все три — чёрная точка в белом кольце: её не спутать ни с одной цветной
const ALL3 = "avito+cian+yandex";
const MIX = {
  "cian": "#3E7BFA", "avito": "#1FAF6A", "yandex": "#F2552F",
  "cian+yandex": "#9B5DE5", "avito+yandex": "#F2C230", "avito+cian": "#19B9C4", [ALL3]: "#151515",
};
const MIX_LABEL = {
  "cian": "только ЦИАН", "avito": "только Авито", "yandex": "только Яндекс", "cian+yandex": "ЦИАН + Яндекс",
  "avito+yandex": "Авито + Яндекс", "avito+cian": "ЦИАН + Авито", "avito+cian+yandex": "на всех трёх сайтах",
};
function markerKey(o, srcList = null) {
  const src = srcList || checked("src");
  const s = o.sources.filter(x => src.includes(x));
  return (s.length ? s : o.sources).slice().sort().join("+");
}

function markerStyle(o, on, srcList = null) {
  const k = markerKey(o, srcList), n = k.split("+").length;
  if (k === ALL3)  // белое кольцо толще обычной обводки; тёмный ореол (класс mk-all3) отделяет его от светлой карты
    return { radius: on ? 11 : 7.5, color: o.liked ? "#E0475B" : "#fff", weight: on ? 4.5 : 3.5,
      fillColor: MIX[k], fillOpacity: o.excluded ? .4 : 1, className: "mk-all3" };
  return { radius: on ? 11 : n > 1 ? 8 : 6.5, color: on ? "#111" : o.liked ? "#E0475B" : "#fff", weight: on || o.liked ? 3 : 1.5,
    fillColor: MIX[k] || COLOR[o.p.source], fillOpacity: o.excluded ? .35 : .95 };
}

function markerPopupHtml(o) {
  const links = o.items.map(i => i.off_site
    ? `<span class="off-link" title="${esc(offTip(i, o.active))}">${SRC[i.source]} · ${fmt(i.price)} ₽ (нет на сайте)</span>`
    : `<a href="${esc(i.url)}" target="_blank" rel="noopener">${SRC[i.source]} · ${fmt(i.price)} ₽ →</a>`).join("<br>");
  const infoLine = esc(objTitle(o));
  return `<b>${fmt(o.price)} ₽</b>${o.liked ? " ♥" : ""}<br>${infoLine}<br><span style="opacity:.7">${esc(o.address)}</span><br>${links}`;
}

function legend() {
  const c = L.control({ position: "bottomleft" });
  c.onAdd = () => {
    const d = L.DomUtil.create("div", "map-legend");
    d.innerHTML = Object.keys(MIX).map(k => `<span title="${MIX_LABEL[k]}"><i ${k === ALL3 ? 'class="all3"' : `style="background:${MIX[k]}"`}></i>${MIX_LABEL[k]}</span>`).join("") +
      `<span title="Объект в избранном — отмечен сердечком (♥ в подписи точки)"><i class="liked"></i>♥ избранное</span>` +
      `<span title="Объявление не прошло отсев по параметрам поиска"><i class="dim"></i>отсеяно</span>` +
      `<span title="${esc(ZONE_TIP.A || "Зона A")}"><i class="zone"></i>${esc(ZONE_SHORT.A || "Зона A")}</span>`;
    L.DomEvent.disableClickPropagation(d);
    return d;
  };
  return c;
}

function drawMap(M, rows) {
  if (!M._sizeTimer) M._sizeTimer = setTimeout(() => { M._sizeTimer = null; M.map.invalidateSize(); }, 60);
  if (!(ZE && ZE.M === M)) drawZone(M);  // во время изменения круга его рисует редактор
  const withCoords = rows.filter(o => o.lat != null);
  const keep = new Set(withCoords.map(o => o.id));
  for (const id of Object.keys(M.markers)) {
    if (!keep.has(id)) {
      const old = M.markers[id];
      if (old._halo) M.layer.removeLayer(old._halo);
      M.layer.removeLayer(old);
      delete M.markers[id];
    }
  }
  const activeSrc = checked("src");
  for (const o of withCoords) {
    const st = markerStyle(o, false, activeSrc);
    const cls = st.className || "";
    const sig = `${st.radius}|${st.color}|${st.weight}|${st.fillColor}|${st.fillOpacity}|${cls}`;
    let mk = M.markers[o.id];
    if (mk) {
      mk.obj = o;
      const ll = mk.getLatLng();
      if (ll.lat !== o.lat || ll.lng !== o.lon) {
        mk.setLatLng([o.lat, o.lon]);
        if (mk._halo) mk._halo.setLatLng([o.lat, o.lon]);
      }
      if (mk._sig !== sig || mk._hl) {
        mk._hl = false;
        if (mk._cls !== cls) {
          if (mk._halo) M.layer.removeLayer(mk._halo);
          M.layer.removeLayer(mk);
          mk = null;
        } else {
          mk.setStyle(st);
          mk._sig = sig;
          if (mk._halo) mk._halo.setRadius(st.radius + 1.6);
        }
      }
      if (mk && mk.isPopupOpen()) mk.setPopupContent(markerPopupHtml(o));
    }
    if (!mk) {
      let halo = null;
      if (cls === "mk-all3") {
        halo = L.circleMarker([o.lat, o.lon], {
          radius: st.radius + 1.6,
          color: "rgba(0,0,0,0.65)",
          weight: 1.5,
          fill: false,
          interactive: false,
          renderer: M.renderer,
        }).addTo(M.layer);
      }
      mk = L.circleMarker([o.lat, o.lon], { ...st, renderer: M.renderer })
        .bindPopup(() => markerPopupHtml(mk.obj))
        .addTo(M.layer);
      mk.obj = o;
      mk._sig = sig;
      mk._cls = cls;
      mk._hl = false;
      mk._halo = halo;
      mk.on("click", () => { M.clicked = mk; focusCard(mk.obj.id); });
      M.markers[o.id] = mk;
    }
  }
  const cont = M.map.getContainer();
  if (cont) {
    cont.dataset.markers = String(Object.keys(M.markers).length);
    cont.dataset.halos = String(Object.values(M.markers).filter(m => m._halo).length);
  }
}

function renderMap(rows) { if (!MAIN) MAIN = makeMap("map"); drawMap(MAIN, rows); }

// ---------- подборка: только квартиры в видимой области карты рядом ----------
// Область запоминается в момент, когда ставят галочку или нажимают «Обновить», — а не на каждый сдвиг карты:
// карту двигают, чтобы посмотреть, и список не должен прыгать под рукой. Сдвинули — кнопка «Обновить» подсвечивается.
const AREA = { on: false, bounds: null };
const areaOn = () => AREA.on && !!AREA.bounds && view === "cards" && sideOn();
const inArea = rows => areaOn() ? rows.filter(o => o.lat != null && AREA.bounds.contains([o.lat, o.lon])) : rows;

function areaControl(M) {
  const c = L.control({ position: "topleft" });
  c.onAdd = () => {
    const box = L.DomUtil.create("div", "area-ctl");
    box.innerHTML = `<label class="area-chk" title="Показывать в списке карточек только квартиры, которые сейчас видны на карте. Карта при этом показывает все квартиры по фильтрам — двигайте и приближайте её, а потом нажмите «Обновить»">
        <input type="checkbox"><span>Только в видимой области</span></label>
      <button class="area-upd" disabled title="Взять видимую сейчас область карты и пересобрать по ней список карточек">${ICON.refresh}<span>Обновить</span></button>`;
    L.DomEvent.disableClickPropagation(box);
    L.DomEvent.disableScrollPropagation(box);
    const chk = box.querySelector("input"), upd = box.querySelector(".area-upd");
    const take = () => { AREA.bounds = M.map.getBounds(); upd.classList.remove("stale"); render(); $("#cardsList").scrollTop = 0; };
    chk.checked = AREA.on;
    chk.onchange = () => {
      AREA.on = chk.checked;
      upd.disabled = !AREA.on;
      box.classList.toggle("on", AREA.on);
      if (AREA.on) take(); else { upd.classList.remove("stale"); render(); }
    };
    upd.onclick = take;
    // карту сдвинули или приблизили — список отстал от того, что на экране: подсказываем «Обновить»
    M.map.on("moveend zoomend", () => {
      if (!AREA.on || !AREA.bounds) return;
      const b = M.map.getBounds();
      upd.classList.toggle("stale", !(b.getSouthWest().equals(AREA.bounds.getSouthWest(), 1e-6) && b.getNorthEast().equals(AREA.bounds.getNorthEast(), 1e-6)));
    });
    return box;
  };
  return c;
}

// ---------- круг (зона A) на карте: замок, перенос центра кликом, радиус — за край круга ----------
const LOCK_ICON = {
  closed: '<svg viewBox="0 0 24 24"><rect x="5" y="10.5" width="14" height="10" rx="2.2"/><path d="M8 10.5V7.8a4 4 0 0 1 8 0v2.7"/></svg>',
  open: '<svg viewBox="0 0 24 24"><rect x="5" y="10.5" width="14" height="10" rx="2.2"/><path d="M8 10.5V7.8a4 4 0 0 1 7.6-1.7"/></svg>',
};
const LOCK_TIP = {
  closed: "Границы A/B/C закреплены.\nНажмите на замок, чтобы редактировать любую из трёх зон (круг или полигон).",
  open: "Редактирование границ A/B/C.\nНажмите на замок, чтобы сохранить изменения.",
};
let ZE = null;  // идёт изменение границы: { M, zoneKey: 'A'|'B'|'C', mode: 'circle'|'polygon', center, radius, poly, orig, history, layers, resizing, suppress }

const zoneColor = () => getComputedStyle(document.documentElement).getPropertyValue("--gold").trim() || "#B4873B";
const ZONE_STYLES = {
  A: () => ({ color: zoneColor(), weight: 2.5, dashArray: "7 6", fillColor: zoneColor(), fillOpacity: .10 }),
  B: () => ({ color: "#3E7BFA", weight: 2, dashArray: "6 5", fillColor: "#3E7BFA", fillOpacity: .04 }),
  C: () => ({ color: "#8A7AB8", weight: 1.8, dashArray: "4 6", fillColor: "#8A7AB8", fillOpacity: .02 }),
};

function _boundaryDef(letter) {
  if (BOUNDARIES && BOUNDARIES.zones && BOUNDARIES.zones[letter]) return BOUNDARIES.zones[letter];
  if (letter === "A" && SETTINGS && SETTINGS.zone) {
    const z = SETTINGS.zone;
    return { key: "zone_a", mode: z.mode || (z.polygon ? "polygon" : "circle"), center: z.center, radius_m: z.radius_m, polygon: z.polygon, edit_polygon: z.polygon, has_polygon_file: false };
  }
  return null;
}

function drawZone(M) {
  const bA = _boundaryDef("A");
  const showBC = SHOW_BC || (ZE && ZE.M === M);
  const sig = `${showBC}|${zoneColor()}|${JSON.stringify(BOUNDARIES ? BOUNDARIES.zones : SETTINGS.zone)}`;
  if (M.zone && M._zoneSig === sig) return;
  if (M.zone) { M.zone.remove(); M.zone = null; }
  if (M.zoneBC) { M.zoneBC.remove(); M.zoneBC = null; }
  M._zoneSig = null;

  const bcGroup = L.layerGroup();
  if (showBC) {
    for (const l of ["C", "B"]) {
      if (ZE && ZE.M === M && ZE.zoneKey === l) continue;
      const bd = _boundaryDef(l);
      if (!bd) continue;
      const st = ZONE_STYLES[l]();
      if (bd.mode === "polygon" && Array.isArray(bd.polygon) && bd.polygon.length >= 3) {
        L.polygon(bd.polygon, { ...st, interactive: false }).addTo(bcGroup);
      } else if (bd.center && bd.radius_m) {
        L.circle(bd.center, { radius: bd.radius_m, ...st, interactive: false }).addTo(bcGroup);
      }
    }
    bcGroup.addTo(M.map);
    M.zoneBC = bcGroup;
  }

  if (bA && !(ZE && ZE.M === M && ZE.zoneKey === "A")) {
    const st = ZONE_STYLES.A();
    M.zone = (bA.mode === "polygon" && Array.isArray(bA.polygon) && bA.polygon.length >= 3)
      ? L.polygon(bA.polygon, { ...st, interactive: false }).addTo(M.map)
      : L.circle(bA.center, { radius: bA.radius_m, ...st, interactive: false }).addTo(M.map);
  }
  M._zoneSig = sig;
  const bcBtn = M.lockBox && M.lockBox.querySelector(".zone-bc-btn");
  if (bcBtn) bcBtn.classList.toggle("on", SHOW_BC);
}

function lockControl(M) {
  const c = L.control({ position: "topright" });
  c.onAdd = () => {
    const box = L.DomUtil.create("div", "zone-ctl");
    box.innerHTML = `<div class="leaflet-bar" style="display:flex;gap:0">
        <a href="#" role="button" class="zone-bc-btn${SHOW_BC ? " on" : ""}" title="Показать/скрыть границы города (B) и пригородов (C)">B/C</a>
        <a href="#" role="button" class="zone-lock" title="${esc(LOCK_TIP.closed)}">${LOCK_ICON.closed}</a>
      </div>
      <div class="zone-edit hidden"></div>`;
    L.DomEvent.disableClickPropagation(box);
    L.DomEvent.disableScrollPropagation(box);
    box.querySelector(".zone-lock").addEventListener("click", e => { e.preventDefault(); toggleZoneEdit(M); });
    box.querySelector(".zone-bc-btn").addEventListener("click", e => {
      e.preventDefault();
      SHOW_BC = !SHOW_BC;
      store.set("rw.showBC", SHOW_BC ? "1" : "0");
      for (const mp of [MAIN, SIDE]) { if (mp) { mp._zoneSig = null; drawZone(mp); } }
    });
    M.lockBox = box;
    return box;
  };
  return c;
}

// Точка на окружности к востоку от центра — там стоит ручка радиуса
function eastOf(c, r) {
  return L.latLng(c.lat, c.lng + r / (111320 * Math.cos(c.lat * Math.PI / 180)));
}
function _circleToPolyJs(center, radiusM, segments = 16) {
  const lat = Array.isArray(center) ? center[0] : center.lat;
  const lng = Array.isArray(center) ? center[1] : center.lng;
  const cosLat = Math.max(0.1, Math.cos(lat * Math.PI / 180));
  const out = [];
  for (let i = 0; i < segments; i++) {
    const a = (2 * Math.PI * i) / segments;
    out.push([
      +(lat + (radiusM * Math.sin(a)) / 110540).toFixed(6),
      +(lng + (radiusM * Math.cos(a)) / (111320 * cosLat)).toFixed(6),
    ]);
  }
  return out;
}
function _clonePoly(p) { return (p || []).map(pt => [pt[0], pt[1]]); }
function _ptInPoly(lat, lon, poly) {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const yi = poly[i][0], xi = poly[i][1], yj = poly[j][0], xj = poly[j][1];
    if ((yi > lat) !== (yj > lat) && lon < ((xj - xi) * (lat - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}
function _simplifyPolyJs(pts, tolM = 120) {
  if (!pts || pts.length <= 4) return _clonePoly(pts);
  const step = Math.max(1, Math.ceil(pts.length / 28));
  const out = [];
  for (let i = 0; i < pts.length; i += step) out.push([+pts[i][0].toFixed(6), +pts[i][1].toFixed(6)]);
  return out.length >= 3 ? out : _clonePoly(pts.slice(0, 3));
}
function _zeColor(letter) { return letter === "B" ? "#3E7BFA" : letter === "C" ? "#8A7AB8" : zoneColor(); }
function _zeMaxR(letter) { return letter === "A" ? 50000 : 150000; }

function _zeClearLayers() {
  if (!ZE || !ZE.layerGroup) return;
  ZE.layerGroup.clearLayers();
  ZE.layers = {};
}

function _zePushUndo() {
  if (!ZE) return;
  ZE.history.push(_clonePoly(ZE.poly));
  if (ZE.history.length > 30) ZE.history.shift();
}

function _zeRenderActiveGeometry() {
  if (!ZE) return;
  _zeClearLayers();
  const col = _zeColor(ZE.zoneKey);
  if (ZE.mode === "circle") {
    const circle = L.circle(ZE.center, { radius: ZE.radius, interactive: false, color: col, weight: 3, fillColor: col, fillOpacity: .16 }).addTo(ZE.layerGroup);
    const dot = L.circleMarker(ZE.center, { radius: 5, interactive: false, color: "#fff", weight: 2, fillColor: col, fillOpacity: 1 }).addTo(ZE.layerGroup);
    const handle = L.marker(eastOf(ZE.center, ZE.radius), {
      draggable: true, keyboard: false, title: "Потяните, чтобы изменить радиус",
      icon: L.divIcon({ className: "zone-handle", iconSize: [18, 18], iconAnchor: [9, 9] }),
    }).addTo(ZE.layerGroup);
    ZE.layers = { circle, dot, handle };
    handle.on("drag", () => { ZE.radius = Math.max(50, Math.min(_zeMaxR(ZE.zoneKey), ZE.center.distanceTo(handle.getLatLng()))); circle.setRadius(ZE.radius); _zeRenderPanel(); });
    handle.on("dragend", () => { ZE.suppressUntil = Date.now() + 180; handle.setLatLng(eastOf(ZE.center, ZE.radius)); _zeRenderPanel(); });
  } else {
    if (ZE.poly.length >= 3) {
      L.polygon(ZE.poly, { interactive: false, color: col, weight: 2.8, fillColor: col, fillOpacity: .14 }).addTo(ZE.layerGroup);
    } else if (ZE.poly.length >= 2) {
      L.polyline(ZE.poly, { interactive: false, color: col, weight: 2.5, dashArray: "5 5" }).addTo(ZE.layerGroup);
    }
    const vCls = ZE.zoneKey === "B" ? "poly-vtx zB" : ZE.zoneKey === "C" ? "poly-vtx zC" : "poly-vtx";
    ZE.poly.forEach((pt, idx) => {
      const mk = L.marker(pt, {
        draggable: true, keyboard: false,
        title: `Вершина ${idx + 1}. Тяните, чтобы сдвинуть; ПКМ или Shift+клик — удалить`,
        icon: L.divIcon({ className: vCls, iconSize: [14, 14], iconAnchor: [7, 7] }),
      }).addTo(ZE.layerGroup);
      mk.on("dragstart", () => _zePushUndo());
      mk.on("drag", () => {
        const ll = mk.getLatLng();
        ZE.poly[idx] = [+ll.lat.toFixed(6), +ll.lng.toFixed(6)];
        _zeRedrawPolyShapeOnly();
      });
      mk.on("dragend", () => { ZE.suppressUntil = Date.now() + 180; _zeRenderActiveGeometry(); _zeRenderPanel(); });
      mk.on("contextmenu", ev => {
        L.DomEvent.stop(ev);
        if (ZE.poly.length <= 3) return toast("warn", "Минимум 3 точки", "Нельзя удалить вершину: полигон должен иметь хотя бы 3 угла");
        _zePushUndo();
        ZE.poly.splice(idx, 1);
        _zeRenderActiveGeometry();
        _zeRenderPanel();
      });
      mk.on("click", ev => {
        if (ev.originalEvent && ev.originalEvent.shiftKey) {
          L.DomEvent.stop(ev);
          if (ZE.poly.length <= 3) return toast("warn", "Минимум 3 точки", "Полигон должен иметь хотя бы 3 угла");
          _zePushUndo();
          ZE.poly.splice(idx, 1);
          _zeRenderActiveGeometry();
          _zeRenderPanel();
        }
      });
    });
    if (ZE.poly.length >= 2) {
      const n = ZE.poly.length >= 3 ? ZE.poly.length : ZE.poly.length - 1;
      for (let i = 0; i < n; i++) {
        const a = ZE.poly[i], b = ZE.poly[(i + 1) % ZE.poly.length];
        const mid = [+(0.5 * (a[0] + b[0])).toFixed(6), +(0.5 * (a[1] + b[1])).toFixed(6)];
        const mm = L.marker(mid, {
          draggable: true, keyboard: false, title: "Потяните или кликните — добавить и сдвинуть вершину",
          icon: L.divIcon({ className: "poly-mid", iconSize: [14, 14], iconAnchor: [7, 7] }),
        }).addTo(ZE.layerGroup);
        let insIdx = -1;
        mm.on("dragstart", () => {
          _zePushUndo();
          insIdx = i + 1;
          ZE.poly.splice(insIdx, 0, [...mid]);
          ZE.suppressUntil = Date.now() + 200;
          mm.getElement()?.classList.add("dragging-vtx");
          _zeRedrawPolyShapeOnly();
        });
        mm.on("drag", () => {
          if (insIdx < 0) return;
          const ll = mm.getLatLng();
          ZE.poly[insIdx] = [+ll.lat.toFixed(6), +ll.lng.toFixed(6)];
          _zeRedrawPolyShapeOnly();
        });
        mm.on("dragend", () => {
          if (insIdx >= 0) {
            const ll = mm.getLatLng();
            ZE.poly[insIdx] = [+ll.lat.toFixed(6), +ll.lng.toFixed(6)];
            insIdx = -1;
          }
          ZE.suppressUntil = Date.now() + 200;
          _zeRenderActiveGeometry();
          _zeRenderPanel();
        });
        mm.on("click", ev => {
          L.DomEvent.stop(ev);
          if (insIdx >= 0 || Date.now() < (ZE.suppressUntil || 0)) return;
          ZE.suppressUntil = Date.now() + 150;
          _zePushUndo();
          ZE.poly.splice(i + 1, 0, mid);
          _zeRenderActiveGeometry();
          _zeRenderPanel();
        });
      }
    }
  }
}

function _zeRedrawPolyShapeOnly() {
  if (!ZE || ZE.mode !== "polygon") return;
  const col = _zeColor(ZE.zoneKey);
  if (ZE._livePoly) ZE.layerGroup.removeLayer(ZE._livePoly);
  ZE._livePoly = ZE.poly.length >= 3
    ? L.polygon(ZE.poly, { interactive: false, color: col, weight: 2.8, fillColor: col, fillOpacity: .14 }).addTo(ZE.layerGroup)
    : null;
  if (ZE._livePoly) ZE._livePoly.bringToBack();
}

function _zeLoadZone(letter) {
  const bd = _boundaryDef(letter) || { mode: "circle", center: [44.49, 34.155], radius_m: letter === "A" ? 1035 : letter === "B" ? 3500 : 20000, polygon: null, edit_polygon: null, has_polygon_file: false };
  const c = Array.isArray(bd.center) ? L.latLng(bd.center) : L.latLng(44.49, 34.155);
  const r = Number(bd.radius_m) || (letter === "A" ? 1035 : letter === "B" ? 3500 : 20000);
  const p = _clonePoly(bd.edit_polygon || bd.polygon || []);
  ZE.zoneKey = letter;
  ZE.mode = bd.mode === "polygon" ? "polygon" : "circle";
  ZE.center = c;
  ZE.radius = r;
  ZE.poly = p;
  ZE.history = [];
  ZE.hasOsm = !!bd.has_polygon_file;
  ZE.orig = { mode: ZE.mode, center: c, radius: r, poly: _clonePoly(p) };
  ZE.M._zoneSig = null;
  drawZone(ZE.M);
  _zeRenderActiveGeometry();
  _zeRenderPanel();
}

function toggleZoneEdit(M, initialZone = "A") {
  if (ZE && ZE.M === M && initialZone === ZE.zoneKey) return finishZoneEdit();
  if (ZE) endZoneEdit();
  if (Object.values(lastStates).includes("running"))
    return toast("warn", "Идёт сбор данных", "Границы можно изменить после окончания сбора: зоны пересчитываются по всей базе");
  const map = M.map;
  ZE = { M, zoneKey: initialZone, mode: "circle", center: L.latLng(44.49, 34.155), radius: 1035, poly: [], orig: {}, history: [], layers: {}, resizing: false, suppressUntil: 0, layerGroup: L.layerGroup().addTo(map), _livePoly: null };
  map.closePopup();

  ZE.onMove = e => {
    if (!ZE || ZE.mode !== "circle") return;
    const near = edgeDistance(e.containerPoint) < 9;
    if (ZE.resizing) {
      ZE.radius = Math.max(50, Math.min(_zeMaxR(ZE.zoneKey), ZE.center.distanceTo(e.latlng)));
      if (ZE.layers.circle) ZE.layers.circle.setRadius(ZE.radius);
      if (ZE.layers.handle) ZE.layers.handle.setLatLng(eastOf(ZE.center, ZE.radius));
      _zeRenderPanel();
    }
    map.getContainer().classList.toggle("zone-near-edge", near || ZE.resizing);
  };
  ZE.onDown = e => {
    if (!ZE || ZE.mode !== "circle" || edgeDistance(e.containerPoint) >= 9) return;
    ZE.resizing = true;
    map.dragging.disable();
  };
  ZE.onUp = () => {
    if (!ZE || !ZE.resizing) return;
    ZE.resizing = false;
    ZE.suppressUntil = Date.now() + 180;
    map.dragging.enable();
  };
  ZE.onClick = e => {
    if (!ZE) return;
    if (Date.now() < (ZE.suppressUntil || 0)) return;
    if (ZE.mode === "circle") {
      ZE.center = e.latlng;
      if (ZE.layers.circle) ZE.layers.circle.setLatLng(e.latlng);
      if (ZE.layers.dot) ZE.layers.dot.setLatLng(e.latlng);
      if (ZE.layers.handle) ZE.layers.handle.setLatLng(eastOf(e.latlng, ZE.radius));
      _zeRenderPanel();
    } else if (ZE.poly.length < 3) {
      _zePushUndo();
      ZE.poly.push([+e.latlng.lat.toFixed(6), +e.latlng.lng.toFixed(6)]);
      _zeRenderActiveGeometry();
      _zeRenderPanel();
    }
  };
  map.on("mousemove", ZE.onMove).on("mousedown", ZE.onDown).on("mouseup", ZE.onUp).on("click", ZE.onClick);
  map.doubleClickZoom.disable();
  document.addEventListener("mouseup", ZE.onUp);
  map.getContainer().classList.add("zone-editing");
  const lock = M.lockBox.querySelector(".zone-lock");
  lock.innerHTML = LOCK_ICON.open;
  lock.title = LOCK_TIP.open;
  lock.classList.add("open");
  M.lockBox.querySelector(".zone-edit").classList.remove("hidden");
  _zeLoadZone(initialZone);
}

// Расстояние в пикселях от точки экрана до окружности круга
function edgeDistance(pt) {
  const map = ZE.M.map, c = map.latLngToContainerPoint(ZE.center), e = map.latLngToContainerPoint(eastOf(ZE.center, ZE.radius));
  return Math.abs(pt.distanceTo(c) - c.distanceTo(e));
}

function setZoneRadius(r, moveHandle) {
  ZE.radius = Math.max(50, Math.min(_zeMaxR(ZE.zoneKey), r));
  if (ZE.layers.circle) ZE.layers.circle.setRadius(ZE.radius);
  if (moveHandle && ZE.layers.handle) ZE.layers.handle.setLatLng(eastOf(ZE.center, ZE.radius));
  _zeRenderPanel();
}

function _zeRenderPanel() {
  if (!ZE) return;
  const box = ZE.M.lockBox.querySelector(".zone-edit");
  const tabs = [["A", "Зона A"], ["B", "Город B"], ["C", "Приг. C"]]
    .map(([k, lbl]) => `<button type="button" class="${ZE.zoneKey === k ? "on" : ""}" data-zt="${k}">${lbl}</button>`).join("");
  const modes = `<button type="button" class="${ZE.mode === "circle" ? "on" : ""}" data-zm="circle">○ Круг</button>
    <button type="button" class="${ZE.mode === "polygon" ? "on" : ""}" data-zm="polygon">⬠ Полигон</button>`;
  const body = ZE.mode === "circle"
    ? `<div class="ze-row"><span>Радиус</span><b>${fmt(Math.round(ZE.radius))} м</b></div>
       <div class="ze-row"><span>Центр</span><b>${ZE.center.lat.toFixed(5)}, ${ZE.center.lng.toFixed(5)}</b></div>
       <div class="zone-poly-tools"><button type="button" data-zp="c2p">Круг → Полигон</button></div>
       <div class="ze-hint">Клик по карте — центр. Тяните край круга или белую ручку — радиус.</div>`
    : `<div class="ze-row"><span>Вершин</span><b>${ZE.poly.length}</b></div>
       <div class="zone-poly-tools">
         <button type="button" data-zp="undo" ${ZE.history.length ? "" : "disabled"}>Назад</button>
         <button type="button" data-zp="simp" ${ZE.poly.length > 6 ? "" : "disabled"}>Упростить</button>
         <button type="button" data-zp="clear">Очистить</button>
         ${ZE.hasOsm ? `<button type="button" data-zp="osm">Сброс OSM</button>` : ""}
       </div>
       <div class="ze-hint">${ZE.poly.length < 3 ? "Кликните по карте минимум 3 раза." : "Тяните вершины; пунктир на ребре — добавить; ПКМ/Shift+клик — удалить."}</div>`;

  box.innerHTML = `<div class="zone-tabs">${tabs}</div><div class="zone-mode-seg">${modes}</div>${body}
    <div class="ze-acts"><button type="button" class="btn-sec sm" data-ze="cancel">Отменить</button>
      <button type="button" class="btn-pri sm" data-ze="save">${ICON.ok}Готово</button></div>`;

  box.querySelectorAll("[data-zt]").forEach(b => b.onclick = () => _zeLoadZone(b.dataset.zt));
  box.querySelectorAll("[data-zm]").forEach(b => b.onclick = () => {
    const next = b.dataset.zm;
    if (next === ZE.mode) return;
    ZE.mode = next;
    if (next === "polygon" && ZE.poly.length < 3) {
      ZE.poly = _circleToPolyJs(ZE.center, ZE.radius, 16);
    }
    _zeRenderActiveGeometry();
    _zeRenderPanel();
  });
  const c2p = box.querySelector('[data-zp="c2p"]');
  if (c2p) c2p.onclick = () => { ZE.mode = "polygon"; ZE.poly = _circleToPolyJs(ZE.center, ZE.radius, 16); _zeRenderActiveGeometry(); _zeRenderPanel(); };
  const undo = box.querySelector('[data-zp="undo"]');
  if (undo) undo.onclick = () => { if (ZE.history.length) { ZE.poly = ZE.history.pop(); _zeRenderActiveGeometry(); _zeRenderPanel(); } };
  const simp = box.querySelector('[data-zp="simp"]');
  if (simp) simp.onclick = () => { _zePushUndo(); ZE.poly = _simplifyPolyJs(ZE.poly); _zeRenderActiveGeometry(); _zeRenderPanel(); };
  const clr = box.querySelector('[data-zp="clear"]');
  if (clr) clr.onclick = () => { _zePushUndo(); ZE.poly = []; _zeRenderActiveGeometry(); _zeRenderPanel(); };
  const osm = box.querySelector('[data-zp="osm"]');
  if (osm) osm.onclick = async () => {
    try {
      const r = await post("/api/region/boundary", { zone: ZE.zoneKey, reset_osm: true });
      BOUNDARIES = r.boundaries;
      await loadSettings();
      await loadData();
      _zeLoadZone(ZE.zoneKey);
      toast("ok", `Зона ${ZE.zoneKey} сброшена`, "Восстановлена исходная граница OSM");
    } catch (e) { toast("warn", "Не удалось сбросить", e.message); }
  };
  box.querySelector('[data-ze="cancel"]').onclick = () => endZoneEdit();
  box.querySelector('[data-ze="save"]').onclick = () => finishZoneEdit();
}

function endZoneEdit() {
  if (!ZE) return;
  const { M, layerGroup } = ZE, map = M.map;
  if (layerGroup) layerGroup.remove();
  map.off("mousemove", ZE.onMove).off("mousedown", ZE.onDown).off("mouseup", ZE.onUp).off("click", ZE.onClick);
  document.removeEventListener("mouseup", ZE.onUp);
  map.dragging.enable();
  map.doubleClickZoom.enable();
  map.getContainer().classList.remove("zone-editing", "zone-near-edge");
  const lock = M.lockBox.querySelector(".zone-lock");
  lock.innerHTML = LOCK_ICON.closed;
  lock.title = LOCK_TIP.closed;
  lock.classList.remove("open");
  M.lockBox.querySelector(".zone-edit").classList.add("hidden");
  ZE = null;
  M._zoneSig = null;
  drawZone(M);
}

function finishZoneEdit() {
  const { zoneKey, mode, center, radius, poly, orig } = ZE;
  if (mode === "polygon" && poly.length < 3) {
    return toast("warn", "Нужно минимум 3 точки", "Добавьте вершины полигона или переключитесь на круг");
  }
  const r = Math.round(radius);
  const unchanged = mode === orig.mode && (mode === "circle"
    ? (orig.center.distanceTo(center) < 1 && r === Math.round(orig.radius))
    : (JSON.stringify(poly) === JSON.stringify(orig.poly)));
  if (unchanged) return endZoneEdit();

  const objs = OBJS.filter(o => o.active && o.lat != null);
  const inShape = (o, m, c, rad, pl) => m === "polygon"
    ? (pl.length >= 3 && _ptInPoly(o.lat, o.lon, pl))
    : (L.latLng(o.lat, o.lon).distanceTo(c) <= rad);
  const inN = objs.filter(o => !inShape(o, orig.mode, orig.center, orig.radius, orig.poly) && inShape(o, mode, center, r, poly)).length;
  const outN = objs.filter(o => inShape(o, orig.mode, orig.center, orig.radius, orig.poly) && !inShape(o, mode, center, r, poly)).length;
  const desc = mode === "circle" ? `круг, радиус <b>${fmt(r)} м</b>` : `полигон, <b>${poly.length}</b> вершин`;

  $("#modalBody").innerHTML = `<div class="confirm">
      <h3>Сохранить границу зоны ${zoneKey}?</h3>
      <p>Новый контур: ${desc}.</p>
      <p>В зону войдут <b class="good">${inN}</b> ${plural(inN, "квартира", "квартиры", "квартир")}, выйдут <b class="bad">${outN}</b> (по активным с координатами).</p>
      <p class="meta">Зоны объявлений, подборка, карта, дашборд и история графиков пересчитаются.</p>
      <div class="confirm-acts"><button class="btn-sec" data-c="back">Продолжить</button><button class="btn-sec" data-c="revert">Отменить</button>
        <button class="btn-pri" data-c="save">${ICON.ok}Сохранить зону ${zoneKey}</button></div></div>`;
  $("#modal").classList.remove("hidden");
  $('#modalBody [data-c="back"]').onclick = closeModal;
  $('#modalBody [data-c="revert"]').onclick = () => { closeModal(); endZoneEdit(); };
  $('#modalBody [data-c="save"]').onclick = async () => {
    const btn = $('#modalBody [data-c="save"]');
    btn.disabled = true; btn.textContent = "Пересчитываю…";
    try {
      const payload = mode === "circle"
        ? { zone: zoneKey, mode: "circle", center: [center.lat, center.lng], radius_m: r }
        : { zone: zoneKey, mode: "polygon", polygon: poly };
      const res = await post("/api/region/boundary", payload);
      BOUNDARIES = res.boundaries || BOUNDARIES;
      closeModal();
      await loadSettings();
      endZoneEdit();
      await loadData();
      if (view === "settings") renderSettings();
      toast("ok", `Зона ${zoneKey} сохранена`, `Вошло ${res.moved_in}, вышло ${res.moved_out} объявлений. Снимки пересчитаны (${res.snapshots})`);
    } catch (e) {
      closeModal();
      toast("warn", "Граница не сохранена", e.message);
    }
  };
}

function highlight(id, fly) {
  if (!SIDE || !sideOn()) return;
  if (hl && SIDE.markers[hl]) {
    const prev = SIDE.markers[hl];
    const prevSt = markerStyle(prev.obj, false);
    prev._hl = false;
    prev.setStyle(prevSt);
    if (prev._halo) prev._halo.setRadius(prevSt.radius + 1.6);
  }
  hl = id;
  const mk = SIDE.markers[id];
  if (!mk) return;
  const onSt = markerStyle(mk.obj, true);
  mk._hl = true;
  if (mk._halo) mk._halo.setRadius(onSt.radius + 1.6).bringToFront();
  mk.setStyle(onSt).bringToFront();
  if (fly) { SIDE.map.flyTo(mk.getLatLng(), Math.max(SIDE.map.getZoom(), 16), { duration: .6 }); mk.openPopup(); }
}

function focusCard(id) {
  if (view !== "cards") return;
  const el = document.querySelector(`.card[data-id="${CSS.escape(id)}"]`);
  if (!el) return;
  el.scrollIntoView({ block: "center", behavior: "smooth" });
  el.classList.add("focus");
  setTimeout(() => el.classList.remove("focus"), 1800);
}

const groupOn = () => $("#btnGroup").classList.contains("active");
function setGroup(on) {
  $("#btnGroup").classList.toggle("active", on);
  store.set("rw.group", on ? "1" : "0");
  render();
}

// Перетаскиваемый разделитель карточек и карты; ширина карты хранится в % от ширины области
function initGutter() {
  const g = $("#gutter"), split = $("#split");
  const saved = parseFloat(store.get("rw.mapW", ""));
  if (saved) split.style.setProperty("--map-w", `${saved}%`);
  let drag = null;
  g.addEventListener("pointerdown", e => {
    drag = split.getBoundingClientRect();
    g.setPointerCapture(e.pointerId);
    split.classList.add("dragging");
    e.preventDefault();
  });
  g.addEventListener("pointermove", e => {
    if (!drag) return;
    const w = Math.max(260, Math.min(drag.right - e.clientX - 8, drag.width - 300));
    split.style.setProperty("--map-w", `${(100 * w / drag.width).toFixed(2)}%`);
    if (SIDE) SIDE.map.invalidateSize({ pan: false });
  });
  const end = () => {
    if (!drag) return;
    drag = null;
    split.classList.remove("dragging");
    store.set("rw.mapW", parseFloat(split.style.getPropertyValue("--map-w")) || "");
    if (SIDE) SIDE.map.invalidateSize();
  };
  g.addEventListener("pointerup", end);
  g.addEventListener("pointercancel", end);
  g.addEventListener("dblclick", () => {
    split.style.removeProperty("--map-w");
    store.set("rw.mapW", "");
    if (SIDE) setTimeout(() => SIDE.map.invalidateSize(), 50);
  });
}

const sideOn = () => $("#split").classList.contains("with-map");
function setSide(on) {
  $("#split").classList.toggle("with-map", on);
  $("#btnSide").classList.toggle("active", on);
  store.set("rw.sideMap", on ? "1" : "0");
  if (on) render();
}

// ---------- прогоны ----------
function runGroupBadge(g) {
  if (g.runs.some(r => r.status === "running")) return `<span class="st-badge running">идёт сбор</span>`;
  return `<span class="st-badge ${g.bad ? "partial" : "done"}">${g.bad ? "неудачный" : "готово"}</span>`;
}

// в итоге прогона цифры уже есть в строке; важна приписка в скобках — ею сбор сам признаётся,
// что выдаче верить нельзя («пропало 40 из 400 — похоже на сбой», «выдача неполная»)
function runNote(r) {
  const m = /\(([^)]*)\)\s*$/.exec(r.message || "");
  return m ? m[1] : r.status === "done" ? "" : r.message || "";
}

function runLowCoverage(r) {
  return !!(r.declared && r.collected != null && r.collected < (r.source === "cian" ? 0.85 : 0.95) * r.declared && r.source !== "avito");
}

let RUNS_FILTER = { from: "", to: "" };
let RUNS_SELECTED = new Set();

function isAnyRunning(status) {
  const src = status || LAST_STATUS || {};
  return Object.values(src).some(v => !!(v && (v.running || v.state === "running")));
}

function syncRunButtons(status) {
  const running = isAnyRunning(status);
  const runBtn = $("#btnRun"), stopBtn = $("#btnStop");
  if (runBtn) {
    runBtn.disabled = running;
    runBtn.classList.toggle("is-busy", running);
    runBtn.title = running ? "Идёт сбор данных" : "Запустить сбор выбранных сайтов сейчас";
  }
  if (stopBtn) {
    stopBtn.disabled = !running;
    stopBtn.classList.toggle("is-active", running);
    stopBtn.title = running ? "Остановить сбор (текущая страница будет дочитана)" : "Сбор не запущен";
  }
  const rpGo = $("#rpGo");
  if (rpGo) rpGo.disabled = running || RUNS_SELECTED.size === 0;
}

async function renderRuns() {
  const qs = new URLSearchParams({ limit: "200" });
  if (RUNS_FILTER.from) qs.set("from", RUNS_FILTER.from);
  if (RUNS_FILTER.to) qs.set("to", RUNS_FILTER.to);
  const groups = await api(`/api/db/launches?${qs.toString()}`);
  const hm = s => (s || "").replace("T", " ").slice(11, 16);
  const num = (label, v, cls = "", tip = "") => v == null ? ""
    : `<span class="rp-num"${tip ? ` title="${esc(tip)}"` : ""}>${label} <b${cls ? ` class="${cls}"` : ""}>${fmt(v)}</b></span>`;
  const validIds = new Set(groups.flatMap(g => g.runs.map(r => String(r.id))));
  for (const id of [...RUNS_SELECTED]) {
    if (!validIds.has(String(id))) RUNS_SELECTED.delete(id);
  }
  const toolbar = `<div class="runs-tools">
    <div class="runs-dates">
      <label><span>с</span><input type="date" id="runsFrom" value="${esc(RUNS_FILTER.from)}"></label>
      <label><span>по</span><input type="date" id="runsTo" value="${esc(RUNS_FILTER.to)}"></label>
      <button type="button" class="btn-sec sm" id="runsClearDates"${RUNS_FILTER.from || RUNS_FILTER.to ? "" : " disabled"}>Сбросить</button>
    </div>
    <div class="runs-sel-acts">
      <button type="button" class="chip" id="rpBad" title="Отметить все запуски, где хотя бы один сайт закончил не «готово»"${groups.length ? "" : " disabled"}>Отметить неудачные</button>
      <button type="button" class="chip" id="rpNone"${groups.length ? "" : " disabled"}>Снять все</button>
      <span class="meta" id="rpCount">Ничего не выбрано</span>
      <button type="button" class="btn-sec sm danger" id="rpGo" disabled>Удалить выбранные…</button>
    </div>
  </div>`;
  const body = groups.length ? `<div class="runs-groups">${groups.map((g, k) => `<div class="rp-g">
    <div class="rp-gh">
      <label class="rp-chk" title="Выбрать все сайты этого запуска"><input type="checkbox" class="rp-all" data-k="${k}"></label>
      <span class="rp-when"><b>${dtt(g.started)}</b><i>${g.runs.length} ${plural(g.runs.length, "сайт", "сайта", "сайтов")} · собрано ${fmt(g.collected)}</i></span>
      ${runGroupBadge(g)}
    </div>
    ${g.runs.map(r => {
      const col = r.collected != null ? r.collected : r.found, low = runLowCoverage(r);
      const span = hm(r.started) + (r.finished ? `–${hm(r.finished)}` : "");
      const meta = [span, r.mode].filter(Boolean).join(" · ");
      const timeTip = [`Старт: ${dtt(r.started)}`, r.finished ? `Финиш: ${dtt(r.finished)}` : "", r.mode ? `Режим: ${r.mode}` : ""].filter(Boolean).join("\n");
      const checked = RUNS_SELECTED.has(Number(r.id)) ? " checked" : "";
      return `<div class="rp-r">
        <label class="rp-chk" title="Отметить прогон №${r.id} для удаления"><input type="checkbox" class="rp-run" data-k="${k}" value="${r.id}"${checked}></label>
        <span class="rp-src"><i class="sdot ${r.source}"></i>${SRC[r.source] || r.source}</span>
        <span class="st-badge ${r.status}" title="${esc(STATE_TIP[r.status] || "")}">${STATE[r.status] || r.status}</span>
        ${meta ? `<span class="rp-time" title="${esc(timeTip)}">${esc(meta)}</span>` : ""}
        ${num("стр.", r.pages)}${num("заявлено", r.declared, "", "Сколько объявлений сайт заявил в выдаче")}${num("собрано", col, low ? "bad" : "", low ? `Собрано меньше ожидаемой доли от заявленных ${fmt(r.declared)}` : "Сколько уникальных объявлений получено")}${num("новых", r.new)}${num("изм.", r.changed)}${num("снято", r.removed)}
        <span class="rp-msg" title="${esc(r.message || "")}">${esc(runNote(r))}</span>
        <span class="rp-act">${r.can_continue ? `<button type="button" class="btn-sec sm rp-cont" data-continue-run="${r.id}" data-src="${esc(r.source)}" title="Продолжить этот прогон с сохранённой позиции в рамках текущего запуска">${ICON.refresh}Продолжить</button>` : ""}${r.has_log ? `<button class="icon-btn" data-log="${r.id}" title="Подробный журнал прогона: каждый запрос, коды ответов, время, страницы выдачи, сохранённые при сбоях страницы">${ICON.list}</button>` : ""}</span>
      </div>`;
    }).join("")}
  </div>`).join("")}</div>`
    : (RUNS_FILTER.from || RUNS_FILTER.to
      ? `<div class="empty"><b>За выбранный период прогонов нет</b>Измените даты или нажмите «Сбросить»</div>`
      : `<div class="empty"><b>Прогонов ещё не было</b>Запустите сбор данных в панели слева</div>${aboutTab("runs")}`);
  $("#view-runs").innerHTML = toolbar + body;

  const boxes = () => $$("#view-runs .rp-run");
  const go = $("#rpGo");
  const upd = () => {
    RUNS_SELECTED = new Set(boxes().filter(b => b.checked).map(b => +b.value));
    $$("#view-runs .rp-all").forEach(a => {
      const mine = boxes().filter(b => b.dataset.k === a.dataset.k);
      const on = mine.filter(b => b.checked).length;
      a.checked = mine.length > 0 && on === mine.length;
      a.indeterminate = on > 0 && on < mine.length;
    });
    const n = RUNS_SELECTED.size;
    if (go) go.disabled = !n || isAnyRunning(LAST_STATUS);
    const cnt = $("#rpCount");
    if (cnt) cnt.textContent = n ? `Выбрано ${n} ${plural(n, "прогон", "прогона", "прогонов")}` : "Ничего не выбрано";
  };

  $$("#view-runs .rp-all").forEach(a => a.onchange = () => {
    boxes().filter(b => b.dataset.k === a.dataset.k).forEach(b => { b.checked = a.checked; });
    upd();
  });
  boxes().forEach(b => { b.onchange = upd; });
  if ($("#rpBad")) {
    $("#rpBad").onclick = () => {
      const bad = new Set(groups.filter(g => g.bad).flatMap(g => g.runs.map(r => String(r.id))));
      boxes().forEach(b => { if (bad.has(b.value)) b.checked = true; });
      upd();
    };
  }
  if ($("#rpNone")) {
    $("#rpNone").onclick = () => {
      boxes().forEach(b => { b.checked = false; });
      upd();
    };
  }
  if ($("#runsFrom")) $("#runsFrom").onchange = e => { RUNS_FILTER.from = e.target.value || ""; renderRuns(); };
  if ($("#runsTo")) $("#runsTo").onchange = e => { RUNS_FILTER.to = e.target.value || ""; renderRuns(); };
  if ($("#runsClearDates")) {
    $("#runsClearDates").onclick = () => { RUNS_FILTER = { from: "", to: "" }; renderRuns(); };
  }
  if (go) {
    go.onclick = async () => {
      const ids = [...RUNS_SELECTED];
      if (!ids.length) return;
      go.disabled = true;
      try {
        const p = await post("/api/db/runs/delete", { ids, dry_run: true });
        confirmBox(`Удалить ${ids.length} ${plural(ids.length, "прогон", "прогона", "прогонов")}?`,
          `<p>Будет удалено: <span>объявлений целиком <b>${p.listings}</b></span><span>изменений <b>${p.events}</b></span>
             <span>записей цен <b>${p.prices}</b></span><span>точек графика <b>${p.snapshots}</b></span>${p.unremoved ? `<span>вернётся в продажу <b>${p.unremoved}</b></span>` : ""}</p>
           <p class="meta">Подробные журналы этих прогонов удалятся вместе с ними. История графиков пересчитается.
             Резервная копия базы сохранится в database\\backups.</p>`,
          "Удалить", async () => {
            const r = await post("/api/db/runs/delete", { ids });
            RUNS_SELECTED.clear();
            toast("ok", `Удалено ${r.runs} ${plural(r.runs, "прогон", "прогона", "прогонов")}`,
              `Объявлений: ${r.listings}, изменений: ${r.events}, точек графика: ${r.snapshots}. Копия: ${fileName(r.backup)}`);
            await loadData();
            await renderRuns();
          });
      } catch (e) {
        toast("warn", "Не получилось", e.message);
      } finally {
        upd();
      }
    };
  }
  upd();
  $$("#view-runs [data-log]").forEach(b => b.onclick = () => openRunLog(+b.dataset.log));
  $$("#view-runs [data-continue-run]").forEach(b => b.onclick = () => continueRun({ run_id: +b.dataset.continueRun, source: b.dataset.src }, b));
}

// Подробный журнал прогона в окне: просмотр, сохранение в файл, папка журналов
async function openRunLog(id) {
  let d;
  try { d = await api(`/api/runs/${id}/log`); } catch (e) { return toast("warn", "Журнала нет", e.message); }
  $("#modalBody").innerHTML = `<div class="log-head"><h3>Журнал прогона №${id}</h3><span class="meta">${esc(d.file)}</span>
      <span class="log-acts"><button class="btn-sec" id="logSave" title="Сохранить журнал прогона в файл">${ICON.down}Сохранить в файл…</button>
      <button class="btn-sec" id="logFolder" title="Открыть папку logs: общий журнал, журналы прогонов (runs) и сохранённые страницы (snapshots)">${ICON.folder}Папка журналов</button></span></div>
    ${d.snapshots.length ? `<div class="log-snaps" title="Страницы, которые сайт показал при сбое, — лежат в logs/snapshots">Сохранённые страницы: ${d.snapshots.map(esc).join(", ")}</div>` : ""}
    <pre class="log-text">${esc(d.text)}</pre>`;
  $("#modal").classList.remove("hidden");
  $("#logSave").onclick = async () => {
    const r = desktop() ? await desktop().export_run_log(id) : await post(`/api/runs/${id}/log/export`);
    if (r && r.path) toast("ok", "Журнал сохранён", r.path);
  };
  $("#logFolder").onclick = () => desktop() ? desktop().open_logs_folder() : post("/api/logs/open");
}

// ---------- настройки и база ----------
const sw = (id, on) => `<span class="sw"><input type="checkbox" id="${id}" ${on ? "checked" : ""}><i></i></span>`;

async function renderSettings() {
  await loadSettings();  // свежие значения: задержка Авито могла вырасти во время сбора
  const f = SETTINGS.filters, z = SETTINGS.zone, s = SETTINGS.sites, b = SETTINGS.browser || {};
  const field = (label, control, hint) => `<div class="field"><label>${label}${hint ? `<span class="f-hint">${hint}</span>` : ""}</label>${control}</div>`;
  const modeSel = k => `<select data-site="${k}">${[["auto", "авто"], ["http", "только HTTP"], ["browser", "только браузер"]]
    .map(([v, t]) => `<option value="${v}" ${s[k].mode === v ? "selected" : ""}>${t}</option>`).join("")}</select>`;
  const modeHint = "<b>авто</b> — сначала быстрый HTTP-запрос с отпечатком Chrome; если сайт блокирует, сам переходит на скрытый браузер. " +
    "<b>только HTTP</b> — быстрее, но при блокировке сбор остановится. <b>только браузер</b> — медленнее, но надёжнее на строгих сайтах.";
  $("#view-settings").innerHTML = `<div class="settings">
    <div class="s-card s-params"><h3>Параметры поиска</h3><p class="hint">Передаются сайтам при сборе и используются для отсева. Пустое поле означает <b>без ограничений</b>. После сохранения вся база пересчитывается сразу.</p>
      ${field("Типы недвижимости", `<div class="prop-checks" id="sPropTypes">${PROP_ORDER.map(k => `<label class="prop-pill"><input type="checkbox" name="sPropType" value="${k}" ${(f.property_types || ["flat"]).includes(k) ? "checked" : ""}><span>${PROP_TYPES[k].label}</span></label>`).join("")}</div>`, "Выберите один или несколько типов. Сайты будут искаться по всем отмеченным категориям.")}
      ${field("Комнаты (для квартир)", `<input type="text" id="sRooms" value="${(f.rooms || []).join(", ")}" placeholder="без ограничений">`, "Через запятую. Студия — 0. Пусто — любые комнаты.")}
      ${field("Площадь от / до, м²", `<span class="pair"><input type="number" id="sArea" value="${f.area_min ?? ""}" placeholder="без ограничений"><i>—</i><input type="number" id="sAreaMax" value="${f.area_max ?? ""}" placeholder="без ограничений"></span>`, "Общая площадь квартиры или дома. Пусто — без ограничений. Для участков не применяется.")}
      ${field("Этаж от / до (для квартир)", `<span class="pair"><input type="number" min="1" id="sFloorMin" value="${f.floor_min ?? ""}" placeholder="любой"><i>—</i><input type="number" min="1" id="sFloorMax" value="${f.floor_max ?? ""}" placeholder="любой"></span>`, "Этаж объекта (для квартир). Пусто — любой этаж. Например, 1 — 2 оставит только первый и второй этажи.")}
      ${field("Участок от / до, соток", `<span class="pair"><input type="number" step="0.5" id="sPlotMin" value="${f.plot_area_min ?? ""}" placeholder="без ограничений"><i>—</i><input type="number" step="0.5" id="sPlotMax" value="${f.plot_area_max ?? ""}" placeholder="без ограничений"></span>`, "Площадь земельного участка в сотках (для домов, таунхаусов, дач и участков). Пусто — без ограничений.")}
      ${field("Цена от, ₽", `<input type="number" id="sPmin" value="${f.price_min ?? ""}" placeholder="без ограничений">`, "Нижняя граница цены. Пусто — без ограничений.")}
      ${field("Цена до, ₽", `<input type="number" id="sPmax" value="${f.price_max ?? ""}" placeholder="без ограничений">`, "Верхняя граница цены. Пусто — без ограничений.")}
      ${field("Ремонт", `<select id="sReno">
        <option value="exclude_none" ${f.renovation === "exclude_none" ? "selected" : ""}>без ремонта — отсеять</option>
        <option value="strict" ${f.renovation === "strict" ? "selected" : ""}>только указанный ремонт</option>
        <option value="off" ${f.renovation === "off" ? "selected" : ""}>не учитывать</option></select>`,
        "<b>без ремонта — отсеять</b>: убираются «требует ремонта», «без отделки», черновая/предчистовая (по полю сайта или тексту); где ремонт не указан — остаётся с жёлтой меткой. <b>только указанный</b>: остаются лишь объявления с явно указанным ремонтом. У Авито и Яндекса вид ремонта берётся из поля «Ремонт» сайта, у ЦИАН — отдельными выдачами по каждому виду ремонта (в его общей выдаче вида ремонта нет); описание читается, только если сайт вид ремонта не сообщил.")}
      ${field("Исключать обременение", sw("sEnc", f.exclude_encumbrance), "Ищет в тексте «обременение», «арест», «в залоге», «залог у банка». Отрицания («без обременений», «аресты сняты») не считаются. Выключено — объявление остаётся с меткой «обременение?».")}
      ${field("Исключать доли", sw("sShare", f.exclude_share), "Категория «доля» на ЦИАН, заголовок «Доля…» на Авито, в тексте «доля», «1/2 доли», «долевая собственность».")}
      ${field("Исключать аукционы и торги", sw("sAuc", f.exclude_auction), "В тексте «аукцион», «торги», «банкротство», «конкурсный управляющий». «Торг уместен» не считается.")}
      ${field("Исключать апартаменты", sw("sAparts", !!f.exclude_apartments), "Отсеивает апартаменты (в них нельзя оформить постоянную прописку) — по признаку площадки и заголовку объявления.")}
    </div>
    <div class="s-card s-geo"><h3>Территория и зоны A/B/C</h3>
      <p class="hint">Выберите любой город из пресетов или через OpenStreetMap. Все три границы (A, B, C) можно редактировать вручную на карте — в режиме круга или полигона.</p>
      <div class="geo-summary" id="geoSummary">
        <div class="geo-sum-row"><b>Город / регион:</b><span>${esc((SETTINGS.region || {}).display_name || "Ялта")}</span></div>
        <div class="geo-sum-row"><span>A: ${esc(ZONE.A)}</span><span class="meta">${((SETTINGS.region || {}).zone_a || {}).mode === "polygon" ? "полигон" : `круг ${fmt(z.radius_m)} м`}</span></div>
        <div class="geo-sum-row"><span>B: ${esc(ZONE.B)}</span><span class="meta">${((SETTINGS.region || {}).zone_b || {}).mode === "circle" ? "круг" : "полигон"}</span></div>
        <div class="geo-sum-row"><span>C: ${esc(ZONE.C)}</span><span class="meta">${((SETTINGS.region || {}).zone_c || {}).mode === "circle" ? "круг" : "полигон"}</span></div>
      </div>
      <div class="btn-row" style="margin-bottom:10px">
        <button type="button" class="btn-pri sm" id="btnOpenSessionMgr">⚙ Управление сессией и зонами…</button>
        <button type="button" class="btn-sec sm" id="btnPickCity">Сменить город (каталог / OSM)…</button>
        <button type="button" class="btn-sec sm" id="btnEditZonesMap">Редактировать A/B/C на карте</button>
      </div>
      ${field("Отсеивать вне внешнего контура C", sw("sFilterOutC", (SETTINGS.region || {}).filter_outside_c !== false), "Если включено, объявления за пределами внешней границы C помечаются как отсеянные (например, соседний город, подмешанный сайтом).")}
      ${field("Центр зоны A — широта", `<input type="number" step="0.000001" id="zLat" value="${z.center[0]}">`, "Градусы северной широты центра круга A.")}
      ${field("Центр зоны A — долгота", `<input type="number" step="0.000001" id="zLon" value="${z.center[1]}">`, "Градусы восточной долготы центра круга A.")}
      ${field("Радиус зоны A, м", `<input type="number" id="zR" value="${z.radius_m}">`, "Объекты ближе этого расстояния к центру относятся к зоне A (в режиме круга).")}
    </div>
    <div class="s-card s-collect"><h3>Сбор данных</h3><p class="hint">Как программа забирает объявления. Пазл-капчу Авито программа проходит сама; если сайт покажет другую капчу, окно браузера появится само и прозвучит сигнал — пройдите её, сбор продолжится.</p>
      ${field("ЦИАН", modeSel("cian"), modeHint)}
      ${field("Авито", modeSel("avito"), "Авито блокирует быстрые HTTP-запросы, поэтому в режиме <b>авто</b> он сразу работает через браузер: листает выдачу и открывает объявления, как человек. <b>Только HTTP</b> для Авито не сработает. Это самый медленный сайт.")}
      ${field("Яндекс", modeSel("yandex"), "Яндекс обычно стабильно отвечает на быстрые HTTP-запросы.")}
      ${field("Авито: автоподгонка под объём выдачи", sw("aAutoPages", s.avito.auto_max_pages !== false), "Автоматически поднимает лимит страниц до 100 и при большем объёме делит выдачу по цене (pmin/pmax), чтобы Авито доходил сам.")}
      ${field("Авито: страниц объявлений за прогон", `<input type="number" id="sAvDet" value="${s.avito.max_details}">`, "Сколько новых объявлений Авито открывать за один сбор (ради координат и вида ремонта). Остальные — в следующий раз. Больше — дольше и выше риск ограничения IP.")}
      ${field("Авито: пауза между запросами, с", `<span class="pair"><input type="number" step="1" min="1" id="sAvD0" value="${s.avito.delay[0]}"><i>—</i><input type="number" step="1" min="1" id="sAvD1" value="${s.avito.delay[1]}"></span>`,
        "Случайная пауза в этом диапазоне перед каждым запросом. При ограничении IP растёт сама в ~1,5 раза и сохраняется. " +
        `После 3 сборов подряд без капчи и ограничений понемногу возвращается к заданной здесь${s.avito.delay_base && s.avito.delay_base.join() !== s.avito.delay.join() ? ` (задано ${s.avito.delay_base.join("–")} с, сейчас выросла)` : ""}.`)}
      ${field("Авито: проверок снятых за прогон", `<input type="number" min="0" id="sAvVer" value="${s.avito.max_verify ?? 20}">`, "Сколько пропавших из поиска объявлений Авито открывать за один сбор, чтобы проверить, сняты ли они. Каждая проверка — отдельная страница через браузер с паузой, поэтому много проверок подряд вызывает капчу. Непроверенные получают отметку «нет в поиске»; если их нет в поиске и во втором сборе подряд, программа считает, что на Авито их больше нет — ссылка убирается, а с продажи квартира снимается, только когда её не осталось ни на одном сайте.")}
      ${field("Окно браузера", `<select id="sWin">
        ${[["hidden", "скрытое"], ["visible", "видимое"], ["headless", "без окна (headless)"]]
          .map(([v, t]) => `<option value="${v}" ${(b.window || "hidden") === v ? "selected" : ""}>${t}</option>`).join("")}</select>`,
        "<b>скрытое</b> — полноценное окно за пределами экрана, появляется только для капчи. <b>видимое</b> — можно наблюдать за сбором. <b>headless</b> — без окна; сайты распознают такой режим легче.")}
      ${field("Авито: проходить пазл-капчу автоматически", sw("sAutoCap", b.auto_captcha !== false),
        "Пазл с ползунком (GeeTest) программа собирает сама: находит вырез на картинке и тянет ползунок мышью, как человек. Капчу другого вида (иконки, галочка, символы) или после неудачных попыток проходит человек: окно браузера появится само, прозвучит сигнал и придёт уведомление.")}
      <details class="site-adv-box">
        <summary>Адреса поиска сайтов (для выбранного города)</summary>
        <div class="site-adv-grid">
          <div>
            <small>ЦИАН: region / host</small>
            <div class="url-parse-row"><input type="number" id="sCianReg" value="${s.cian.region ?? ""}" placeholder="region"><input type="text" id="sCianHost" value="${esc(s.cian.host || "www.cian.ru")}" placeholder="www.cian.ru"></div>
            <div class="url-parse-row"><input type="text" id="sCianUrlIn" placeholder="Вставьте ссылку поиска ЦИАН для авторазбора"><button type="button" class="btn-sec sm" data-parse-url="cian">Разобрать</button></div>
          </div>
          <div>
            <small>Авито: URL выдачи</small>
            <div class="url-parse-row"><input type="text" id="sAvitoUrl" value="${esc(s.avito.search_url || "")}" placeholder="https://www.avito.ru/..."><label style="display:flex;align-items:center;gap:4px;font-size:11px;white-space:nowrap"><input type="checkbox" id="sAvitoStrict" ${s.avito.strict_prefix !== false ? "checked" : ""}>строгий город</label><button type="button" class="btn-sec sm" data-parse-url="avito">Разобрать</button></div>
          </div>
          <div>
            <small>Яндекс: region_path / city_rgid</small>
            <div class="url-parse-row"><input type="text" id="sYandexPath" value="${esc(s.yandex.region_path || "")}" placeholder="yalta"><input type="text" id="sYandexRgid" value="${esc(s.yandex.city_rgid || "")}" placeholder="rgid (необязат.)"></div>
            <div class="url-parse-row"><input type="text" id="sYandexUrlIn" placeholder="Вставьте ссылку поиска Яндекс Недвижимости"><button type="button" class="btn-sec sm" data-parse-url="yandex">Разобрать</button></div>
          </div>
        </div>
      </details>
    </div>
    <div class="s-card s-db" id="dbCard"><h3>База данных</h3><p class="hint">Объявления, фото, избранное, история цен и настройки поиска — в папке database. Перенос на другое устройство: «Экспорт» здесь → «Импорт» там.</p>
      <div class="db-stats" id="dbStats"></div>
      <div class="db-path" id="dbPath" title="Папка базы — её можно копировать целиком"></div>
      <div class="db-actions"><div class="btn-row">
        <button class="btn-sec" id="btnExport" title="Сохранить текущую сессию (базу объявлений, фото, избранное, историю, границы и фильтры сессии) в один .zip">${ICON.down}Экспорт…</button>
        <button class="btn-sec" id="btnImport" title="Открыть архив .zip с предпросмотром и выбрать: создать новую сессию, объединить с текущей или заменить текущую (с резервной копией)">${ICON.up}Импорт…</button>
      </div>
      <div class="btn-row" style="margin-top:8px">
        <button class="btn-sec" id="btnImages" title="Скачать фото, которые не загрузились (повторяется и само — после сбора и при запуске)">${ICON.img}Догрузить фото</button>
        <button class="btn-sec" id="btnRecheck" title="Открыть на сайтах все объявления, помеченные снятыми, и вернуть те, что на самом деле активны. Авито проверяется через браузер — это дольше">${ICON.ok}Перепроверить снятые</button>
        ${desktop() ? `<button class="btn-sec" id="btnFolder" title="Открыть папку database в Проводнике">${ICON.folder}Открыть папку</button>` : ""}
      </div>
      <div class="btn-row" style="margin-top:8px">
        <button class="btn-sec" id="btnShareLiked" title="Сохранить избранное одной веб-страницей: плитки и таблица со своими фильтрами и сортировками, фотографии внутри файла. Открывается без интернета и без программы — такой файл можно просто отправить">${ICON.share}Экспорт избранного…</button>
        <button class="btn-sec" id="btnUnmergeAll" disabled title="Нет карточек, объединённых вручную">${ICON.unmerge}Разделить объединенные</button>
      </div></div>
    </div>
    <div class="s-card s-purge"><h3>Очистка данных</h3><p class="hint">Если сбор прошёл неудачно — сайт отдал не ту выдачу или парсер ошибся, — данные можно убрать из статистики: весь период целиком или только отдельные прогоны.</p>
      ${field("Период", `<span class="pair dates"><input type="date" id="pFrom" title="С какого дня (включительно). Пусто — с самого начала"><i>—</i><input type="date" id="pTo" title="По какой день (включительно). Пусто — по сегодня"></span>`,
        "Обе даты включительно. Пустое «с» — с самого начала, пустое «по» — по сегодняшний день.")}
      <div class="purge-presets"><span>Быстро:</span>${[["today", "сегодня"], ["yesterday", "вчера"], ["3", "3 дня"], ["7", "неделя"], ["from-start", "всё до вчера"]]
        .map(([v, l]) => `<button class="chip" data-pp="${v}">${l}</button>`).join("")}</div>
      <div class="purge-prev" id="purgePrev" title="Удаляются: проверки рынка (точки графиков), изменения, прогоны и записи цен за период; объявления, которые видели только в эти дни, — целиком. Снятые в эти дни возвращаются в продажу и проверятся заново при следующем сборе">Выберите период — здесь появится, что будет удалено.</div>
      <div class="btn-row"><button class="btn-sec danger" id="btnPickRuns" title="Список сборов за выбранный период: что собрал каждый сайт и чем закончил. Галочками отмечают неудачные — удалятся только они">${ICON.list}Удалить выбранные прогоны…</button>
        <button class="btn-sec danger" id="btnPurge" disabled title="Удалить данные выбранного периода целиком (с резервной копией)">${ICON.trash}Удалить всё за период…</button></div>
      <div class="purge-backups" id="purgeBackups"></div>
      <div class="purge-all"><span>Полностью: все объявления, история, изменения, избранное и фото. Настройки поиска и круг останутся.</span>
        <button class="btn-sec danger" id="btnClearAll" title="Очистить всю базу (с резервной копией в database\\backups)">${ICON.trash}Очистить всю базу…</button></div>
    </div>
    <div class="s-card s-ui"><h3>Интерфейс</h3><p class="hint">Поведение окна программы. Применяется сразу — отдельно сохранять не нужно.</p>
      ${field("Сворачивать в трей по закрытию", sw("sTray", (SETTINGS.ui || {}).tray_on_close !== false),
        "<b>Включено</b>: кнопка «Закрыть» убирает окно в трей — программа остаётся в области уведомлений, сбор и автообновление продолжаются (уведомление об этом приходит один раз при первом сворачивании). Чтобы выйти — «Выход» в меню значка в трее. <b>Выключено</b>: значка в трее нет вовсе, «Закрыть» закрывает программу, и уведомления Windows о рынке и о капче не приходят — показывает их именно значок. Кнопка «Свернуть» в обоих случаях сворачивает окно в панель задач.")}
    </div>
    <div class="s-card s-lan"><h3>Обмен и локальная сеть (LAN)</h3><p class="hint">Прямой обмен выбранными карточками, Избранным и полной базой между вашими компьютерами в одной локальной сети (без облаков и повторного сбора сайтов).</p>
      <div class="btn-row"><button type="button" class="btn-sec" id="btnOpenLan">${ICON.share}Локальная сеть и устройства…</button><span class="meta" id="sLanHint">${LAN_SUM.enabled ? (LAN_SUM.online_peers ? `Онлайн устройств: ${LAN_SUM.online_peers}` : "LAN включена, ожидание устройств") : "Доступ по сети выключен"}</span></div>
    </div>
    <div class="s-card s-update" id="updateCard"><h3>Обновление программы</h3><p class="hint">Проверка релизов на GitHub и аккуратное обновление с очисткой устаревших файлов. Ваша база, личные заметки, объединённые карточки, ♥ избранное и 👎 скрытые сохраняются полностью.</p>
      ${field("Автоматически проверять обновления", sw("sUpdAuto", (SETTINGS.updates || {}).auto_check !== false),
        "В фоновом режиме проверяет выход нового релиза на GitHub, заранее скачивает проверенный архив и предлагает кнопку «Обновить и перезапустить».")}
      ${field("Периодичность проверки", `<select id="sUpdInt">
        ${[["day", "раз в день"], ["week", "раз в неделю"], ["month", "раз в месяц"]]
          .map(([v, t]) => `<option value="${v}" ${((SETTINGS.updates || {}).interval || "week") === v ? "selected" : ""}>${t}</option>`).join("")}</select>`,
        "Как часто автоматически обращаться к GitHub за новой версией.")}
      <div class="upd-status" id="updStatusBox"><span class="meta">Загрузка сведений о версии…</span></div>
      <div class="btn-row" style="margin-top:10px">
        <button type="button" class="btn-sec" id="btnCheckUpdate" title="Проверить выход новой версии на GitHub прямо сейчас">${ICON.refresh}Проверить обновление</button>
      </div>
    </div>
    <div class="s-actions"><button class="btn-primary" id="btnSave" title="Сохранить настройки и сразу пересчитать зоны, отсев и объединение дублей">Сохранить и пересчитать</button><span class="meta">Зоны, отсев и объединение пересчитаются сразу, параметры поиска — при следующем сборе.</span></div>
  </div>`;
  $("#btnSave").onclick = saveSettings;
  if ($("#btnOpenSessionMgr")) $("#btnOpenSessionMgr").onclick = () => openSessionZonesModal();
  if ($("#btnPickCity")) $("#btnPickCity").onclick = () => openCityPickerModal(async () => { await loadSettings(); recenterMaps(SETTINGS); await loadData(); renderSettings(); });
  if ($("#btnEditZonesMap")) $("#btnEditZonesMap").onclick = () => {
    setView("map");
    setTimeout(() => { if (!MAIN) renderMap(OBJS); if (MAIN) toggleZoneEdit(MAIN, "A"); }, 120);
  };
  $$("#view-settings [data-parse-url]").forEach(btn => btn.onclick = async () => {
    const site = btn.dataset.parseUrl;
    const rawUrl = site === "cian" ? $("#sCianUrlIn").value : site === "avito" ? $("#sAvitoUrl").value : $("#sYandexUrlIn").value;
    try {
      const r = await post("/api/regions/parse-url", { site, url: rawUrl });
      if (site === "cian") { $("#sCianReg").value = r.region; $("#sCianHost").value = r.host; }
      if (site === "avito") { $("#sAvitoUrl").value = r.search_url; $("#sAvitoStrict").checked = !!r.strict_prefix; }
      if (site === "yandex") { $("#sYandexPath").value = r.region_path; if (r.city_rgid) $("#sYandexRgid").value = r.city_rgid; }
      toast("ok", "Ссылка разобрана", "Нажмите «Сохранить и пересчитать», чтобы применить");
    } catch (e) { toast("warn", "Не удалось разобрать ссылку", e.message); }
  });
  $("#btnExport").onclick = doExport;
  $("#btnImport").onclick = doImport;
  $("#btnImages").onclick = async () => { await post("/api/images/repair"); toast("ok", "Догружаю фото", "Прогресс — в журнале"); };
  $("#btnRecheck").onclick = async () => {
    try { await post("/api/recheck_removed"); toast("ok", "Перепроверяю снятые", "Итог — в журнале; ошибочно снятые вернутся в подборку"); }
    catch (e) { toast("warn", "Не получилось", e.message); }
  };
  if ($("#btnFolder")) $("#btnFolder").onclick = () => desktop().open_db_folder();
  $("#btnShareLiked").onclick = () => shareLiked($("#btnShareLiked"));
  if ($("#btnOpenLan")) $("#btnOpenLan").onclick = () => openLanModal();
  $("#btnUnmergeAll").onclick = () => {
    const n = +($("#btnUnmergeAll").dataset.count || 0);
    if (!n) return;
    confirmBox("Разделить объединённые карточки?",
      `<p>${n === 1 ? "Будет разъединена <b>1</b> объединённая вручную карточка"
        : `Будут разъединены все <b>${n}</b> ${plural(n, "объединённая вручную карточка", "объединённые вручную карточки", "объединённых вручную карточек")}`} — ` +
      `объявления снова сгруппируются по стандартным правилам программы.</p>` +
      `<p class="meta">Избранное (♥), скрытые (👎) и личные заметки при этом сохранятся. История графиков пересчитается.</p>`,
      "Разделить", async () => {
        const r = await post("/api/db/unmerge");
        MERGE_PICK = null;
        await loadData();
        renderSettings();
        toast("ok", "Карточки разделены", `Сброшено ручных объединений: ${r.unmerged}, объектов в базе: ${r.objects}`);
      });
  };
  $("#sTray").onchange = async () => {
    const on = $("#sTray").checked;
    SETTINGS.ui = Object.assign(SETTINGS.ui || {}, { tray_on_close: on });
    await post("/api/settings", { ui: SETTINGS.ui });
    toast("ok", on ? "Значок в трее включён" : "Значок из трея убран",
      on ? "«Закрыть» убирает окно в трей: сбор и уведомления продолжаются, выход — в меню значка."
         : "«Закрыть» закрывает программу, уведомления Windows о рынке и о капче больше не приходят.");
  };
  const saveUpdCfg = async () => {
    const auto_check = $("#sUpdAuto").checked;
    const interval = $("#sUpdInt").value;
    SETTINGS.updates = { auto_check, interval };
    await post("/api/settings", { updates: SETTINGS.updates });
    const lbl = { day: "раз в день", week: "раз в неделю", month: "раз в месяц" }[interval] || interval;
    toast("ok", auto_check ? "Автопроверка обновлений включена" : "Автопроверка обновлений выключена",
      auto_check ? `Периодичность проверки: ${lbl}` : "Проверить выход новой версии всегда можно вручную кнопкой ниже");
  };
  $("#sUpdAuto").onchange = saveUpdCfg;
  $("#sUpdInt").onchange = saveUpdCfg;
  $("#btnCheckUpdate").onclick = () => checkUpdatesManual($("#btnCheckUpdate"));
  initPurge();
  renderDbInfo();
  loadUpdateStatus();
}

// ---------- очистка данных ----------
function initPurge() {
  const from = $("#pFrom"), to = $("#pTo"), prev = $("#purgePrev"), btn = $("#btnPurge");
  const iso = d => new Date(d.getTime() - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 10);
  const day = n => { const d = new Date(); d.setDate(d.getDate() - n); return iso(d); };
  let seq = 0;
  const refresh = async () => {
    const my = ++seq;
    if (!from.value && !to.value) { prev.textContent = "Выберите период — здесь появится, что будет удалено."; btn.disabled = true; return; }
    try {
      const r = await post("/api/db/purge", { from: from.value, to: to.value, dry_run: true });
      if (my !== seq) return;
      const total = r.runs + r.snapshots + r.events + r.prices + r.listings + r.unremoved;
      prev.innerHTML = total ? `За ${from.value ? dt(from.value) : "всё время"}${to.value ? " — " + dt(to.value) : " — сегодня"} будет удалено:
        <span>прогонов <b>${r.runs}</b></span><span>проверок рынка <b>${r.snapshots}</b></span><span>изменений <b>${r.events}</b></span>
        <span>записей цен <b>${r.prices}</b></span><span>объявлений целиком <b>${r.listings}</b></span>${r.unremoved ? `<span>вернётся в продажу <b>${r.unremoved}</b></span>` : ""}`
        : "За этот период данных нет.";
      btn.disabled = !total;
    } catch (e) { prev.textContent = e.message; btn.disabled = true; }
  };
  from.onchange = to.onchange = refresh;
  $$("#view-settings [data-pp]").forEach(b => b.onclick = () => {
    const v = b.dataset.pp;
    if (v === "today") { from.value = to.value = day(0); }
    else if (v === "yesterday") { from.value = to.value = day(1); }
    else if (v === "from-start") { from.value = ""; to.value = day(1); }
    else { from.value = day(+v - 1); to.value = ""; }
    refresh();
  });
  btn.onclick = () => confirmBox("Удалить данные за период?",
    `${prev.innerHTML}<p class="meta">Графики, изменения и прогоны этих дней исчезнут, история пересчитается. Резервная копия базы сохранится в database\\backups.</p>`,
    "Удалить", async () => {
      const r = await post("/api/db/purge", { from: from.value, to: to.value });
      toast("ok", "Данные за период удалены", `Объявлений: ${r.listings}, проверок рынка: ${r.snapshots}, изменений: ${r.events}. Копия: ${fileName(r.backup)}`);
      await loadData();
      renderSettings();
    });
  // TODO(1.10.x): удалить кнопку совместимости #btnPickRuns из Настроек
  $("#btnPickRuns").onclick = () => {
    RUNS_FILTER = { from: from.value || "", to: to.value || "" };
    RUNS_SELECTED.clear();
    setView("runs");
  };
  $("#btnClearAll").onclick = () => confirmBox("Очистить всю базу?",
    `<p>Будут удалены <b>все</b> объявления, история цен, изменения, проверки рынка, прогоны, избранное и фото. Настройки поиска и круг останутся.</p>
     <p class="meta">Резервная копия базы с фото сохранится в database\\backups.</p>
     <label class="confirm-type">Для подтверждения введите слово <b>ОЧИСТИТЬ</b><input type="text" id="clearWord" autocomplete="off"></label>`,
    "Очистить всё", async () => {
      const r = await post("/api/db/clear", { confirm: "ОЧИСТИТЬ" });
      toast("ok", "База очищена", `Удалено объявлений: ${r.listings}. Копия с фото: ${fileName(r.backup)}`);
      await loadData();
      renderSettings();
    }, () => $("#clearWord").value.trim().toUpperCase() === "ОЧИСТИТЬ", "#clearWord");
  renderBackups();
}

// ---------- выбор отдельных прогонов ----------
// За день бывает несколько сборов, и неудачные портят статистику: их удаляют по одному, не трогая остальные.
async function pickRuns(from, to, keep = []) {
  let groups;
  try { groups = await api(`/api/db/launches?from=${encodeURIComponent(from || "")}&to=${encodeURIComponent(to || "")}`); }
  catch (e) { return toast("warn", "Не получилось", e.message); }
  const period = from || to ? ` за ${from ? dt(from) : "всё время"} — ${to ? dt(to) : "сегодня"}` : "";
  if (!groups.length) return toast("warn", "Прогонов нет", `За выбранный период сборов не было${period ? "" : " — сбор ещё не запускался"}`);
  const num = (label, v, cls = "") => v == null ? "" : `<span class="rp-num">${label} <b${cls ? ` class="${cls}"` : ""}>${fmt(v)}</b></span>`;
  const list = groups.map((g, k) => `<div class="rp-g">
    <label class="rp-gh"><input type="checkbox" class="rp-all" data-k="${k}">
      <span class="rp-when"><b>${dtt(g.started)}</b><i>${g.runs.length} ${plural(g.runs.length, "сайт", "сайта", "сайтов")} · собрано ${fmt(g.collected)}</i></span>
      <span class="st-badge ${g.bad ? "partial" : "done"}">${g.bad ? "неудачный" : "готово"}</span></label>
    ${g.runs.map(r => `<label class="rp-r"><input type="checkbox" class="rp-run" data-k="${k}" value="${r.id}">
      <span class="rp-src"><i class="sdot ${r.source}"></i>${SRC[r.source] || r.source}</span>
      <span class="st-badge ${r.status}" title="${esc(STATE_TIP[r.status] || "")}">${STATE[r.status] || r.status}</span>
      ${num("собрано", r.collected != null ? r.collected : r.found, runLowCoverage(r) ? "bad" : "")}${num("новых", r.new)}${num("изм.", r.changed)}${num("снято", r.removed)}
      <span class="rp-msg" title="${esc(r.message || "")}">${esc(runNote(r))}</span></label>`).join("")}</div>`).join("");
  $("#modalBody").innerHTML = `<div class="runpick"><h3>Прогоны${period}</h3>
    <p class="meta">Сайты одного запуска идут вместе и дают одну точку на графиках. Отметьте неудачные: из статистики уйдут
      только их данные — объявления, которые видели лишь в этом прогоне, его записи цен и изменения, а снятые им вернутся в продажу.
      Остальные сайты запуска и их точка графика останутся.</p>
    <div class="rp-tools"><button class="chip" id="rpBad" title="Отметить все запуски, где хотя бы один сайт закончил не «готово»">Отметить неудачные</button>
      <button class="chip" id="rpNone">Снять все</button><span class="meta" id="rpCount">Ничего не выбрано</span></div>
    <div class="rp-list">${list}</div>
    <div class="confirm-acts"><button class="btn-sec" data-c="no">Отмена</button>
      <button class="btn-pri danger" id="rpGo" disabled>Удалить выбранные</button></div></div>`;
  $("#modal").classList.remove("hidden");
  const go = $("#rpGo"), boxes = () => $$("#modalBody .rp-run");
  const chosen = () => boxes().filter(b => b.checked).map(b => +b.value);
  const upd = () => {
    $$("#modalBody .rp-all").forEach(a => {
      const mine = boxes().filter(b => b.dataset.k === a.dataset.k), on = mine.filter(b => b.checked).length;
      a.checked = on === mine.length;
      a.indeterminate = on > 0 && on < mine.length;
    });
    const n = chosen().length;
    go.disabled = !n;
    $("#rpCount").textContent = n ? `Выбрано ${n} ${plural(n, "прогон", "прогона", "прогонов")}` : "Ничего не выбрано";
  };
  $$("#modalBody .rp-all").forEach(a => a.onchange = () => {
    boxes().filter(b => b.dataset.k === a.dataset.k).forEach(b => b.checked = a.checked);
    upd();
  });
  boxes().forEach(b => { b.onchange = upd; b.checked = keep.includes(+b.value); });
  $("#rpBad").onclick = () => {
    const bad = new Set(groups.filter(g => g.bad).flatMap(g => g.runs.map(r => String(r.id))));
    boxes().forEach(b => { if (bad.has(b.value)) b.checked = true; });
    upd();
  };
  $("#rpNone").onclick = () => { boxes().forEach(b => b.checked = false); upd(); };
  $('#modalBody [data-c="no"]').onclick = closeModal;
  upd();
  go.onclick = async () => {
    const ids = chosen();
    go.disabled = true;
    try {
      const p = await post("/api/db/runs/delete", { ids, dry_run: true });
      confirmBox(`Удалить ${ids.length} ${plural(ids.length, "прогон", "прогона", "прогонов")}?`,
        `<p>Будет удалено: <span>объявлений целиком <b>${p.listings}</b></span><span>изменений <b>${p.events}</b></span>
           <span>записей цен <b>${p.prices}</b></span><span>точек графика <b>${p.snapshots}</b></span>${p.unremoved ? `<span>вернётся в продажу <b>${p.unremoved}</b></span>` : ""}</p>
         <p class="meta">Подробные журналы этих прогонов удалятся вместе с ними. История графиков пересчитается.
           Резервная копия базы сохранится в database\\backups.</p>`,
        "Удалить", async () => {
          const r = await post("/api/db/runs/delete", { ids });
          toast("ok", `Удалено ${r.runs} ${plural(r.runs, "прогон", "прогона", "прогонов")}`,
            `Объявлений: ${r.listings}, изменений: ${r.events}, точек графика: ${r.snapshots}. Копия: ${fileName(r.backup)}`);
          await loadData();
          renderSettings();
        });
      $('#modalBody [data-c="no"]').onclick = () => pickRuns(from, to, ids);  // «Отмена» — назад к списку с галочками
    } catch (e) {
      toast("warn", "Не получилось", e.message);
      go.disabled = false;
    }
  };
}

// ---------- резервные копии ----------
async function renderBackups() {
  const box = $("#purgeBackups");
  if (!box) return;
  let b;
  try { b = await api("/api/db/backups"); }
  catch (e) { box.textContent = e.message; return; }
  const how = "Копии создаются сами перед очисткой, удалением прогонов и импортом — любое удаление можно отменить.";
  box.innerHTML = `<div class="pb-head"><b>Резервные копии</b>${b.count
      ? `<span>${b.count} ${plural(b.count, "копия", "копии", "копий")} · ${mbs(b.mb)}</span>` : "<span>пока нет</span>"}</div>
    <p class="meta">${b.count ? `${how} Последняя — ${dtt(b.items[0].ts)}, «${esc(b.items[0].label)}».` : how}</p>
    <div class="btn-row">
      <button class="btn-sec" id="btnRestore" ${b.count ? "" : "disabled"} title="Вернуть базу к состоянию из копии: объявления, история, избранное и настройки поиска из неё">${ICON.up}Восстановить…</button>
      <button class="btn-sec danger" id="btnDropBackups" ${b.count ? "" : "disabled"} title="${b.trash ? "Удалить все копии в корзину Windows" : "Удалить все копии (корзины на этом диске нет — насовсем)"}">${ICON.trash}Удалить копии…</button>
    </div>`;
  if (!b.count) return;
  $("#btnRestore").onclick = () => confirmBox("Восстановить базу из копии?",
    `<div class="bk-list">${b.items.map((i, n) => `<label class="bk-row"><input type="radio" name="bk" value="${esc(i.name)}" ${i.ok && !n ? "checked" : ""} ${i.ok ? "" : "disabled"}>
      <span><b>${esc(i.label)}</b><i>${dtt(i.ts)} · ${mbs(i.mb)}${i.images ? " · с фотографиями" : ""}${i.ok ? "" : " · файл не читается"}</i></span></label>`).join("")}</div>
     <p class="meta">Выбранная копия заменит нынешнюю базу, избранное и настройки поиска. Нынешнее состояние перед заменой тоже уйдёт в копию, так что вернуться обратно можно.
       Фотографии есть только в копиях «перед полной очисткой» — из остальных они не восстанавливаются, недостающие догрузятся сами.</p>`,
    "Восстановить", async () => {
      const name = $('#modalBody input[name=bk]:checked').value;
      const r = await post("/api/db/backups/restore", { name });
      toast("ok", "База восстановлена", `Из копии «${bkLabel(name)}»: объявлений ${r.added}, фото ${r.images}. Прежнее состояние: ${fileName(r.backup)}`);
      await loadData();
      renderSettings();
    }, () => !!$('#modalBody input[name=bk]:checked'), ".bk-list");
  $("#btnDropBackups").onclick = () => confirmBox("Удалить резервные копии?",
    `<p>Будут удалены все <b>${b.count}</b> ${plural(b.count, "копия", "копии", "копий")} — освободится ${mbs(b.mb)}.</p>
     <p>${b.trash ? "Копии уйдут в <b>корзину</b> Windows — оттуда их можно вернуть." : "Корзины на этом диске нет, поэтому копии будут стёрты <b>насовсем</b>."}</p>
     <p class="meta">Отменить прошлые очистки после этого будет нечем. Новая копия появится сама перед следующей очисткой или импортом.</p>`,
    "Удалить копии", async () => {
      const r = await post("/api/db/backups/delete");
      toast("ok", r.trash ? "Копии в корзине" : "Копии удалены",
        `${r.deleted} ${plural(r.deleted, "копия", "копии", "копий")}, освободилось ${mbs(r.mb)}${r.trash ? " — файлы в корзине Windows" : ""}`);
      renderBackups();
      renderDbInfo();
    });
}

// Окно подтверждения опасного действия; ok — асинхронное действие, ready — можно ли нажать (ввод подтверждения)
function confirmBox(title, html, okLabel, ok, ready, watch) {
  $("#modalBody").innerHTML = `<div class="confirm"><h3>${title}</h3><div class="confirm-text">${html}</div>
    <div class="confirm-acts"><button class="btn-sec" data-c="no">Отмена</button><button class="btn-pri danger" data-c="yes">${okLabel}</button></div></div>`;
  $("#modal").classList.remove("hidden");
  const yes = $('#modalBody [data-c="yes"]');
  const upd = () => { yes.disabled = ready ? !ready() : false; };
  if (watch) $(watch).addEventListener("input", upd);
  upd();
  $('#modalBody [data-c="no"]').onclick = closeModal;
  yes.onclick = async () => {
    yes.disabled = true;
    yes.textContent = "Выполняю…";
    try { await ok(); closeModal(); }
    catch (e) { closeModal(); toast("warn", "Не получилось", e.message); }
  };
}

async function renderDbInfo() {
  const d = await api("/api/db/info");
  if (!$("#dbStats")) return;
  $("#dbStats").innerHTML = `<div title="Уникальных квартир после объединения дублей"><b>${d.objects}</b><span>объектов</span></div>
    <div title="Всего объявлений со всех сайтов, включая снятые и отсеянные"><b>${d.listings}</b><span>объявлений</span></div>
    <div title="Сохранённых в базе главных фото"><b>${d.images}</b><span>фото</span></div>
    <div title="Объявлений, отмеченных сердечком"><b>${d.likes}</b><span>в избранном</span></div>
    <div title="Активных объявлений, подходящих под параметры поиска"><b>${d.passing}</b><span>прошли отсев</span></div>
    <div title="Объём базы с фото"><b>${mbs(d.size_mb)}</b><span>размер</span></div>`;
  $("#dbPath").textContent = d.folder;
  const ub = $("#btnUnmergeAll");
  if (ub) {
    const n = d.manual_merges || 0;
    ub.disabled = !n;
    ub.dataset.count = n;
    const tip = n
      ? `Разделить ${n} ${plural(n, "объединённую вручную карточку", "объединённые вручную карточки", "объединённых вручную карточек")} обратно по правилам программы. Избранное, дизлайки и заметки сохранятся`
      : "Нет карточек, объединённых вручную";
    if (ub.hasAttribute("title")) ub.title = tip; else ub.dataset.tip = tip;
  }
}

async function doExport() {
  const btn = $("#btnExport");
  btn.disabled = true;
  try {
    const r = desktop() ? await desktop().export_db() : await post("/api/db/export");
    if (r && !r.cancelled) toast("ok", "База экспортирована", r.path);
  } catch (e) {
    toast("warn", "Экспорт не удался", e.message || String(e));
  } finally { btn.disabled = false; }
}

// Избранное одной веб-страницей: файл автономный (фото и стили внутри) — его отправляют посмотреть
async function shareLiked(btn) {
  if (btn) btn.disabled = true;
  try {
    const r = desktop() ? await desktop().export_liked() : await post("/api/liked/export");
    if (r && r.error) toast("warn", "Выгружать нечего", r.error);
    else if (r && !r.cancelled) toast("ok", `Избранное выгружено: ${r.objects} ${plural(r.objects, "объект", "объекта", "объектов")}`, r.path);
  } catch (e) {
    toast("warn", "Не удалось выгрузить", e.message || String(e));
  } finally {
    if (btn) btn.disabled = false;
  }
}

// ---------- о программе ----------
async function aboutBox() {
  let d;
  try {
    d = await api("/api/about");
  } catch (e) {
    return toast("warn", "Не удалось открыть", e.message || String(e));
  }
  const row = i => `<tr><td><b>${esc(i.name)}</b>${i.version ? ` <span>${esc(i.version)}</span>` : ""}</td>
    <td>${esc(i.license)}</td><td>${esc(i.what)}</td></tr>`;
  $("#modalBody").innerHTML = `<div class="about-win">
    <header><img src="/static/icon.png" alt=""><div><h3>${esc(d.name)}${d.version ? ` ${esc(d.version)}` : ""}</h3>
      <p>${esc(d.about)}</p></div></header>
    <p class="about-author">Автор — <b>${esc(d.author)}</b></p>
    <h4 class="about-h">Используемые библиотеки и данные</h4>
    ${d.groups.map(g => `<section class="about-grp"><h5>${esc(g.title)}</h5><table>${g.items.map(row).join("")}</table></section>`).join("")}
    <p class="about-note">Каждая библиотека распространяется по своей лицензии: её полный текст идёт в составе пакета
      и опубликован на странице проекта. Карта и границы города — данные OpenStreetMap, © участники OpenStreetMap,
      лицензия ODbL 1.0.</p>
  </div>`;
  $("#modal").classList.remove("hidden");
}

async function doImport() {
  let path;
  if (desktop()) {
    const r = await desktop().pick_import();
    if (!r || r.cancelled) return;
    path = r.path;
  } else {
    path = prompt("Путь к архиву базы (.zip)");
    if (!path) return;
  }
  let info;
  try {
    info = await post("/api/db/import/preview", { path });
  } catch (e) {
    return toast("warn", "Не удалось открыть архив", e.message);
  }
  openDbImportPreviewModal(path, info);
}

function openDbImportPreviewModal(path, info) {
  const s = info.session || {};
  const act = info.active_session || {};
  const rec = info.recommended_mode || "merge";
  const sessLabel = s.name || s.region_summary || "Старый архив без имени сессии";
  const actName = act.name || "текущая сессия";
  const badges = [];
  if (info.matches_active) {
    badges.push(`<span class="db-imp-badge ok">Совпадает с текущей сессией</span>`);
  } else if (s.id || s.name) {
    badges.push(`<span class="db-imp-badge info">Другая сессия</span>`);
  } else {
    badges.push(`<span class="db-imp-badge muted">Старый формат без метаданных сессии</span>`);
  }
  if (!info.matches_active && info.existing_by_id) {
    badges.push(`<span class="db-imp-badge warn">ID уже есть в «${esc(info.existing_by_id.name)}»</span>`);
  } else if (!info.matches_active && info.existing_by_name) {
    badges.push(`<span class="db-imp-badge warn">Имя занято сессией «${esc(info.existing_by_name.name)}»</span>`);
  }
  const metaParts = [
    s.region_summary ? `Регион: <b>${esc(s.region_summary)}</b>` : "",
    info.exported_at ? `Экспорт: ${esc(dtt(info.exported_at))}` : "",
    info.size_mb != null ? `${esc(mbs(info.size_mb))}` : "",
  ].filter(Boolean).join(" · ");

  $("#modalBody").innerHTML = `<div class="db-imp-win" id="dbImpModal">
    <h3>Импорт архива базы (.zip)</h3>
    <div class="db-imp-summary">
      <div class="db-imp-title-row"><b>${esc(sessLabel)}</b>${badges.join("")}</div>
      ${metaParts ? `<div class="meta">${metaParts}</div>` : ""}
      <div class="db-imp-stats">
        <span>объявлений <b>${fmt(info.listings || 0)}</b></span>
        <span>объектов <b>${fmt(info.objects || 0)}</b></span>
        <span>♥ <b>${fmt(info.likes || 0)}</b></span>
        <span>фото <b>${fmt(info.images || 0)}</b></span>
      </div>
      <div class="db-imp-file meta" title="${esc(path)}">${esc(fileName(path))}</div>
    </div>
    <div class="db-imp-opts">
      <label class="db-imp-opt${rec === "new_session" ? " is-selected" : ""}" data-opt="new_session">
        <input type="radio" name="dbImpMode" value="new_session"${rec === "new_session" ? " checked" : ""}>
        <div class="db-imp-opt-body">
          <b>Создать новую сессию</b>
          <p>Создаст новую сессию со всеми границами, фильтрами и настройками из архива; текущая сессия не изменится.</p>
          <div class="db-imp-name-row">
            <span>Название:</span>
            <input type="text" id="dbImpNewName" value="${esc(info.suggested_new_name || "")}" placeholder="Название новой сессии" autocomplete="off">
          </div>
        </div>
      </label>
      <label class="db-imp-opt${rec === "merge" ? " is-selected" : ""}" data-opt="merge">
        <input type="radio" name="dbImpMode" value="merge"${rec === "merge" ? " checked" : ""}>
        <div class="db-imp-opt-body">
          <b>Объединить с текущей сессией («${esc(actName)}»)</b>
          <p>Настройки и границы текущей сессии сохранятся; новые объявления добавятся, дубли и история объединятся, зоны пересчитаются по текущим границам; перед слиянием создастся резервная копия.</p>
        </div>
      </label>
      <label class="db-imp-opt danger${rec === "replace" ? " is-selected" : ""}" data-opt="replace">
        <input type="radio" name="dbImpMode" value="replace"${rec === "replace" ? " checked" : ""}>
        <div class="db-imp-opt-body">
          <b>Заменить текущую сессию целиком</b>
          <p>Полностью заменит базу, фото и параметры поиска текущей сессии содержимым архива. Прежняя база сохранится в database\\backups.</p>
        </div>
      </label>
    </div>
    <div class="confirm-acts">
      <button type="button" class="btn-sec" data-c="cancel">Отмена</button>
      <button type="button" class="btn-pri" id="btnDbImpGo">Импортировать</button>
    </div>
  </div>`;
  $("#modal").classList.remove("hidden");

  const nameInp = $("#dbImpNewName");
  const goBtn = $("#btnDbImpGo");
  const curMode = () => ($('#dbImpModal input[name="dbImpMode"]:checked') || {}).value || rec;
  const syncUi = () => {
    const m = curMode();
    $$("#dbImpModal .db-imp-opt").forEach(el => el.classList.toggle("is-selected", el.dataset.opt === m));
    goBtn.classList.toggle("danger", m === "replace");
    goBtn.disabled = m === "new_session" && !(nameInp.value || "").trim();
  };
  $$('#dbImpModal input[name="dbImpMode"]').forEach(r => { r.onchange = syncUi; });
  nameInp.addEventListener("focus", () => {
    const rad = $('#dbImpModal input[name="dbImpMode"][value="new_session"]');
    if (rad && !rad.checked) { rad.checked = true; syncUi(); }
  });
  nameInp.addEventListener("input", syncUi);
  $('#dbImpModal [data-c="cancel"]').onclick = closeModal;
  syncUi();

  goBtn.onclick = async () => {
    const mode = curMode();
    const newName = (nameInp.value || "").trim();
    if (mode === "new_session" && !newName) {
      nameInp.focus();
      return;
    }
    goBtn.disabled = true;
    goBtn.textContent = "Импортирую…";
    try {
      const payload = { path, mode, switch: true };
      if (mode === "new_session") payload.new_session_name = newName;
      const r = await post("/api/db/import", payload);
      closeModal();
      if (r.mode === "new_session") {
        if (r.sessions) SESSIONS = r.sessions;
        await afterSessionChanged();
        setView("dashboard");
        toast("ok", "Сессия импортирована", `«${r.session?.name || newName}»: объявлений ${fmt(r.added || 0)}, объектов ${fmt(r.objects || 0)}, фото ${fmt(r.images || 0)}`);
      } else {
        await loadSettings();
        await loadSessions();
        recenterMaps(SETTINGS);
        await loadData();
        renderSettings();
        toast("ok", "Импорт завершён", `Добавлено ${r.added}, обновлено ${r.updated}, фото ${r.images}. Копия прежней базы: ${fileName(r.backup)}`);
      }
    } catch (e) {
      toast("warn", "Импорт не удался", e.message);
      goBtn.textContent = "Импортировать";
      syncUi();
    }
  };
}

async function saveSettings() {
  const f = SETTINGS.filters, z = SETTINGS.zone, s = SETTINGS.sites;
  const pts = $$('#sPropTypes input[name="sPropType"]:checked').map(i => i.value);
  f.property_types = pts.length ? pts : ["flat"];
  f.rooms = ($("#sRooms").value || "").split(/[,\s]+/).map(x => parseInt(x, 10)).filter(x => !isNaN(x));
  f.area_min = optNumVal("#sArea"); f.area_max = optNumVal("#sAreaMax");
  f.floor_min = optNumVal("#sFloorMin"); f.floor_max = optNumVal("#sFloorMax");
  f.plot_area_min = optNumVal("#sPlotMin"); f.plot_area_max = optNumVal("#sPlotMax");
  f.price_min = optNumVal("#sPmin"); f.price_max = optNumVal("#sPmax");
  f.exclude_encumbrance = $("#sEnc").checked; f.exclude_share = $("#sShare").checked; f.exclude_auction = $("#sAuc").checked;
  f.exclude_apartments = !!$("#sAparts")?.checked;
  f.renovation = $("#sReno").value;
  z.center = [+$("#zLat").value, +$("#zLon").value]; z.radius_m = +$("#zR").value;
  if (SETTINGS.region) {
    if ($("#sFilterOutC")) SETTINGS.region.filter_outside_c = $("#sFilterOutC").checked;
    if (SETTINGS.region.zone_a) {
      SETTINGS.region.zone_a.center = [...z.center];
      SETTINGS.region.zone_a.radius_m = z.radius_m;
    }
  }
  $$("#view-settings select[data-site]").forEach(el => s[el.dataset.site].mode = el.value);
  if ($("#sCianReg") && $("#sCianReg").value) s.cian.region = parseInt($("#sCianReg").value, 10) || s.cian.region;
  if ($("#sCianHost") && $("#sCianHost").value.trim()) s.cian.host = $("#sCianHost").value.trim();
  if ($("#sAvitoUrl") && $("#sAvitoUrl").value.trim()) s.avito.search_url = $("#sAvitoUrl").value.trim();
  if ($("#sAvitoStrict")) s.avito.strict_prefix = $("#sAvitoStrict").checked;
  if ($("#aAutoPages")) s.avito.auto_max_pages = $("#aAutoPages").checked;
  if ($("#sYandexPath") && $("#sYandexPath").value.trim()) s.yandex.region_path = $("#sYandexPath").value.trim();
  if ($("#sYandexRgid")) s.yandex.city_rgid = $("#sYandexRgid").value.trim();
  s.avito.max_details = +$("#sAvDet").value;
  const d0 = Math.max(1, +$("#sAvD0").value), d1 = Math.max(d0, +$("#sAvD1").value);
  s.avito.delay = [d0, d1];
  s.avito.delay_base = [d0, d1];  // заданная вручную — к ней пауза возвращается после чистых сборов
  s.avito.max_verify = Math.max(0, +$("#sAvVer").value || 0);
  SETTINGS.browser = Object.assign(SETTINGS.browser || {}, { window: $("#sWin").value, auto_captcha: $("#sAutoCap").checked });
  if ($("#sUpdAuto") && $("#sUpdInt")) {
    SETTINGS.updates = { auto_check: $("#sUpdAuto").checked, interval: $("#sUpdInt").value };
  }
  SETTINGS = await post("/api/settings", SETTINGS);
  try { BOUNDARIES = await api("/api/region/boundaries"); } catch {}
  applyRegionLabels(SETTINGS);
  const r = await post("/api/reclassify");
  await loadData();
  renderDbInfo();
  toast("ok", "Настройки сохранены", `Пересчитано объявлений: ${r.updated}, объектов: ${r.objects}`);
}

// ---------- выбор города (пресеты / OSM) ----------
async function openCityPickerModal(onApplied) {
  let presets = [];
  try { presets = (await api("/api/regions/presets")).presets || []; } catch {}
  const curId = (SETTINGS && SETTINGS.region && SETTINGS.region.preset_id) || "";
  $("#modalBody").innerHTML = `<div class="city-picker">
    <h3>Выбор города или территории</h3>
    <p class="meta">Выберите готовый город (границы + адреса сайтов) или найдите любую территорию в OpenStreetMap.</p>
    <div class="city-grid">${presets.map(p => `<button type="button" class="city-chip${p.id === curId ? " on" : ""}" data-preset="${esc(p.id)}">${esc(p.display_name)}</button>`).join("")}</div>
    <div class="osm-search-row">
      <input type="text" id="osmQueryInp" placeholder="Поиск любого города в OpenStreetMap (напр. Казань, Тверь)…">
      <button type="button" class="btn-sec sm" id="btnOsmSearch">Найти</button>
    </div>
    <div class="osm-results" id="osmResults"></div>
    <div class="confirm-acts"><button type="button" class="btn-sec" data-c="close">Закрыть</button></div>
  </div>`;
  $("#modal").classList.remove("hidden");
  $('#modalBody [data-c="close"]').onclick = closeModal;
  $$("#modalBody [data-preset]").forEach(b => b.onclick = async () => {
    b.disabled = true;
    try {
      const r = await post("/api/regions/osm/apply", { preset_id: b.dataset.preset });
      BOUNDARIES = r.boundaries;
      closeModal();
      toast("ok", `Выбран регион: ${r.region.display_name}`, `Пересчитано объявлений: ${r.updated}`);
      if (typeof onApplied === "function") await onApplied(r);
    } catch (e) { toast("warn", "Не удалось сменить регион", e.message); b.disabled = false; }
  });
  const doSearch = async () => {
    const q = ($("#osmQueryInp").value || "").trim();
    const box = $("#osmResults");
    if (!q) return;
    box.innerHTML = `<div class="meta">Ищу в OpenStreetMap…</div>`;
    try {
      const res = (await api(`/api/regions/osm/search?q=${encodeURIComponent(q)}&limit=6`)).results || [];
      if (!res.length) { box.innerHTML = `<div class="meta">Ничего не найдено</div>`; return; }
      box.innerHTML = res.map(it => `<div class="osm-row">
        <div class="osm-row-txt"><b>${esc(it.short_name)}</b><small>${esc(it.display_name)}</small></div>
        <button type="button" class="btn-pri sm" data-osm-id="${it.osm_id}" data-osm-type="${esc(it.osm_type)}">Выбрать</button>
      </div>`).join("");
      box.querySelectorAll("[data-osm-id]").forEach(btn => btn.onclick = async () => {
        btn.disabled = true; btn.textContent = "Загружаю…";
        try {
          const r = await post("/api/regions/osm/apply", { osm_id: btn.dataset.osmId, osm_type: btn.dataset.osmType });
          BOUNDARIES = r.boundaries;
          closeModal();
          toast("ok", `Загружен контур OSM: ${r.region.display_name}`, "Границы A/B/C можно подправить вручную на карте");
          if (typeof onApplied === "function") await onApplied(r);
        } catch (e) { toast("warn", "Не удалось применить контур OSM", e.message); btn.disabled = false; btn.textContent = "Выбрать"; }
      });
    } catch (e) { box.innerHTML = `<div class="meta">Ошибка OSM: ${esc(e.message)}</div>`; }
  };
  $("#btnOsmSearch").onclick = doSearch;
  $("#osmQueryInp").onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); doSearch(); } };
}

// ---------- мультисессии ----------
async function loadSessions() {
  try {
    SESSIONS = await api("/api/sessions");
    renderSessionSwitcher();
  } catch {}
}

function renderSessionSwitcher() {
  const menu = $("#sessionMenu");
  const cur = (SESSIONS.sessions || []).find(s => s.active) || (SESSIONS.sessions || [])[0];
  if (cur) {
    if ($("#sessionName")) $("#sessionName").textContent = cur.name;
    if ($("#sessionReg")) $("#sessionReg").textContent = `${cur.region_name || cur.region_summary || ""} · ${fmt(cur.listings || 0)} объявл.`;
    if ($("#brandSub")) $("#brandSub").textContent = cur.name;
  }
  if (!menu) return;
  const list = SESSIONS.sessions || [];
  menu.innerHTML = list.map(s => `
    <div class="session-item${s.active ? " active" : ""}" data-sid="${esc(s.id)}">
      <div class="session-item-main">
        <b>${esc(s.name)}</b>
        <small>${esc(s.region_name || s.region_summary || "")} · ${fmt(s.listings || 0)} объявл. · ♥ ${fmt(s.likes || 0)}</small>
      </div>
      <div class="session-item-acts">
        ${s.active ? `<button type="button" data-scfg="${esc(s.id)}" title="Управление сессией и зонами">⚙</button>` : ""}
        <button type="button" data-sren="${esc(s.id)}" data-sname="${esc(s.name)}" title="Переименовать">✎</button>
        ${list.length > 1 ? `<button type="button" data-sdel="${esc(s.id)}" data-sname="${esc(s.name)}" title="Удалить сессию">🗑</button>` : ""}
      </div>
    </div>`).join("") + `<div class="session-menu-sep"></div><button type="button" class="session-add-btn" id="btnSessMgrMenu">⚙ Настроить сессию и зоны…</button><button type="button" class="session-add-btn" id="btnNewSession">+ Новая сессия…</button>`;

  menu.querySelectorAll(".session-item").forEach(el => {
    el.onclick = async ev => {
      if (ev.target.closest(".session-item-acts")) return;
      menu.classList.add("hidden");
      const sid = el.dataset.sid;
      if (sid && sid !== SESSIONS.active_id) await switchSessionUI(sid);
    };
  });
  menu.querySelectorAll("[data-scfg]").forEach(b => b.onclick = ev => {
    ev.stopPropagation();
    menu.classList.add("hidden");
    openSessionZonesModal();
  });
  const mgrMenuBtn = $("#btnSessMgrMenu");
  if (mgrMenuBtn) mgrMenuBtn.onclick = () => { menu.classList.add("hidden"); openSessionZonesModal(); };
  menu.querySelectorAll("[data-sren]").forEach(b => b.onclick = async ev => {
    ev.stopPropagation();
    const nm = prompt("Новое название сессии:", b.dataset.sname || "");
    if (!nm || !nm.trim()) return;
    try {
      SESSIONS = await post(`/api/sessions/${encodeURIComponent(b.dataset.sren)}/rename`, { name: nm.trim() });
      await loadSettings();
      renderSessionSwitcher();
      toast("ok", "Сессия переименована", nm.trim());
    } catch (e) { toast("warn", "Не удалось переименовать", e.message); }
  });
  menu.querySelectorAll("[data-sdel]").forEach(b => b.onclick = async ev => {
    ev.stopPropagation();
    if (!confirm(`Удалить сессию «${b.dataset.sname}» вместе с её базой и фото?`)) return;
    try {
      const r = await post(`/api/sessions/${encodeURIComponent(b.dataset.sdel)}/delete`, { delete_files: true });
      SESSIONS = r;
      menu.classList.add("hidden");
      await afterSessionChanged();
      toast("ok", "Сессия удалена", b.dataset.sname);
    } catch (e) { toast("warn", "Не удалось удалить сессию", e.message); }
  });
  const addBtn = $("#btnNewSession");
  if (addBtn) addBtn.onclick = () => { menu.classList.add("hidden"); openNewSessionModal(); };
}

async function afterSessionChanged() {
  if (ZE) endZoneEdit();
  MERGE_PICK = null; PICK = null; EXPORT_PICK.clear(); IMP_BATCH_ID = null;
  SERVER_SEARCH_Q = ""; SERVER_SEARCH_KEYS = null;
  if (typeof FULL_DESC_CACHE !== "undefined") FULL_DESC_CACHE.clear();
  await loadSettings();
  await loadSessions();
  recenterMaps(SETTINGS);
  try { initAuto(); } catch {}
  await loadData();
  if (view === "settings") renderSettings();
  try { const st = await api("/api/lan/status"); syncLanIndicators(st); } catch {}
}

async function switchSessionUI(sid) {
  try {
    SESSIONS = await post(`/api/sessions/${encodeURIComponent(sid)}/switch`, {});
    await afterSessionChanged();
    const cur = (SESSIONS.sessions || []).find(s => s.id === sid);
    toast("ok", "Сессия переключена", cur ? cur.name : sid);
  } catch (e) {
    toast("warn", "Не удалось переключить сессию", e.message);
  }
}

// ---------- универсальный поиск по каталогу / OSM ----------
function _bindCatalogSearch(inputEl, dropEl, onPick, onMapFallback) {
  let timer = null, seq = 0;
  const close = () => { dropEl.classList.add("hidden"); };
  const renderList = (q, rows) => {
    const items = (rows || []).map((it, idx) => `<button type="button" class="cat-opt" data-idx="${idx}">
      <span class="cat-opt-main"><b>${esc(it.short_name || it.display_name)}</b>${it.subject ? `<small>${esc(it.subject)}</small>` : ""}</span>
      <span class="cat-opt-src ${it.source === "osm" ? "osm" : "cat"}">${it.source === "osm" ? "OSM" : "каталог"}</span>
    </button>`).join("");
    const emptyMsg = !rows?.length
      ? `<div class="cat-empty">По запросу «${esc(q)}» ничего не нашлось.</div>` : "";
    dropEl.innerHTML = `${items}${emptyMsg}<button type="button" class="cat-opt cat-map-fb" data-map-fb="1">🗺 Выбрать зону на карте</button>`;
    dropEl.classList.remove("hidden");
    dropEl.querySelectorAll("[data-idx]").forEach(btn => btn.onclick = () => {
      close();
      onPick(rows[+btn.dataset.idx]);
    });
    const fb = dropEl.querySelector("[data-map-fb]");
    if (fb) fb.onclick = () => { close(); if (onMapFallback) onMapFallback(); };
  };
  const run = async () => {
    const q = (inputEl.value || "").trim();
    const my = ++seq;
    if (q.length < 1) {
      try {
        const res = (await api("/api/regions/catalog/search?q=&osm=0&limit=10")).results || [];
        if (my === seq) renderList("", res);
      } catch { close(); }
      return;
    }
    try {
      const osm = q.length >= 2 ? 1 : 0;
      const res = (await api(`/api/regions/catalog/search?q=${encodeURIComponent(q)}&osm=${osm}&limit=12`)).results || [];
      if (my === seq) renderList(q, res);
    } catch {
      if (my === seq) renderList(q, []);
    }
  };
  inputEl.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(run, 200); });
  inputEl.addEventListener("focus", () => { run(); });
  inputEl.addEventListener("keydown", e => {
    if (e.key === "Escape") close();
    if (e.key === "Enter") { e.preventDefault(); clearTimeout(timer); run(); }
  });
  return { close, searchNow: run };
}

// ---------- изолированный редактор зон A/B/C внутри модального окна ----------
function createModalZoneEditor(containerEl, initialRegion, onChange, initialActiveZone = "A", initialTouched = null) {
  const cloneZ = (b, defR, defC) => ({
    label: b?.label || "",
    short_label: b?.short_label || "",
    mode: b?.mode === "polygon" ? "polygon" : "circle",
    source: b?.source || "manual",
    center: Array.isArray(b?.center) && b.center.length === 2 ? [+b.center[0], +b.center[1]] : [...defC],
    radius_m: Number(b?.radius_m) || defR,
    polygon: Array.isArray(b?.polygon) ? _clonePoly(b.polygon) : null,
    osm_polygon: Array.isArray(b?.osm_polygon) && b.osm_polygon.length >= 3 ? _clonePoly(b.osm_polygon) : null,
  });
  const baseC = Array.isArray(initialRegion?.center) ? [+initialRegion.center[0], +initialRegion.center[1]] : [44.9521, 34.1024];
  const state = {
    A: cloneZ(initialRegion?.zone_a, 1500, baseC),
    B: cloneZ(initialRegion?.zone_b, 6000, baseC),
    C: cloneZ(initialRegion?.zone_c, 22000, baseC),
  };
  const touched = { A: false, B: false, C: false };
  if (Array.isArray(initialTouched)) {
    for (const k of initialTouched) if (k in touched) touched[k] = true;
  }
  const markTouched = (k = active) => { if (k in touched) touched[k] = true; };
  let active = ["A", "B", "C"].includes(initialActiveZone) ? initialActiveZone : "A";
  let history = [], resizing = false, suppressUntil = 0, downPt = null, downTs = 0, lastAddedKey = "", lastAddTs = 0;

  containerEl.innerHTML = `<div class="wiz-map-shell">
    <div class="wiz-map-bar">
      <div class="zone-tabs" data-mze-tabs>
        <button type="button" data-zt="A" class="on">Зона A</button>
        <button type="button" data-zt="B">Город B</button>
        <button type="button" data-zt="C">Приг. C</button>
      </div>
      <div class="zone-mode-seg" data-mze-modes>
        <button type="button" data-zm="circle">○ Круг</button>
        <button type="button" data-zm="polygon">⬠ Полигон</button>
      </div>
      <div class="zone-poly-tools" data-mze-tools></div>
    </div>
    <div class="wiz-map-canvas" data-mze-map></div>
    <div class="wiz-map-foot" data-mze-hint></div>
  </div>`;

  const mapEl = containerEl.querySelector("[data-mze-map]");
  const toolsEl = containerEl.querySelector("[data-mze-tools]");
  const hintEl = containerEl.querySelector("[data-mze-hint]");
  const map = L.map(mapEl, { zoomControl: true, attributionControl: false, doubleClickZoom: false }).setView(baseC, Number(initialRegion?.zoom) || 11);
  L.tileLayer("/tiles/{z}/{x}/{y}.png", { maxZoom: 19 }).addTo(map);
  const bgGroup = L.layerGroup().addTo(map);
  const fgGroup = L.layerGroup().addTo(map);
  let livePoly = null, activeCircle = null, activeDot = null, activeHandle = null;

  const emit = () => { if (typeof onChange === "function") onChange(getRegionZones()); };
  const colorOf = k => _zeColor(k);
  const maxROf = k => _zeMaxR(k);
  const pushUndo = () => {
    const z = state[active];
    history.push(_clonePoly(z.polygon || []));
    if (history.length > 25) history.shift();
  };
  const edgeDistPx = (pt, z) => {
    const c = L.latLng(z.center);
    const cp = map.latLngToContainerPoint(c);
    const ep = map.latLngToContainerPoint(eastOf(c, z.radius_m));
    return Math.abs(pt.distanceTo(cp) - cp.distanceTo(ep));
  };
  const redrawLivePoly = (z, col) => {
    if (livePoly) { fgGroup.removeLayer(livePoly); livePoly = null; }
    const poly = z.polygon || [];
    if (poly.length >= 3) {
      livePoly = L.polygon(poly, { interactive: false, color: col, weight: 2.6, fillColor: col, fillOpacity: .14 }).addTo(fgGroup);
    } else if (poly.length >= 2) {
      livePoly = L.polyline(poly, { interactive: false, color: col, weight: 2.4, dashArray: "5 5" }).addTo(fgGroup);
    }
    if (livePoly) livePoly.bringToBack();
  };
  const addPolyPoint = latlng => {
    const z = state[active];
    if (z.mode !== "polygon" || (z.polygon && z.polygon.length >= 3)) return;
    const plat = +latlng.lat.toFixed(6), plng = +latlng.lng.toFixed(6);
    const pkey = `${plat},${plng}`;
    const now = Date.now();
    // Подавляем только дубль от пары mouseup+click на одном и том же клике, а не быстрые клики в разные точки
    if (pkey === lastAddedKey && now - lastAddTs < 150) return;
    const prev = (z.polygon || []).at(-1);
    if (prev && now - lastAddTs < 150 && Math.abs(prev[0] - plat) < 1e-4 && Math.abs(prev[1] - plng) < 1e-4) return;
    lastAddedKey = pkey;
    lastAddTs = now;
    pushUndo();
    markTouched();
    z.polygon = z.polygon || [];
    z.polygon.push([plat, plng]);
    renderLayers();
    renderTools();
    emit();
  };

  function renderTools() {
    const z = state[active];
    mapEl.classList.toggle("zone-editing", z.mode === "polygon" && (z.polygon || []).length < 3);
    containerEl.querySelectorAll("[data-zt]").forEach(b => b.classList.toggle("on", b.dataset.zt === active));
    containerEl.querySelectorAll("[data-zm]").forEach(b => b.classList.toggle("on", b.dataset.zm === z.mode));
    if (z.mode === "circle") {
      toolsEl.innerHTML = `<span class="meta">R: <b>${fmt(Math.round(z.radius_m))} м</b></span>
        <button type="button" data-zp="c2p">Круг → Полигон</button>`;
      hintEl.textContent = "Клик по карте — перенести центр. Тяните край круга или белую ручку — изменить радиус.";
    } else {
      const len = (z.polygon || []).length;
      toolsEl.innerHTML = `<span class="meta">Вершин: <b>${len}</b></span>
        ${len < 3 ? `<button type="button" data-zp="fromCircle">Из круга</button>` : ""}
        <button type="button" data-zp="undo" ${history.length ? "" : "disabled"}>Назад</button>
        <button type="button" data-zp="simp" ${len > 6 ? "" : "disabled"}>Упростить</button>
        <button type="button" data-zp="clear">Очистить</button>
        ${z.osm_polygon ? `<button type="button" data-zp="osm">Сброс OSM</button>` : ""}`;
      hintEl.textContent = len < 3
        ? "Кликните по карте минимум 3 раза, чтобы построить полигон (или нажмите «Из круга»)."
        : "Тяните вершины; потяните или кликните точку на ребре — добавить; ПКМ или Shift+клик — удалить (мин. 3).";
    }
    toolsEl.querySelectorAll("[data-zp]").forEach(b => b.onclick = () => {
      const act = b.dataset.zp;
      suppressUntil = 0;
      markTouched();
      if (act === "c2p" || act === "fromCircle") {
        pushUndo();
        z.polygon = _circleToPolyJs(z.center, z.radius_m, 16);
        z.mode = "polygon";
      } else if (act === "undo" && history.length) {
        const prev = history.pop();
        z.polygon = prev.length ? prev : [];
      } else if (act === "simp" && z.polygon && z.polygon.length > 3) {
        pushUndo();
        z.polygon = _simplifyPolyJs(z.polygon);
      } else if (act === "clear") {
        pushUndo();
        z.polygon = [];
      } else if (act === "osm" && z.osm_polygon) {
        pushUndo();
        z.polygon = _clonePoly(z.osm_polygon);
        z.mode = "polygon";
      }
      renderLayers();
      renderTools();
      emit();
    });
  }

  function renderLayers() {
    bgGroup.clearLayers();
    fgGroup.clearLayers();
    livePoly = null; activeCircle = null; activeDot = null; activeHandle = null;
    for (const k of ["C", "B", "A"]) {
      if (k === active) continue;
      const z = state[k], col = colorOf(k);
      if (z.mode === "polygon" && z.polygon && z.polygon.length >= 3) {
        L.polygon(z.polygon, { interactive: false, color: col, weight: 1.8, dashArray: "5 5", fillColor: col, fillOpacity: .06 }).addTo(bgGroup);
      } else {
        L.circle(z.center, { radius: z.radius_m, interactive: false, color: col, weight: 1.8, dashArray: "5 5", fillColor: col, fillOpacity: .06 }).addTo(bgGroup);
      }
    }
    const z = state[active], col = colorOf(active);
    if (z.mode === "circle") {
      const c = L.latLng(z.center);
      activeCircle = L.circle(c, { radius: z.radius_m, interactive: false, color: col, weight: 2.8, fillColor: col, fillOpacity: .16 }).addTo(fgGroup);
      activeDot = L.circleMarker(c, { radius: 5, interactive: false, color: "#fff", weight: 2, fillColor: col, fillOpacity: 1 }).addTo(fgGroup);
      activeHandle = L.marker(eastOf(c, z.radius_m), {
        draggable: true, keyboard: false, title: "Тяните для изменения радиуса",
        icon: L.divIcon({ className: "zone-handle", iconSize: [18, 18], iconAnchor: [9, 9] }),
      }).addTo(fgGroup);
      activeHandle.on("drag", () => {
        markTouched();
        z.radius_m = Math.round(Math.max(50, Math.min(maxROf(active), L.latLng(z.center).distanceTo(activeHandle.getLatLng()))));
        activeCircle.setRadius(z.radius_m);
        renderTools();
        emit();
      });
      activeHandle.on("dragend", () => {
        suppressUntil = Date.now() + 180;
        activeHandle.setLatLng(eastOf(L.latLng(z.center), z.radius_m));
        emit();
      });
    } else {
      const poly = z.polygon || [];
      redrawLivePoly(z, col);
      const vCls = active === "B" ? "poly-vtx zB" : active === "C" ? "poly-vtx zC" : "poly-vtx";
      poly.forEach((pt, idx) => {
        const mk = L.marker(pt, {
          draggable: true, keyboard: false, title: "Тяните вершину; ПКМ / Shift+клик — удалить",
          icon: L.divIcon({ className: vCls, iconSize: [14, 14], iconAnchor: [7, 7] }),
        }).addTo(fgGroup);
        mk.on("dragstart", () => { pushUndo(); markTouched(); });
        mk.on("drag", () => {
          const ll = mk.getLatLng();
          z.polygon[idx] = [+ll.lat.toFixed(6), +ll.lng.toFixed(6)];
          redrawLivePoly(z, col);
          emit();
        });
        mk.on("dragend", () => { suppressUntil = Date.now() + 180; renderLayers(); renderTools(); emit(); });
        const delVtx = ev => {
          L.DomEvent.stop(ev);
          if (z.polygon.length <= 3) return toast("warn", "Минимум 3 точки", "Полигон должен иметь хотя бы 3 угла");
          pushUndo();
          markTouched();
          z.polygon.splice(idx, 1);
          renderLayers(); renderTools(); emit();
        };
        mk.on("contextmenu", delVtx);
        mk.on("click", ev => { if (ev.originalEvent && ev.originalEvent.shiftKey) delVtx(ev); });
      });
      if (poly.length >= 2) {
        const n = poly.length >= 3 ? poly.length : poly.length - 1;
        for (let i = 0; i < n; i++) {
          const a = poly[i], b = poly[(i + 1) % poly.length];
          const mid = [+(0.5 * (a[0] + b[0])).toFixed(6), +(0.5 * (a[1] + b[1])).toFixed(6)];
          const mm = L.marker(mid, {
            draggable: true, keyboard: false, title: "Потяните или кликните — добавить и сдвинуть вершину",
            icon: L.divIcon({ className: "poly-mid", iconSize: [14, 14], iconAnchor: [7, 7] }),
          }).addTo(fgGroup);
          let insIdx = -1;
          mm.on("dragstart", () => {
            pushUndo();
            markTouched();
            insIdx = i + 1;
            z.polygon.splice(insIdx, 0, [...mid]);
            suppressUntil = Date.now() + 200;
            mm.getElement()?.classList.add("dragging-vtx");
            redrawLivePoly(z, col);
          });
          mm.on("drag", () => {
            if (insIdx < 0) return;
            const ll = mm.getLatLng();
            z.polygon[insIdx] = [+ll.lat.toFixed(6), +ll.lng.toFixed(6)];
            redrawLivePoly(z, col);
            emit();
          });
          mm.on("dragend", () => {
            if (insIdx >= 0) {
              const ll = mm.getLatLng();
              z.polygon[insIdx] = [+ll.lat.toFixed(6), +ll.lng.toFixed(6)];
              insIdx = -1;
            }
            suppressUntil = Date.now() + 200;
            renderLayers(); renderTools(); emit();
          });
          mm.on("click", ev => {
            L.DomEvent.stop(ev);
            if (insIdx >= 0 || Date.now() < suppressUntil) return;
            suppressUntil = Date.now() + 150;
            pushUndo();
            markTouched();
            z.polygon.splice(i + 1, 0, mid);
            renderLayers(); renderTools(); emit();
          });
        }
      }
    }
  }

  containerEl.querySelectorAll("[data-zt]").forEach(b => b.onclick = () => {
    active = b.dataset.zt;
    history = [];
    suppressUntil = 0;
    renderLayers();
    renderTools();
    emit();
  });
  containerEl.querySelectorAll("[data-zm]").forEach(b => b.onclick = () => {
    const z = state[active], next = b.dataset.zm;
    if (z.mode === next) return;
    z.mode = next;
    markTouched();
    suppressUntil = 0;
    if (next === "polygon") {
      if (Array.isArray(z.polygon) && z.polygon.length >= 3) {
        // сохраняем существующий полигон
      } else if (Array.isArray(z.osm_polygon) && z.osm_polygon.length >= 3) {
        z.polygon = _clonePoly(z.osm_polygon);
      } else {
        z.polygon = [];
      }
    }
    renderLayers();
    renderTools();
    emit();
  });

  map.on("mousemove", e => {
    const z = state[active];
    if (z.mode !== "circle") return;
    if (resizing) {
      markTouched();
      z.radius_m = Math.round(Math.max(50, Math.min(maxROf(active), L.latLng(z.center).distanceTo(e.latlng))));
      if (activeCircle) activeCircle.setRadius(z.radius_m);
      if (activeHandle) activeHandle.setLatLng(eastOf(L.latLng(z.center), z.radius_m));
      renderTools();
      emit();
    }
    mapEl.classList.toggle("zone-near-edge", edgeDistPx(e.containerPoint, z) < 9 || resizing);
  });
  map.on("mousedown", e => {
    const z = state[active];
    if (z.mode !== "circle" || edgeDistPx(e.containerPoint, z) >= 9) return;
    resizing = true;
    map.dragging.disable();
  });
  const onMapElDown = ev => {
    if (ev.button !== 0 || ev.target.closest(".leaflet-marker-icon, .leaflet-control")) { downPt = null; return; }
    downPt = { x: ev.clientX, y: ev.clientY };
    downTs = Date.now();
  };
  const onMapElUp = ev => {
    if (!downPt) return;
    const dist = Math.hypot(ev.clientX - downPt.x, ev.clientY - downPt.y);
    const dt = Date.now() - downTs;
    downPt = null;
    if (dist > 6 || dt > 450 || Date.now() < suppressUntil) return;
    if (ev.target.closest(".leaflet-marker-icon, .leaflet-control")) return;
    const z = state[active];
    if (z.mode === "polygon" && (!z.polygon || z.polygon.length < 3)) {
      addPolyPoint(map.mouseEventToLatLng(ev));
    }
  };
  mapEl.addEventListener("mousedown", onMapElDown);
  mapEl.addEventListener("mouseup", onMapElUp);
  const onUp = () => {
    if (!resizing) return;
    resizing = false;
    suppressUntil = Date.now() + 180;
    map.dragging.enable();
  };
  document.addEventListener("mouseup", onUp);
  map.on("click", e => {
    if (Date.now() < suppressUntil) return;
    const z = state[active];
    if (z.mode === "circle") {
      markTouched();
      z.center = [+e.latlng.lat.toFixed(6), +e.latlng.lng.toFixed(6)];
      renderLayers(); renderTools(); emit();
    } else if (!z.polygon || z.polygon.length < 3) {
      addPolyPoint(e.latlng);
    }
  });

  function packZone(k, keepPartial = false) {
    const z = state[k];
    const hasPoly = Array.isArray(z.polygon) && (keepPartial ? z.polygon.length > 0 : z.polygon.length >= 3);
    const out = {
      label: z.label, short_label: z.short_label, mode: z.mode, source: z.source || "manual",
      center: [+z.center[0].toFixed(6), +z.center[1].toFixed(6)],
      radius_m: Math.round(z.radius_m),
      polygon: hasPoly ? _clonePoly(z.polygon) : null,
    };
    if (z.osm_polygon) out.osm_polygon = _clonePoly(z.osm_polygon);
    if (z.mode === "polygon" && Array.isArray(out.polygon) && out.polygon.length >= 3) {
      out.center = [
        +(out.polygon.reduce((s, p) => s + p[0], 0) / out.polygon.length).toFixed(6),
        +(out.polygon.reduce((s, p) => s + p[1], 0) / out.polygon.length).toFixed(6),
      ];
    }
    return out;
  }
  function getRegionZones() {
    return { zone_a: packZone("A", false), zone_b: packZone("B", false), zone_c: packZone("C", false) };
  }
  function getRawZones() {
    return { zone_a: packZone("A", true), zone_b: packZone("B", true), zone_c: packZone("C", true), activeZone: active };
  }

  function setRegion(reg, fit = true, keepTouched = false) {
    if (!reg) return;
    const c = Array.isArray(reg.center) ? [+reg.center[0], +reg.center[1]] : state.A.center;
    state.A = cloneZ(reg.zone_a, 1500, c);
    state.B = cloneZ(reg.zone_b, 6000, c);
    state.C = cloneZ(reg.zone_c, 22000, c);
    if (!keepTouched) { touched.A = false; touched.B = false; touched.C = false; }
    history = [];
    suppressUntil = 0;
    renderLayers();
    renderTools();
    if (fit) fitZoneC();
    emit();
  }

  function fitZoneC() {
    const zc = state.C;
    try {
      if (zc.mode === "polygon" && zc.polygon && zc.polygon.length >= 3) {
        map.fitBounds(L.polygon(zc.polygon).getBounds(), { padding: [18, 18] });
      } else {
        map.fitBounds(L.circle(zc.center, { radius: zc.radius_m }).getBounds(), { padding: [18, 18] });
      }
    } catch {
      map.setView(zc.center, 11);
    }
  }

  function invalidate() {
    setTimeout(() => { try { map.invalidateSize(); } catch {} }, 60);
  }

  function destroy() {
    document.removeEventListener("mouseup", onUp);
    mapEl.removeEventListener("mousedown", onMapElDown);
    mapEl.removeEventListener("mouseup", onMapElUp);
    try { map.remove(); } catch {}
  }

  renderLayers();
  renderTools();
  setTimeout(() => { try { map.invalidateSize(); fitZoneC(); } catch {} }, 90);
  return {
    getBoundaries: getRegionZones,
    getRawZones,
    getActiveZone: () => active,
    getTouchedZones: () => ["A", "B", "C"].filter(k => touched[k]),
    resetTouched: () => { touched.A = false; touched.B = false; touched.C = false; },
    setBoundaries: setRegion,
    setState: (reg, nextActive = active, fit = true, keepTouched = false) => {
      if (["A", "B", "C"].includes(nextActive)) active = nextActive;
      setRegion(reg, fit, keepTouched);
    },
    invalidate,
    destroy,
    setActiveZone: k => { if (["A", "B", "C"].includes(k)) active = k; suppressUntil = 0; renderLayers(); renderTools(); emit(); },
  };
}

function _computeZoneCounts(zones, objs) {
  const inB = (o, z) => z.mode === "polygon" && z.polygon && z.polygon.length >= 3
    ? _ptInPoly(o.lat, o.lon, z.polygon)
    : L.latLng(o.lat, o.lon).distanceTo(L.latLng(z.center)) <= z.radius_m;
  const c = { A: 0, B: 0, C: 0, out: 0 };
  for (const o of objs || []) {
    if (o.lat == null || o.lon == null) continue;
    if (inB(o, zones.zone_a)) c.A++;
    else if (inB(o, zones.zone_b)) c.B++;
    else if (inB(o, zones.zone_c)) c.C++;
    else c.out++;
  }
  return c;
}

function _wizFiltersHtml(prefix, f) {
  const pts = Array.isArray(f?.property_types) && f.property_types.length ? f.property_types : ["flat"];
  const rooms = Array.isArray(f?.rooms) ? f.rooms.join(", ") : "";
  return `<div class="wiz-sec"><h4>Типы недвижимости</h4>
      <div class="prop-checks" id="${prefix}PropTypes">${PROP_ORDER.map(k => `<label class="prop-pill"><input type="checkbox" name="${prefix}PT" value="${k}" ${pts.includes(k) ? "checked" : ""}><span>${PROP_TYPES[k].label}</span></label>`).join("")}</div>
    </div>
    <div class="wiz-sec"><h4>Параметры и границы <span class="meta">(пустое поле — без ограничений)</span></h4>
      <div class="wiz-grid-2">
        <label><span>Цена от, ₽</span><input type="number" id="${prefix}Pmin" value="${f?.price_min ?? ""}" placeholder="без ограничений"></label>
        <label><span>Цена до, ₽</span><input type="number" id="${prefix}Pmax" value="${f?.price_max ?? ""}" placeholder="без ограничений"></label>
        <label><span>Площадь от, м²</span><input type="number" id="${prefix}Amin" value="${f?.area_min ?? ""}" placeholder="без ограничений"></label>
        <label><span>Площадь до, м²</span><input type="number" id="${prefix}Amax" value="${f?.area_max ?? ""}" placeholder="без ограничений"></label>
        <label><span>Этаж от (для квартир)</span><input type="number" min="1" id="${prefix}FloorMin" value="${f?.floor_min ?? ""}" placeholder="любой"></label>
        <label><span>Этаж до (для квартир)</span><input type="number" min="1" id="${prefix}FloorMax" value="${f?.floor_max ?? ""}" placeholder="любой"></label>
        <label><span>Участок от, соток</span><input type="number" step="0.5" id="${prefix}PlotMin" value="${f?.plot_area_min ?? ""}" placeholder="без ограничений"></label>
        <label><span>Участок до, соток</span><input type="number" step="0.5" id="${prefix}PlotMax" value="${f?.plot_area_max ?? ""}" placeholder="без ограничений"></label>
        <label><span>Комнаты (для квартир)</span><input type="text" id="${prefix}Rooms" value="${esc(rooms)}" placeholder="без ограничений"></label>
        <label><span>Ремонт</span><select id="${prefix}Reno">
          <option value="exclude_none" ${(f?.renovation || "exclude_none") === "exclude_none" ? "selected" : ""}>без ремонта — отсеять</option>
          <option value="strict" ${f?.renovation === "strict" ? "selected" : ""}>только указанный ремонт</option>
          <option value="off" ${f?.renovation === "off" ? "selected" : ""}>не учитывать</option>
        </select></label>
      </div>
      <div class="prop-checks" style="margin-top:8px">
        <label class="prop-pill"><input type="checkbox" id="${prefix}Enc" ${f?.exclude_encumbrance !== false ? "checked" : ""}><span>Исключать обременение</span></label>
        <label class="prop-pill"><input type="checkbox" id="${prefix}Share" ${f?.exclude_share !== false ? "checked" : ""}><span>Исключать доли</span></label>
        <label class="prop-pill"><input type="checkbox" id="${prefix}Auc" ${f?.exclude_auction !== false ? "checked" : ""}><span>Исключать торги</span></label>
        <label class="prop-pill"><input type="checkbox" id="${prefix}Aparts" ${f?.exclude_apartments ? "checked" : ""}><span>Исключать апартаменты</span></label>
      </div>
    </div>`;
}

function _readWizFilters(prefix) {
  const pts = $$(`#${prefix}PropTypes input[name="${prefix}PT"]:checked`).map(i => i.value);
  return {
    property_types: pts.length ? pts : ["flat"],
    rooms: ($(`#${prefix}Rooms`)?.value || "").split(/[,\s]+/).map(x => parseInt(x, 10)).filter(x => !isNaN(x)),
    area_min: optNumVal(`#${prefix}Amin`),
    area_max: optNumVal(`#${prefix}Amax`),
    floor_min: optNumVal(`#${prefix}FloorMin`),
    floor_max: optNumVal(`#${prefix}FloorMax`),
    plot_area_min: optNumVal(`#${prefix}PlotMin`),
    plot_area_max: optNumVal(`#${prefix}PlotMax`),
    price_min: optNumVal(`#${prefix}Pmin`),
    price_max: optNumVal(`#${prefix}Pmax`),
    renovation: $(`#${prefix}Reno`)?.value || "exclude_none",
    exclude_encumbrance: !!$(`#${prefix}Enc`)?.checked,
    exclude_share: !!$(`#${prefix}Share`)?.checked,
    exclude_auction: !!$(`#${prefix}Auc`)?.checked,
    exclude_apartments: !!$(`#${prefix}Aparts`)?.checked,
  };
}

function _renderSitesSummary(prefix, text, kind = "") {
  const el = $(`#${prefix}SitesAutoStatus`);
  if (!el) return;
  el.textContent = text || "";
  el.className = `sites-auto-status${kind ? ` ${kind}` : ""}`;
}

function _renderSitesWarnings(prefix, warnings) {
  const el = $(`#${prefix}SitesAutoWarnings`);
  if (!el) return;
  const list = Array.isArray(warnings) ? warnings.map(w => String(w || "").trim()).filter(Boolean) : [];
  if (!list.length) {
    el.innerHTML = "";
    el.classList.add("hidden");
    return;
  }
  el.innerHTML = list.map(w => `<div>• ${esc(w)}</div>`).join("");
  el.classList.remove("hidden");
}

function _parseBboxDataset(el) {
  try {
    const raw = JSON.parse(el?.dataset?.bbox || "null");
    if (Array.isArray(raw) && raw.length === 4 && raw.every(n => Number.isFinite(Number(n)))) {
      return raw.map(Number);
    }
  } catch {}
  return null;
}

function _formatSitesSummaryFromRes(res) {
  if (res?.resolution?.summary) return res.resolution.summary;
  const reg = res?.region || {};
  const s = res?.sites || {};
  const c = s.cian || {};
  const cReg = Array.isArray(c.regions) && c.regions.length ? `[${c.regions.join(", ")}]` : (c.region ?? "");
  const cBox = Array.isArray(c.bbox) && c.bbox.length === 4 ? ", bbox" : "";
  const aUrl = String((s.avito || {}).search_url || "");
  const aSlug = aUrl.includes("avito.ru/") ? aUrl.split("avito.ru/")[1].split("/")[0] : aUrl;
  const aMode = s.avito?.strict_prefix !== false ? "строго город" : "регион, фильтр по C";
  const y = s.yandex || {};
  const yPath = String(y.region_path || "");
  const yBox = Array.isArray(y.bbox) && y.bbox.length === 4 ? " (bbox)" : "";
  const subj = res?.resolution?.subject || res?.subject || "";
  const dn = reg.display_name || "Выбранная зона";
  const loc = subj && !dn.toLowerCase().includes(subj.toLowerCase()) ? `${dn} (${subj})` : dn;
  const mpVals = [c.max_pages, a.max_pages, y.max_pages];
  const mpSfx = mpVals.some(Boolean) ? ` · лимит стр. ${mpVals.map(v => v || "—").join("/")}` : "";
  return `✓ ${loc} · ЦИАН ${c.host || "www.cian.ru"} (${cReg}${cBox}) · Авито ${aSlug} (${aMode}) · Яндекс ${yPath}${yBox}${mpSfx}`;
}

function _wizSitesHtml(prefix, s) {
  const cBox = Array.isArray(s?.cian?.bbox) && s.cian.bbox.length === 4 ? s.cian.bbox : null;
  const yBox = Array.isArray(s?.yandex?.bbox) && s.yandex.bbox.length === 4 ? s.yandex.bbox : null;
  return `<div class="wiz-sec"><h4>Источники объявлений (ЦИАН, Авито, Яндекс)</h4>
    <p class="meta" style="margin-bottom:8px">Адреса ЦИАН, Авито и Яндекс Недвижимости подбираются автоматически по кругам и полигонам с шага 1. Настраивать вручную ничего не требуется — но при желании можно скорректировать значения или вставить ссылку поиска с сайта.</p>
    <div class="wiz-auto-bar">
      <button type="button" class="btn-pri sm" id="${prefix}AutoDetectSitesBtn">🔍 Автоопределить по зонам</button>
      <span class="sites-auto-status" id="${prefix}SitesAutoStatus">При переходе сюда источники определяются автоматически по зонам шага 1.</span>
    </div>
    <div class="sites-auto-warnings hidden" id="${prefix}SitesAutoWarnings"></div>
    <div class="wiz-col" style="gap:8px">
      <label><span>ЦИАН (region / host)</span>
        <div class="url-parse-row"><input type="number" id="${prefix}CianReg" value="${s?.cian?.region ?? ""}" data-regions="${esc(JSON.stringify(Array.isArray(s?.cian?.regions) ? s.cian.regions : []))}" data-bbox="${esc(JSON.stringify(cBox))}" data-max-pages="${esc(s?.cian?.max_pages || "")}"><input type="text" id="${prefix}CianHost" value="${esc(s?.cian?.host || "www.cian.ru")}"></div>
        <div class="url-parse-row"><input type="text" id="${prefix}CianUrlIn" data-url-helper="1" placeholder="Вставьте ссылку поиска ЦИАН для авторазбора"><button type="button" class="btn-sec sm" data-wparse="cian">Разобрать</button></div>
      </label>
      <label><span>Авито (URL поиска)</span>
        <div class="url-parse-row"><input type="text" id="${prefix}AvitoUrl" value="${esc(s?.avito?.search_url || "")}" data-max-pages="${esc(s?.avito?.max_pages || "")}"><label style="display:flex;align-items:center;gap:4px;font-size:11px;white-space:nowrap"><input type="checkbox" id="${prefix}AvitoStrict" ${s?.avito?.strict_prefix !== false ? "checked" : ""}>строгий город</label><button type="button" class="btn-sec sm" data-wparse="avito">Разобрать</button></div>
      </label>
      <label><span>Яндекс (region_path / city_rgid)</span>
        <div class="url-parse-row"><input type="text" id="${prefix}YandexPath" value="${esc(s?.yandex?.region_path || "")}" data-bbox="${esc(JSON.stringify(yBox))}" data-max-pages="${esc(s?.yandex?.max_pages || "")}"><input type="text" id="${prefix}YandexRgid" value="${esc(s?.yandex?.city_rgid || "")}" placeholder="rgid (необязат.)"></div>
        <div class="url-parse-row"><input type="text" id="${prefix}YandexUrlIn" data-url-helper="1" placeholder="Вставьте ссылку поиска Яндекс Недвижимости"><button type="button" class="btn-sec sm" data-wparse="yandex">Разобрать</button></div>
      </label>
    </div>
  </div>`;
}

function _bindWizSiteParse(root, prefix, onManual) {
  root.querySelectorAll("[data-wparse]").forEach(btn => btn.onclick = async () => {
    const site = btn.dataset.wparse;
    const rawUrl = site === "cian" ? $(`#${prefix}CianUrlIn`)?.value : site === "avito" ? $(`#${prefix}AvitoUrl`)?.value : $(`#${prefix}YandexUrlIn`)?.value;
    try {
      const r = await post("/api/regions/parse-url", { site, url: rawUrl });
      if (site === "cian") { $(`#${prefix}CianReg`).value = r.region; $(`#${prefix}CianReg`).dataset.regions = "[]"; $(`#${prefix}CianReg`).dataset.bbox = "null"; $(`#${prefix}CianHost`).value = r.host; }
      if (site === "avito") { $(`#${prefix}AvitoUrl`).value = r.search_url; $(`#${prefix}AvitoStrict`).checked = !!r.strict_prefix; }
      if (site === "yandex") { $(`#${prefix}YandexPath`).value = r.region_path; $(`#${prefix}YandexPath`).dataset.bbox = "null"; if (r.city_rgid) $(`#${prefix}YandexRgid`).value = r.city_rgid; }
      if (typeof onManual === "function") onManual();
      toast("ok", "Ссылка разобрана", "Параметры источника подставлены");
    } catch (e) { toast("warn", "Не удалось разобрать ссылку", e.message); }
  });
}

function _parseMaxPagesDataset(el) {
  const n = parseInt(el?.dataset?.maxPages || "", 10);
  return Number.isFinite(n) && n > 0 ? n : null;
}

function _readWizSites(prefix) {
  let regions = [];
  try {
    const raw = JSON.parse($(`#${prefix}CianReg`)?.dataset?.regions || "[]");
    if (Array.isArray(raw)) regions = raw.map(Number).filter(n => Number.isFinite(n) && n > 0);
  } catch {}
  const cianBbox = _parseBboxDataset($(`#${prefix}CianReg`));
  const yandexBbox = _parseBboxDataset($(`#${prefix}YandexPath`));
  const cianMp = _parseMaxPagesDataset($(`#${prefix}CianReg`));
  const avitoMp = _parseMaxPagesDataset($(`#${prefix}AvitoUrl`));
  const yandexMp = _parseMaxPagesDataset($(`#${prefix}YandexPath`));
  const cian = {
    region: parseInt($(`#${prefix}CianReg`)?.value, 10) || undefined,
    regions: regions.length ? regions : null,
    bbox: cianBbox,
    host: ($(`#${prefix}CianHost`)?.value || "").trim() || "www.cian.ru",
  };
  if (cianMp) cian.max_pages = cianMp;
  const avito = { search_url: ($(`#${prefix}AvitoUrl`)?.value || "").trim(), strict_prefix: !!$(`#${prefix}AvitoStrict`)?.checked };
  if (avitoMp) avito.max_pages = avitoMp;
  const yandex = { region_path: ($(`#${prefix}YandexPath`)?.value || "").trim(), city_rgid: ($(`#${prefix}YandexRgid`)?.value || "").trim(), bbox: yandexBbox };
  if (yandexMp) yandex.max_pages = yandexMp;
  return { cian, avito, yandex };
}

function _applyResolvedToWiz(prefix, resolved) {
  if (!resolved) return;
  const s = resolved.sites || {};
  const setMp = (el, val) => {
    if (!el) return;
    const n = parseInt(val, 10);
    el.dataset.maxPages = Number.isFinite(n) && n > 0 ? String(n) : "";
  };
  if (s.cian) {
    const el = $(`#${prefix}CianReg`);
    if (el) {
      el.value = s.cian.region ?? "";
      el.dataset.regions = JSON.stringify(Array.isArray(s.cian.regions) ? s.cian.regions : []);
      el.dataset.bbox = JSON.stringify(Array.isArray(s.cian.bbox) && s.cian.bbox.length === 4 ? s.cian.bbox : null);
      if ("max_pages" in s.cian) setMp(el, s.cian.max_pages);
    }
    if ($(`#${prefix}CianHost`)) $(`#${prefix}CianHost`).value = s.cian.host || "www.cian.ru";
  }
  if (s.avito) {
    const el = $(`#${prefix}AvitoUrl`);
    if (el) {
      el.value = s.avito.search_url || "";
      if ("max_pages" in s.avito) setMp(el, s.avito.max_pages);
    }
    if ($(`#${prefix}AvitoStrict`)) $(`#${prefix}AvitoStrict`).checked = s.avito.strict_prefix !== false;
  }
  if (s.yandex) {
    const el = $(`#${prefix}YandexPath`);
    if (el) {
      el.value = s.yandex.region_path || "";
      el.dataset.bbox = JSON.stringify(Array.isArray(s.yandex.bbox) && s.yandex.bbox.length === 4 ? s.yandex.bbox : null);
      if ("max_pages" in s.yandex) setMp(el, s.yandex.max_pages);
    }
    if ($(`#${prefix}YandexRgid`)) $(`#${prefix}YandexRgid`).value = s.yandex.city_rgid || "";
  }
  _renderSitesWarnings(prefix, resolved.resolution?.warnings || []);
}

let _ACTIVE_MZE = null;
let _ACTIVE_MODAL_BEFORE_CLOSE = null;
const NS_DRAFT_KEY = "rw.newSessionDraft.v1";

function _cleanupMze() {
  if (_ACTIVE_MZE) { _ACTIVE_MZE.destroy(); _ACTIVE_MZE = null; }
}
function _loadNewSessDraft() {
  try {
    const raw = store.get(NS_DRAFT_KEY, "");
    if (!raw) return null;
    const d = JSON.parse(raw);
    return (d && typeof d === "object" && d.region) ? d : null;
  } catch { return null; }
}
function _saveNewSessDraft(d) {
  try { store.set(NS_DRAFT_KEY, JSON.stringify(d)); } catch {}
}
function _clearNewSessDraft() {
  try { localStorage.removeItem(NS_DRAFT_KEY); } catch { store.set(NS_DRAFT_KEY, ""); }
}

async function openNewSessionModal() {
  _cleanupMze();
  _ACTIVE_MODAL_BEFORE_CLOSE = null;
  let curRegion = {
    preset_id: "simferopol", display_name: "Симферополь", short_name: "Симферополь", center: [44.9521, 34.1024], zoom: 12,
    filter_outside_c: true,
    zone_a: { label: "Центр", short_label: "Зона A", mode: "circle", center: [44.9521, 34.1024], radius_m: 1500, polygon: null },
    zone_b: { label: "Симферополь", short_label: "Симферополь", mode: "circle", source: "fallback", center: [44.9521, 34.1024], radius_m: 6000, polygon: null },
    zone_c: { label: "Пригороды", short_label: "Пригород", mode: "circle", source: "fallback", center: [44.9521, 34.1024], radius_m: 22000, polygon: null },
  };
  let curSites = {
    cian: { region: 184734, host: "krym.cian.ru" },
    avito: { search_url: "https://www.avito.ru/simferopol/kvartiry/prodam", strict_prefix: true },
    yandex: { region_path: "simferopol", city_rgid: "" },
  };
  let defFilters = { property_types: ["flat"], rooms: [1, 2, 3], area_min: 40, area_max: null, floor_min: null, floor_max: null, plot_area_min: null, plot_area_max: null, price_min: null, price_max: null, renovation: "exclude_none", exclude_encumbrance: true, exclude_share: true, exclude_auction: true, exclude_apartments: false };
  let activeTab = "geo", activeZone = "A", initName = "", initCat = "";
  let initTouched = [];
  let sitesSyncedSig = "", sitesManuallyEdited = false, sitesVisitedOnce = false, sitesAutoBusy = false, sitesSummaryTxt = "", sitesWarnings = [];
  const draft = _loadNewSessDraft();
  if (draft) {
    curRegion = draft.region;
    if (draft.sites) curSites = draft.sites;
    if (draft.filters) defFilters = { ...defFilters, ...draft.filters };
    activeTab = ["geo", "filters", "sites"].includes(draft.activeTab) ? draft.activeTab : "geo";
    activeZone = ["A", "B", "C"].includes(draft.activeZone) ? draft.activeZone : "A";
    initTouched = Array.isArray(draft.touchedZones) ? draft.touchedZones : [];
    sitesSyncedSig = String(draft.sitesSyncedSig || "");
    sitesManuallyEdited = !!draft.sitesManuallyEdited;
    sitesVisitedOnce = !!draft.sitesVisitedOnce;
    sitesSummaryTxt = String(draft.sitesSummaryTxt || "");
    sitesWarnings = Array.isArray(draft.sitesWarnings) ? draft.sitesWarnings : [];
    initName = draft.name ?? (curRegion.display_name || "Симферополь");
    initCat = draft.catQuery ?? "";
  } else {
    try {
      const res = await post("/api/regions/resolve", { catalog_id: "simferopol", fetch_osm: false });
      if (res?.region) curRegion = res.region;
      if (res?.sites) curSites = res.sites;
    } catch {}
    initName = curRegion.display_name || "Симферополь";
  }

  $("#modalBody").innerHTML = `<div class="wide-win" id="nsWiz">
    <h3>Новая сессия</h3>
    <div class="wiz-tabs">
      <button type="button" class="wiz-tab ${activeTab === "geo" ? "on" : ""}" data-wtab="geo">1. Территория и зоны</button>
      <button type="button" class="wiz-tab ${activeTab === "filters" ? "on" : ""}" data-wtab="filters">2. Типы и фильтры</button>
      <button type="button" class="wiz-tab ${activeTab === "sites" ? "on" : ""}" data-wtab="sites">3. Источники</button>
    </div>
    <div class="wiz-pane ${activeTab === "geo" ? "" : "hidden"}" data-wpane="geo">
      <div class="wiz-grid-2" style="margin-bottom:8px">
        <label><span>Название сессии</span><input type="text" id="nsName" value="${esc(initName)}"></label>
        <label><span>Поиск города / территории</span>
          <div class="cat-search-wrap">
            <input type="text" id="nsCatInput" value="${esc(initCat)}" placeholder="Начните вводить любой город (Воронеж, Анадырь, Саки…)" autocomplete="off">
            <div class="cat-dropdown hidden" id="nsCatDrop"></div>
          </div>
        </label>
      </div>
      <div class="btn-row" style="margin-bottom:8px;justify-content:space-between;flex-wrap:wrap;gap:6px">
        <div class="btn-row" style="gap:6px">
          <button type="button" class="btn-sec sm" id="nsMapPickBtn">🗺 Выбрать зону на карте</button>
          <button type="button" class="btn-pri sm" id="nsResolveZoneBtn">Подобрать источники под эту зону</button>
        </div>
        <label class="prop-pill"><input type="checkbox" id="nsFilterOutC" ${curRegion.filter_outside_c !== false ? "checked" : ""}><span>Отсеивать вне внешнего контура C</span></label>
      </div>
      <div id="nsStatus" class="meta" style="margin-bottom:6px">${draft
        ? `Восстановлен незавершённый черновик (<b>${esc(curRegion.display_name || "")}</b>) — можно продолжить или нажать «Сбросить».`
        : `Текущая территория: <b>${esc(curRegion.display_name || "")}</b>`}</div>
      <div id="nsMapHost"></div>
    </div>
    <div class="wiz-pane ${activeTab === "filters" ? "" : "hidden"}" data-wpane="filters">${_wizFiltersHtml("ns", defFilters)}</div>
    <div class="wiz-pane ${activeTab === "sites" ? "" : "hidden"}" data-wpane="sites">${_wizSitesHtml("ns", curSites)}</div>
    <div class="confirm-acts">
      <button type="button" class="btn-sec" id="btnResetSessDraft" title="Очистить черновик, полигоны и вернуть значения по умолчанию">Сбросить</button>
      <button type="button" class="btn-sec" data-c="cancel">Отмена</button>
      <button type="button" class="btn-pri" id="btnCreateSessGo">Создать и переключиться</button>
    </div>
  </div>`;
  $("#modal").classList.remove("hidden");
  const wiz = $("#nsWiz");
  let draftReady = false, applyingSites = false;
  const zonesSig = () => JSON.stringify(mze.getRawZones());
  const saveDraft = () => {
    if (!draftReady || !$("#nsWiz")) return;
    const raw = mze.getRawZones();
    _saveNewSessDraft({
      name: $("#nsName")?.value ?? "",
      catQuery: $("#nsCatInput")?.value ?? "",
      activeTab,
      activeZone: raw.activeZone,
      touchedZones: mze.getTouchedZones(),
      sitesSyncedSig,
      sitesManuallyEdited,
      sitesVisitedOnce,
      sitesSummaryTxt,
      sitesWarnings,
      region: {
        ...curRegion,
        filter_outside_c: !!$("#nsFilterOutC")?.checked,
        zone_a: raw.zone_a,
        zone_b: raw.zone_b,
        zone_c: raw.zone_c,
      },
      filters: _readWizFilters("ns"),
      sites: _readWizSites("ns"),
    });
  };
  const mze = createModalZoneEditor($("#nsMapHost"), curRegion, () => saveDraft(), activeZone, initTouched);
  _ACTIVE_MZE = mze;
  _ACTIVE_MODAL_BEFORE_CLOSE = saveDraft;
  draftReady = true;
  if (sitesSummaryTxt) _renderSitesSummary("ns", sitesSummaryTxt, sitesManuallyEdited ? "manual" : "ok");
  if (sitesWarnings.length) _renderSitesWarnings("ns", sitesWarnings);

  const markSitesManual = () => {
    if (applyingSites) return;
    sitesManuallyEdited = true;
    sitesSummaryTxt = "Изменено вручную — нажмите «Автоопределить по зонам», чтобы подобрать заново.";
    _renderSitesSummary("ns", sitesSummaryTxt, "manual");
    saveDraft();
  };
  _bindWizSiteParse(wiz, "ns", markSitesManual);
  const sitesPane = wiz.querySelector('[data-wpane="sites"]');
  if (sitesPane) {
    sitesPane.addEventListener("input", e => {
      if (e.target.closest("#nsAutoDetectSitesBtn") || e.target.dataset.urlHelper) return;
      if (e.target.matches("input, select")) markSitesManual();
    });
    sitesPane.addEventListener("change", e => {
      if (e.target.closest("#nsAutoDetectSitesBtn") || e.target.dataset.urlHelper) return;
      if (e.target.matches("input, select")) markSitesManual();
    });
  }
  wiz.addEventListener("input", e => { if (!e.target.closest('[data-wpane="sites"]')) saveDraft(); });
  wiz.addEventListener("change", e => { if (!e.target.closest('[data-wpane="sites"]')) saveDraft(); });

  async function autoDetectSites({ force = false, silent = false } = {}) {
    if (sitesAutoBusy || !$("#nsWiz")) return;
    if (!force && sitesManuallyEdited) return;
    sitesAutoBusy = true;
    const btn1 = $("#nsResolveZoneBtn"), btn3 = $("#nsAutoDetectSitesBtn");
    if (btn1) { btn1.disabled = true; btn1.textContent = "Определяю…"; }
    if (btn3) { btn3.disabled = true; btn3.textContent = "Определяю…"; }
    _renderSitesSummary("ns", "Определяю источники по кругам и полигонам с шага 1…", "busy");
    try {
      const z = mze.getBoundaries();
      const touchedZones = mze.getTouchedZones();
      const res = await post("/api/regions/resolve-from-map", {
        ...z,
        center: z.zone_a.center,
        touched_zones: touchedZones,
        active_zone: mze.getActiveZone(),
      });
      applyingSites = true;
      try { _applyResolvedToWiz("ns", res); } finally { applyingSites = false; }
      const mergedReg = {
        ...curRegion,
        ...res.region,
        zone_a: z.zone_a,
        zone_b: z.zone_b,
        zone_c: z.zone_c,
      };
      if (Array.isArray(res.adjusted_zones) && res.adjusted_zones.length) {
        if (res.adjusted_zones.includes("B")) mergedReg.zone_b = res.region.zone_b;
        if (res.adjusted_zones.includes("C")) mergedReg.zone_c = res.region.zone_c;
        curRegion = mergedReg;
        mze.setBoundaries(mergedReg, false, true);
      } else {
        curRegion = mergedReg;
      }
      if (!$("#nsName").value.trim() || $("#nsName").value === "Симферополь") {
        $("#nsName").value = res.region.display_name;
      }
      sitesSyncedSig = zonesSig();
      sitesManuallyEdited = false;
      sitesVisitedOnce = true;
      sitesSummaryTxt = _formatSitesSummaryFromRes(res);
      sitesWarnings = Array.isArray(res.resolution?.warnings) ? res.resolution.warnings : [];
      _renderSitesSummary("ns", sitesSummaryTxt, "ok");
      _renderSitesWarnings("ns", sitesWarnings);
      $("#nsStatus").innerHTML = `Подобрано по карте: <b>${esc(res.region.display_name)}</b>${res.resolution?.subject ? ` (${esc(res.resolution.subject)})` : ""}`;
      saveDraft();
      if (!silent) toast("ok", "Источники подобраны", res.region.display_name);
    } catch (e) {
      _renderSitesSummary("ns", `Не удалось автоопределить: ${e.message}`, "warn");
      if (!silent) toast("warn", "Не удалось подобрать по карте", e.message);
    } finally {
      sitesAutoBusy = false;
      if (btn1) { btn1.disabled = false; btn1.textContent = "Подобрать источники под эту зону"; }
      if (btn3) { btn3.disabled = false; btn3.textContent = "🔍 Автоопределить по зонам"; }
    }
  }

  const setTab = name => {
    activeTab = name;
    wiz.querySelectorAll("[data-wtab]").forEach(b => b.classList.toggle("on", b.dataset.wtab === name));
    wiz.querySelectorAll("[data-wpane]").forEach(p => p.classList.toggle("hidden", p.dataset.wpane !== name));
    if (name === "geo") mze.invalidate();
    if (name === "sites" && !sitesManuallyEdited && (!sitesVisitedOnce || sitesSyncedSig !== zonesSig())) {
      autoDetectSites({ silent: true });
    }
    saveDraft();
  };
  wiz.querySelectorAll("[data-wtab]").forEach(b => b.onclick = () => setTab(b.dataset.wtab));
  if (activeTab === "sites" && !sitesManuallyEdited && (!sitesVisitedOnce || sitesSyncedSig !== zonesSig())) {
    autoDetectSites({ silent: true });
  }

  const catSearch = _bindCatalogSearch(
    $("#nsCatInput"), $("#nsCatDrop"),
    async picked => {
      $("#nsStatus").innerHTML = `Подбираю границы и источники для <b>${esc(picked.short_name || picked.display_name)}</b>…`;
      try {
        const res = await post("/api/regions/resolve", {
          catalog_id: picked.catalog_id || undefined,
          osm_id: picked.osm_id || undefined,
          osm_type: picked.osm_type || undefined,
          query: picked.short_name || picked.display_name,
          subject: picked.subject || "",
          lat: picked.lat, lon: picked.lon,
          fetch_osm: true,
        });
        curRegion = res.region;
        mze.setBoundaries(curRegion, true);
        applyingSites = true;
        try { _applyResolvedToWiz("ns", res); } finally { applyingSites = false; }
        sitesSyncedSig = zonesSig();
        sitesManuallyEdited = false;
        sitesVisitedOnce = true;
        sitesSummaryTxt = _formatSitesSummaryFromRes(res);
        _renderSitesSummary("ns", sitesSummaryTxt, "ok");
        $("#nsName").value = curRegion.display_name || picked.short_name;
        $("#nsCatInput").value = curRegion.display_name || picked.short_name;
        $("#nsStatus").innerHTML = `Выбрано: <b>${esc(curRegion.display_name)}</b>${res.resolution?.subject ? ` (${esc(res.resolution.subject)})` : ""}`;
        saveDraft();
      } catch (e) {
        toast("warn", "Не удалось загрузить регион", e.message);
      }
    },
    () => {
      mze.setActiveZone("C");
      $("#nsStatus").innerHTML = `Режим карты: выделите нужную область (зоны A/B/C) и нажмите <b>«Подобрать источники под эту зону»</b>.`;
      saveDraft();
    }
  );
  $("#nsMapPickBtn").onclick = () => {
    catSearch.close();
    mze.setActiveZone("C");
    $("#nsStatus").innerHTML = `Режим карты: разметьте нужный контур (например, Симферополь → Саки) и нажмите <b>«Подобрать источники под эту зону»</b>.`;
    saveDraft();
  };
  $("#nsResolveZoneBtn").onclick = () => autoDetectSites({ force: true, silent: false });
  if ($("#nsAutoDetectSitesBtn")) $("#nsAutoDetectSitesBtn").onclick = () => autoDetectSites({ force: true, silent: false });

  $("#btnResetSessDraft").onclick = async () => {
    draftReady = false;
    _ACTIVE_MODAL_BEFORE_CLOSE = null;
    _clearNewSessDraft();
    await openNewSessionModal();
    toast("ok", "Черновик сброшен", "Параметры новой сессии возвращены к исходным");
  };
  $('#modalBody [data-c="cancel"]').onclick = () => closeModal();
  $("#btnCreateSessGo").onclick = async () => {
    const name = ($("#nsName").value || "").trim();
    if (!name) return toast("warn", "Укажите название", "Введите название новой сессии");
    const rawZones = mze.getRawZones();
    for (const [zk, zlbl] of [["zone_a", "A"], ["zone_b", "B"], ["zone_c", "C"]]) {
      const z = rawZones[zk];
      if (z.mode === "polygon" && (!Array.isArray(z.polygon) || z.polygon.length < 3)) {
        setTab("geo");
        mze.setActiveZone(zlbl);
        return toast("warn", `Незавершённый полигон (зона ${zlbl})`, "Поставьте минимум 3 точки на карте или переключитесь на круг");
      }
    }
    if (!sitesManuallyEdited && sitesSyncedSig !== zonesSig()) {
      await autoDetectSites({ silent: true });
    }
    const zones = mze.getBoundaries();
    const region = {
      ...curRegion,
      filter_outside_c: !!$("#nsFilterOutC").checked,
      zone_a: zones.zone_a,
      zone_b: zones.zone_b,
      zone_c: zones.zone_c,
      center: zones.zone_a.center,
    };
    const btn = $("#btnCreateSessGo");
    btn.disabled = true; btn.textContent = "Создаю…";
    try {
      const r = await post("/api/sessions", {
        name,
        region,
        filters: _readWizFilters("ns"),
        sites: _readWizSites("ns"),
        switch: true,
      });
      SESSIONS = r;
      draftReady = false;
      _ACTIVE_MODAL_BEFORE_CLOSE = null;
      _clearNewSessDraft();
      _cleanupMze();
      closeModal();
      await afterSessionChanged();
      toast("ok", "Сессия создана", name);
    } catch (e) {
      toast("warn", "Не удалось создать сессию", e.message);
      btn.disabled = false; btn.textContent = "Создать и переключиться";
    }
  };
}

async function openSessionZonesModal() {
  _cleanupMze();
  await loadSettings();
  let curRegion = JSON.parse(JSON.stringify(SETTINGS.region || {}));
  const curName = SETTINGS.session_name || (SESSIONS.sessions || []).find(s => s.active)?.name || "Сессия";
  const curSites = JSON.parse(JSON.stringify(SETTINGS.sites || {}));
  const curFilters = JSON.parse(JSON.stringify(SETTINGS.filters || {}));

  $("#modalBody").innerHTML = `<div class="wide-win" id="smWiz">
    <h3>Управление сессией и зонами</h3>
    <div class="wiz-tabs">
      <button type="button" class="wiz-tab on" data-wtab="geo">1. Территория и зоны</button>
      <button type="button" class="wiz-tab" data-wtab="filters">2. Типы и фильтры</button>
      <button type="button" class="wiz-tab" data-wtab="sites">3. Источники</button>
    </div>
    <div class="wiz-pane" data-wpane="geo">
      <div class="wiz-grid-2" style="margin-bottom:8px">
        <label><span>Название сессии</span><input type="text" id="smName" value="${esc(curName)}"></label>
        <label><span>Сменить город / территорию</span>
          <div class="cat-search-wrap">
            <input type="text" id="smCatInput" placeholder="Поиск по каталогу / OSM (необязательно)" autocomplete="off">
            <div class="cat-dropdown hidden" id="smCatDrop"></div>
          </div>
        </label>
      </div>
      <div class="btn-row" style="margin-bottom:8px;justify-content:space-between;flex-wrap:wrap;gap:6px">
        <div class="btn-row" style="gap:6px">
          <button type="button" class="btn-sec sm" id="smResolveZoneBtn">Подобрать источники под контур</button>
        </div>
        <label class="prop-pill"><input type="checkbox" id="smFilterOutC" ${curRegion.filter_outside_c !== false ? "checked" : ""}><span>Отсеивать вне внешнего контура C</span></label>
      </div>
      <div class="live-zone-counts" id="smZoneCounts"></div>
      <div id="smMapHost"></div>
    </div>
    <div class="wiz-pane hidden" data-wpane="filters">${_wizFiltersHtml("sm", curFilters)}</div>
    <div class="wiz-pane hidden" data-wpane="sites">${_wizSitesHtml("sm", curSites)}</div>
    <div class="confirm-acts">
      <button type="button" class="btn-sec" data-c="cancel">Отмена</button>
      <button type="button" class="btn-pri" id="btnSaveSessFull">Сохранить и пересчитать</button>
    </div>
  </div>`;
  $("#modal").classList.remove("hidden");
  const wiz = $("#smWiz");
  const updateCounts = zones => {
    const c = _computeZoneCounts(zones, OBJS);
    const el = $("#smZoneCounts");
    if (el) el.innerHTML = `<span class="zc-chip a">A: <b>${fmt(c.A)}</b></span><span class="zc-chip b">B: <b>${fmt(c.B)}</b></span><span class="zc-chip c">C: <b>${fmt(c.C)}</b></span><span class="zc-chip out">вне C: <b>${fmt(c.out)}</b></span>`;
  };
  const mze = createModalZoneEditor($("#smMapHost"), curRegion, updateCounts);
  _ACTIVE_MZE = mze;
  updateCounts(mze.getBoundaries());
  const smZonesSig = () => JSON.stringify(mze.getRawZones());
  let smSitesSyncedSig = smZonesSig(), smSitesManuallyEdited = false, smSitesAutoBusy = false, smApplyingSites = false;
  const smMarkManual = () => {
    if (smApplyingSites) return;
    smSitesManuallyEdited = true;
    _renderSitesSummary("sm", "Изменено вручную — нажмите «Автоопределить по зонам», чтобы подобрать заново.", "manual");
  };
  _bindWizSiteParse(wiz, "sm", smMarkManual);
  const smSitesPane = wiz.querySelector('[data-wpane="sites"]');
  if (smSitesPane) {
    smSitesPane.addEventListener("input", e => {
      if (e.target.closest("#smAutoDetectSitesBtn") || e.target.dataset.urlHelper) return;
      if (e.target.matches("input, select")) smMarkManual();
    });
    smSitesPane.addEventListener("change", e => {
      if (e.target.closest("#smAutoDetectSitesBtn") || e.target.dataset.urlHelper) return;
      if (e.target.matches("input, select")) smMarkManual();
    });
  }

  async function smAutoDetectSites({ force = false, silent = false } = {}) {
    if (smSitesAutoBusy || !$("#smWiz")) return;
    if (!force && smSitesManuallyEdited) return;
    smSitesAutoBusy = true;
    const btn1 = $("#smResolveZoneBtn"), btn3 = $("#smAutoDetectSitesBtn");
    if (btn1) { btn1.disabled = true; btn1.textContent = "Определяю…"; }
    if (btn3) { btn3.disabled = true; btn3.textContent = "Определяю…"; }
    _renderSitesSummary("sm", "Определяю источники по кругам и полигонам с шага 1…", "busy");
    try {
      const z = mze.getBoundaries();
      const res = await post("/api/regions/resolve-from-map", {
        ...z,
        center: z.zone_a.center,
        touched_zones: mze.getTouchedZones(),
        active_zone: mze.getActiveZone(),
      });
      smApplyingSites = true;
      try { _applyResolvedToWiz("sm", res); } finally { smApplyingSites = false; }
      const mergedReg = { ...curRegion, ...res.region, zone_a: z.zone_a, zone_b: z.zone_b, zone_c: z.zone_c };
      if (Array.isArray(res.adjusted_zones) && res.adjusted_zones.length) {
        if (res.adjusted_zones.includes("B")) mergedReg.zone_b = res.region.zone_b;
        if (res.adjusted_zones.includes("C")) mergedReg.zone_c = res.region.zone_c;
        curRegion = mergedReg;
        mze.setBoundaries(mergedReg, false, true);
      } else {
        curRegion = mergedReg;
      }
      smSitesSyncedSig = smZonesSig();
      smSitesManuallyEdited = false;
      _renderSitesSummary("sm", _formatSitesSummaryFromRes(res), "ok");
      if (!silent) toast("ok", "Источники подобраны", res.region.display_name);
    } catch (e) {
      _renderSitesSummary("sm", `Не удалось автоопределить: ${e.message}`, "warn");
      if (!silent) toast("warn", "Не удалось подобрать", e.message);
    } finally {
      smSitesAutoBusy = false;
      if (btn1) { btn1.disabled = false; btn1.textContent = "Подобрать источники под контур"; }
      if (btn3) { btn3.disabled = false; btn3.textContent = "🔍 Автоопределить по зонам"; }
    }
  }

  wiz.querySelectorAll("[data-wtab]").forEach(b => b.onclick = () => {
    const name = b.dataset.wtab;
    wiz.querySelectorAll("[data-wtab]").forEach(x => x.classList.toggle("on", x.dataset.wtab === name));
    wiz.querySelectorAll("[data-wpane]").forEach(p => p.classList.toggle("hidden", p.dataset.wpane !== name));
    if (name === "geo") mze.invalidate();
    if (name === "sites" && !smSitesManuallyEdited && smZonesSig() !== smSitesSyncedSig) {
      smAutoDetectSites({ silent: true });
    }
  });

  _bindCatalogSearch(
    $("#smCatInput"), $("#smCatDrop"),
    async picked => {
      try {
        const res = await post("/api/regions/resolve", {
          catalog_id: picked.catalog_id || undefined,
          osm_id: picked.osm_id || undefined,
          osm_type: picked.osm_type || undefined,
          query: picked.short_name || picked.display_name,
          subject: picked.subject || "",
          lat: picked.lat, lon: picked.lon, fetch_osm: true,
        });
        curRegion = res.region;
        mze.setBoundaries(curRegion, true);
        smApplyingSites = true;
        try { _applyResolvedToWiz("sm", res); } finally { smApplyingSites = false; }
        smSitesSyncedSig = smZonesSig();
        smSitesManuallyEdited = false;
        _renderSitesSummary("sm", _formatSitesSummaryFromRes(res), "ok");
        $("#smCatInput").value = curRegion.display_name || picked.short_name;
        toast("ok", "Регион загружен", "Нажмите «Сохранить и пересчитать», чтобы применить изменения");
      } catch (e) { toast("warn", "Ошибка загрузки региона", e.message); }
    },
    () => mze.setActiveZone("C")
  );
  $("#smResolveZoneBtn").onclick = () => smAutoDetectSites({ force: true, silent: false });
  if ($("#smAutoDetectSitesBtn")) $("#smAutoDetectSitesBtn").onclick = () => smAutoDetectSites({ force: true, silent: false });

  $('#modalBody [data-c="cancel"]').onclick = () => { _cleanupMze(); closeModal(); };
  $("#btnSaveSessFull").onclick = async () => {
    const btn = $("#btnSaveSessFull");
    btn.disabled = true; btn.textContent = "Сохраняю…";
    try {
      const z = mze.getBoundaries();
      const region = {
        ...curRegion,
        filter_outside_c: !!$("#smFilterOutC").checked,
        zone_a: z.zone_a, zone_b: z.zone_b, zone_c: z.zone_c,
        center: z.zone_a.center,
      };
      const r = await post("/api/session/update-full", {
        session_name: ($("#smName").value || "").trim() || curName,
        region,
        filters: _readWizFilters("sm"),
        sites: _readWizSites("sm"),
      });
      SETTINGS = r.settings;
      BOUNDARIES = r.boundaries;
      SESSIONS = r.sessions || SESSIONS;
      _cleanupMze();
      closeModal();
      applyRegionLabels(SETTINGS);
      recenterMaps(SETTINGS);
      renderSessionSwitcher();
      await loadData();
      if (view === "settings") renderSettings();
      toast("ok", "Сессия обновлена", `Пересчитано объявлений: ${r.updated}, объектов: ${r.objects}`);
    } catch (e) {
      toast("warn", "Не удалось сохранить", e.message);
      btn.disabled = false; btn.textContent = "Сохранить и пересчитать";
    }
  };
}

// ---------- уведомления ----------
function toast(kind, title, text, action) {
  const el = document.createElement("div");
  el.className = `toast ${kind}`;
  el.title = "Нажмите, чтобы закрыть";
  el.innerHTML = `<div class="ic">${kind === "warn" ? ICON.warn : ICON.ok}</div><div><b>${esc(title)}</b><p>${esc(text || "")}</p>
    ${action ? `<button class="toast-act">${esc(action.label)}</button>` : ""}</div>`;
  const close = () => {
    if (el.classList.contains("out")) return;
    el.classList.add("out");
    setTimeout(() => el.remove(), 180);
  };
  el.addEventListener("click", e => { if (!e.target.closest(".toast-act")) close(); });  // клик по уведомлению — закрыть
  if (action) el.querySelector(".toast-act").onclick = () => { action.fn(); close(); };
  $("#toasts").appendChild(el);
  setTimeout(close, kind === "warn" || action ? 15000 : 6000);
}

// ---------- обновление программы с GitHub ----------
let UPD_SUM = {};
let updPollInit = false;

function showUpdateNotesModal(u) {
  const ver = u?.available_version || "";
  const title = u?.title || `RealtyWatch ${ver}`;
  const notes = (u?.notes || "").trim() || "Описание изменений в этом релизе не указано.";
  $("#modalBody").innerHTML = `<div class="confirm">
    <h3>${esc(title)}</h3>
    <div class="upd-notes-box">${esc(notes)}</div>
    <p class="meta" style="margin-top:10px">При установке автоматически создаётся страховочная копия базы в <b>database\\backups</b>, обновляется код программы и удаляются устаревшие файлы. Все объявления, заметки, объединённые карточки, ♥ избранное и 👎 скрытые сохраняются.</p>
    <div class="confirm-acts">
      <button type="button" class="btn-sec" id="updModalClose">Закрыть</button>
      ${u?.ready && !u?.dev_mode ? `<button type="button" class="btn-pri" id="updModalInstall">${ICON.ok}Обновить и перезапустить</button>` : ""}
    </div>
  </div>`;
  $("#modal").classList.remove("hidden");
  $("#updModalClose").onclick = closeModal;
  const go = $("#updModalInstall");
  if (go) go.onclick = async () => { closeModal(); await applyStagedUpdate(go); };
}

function showUpdateSplash(ver = "", stepText = "Создаю резервную копию базы данных и запускаю установщик…", pct = 24) {
  let el = $("#updateSplash");
  if (!el) {
    el = document.createElement("div");
    el.id = "updateSplash";
    el.className = "upd-splash-overlay";
    document.body.appendChild(el);
  }
  const vLbl = ver ? ` → v${esc(ver)}` : "";
  el.innerHTML = `<div class="upd-splash-card">
    <div class="upd-splash-title">Обновление RealtyWatch${vLbl}</div>
    <div class="upd-splash-sub">База данных, заметки, лайки и ручные объединения полностью сохраняются</div>
    <div class="upd-splash-row">
      <span class="upd-splash-step" id="updSplashStep">${esc(stepText)}</span>
      <b class="upd-splash-pct" id="updSplashPct">${Math.round(pct)}%</b>
    </div>
    <div class="upd-splash-track"><div class="upd-splash-fill" id="updSplashFill" style="width:${Math.round(pct)}%"></div></div>
  </div>`;
  el.classList.remove("hidden");
}

function hideUpdateSplash() {
  const el = $("#updateSplash");
  if (el) el.remove();
}

async function applyStagedUpdate(btn = null) {
  if (btn) btn.disabled = true;
  const targetVer = (UPD_SUM && UPD_SUM.available_version) || "";
  showUpdateSplash(targetVer, "Создаю страховочную копию базы и готовлю пакет обновления…", 22);
  try {
    const r = await post("/api/update/apply", {});
    showUpdateSplash(r.version || targetVer, "Запускается установщик обновления — окно сейчас перезапустится…", 48);
    const bar = $("#updateBar");
    if (bar) bar.classList.add("hidden");
  } catch (e) {
    hideUpdateSplash();
    toast("warn", "Не удалось запустить обновление", e.message || String(e));
    if (btn) btn.disabled = false;
  }
}

let DEV_BANNER_DISMISSED = false;

function renderUpdateBar(u) {
  const bar = $("#updateBar");
  if (!bar) return;
  if (u && u.dev_mode && !DEV_BANNER_DISMISSED) {
    bar.classList.add("dev-mode-bar");
    bar.innerHTML = `<span>🛠 <b>Запущена рабочая копия разработчика — автообновление отключено.</b> Для обычной работы используйте установленную копию из релиза.</span>
      <span class="fresh-db-acts">
        <button type="button" class="link sm" id="btnDevBarHide">Скрыть ×</button>
      </span>`;
    bar.classList.remove("hidden");
    $("#btnDevBarHide").onclick = () => {
      DEV_BANNER_DISMISSED = true;
      bar.classList.add("hidden");
    };
    return;
  }
  bar.classList.remove("dev-mode-bar");
  if (!u || !u.ready || u.dismissed || u.dev_mode || !u.available_version) {
    bar.classList.add("hidden");
    bar.innerHTML = "";
    return;
  }
  bar.innerHTML = `<span>🚀 Доступно обновление <b>RealtyWatch ${esc(u.available_version)}</b> — архив скачан и готов к установке (база, заметки и избранное сохранятся)</span>
    <span class="fresh-db-acts">
      <button type="button" class="btn-sec sm" id="btnUpdBarNotes">Что нового</button>
      <button type="button" class="btn-pri sm" id="btnUpdBarGo">${ICON.ok}Обновить и перезапустить</button>
      <button type="button" class="link sm" id="btnUpdBarHide">Позже</button>
    </span>`;
  bar.classList.remove("hidden");
  $("#btnUpdBarNotes").onclick = () => showUpdateNotesModal(u);
  $("#btnUpdBarGo").onclick = () => applyStagedUpdate($("#btnUpdBarGo"));
  $("#btnUpdBarHide").onclick = async () => {
    bar.classList.add("hidden");
    try { await post("/api/update/ack", { dismiss_banner: true }); } catch (e) {}
  };
}

function paintUpdateSettingsBox(st) {
  const box = $("#updStatusBox");
  if (!box || !st) return;
  const curLbl = st.current_version ? `v${esc(st.current_version)}` : (st.dev_mode ? "режим разработки (git)" : "не указана");
  const checkedLbl = st.last_checked ? `проверено ${dtt(st.last_checked)}` : "ещё не проверялось";
  const devBanner = st.dev_mode
    ? `<div class="upd-dev-banner">🛠 <b>Запущена рабочая копия разработчика — автообновление отключено.</b> Для обычной работы используйте установленную копию из релиза.</div>`
    : "";
  let extra = "";
  if (st.checking || st.downloading) {
    extra = `<div class="upd-state-line">${st.downloading ? "Скачиваю и проверяю архив новой версии…" : "Проверяю релизы на GitHub…"}</div>`;
  } else if (st.ready && st.available_version) {
    const kb = st.size_kb ? ` (${fmt(st.size_kb)} КБ)` : "";
    extra = `<div class="upd-ready-box">
      <div><b>Готово к установке: RealtyWatch v${esc(st.available_version)}</b>${esc(kb)}</div>
      ${st.notes ? `<div class="upd-notes-preview">${esc(st.notes.slice(0, 280))}${st.notes.length > 280 ? "…" : ""}</div>` : ""}
      <div class="upd-ready-acts">
        ${!st.dev_mode ? `<button type="button" class="btn-pri sm" id="btnApplyUpdate">${ICON.ok}Обновить и перезапустить</button>` : `<span class="meta">В рабочей папке git автоперезапись отключена</span>`}
        <button type="button" class="btn-sec sm" id="btnUpdNotes">Описание релиза</button>
      </div>
    </div>`;
  } else if (st.last_error) {
    extra = `<div class="upd-err-line">⚠ ${esc(st.last_error)}</div>`;
  } else if (st.last_checked) {
    const latestTxt = st.latest_github_version && st.dev_mode ? ` (последний релиз на GitHub: v${esc(st.latest_github_version)})` : "";
    extra = `<div class="upd-ok-line">Установлена актуальная версия${latestTxt}</div>`;
  }
  box.innerHTML = `${devBanner}<div class="upd-cur-line">Текущая версия: <b>${curLbl}</b> · <span class="meta">${checkedLbl}</span></div>${extra}`;
  const goBtn = $("#btnApplyUpdate");
  if (goBtn) goBtn.onclick = () => applyStagedUpdate(goBtn);
  const notesBtn = $("#btnUpdNotes");
  if (notesBtn) notesBtn.onclick = () => showUpdateNotesModal(st);
}

async function loadUpdateStatus() {
  if (!$("#updStatusBox")) return;
  try {
    const st = await api("/api/update/status");
    paintUpdateSettingsBox(st);
  } catch (e) {
    if ($("#updStatusBox")) $("#updStatusBox").innerHTML = `<span class="meta">Не удалось получить статус обновлений</span>`;
  }
}

async function checkUpdatesManual(btn) {
  if (btn) btn.disabled = true;
  if ($("#updStatusBox")) {
    $("#updStatusBox").innerHTML = `<div class="upd-dl-progress">
      <div class="upd-cur-line"><b>Проверяю GitHub Releases и загружаю обновление…</b></div>
      <div class="upd-splash-track indeterminate"><div class="upd-splash-fill"></div></div>
    </div>`;
  }
  try {
    const st = await post("/api/update/check", {});
    UPD_SUM = st;
    renderUpdateBar(st);
    paintUpdateSettingsBox(st);
    if (st.ready && st.available_version) {
      toast("ok", `Доступна версия ${st.available_version}`, "Архив скачан и проверен — можно устанавливать",
        !st.dev_mode ? { label: "Обновить", fn: () => applyStagedUpdate() } : null);
    } else {
      const vTxt = st.current_version ? `v${st.current_version}` : (st.latest_github_version ? `последний релиз v${st.latest_github_version}` : "");
      toast("ok", "Обновлений нет", vTxt ? `У вас актуальная версия (${vTxt})` : "Новых релизов на GitHub не найдено");
    }
  } catch (e) {
    toast("warn", "Проверка обновлений не удалась", e.message || String(e));
    await loadUpdateStatus();
  } finally {
    if (btn) btn.disabled = false;
  }
}

// ---------- статус сбора и журнал ----------
let LAST_STATUS = {};

async function continueRun({ source, run_id } = {}, btn = null) {
  if (btn) btn.disabled = true;
  try {
    const r = await post("/api/run/continue", { source, run_id });
    if (r.started && r.started.length) {
      const s = r.started[0];
      if (LAST_STATUS[s]) Object.assign(LAST_STATUS[s], { running: true, state: "running", can_continue: false });
      renderSources(LAST_STATUS);
      if (view === "runs") renderRuns();
      toast("ok", "Продолжаю сбор", `${SRC[s] || s} — данные будут записаны в текущий прогон`);
    } else {
      toast("warn", "Уже идёт", "Этот источник уже собирается");
    }
  } catch (e) {
    toast("warn", "Не удалось продолжить", e.message || String(e));
    if (view === "runs") renderRuns();
  } finally {
    if (btn) btn.disabled = false;
  }
}

function renderSources(status) {
  LAST_STATUS = status || LAST_STATUS;
  $("#sources").innerHTML = Object.keys(SRC).map(k => {
    const v = status[k] || LASTRUN[k], on = $(`.src-run[value=${k}]`)?.checked ?? true;
    const paused = v && v.running && v.paused_until;
    const state = v ? (paused ? "paused" : v.running ? "running" : v.state) : "";
    const pct = v && v.pages ? Math.round(100 * v.page / v.pages) : 0;
    const canCont = !!(v && !v.running && v.can_continue);
    const retryPart = v && v.running && v.retry ? ` · повтор ${v.retry}/${v.retry_max || 5}` : "";
    const meta = !v ? "ещё не запускался"
      : paused ? `⏸ ограничение IP — пауза до ${new Date(v.paused_until).toLocaleTimeString("ru-RU", { hour: "2-digit", minute: "2-digit" })}, задержка ${v.delay ? v.delay.join("–") + " с" : "увеличена"}`
      : v.running ? `стр. ${v.page || 0} из ${v.pages || "?"}${retryPart}${v.note ? ` · ${v.note}` : ""} · найдено ${v.found}${v.details ? ` · карточек ${v.details}` : ""}`
      : v.message || "";
    const tip = `${SRC[k]}: переключатель включает сайт в сбор — и для кнопки «Запустить», и для автообновления.` +
      (v && v.finished ? `
Последний сбор завершён ${dtt(v.finished)}: ${v.message || STATE[v.state] || ""}` : "");
    const contBtn = canCont
      ? `<button type="button" class="src-cont" data-continue="${k}" data-run-id="${v.run_id || ""}" title="Продолжить незавершённый сбор с сохранённой позиции (все данные запишутся в текущий запуск)">↻ Продолжить</button>`
      : "";
    return `<label class="src-row ${state}" title="${esc(tip)}"><input type="checkbox" class="src-run" value="${k}" ${on ? "checked" : ""}><span class="switch"></span>
      <span class="src-name"><i class="sdot ${k}"></i>${SRC[k]}</span><span class="src-state ${state}">${v ? STATE[state] || state : ""}</span>
      <span class="src-meta">${esc(meta)}</span>${contBtn}<span class="meter"><i style="width:${v ? (v.running ? Math.max(pct, 4) : 100) : 0}%"></i></span></label>`;
  }).join("");
  syncRunButtons(LAST_STATUS);
}

async function poll() {
  try {
    const s = await api(`/api/status?after=${jAfter}&lan_after=${lanAfter}`);
    LAST_STATUS = s.status || {};
    if (!$("#sources").matches(":hover")) renderSources(s.status);
    else syncRunButtons(LAST_STATUS);
    for (const [k, v] of Object.entries(s.status)) {
      const st = v.running ? "running" : v.state;
      if (lastStates[k] === "running" && st !== "running") {
        const act = v.can_continue ? { label: "Продолжить", fn: () => continueRun({ source: k, run_id: v.run_id }) } : null;
        toast(st === "done" ? "ok" : "warn", `${SRC[k]}: ${STATE[st] || st}`, v.message || "", act);
      }
      lastStates[k] = st;
    }
    if (s.journal.length) {
      const body = $("#jBody");
      s.journal.forEach(j => {
        const d = document.createElement("div");
        const warn = j.msg.includes("⚠"), ban = j.msg.includes("⛔"), human = j.msg.includes("НУЖНА РУЧНАЯ ПРОВЕРКА");
        d.className = "jl" + (warn || ban ? " warn" : "");
        d.dataset.src = j.src || "";
        d.dataset.warn = (warn || ban) ? "1" : "0";
        if (!journalRowMatches(d)) d.classList.add("hidden");
        if (ban) {
          toast("warn", `${SRC[j.src]}: ограничение по IP`, j.msg.replace(/^⛔\s*/, ""));
          $("#jDot").classList.remove("hidden");
          loadSettings();  // задержка в настройках увеличилась
        }
        d.innerHTML = `<span class="t">${j.t}</span><span class="s">${SRC[j.src] || (j.src === "db" ? "База" : j.src === "lan" ? "Сеть" : j.src)}</span>${esc(j.msg)}`;
        const keep = body.scrollTop > 4, h0 = body.scrollHeight;
        body.prepend(d);
        if (keep) body.scrollTop += body.scrollHeight - h0;
        jAfter = j.n;
        if (j.msg.startsWith("🔔")) {
          toast("ok", "Изменения на рынке", j.msg.replace(/^🔔\s*изменения на рынке\s*(?:\([^)]*\))?:\s*/, ""), { label: "Показать", fn: () => setView("changes") });
          scheduleLoadData(1500);
          updateChangesBadge();
        }
        if (j.msg.startsWith("сбор завершён")) scheduleLoadData(1500);
        // уведомление о капче — только когда нужен человек (пазл Авито программа проходит сама); прочие ⚠ — точка у журнала
        if (human) toast("warn", `${SRC[j.src]}: нужна проверка`, "Пройдите капчу в появившемся окне браузера — сбор продолжится сам.");
        if (warn) $("#jDot").classList.remove("hidden");
        if ((j.msg.startsWith("старт") || j.msg.startsWith("продолжение сбора")) && view === "runs") renderRuns();
        if (j.msg.startsWith("завершено") || j.msg.startsWith("фото: загружено") || j.msg.startsWith("объединение дублей")) {
          scheduleLoadData(1500);
          if (view === "settings") renderDbInfo();
          if (view === "runs") renderRuns();
        }
      });
      const jlRows = body.querySelectorAll(".jl");
      for (let idx = jlRows.length - 1; idx >= MAX_JOURNAL_DOM; idx--) jlRows[idx].remove();
      applyJournalFilter();
      const last = s.journal[s.journal.length - 1];
      $("#jLast").textContent = `${last.t} · ${SRC[last.src] || (last.src === "db" ? "База" : last.src === "lan" ? "Сеть" : "")}: ${last.msg}`;
    }
    if (s.lan) {
      const prevInbox = LAN_SUM.inbox_count || 0;
      const prevDataRev = LAN_SUM.data_rev || 0;
      const wasInit = lanPollInit;
      const newInbox = s.lan.inbox_count || 0;
      if (s.lan.seq != null && s.lan.seq > lanAfter) lanAfter = s.lan.seq;
      syncLanIndicators(s.lan);
      const hasMarksOfferEv = (s.lan.events || []).some(ev => ev.kind === "marks_offer");
      if (wasInit && newInbox > prevInbox) {
        if (!hasMarksOfferEv) {
          toast("ok", "Входящий запрос по LAN", `Получены новые данные по локальной сети (${newInbox})`, { label: "Открыть", fn: () => openLanModal() });
        }
        if (view === "imports" && !IMP_BATCH_ID) renderImports();
      } else if (!wasInit && newInbox > 0 && view === "imports" && !IMP_BATCH_ID) {
        renderImports();
      }
      if (wasInit && (s.lan.data_rev || 0) !== prevDataRev) {
        await loadData();
        const openOid = $("#modal:not(.hidden) #modalBody")?.dataset?.oid;
        if (openOid && document.activeElement?.id !== "objNote") openObject(openOid);
      }
      for (const ev of (s.lan.events || [])) {
        if (ev.kind === "spotlight") {
          const freshEnough = wasInit || (ev.ts && (Date.now() - new Date(ev.ts).getTime()) < 15000);
          if (freshEnough) handleSpotlightEvent(ev);
        } else if (ev.kind === "marks_offer") {
          const freshEnough = wasInit || (ev.ts && (Date.now() - new Date(ev.ts).getTime()) < 15000);
          if (freshEnough) {
            toast("ok", `Предложение обновить отметки от «${ev.from_device_name || "Партнёра"}»`,
              `Вам предлагают принять: ${marksSummaryText(ev.items, ev.counts)}. Выберите — добавить к своим или перезаписать.`,
              { label: "Посмотреть и выбрать…", fn: () => openMarksOfferById(ev.req_id) });
          }
        } else if (ev.kind === "live_fav" && wasInit) {
          handleLiveFavEvent(ev);
        } else if (ev.kind === "peer_state" && wasInit) {
          if (ev.online) toast("ok", "Устройство в сети", `«${ev.name || "Устройство"}» подключено автоматически`);
          else toast("warn", "Устройство отключилось", `«${ev.name || "Устройство"}» больше не в сети — работаем автономно`);
          const openModal = !$("#modal")?.classList.contains("hidden") && !!$("#lanModalWin");
          const modalWin = openModal ? $("#lanModalWin") : null;
          const busyInModal = modalWin && (modalWin.contains(document.activeElement) || !!$("#lanDiscBox .lan-quick-box:not(.hidden)"));
          if (modalWin && !busyInModal) {
            api("/api/lan/status").then(st => {
              syncLanIndicators(st);
              const stillOpen = !$("#modal")?.classList.contains("hidden") && !!$("#lanModalWin");
              if (stillOpen && !$("#lanDiscBox .lan-quick-box:not(.hidden)")) renderLanModalBody(st);
            }).catch(() => {});
          }
        }
      }
      lanPollInit = true;
    }
    if (s.update) {
      const prevReady = !!UPD_SUM.ready;
      const prevVer = UPD_SUM.available_version || "";
      UPD_SUM = s.update;
      renderUpdateBar(s.update);
      if (s.update.just_updated_to) {
        const uv = s.update.just_updated_to;
        s.update.just_updated_to = "";
        post("/api/update/ack", { clear_just_updated: true }).catch(() => {});
        toast("ok", `Обновлено до версии ${uv}`, "Все объявления, личные заметки, избранное и настройки сохранены");
      } else if (updPollInit && s.update.ready && (!prevReady || prevVer !== s.update.available_version) && !s.update.dev_mode) {
        toast("ok", `Доступно обновление v${s.update.available_version}`, "Архив скачан в фоне и готов к установке", {
          label: "Обновить",
          fn: () => applyStagedUpdate(),
        });
        if (view === "settings") loadUpdateStatus();
      }
      updPollInit = true;
    }
    const running = Object.values(s.status).filter(v => v.running);
    if (running.length) {
      const sig = running.map(v => `${v.found || 0}:${v.new || 0}:${v.changed || 0}:${v.details || 0}`).join("|");
      if (sig !== poll.lastSig && Date.now() - (poll.lastLoad || 0) > 15000) {
        poll.lastSig = sig;
        poll.lastLoad = Date.now();
        loadData();
      }
    } else {
      poll.lastSig = "";
    }
  } catch (e) { /* сервер ещё стартует */ }
  setTimeout(poll, 2000);
}

// ---------- выделение карточек и меню «Экспорт» ----------
function exportBtnTip(o) {
  const n = EXPORT_PICK.size;
  if (o && EXPORT_PICK.has(o.id)) {
    return `Убрать карточку из пакета экспорта (сейчас выбрано: ${n}).\nСнять все — Esc или панель сверху`;
  }
  return `Добавить карточку в пакет экспорта (.rwcards.zip или по сети)${n ? ` — сейчас выбрано: ${n}` : ""}`;
}

function exportBannerHtml() {
  const n = EXPORT_PICK.size;
  if (!n) return "";
  const likes = OBJS.filter(o => o.liked).length;
  return `<div class="export-bar">${ICON.share}<span class="exp-bar-txt">Выбрано для экспорта: <b>${n}</b> ${plural(n, "карточка", "карточки", "карточек")}</span>
    <span class="exp-bar-chips">
      <button type="button" class="chip exp-add-liked" ${likes ? "" : "disabled"} title="Добавить к выбранным все квартиры с сердечком ♥">+ Всё избранное (${likes})</button>
      <button type="button" class="chip exp-add-filter" title="Добавить все карточки, подходящие под текущие фильтры на экране">+ Все по фильтру</button>
      <button type="button" class="chip exp-clear" title="Снять выделение со всех карточек (Esc)">Снять все (Esc)</button>
    </span>
    <span class="exp-bar-acts">
      <button type="button" class="btn-sec sm exp-go-lan" title="Отправить выбранные карточки на другое устройство в локальной сети">По сети (LAN)</button>
      <button type="button" class="btn-pri sm exp-go-file" title="Сохранить выбранные карточки в переносимый файл .rwcards.zip">${ICON.down}В файл (.rwcards.zip)</button>
    </span></div>`;
}

function updateExportBtnUI() {
  const btn = $("#btnShare"), badge = $("#expBadge");
  if (!btn) return;
  const n = EXPORT_PICK.size;
  const likes = OBJS.filter(o => o.liked).length;
  btn.disabled = !OBJS.length && !n;
  btn.classList.toggle("has-pick", n > 0);
  if (badge) {
    badge.textContent = n > 0 ? String(n) : "";
    badge.classList.toggle("hidden", !n);
  }
  const fTitle = $("#expFileTitle"), hSub = $("#expHtmlSub"), hItem = $('#expMenu [data-exp="html"]');
  if (fTitle) fTitle.textContent = n ? `Экспортировать выбранные (${n}) в файл (.rwcards.zip)` : "Экспортировать в файл (.rwcards.zip)";
  if (hSub) hSub.textContent = likes ? `Избранное (${likes}) одним файлом для просмотра без программы` : "Отметьте квартиры сердечком, чтобы выгрузить HTML";
  if (hItem) hItem.disabled = !likes;
}

function syncExportPickUI(changedIds = []) {
  updateExportBtnUI();
  const byId = new Map(OBJS.map(o => [o.id, o]));
  const ids = new Set(changedIds.filter(Boolean));
  if (view !== "cards") $("#cardsList > .export-bar")?.remove();
  if (view !== "changes") $("#view-changes > .export-bar")?.remove();
  if (view !== "imports") $("#view-imports > .export-bar")?.remove();
  if (view === "cards") {
    const list = $("#cardsList");
    if (!list) return;
    if (!list.querySelector(".empty")) _syncExportBanner(list);
    else {
      const curBar = list.querySelector(":scope > .export-bar");
      if (EXPORT_PICK.size) {
        const html = exportBannerHtml();
        const mergeBar = list.querySelector(":scope > .merge-bar");
        if (curBar) curBar.outerHTML = html;
        else if (mergeBar) mergeBar.insertAdjacentHTML("afterend", html);
        else list.insertAdjacentHTML("afterbegin", html);
      } else if (curBar) curBar.remove();
    }
    ids.forEach(id => {
      const cardEl = list.querySelector(`.card[data-id="${CSS.escape(id)}"]`);
      const on = EXPORT_PICK.has(id);
      if (cardEl) {
        cardEl.classList.toggle("exporting", on);
        cardEl.querySelector(".export-btn")?.classList.toggle("on", on);
      }
      const cached = CARD_DOM.get(id);
      if (cached && cached.el === cardEl && byId.has(id)) cached.sig = cardSig(byId.get(id));
    });
    list.querySelectorAll(".card").forEach(cardEl => {
      const o = byId.get(cardEl.dataset.id);
      if (o) _setTip(cardEl.querySelector(".export-btn"), exportBtnTip(o));
    });
    return;
  }
  if (view === "changes") {
    const root = $("#view-changes"), chBar = root?.querySelector(":scope > .ch-bar");
    if (!root || !chBar) return;
    const curBar = root.querySelector(":scope > .export-bar");
    if (EXPORT_PICK.size) {
      const html = exportBannerHtml();
      const anchor = root.querySelector(":scope > .merge-bar") || chBar;
      if (curBar) curBar.outerHTML = html;
      else anchor.insertAdjacentHTML("afterend", html);
      if (typeof bindExportBarActions === "function") bindExportBarActions(root);
    } else if (curBar) {
      curBar.remove();
    }
    ids.forEach(id => {
      const tile = root.querySelector(`.ch-tile[data-id="${CSS.escape(id)}"]`);
      const on = EXPORT_PICK.has(id);
      if (tile) {
        tile.classList.toggle("exporting", on);
        tile.querySelector(".export-btn")?.classList.toggle("on", on);
      }
    });
    root.querySelectorAll(".ch-tile[data-id]").forEach(tile => {
      const o = byId.get(tile.dataset.id);
      if (o) _setTip(tile.querySelector(".export-btn"), exportBtnTip(o));
    });
    return;
  }
  if (view === "imports" && IMP_BATCH_ID) {
    const root = $("#view-imports");
    const curBar = root?.querySelector(":scope > .export-bar");
    const impBar = root?.querySelector(":scope > .imp-bar");
    if (EXPORT_PICK.size && impBar) {
      const html = exportBannerHtml();
      if (curBar) curBar.outerHTML = html;
      else impBar.insertAdjacentHTML("afterend", html);
      bindExportBarActions(root);
    } else if (curBar) {
      curBar.remove();
    }
    ids.forEach(id => {
      const cardEl = root?.querySelector(`.card[data-id="${CSS.escape(id)}"]`);
      const on = EXPORT_PICK.has(id);
      if (cardEl) {
        cardEl.classList.toggle("exporting", on);
        cardEl.querySelector(".export-btn")?.classList.toggle("on", on);
      }
    });
  }
}

function bindExportBarActions(root) {
  if (!root) return;
  root.querySelectorAll(".exp-add-liked").forEach(b => b.onclick = () => addLikedToExport());
  root.querySelectorAll(".exp-add-filter").forEach(b => b.onclick = () => addFilteredToExport());
  root.querySelectorAll(".exp-clear").forEach(b => b.onclick = () => clearExportPick());
  root.querySelectorAll(".exp-go-file").forEach(b => b.onclick = () => exportCardsFlow());
  root.querySelectorAll(".exp-go-lan").forEach(b => b.onclick = () => exportCardsToLan());
}

function toggleExportPick(id) {
  if (!id) return;
  $("#tip")?.classList.remove("on");
  if (EXPORT_PICK.has(id)) EXPORT_PICK.delete(id);
  else EXPORT_PICK.add(id);
  syncExportPickUI([id]);
}

function clearExportPick() {
  if (!EXPORT_PICK.size) return;
  const changed = [...EXPORT_PICK];
  EXPORT_PICK.clear();
  $("#tip")?.classList.remove("on");
  syncExportPickUI(changed);
}

function addLikedToExport() {
  const changed = [];
  for (const o of OBJS) {
    if (o.liked && !EXPORT_PICK.has(o.id)) { EXPORT_PICK.add(o.id); changed.push(o.id); }
  }
  syncExportPickUI(changed);
  if (changed.length) toast("ok", "Избранное добавлено в выборку", `Добавлено ${changed.length}, всего выбрано ${EXPORT_PICK.size}`);
  else toast("ok", "Всё избранное уже выбрано", `В выборке ${EXPORT_PICK.size} ${plural(EXPORT_PICK.size, "карточка", "карточки", "карточек")}`);
}

function addFilteredToExport() {
  let targetIds = [];
  if (view === "changes") {
    targetIds = $$("#view-changes .ch-tile[data-id]").map(el => el.dataset.id).filter(Boolean);
  } else if (view === "imports" && IMP_BATCH_ID && IMP_DETAIL) {
    targetIds = $$("#impGrid .card[data-id]").filter(el => !el.classList.contains("imp-stale")).map(el => el.dataset.id);
  } else {
    const rows = view === "cards" ? inArea(filtered()) : filtered();
    targetIds = rows.map(o => o.id);
  }
  const changed = [];
  for (const id of targetIds) {
    if (!EXPORT_PICK.has(id)) { EXPORT_PICK.add(id); changed.push(id); }
  }
  syncExportPickUI(changed);
  if (changed.length) toast("ok", "Добавлено по фильтру", `Добавлено ${changed.length}, всего выбрано ${EXPORT_PICK.size}`);
  else toast("ok", "Новых карточек нет", "Все показанные карточки уже выделены");
}

function closeExportMenu() {
  $("#expMenu")?.classList.add("hidden");
  $("#btnShare")?.setAttribute("aria-expanded", "false");
}

function initExportMenu() {
  const btn = $("#btnShare"), menu = $("#expMenu"), wrap = $("#expWrap");
  if (!btn || !menu || !wrap) return;
  btn.onclick = e => {
    e.stopPropagation();
    updateExportBtnUI();
    const opening = menu.classList.toggle("hidden") === false;
    btn.setAttribute("aria-expanded", opening ? "true" : "false");
  };
  document.addEventListener("click", e => {
    if (!menu.classList.contains("hidden") && !e.target.closest("#expWrap")) closeExportMenu();
  });
  menu.addEventListener("click", e => {
    const item = e.target.closest("[data-exp]");
    if (!item || item.disabled) return;
    const act = item.dataset.exp;
    closeExportMenu();
    if (act === "file") exportCardsFlow();
    else if (act === "lan") exportCardsToLan();
    else if (act === "marks") openLanMarksModal(null, "push");
    else if (act === "html") shareLiked($("#btnShare"));
  });
  updateExportBtnUI();
}

function stopLanTimers() {
  if (lanPinTimer) { clearInterval(lanPinTimer); lanPinTimer = null; }
  if (lanDiscTimer) { clearInterval(lanDiscTimer); lanDiscTimer = null; }
}

function syncLanIndicators(lan) {
  if (!lan) return;
  if (Array.isArray(lan.peers)) LAN_CACHE = lan;
  const wasSpot = canSpotlight();
  const prevHistRev = LAN_SUM.history_rev ?? 0;
  LAN_SUM = {
    enabled: !!lan.enabled,
    listening: !!lan.listening,
    online_peers: lan.online_peers || 0,
    inbox_count: lan.inbox_count || 0,
    outbox_count: lan.outbox_count ?? LAN_SUM.outbox_count ?? 0,
    history_unread: lan.history_unread ?? LAN_SUM.history_unread ?? 0,
    history_rev: lan.history_rev ?? prevHistRev,
    data_rev: lan.data_rev ?? LAN_SUM.data_rev ?? 0,
    newer_db_peer: lan.newer_db_peer !== undefined ? lan.newer_db_peer : LAN_SUM.newer_db_peer,
  };
  const histBadge = $("#lanHistBadge"), histBtn = $("#lanHistBtn");
  if (histBadge) {
    const hun = LAN_SUM.history_unread || 0;
    histBadge.textContent = hun > 0 ? String(hun > 99 ? "99+" : hun) : "";
    histBadge.classList.toggle("hidden", !(hun > 0));
  }
  if (histBtn) histBtn.classList.toggle("has-unread", (LAN_SUM.history_unread || 0) > 0);
  if (LAN_HIST_OPEN && LAN_SUM.history_rev !== prevHistRev) {
    refreshLanDrawer(true).catch(() => {});
  }
  const nowSpot = canSpotlight();
  const onlineN = LAN_SUM.online_peers || 0;
  const led = $("#lanLed"), txt = $("#lanFootTxt"), lanBtn = $("#lanBtn"), footB = $("#lanFootBadge"), impB = $("#impBadge");
  if (led) {
    led.classList.toggle("on", LAN_SUM.enabled && onlineN > 0);
    led.classList.toggle("wait", LAN_SUM.enabled && onlineN === 0);
  }
  if (txt) {
    txt.textContent = !LAN_SUM.enabled ? "Сеть выкл" : (onlineN > 0 ? `Онлайн · ${onlineN}` : "Нет связи");
  }
  if (lanBtn) {
    lanBtn.classList.toggle("is-online", LAN_SUM.enabled && onlineN > 0);
    const onlinePeers = (Array.isArray(lan.peers) ? lan.peers : (LAN_CACHE?.peers || [])).filter(p => p.online);
    const tip = !LAN_SUM.enabled
      ? "Локальная сеть выключена — нажмите для подключения устройств"
      : onlineN > 0
        ? (onlinePeers.length
            ? "В сети: " + onlinePeers.map(p => p.rtt_ms != null ? `${p.name} (${p.rtt_ms} мс)` : p.name).join(", ")
            : `Локальная сеть: подключено устройств — ${onlineN}`)
        : "Локальная сеть включена — сопряжённые устройства сейчас не в сети";
    _setTip(lanBtn, tip);
  }
  for (const b of [footB, impB]) {
    if (!b) continue;
    b.textContent = LAN_SUM.inbox_count > 0 ? String(LAN_SUM.inbox_count) : "";
    b.classList.toggle("hidden", !(LAN_SUM.inbox_count > 0));
  }
  const impBtn = $("#btnImpLan");
  if (impBtn) {
    impBtn.textContent = LAN_SUM.enabled
      ? (LAN_SUM.online_peers ? `Сеть (LAN): ${LAN_SUM.online_peers} онлайн` : "Сеть (LAN): включена")
      : "Сеть (LAN): подключить…";
  }
  const sHint = $("#sLanHint");
  if (sHint) {
    sHint.textContent = LAN_SUM.enabled
      ? (LAN_SUM.online_peers ? `Онлайн устройств: ${LAN_SUM.online_peers}` : "LAN включена, нет связи с устройствами")
      : "Доступ по сети выключен";
  }
  renderFreshDbBar();
  if (wasSpot !== nowSpot) {
    CARD_DOM.clear();
    if (["cards", "table", "changes"].includes(view)) render();
    const openOid = $("#modal:not(.hidden) #modalBody")?.dataset?.oid;
    if (openOid && document.activeElement?.id !== "objNote") openObject(openOid);
  }
}

function renderFreshDbBar() {
  const bar = $("#freshDbBar");
  if (!bar) return;
  const np = LAN_SUM.newer_db_peer;
  const dKey = np ? `${np.device_id}:${np.latest_db_ts || ""}` : "";
  if (!LAN_SUM.enabled || !np || dKey === dismissedFreshDb) {
    bar.classList.add("hidden");
    bar.innerHTML = "";
    return;
  }
  const srcTxt = np.newer_sources && np.newer_sources.length ? ` (${np.newer_sources.join(", ")})` : "";
  bar.innerHTML = `<span class="fresh-db-txt">У устройства <b>${esc(np.name)}</b> есть более свежая база${esc(srcTxt)}.</span>
    <span class="fresh-db-acts">
      <button type="button" class="btn-pri sm" id="btnFreshPull">Забрать свежую базу по сети</button>
      <button type="button" class="btn-sec sm" id="btnFreshHide">Скрыть</button>
    </span>`;
  bar.classList.remove("hidden");
  $("#btnFreshPull").onclick = () => pullDbFromPeer(np.device_id, np.name);
  $("#btnFreshHide").onclick = () => { dismissedFreshDb = dKey; bar.classList.add("hidden"); };
}

function renderEventFocusBar(rows = []) {
  const bar = $("#eventFocusBar");
  if (!bar) return;
  if (!EVENT_FOCUS || !["cards", "table", "map"].includes(view)) {
    bar.classList.add("hidden");
    bar.innerHTML = "";
    return;
  }
  const n = rows.length;
  bar.innerHTML = `<span class="fresh-db-txt">📌 Показаны объекты из истории сети: <b>${esc(EVENT_FOCUS.title)}</b> — ${n} ${plural(n, "объект", "объекта", "объектов")}</span>
    <span class="fresh-db-acts">
      <button type="button" class="btn-sec sm" id="btnReopenHistDrawer">Открыть историю</button>
      <button type="button" class="btn-pri sm" id="btnClearEventFocus">Показать всю подборку ×</button>
    </span>`;
  bar.classList.remove("hidden");
  $("#btnReopenHistDrawer").onclick = () => toggleLanDrawer(true);
  $("#btnClearEventFocus").onclick = () => clearEventFocus();
}

function clearEventFocus() {
  if (!EVENT_FOCUS) return;
  EVENT_FOCUS = null;
  renderEventFocusBar([]);
  if (["cards", "table", "map"].includes(view)) render();
}

const LH_KIND_BADGE = {
  spotlight: ["👁", "Пинг карточки"],
  live_fav: ["♥", "Live-Избранное"],
  live_note: ["✎", "Live-заметка"],
  live_merge: ["🔗", "Объединение"],
  marks_offer: ["⇄", "Предложение отметок"],
  marks_applied: ["✓", "Приняты отметки"],
  marks_pulled: ["⬇", "Загружены отметки"],
  cards_offer: ["📦", "Пакет карточек"],
  cards_applied: ["📦", "Карточки приняты"],
  favorites_offer: ["♥", "Избранное по LAN"],
  session_share: ["🗂", "Передана сессия"],
  session_share_applied: ["🗂", "Сессия принята"],
  favorites_applied: ["♥", "Избранное принято"],
  db_offer: ["🗄", "Снимок базы"],
  db_applied: ["🗄", "База принята"],
};

function closeLanDrawer() {
  LAN_HIST_OPEN = false;
  const dr = $("#lanDrawer"), bd = $("#lanDrawerBackdrop"), btn = $("#lanHistBtn");
  if (dr) { dr.classList.remove("open"); dr.setAttribute("aria-hidden", "true"); }
  if (bd) bd.classList.add("hidden");
  if (btn) btn.classList.remove("active");
}

async function toggleLanDrawer(forceOpen = null) {
  const next = forceOpen !== null ? !!forceOpen : !LAN_HIST_OPEN;
  if (!next) {
    closeLanDrawer();
    return;
  }
  LAN_HIST_OPEN = true;
  const dr = $("#lanDrawer"), bd = $("#lanDrawerBackdrop"), btn = $("#lanHistBtn");
  if (bd) bd.classList.remove("hidden");
  if (dr) {
    dr.setAttribute("aria-hidden", "false");
    if (!dr.innerHTML) {
      dr.innerHTML = `<div class="lh-top"><div><b>История действий по сети</b><span class="meta">Загрузка…</span></div><button type="button" class="modal-x lh-close" id="lanDrawerClose">✕</button></div>`;
      const cx = $("#lanDrawerClose");
      if (cx) cx.onclick = closeLanDrawer;
    }
    requestAnimationFrame(() => dr.classList.add("open"));
  }
  if (btn) btn.classList.add("active");
  await refreshLanDrawer(true);
}

async function refreshLanDrawer(markSeen = false) {
  const h = await api("/api/lan/history?limit=120");
  LAN_HIST_ITEMS = h.items || [];
  if (h.rev != null) LAN_SUM.history_rev = h.rev;
  if (markSeen && (h.unread || 0) > 0) {
    post("/api/lan/history/seen", {}).catch(() => {});
    LAN_SUM.history_unread = 0;
    const hb = $("#lanHistBadge"), hbtn = $("#lanHistBtn");
    if (hb) { hb.textContent = ""; hb.classList.add("hidden"); }
    if (hbtn) hbtn.classList.remove("has-unread");
  }
  if (LAN_HIST_OPEN) renderLanDrawerBody();
}

function _countDistinctObjectsForKeys(pairs) {
  if (!Array.isArray(pairs) || !pairs.length) return 0;
  const set = new Set(pairs.map(p => `${p[0]}:${p[1]}`));
  const matchedOids = new Set();
  const seenRaw = new Set();
  for (const o of OBJS) {
    if (o.items.some(i => set.has(`${i.source}:${i.source_id}`))) {
      matchedOids.add(o.id);
      o.items.forEach(i => seenRaw.add(`${i.source}:${i.source_id}`));
    }
  }
  for (const k of set) {
    if (!seenRaw.has(k)) matchedOids.add(k);
  }
  return matchedOids.size;
}

function renderLanDrawerBody() {
  const dr = $("#lanDrawer");
  if (!dr) return;
  const byKeyObj = new Map();
  for (const o of OBJS) {
    for (const i of o.items) byKeyObj.set(`${i.source}:${i.source_id}`, o);
  }

  const renderObjRow = (it, pr) => {
    const kStr = `${pr.source}:${pr.source_id}`;
    const live = byKeyObj.get(kStr);
    const rooms = (live?.rooms ?? pr.rooms);
    const area = (live?.area ?? pr.area);
    const plot_area = (live?.plot_area ?? pr.plot_area);
    const property_type = (live?.property_type || pr.property_type || "flat");
    const price = (live?.price ?? pr.price);
    const addr = live?.address || pr.address || live?.p?.title || pr.title || kStr;
    const url = (live?.items?.find(x => x.url)?.url) || pr.url || "";
    const noteTxt = pr.note || live?.note || (live?.imported_notes?.[0]?.text) || "";
    const facts = objTitle({ property_type, rooms, area, plot_area, price }, { includePrice: true });
    return `<div class="lh-obj" data-lh-id="${it.id}" data-lh-obj="${esc(kStr)}">
      <div class="lh-obj-main" title="Перейти к этой карточке в подборке">
        <div class="lh-obj-top"><i class="sdot ${esc(pr.source)}"></i><b>${esc(facts || SRC[pr.source] || pr.source)}</b></div>
        <div class="lh-obj-addr">${esc(addr)}</div>
        ${noteTxt ? `<div class="lh-obj-note">💬 ${esc(noteTxt)}</div>` : ""}
      </div>
      <div class="lh-obj-acts">
        ${live ? `<button type="button" class="chip sm" data-lh-modal="${esc(live.id)}" title="Открыть окно квартиры">Окно</button>` : ""}
        ${url ? `<a class="chip sm lh-ext" href="${esc(url)}" target="_blank" rel="noopener" title="Открыть объявление на сайте">Сайт ↗</a>` : ""}
      </div>
    </div>`;
  };

  const listHtml = LAN_HIST_ITEMS.length
    ? LAN_HIST_ITEMS.map(it => {
        const [ico, kindLbl] = LH_KIND_BADGE[it.kind] || ["•", it.kind];
        const cats = it.cats || {};
        const catChips = MARK_DEFS
          .filter(([ck]) => Array.isArray(cats[ck]) && cats[ck].length > 0)
          .map(([ck]) => {
            const cnt = _countDistinctObjectsForKeys(cats[ck]);
            return `<button type="button" class="lh-cat-chip" data-lh-id="${it.id}" data-lh-cat="${ck}" title="Показать карточки этой категории в подборке">${MARK_SHORT[ck]} · <b>${fmt(cnt)}</b></button>`;
          }).join("");

        const prevs = Array.isArray(it.preview) ? it.preview : [];
        const shownPrevs = prevs.slice(0, 3);
        const restPrevs = prevs.slice(3);
        const objsHtml = prevs.length
          ? `<div class="lh-objs">
               ${shownPrevs.map(pr => renderObjRow(it, pr)).join("")}
               ${restPrevs.length ? `<details class="lh-more"><summary>Ещё ${restPrevs.length} ${plural(restPrevs.length, "объект", "объекта", "объектов")}…</summary><div class="lh-objs-rest">${restPrevs.map(pr => renderObjRow(it, pr)).join("")}</div></details>` : ""}
             </div>`
          : "";

        const hasNav = (it.keys && it.keys.length > 0) || it.batch_id || it.pending_inbox || it.kind === "db_applied";
        return `<article class="lh-card ${it.seen ? "" : "unread"} ${it.pending_inbox ? "pending" : ""}" data-lh-card="${it.id}">
          <div class="lh-card-head ${hasNav ? "clickable" : ""}" data-lh-go="${it.id}" title="${hasNav ? "Нажмите, чтобы перейти к карточкам этого события" : ""}">
            <span class="lh-ico">${ico}</span>
            <div class="lh-meta">
              <div class="lh-from"><b>${esc(it.peer_name || "Партнёр")}</b><span>${dtt(it.ts)}</span></div>
              <div class="lh-title">${esc(it.title || kindLbl)}</div>
              ${it.detail ? `<div class="lh-detail">${esc(it.detail)}</div>` : ""}
            </div>
          </div>
          ${it.pending_inbox && it.req_id ? `<div class="lh-pending-bar">
            <span class="st-badge partial">Ожидает решения</span>
            <button type="button" class="btn-pri sm" data-lh-accept="${esc(it.req_id)}">Посмотреть и принять…</button>
          </div>` : ""}
          ${catChips ? `<div class="lh-chips">${catChips}</div>` : ""}
          ${objsHtml}
        </article>`;
      }).join("")
    : `<div class="lh-empty"><b>История сети пока пуста</b><span>Здесь появляются все входящие пинги карточек, лайки, дизлайки, заметки, ручные объединения и подборки от сопряжённых компьютеров — с переходом к конкретным объектам в один клик.</span></div>`;

  dr.innerHTML = `
    <div class="lh-top">
      <div>
        <b>История действий по сети</b>
        <span class="meta">${LAN_HIST_ITEMS.length ? `${LAN_HIST_ITEMS.length} ${plural(LAN_HIST_ITEMS.length, "событие", "события", "событий")} · клик открывает объекты` : "Входящие действия партнёров"}</span>
      </div>
      <div class="lh-top-acts">
        ${LAN_HIST_ITEMS.length ? `<button type="button" class="link sm" id="btnLanHistClear" title="Очистить историю сети">Очистить</button>` : ""}
        <button type="button" class="modal-x lh-close" id="lanDrawerClose" title="Закрыть панель (Esc)">✕</button>
      </div>
    </div>
    <div class="lh-list" id="lanHistList">${listHtml}</div>`;

  $("#lanDrawerClose").onclick = closeLanDrawer;
  const clrBtn = $("#btnLanHistClear");
  if (clrBtn) {
    clrBtn.onclick = async () => {
      await post("/api/lan/history/clear", {});
      LAN_HIST_ITEMS = [];
      LAN_SUM.history_unread = 0;
      renderLanDrawerBody();
      toast("ok", "История сети очищена", "");
    };
  }

  const byId = new Map(LAN_HIST_ITEMS.map(x => [String(x.id), x]));
  dr.querySelectorAll("[data-lh-accept]").forEach(b => b.onclick = async e => {
    e.stopPropagation();
    const rid = b.dataset.lhAccept;
    closeLanDrawer();
    await openMarksOfferById(rid);
  });
  dr.querySelectorAll("[data-lh-modal]").forEach(b => b.onclick = e => {
    e.stopPropagation();
    const oid = b.dataset.lhModal;
    closeLanDrawer();
    openObject(oid);
  });
  dr.querySelectorAll(".lh-ext").forEach(a => a.onclick = e => e.stopPropagation());
  dr.querySelectorAll("[data-lh-cat]").forEach(b => b.onclick = e => {
    e.stopPropagation();
    const it = byId.get(String(b.dataset.lhId));
    if (it) navigateFromHistoryItem(it, { cat: b.dataset.lhCat });
  });
  dr.querySelectorAll("[data-lh-obj]").forEach(row => row.onclick = e => {
    if (e.target.closest("button, a")) return;
    e.stopPropagation();
    const it = byId.get(String(row.dataset.lhId));
    if (it) navigateFromHistoryItem(it, { singleKey: row.dataset.lhObj });
  });
  dr.querySelectorAll("[data-lh-go]").forEach(head => head.onclick = () => {
    const it = byId.get(String(head.dataset.lhGo));
    if (it) navigateFromHistoryItem(it);
  });
}

async function navigateFromHistoryItem(it, { cat = null, singleKey = null } = {}) {
  if (!it) return;
  let pairs = [];
  let label = `${it.peer_name || "Партнёр"} · ${it.title || "Событие сети"}`;

  if (singleKey && singleKey.includes(":")) {
    const [s, sid] = singleKey.split(":", 2);
    pairs = [[s, sid]];
  } else if (cat && it.cats && Array.isArray(it.cats[cat]) && it.cats[cat].length) {
    pairs = it.cats[cat];
    label = `${it.peer_name || "Партнёр"} · ${MARK_SHORT[cat] || cat}`;
  } else if (Array.isArray(it.keys) && it.keys.length) {
    pairs = it.keys;
  }

  if (!pairs.length) {
    if (it.pending_inbox && it.req_id) {
      closeLanDrawer();
      await openMarksOfferById(it.req_id);
      return;
    }
    if (it.batch_id) {
      closeLanDrawer();
      IMP_FILTER = "all";
      setView("imports");
      openImportBatch(it.batch_id);
      return;
    }
    if (it.kind === "db_applied") {
      closeLanDrawer();
      setView("changes");
      return;
    }
    return;
  }

  const keySet = new Set(pairs.map(p => `${p[0]}:${p[1]}`));
  let matched = OBJS.filter(o => o.items.some(i => keySet.has(`${i.source}:${i.source_id}`)));

  // Если карточка одна и её ещё нет в локальной базе — пробуем сразу догрузить её у онлайн-партнёра
  if (!matched.length && (singleKey || pairs.length === 1) && it.peer_id) {
    try {
      await post("/api/lan/spotlight/import", {
        from_device_id: it.peer_id,
        source: pairs[0][0],
        source_id: String(pairs[0][1]),
      });
      await loadData();
      matched = OBJS.filter(o => o.items.some(i => keySet.has(`${i.source}:${i.source_id}`)));
    } catch (e) { /* партнёр не в сети или предложение ожидает приёма */ }
  }

  if (!matched.length && it.pending_inbox && it.req_id) {
    closeLanDrawer();
    await openMarksOfferById(it.req_id);
    return;
  }

  if (!matched.length) {
    toast("warn", "Карточка пока не в базе", "Примите входящий пакет или дождитесь появления партнёра в сети");
    return;
  }

  closeLanDrawer();
  if (matched.length === 1 && (singleKey || (!cat && _countDistinctObjectsForKeys(pairs) === 1))) {
    const targetObj = matched[0];
    if (!matchObject(targetObj, readFilters()) || ($("#fArea") && $("#fArea").checked)) {
      EVENT_FOCUS = {
        title: label,
        keySet: new Set(targetObj.items.map(i => `${i.source}:${i.source_id}`)),
      };
    } else {
      EVENT_FOCUS = null;
    }
    jumpToSpotlightCard(targetObj.id, it.peer_name || "Партнёр");
    return;
  }

  EVENT_FOCUS = { title: label, keySet };
  setView("cards");
}

function spotBrief(s) {
  if (!s) return "";
  return [objTitle(s, { includePrice: true }), s.address].filter(Boolean).join(", ");
}

function findObjectByMemberKeys(memberKeys) {
  if (!Array.isArray(memberKeys) || !memberKeys.length) return null;
  const set = new Set(memberKeys.map(k => `${k[0]}:${k[1]}`));
  return OBJS.find(o => o.items.some(i => set.has(`${i.source}:${i.source_id}`))) || null;
}

function clearSpotlight() {
  if (!SPOTLIGHT) return;
  const oldId = SPOTLIGHT.id;
  SPOTLIGHT = null;
  CARD_DOM.delete(oldId);
  $$(".spotlighted").forEach(el => el.classList.remove("spotlighted"));
  $$(".spot-note, .spot-tbl-tag").forEach(el => el.remove());
}

function jumpToSpotlightCard(id, fromName) {
  SPOTLIGHT = { id, from: fromName || "Партнёр" };
  CARD_DOM.delete(id);
  setView("cards");
  setTimeout(() => {
    const el = document.querySelector(`#cardsList .card[data-id="${CSS.escape(id)}"]`);
    if (el) {
      el.scrollIntoView({ block: "center", behavior: "smooth" });
      el.classList.add("spot-pulse");
      setTimeout(() => el.classList.remove("spot-pulse"), 2400);
    }
    highlight(id, true);
  }, 90);
}

async function importAndShowSpotlight(ev) {
  const mk = (ev.member_keys || [])[0];
  if (!mk) return toast("warn", "Не удалось загрузить", "Не переданы ключи объявления");
  try {
    const r = await post("/api/lan/spotlight/import", {
      from_device_id: ev.from_device_id,
      source: mk[0],
      source_id: mk[1],
    });
    await loadData();
    const o = findObjectByMemberKeys(r.member_keys || ev.member_keys) || OBJS.find(x => x.id === r.object_id);
    if (o) {
      jumpToSpotlightCard(o.id, ev.from_device_name);
      toast("ok", "Карточка импортирована", objBrief(o));
    } else {
      toast("warn", "Карточка импортирована", "Откройте вкладку «Импорт» для просмотра");
    }
  } catch (e) {
    toast("warn", "Не удалось импортировать карточку", e.message || String(e));
  }
}

function handleSpotlightEvent(ev) {
  const o = findObjectByMemberKeys(ev.member_keys);
  if (!o) {
    const text = spotBrief(ev.summary) || "объявление";
    toast("ok", `👁 ${ev.from_device_name} показывает квартиру`, `${text} — пока нет в вашей базе`, {
      label: "Импортировать и показать",
      fn: () => importAndShowSpotlight(ev),
    });
    return;
  }
  const prevId = SPOTLIGHT ? SPOTLIGHT.id : null;
  SPOTLIGHT = { id: o.id, from: ev.from_device_name || "Партнёр" };
  if (prevId) CARD_DOM.delete(prevId);
  CARD_DOM.delete(o.id);

  if (view === "cards") {
    render();
    setTimeout(() => {
      const el = document.querySelector(`#cardsList .card[data-id="${CSS.escape(o.id)}"]`);
      if (el) {
        el.scrollIntoView({ block: "center", behavior: "smooth" });
        el.classList.add("spot-pulse");
        setTimeout(() => el.classList.remove("spot-pulse"), 2400);
      }
      highlight(o.id, true);
    }, 60);
    return;
  }
  if (view === "changes") {
    const tile = document.querySelector(`#view-changes .ch-tile[data-id="${CSS.escape(o.id)}"]`);
    if (tile) {
      paintChanges();
      setTimeout(() => {
        const el = document.querySelector(`#view-changes .ch-tile[data-id="${CSS.escape(o.id)}"]`);
        if (el) {
          el.scrollIntoView({ block: "center", behavior: "smooth" });
          el.classList.add("spot-pulse");
          setTimeout(() => el.classList.remove("spot-pulse"), 2400);
        }
      }, 60);
    } else {
      toast("ok", `👁 ${SPOTLIGHT.from} показывает квартиру`, objBrief(o), {
        label: "Показать в Подборке",
        fn: () => jumpToSpotlightCard(o.id, SPOTLIGHT.from),
      });
    }
    return;
  }
  if (view === "table") {
    render();
    const tr = document.querySelector(`#view-table tbody tr[data-id="${CSS.escape(o.id)}"]`);
    if (tr) {
      tr.scrollIntoView({ block: "center", behavior: "smooth" });
      tr.classList.add("spot-pulse");
      setTimeout(() => tr.classList.remove("spot-pulse"), 2400);
    } else {
      toast("ok", `👁 ${SPOTLIGHT.from} показывает квартиру`, objBrief(o), {
        label: "Показать в Подборке",
        fn: () => jumpToSpotlightCard(o.id, SPOTLIGHT.from),
      });
    }
    return;
  }
  if (view === "map") {
    const mk = MAIN && MAIN.markers && MAIN.markers[o.id];
    if (mk && MAIN.map) {
      MAIN.map.flyTo(mk.getLatLng(), Math.max(MAIN.map.getZoom(), 16), { duration: 0.6 });
      mk.openPopup();
      toast("ok", `👁 ${SPOTLIGHT.from} показывает на карте`, objBrief(o));
    } else {
      toast("ok", `👁 ${SPOTLIGHT.from} показывает квартиру`, objBrief(o), {
        label: "Показать в Подборке",
        fn: () => jumpToSpotlightCard(o.id, SPOTLIGHT.from),
      });
    }
    return;
  }
  toast("ok", `👁 ${SPOTLIGHT.from} показывает квартиру`, objBrief(o), {
    label: "Показать",
    fn: () => jumpToSpotlightCard(o.id, SPOTLIGHT.from),
  });
}

function handleLiveFavEvent(ev) {
  const title = ev.on
    ? `♥ ${ev.from_device_name}: добавлено в Избранное`
    : `${ev.from_device_name}: убрано из Избранного`;
  toast("ok", title, spotBrief(ev.summary) || "Квартира", {
    label: "Принять",
    fn: async () => {
      try {
        await post("/api/lan/live/favorite/apply", {
          from_device_id: ev.from_device_id,
          keys: ev.keys,
          on: !!ev.on,
        });
        await loadData();
        toast("ok", "Избранное обновлено", spotBrief(ev.summary));
      } catch (e) {
        toast("warn", "Не удалось применить", e.message || String(e));
      }
    },
  });
}

async function spotlightObject(objectId) {
  if (!objectId) return;
  let st;
  try {
    st = await api("/api/lan/status");
    syncLanIndicators(st);
  } catch (e) {
    return toast("warn", "Сеть (LAN) недоступна", e.message || String(e));
  }
  const online = (st.peers || []).filter(p => p.online);
  if (!online.length) return toast("warn", "Нет устройств в сети", "Подключите и выведите в онлайн хотя бы одного партнёра");
  if (online.length === 1) {
    try {
      await post("/api/lan/spotlight", { object_id: objectId, peer_ids: [online[0].device_id] });
      toast("ok", "Подсвечено партнёру", `Показано на экране «${online[0].name}»`);
    } catch (e) {
      toast("warn", "Не удалось подсветить", e.message || String(e));
    }
    return;
  }
  openSpotlightPickModal(objectId, online);
}

function openSpotlightPickModal(objectId, onlinePeers) {
  stopLanTimers();
  $("#modalBody").innerHTML = `<div class="confirm exp-choice">
    <h3>Кому подсветить квартиру?</h3>
    <p>На выбранном устройстве карточка прокрутится в центр экрана и выделится рамкой.</p>
    <div class="imp-mode-list" style="margin-bottom:12px">
      <button type="button" class="btn-pri" id="spotSendAll">${ICON.spot}Всем онлайн (${onlinePeers.length})</button>
      ${onlinePeers.map(p => `<button type="button" class="btn-sec spot-pick-one" data-pid="${esc(p.device_id)}">${esc(p.name)} (${esc(p.ip)})</button>`).join("")}
    </div>
    <div class="confirm-acts"><button type="button" class="btn-sec" data-c="no">Отмена</button></div>
  </div>`;
  $("#modal").classList.remove("hidden");
  $('#modalBody [data-c="no"]').onclick = closeModal;
  const sendTo = async ids => {
    try {
      const r = await post("/api/lan/spotlight", { object_id: objectId, peer_ids: ids });
      closeModal();
      const names = (r.sent_to || []).map(x => x.name).join(", ");
      toast("ok", "Подсвечено партнёру", names || "Отправлено");
    } catch (e) {
      toast("warn", "Не удалось подсветить", e.message || String(e));
    }
  };
  $("#spotSendAll").onclick = () => sendTo(onlinePeers.map(p => p.device_id));
  $$("#modalBody .spot-pick-one").forEach(b => b.onclick = () => sendTo([b.dataset.pid]));
}

async function sendCardToPeersFlow(objectId) {
  let st;
  try {
    st = await api("/api/lan/status");
    syncLanIndicators(st);
  } catch (e) {
    return toast("warn", "Сеть (LAN) недоступна", e.message || String(e));
  }
  const online = (st.peers || []).filter(p => p.online);
  if (!online.length) return toast("warn", "Нет устройств в сети", "Для отправки откройте окно LAN");
  if (online.length === 1) {
    try {
      const r = await post("/api/lan/send/cards", { peer_ids: [online[0].device_id], object_ids: [objectId] });
      if (!r.ok) throw new Error((r.results?.[0]?.error) || "получатель не ответил");
      toast("ok", "Карточка отправлена", `Получатель: ${online[0].name}`);
    } catch (e) {
      toast("warn", "Не удалось отправить", e.message || String(e));
    }
    return;
  }
  stopLanTimers();
  $("#modalBody").innerHTML = `<div class="confirm exp-choice">
    <h3>Отправить карточку партнёру</h3>
    <div class="imp-mode-list" style="margin-bottom:12px">
      <button type="button" class="btn-pri" id="cardSendAll">${ICON.share}Всем онлайн (${online.length})</button>
      ${online.map(p => `<button type="button" class="btn-sec card-pick-one" data-pid="${esc(p.device_id)}">${esc(p.name)}</button>`).join("")}
    </div>
    <div class="confirm-acts"><button type="button" class="btn-sec" data-c="no">Отмена</button></div>
  </div>`;
  $("#modal").classList.remove("hidden");
  $('#modalBody [data-c="no"]').onclick = closeModal;
  const sendTo = async ids => {
    try {
      const r = await post("/api/lan/send/cards", { peer_ids: ids, object_ids: [objectId] });
      if (!r.ok) throw new Error("ошибка доставки");
      closeModal();
      toast("ok", "Карточка отправлена по LAN", `${(r.results || []).filter(x => x.ok).map(x => x.name).join(", ")}`);
    } catch (e) {
      toast("warn", "Ошибка отправки", e.message || String(e));
    }
  };
  $("#cardSendAll").onclick = () => sendTo(online.map(p => p.device_id));
  $$("#modalBody .card-pick-one").forEach(b => b.onclick = () => sendTo([b.dataset.pid]));
}

async function pullDbFromPeer(peerId, peerName) {
  toast("ok", "Запрашиваю свежую базу…", `Ожидаю снимок от «${peerName || "устройства"}»`);
  try {
    const r = await post("/api/lan/pull/db", { peer_id: peerId });
    const st = await api("/api/lan/status").catch(() => null);
    if (st) syncLanIndicators(st);
    if (r.item) openLanAcceptModal(r.item);
    else openLanModal(st);
  } catch (e) {
    toast("warn", "Не удалось забрать базу", e.message || String(e));
  }
}

const MARK_DEFS = [
  ["likes", "♥ Лайки (Избранное)", "квартиры, отмеченные сердечком"],
  ["dislikes", "👎 Дизлайки (Скрытые)", "квартиры, скрытые из подборки"],
  ["notes", "✎ Заметки", "личные и импортированные заметки к объектам"],
  ["merges", "🔗 Ручные объединения в дубли", "карточки, объединённые вручную в один объект"],
];
const MARK_SHORT = { likes: "♥ лайки", dislikes: "👎 дизлайки", notes: "✎ заметки", merges: "🔗 дубли" };

function marksSummaryText(items, counts) {
  const sel = Array.isArray(items) && items.length ? items : Object.keys(MARK_SHORT);
  const c = counts || {};
  return sel
    .filter(k => MARK_SHORT[k])
    .map(k => `${MARK_SHORT[k]}${c[k] != null ? ` (${fmt(c[k])})` : ""}`)
    .join(", ");
}

async function openMarksOfferById(reqId) {
  try {
    const st = await api("/api/lan/status");
    syncLanIndicators(st);
    const req = (st.inbox || []).find(x => x.req_id === reqId);
    if (req) openLanAcceptModal(req);
    else openLanModal(st);
  } catch (e) {
    toast("warn", "Не удалось открыть запрос", e.message || String(e));
  }
}

async function openLanMarksModal(initialPeerId = null, initialTab = "pull") {
  stopLanTimers();
  let st;
  try {
    st = await api("/api/lan/status?refresh=true");
    syncLanIndicators(st);
  } catch (e) {
    toast("warn", "Сеть (LAN) недоступна", e.message || String(e));
    return;
  }
  if (!st.enabled || !st.peers.length) {
    openLanModal(st);
    toast("warn", "Нет сопряжённых устройств", !st.enabled
      ? "Сначала включите локальную сеть и подключите второе устройство по PIN"
      : "Подключите второе устройство по PIN, чтобы запрашивать и отправлять отметки");
    return;
  }

  let curTab = initialTab === "push" ? "push" : "pull";
  const onlinePeer = st.peers.find(p => p.online) || st.peers[0];
  let curPeerId = (initialPeerId && st.peers.some(p => p.device_id === initialPeerId)) ? initialPeerId : onlinePeer.device_id;
  let checkedSet = new Set(["likes", "dislikes", "notes", "merges"]);
  let applyMode = "merge";
  let localMarks = st.local_marks || { likes: 0, dislikes: 0, notes: 0, merges: 0 };
  let remoteMarksByPeer = {};
  for (const p of st.peers) {
    if (p.marks_counts) remoteMarksByPeer[p.device_id] = p.marks_counts;
  }
  let loadingRemote = false;

  const fetchPeerCounts = async (pid) => {
    if (!pid) return;
    loadingRemote = true;
    paint();
    try {
      const info = await api(`/api/lan/marks/info?peer_id=${encodeURIComponent(pid)}`);
      if (info.local) localMarks = info.local;
      if (info.remote) remoteMarksByPeer[pid] = info.remote;
    } catch (e) { /* используем кэш пира при наличии */ }
    loadingRemote = false;
    if (!$("#modal")?.classList.contains("hidden") && $("#lanMarksWin")) paint();
  };

  function paint() {
    const peer = st.peers.find(p => p.device_id === curPeerId) || st.peers[0];
    const rem = remoteMarksByPeer[curPeerId] || null;
    const isPull = curTab === "pull";
    const peerOpts = st.peers.map(p =>
      `<option value="${esc(p.device_id)}" ${p.device_id === curPeerId ? "selected" : ""}>${esc(p.name)} (${p.online ? "онлайн" : "не в сети"} · ${esc(p.ip)}:${p.port})</option>`
    ).join("");

    const rowsHtml = MARK_DEFS.map(([k, title, sub]) => {
      const myN = localMarks?.[k] ?? 0;
      const remTxt = rem ? `у партнёра: <b>${fmt(rem[k] ?? 0)}</b>` : (loadingRemote ? "у партнёра: <i>запрос…</i>" : "у партнёра: —");
      const cntBadge = isPull
        ? `<span class="lm-counts">${remTxt} · у вас: <b>${fmt(myN)}</b></span>`
        : `<span class="lm-counts">у вас: <b>${fmt(myN)}</b></span>`;
      return `<label class="lm-item">
        <input type="checkbox" class="lm-chk" data-mk="${k}" id="lmChk_${k}" ${checkedSet.has(k) ? "checked" : ""}>
        <span class="lm-item-body"><b>${title}</b><i>${sub}</i></span>
        ${cntBadge}
      </label>`;
    }).join("");

    $("#modalBody").innerHTML = `<div class="lan-marks-win" id="lanMarksWin">
      <div class="lan-head">
        <div><h3>Импорт и экспорт отметок и дублей по сети</h3><div class="meta">Обмен лайками, дизлайками, заметками и ручными объединениями карточек</div></div>
        <button type="button" class="btn-sec sm" id="btnLmBackLan">Все устройства</button>
      </div>

      <div class="seg lm-tabs">
        <label><input type="radio" name="lmTab" id="lmTabPull" value="pull" ${isPull ? "checked" : ""}><span>⬇ Запросить у партнёра (Импорт)</span></label>
        <label><input type="radio" name="lmTab" id="lmTabPush" value="push" ${!isPull ? "checked" : ""}><span>⬆ Отправить партнёру (Экспорт)</span></label>
      </div>

      <div class="lm-hint">${isPull
        ? "Выбранные пункты скачаются с сопряжённого компьютера напрямую к вам, <b>не беспокоя партнёра никакими уведомлениями</b>."
        : "На экране партнёра появится <b>уведомление с перечнем предлагаемых пунктов</b>, и он сам выберет — добавить их к своим или перезаписать."}</div>

      <div class="lm-peer-row">
        <label><span>Сопряжённое устройство</span><select id="lmPeerSel">${peerOpts}</select></label>
      </div>

      <div class="imp-prev-sec">
        <div class="lm-sec-head">
          <div class="imp-prev-lbl">${isPull ? "Что запросить у партнёра:" : "Что отправить партнёру:"}</div>
          <div class="rp-tools">
            <button type="button" class="chip" id="lmSelectAll">Выбрать все</button>
            <button type="button" class="chip" id="lmSelectNone">Снять все</button>
          </div>
        </div>
        <div class="lm-items">${rowsHtml}</div>
      </div>

      ${isPull ? `<div class="imp-prev-sec">
        <div class="imp-prev-lbl">Как применить полученные данные у вас:</div>
        <div class="imp-mode-list">
          <label class="imp-mode-opt"><input type="radio" name="lmApplyMode" value="merge" ${applyMode === "merge" ? "checked" : ""}>
            <span><b>Добавить к моим</b><i>Ваши текущие лайки, дизлайки, заметки и ручные объединения не заменяются — данные партнёра добавляются к ним</i></span></label>
          <label class="imp-mode-opt"><input type="radio" name="lmApplyMode" value="replace" ${applyMode === "replace" ? "checked" : ""}>
            <span><b>Перезаписать поверх моих</b><i>Сохранит резервную копию базы и заменит выбранные галочками пункты данными партнёра</i></span></label>
        </div>
      </div>` : ""}

      <div class="confirm-acts">
        <button type="button" class="btn-sec" id="btnLmCancel">Отмена</button>
        <button type="button" class="btn-pri" id="btnLanMarksGo" ${checkedSet.size ? "" : "disabled"}>${isPull ? `⬇ Запросить у «${esc(peer.name)}»` : `⬆ Отправить на «${esc(peer.name)}»`}</button>
      </div>
    </div>`;
    $("#modal").classList.remove("hidden");

    $("#btnLmBackLan").onclick = () => openLanModal();
    $("#btnLmCancel").onclick = closeModal;
    $$('#lanMarksWin input[name="lmTab"]').forEach(r => r.onchange = () => {
      curTab = r.value;
      paint();
    });
    $("#lmPeerSel").onchange = e => {
      curPeerId = e.target.value;
      fetchPeerCounts(curPeerId);
    };
    $$("#lanMarksWin .lm-chk").forEach(chk => chk.onchange = () => {
      if (chk.checked) checkedSet.add(chk.dataset.mk);
      else checkedSet.delete(chk.dataset.mk);
      const goBtn = $("#btnLanMarksGo");
      if (goBtn) goBtn.disabled = !checkedSet.size;
    });
    $("#lmSelectAll").onclick = () => {
      MARK_DEFS.forEach(([k]) => checkedSet.add(k));
      paint();
    };
    $("#lmSelectNone").onclick = () => {
      checkedSet.clear();
      paint();
    };
    $$('#lanMarksWin input[name="lmApplyMode"]').forEach(r => r.onchange = () => {
      applyMode = r.value;
    });

    $("#btnLanMarksGo").onclick = async () => {
      const items = MARK_DEFS.map(([k]) => k).filter(k => checkedSet.has(k));
      if (!items.length) return toast("warn", "Ничего не выбрано", "Отметьте хотя бы один пункт");
      const goBtn = $("#btnLanMarksGo");
      goBtn.disabled = true;
      goBtn.textContent = isPull ? "Загружаю…" : "Отправляю…";
      try {
        if (isPull) {
          const r = await post("/api/lan/pull/marks", { peer_id: curPeerId, items, mode: applyMode });
          closeModal();
          await loadData();
          if (view === "settings") renderSettings();
          toast("ok", `Данные получены от «${r.from_device_name || peer.name}»`,
            `${applyMode === "replace" ? "Перезаписано" : "Добавлено к вашим"}: ${marksSummaryText(r.items, r.counts)}`);
        } else {
          const r = await post("/api/lan/send/marks", { peer_ids: [curPeerId], items });
          closeModal();
          toast("ok", `Предложение отправлено на «${peer.name}»`,
            `Отправлено: ${marksSummaryText(r.items, r.counts)}. У партнёра открылось уведомление с выбором режима.`);
        }
      } catch (e) {
        toast("warn", isPull ? "Не удалось запросить данные" : "Не удалось отправить данные", e.message || String(e));
        goBtn.disabled = false;
        goBtn.textContent = isPull ? `⬇ Запросить у «${peer.name}»` : `⬆ Отправить на «${peer.name}»`;
      }
    };
  }

  paint();
  fetchPeerCounts(curPeerId);
}

function lanReqKindTitle(req) {
  if (req.kind === "session_share") return `Сессия «${req.session_name || "Новая сессия"}» (${req.region_summary || ""})`;
  if (req.kind === "marks") return `Отметки и дубли (${marksSummaryText(req.items, req.counts)})`;
  if (req.kind === "favorites") return `Избранное (${req.summary?.total || 0} карт.)`;
  if (req.kind === "db") return `Полная база (${fmt(req.sender_counts?.listings || 0)} объявл.)`;
  return `Подборка карточек (${req.summary?.total || 0} шт.)`;
}

function renderLanInboxHtml(inbox, compact = false) {
  if (!inbox || !inbox.length) {
    return compact ? "" : `<div class="meta lan-empty">Входящих запросов пока нет</div>`;
  }
  return `<div class="${compact ? "lan-inbox-panel panel" : "lan-inbox-list"}">
    ${compact ? `<div class="lan-inbox-hdr"><b>Входящие по локальной сети (${inbox.length})</b><span class="meta">Подтвердите приём, чтобы добавить данные на это устройство</span></div>` : ""}
    ${inbox.map(req => {
      const sub = req.kind === "session_share"
        ? `регион: ${req.region_summary || "—"} · объявл. ${fmt(req.counts?.listings || 0)} · фото ${fmt(req.images_received || req.counts?.images || 0)}`
        : req.kind === "db"
          ? `объявл. ${fmt(req.sender_counts?.listings || 0)} · фото ${fmt(req.images_received || 0)} догружено / ${fmt(req.images_total || 0)} всего`
          : req.kind === "marks"
            ? `предлагают принять: ${marksSummaryText(req.items, req.counts)}`
            : `новых ${req.summary?.new || 0} · в базе ${req.summary?.matched || 0} · дублей ${req.summary?.duplicate || 0}${req.summary?.stale ? ` · неактуальных ${req.summary.stale}` : ""}`;
      return `<div class="lan-inbox-row" data-req="${esc(req.req_id)}">
        <div class="lan-inbox-info">
          <b>${esc(lanReqKindTitle(req))}</b>
          <span>От: <b>${esc(req.from_device_name || "Устройство")}</b> · ${dtt(req.received_at)} · ${esc(sub)}</span>
        </div>
        <div class="lan-inbox-acts">
          <button type="button" class="btn-pri sm lan-inbox-accept" data-req="${esc(req.req_id)}">Принять…</button>
          <button type="button" class="btn-sec sm lan-inbox-reject" data-req="${esc(req.req_id)}">Отклонить</button>
        </div>
      </div>`;
    }).join("")}
  </div>`;
}

function bindLanInboxEvents(root, inboxList, afterChange, inLanModal = false) {
  if (!root || !Array.isArray(inboxList)) return;
  const byId = new Map(inboxList.map(r => [r.req_id, r]));
  root.querySelectorAll(".lan-inbox-accept").forEach(b => b.onclick = () => {
    const req = byId.get(b.dataset.req);
    if (req) openLanAcceptModal(req, afterChange, inLanModal);
  });
  root.querySelectorAll(".lan-inbox-reject").forEach(b => b.onclick = async () => {
    b.disabled = true;
    try {
      await post(`/api/lan/inbox/${encodeURIComponent(b.dataset.req)}/reject`);
      toast("ok", "Запрос отклонён", "Входящие данные удалены из очереди");
      if (typeof afterChange === "function") await afterChange();
    } catch (e) {
      toast("warn", "Не удалось отклонить", e.message || String(e));
      b.disabled = false;
    }
  });
}

function openLanAcceptModal(req, afterDone, inLanModal = false) {
  const fromLine = `<div class="imp-prev-from"><span>Отправитель: <b>${esc(req.from_device_name || "Устройство")}</b></span><span>Получено: <b>${dtt(req.received_at)}</b></span></div>`;
  if (req.kind === "session_share") {
    const inc = req.included || {}, cnt = req.counts || {};
    const opt = (k, lbl, val, extra = "") => `<label class="lm-item"><input type="checkbox" class="lan-ss-opt" data-sk="${k}" ${inc[k] ? "checked" : "disabled"}><span class="lm-item-body"><b>${lbl}</b>${extra ? `<i>${extra}</i>` : ""}</span><span class="lm-counts">${inc[k] ? `<b>${fmt(val ?? 0)}</b>` : "не передано"}</span></label>`;
    $("#modalBody").innerHTML = `<div class="imp-preview lan-accept" id="lanAcceptSessWin">
      <h3>Принять сессию «${esc(req.session_name || "Новая сессия")}»</h3>
      ${fromLine}
      <div class="meta" style="margin:6px 0 8px">Регион: <b>${esc(req.region_summary || "—")}</b>. Настройки города, границ A/B/C, фильтров и сайтов принимаются всегда.</div>
      <div class="lm-items">
        ${opt("db", "База объявлений", cnt.listings, "История цен и объекты")}
        ${opt("images", "Фотографии", req.images_received || cnt.images)}
        ${opt("likes", "♥ Лайки (Избранное)", cnt.likes)}
        ${opt("dislikes", "👎 Дизлайки (Скрытые)", cnt.dislikes)}
        ${opt("notes", "✎ Заметки", cnt.notes)}
        ${opt("merges", "🔗 Ручные объединения", cnt.merges)}
      </div>
      <label class="imp-prev-chk" style="margin-top:8px"><input type="checkbox" id="lanSsSwitch" checked><span>Переключиться на эту сессию сразу после принятия</span></label>
      <div class="confirm-acts">
        <button type="button" class="btn-sec" data-c="no">Отмена</button>
        <button type="button" class="btn-sec danger" id="btnLanSsReject">Отклонить</button>
        <button type="button" class="btn-pri" id="btnLanSsGo">${ICON.ok}Принять сессию</button>
      </div>
    </div>`;
    $("#modal").classList.remove("hidden");
    $('#modalBody [data-c="no"]').onclick = () => (inLanModal && afterDone ? afterDone() : closeModal());
    $("#btnLanSsReject").onclick = async () => {
      try {
        await post(`/api/lan/inbox/${encodeURIComponent(req.req_id)}/reject`);
        closeModal();
        toast("ok", "Сессия отклонена", "Пакет удалён из очереди");
        if (typeof afterDone === "function") await afterDone();
      } catch (e) { toast("warn", "Не удалось отклонить", e.message); }
    };
    $("#btnLanSsGo").onclick = async () => {
      const btn = $("#btnLanSsGo"); btn.disabled = true; btn.textContent = "Принимаю…";
      const opts = { switch: !!$("#lanSsSwitch").checked };
      $$("#lanAcceptSessWin .lan-ss-opt").forEach(c => { opts[`include_${c.dataset.sk}`] = !!c.checked; });
      try {
        const r = await post(`/api/lan/inbox/${encodeURIComponent(req.req_id)}/accept`, opts);
        closeModal();
        if (r.switched) await afterSessionChanged();
        else await loadSessions();
        toast("ok", `Сессия «${r.session_name}» принята`, `Объявлений: ${fmt(r.listings || 0)}, фото: ${fmt(r.images_copied || 0)}`);
      } catch (e) { toast("warn", "Не удалось принять сессию", e.message); btn.disabled = false; btn.textContent = "Принять сессию"; }
    };
    return;
  }
  if (req.kind === "cards") {
    const p = req.preview || {};
    const stat = (val, lbl, cls = "") => `<div class="imp-ps ${cls}"><b>${fmt(val)}</b><span>${lbl}</span></div>`;
    $("#modalBody").innerHTML = `<div class="imp-preview lan-accept">
      <h3>Принять карточки по локальной сети</h3>
      ${fromLine}
      <div class="imp-prev-stats">
        ${stat(p.total_cards || req.summary?.total || 0, "карточек")}
        ${stat(p.new_cards || 0, "новых", p.new_cards ? "good" : "")}
        ${stat(p.matched_cards || 0, "совпало с базой")}
        ${stat(p.duplicate_cards || 0, "дублей")}
        ${stat(p.stale_cards || 0, "неактуально", p.stale_cards ? "bad" : "")}
        ${stat(p.updated_notes || 0, "заметок")}
      </div>
      ${p.all_duplicates ? `<div class="imp-prev-dup">Все карточки уже были в базе без новых изменений — пустая партия не создастся.</div>` : ""}
      <div class="imp-prev-sec">
        <div class="imp-prev-lbl">Как поступить с Избранным (♥) для актуальных карточек:</div>
        <div class="imp-mode-list">
          ${IMP_LIKE_MODES.map(([val, title, sub], idx) => `<label class="imp-mode-opt">
            <input type="radio" name="lanLikesMode" value="${val}" ${val === "preserve" ? "checked" : idx === 0 && !IMP_LIKE_MODES.some(m => m[0] === "preserve") ? "checked" : ""}>
            <span><b>${title}</b><i>${sub}</i></span></label>`).join("")}
        </div>
      </div>
      <label class="imp-prev-chk"><input type="checkbox" id="lanKeepManual" checked><span>Сохранять ручные объединения отправителя</span></label>
      <div class="confirm-acts">
        <button type="button" class="btn-sec" data-c="no">Отмена</button>
        <button type="button" class="btn-pri" id="btnLanAcceptGo">${ICON.ok}Принять карточки</button>
      </div>
    </div>`;
    $("#modal").classList.remove("hidden");
    $('#modalBody [data-c="no"]').onclick = () => (inLanModal && afterDone ? afterDone() : closeModal());
    const go = $("#btnLanAcceptGo");
    go.onclick = async () => {
      const likes_mode = ($('#modalBody input[name="lanLikesMode"]:checked') || {}).value || "preserve";
      const apply_manual_merges = !!$("#lanKeepManual")?.checked;
      go.disabled = true; go.textContent = "Принимаю…";
      try {
        const r = await post(`/api/lan/inbox/${encodeURIComponent(req.req_id)}/accept`, { likes_mode, apply_manual_merges });
        closeModal();
        await loadData();
        const st = await api("/api/lan/status").catch(() => null);
        if (st) syncLanIndicators(st);
        if (r.skipped_empty) {
          toast("ok", "Новых изменений нет", r.message || "Все карточки уже были импортированы");
        } else {
          IMP_HIGHLIGHT_ID = r.batch_id; IMP_BATCH_ID = null;
          setView("imports");
          toast("ok", "Карточки приняты по LAN", `Новых ${r.new_cards}, совпало ${r.matched_cards}, неактуальных ${r.stale_cards}`,
            r.batch_id ? { label: "Открыть подборку", fn: () => { IMP_FILTER = "all"; setView("imports"); openImportBatch(r.batch_id); } } : undefined);
        }
        if (typeof afterDone === "function" && view === "imports") await afterDone(true);
      } catch (e) {
        toast("warn", "Не удалось принять карточки", e.message || String(e));
        go.disabled = false; go.textContent = "Принять карточки";
      }
    };
    return;
  }

  if (req.kind === "favorites") {
    const p = req.preview || {};
    $("#modalBody").innerHTML = `<div class="imp-preview lan-accept">
      <h3>Принять Избранное (♥) от ${esc(req.from_device_name || "устройства")}</h3>
      ${fromLine}
      <div class="imp-prev-stats">
        <div class="imp-ps"><b>${fmt(p.total_cards || req.summary?.total || 0)}</b><span>карточек</span></div>
        <div class="imp-ps good"><b>${fmt(p.new_cards || 0)}</b><span>новых</span></div>
        <div class="imp-ps bad"><b>${fmt(p.stale_cards || 0)}</b><span>неактуально</span></div>
      </div>
      <div class="imp-prev-sec">
        <div class="imp-prev-lbl">Режим обновления вашего Избранного:</div>
        <div class="imp-mode-list">
          <label class="imp-mode-opt"><input type="radio" name="lanFavMode" value="merge" checked>
            <span><b>Дополнить моё Избранное</b><i>Добавит входящие актуальные квартиры с ♥ к вашим текущим (ваши ♥ сохранятся)</i></span></label>
          <label class="imp-mode-opt"><input type="radio" name="lanFavMode" value="replace">
            <span><b>Заменить моё Избранное</b><i>Сохранит резервную копию базы, снимет текущие ♥ и поставит только актуальный список отправителя</i></span></label>
        </div>
      </div>
      <div class="confirm-acts">
        <button type="button" class="btn-sec" data-c="no">Отмена</button>
        <button type="button" class="btn-pri" id="btnLanAcceptGo">${ICON.heart}Принять Избранное</button>
      </div>
    </div>`;
    $("#modal").classList.remove("hidden");
    $('#modalBody [data-c="no"]').onclick = () => (inLanModal && afterDone ? afterDone() : closeModal());
    const go = $("#btnLanAcceptGo");
    go.onclick = async () => {
      const favorites_mode = ($('#modalBody input[name="lanFavMode"]:checked') || {}).value || "merge";
      go.disabled = true; go.textContent = "Принимаю…";
      try {
        const r = await post(`/api/lan/inbox/${encodeURIComponent(req.req_id)}/accept`, { favorites_mode });
        closeModal();
        await loadData();
        const st = await api("/api/lan/status").catch(() => null);
        if (st) syncLanIndicators(st);
        toast("ok", "Избранное обновлено по LAN", favorites_mode === "replace" ? `Заменено, в Избранном: ${r.liked}` : `Дополнено (активных в пакете: ${r.liked})`);
        if (typeof afterDone === "function" && view === "imports") await afterDone(true);
      } catch (e) {
        toast("warn", "Не удалось принять Избранное", e.message || String(e));
        go.disabled = false; go.textContent = "Принять Избранное";
      }
    };
    return;
  }

  if (req.kind === "marks") {
    const avail = new Set(Array.isArray(req.items) && req.items.length ? req.items : MARK_DEFS.map(([k]) => k));
    const incC = req.counts || {};
    const locC = req.local_marks || {};
    const offeredRows = MARK_DEFS.filter(([k]) => avail.has(k)).map(([k, title, sub]) => `
      <label class="lm-item">
        <input type="checkbox" class="lan-acc-mk" data-mk="${k}" checked>
        <span class="lm-item-body"><b>${title}</b><i>${sub}</i></span>
        <span class="lm-counts">предложено: <b>${fmt(incC[k] ?? 0)}</b> · у вас: <b>${fmt(locC[k] ?? 0)}</b></span>
      </label>`).join("");

    $("#modalBody").innerHTML = `<div class="imp-preview lan-accept" id="lanAcceptMarksWin">
      <h3>Вам предлагают обновить отметки от «${esc(req.from_device_name || "устройства")}»</h3>
      ${fromLine}
      <div class="imp-prev-sec">
        <div class="imp-prev-lbl">Что именно предлагается принять (можно отметить нужные пункты):</div>
        <div class="lm-items">${offeredRows}</div>
      </div>
      <div class="imp-prev-sec">
        <div class="imp-prev-lbl">Как применить к вашим данным:</div>
        <div class="imp-mode-list">
          <label class="imp-mode-opt"><input type="radio" name="lanMarksAcceptMode" value="merge" checked>
            <span><b>Добавить к моим</b><i>Ваши текущие лайки, дизлайки, заметки и ручные объединения не заменяются — выбранные пункты добавляются к ним</i></span></label>
          <label class="imp-mode-opt"><input type="radio" name="lanMarksAcceptMode" value="replace">
            <span><b>Перезаписать поверх моих</b><i>Сохранит резервную копию базы и заменит выбранные галочками пункты данными отправителя</i></span></label>
        </div>
      </div>
      ${req.busy && avail.has("merges") ? `<div class="lan-warn-box">${ICON.warn}<span>Сейчас идёт сбор объявлений — для применения ручных объединений дождитесь окончания (либо снимите галочку с ручных объединений).</span></div>` : ""}
      <div class="confirm-acts">
        <button type="button" class="btn-sec" data-c="no">Отмена</button>
        <button type="button" class="btn-sec danger" id="btnLanAcceptReject">Отклонить</button>
        <button type="button" class="btn-pri" id="btnLanAcceptGo">${ICON.ok}Принять выбранное</button>
      </div>
    </div>`;
    $("#modal").classList.remove("hidden");
    $('#modalBody [data-c="no"]').onclick = () => (inLanModal && afterDone ? afterDone() : closeModal());
    const go = $("#btnLanAcceptGo");
    const syncGoBtn = () => {
      const anyOn = $$("#lanAcceptMarksWin .lan-acc-mk:checked").length > 0;
      go.disabled = !anyOn;
    };
    $$("#lanAcceptMarksWin .lan-acc-mk").forEach(chk => chk.onchange = syncGoBtn);
    $("#btnLanAcceptReject").onclick = async () => {
      const rj = $("#btnLanAcceptReject");
      rj.disabled = true;
      try {
        await post(`/api/lan/inbox/${encodeURIComponent(req.req_id)}/reject`);
        closeModal();
        const st = await api("/api/lan/status").catch(() => null);
        if (st) syncLanIndicators(st);
        toast("ok", "Предложение отклонено", "Входящий пакет удалён из очереди");
        if (typeof afterDone === "function") await afterDone();
      } catch (e) {
        toast("warn", "Не удалось отклонить", e.message || String(e));
        rj.disabled = false;
      }
    };
    go.onclick = async () => {
      const items = $$("#lanAcceptMarksWin .lan-acc-mk:checked").map(c => c.dataset.mk);
      const mode = ($('#lanAcceptMarksWin input[name="lanMarksAcceptMode"]:checked') || {}).value || "merge";
      if (!items.length) return toast("warn", "Ничего не выбрано", "Отметьте хотя бы один пункт");
      go.disabled = true;
      go.textContent = "Принимаю…";
      try {
        const r = await post(`/api/lan/inbox/${encodeURIComponent(req.req_id)}/accept`, { mode, items });
        closeModal();
        await loadData();
        if (view === "settings") renderSettings();
        const st = await api("/api/lan/status").catch(() => null);
        if (st) syncLanIndicators(st);
        toast("ok", `Данные от «${req.from_device_name || "партнёра"}» применены`,
          `${mode === "replace" ? "Перезаписано" : "Добавлено к вашим"}: ${marksSummaryText(r.items, r.counts)}`);
        if (typeof afterDone === "function" && view === "imports") await afterDone(true);
      } catch (e) {
        toast("warn", "Не удалось применить данные", e.message || String(e));
        go.disabled = false;
        go.textContent = "Принять выбранное";
      }
    };
    return;
  }

  // Полная передача базы (req.kind === "db")
  const sf = req.sender_freshness || {}, lf = req.local_freshness || {};
  const cmp = req.freshness_cmp || {};
  const srcComp = Object.keys(SRC).map(s => `<tr>
    <td><i class="sdot ${s}"></i>${SRC[s]}</td>
    <td>${sf[s] ? dtt(sf[s]) : "—"}</td>
    <td>${lf[s] ? dtt(lf[s]) : "—"}</td>
  </tr>`).join("");
  $("#modalBody").innerHTML = `<div class="imp-preview lan-accept">
    <h3>Принять полную базу от ${esc(req.from_device_name || "устройства")}</h3>
    ${fromLine}
    <div class="imp-prev-stats">
      <div class="imp-ps"><b>${fmt(req.sender_counts?.listings || 0)}</b><span>объявлений во входящей</span></div>
      <div class="imp-ps"><b>${fmt(req.local_counts?.listings || 0)}</b><span>у вас сейчас</span></div>
      <div class="imp-ps good"><b>${fmt(req.images_received || 0)}</b><span>новых фото (из ${fmt(req.images_total || 0)})</span></div>
    </div>
    <table class="lan-cmp-tbl"><thead><tr><th>Сайт</th><th>Во входящей базе</th><th>В вашей базе</th></tr></thead><tbody>${srcComp}</tbody></table>
    ${cmp.is_older ? `<div class="lan-warn-box">${ICON.warn}<span>${esc(cmp.warning || "Входящая база старее вашей текущей базы.")}</span></div>` : ""}
    ${req.busy ? `<div class="lan-warn-box">${ICON.warn}<span>Сейчас идёт сбор объявлений — дождитесь окончания, чтобы принять базу.</span></div>` : ""}
    <div class="lan-keep-note">Автоматически создастся резервная копия текущей базы. Ваши <b>Избранное (♥)</b>, <b>Скрытые (👎)</b>, <b>личные и импортированные заметки</b>, <b>журнал импортов</b> и <b>подключённые устройства</b> сохранятся.</div>
    <label class="imp-prev-chk"><input type="checkbox" id="lanCopyFilters"><span>Также перенять параметры поиска и геозону отправителя</span></label>
    <div class="confirm-acts">
      <button type="button" class="btn-sec" data-c="no">Отмена</button>
      <button type="button" class="btn-pri" id="btnLanAcceptGo" ${req.busy ? "disabled" : ""}>${ICON.ok}Принять базу</button>
    </div>
  </div>`;
  $("#modal").classList.remove("hidden");
  $('#modalBody [data-c="no"]').onclick = () => (inLanModal && afterDone ? afterDone() : closeModal());
  const go = $("#btnLanAcceptGo");
  go.onclick = async () => {
    const copy_filters_zone = !!$("#lanCopyFilters")?.checked;
    go.disabled = true; go.textContent = "Применяю базу…";
    try {
      const r = await post(`/api/lan/inbox/${encodeURIComponent(req.req_id)}/accept`, { copy_filters_zone });
      closeModal();
      await loadSettings();
      await loadData();
      if (view === "settings") renderSettings();
      const st = await api("/api/lan/status").catch(() => null);
      if (st) syncLanIndicators(st);
      toast("ok", "База синхронизирована по LAN",
        `Объявлений: ${r.listings}, объектов: ${r.objects}, новых фото: ${r.images_copied}${r.filters_copied ? ", фильтры обновлены" : ""}`);
      if (typeof afterDone === "function" && view === "imports") await afterDone(true);
    } catch (e) {
      toast("warn", "Не удалось принять базу", e.message || String(e));
      go.disabled = false; go.textContent = "Принять базу";
    }
  };
}

async function openLanModal(prefetched = null) {
  stopLanTimers();
  let st = prefetched;
  if (!st) {
    try { st = await api("/api/lan/status?refresh=true"); }
    catch (e) { toast("warn", "Сеть (LAN) недоступна", e.message || String(e)); return; }
  }
  LAN_CACHE = st;
  syncLanIndicators(st);
  renderLanModalBody(st);
}

function formatPinTtl(sec) {
  const s = Math.max(0, Math.round(+sec || 0));
  if (s >= 60) {
    const m = Math.floor(s / 60), r = s % 60;
    return r ? `действует ${m} мин ${r} с` : `действует ${m} мин`;
  }
  return `действует ${s} с`;
}

let LAN_LAST_SEARCH_EMPTY = false;
let LAN_LAST_DIAG = null;

function getDiagTcpReachablePeer(peersList = []) {
  if (!LAN_LAST_DIAG) return null;
  const pairedIps = new Set((peersList || []).map(p => p.ip));
  if (LAN_LAST_DIAG.tcp_reachable_peer && LAN_LAST_DIAG.tcp_reachable_peer.ip) {
    const tp = LAN_LAST_DIAG.tcp_reachable_peer;
    if (!pairedIps.has(tp.ip)) return { ip: tp.ip, port: tp.port || 8766 };
  }
  const tcpChk = (LAN_LAST_DIAG.checks || []).find(c => c.id === "peer_tcp" && c.status === "ok");
  if (tcpChk && LAN_LAST_DIAG.peer_ip && !pairedIps.has(LAN_LAST_DIAG.peer_ip)) {
    return { ip: LAN_LAST_DIAG.peer_ip, port: LAN_LAST_DIAG.peer_port || 8766 };
  }
  return null;
}

function renderDiscoveredRowsHtml(discovered, showDiagHint = false, opts = {}) {
  const scanningSubnet = !!opts.scanningSubnet;
  const tcpPeer = opts.tcpPeer !== undefined ? opts.tcpPeer : getDiagTcpReachablePeer(LAN_CACHE?.peers || []);
  if (!discovered || !discovered.length) {
    return `<div class="meta lan-empty">
      ${scanningSubnet ? `<div class="lan-sweep-prog">Ищу по всей подсети…</div>` : ""}
      <div>Новых устройств рядом пока не найдено — нажмите «Автопоиск устройств». <b>LAN должна быть включена на обоих ПК.</b></div>
      ${tcpPeer ? `<div class="lan-tcp-ready"><span>Прямое TCP-соединение с <b>${esc(tcpPeer.ip)}:${tcpPeer.port}</b> подтверждено:</span> <button type="button" class="btn-pri sm lan-open-manual-pair" data-peer-ip="${esc(tcpPeer.ip)}" data-peer-port="${tcpPeer.port}">Подключиться по IP и PIN</button></div>` : ""}
      ${showDiagHint ? `<div class="lan-empty-diag">Устройства не видят друг друга? <button type="button" class="link sm lan-run-diag-inline">Проверить сеть (диагностика)</button></div>` : ""}
    </div>`;
  }
  return `<div class="lan-disc-list">${discovered.map(d => {
    const verTxt = d.app_version
      ? ` · v${esc(d.app_version)}`
      : (d.legacy_protocol ? ` · <span class="lan-old-ver" title="Рекомендуется обновить программу на этом компьютере до версии 1.8.1+">версия 1.7 или старше</span>` : "");
    return `<div class="lan-disc-item" data-ip="${esc(d.ip)}" data-port="${d.port}" data-dname="${esc(d.device_name)}">
    <div class="lan-disc-row">
      <div class="lan-disc-title"><span class="lan-pdot on"></span><b>${esc(d.device_name)}</b><span class="meta">${esc(d.ip)}:${d.port}${verTxt} · найдено в сети</span></div>
      <button type="button" class="btn-pri sm lan-quick-pair">Подключить</button>
    </div>
    <div class="lan-quick-box hidden">
      <div class="lan-quick-lbl">Введите 6-значный PIN с экрана «<b>${esc(d.device_name)}</b>»:</div>
      <div class="lan-quick-controls">
        <input type="text" class="lan-q-pin" placeholder="6 цифр PIN" maxlength="8" inputmode="numeric" autocomplete="off">
        <button type="button" class="btn-pri sm lan-q-go">Подключить</button>
        <button type="button" class="btn-sec sm lan-q-cancel">Отмена</button>
      </div>
    </div>
  </div>`;
  }).join("")}</div>`;
}

function renderLanDiagChecklistHtml(diag) {
  if (!diag || !Array.isArray(diag.checks)) return "";
  const iconFor = s => s === "ok" ? "✅" : (s === "warn" ? "⚠️" : "❌");
  const rows = diag.checks.map(c => {
    let actBtn = "";
    if (c.action === "enable_lan") {
      actBtn = `<button type="button" class="btn-pri sm" data-diag-act="enable_lan">Включить LAN</button>`;
    } else if (c.action === "allow_firewall") {
      actBtn = `<button type="button" class="btn-pri sm" data-diag-act="allow_firewall">Разрешить в брандмауэре</button>`;
    } else if (c.action === "allow_firewall_unblock") {
      actBtn = `<button type="button" class="btn-pri sm" data-diag-act="allow_firewall_unblock">Удалить блок и разрешить</button>`;
    } else if (c.action === "open_net_settings") {
      actBtn = `<button type="button" class="btn-sec sm" data-diag-act="open_net_settings">Открыть параметры сети</button>`;
    } else if (c.action === "pair_by_ip" && diag.peer_ip) {
      actBtn = `<button type="button" class="btn-pri sm" data-diag-act="pair_by_ip" data-peer-ip="${esc(diag.peer_ip)}" data-peer-port="${diag.peer_port || 8766}">Подключиться по IP и PIN</button>`;
    }
    return `<div class="lan-diag-row ${esc(c.status)}" data-check-id="${esc(c.id)}">
      <span class="lan-diag-ico">${iconFor(c.status)}</span>
      <div class="lan-diag-body">
        <div class="lan-diag-title">${esc(c.title)}</div>
        ${c.detail ? `<div class="lan-diag-detail">${esc(c.detail)}</div>` : ""}
        ${c.hint ? `<div class="lan-diag-hint">${esc(c.hint)}</div>` : ""}
      </div>
      ${actBtn ? `<div class="lan-diag-acts">${actBtn}</div>` : ""}
    </div>`;
  }).join("");
  return `<div class="lan-diag-panel" id="lanDiagPanel">
    <div class="lan-diag-head">
      <b>${diag.ok ? "✅ Проблем на этом компьютере не обнаружено" : "❌ Найдены причины, мешающие работе по сети"}</b>
      <span class="meta">журнал: <code>logs/lan.log</code></span>
    </div>
    <div class="lan-diag-list">${rows}</div>
  </div>`;
}

function bindDiscoveredEvents(boxEl, onPaired) {
  if (!boxEl) return;
  boxEl.querySelectorAll(".lan-quick-pair").forEach(btn => {
    btn.onclick = () => {
      boxEl.querySelectorAll(".lan-quick-box").forEach(x => x.classList.add("hidden"));
      const item = btn.closest(".lan-disc-item");
      const qb = item?.querySelector(".lan-quick-box");
      const inp = qb?.querySelector(".lan-q-pin");
      if (qb) qb.classList.remove("hidden");
      if (inp) { inp.value = ""; inp.focus(); }
    };
  });
  boxEl.querySelectorAll(".lan-q-cancel").forEach(btn => {
    btn.onclick = () => {
      const qb = btn.closest(".lan-quick-box");
      const inp = qb?.querySelector(".lan-q-pin");
      if (inp) inp.value = "";
      if (qb) qb.classList.add("hidden");
    };
  });
  boxEl.querySelectorAll(".lan-disc-item").forEach(item => {
    const go = item.querySelector(".lan-q-go");
    const inp = item.querySelector(".lan-q-pin");
    const submitQuick = async () => {
      const pinVal = (inp?.value || "").trim();
      const ip = item.dataset.ip || "";
      const port = +(item.dataset.port || 8766);
      if (!pinVal) { inp?.focus(); return; }
      go.disabled = true; go.textContent = "Подключаю…";
      try {
        const r = await post("/api/lan/pair", { ip, port, pin: pinVal });
        toast("ok", "Устройство подключено", r.name || item.dataset.dname);
        if (typeof onPaired === "function") await onPaired();
      } catch (e) {
        toast("warn", "Не удалось подключить", e.message || String(e));
        go.disabled = false; go.textContent = "Подключить";
        inp?.focus();
      }
    };
    if (go) go.onclick = submitQuick;
    if (inp) inp.onkeydown = e => {
      if (e.key === "Enter") { e.preventDefault(); submitQuick(); }
      if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); item.querySelector(".lan-q-cancel")?.click(); }
    };
  });
}

function renderLanModalBody(st) {
  stopLanTimers();
  LAN_CACHE = st;
  const ifaces = Array.isArray(st.local_interfaces) && st.local_interfaces.length
    ? st.local_interfaces
    : (st.local_ips || []).map(x => typeof x === "object" && x ? x : { ip: String(x), adapter: "LAN", prefix: 24, kind: "lan" });
  const primaryIp = ifaces.length ? ifaces[0].ip : "127.0.0.1";
  const ifacePillsHtml = ifaces.length
    ? ifaces.map(it => `<span class="lan-iface-pill" title="${esc(it.description || it.adapter || '')}"><b>${esc(it.adapter || "Сеть")}</b> · <code class="lan-addr">${esc(it.ip)}:${st.port}</code></span>`).join(" ")
    : `<code class="lan-addr">127.0.0.1:${st.port}</code>`;
  const pin = st.pin || {};
  const vpnH = st.vpn_hijack || {};
  const fw = st.firewall || {};
  const defaultDiagPeer = (LAN_LAST_DIAG && LAN_LAST_DIAG.peer_ip) || (st.peers.find(p => !p.online)?.ip) || "";

  const vpnAlertHtml = vpnH.hijacked
    ? `<div class="lan-alert-card bad" id="lanVpnWarn">
        <div class="lan-alert-body">
          <b>⛔ VPN «${esc(vpnH.vpn_adapter)}» перехватывает локальную сеть — второй компьютер недоступен</b>
          <p>Включите в VPN раздельное туннелирование: исключите <code>192.168.0.0/16</code> (и <code>10.0.0.0/8</code>, <code>172.16.0.0/12</code>) или временно отключите VPN.</p>
        </div>
      </div>`
    : "";

  const fwAlertHtml = st.enabled && fw.checked && !fw.ok
    ? `<div class="lan-alert-card warn" id="lanFwCard">
        <div class="lan-alert-body">
          <b>🛡 Брандмауэр блокирует подключения</b>
          <p>${fw.has_block_rules
            ? `Найдены блокирующие входящие правила брандмауэра для <code>pythonw.exe</code> (${esc((fw.block_rules || []).map(b => b.display_name || b.name).join(", "))}) — они перекрывают доступ.`
            : `Для <code>pythonw.exe</code> не настроены разрешающие входящие правила на порты TCP ${fw.tcp_port || st.port} и UDP ${fw.udp_port || (st.port + 1)} (профили «Частная» и «Публичная»).`}</p>
          ${fw.has_block_rules ? `<label class="lan-fw-consent"><input type="checkbox" id="chkRemoveFwBlock"><span>Удалить блокирующие правила брандмауэра для этой программы</span></label>` : ""}
        </div>
        <div class="lan-alert-acts">
          <button type="button" class="btn-pri sm" id="btnLanAllowFw">Разрешить (потребуются права администратора)</button>
        </div>
      </div>`
    : "";

  const pubNetHtml = fw.has_public_profile
    ? `<div class="lan-alert-card info" id="lanPubNetCard">
        <div class="lan-alert-body">
          <b>⚠ Сетевой профиль «Общедоступная» (${esc((fw.public_profiles || []).map(p => `«${p.name}»`).join(", "))})</b>
          <p>В общедоступной сети Windows строже блокирует входящие подключения между домашними компьютерами. Рекомендуется переключить тип профиля сети на <b>«Частная»</b>.</p>
        </div>
        <div class="lan-alert-acts">
          <button type="button" class="btn-sec sm" id="btnLanOpenNetSettings">Открыть параметры сети</button>
        </div>
      </div>`
    : "";
  const peersHtml = st.peers.length
    ? st.peers.map(p => {
        const lc = p.live_cfg || {};
        return `<div class="lan-peer" data-pid="${esc(p.device_id)}">
          <div class="lan-peer-top">
            <div class="lan-peer-main">
              <span class="lan-pdot ${p.online ? "on" : ""}" title="${p.online ? "В сети" : (p.error || "Не в сети")}"></span>
              <div class="lan-peer-meta">
                <b>${esc(p.name)}</b>${p.online ? (p.session_matches !== false ? `<span class="lan-sess-badge ok" title="Устройства работают в одной сессии">● Та же сессия</span>` : `<span class="lan-sess-badge diff" title="На устройстве открыта другая сессия">⚠ ${esc(p.session_name || "Другая сессия")}</span>`) : ""}
                <span>${esc(p.ip)}:${p.port} · ${p.online ? `онлайн${p.rtt_ms != null ? ` (${p.rtt_ms} мс)` : ""}` : "не в сети"}${p.last_db_ts ? ` · база ${dtt(p.last_db_ts)}` : ""}${p.has_newer_db ? " · <b class=\"lan-newer-tag\">есть свежее сбор!</b>" : ""}</span>
              </div>
            </div>
            <div class="lan-peer-acts">
              ${p.has_newer_db ? `<button type="button" class="btn-pri sm lan-pull-db" data-pid="${esc(p.device_id)}" data-pname="${esc(p.name)}">Забрать базу</button>` : ""}
              <button type="button" class="btn-sec sm lan-share-sess" data-pid="${esc(p.device_id)}" data-pname="${esc(p.name)}" title="Передать партнёру текущую сессию (регион, границы, фильтры + выборочно БД, фото и отметки)">🗂 Поделиться сессией…</button>
              <button type="button" class="btn-sec sm lan-pull-marks" data-pid="${esc(p.device_id)}" title="Тихо скачать к себе ♥ лайки, 👎 дизлайки, ✎ заметки и 🔗 дубли от партнёра (не беспокоя его)">⬇ Запросить отметки…</button>
              <button type="button" class="btn-sec sm lan-push-marks" data-pid="${esc(p.device_id)}" title="Предложить партнёру принять ваши ♥ лайки, 👎 дизлайки, ✎ заметки и 🔗 дубли">⬆ Отправить отметки…</button>
              <button type="button" class="btn-sec sm lan-send-db" data-pid="${esc(p.device_id)}" ${!p.online ? "title=\"Устройство не ответило на последний опрос\"" : ""}>Передать базу</button>
              <button type="button" class="btn-sec sm lan-live-btn" data-pid="${esc(p.device_id)}">Live-режим ▾</button>
              <button type="button" class="icon-btn sm lan-del-peer" data-pid="${esc(p.device_id)}" data-pname="${esc(p.name)}" title="Удалить устройство">${ICON.trash}</button>
            </div>
          </div>
          <div class="lan-live-panel hidden" data-live-pid="${esc(p.device_id)}">
            <div class="lan-live-grid">
              <label class="lan-live-chk"><input type="checkbox" data-lk="accept_spotlight" ${lc.accept_spotlight !== false ? "checked" : ""}><span>Принимать подсветку от партнёра (👁)</span></label>
              <label class="lan-live-chk"><input type="checkbox" data-lk="live_notes" ${lc.live_notes ? "checked" : ""}><span>Live-синхронизация заметок</span></label>
              <label class="lan-live-chk"><input type="checkbox" data-lk="outbox_enabled" ${lc.outbox_enabled !== false ? "checked" : ""}><span>Офлайн-очередь доставки (sync_outbox)</span></label>
              <label class="lan-live-chk"><input type="checkbox" data-lk="live_merges" ${lc.live_merges ? "checked" : ""}><span>Синхронизация ручных объединений</span></label>
              <label class="lan-live-sel"><span>Live-Избранное (отправка)</span>
                <select data-lk="fav_send">
                  <option value="off" ${lc.fav_send === "off" || !lc.fav_send ? "selected" : ""}>Выкл</option>
                  <option value="add_only" ${lc.fav_send === "add_only" ? "selected" : ""}>Только добавление (♥+)</option>
                  <option value="add_remove" ${lc.fav_send === "add_remove" ? "selected" : ""}>Добавление и удаление (♥+/♥−)</option>
                </select>
              </label>
              <label class="lan-live-sel"><span>Live-Избранное (приём)</span>
                <select data-lk="fav_recv">
                  <option value="ask" ${lc.fav_recv === "ask" || !lc.fav_recv ? "selected" : ""}>Спрашивать (уведомление)</option>
                  <option value="auto_add" ${lc.fav_recv === "auto_add" ? "selected" : ""}>Автодобавление (♥+)</option>
                  <option value="auto_sync" ${lc.fav_recv === "auto_sync" ? "selected" : ""}>Полная синхронизация (♥+/♥−)</option>
                </select>
              </label>
            </div>
          </div>
        </div>`;
      }).join("")
    : `<div class="meta lan-empty">Сопряжённых устройств пока нет — сгенерируйте PIN на одном компьютере и введите его на другом.</div>`;

  const discHtml = renderDiscoveredRowsHtml(
    st.discovered,
    LAN_LAST_SEARCH_EMPTY || !(st.discovered && st.discovered.length),
    { scanningSubnet: !!st.scanning_subnet, tcpPeer: getDiagTcpReachablePeer(st.peers) }
  );

  $("#modalBody").innerHTML = `<div class="lan-win" id="lanModalWin">
    <div class="lan-head">
      <div><h3>Локальная сеть и устройства</h3><div class="meta">ID: <code>${esc(st.device_id)}</code> · LAN должна быть включена на обоих ПК</div></div>
      <div class="lan-head-acts">
        <button type="button" class="btn-sec sm" id="btnLanDiagnose" title="Проверить адаптеры, брандмауэр, VPN, роутер и связь со вторым ПК">Проверить сеть</button>
        <button type="button" class="btn-sec sm" id="btnLanRefresh">${ICON.refresh}Обновить</button>
      </div>
    </div>

    ${vpnAlertHtml}
    ${fwAlertHtml}
    ${pubNetHtml}

    <div class="lan-diag-wrap${LAN_LAST_DIAG ? "" : " hidden"}" id="lanDiagWrap">
      <div class="lan-diag-bar">
        <input type="text" id="lanDiagPeerIp" value="${esc(defaultDiagPeer)}" placeholder="IP второго ПК для проверки TCP (необязательно, напр. 192.168.2.148)">
        <button type="button" class="btn-pri sm" id="btnLanRunDiagNow">Запустить проверку</button>
        <button type="button" class="link sm" id="btnLanHideDiag">Скрыть</button>
      </div>
      <div id="lanDiagBox">${LAN_LAST_DIAG ? renderLanDiagChecklistHtml(LAN_LAST_DIAG) : ""}</div>
    </div>

    <div class="lan-sec">
      <div class="lan-toggle-row">
        <label class="lan-sw-lbl">${sw("lanOnSw", st.enabled)}<span>Разрешить обмен по локальной сети (порт ${st.port})</span></label>
        <span class="st-badge ${st.listening ? "done" : ""}">${st.listening ? "порт открыт" : "выключен"}</span>
      </div>
      <div class="lan-dev-row">
        <label><span>Имя этого устройства</span><input type="text" id="lanNameInp" value="${esc(st.device_name)}" maxlength="80"></label>
        <button type="button" class="btn-sec sm" id="btnLanSaveName">Сохранить имя</button>
      </div>
      <div class="lan-addr-row">
        <span>Физический адрес: ${ifacePillsHtml}</span>
        <button type="button" class="chip" id="btnLanCopyAddr" title="Скопировать физический IP-адрес этого компьютера (без VPN и виртуальных сетей)">Копировать адрес (${esc(primaryIp)})</button>
        <button type="button" class="btn-pri sm" id="btnLanGenPin" ${st.enabled ? "" : "disabled"}>Показать PIN для подключения</button>
      </div>
      <div class="lan-pin-box${pin.active ? "" : " hidden"}" id="lanPinBox">
        <span class="meta">Одноразовый PIN (сообщите другому устройству):</span>
        <b class="lan-pin-code" id="lanPinCode">${pin.active ? esc(String(pin.pin).replace(/(\d{3})(\d{3})/, "$1 $2")) : ""}</b>
        <span class="lan-pin-ttl" id="lanPinTtl">${pin.active ? formatPinTtl(pin.remaining_sec) : ""}</span>
      </div>
    </div>

    <div class="lan-sec">
      <h4>Входящие запросы ${st.inbox_count ? `<span class="lan-cnt">${st.inbox_count}</span>` : ""}</h4>
      <div id="lanInboxWrap">${renderLanInboxHtml(st.inbox, false)}</div>
    </div>

    <div class="lan-sec">
      <div class="lan-sec-head">
        <h4>Подключить новое устройство</h4>
        <button type="button" class="btn-pri sm" id="btnLanDiscover">${ICON.refresh}Автопоиск устройств</button>
      </div>
      <div class="meta">Нажмите «Показать PIN для подключения» на втором компьютере, затем выберите его здесь и введите 6 цифр PIN. После первого сопряжения устройства находят друг друга автоматически.</div>
      <div id="lanDiscBox">${discHtml}</div>
      <details class="lan-manual-pair">
        <summary>Подключить вручную по IP-адресу</summary>
        <div class="lan-pair-form">
          <input type="text" id="lanPairIp" placeholder="IP-адрес (напр. 192.168.1.25)">
          <input type="number" id="lanPairPort" value="8766" min="1024" max="65534" title="LAN-порт второго устройства">
          <input type="text" id="lanPairPin" placeholder="6-значный PIN" maxlength="8" inputmode="numeric">
          <button type="button" class="btn-pri sm" id="btnLanPair">Сопрячь</button>
        </div>
      </details>
    </div>

    <div class="lan-sec">
      <h4>Сопряжённые устройства (${st.peers.length})</h4>
      ${st.outbox_count ? `<div class="meta lan-outbox-note">В офлайн-очереди ожидает доставки: <b>${st.outbox_count}</b> событий (отправятся при появлении устройства в сети).</div>` : ""}
      <div class="lan-peers">${peersHtml}</div>
    </div>
  </div>`;
  $("#modal").classList.remove("hidden");

  if (pin.active && pin.remaining_sec > 0) {
    let left = pin.remaining_sec;
    lanPinTimer = setInterval(() => {
      left -= 1;
      const ttlEl = $("#lanPinTtl"), boxEl = $("#lanPinBox");
      if (!ttlEl || !boxEl) { stopLanTimers(); return; }
      if (left <= 0) {
        if (lanPinTimer) { clearInterval(lanPinTimer); lanPinTimer = null; }
        boxEl.classList.add("hidden");
      } else {
        ttlEl.textContent = formatPinTtl(left);
      }
    }, 1000);
  }

  const isLanModalOpen = () => !$("#modal")?.classList.contains("hidden") && !!$("#lanModalWin");
  const refreshModal = async () => {
    const fresh = await api("/api/lan/status?refresh=true");
    syncLanIndicators(fresh);
    if (isLanModalOpen()) renderLanModalBody(fresh);
  };

  const runAllowFirewallFlow = async (forceRemoveBlock = false, triggerBtn = null) => {
    const remove_blocking = forceRemoveBlock || !!$("#chkRemoveFwBlock")?.checked;
    if (triggerBtn) { triggerBtn.disabled = true; triggerBtn.textContent = "Ожидаю подтверждения UAC…"; }
    try {
      await post("/api/lan/firewall/allow", { remove_blocking });
      toast("ok", "Брандмауэр настроен", "Входящие правила для RealtyWatch успешно добавлены");
      if (LAN_LAST_DIAG) {
        LAN_LAST_DIAG = await post("/api/lan/diagnose", { peer_ip: ($("#lanDiagPeerIp")?.value || "").trim() }).catch(() => null);
      }
      await refreshModal();
    } catch (e) {
      toast("warn", "Не удалось настроить брандмауэр", e.message || String(e));
      if (triggerBtn) { triggerBtn.disabled = false; triggerBtn.textContent = "Разрешить (потребуются права администратора)"; }
    }
  };

  const openWinNetSettings = async () => {
    try {
      await post("/api/lan/open-network-settings", {});
    } catch (e) {
      toast("warn", "Не удалось открыть параметры", e.message || String(e));
    }
  };

  const runNetworkDiagnoseFlow = async () => {
    const wrap = $("#lanDiagWrap"), box = $("#lanDiagBox"), runBtn = $("#btnLanRunDiagNow"), topBtn = $("#btnLanDiagnose");
    if (wrap) wrap.classList.remove("hidden");
    const peerIp = ($("#lanDiagPeerIp")?.value || $("#lanPairIp")?.value || "").trim();
    if ($("#lanDiagPeerIp") && peerIp && !$("#lanDiagPeerIp").value) $("#lanDiagPeerIp").value = peerIp;
    if (runBtn) { runBtn.disabled = true; runBtn.textContent = "Проверяю…"; }
    if (topBtn) topBtn.disabled = true;
    if (box) box.innerHTML = `<div class="meta" style="padding:8px 2px">Проверяю адаптеры, профиль сети, брандмауэр, маршруты VPN, шлюз и отправляю UDP-зонд…</div>`;
    try {
      const res = await post("/api/lan/diagnose", { peer_ip: peerIp });
      LAN_LAST_DIAG = res;
      const fresh = await api("/api/lan/status");
      syncLanIndicators(fresh);
      if (isLanModalOpen()) renderLanModalBody(fresh);
    } catch (e) {
      toast("warn", "Ошибка диагностики сети", e.message || String(e));
      if (box) box.innerHTML = `<div class="upd-err-line">⚠ ${esc(e.message || String(e))}</div>`;
    } finally {
      if (runBtn) { runBtn.disabled = false; runBtn.textContent = "Запустить проверку"; }
      if (topBtn) topBtn.disabled = false;
    }
  };

  const openManualPairWithIp = (ipVal, portVal = 8766) => {
    const det = $("#lanModalWin details.lan-manual-pair");
    if (det) det.open = true;
    const ipInp = $("#lanPairIp"), portInp = $("#lanPairPort"), pinInp = $("#lanPairPin");
    if (ipInp && ipVal) ipInp.value = ipVal;
    if (portInp && portVal) portInp.value = String(portVal);
    if (pinInp) {
      pinInp.scrollIntoView({ behavior: "smooth", block: "center" });
      pinInp.focus();
    }
  };

  const bindInlineDiagButtons = (rootEl) => {
    if (!rootEl) return;
    rootEl.querySelectorAll(".lan-run-diag-inline").forEach(b => b.onclick = () => runNetworkDiagnoseFlow());
    rootEl.querySelectorAll(".lan-open-manual-pair").forEach(b => b.onclick = () => {
      openManualPairWithIp(b.dataset.peerIp || "", +(b.dataset.peerPort || 8766));
    });
  };

  bindDiscoveredEvents($("#lanDiscBox"), refreshModal);
  bindInlineDiagButtons($("#lanDiscBox"));

  if ($("#btnLanAllowFw")) $("#btnLanAllowFw").onclick = () => runAllowFirewallFlow(false, $("#btnLanAllowFw"));
  if ($("#btnLanOpenNetSettings")) $("#btnLanOpenNetSettings").onclick = openWinNetSettings;
  if ($("#btnLanDiagnose")) $("#btnLanDiagnose").onclick = runNetworkDiagnoseFlow;
  if ($("#btnLanRunDiagNow")) $("#btnLanRunDiagNow").onclick = runNetworkDiagnoseFlow;
  if ($("#btnLanHideDiag")) $("#btnLanHideDiag").onclick = () => {
    LAN_LAST_DIAG = null;
    $("#lanDiagWrap")?.classList.add("hidden");
  };
  $$("#lanDiagBox [data-diag-act]").forEach(b => b.onclick = async () => {
    const act = b.dataset.diagAct;
    if (act === "enable_lan") {
      await post("/api/lan/config", { enabled: true });
      await runNetworkDiagnoseFlow();
    } else if (act === "allow_firewall") {
      await runAllowFirewallFlow(false, b);
    } else if (act === "allow_firewall_unblock") {
      await runAllowFirewallFlow(true, b);
    } else if (act === "open_net_settings") {
      await openWinNetSettings();
    } else if (act === "pair_by_ip") {
      openManualPairWithIp(b.dataset.peerIp || "", +(b.dataset.peerPort || 8766));
    }
  });

  if (st.enabled) {
    let bgSweepTicks = 0;
    let bgSweepBusy = false;
    lanDiscTimer = setInterval(async () => {
      if (!isLanModalOpen() || !$("#lanDiscBox")) { stopLanTimers(); return; }
      try {
        const cur = await api("/api/lan/status");
        syncLanIndicators(cur);
        const curBox = $("#lanDiscBox");
        if (!curBox || !isLanModalOpen()) return;
        const quickOpen = !!curBox.querySelector(".lan-quick-box:not(.hidden)");
        const typingHere = curBox.contains(document.activeElement);
        const discEmpty = !(cur.discovered && cur.discovered.length);
        if (!quickOpen && !typingHere) {
          curBox.innerHTML = renderDiscoveredRowsHtml(
            cur.discovered,
            LAN_LAST_SEARCH_EMPTY || discEmpty,
            { scanningSubnet: !!cur.scanning_subnet || bgSweepBusy, tcpPeer: getDiagTcpReachablePeer(cur.peers) }
          );
          bindDiscoveredEvents(curBox, refreshModal);
          bindInlineDiagButtons(curBox);
        }
        // Мягкий фоновый обход подсети раз в ~60 с, пока окно LAN открыто и рядом никого не найдено
        bgSweepTicks += 1;
        if (bgSweepTicks >= 17) {
          bgSweepTicks = 0;
          if (discEmpty && !(cur.online_peers > 0) && !bgSweepBusy && !$("#btnLanDiscover")?.disabled) {
            bgSweepBusy = true;
            if (!quickOpen && !typingHere && curBox) {
              curBox.innerHTML = renderDiscoveredRowsHtml([], true, { scanningSubnet: true, tcpPeer: getDiagTcpReachablePeer(cur.peers) });
              bindInlineDiagButtons(curBox);
            }
            post("/api/lan/discover", { auto_enable: false, wait_sec: 4.0, mode: "subnet_only" })
              .then(afterSweep => {
                if (isLanModalOpen() && (afterSweep.discovered || []).length) {
                  renderLanModalBody(afterSweep);
                }
              })
              .catch(() => {})
              .finally(() => { bgSweepBusy = false; });
          }
        }
      } catch (e) { /* игнорируем кратковременный сбой опроса */ }
    }, 3500);
  }

  const discBtn = $("#btnLanDiscover");
  if (discBtn) {
    discBtn.onclick = async () => {
      discBtn.disabled = true;
      discBtn.textContent = "Ищу устройства в сети…";
      try {
        let fresh = await post("/api/lan/discover", { auto_enable: true, wait_sec: 4.0, mode: "broadcast_only" });
        let foundN = (fresh.discovered || []).length;
        let onN = fresh.online_peers || 0;
        if (foundN === 0 && onN === 0 && isLanModalOpen()) {
          discBtn.textContent = "Ищу по всей подсети…";
          const curBox = $("#lanDiscBox");
          if (curBox) {
            curBox.innerHTML = renderDiscoveredRowsHtml([], true, { scanningSubnet: true, tcpPeer: getDiagTcpReachablePeer(fresh.peers) });
            bindInlineDiagButtons(curBox);
          }
          fresh = await post("/api/lan/discover", { auto_enable: false, wait_sec: 4.5, mode: "subnet_only" });
          foundN = (fresh.discovered || []).length;
          onN = fresh.online_peers || 0;
        }
        syncLanIndicators(fresh);
        LAN_LAST_SEARCH_EMPTY = (foundN === 0 && onN === 0);
        if (isLanModalOpen()) renderLanModalBody(fresh);
        if (foundN) toast("ok", "Найдены устройства", `Доступно для подключения: ${foundN}`);
        else if (onN) toast("ok", "Поиск завершён", `Сопряжённые устройства уже в сети (${onN})`);
        else toast("warn", "Устройства не найдены", "Убедитесь, что LAN включена на ОБОИХ ПК, или нажмите «Проверить сеть»", {
          label: "Проверить сеть",
          fn: () => runNetworkDiagnoseFlow(),
        });
      } catch (e) {
        toast("warn", "Не удалось выполнить поиск", e.message || String(e));
        discBtn.disabled = false;
        discBtn.innerHTML = `${ICON.refresh}Автопоиск устройств`;
      }
    };
  }
  $("#btnLanRefresh").onclick = refreshModal;
  $("#lanOnSw").onchange = async () => {
    try {
      const fresh = await post("/api/lan/config", { enabled: !!$("#lanOnSw").checked });
      syncLanIndicators(fresh);
      renderLanModalBody(fresh);
      toast("ok", fresh.enabled ? "Локальная сеть включена" : "Локальная сеть выключена",
        fresh.enabled ? `Слушаю порт ${fresh.port}` : "Входящие LAN-подключения остановлены");
    } catch (e) {
      toast("warn", "Ошибка настройки сети", e.message || String(e));
      $("#lanOnSw").checked = !!st.enabled;
    }
  };
  $("#btnLanSaveName").onclick = async () => {
    const name = ($("#lanNameInp").value || "").trim();
    if (!name) return toast("warn", "Пустое имя", "Введите название устройства");
    try {
      const fresh = await post("/api/lan/config", { device_name: name });
      renderLanModalBody(fresh);
      toast("ok", "Имя устройства сохранено", fresh.device_name);
    } catch (e) {
      toast("warn", "Не удалось сохранить имя", e.message || String(e));
    }
  };
  $("#btnLanCopyAddr").onclick = async () => {
    try {
      await navigator.clipboard.writeText(primaryIp);
      toast("ok", "Физический адрес скопирован", primaryIp);
    } catch { toast("ok", "Физический адрес этого ПК", primaryIp); }
  };
  $("#btnLanGenPin").onclick = async () => {
    try {
      const p = await post("/api/lan/pin", {});
      st.pin = { active: true, ...p };
      renderLanModalBody(st);
    } catch (e) { toast("warn", "Не удалось создать PIN", e.message || String(e)); }
  };
  if ($("#lanPairPin")) {
    $("#lanPairPin").onkeydown = e => {
      if (e.key === "Enter") { e.preventDefault(); $("#btnLanPair")?.click(); }
    };
  }
  $("#btnLanPair").onclick = async () => {
    const btn = $("#btnLanPair");
    const ip = ($("#lanPairIp").value || "").trim();
    const port = +($("#lanPairPort").value || 8766);
    const pinVal = ($("#lanPairPin").value || "").trim();
    btn.disabled = true; btn.textContent = "Сопрягаю…";
    try {
      const r = await post("/api/lan/pair", { ip, port, pin: pinVal });
      toast("ok", "Устройство сопряжено", `${r.name} (${r.ip}:${r.port})`);
      await refreshModal();
    } catch (e) {
      toast("warn", "Сопряжение не удалось", e.message || String(e));
      btn.disabled = false; btn.textContent = "Сопрячь";
    }
  };
  $$(".lan-send-db").forEach(b => b.onclick = async () => {
    const pid = b.dataset.pid;
    b.disabled = true; const prev = b.textContent; b.textContent = "Отправляю…";
    try {
      const r = await post("/api/lan/send/db", { peer_id: pid });
      toast("ok", `База отправлена на «${r.peer.name}»`,
        `Объявлений: ${r.listings}. Фото: передано ${r.sent_images} новых, пропущено ${r.skipped_images} (уже есть). На получателе нужно подтвердить приём.`);
    } catch (e) {
      toast("warn", "Не удалось передать базу", e.message || String(e));
    } finally { b.disabled = false; b.textContent = prev; }
  });
  $$(".lan-share-sess").forEach(b => b.onclick = () => openLanShareSessionModal(b.dataset.pid, b.dataset.pname));
  $$(".lan-pull-marks").forEach(b => b.onclick = () => openLanMarksModal(b.dataset.pid, "pull"));
  $$(".lan-push-marks").forEach(b => b.onclick = () => openLanMarksModal(b.dataset.pid, "push"));
  $$(".lan-pull-db").forEach(b => b.onclick = () => pullDbFromPeer(b.dataset.pid, b.dataset.pname));
  $$(".lan-live-btn").forEach(b => b.onclick = () => {
    const pan = $(`.lan-live-panel[data-live-pid="${CSS.escape(b.dataset.pid)}"]`);
    if (pan) pan.classList.toggle("hidden");
  });
  $$(".lan-live-panel").forEach(pan => {
    const pid = pan.dataset.livePid;
    pan.addEventListener("change", async e => {
      const el = e.target;
      const k = el.dataset.lk;
      if (!k) return;
      const val = el.type === "checkbox" ? !!el.checked : el.value;
      try {
        await post(`/api/lan/peers/${encodeURIComponent(pid)}/live-config`, { [k]: val });
        toast("ok", "Настройки Live-режима сохранены", "");
      } catch (err) {
        toast("warn", "Не удалось сохранить", err.message || String(err));
      }
    });
  });
  $$(".lan-del-peer").forEach(b => b.onclick = () => {
    const pid = b.dataset.pid, pname = b.dataset.pname || pid;
    confirmBox("Удалить сопряжённое устройство?",
      `<p>Удалить <b>${esc(pname)}</b> из списка доверенных устройств?</p><p class="meta">Чтобы снова обмениваться данными, потребуется повторно ввести PIN.</p>`,
      "Удалить", async () => {
        await post(`/api/lan/peers/${encodeURIComponent(pid)}/delete`);
        toast("ok", "Устройство удалено", pname);
        openLanModal();
      });
  });
  bindLanInboxEvents($("#lanInboxWrap"), st.inbox || [], refreshModal, true);
}

async function exportCardsToLan() {
  closeExportMenu();
  let st;
  try {
    st = await api("/api/lan/status?refresh=true");
    syncLanIndicators(st);
  } catch (e) {
    toast("warn", "Сеть (LAN) недоступна", e.message || String(e));
    return;
  }
  if (!st.enabled || !st.peers.length) {
    openLanModal(st);
    toast("warn", "Нет подключённых устройств", !st.enabled
      ? "Включите доступ по локальной сети и сопрягите устройство по PIN"
      : "Подключите второе устройство по PIN в этом окне");
    return;
  }
  openLanSendCardsModal(st);
}

function openLanSendCardsModal(st) {
  stopLanTimers();
  const nPick = EXPORT_PICK.size;
  const likes = OBJS.filter(o => o.liked).length;
  const onlineCnt = st.peers.filter(p => p.online).length;
  const peersChk = st.peers.map(p => `<label class="imp-mode-opt">
    <input type="checkbox" class="lan-send-peer" value="${esc(p.device_id)}" ${p.online || st.peers.length === 1 ? "checked" : ""}>
    <span><b>${esc(p.name)}</b><i>${esc(p.ip)}:${p.port} · ${p.online ? "онлайн" : "не в сети"}</i></span>
  </label>`).join("");

  const whatHtml = nPick > 0
    ? `<p>Будет отправлено выделенных карточек: <b>${nPick}</b>.</p>`
    : `<p>Сейчас карточки вручную не выделены. Вы можете сразу отправить всё <b>Избранное (${likes})</b> или отметить нужные карточки на экране.</p>
       <div class="btn-row" style="margin-bottom:10px"><button type="button" class="btn-sec sm" id="lanSendPickScreen">${ICON.share}Выделить карточки на экране</button></div>`;

  $("#modalBody").innerHTML = `<div class="imp-preview lan-send-cards">
    <h3>Отправить по локальной сети (LAN)</h3>
    ${whatHtml}
    <div class="imp-prev-lbl">Устройства-получатели (${onlineCnt} онлайн):</div>
    <div class="imp-mode-list">${peersChk}</div>
    <div class="confirm-acts">
      <button type="button" class="btn-sec" data-c="no">Отмена</button>
      <button type="button" class="btn-pri" id="btnLanSendGo" ${!nPick && !likes ? "disabled" : ""}>${ICON.share}${nPick ? `Отправить карточки (${nPick})` : `Отправить Избранное (${likes})`}</button>
    </div>
  </div>`;
  $("#modal").classList.remove("hidden");
  $('#modalBody [data-c="no"]').onclick = closeModal;
  if ($("#lanSendPickScreen")) {
    $("#lanSendPickScreen").onclick = () => {
      closeModal();
      if (!["cards", "changes"].includes(view)) setView("cards");
      toast("ok", "Выберите карточки", "Нажмите значок экспорта в правом нижнем углу нужных карточек");
    };
  }
  const go = $("#btnLanSendGo");
  go.onclick = async () => {
    const peerIds = $$("#modalBody .lan-send-peer:checked").map(i => i.value);
    if (!peerIds.length) return toast("warn", "Выберите устройство", "Отметьте хотя бы одного получателя");
    go.disabled = true; go.textContent = "Отправляю…";
    try {
      const r = nPick > 0
        ? await post("/api/lan/send/cards", { peer_ids: peerIds, object_ids: [...EXPORT_PICK], liked_only: false })
        : await post("/api/lan/send/favorites", { peer_ids: peerIds });
      if (!r.ok) {
        const errs = (r.results || []).filter(x => !x.ok).map(x => `${x.name}: ${x.error}`).join("; ");
        throw new Error(errs || "получатели не ответили");
      }
      closeModal();
      const okNames = (r.results || []).filter(x => x.ok).map(x => x.name).join(", ");
      toast("ok", `Отправлено по LAN (${r.cards} карт.)`, `Получатели: ${okNames}. Подтвердите приём на втором устройстве.`);
    } catch (e) {
      toast("warn", "Ошибка отправки по LAN", e.message || String(e));
      go.disabled = false;
      go.textContent = nPick ? `Отправить карточки (${nPick})` : `Отправить Избранное (${likes})`;
    }
  };
}

async function runCardsExport({ object_ids = null, liked_only = false, kind = "cards" }) {
  const btn = $("#btnShare");
  if (btn) btn.disabled = true;
  try {
    const apiDesk = desktop();
    let r;
    if (apiDesk && typeof apiDesk.export_cards === "function") {
      r = await apiDesk.export_cards(object_ids, liked_only, kind);
    } else {
      r = await post("/api/cards/export", { object_ids, liked_only, kind });
    }
    if (!r || r.cancelled) return;
    if (r.error) { toast("warn", "Экспорт не выполнен", r.error); return; }
    const name = fileName(r.path);
    const act = !(apiDesk && typeof apiDesk.export_cards === "function") && name
      ? { label: "Скачать файл", fn: () => {
          const a = document.createElement("a");
          a.href = `/api/exports/download?name=${encodeURIComponent(name)}`;
          a.download = name;
          a.click();
        } }
      : undefined;
    toast("ok", `Выгружено ${r.cards} ${plural(r.cards, "карточка", "карточки", "карточек")}`,
      `${r.path} (объявлений ${r.listings}, фото ${r.images})`, act);
  } catch (e) {
    toast("warn", "Не удалось экспортировать", e.message || String(e));
  } finally {
    updateExportBtnUI();
  }
}

function exportCardsFlow() {
  if (EXPORT_PICK.size > 0) {
    return runCardsExport({ object_ids: [...EXPORT_PICK], liked_only: false, kind: "cards" });
  }
  openExportChoiceModal();
}

function openExportChoiceModal() {
  const likes = OBJS.filter(o => o.liked).length;
  $("#modalBody").innerHTML = `<div class="confirm exp-choice">
    <h3>Что выгрузить в .rwcards.zip?</h3>
    <p>Карточки сейчас не выделены. Вы можете сразу выгрузить всё Избранное или отметить нужные квартиры вручную значком экспорта на карточках.</p>
    <div class="exp-choice-btns">
      <button type="button" class="btn-pri" id="expChoiceFav" ${likes ? "" : "disabled"}>${ICON.heart}Выгрузить всё Избранное (${likes})</button>
      <button type="button" class="btn-sec" id="expChoicePick">${ICON.share}Выделить карточки на экране</button>
    </div>
    <div class="confirm-acts"><button type="button" class="btn-sec" data-c="no">Отмена</button></div>
  </div>`;
  $("#modal").classList.remove("hidden");
  $('#modalBody [data-c="no"]').onclick = closeModal;
  $("#expChoiceFav").onclick = () => { closeModal(); runCardsExport({ liked_only: true, kind: "favorites" }); };
  $("#expChoicePick").onclick = () => {
    closeModal();
    if (!["cards", "changes"].includes(view)) setView("cards");
    toast("ok", "Выберите карточки", "Нажмите значок экспорта в правом нижнем углу нужных карточек (в «Подборке» или «Изменениях»)");
  };
}

// ---------- страница «Импорт» ----------
const IMP_LIKE_MODES = [
  ["all", "Добавить все актуальные в Избранное (♥)", "Удобно, если коллега прислал проверенную подборку для совместного отбора"],
  ["preserve", "Оставить как при экспорте (♥ отправителя)", "Поставит ♥ только тем, у кого стояло ♥ у отправителя; ваши существующие ♥ сохранятся"],
  ["none", "Не добавлять в Избранное", "Квартиры появятся в базе и в истории импорта без автоматических отметок ♥ (ваши ♥ не тронутся)"],
];

function impSourceLabel(b) {
  return b.channel === "lan"
    ? `LAN · ${b.origin_name || "Устройство"}`
    : `Файл · ${b.origin_name || b.source_file || "Пакет"}`;
}

async function renderImports() {
  const el = $("#view-imports");
  if (!el) return;
  let batches, lanSt = null;
  try {
    [batches, lanSt] = await Promise.all([
      api("/api/imports?limit=200"),
      api("/api/lan/status").catch(() => null),
    ]);
  } catch (e) {
    el.innerHTML = `<div class="empty"><b>Не удалось загрузить историю импортов</b>${esc(e.message || String(e))}</div>`;
    return;
  }
  if (lanSt) {
    LAN_CACHE = lanSt;
    syncLanIndicators(lanSt);
  }
  const lanLabel = lanSt?.enabled
    ? (lanSt.online_peers ? `Сеть (LAN): ${lanSt.online_peers} онлайн` : "Сеть (LAN): включена")
    : "Сеть (LAN): подключить…";
  const topBar = `<div class="imp-bar panel">
    <button type="button" class="btn-pri" id="btnImportFile">${ICON.up}Импортировать файл…</button>
    <button type="button" class="btn-sec" id="btnImpLan" title="Подключение к устройствам в локальной сети (LAN)">${esc(lanLabel)}</button>
    <button type="button" class="btn-sec" id="btnImpLanMarks" title="Запросить или отправить ♥ лайки, 👎 дизлайки, ✎ заметки и 🔗 дубли по сети">Обмен отметками по сети…</button>
    <span class="meta imp-bar-meta">${batches.length ? `Партий импорта: ${batches.length}` : "Импортированных подборок пока нет"}</span>
  </div>`;
  const inboxHtml = lanSt?.inbox?.length ? renderLanInboxHtml(lanSt.inbox, true) : "";
  if (!batches.length) {
    el.innerHTML = `${topBar}${inboxHtml}<div class="empty"><b>Импортов ещё не было</b>Нажмите «Импортировать файл…», чтобы загрузить пакет <code>.rwcards.zip</code></div>${aboutTab("imports")}`;
    bindImportListEvents(el, lanSt);
    return;
  }
  const num = (label, v, cls = "") => v ? `<span class="rp-num">${label} <b${cls ? ` class="${cls}"` : ""}>${fmt(v)}</b></span>` : "";
  const cardsHtml = batches.map(b => {
    const st = b.stats || {}, bySrc = st.by_source || {};
    const freshCls = IMP_HIGHLIGHT_ID === b.id ? " imp-fresh" : "";
    const badges = [
      b.new_cards ? `<span class="st-badge done">+${b.new_cards} новых</span>` : "",
      b.matched_cards ? `<span class="st-badge running">совпало ${b.matched_cards}</span>` : "",
      b.duplicate_cards ? `<span class="st-badge">дублей ${b.duplicate_cards}</span>` : "",
      b.stale_cards ? `<span class="st-badge partial">неактуально ${b.stale_cards}</span>` : "",
      b.updated_notes ? `<span class="st-badge">заметок ${b.updated_notes}</span>` : "",
    ].filter(Boolean).join(" ");
    const srcRows = Object.keys(SRC).filter(s => (bySrc[s] && bySrc[s].listings > 0)).map(s => {
      const r = bySrc[s];
      return `<div class="rp-r">
        <span class="rp-src"><i class="sdot ${s}"></i>${SRC[s]}</span>
        ${num("объявлений", r.listings)}${num("новых", r.new)}${num("в базе", r.matched)}${num("дублей", r.duplicate)}${num("неактуально", r.stale, r.stale ? "bad" : "")}
      </div>`;
    }).join("");
    const lModeLabel = b.likes_mode === "preserve" ? "♥ как у отправителя" : b.likes_mode === "none" ? "без ♥" : "все в ♥";
    return `<div class="rp-g${freshCls}" data-batch="${b.id}">
      <div class="rp-gh" data-open-batch="${b.id}" title="Открыть подборку этого импорта">
        <span class="rp-when"><b>${dtt(b.ts)} · ${esc(impSourceLabel(b))}</b>
          <i>${esc(b.source_file || "")}${b.source_file ? " · " : ""}${b.total_listings} объявл. → <b>${b.total_cards}</b> ${plural(b.total_cards, "карточка", "карточки", "карточек")} · ${lModeLabel}</i></span>
        <span class="imp-badges">${badges}</span>
        <span class="imp-gh-acts">
          <button type="button" class="btn-sec sm imp-open-btn" data-open-batch="${b.id}">Открыть подборку →</button>
          <button type="button" class="icon-btn sm imp-del-btn" data-del-batch="${b.id}" title="Удалить запись из журнала «Импорт» (квартиры останутся в базе)">${ICON.trash}</button>
        </span>
      </div>
      ${srcRows}
      <div class="rp-r imp-sum-row"><span class="meta">Склейка в карточки: ${st.multi_site_cards ? `на 2+ сайтах ${st.multi_site_cards}` : "без мультисайтовых склеек"}${st.manual_merged_cards ? ` · ручных объединений ${st.manual_merged_cards}` : ""}</span></div>
    </div>`;
  }).join("");
  el.innerHTML = `${topBar}${inboxHtml}<div class="runs-groups imp-groups">${cardsHtml}</div>`;
  bindImportListEvents(el, lanSt);
  if (IMP_HIGHLIGHT_ID) {
    setTimeout(() => { el.querySelector(".rp-g.imp-fresh")?.classList.remove("imp-fresh"); IMP_HIGHLIGHT_ID = null; }, 2200);
  }
}

function bindImportListEvents(el, lanSt = null) {
  const fBtn = $("#btnImportFile");
  if (fBtn) fBtn.onclick = () => pickAndPreviewCardsImport();
  const lBtn = $("#btnImpLan");
  if (lBtn) lBtn.onclick = () => openLanModal();
  const lmBtn = $("#btnImpLanMarks");
  if (lmBtn) lmBtn.onclick = () => openLanMarksModal(null, "pull");
  if (lanSt?.inbox?.length) {
    bindLanInboxEvents(el.querySelector(".lan-inbox-panel"), lanSt.inbox, () => renderImports());
  }
  el.querySelectorAll("[data-del-batch]").forEach(b => b.onclick = e => {
    e.stopPropagation();
    const id = +b.dataset.delBatch;
    confirmBox("Удалить запись импорта?",
      "<p>Партия исчезнет из списка «Импорт».</p><p class=\"meta\">Уже загруженные в базу квартиры, избранное (♥) и заметки останутся нетронутыми.</p>",
      "Удалить из журнала", async () => {
        await post(`/api/imports/${id}/delete`);
        if (IMP_BATCH_ID === id) { IMP_BATCH_ID = null; IMP_DETAIL = null; }
        await renderImports();
        toast("ok", "Запись удалена", "Партия убрана из журнала импортов");
      });
  });
  el.querySelectorAll("[data-open-batch]").forEach(b => b.onclick = e => {
    if (e.target.closest("[data-del-batch]")) return;
    openImportBatch(+b.dataset.openBatch);
  });
}

async function openImportBatch(id) {
  IMP_BATCH_ID = +id;
  try {
    IMP_DETAIL = await api(`/api/imports/${IMP_BATCH_ID}`);
  } catch (e) {
    IMP_BATCH_ID = null;
    IMP_DETAIL = null;
    toast("warn", "Партия не найдена", e.message || String(e));
    return renderImports();
  }
  renderHeader([]);
  paintImportDetail();
}

function impSnapshotCard(c) {
  const imgItem = (c.items || []).find(i => i.photo_url) || (c.items || [])[0];
  const imgUrl = imgItem && imgItem.photo_url ? imgItem.photo_url : null;
  const mediaHtml = imgUrl
    ? `<div class="media"><img src="${esc(imgUrl)}" loading="lazy" decoding="async" alt="" onerror="this.parentNode.classList.add('noimg');this.remove()">`
    : `<div class="media noimg" title="Фото не сохранено">`;
  const pt = c.property_type || "flat";
  const rooms = c.rooms === 0 ? "студия" : (c.rooms ?? "—");
  const isLand = pt === "land";
  const ppmTxt = isLand ? (c.plot_area && c.price ? `${fmt(c.price / c.plot_area)} ₽/сот.` : "—") : `${fmt(c.price_m2)} ₽/м²`;
  const factsHtml = isLand
    ? `<div class="fact"><b>Участок</b><span>земля</span></div><div class="fact"><b>${fmtSot(c.plot_area)}</b><span>соток</span></div>`
    : pt !== "flat"
      ? `<div class="fact"><b>${esc(propLabel(pt))}</b><span>${c.plot_area != null ? `уч. ${fmtSot(c.plot_area)} сот.` : "объект"}</span></div><div class="fact"><b>${c.area ?? "—"}</b><span>м² общая</span></div><div class="fact"><b>${c.floors ?? "—"}</b><span>этажей</span></div>`
      : `<div class="fact"><b>${rooms}</b><span>${c.rooms === 0 ? "" : "комнат"}</span></div><div class="fact"><b>${c.area ?? "—"}</b><span>м² общая</span></div><div class="fact"><b>${c.floor ?? "?"}<small>/${c.floors ?? "?"}</small></b><span>этаж</span></div>`;
  const offersHtml = `<div class="offers">${(c.items || []).map(i => `<a class="offer ${i.active ? "" : "gone"}" href="${esc(i.url || "#")}" target="_blank" rel="noopener" title="${esc(i.stale_reason || "Открыть на сайте и проверить вручную")}">
    <i class="sdot ${i.source}"></i><span>${SRC[i.source] || i.source}</span>
    <span><b>${fmt(i.price)} ₽</b></span>${ICON.ext}</a>`).join("")}</div>`;
  const noteCard = { imported_notes: c.imported_notes || [] };
  const n = (c.items || []).length;
  const linksRow = (c.items || []).filter(i => i.url).slice(0, 1).map(i =>
    `<a class="btn-sec sm" href="${esc(i.url)}" target="_blank" rel="noopener" title="Открыть объявление на сайте">${ICON.ext}Проверить на сайте</a>`).join("");
  return `<article class="card ${c.is_stale ? "imp-stale" : ""} ${c.excluded ? "excl" : ""}" data-snap="${esc(c.export_card_id)}">
    ${c.is_stale ? `<div class="stale-banner" title="${esc(c.stale_reason || "")}">${ICON.warn}<span>Неактуально</span></div>` : ""}
    ${mediaHtml}
      <div class="media-top"><span class="left"><span class="pill zone-${esc(c.zone || "B")}">${ZONE_SHORT[c.zone] || c.zone || "—"}</span>
        ${c.is_stale ? '<span class="pill stale-pill">неактуально</span>' : ""}</span></div>
      <div class="media-bottom"><div><div class="price">${fmt(c.price)} ₽</div>
        <div class="ppm">${ppmTxt}</div></div></div>
    </div>
    <div class="body">
      <div class="facts">
        ${factsHtml}
      </div>
      <div class="addr">${ICON.pin}<span>${esc(c.address || "адрес не указан")}</span></div>
      ${c.stale_reason ? `<div class="stale-reason">${esc(c.stale_reason)}</div>` : ""}
      ${cardImpNotesHtml(noteCard)}
      ${offersHtml}
    </div>
    <div class="card-foot"><span>${c.last_seen ? `обновл. ${dt(c.last_seen)}` : ""} · ${n} ${plural(n, "объявление", "объявления", "объявлений")}</span>
      <span class="acts">${linksRow}</span></div>
  </article>`;
}

function openSnapshotModal(c) {
  const imgItem = (c.items || []).find(i => i.photo_url) || (c.items || [])[0];
  const imgUrl = imgItem && imgItem.photo_url ? imgItem.photo_url : null;
  const byId = new Map(OBJS.map(o => [o.id, o]));
  const live = byId.get(c.object_id);
  const impNotes = c.imported_notes || [];
  const descs = (c.items || []).filter(i => i.sender_description || i.description);
  $("#modalBody").innerHTML = `
    <div class="m-head">
      <div class="m-img">${imgUrl ? `<img src="${esc(imgUrl)}" alt="">` : ""}</div>
      <div class="m-info">
        <div class="m-title">${esc(objTitle(c, { full: true }))}</div>
        <div class="addr">${ICON.pin}<span>${esc(c.address || "адрес не указан")}</span></div>
        <div class="m-price">${fmt(c.price)} ₽ <span class="meta">${(c.property_type === "land") ? (c.plot_area && c.price ? `${fmt(c.price / c.plot_area)} ₽/сот.` : "—") : `${fmt(c.price_m2)} ₽/м²`}</span></div>
        ${c.stale_reason ? `<div class="stale-reason modal-ver">${ICON.warn}<div><b>Почему считается неактуальной:</b> ${esc(c.stale_reason)}</div></div>` : ""}
        <div class="offers">${(c.items || []).map(i => `<a class="offer ${i.active ? "" : "gone"}" href="${esc(i.url || "#")}" target="_blank" rel="noopener">
          <i class="sdot ${i.source}"></i><span>${SRC[i.source] || i.source}</span><span><b>${fmt(i.price)} ₽</b></span>${ICON.ext}</a>`).join("")}</div>
        ${impNotes.length ? `<details class="m-imp-notes" open><summary>Импортированные заметки (${impNotes.length})</summary>
          <div class="min-list">${impNotes.map(n => `<div class="min-item"><div class="min-head"><b>💬 ${esc(n.origin_name || "Импорт")}</b>${n.ts ? `<span>${tsLabel(n.ts)}</span>` : ""}</div><div class="min-text">${esc(n.text)}</div></div>`).join("")}</div>
        </details>` : ""}
        ${live ? `<div class="confirm-acts"><button type="button" class="btn-sec sm" id="snapOpenLive">Открыть карточку в базе</button></div>` : ""}
      </div>
    </div>
    ${descs.length ? `<details class="m-desc" open><summary>Описание из импорта</summary><p>${esc(descs.map(i => i.sender_description || i.description).join("\n\n"))}</p></details>` : ""}`;
  $("#modal").classList.remove("hidden");
  const liveBtn = $("#snapOpenLive");
  if (liveBtn && live) liveBtn.onclick = () => openObject(live.id);
}

function paintImportDetail() {
  const el = $("#view-imports");
  if (!el || !IMP_DETAIL) return;
  const { batch: b, cards, counts } = IMP_DETAIL;
  const chips = [
    ["all", "Все", counts.all],
    ["relevant", "Актуальные", counts.relevant],
    ["stale", "Неактуальные", counts.stale],
    ["with_notes", "С заметками", counts.with_notes],
    ["duplicate", "Пропущенные дубли", counts.duplicate],
  ];
  const filteredCards = cards.filter(c => {
    if (IMP_FILTER === "relevant") return !c.is_stale;
    if (IMP_FILTER === "stale") return c.is_stale;
    if (IMP_FILTER === "with_notes") return !!(c.note || (c.imported_notes && c.imported_notes.length) || c.sender_note);
    if (IMP_FILTER === "duplicate") return c.status === "duplicate";
    return true;
  });
  const byId = new Map(OBJS.map(o => [o.id, o]));
  const bar = `<div class="imp-bar panel detail">
    <button type="button" class="btn-sec sm" id="btnImpBack">← Все импорты</button>
    <div class="imp-head-meta"><b>${dtt(b.ts)} · ${esc(impSourceLabel(b))}</b>
      <span>${esc(b.source_file || "")}</span></div>
    <div class="seg small imp-chips">${chips.map(([k, lbl, cnt]) => `<label><input type="radio" name="impChip" value="${k}" ${IMP_FILTER === k ? "checked" : ""}><span>${lbl} <em>${cnt || 0}</em></span></label>`).join("")}</div>
  </div>`;
  const gridHtml = filteredCards.length
    ? `<div class="cards flat" id="impGrid">${filteredCards.map(c => {
        const live = !c.is_stale ? byId.get(c.object_id) : null;
        return live ? card(live) : impSnapshotCard(c);
      }).join("")}</div>`
    : `<div class="empty"><b>Карточек по этому фильтру нет</b>Выберите другой фильтр сверху</div>`;
  el.innerHTML = bar + exportBannerHtml() + gridHtml;
  bindExportBarActions(el);
  $("#btnImpBack").onclick = () => { IMP_BATCH_ID = null; IMP_DETAIL = null; renderHeader([]); renderImports(); };
  el.querySelectorAll("input[name=impChip]").forEach(r => r.onchange = () => { IMP_FILTER = r.value; paintImportDetail(); });
  const grid = $("#impGrid");
  if (grid) {
    const snapMap = new Map(filteredCards.map(c => [c.export_card_id, c]));
    grid.addEventListener("click", e => {
      const snapEl = e.target.closest(".card[data-snap]");
      if (snapEl) {
        if (e.target.closest("a, button, input, select, summary, .card-imp-notes")) return;
        const sc = snapMap.get(snapEl.dataset.snap);
        if (sc) openSnapshotModal(sc);
        return;
      }
      const c = e.target.closest(".card[data-id]");
      if (!c) return;
      const eb = e.target.closest(".export-btn");
      if (eb) { e.preventDefault(); toggleExportPick(c.dataset.id); return; }
      const mark = e.target.closest(".heart");
      if (mark) { e.preventDefault(); (mark.classList.contains("dis") ? toggleDislike : toggleLike)(c.dataset.id, mark); return; }
      const um = e.target.closest(".unmerge-btn");
      if (um) { e.preventDefault(); unmergeObject(c.dataset.id, um); return; }
      const mb = e.target.closest(".merge-btn");
      if (mb) { e.preventDefault(); toggleMerge(c.dataset.id, mb); return; }
      if (e.target.closest(".note-btn")) { e.preventDefault(); openObject(c.dataset.id, true); return; }
      if (e.target.closest(".spotlight-btn")) { e.preventDefault(); spotlightObject(c.dataset.id); return; }
      if (e.target.closest("a, button, input, select, summary, .card-imp-notes")) return;
      openObject(c.dataset.id);
    });
  }
}

async function pickAndPreviewCardsImport() {
  const apiDesk = desktop();
  if (apiDesk && typeof apiDesk.pick_cards_import === "function") {
    const r = await apiDesk.pick_cards_import();
    if (!r || r.cancelled || !r.path) return;
    try {
      const prev = await post("/api/imports/preview", { path: r.path });
      openImportPreviewModal(r.path, prev);
    } catch (e) {
      toast("warn", "Не удалось открыть пакет", e.message || String(e));
    }
    return;
  }
  const inp = $("#impFileInput");
  if (inp) { inp.value = ""; inp.click(); }
}

function openImportPreviewModal(path, prev) {
  const stat = (val, lbl, cls = "") => `<div class="imp-ps ${cls}"><b>${fmt(val)}</b><span>${lbl}</span></div>`;
  $("#modalBody").innerHTML = `<div class="imp-preview">
    <h3>Предпросмотр импорта карточек</h3>
    <div class="imp-prev-from">
      <span>Отправитель: <b>${esc(prev.origin_name || "Неизвестно")}</b></span>
      ${prev.exported_at ? `<span>Создан: <b>${dtt(prev.exported_at)}</b></span>` : ""}
      ${prev.source_file ? `<span class="meta">${esc(prev.source_file)}</span>` : ""}
    </div>
    <div class="imp-prev-stats">
      ${stat(prev.total_cards, "карточек")}
      ${stat(prev.new_cards, "новых", prev.new_cards ? "good" : "")}
      ${stat(prev.matched_cards, "совпало с базой")}
      ${stat(prev.duplicate_cards, "дублей")}
      ${stat(prev.stale_cards, "неактуально", prev.stale_cards ? "bad" : "")}
      ${stat(prev.updated_notes, "заметок")}
    </div>
    ${prev.all_duplicates ? `<div class="imp-prev-dup">Все ${prev.total_cards} карточек уже были импортированы ранее без новых изменений — пустая партия создаваться не будет.</div>` : ""}
    <div class="imp-prev-sec">
      <div class="imp-prev-lbl">Как поступить с Избранным (♥) для актуальных карточек:</div>
      <div class="imp-mode-list">
        ${IMP_LIKE_MODES.map(([val, title, sub], idx) => `<label class="imp-mode-opt">
          <input type="radio" name="impLikesMode" value="${val}" ${idx === 0 ? "checked" : ""}>
          <span><b>${title}</b><i>${sub}</i></span></label>`).join("")}
      </div>
    </div>
    <label class="imp-prev-chk"><input type="checkbox" id="impKeepManual" checked><span>Сохранять ручные объединения отправителя</span></label>
    <div class="confirm-acts">
      <button type="button" class="btn-sec" data-c="no">Отмена</button>
      <button type="button" class="btn-pri" id="btnApplyImport">${ICON.up}Импортировать</button>
    </div>
  </div>`;
  $("#modal").classList.remove("hidden");
  $('#modalBody [data-c="no"]').onclick = closeModal;
  const go = $("#btnApplyImport");
  go.onclick = async () => {
    const mode = ($('#modalBody input[name="impLikesMode"]:checked') || {}).value || "all";
    const keepManual = !!$("#impKeepManual")?.checked;
    go.disabled = true;
    go.textContent = "Импортирую…";
    try {
      const r = await post("/api/imports/apply", { path, likes_mode: mode, channel: "file", apply_manual_merges: keepManual });
      closeModal();
      if (r.skipped_empty) {
        toast("ok", "Новых изменений нет", r.message || "Все карточки уже импортированы");
        if (view === "imports" && !IMP_BATCH_ID) await renderImports();
        return;
      }
      IMP_HIGHLIGHT_ID = r.batch_id;
      IMP_BATCH_ID = null;
      await loadData();
      setView("imports");
      toast("ok", "Импорт завершён", `Новых ${r.new_cards}, совпало ${r.matched_cards}, дублей ${r.duplicate_cards}, неактуальных ${r.stale_cards}`, {
        label: "Открыть подборку",
        fn: () => { IMP_FILTER = "all"; setView("imports"); openImportBatch(r.batch_id); },
      });
    } catch (e) {
      go.disabled = false;
      go.innerHTML = `${ICON.up}Импортировать`;
      toast("warn", "Импорт не выполнен", e.message || String(e));
    }
  };
}

// ---------- навигация и события ----------
// Панель фильтров должна оставаться в одну строку: на 1920×1080 с подписями она занимает около 1800 px
// и расползается на два-три ряда, съедая высоту экрана. Сворачиваем по шагам, пока строка не поместится:
// сначала «Тип», «Статус» и «Сортировка» становятся квадратными значками, потом «Ремонт», потом подписи
// у кнопок справа и у «без координат». Что выбрано в свёрнутом фильтре, видно по кружку и подсказке.
const TB_FOLD = [["fNewBox", "fPropTypeBox", "fStateBox", "fSortBox"], ["fRenoBox"]];

function fitToolbar() {
  const [top, row] = $$("#filters .tb-row");
  if (!row || !row.clientWidth) return;  // панель скрыта — мерить нечего
  const sig = `${row.clientWidth}|${top.clientWidth}|${$("#zc-A").textContent.length}|${$("#zc-B").textContent.length}|${$("#zc-C").textContent.length}|${$$("#fRooms input").length}|${$("#likeCount").textContent.length}|${$("#hideCount").textContent.length}|${$("#hideNew").hidden ? 0 : $("#hideNew").textContent.length}|${$("#fSortBox").classList.contains("hidden") ? 1 : 0}|${String(EXPORT_PICK.size).length}`;
  if (fitToolbar._sig === sig) return;
  fitToolbar._sig = sig;
  const over = r => {
    const gap = parseFloat(getComputedStyle(r).columnGap) || 10;
    return [...r.children].reduce((s, k) => s + k.getBoundingClientRect().width, gap * (r.children.length - 1)) > r.clientWidth + 1;
  };
  TB_FOLD.flat().forEach(id => $(`#${id}`).classList.remove("ico"));
  row.classList.remove("tight");
  for (const group of TB_FOLD) {
    if (!over(row)) break;
    group.forEach(id => $(`#${id}`).classList.add("ico"));
  }
  row.classList.toggle("tight", over(row));
  top.classList.remove("tight");          // в верхней строке сворачивается подпись «Избранное»
  top.classList.toggle("tight", over(top));
}

// Кружок на свёрнутом фильтре, если он не в положении по умолчанию, и выбранное — в подсказку:
// у свёрнутого фильтра значения на экране не видно (подсказки живут в data-tip, см. initTips)
function markFilters() {
  $$("#filters .sel").forEach(l => {
    const s = l.querySelector("select");
    if (!s) return;
    l.classList.toggle("on", s.value !== s.options[0].value);
    const base = l.dataset.base || (l.dataset.base = l.getAttribute("title") || l.dataset.tip || "");
    const text = `${l.querySelector("span").textContent}: ${s.options[s.selectedIndex].text} — ${base}`;
    if (l.hasAttribute("title")) l.title = text; else l.dataset.tip = text;
  });
}

addEventListener("resize", () => { fitToolbar._sig = ""; fitToolbar(); });

function setView(v) {
  if (ZE && v !== view) { endZoneEdit(); toast("warn", "Изменение круга отменено", "Круг остался прежним"); }
  view = v;
  if (v !== "cards") PICK = null;
  $$(".nav button").forEach(b => b.classList.toggle("active", b.dataset.view === v));
  $$(".view").forEach(el => el.classList.add("hidden"));
  $(`#view-${v}`).classList.remove("hidden");
  $("#viewTitle").textContent = VIEW_TITLE[v];
  const lists = ["cards", "table", "map", "changes"].includes(v);
  if (v === "changes") markChangesSeen();
  $("#filters").classList.toggle("hidden", !lists);
  $("#fSortBox").classList.toggle("hidden", v === "table");  // в таблице сортируют кликом по заголовку колонки
  if (lists) { markFilters(); fitToolbar._sig = ""; requestAnimationFrame(fitToolbar); }  // панель только что показали — теперь её можно измерить
  $("#btnSide").classList.toggle("hidden", v !== "cards");
  $("#btnGroup").classList.toggle("hidden", v !== "cards");
  $(".main").classList.toggle("inner-scroll", v === "cards");
  if (!["cards", "table", "map"].includes(v)) renderEventFocusBar([]);
  if (v === "dashboard") { renderHeader([]); renderDashboard(); }
  else if (v === "changes") { renderHeader([]); renderChanges(); }
  else if (v === "runs") { renderHeader([]); renderRuns(); }
  else if (v === "imports") { renderHeader([]); IMP_BATCH_ID ? openImportBatch(IMP_BATCH_ID) : renderImports(); }
  else if (v === "settings") { renderHeader([]); renderSettings(); }
  else render();
  $(".main").scrollTop = 0;
  $("#cardsList").scrollTop = 0;
}

function serializeFilters() {
  return {
    src: checked("src"), zones: checked("zone"), rooms: checked("rooms"), roomsAll: ROOMS_ALL,
    pmin: $("#fPmin").value, pmax: $("#fPmax").value, amin: $("#fAmin").value,
    kmin: $("#fKmin").value, kmax: $("#fKmax").value,
    ymin: $("#fYmin").value, ymax: $("#fYmax").value,
    reno: $("#fReno").value, nb: $("#fNew").value, propType: $("#fPropType")?.value || "", st: $("#fState").value,
    active: $("#fActive").checked, noCoords: $("#fNoCoords").checked, manual: $("#fManual").checked,
    liked: $("#fLiked").checked, hiddenOnly: $("#fHidden").checked, noDis: $("#fNoDis").checked,
    text: $("#fText").value, sort: $("#fSort").value,
  };
}

function applyFilterState(s) {
  if (!s || typeof s !== "object") return;
  if (Array.isArray(s.src)) $$('input[name="src"]').forEach(i => i.checked = s.src.includes(i.value));
  if (Array.isArray(s.zones)) $$('input[name="zone"]').forEach(i => i.checked = s.zones.includes(i.value));
  if (isRoomsAllState(s)) {
    ROOMS_ALL = true;
    ROOMS_SELECTED = null;
    $$('input[name="rooms"]').forEach(i => i.checked = true);
  } else {
    const toks = s.rooms.map(normalizeRoomToken).filter(Boolean);
    ROOMS_ALL = false;
    ROOMS_SELECTED = new Set(toks);
    $$('input[name="rooms"]').forEach(i => i.checked = ROOMS_SELECTED.has(i.value));
  }
  const fRoomsEl = $("#fRooms");
  if (fRoomsEl) fRoomsEl.dataset.sig = "";
  $("#fPmin").value = s.pmin ?? "";
  $("#fPmax").value = s.pmax ?? "";
  $("#fAmin").value = s.amin ?? "";
  $("#fKmin").value = s.kmin ?? "";
  $("#fKmax").value = s.kmax ?? "";
  $("#fYmin").value = s.ymin ?? "";
  $("#fYmax").value = s.ymax ?? "";
  $("#fText").value = s.text ?? "";
  for (const [id, keyName, def] of [["fReno", "reno", ""], ["fNew", "nb", ""], ["fPropType", "propType", ""], ["fState", "st", "pass"], ["fSort", "sort", "new"]]) {
    const el = $(`#${id}`);
    if (!el) continue;
    const val = s[keyName] ?? def;
    el.value = [...el.options].some(o => o.value === val) ? val : def;
  }
  $("#fActive").checked = s.active !== false;
  $("#fNoCoords").checked = !!s.noCoords;
  $("#fManual").checked = !!s.manual;
  $("#fHidden").checked = !!s.hiddenOnly;
  $("#fLiked").checked = !s.hiddenOnly && !!s.liked;
  $("#fNoDis").checked = s.noDis !== false;
}

function saveFilterState() {
  store.set("rw.filters", JSON.stringify(serializeFilters()));
}

function restoreFilters() {
  try {
    const raw = store.get("rw.filters", "");
    if (raw) applyFilterState(JSON.parse(raw));
  } catch (e) { /* повреждённый JSON игнорируем */ }
}

function loadPresets() {
  try {
    const raw = store.get("rw.presets", "[]");
    const list = JSON.parse(raw);
    return Array.isArray(list) ? list.filter(p => p && typeof p.name === "string" && p.state && typeof p.state === "object") : [];
  } catch (e) { return []; }
}

function savePresetsList(list) {
  store.set("rw.presets", JSON.stringify(list.slice(0, 8)));
}

function sameFilterState(a, b) {
  const norm = s => JSON.stringify({
    src: [...(s.src || [])].sort(), zones: [...(s.zones || [])].sort(),
    rooms: isRoomsAllState(s) ? "*" : [...new Set((s.rooms || []).map(normalizeRoomToken).filter(Boolean))].sort(),
    pmin: String(s.pmin || ""), pmax: String(s.pmax || ""), amin: String(s.amin || ""),
    kmin: String(s.kmin || ""), kmax: String(s.kmax || ""),
    ymin: String(s.ymin || ""), ymax: String(s.ymax || ""),
    reno: String(s.reno || ""), nb: String(s.nb || ""), propType: String(s.propType || ""), st: String(s.st || "pass"),
    active: s.active !== false, noCoords: !!s.noCoords, manual: !!s.manual, liked: !!s.liked, hiddenOnly: !!s.hiddenOnly,
    noDis: s.noDis !== false, text: String(s.text || "").trim(), sort: String(s.sort || "new"),
  });
  return norm(a) === norm(b);
}

function suggestPresetName(s) {
  const parts = [];
  if (s.liked) parts.push("Избранное");
  if (s.hiddenOnly) parts.push("Скрытые");
  if (s.manual) parts.push("Объединённые");
  if (s.zones && s.zones.length && s.zones.length < 3) parts.push(s.zones.map(z => ZONE_SHORT[z]).join("+"));
  if (!isRoomsAllState(s) && s.rooms && s.rooms.length) parts.push(s.rooms.map(x => normalizeRoomToken(x) || String(x)).map(roomChipShort).join(", "));
  if (s.pmax) parts.push(`до ${s.pmax} млн`);
  else if (s.pmin) parts.push(`от ${s.pmin} млн`);
  if (s.amin) parts.push(`от ${s.amin} м²`);
  if (s.kmin && s.kmax) parts.push(`кухня ${s.kmin}–${s.kmax} м²`);
  else if (s.kmin) parts.push(`кухня от ${s.kmin} м²`);
  else if (s.kmax) parts.push(`кухня до ${s.kmax} м²`);
  if (s.ymin && s.ymax) parts.push(`${s.ymin}–${s.ymax} г.`);
  else if (s.ymin) parts.push(`от ${s.ymin} г.`);
  else if (s.ymax) parts.push(`до ${s.ymax} г.`);
  if (s.propType) parts.push(PROP_TYPES[s.propType]?.label || s.propType);
  if (s.reno) parts.push($("#fReno").options[$("#fReno").selectedIndex]?.text || "");
  if (s.text) parts.push(s.text.trim());
  return (parts.filter(Boolean).join(" · ") || "Мой фильтр").slice(0, 32);
}

let presetFormOpen = false;
function renderPresets() {
  const bar = $("#presetBar");
  if (!bar) return;
  const presets = loadPresets(), cur = serializeFilters();
  const chips = presets.map((p, idx) => {
    const active = sameFilterState(cur, p.state);
    return `<span class="preset-chip ${active ? "on" : ""}">
      <button type="button" class="preset-go" data-apply="${idx}" title="Применить набор фильтров «${esc(p.name)}»">${esc(p.name)}</button>
      <button type="button" class="preset-x" data-del="${idx}" title="Удалить набор «${esc(p.name)}»">×</button></span>`;
  }).join("");
  const right = presetFormOpen
    ? `<span class="preset-form"><input type="text" id="presetName" maxlength="32" value="${esc(suggestPresetName(cur))}" placeholder="Название набора…">
      <button type="button" class="chip on" id="presetSave">Сохранить</button>
      <button type="button" class="link sm" id="presetCancel">Отмена</button></span>`
    : (presets.length < 8
      ? `<button type="button" class="chip preset-add" id="btnPresetNew" title="Сохранить текущее сочетание фильтров как быструю кнопку">+ Сохранить фильтр</button>`
      : `<span class="meta">максимум 8 наборов</span>`);
  bar.innerHTML = `<span class="preset-lbl">Наборы:</span>${chips}${right}`;
  bar.querySelectorAll("[data-apply]").forEach(b => b.onclick = () => {
    const p = loadPresets()[+b.dataset.apply];
    if (!p) return;
    EVENT_FOCUS = null;
    applyFilterState(p.state);
    saveFilterState();
    renderPresets();
    render();
  });
  bar.querySelectorAll("[data-del]").forEach(b => b.onclick = () => {
    const list = loadPresets(), idx = +b.dataset.del, removed = list.splice(idx, 1)[0];
    if (!removed) return;
    savePresetsList(list);
    renderPresets();
    toast("ok", "Набор удалён", removed.name, {
      label: "Вернуть",
      fn: () => { const curList = loadPresets(); curList.splice(idx, 0, removed); savePresetsList(curList); renderPresets(); },
    });
  });
  const addBtn = $("#btnPresetNew");
  if (addBtn) addBtn.onclick = () => { presetFormOpen = true; renderPresets(); const inp = $("#presetName"); if (inp) { inp.focus(); inp.select(); } };
  const saveBtn = $("#presetSave"), cancelBtn = $("#presetCancel"), nameInp = $("#presetName");
  const commitPreset = () => {
    const name = (nameInp?.value || "").trim().slice(0, 32) || suggestPresetName(cur);
    const list = loadPresets().filter(p => p.name !== name);
    list.push({ name, state: cur });
    savePresetsList(list);
    presetFormOpen = false;
    renderPresets();
  };
  if (saveBtn) saveBtn.onclick = commitPreset;
  if (cancelBtn) cancelBtn.onclick = () => { presetFormOpen = false; renderPresets(); };
  if (nameInp) nameInp.onkeydown = e => {
    if (e.key === "Enter") { e.preventDefault(); commitPreset(); }
    if (e.key === "Escape") { e.preventDefault(); presetFormOpen = false; renderPresets(); }
  };
}

function resetFilters() {
  clearTimeout(_filterTimer);
  EVENT_FOCUS = null;
  SERVER_SEARCH_Q = ""; SERVER_SEARCH_KEYS = null;
  // по умолчанию всё включено, кроме посёлков, «без координат», «объединённых», «Избранного» и «Скрытых»; «исключить дизлайки» — включено
  ROOMS_ALL = true;
  ROOMS_SELECTED = null;
  $$("#filters input[type=checkbox]").forEach(i => i.checked = !(i.value === "C" || i.id === "fManual" || ["fNoCoords", "fLiked", "fHidden"].includes(i.id)));
  const fRoomsEl = $("#fRooms");
  if (fRoomsEl) fRoomsEl.dataset.sig = "";
  $("#fPmin").value = $("#fPmax").value = $("#fAmin").value = $("#fKmin").value = $("#fKmax").value = $("#fYmin").value = $("#fYmax").value = $("#fText").value = "";
  $("#fReno").value = $("#fNew").value = ""; if ($("#fPropType")) $("#fPropType").value = ""; $("#fState").value = "pass"; $("#fSort").value = "new";
  saveFilterState();
  renderPresets();
  render();
}

function setTheme(t) {
  if (t) document.documentElement.dataset.theme = t; else delete document.documentElement.dataset.theme;
  store.set("rw.theme", t);
  $$("#theme button").forEach(b => b.classList.toggle("on", b.dataset.t === t));
  if (view === "map" || sideOn()) render();
  // Цвета графиков берутся при отрисовке — после смены темы их надо нарисовать заново
  if (view === "dashboard" && typeof drawDashCharts === "function") drawDashCharts();
}

$$(".nav button").forEach(b => b.onclick = () => {
  if (b.dataset.view === "imports" && view === "imports") { IMP_BATCH_ID = null; IMP_DETAIL = null; }
  setView(b.dataset.view);
});
// «Скрытые» и «Избранное» не включаются вместе: квартира не бывает и той, и другой. Слушатели на самих
// переключателях срабатывают раньше общего на панели, поэтому список рисуется уже с одним из них
$("#fHidden").addEventListener("input", () => { if ($("#fHidden").checked) $("#fLiked").checked = false; });
$("#fLiked").addEventListener("input", () => { if ($("#fLiked").checked) $("#fHidden").checked = false; });
let _filterTimer = null;
$("#filters").addEventListener("input", e => {
  if (e.target.closest("#presetBar")) return;
  if (e.target.name === "rooms") {
    const allInputs = $$('#fRooms input[name="rooms"]');
    const checkedVals = allInputs.filter(i => i.checked).map(i => i.value);
    if (allInputs.length > 0 && checkedVals.length === allInputs.length) {
      ROOMS_ALL = true;
      ROOMS_SELECTED = null;
    } else {
      ROOMS_ALL = false;
      ROOMS_SELECTED = new Set(checkedVals);
    }
  }
  if (EVENT_FOCUS && e.target.id !== "fSort") EVENT_FOCUS = null;
  saveFilterState();
  renderPresets();
  clearTimeout(_filterTimer);
  if (["text", "search", "number"].includes(e.target.type)) {
    _filterTimer = setTimeout(() => {
      const q = ($("#fText").value || "").trim();
      if (e.target.id === "fText") {
        if (q.length < 3) {
          SERVER_SEARCH_Q = "";
          SERVER_SEARCH_KEYS = null;
          render();
          return;
        }
        const qLow = q.toLowerCase();
        const my = ++_searchSeq;
        render();
        api(`/api/listings/search?q=${encodeURIComponent(q)}`).then(res => {
          if (my !== _searchSeq) return;
          if (($("#fText").value || "").trim().toLowerCase() !== qLow) return;
          SERVER_SEARCH_Q = qLow;
          SERVER_SEARCH_KEYS = new Set((res && res.keys) || []);
          render();
        }).catch(() => {});
        return;
      }
      render();
    }, 180);
  } else render();
});
$("#btnReset").onclick = resetFilters;
$("#sources").addEventListener("mouseleave", () => renderSources(LAST_STATUS));
$("#sources").addEventListener("click", e => {
  const btn = e.target.closest("[data-continue]");
  if (!btn) return;
  e.preventDefault();
  e.stopPropagation();
  const rid = btn.dataset.runId ? +btn.dataset.runId : undefined;
  continueRun({ source: btn.dataset.continue, run_id: rid }, btn);
});
$("#btnRun").onclick = async () => {
  const sources = $$(".src-run:checked").map(i => i.value);
  if (!sources.length) return toast("warn", "Не выбраны сайты", "Включите хотя бы один источник");
  const r = await post("/api/run", { sources });
  if (r.started.length) {
    Object.values(LAST_STATUS).forEach(st => { if (st && !st.running) st.can_continue = false; });
    Object.values(LASTRUN).forEach(st => { if (st) st.can_continue = false; });
    r.started.forEach(k => {
      LAST_STATUS[k] = { ...(LAST_STATUS[k] || {}), running: true, state: "running", can_continue: false };
    });
    renderSources(LAST_STATUS);
    if (view === "runs") renderRuns();
    toast("ok", "Сбор запущен", r.started.map(k => SRC[k]).join(", "));
  } else toast("warn", "Уже идёт", "Выбранные сайты уже собираются");
};
$("#btnStop").onclick = () => {
  post("/api/stop", {});
  syncRunButtons(LAST_STATUS);
  toast("warn", "Останавливаю сбор", "Текущая страница будет дочитана");
};
$("#jToggle").onclick = () => { $("#journal").classList.toggle("collapsed"); $("#jDot").classList.add("hidden"); };
if ($("#jFilters")) {
  $("#jFilters").addEventListener("click", e => {
    const srcBtn = e.target.closest("[data-j-src]");
    if (srcBtn) {
      const s = srcBtn.dataset.jSrc;
      if (J_SRCS.has(s)) J_SRCS.delete(s);
      else J_SRCS.add(s);
      srcBtn.classList.toggle("on", J_SRCS.has(s));
      applyJournalFilter();
      return;
    }
    if (e.target.closest("#jWarnOnly")) {
      J_WARN_ONLY = !J_WARN_ONLY;
      $("#jWarnOnly").classList.toggle("on", J_WARN_ONLY);
      applyJournalFilter();
    }
  });
}
if ($("#lanBtn")) $("#lanBtn").onclick = () => openLanModal();
if ($("#lanHistBtn")) $("#lanHistBtn").onclick = () => toggleLanDrawer();
if ($("#lanDrawerBackdrop")) {
  let _lanBdDown = false;
  $("#lanDrawerBackdrop").addEventListener("mousedown", e => { _lanBdDown = (e.target === $("#lanDrawerBackdrop")); });
  $("#lanDrawerBackdrop").addEventListener("click", e => {
    const ok = _lanBdDown && e.target === $("#lanDrawerBackdrop");
    _lanBdDown = false;
    if (ok) closeLanDrawer();
  });
}
document.addEventListener("keydown", e => {
  if (e.key === "Escape" && LAN_HIST_OPEN) {
    closeLanDrawer();
  }
});
$("#jClose").onclick = () => $("#journal").classList.add("collapsed");
$("#btnSide").onclick = () => setSide(!sideOn());
$("#btnGroup").onclick = () => setGroup(!groupOn());
initExportMenu();
$("#brand").onclick = aboutBox;
$$("#theme button").forEach(b => b.onclick = () => setTheme(b.dataset.t));
$("#cardsList").addEventListener("mouseover", e => {
  const c = e.target.closest(".card");
  if (c && c.dataset.id !== hl) highlight(c.dataset.id, false);
});
$("#cardsList").addEventListener("click", e => {
  if (e.target.closest(".merge-cancel")) { e.preventDefault(); cancelMerge(); return; }
  if (e.target.closest(".exp-add-liked")) { e.preventDefault(); addLikedToExport(); return; }
  if (e.target.closest(".exp-add-filter")) { e.preventDefault(); addFilteredToExport(); return; }
  if (e.target.closest(".exp-clear")) { e.preventDefault(); clearExportPick(); return; }
  if (e.target.closest(".exp-go-file")) { e.preventDefault(); exportCardsFlow(); return; }
  if (e.target.closest(".exp-go-lan")) { e.preventDefault(); exportCardsToLan(); return; }
  const c = e.target.closest(".card");
  if (!c) return;
  if (e.target.closest(".spot-x")) { e.preventDefault(); clearSpotlight(); return; }
  if (c.classList.contains("picked")) { PICK = null; CARD_DOM.delete(c.dataset.id); c.classList.remove("picked"); c.querySelector(".pick-note")?.remove(); }
  const eb = e.target.closest(".export-btn");
  if (eb) { e.preventDefault(); toggleExportPick(c.dataset.id); return; }
  if (e.target.closest(".spotlight-btn")) { e.preventDefault(); spotlightObject(c.dataset.id); return; }
  const mark = e.target.closest(".heart");
  if (mark) { e.preventDefault(); (mark.classList.contains("dis") ? toggleDislike : toggleLike)(c.dataset.id, mark); return; }
  if (e.target.closest(".keep-hidden")) { e.preventDefault(); keepHidden(c.dataset.id); return; }
  const um = e.target.closest(".unmerge-btn");
  if (um) { e.preventDefault(); unmergeObject(c.dataset.id, um); return; }
  const mb = e.target.closest(".merge-btn");
  if (mb) { e.preventDefault(); toggleMerge(c.dataset.id, mb); return; }
  if (e.target.closest(".note-btn")) { e.preventDefault(); openObject(c.dataset.id, true); return; }
  if (e.target.closest(".pin")) {
    if (!sideOn()) setSide(true);
    highlight(c.dataset.id, true);
    return;
  }
  if (e.target.closest("a, button, input, select, summary, .card-imp-notes")) return;
  if (c.classList.contains("spotlighted")) clearSpotlight();
  openObject(c.dataset.id);  // окно объекта: история цен по каждому сайту
});

// Таблица и изменения → карточка в подборке: открыть, прокрутить и подсветить
function goToCard(id) {
  PICK = id;
  setView("cards");
  setTimeout(() => {
    const el = document.querySelector(`.card[data-id="${CSS.escape(id)}"]`);
    if (el) el.scrollIntoView({ block: "center", behavior: "smooth" });
    highlight(id, false);
  }, 80);
}

// старт — после загрузки всех скриптов (dash.js подключается после app.js)
function openLanShareSessionModal(peerId, peerName) {
  const sName = (SETTINGS && SETTINGS.session_name) || "Текущая сессия";
  const rName = (SETTINGS && SETTINGS.region && SETTINGS.region.display_name) || "—";
  $("#modalBody").innerHTML = `<div class="imp-preview" id="lanShareSessWin">
    <h3>Поделиться сессией «${esc(sName)}»</h3>
    <div class="meta" style="margin-bottom:8px">Получатель: <b>${esc(peerName || peerId)}</b> · Регион: <b>${esc(rName)}</b>. Границы A/B/C, фильтры и адреса сайтов передаются всегда.</div>
    <div class="lm-items">
      <label class="lm-item"><input type="checkbox" class="ls-opt" data-sk="include_db" checked><span class="lm-item-body"><b>База объявлений</b><i>Включая историю цен и объекты</i></span></label>
      <label class="lm-item"><input type="checkbox" class="ls-opt" data-sk="include_images" checked><span class="lm-item-body"><b>Фотографии</b><i>Передаются вместе с базой</i></span></label>
      <label class="lm-item"><input type="checkbox" class="ls-opt" data-sk="include_likes" checked><span class="lm-item-body"><b>♥ Лайки (Избранное)</b></span></label>
      <label class="lm-item"><input type="checkbox" class="ls-opt" data-sk="include_dislikes" checked><span class="lm-item-body"><b>👎 Дизлайки (Скрытые)</b></span></label>
      <label class="lm-item"><input type="checkbox" class="ls-opt" data-sk="include_notes" checked><span class="lm-item-body"><b>✎ Личные заметки</b></span></label>
      <label class="lm-item"><input type="checkbox" class="ls-opt" data-sk="include_merges" checked><span class="lm-item-body"><b>🔗 Ручные объединения</b></span></label>
    </div>
    <div class="confirm-acts">
      <button type="button" class="btn-sec" data-c="cancel">Отмена</button>
      <button type="button" class="btn-pri" id="btnLanShareSessGo">Отправить сессию</button>
    </div>
  </div>`;
  $("#modal").classList.remove("hidden");
  $('#modalBody [data-c="cancel"]').onclick = () => openLanModal();
  $("#btnLanShareSessGo").onclick = async () => {
    const btn = $("#btnLanShareSessGo"); btn.disabled = true; btn.textContent = "Отправляю…";
    const options = {};
    $$("#lanShareSessWin .ls-opt").forEach(c => { options[c.dataset.sk] = !!c.checked; });
    try {
      const r = await post("/api/lan/share/session", { peer_id: peerId, options });
      closeModal();
      toast("ok", `Сессия «${r.session_name}» отправлена`, `Получателю «${r.peer.name}» отправлено объявл.: ${fmt(r.counts?.listings || 0)}, фото: ${fmt(r.sent_images || 0)}`);
    } catch (e) {
      toast("warn", "Не удалось передать сессию", e.message);
      btn.disabled = false; btn.textContent = "Отправить сессию";
    }
  };
}

document.addEventListener("DOMContentLoaded", async () => {
  const on = store.get("rw.sideMap", "1") !== "0";
  SHOW_BC = store.get("rw.showBC", "0") === "1";
  $("#split").classList.toggle("with-map", on);
  $("#btnSide").classList.toggle("active", on);
  $("#btnGroup").classList.toggle("active", store.get("rw.group", "1") !== "0");
  initGutter();
  initTips();
  $$("#theme button").forEach(b => b.classList.toggle("on", b.dataset.t === store.get("rw.theme", "")));
  renderSources({});
  await loadSettings();
  await loadSessions();
  const sBtn = $("#sessionBtn"), sMenu = $("#sessionMenu");
  if (sBtn && sMenu) {
    sBtn.onclick = ev => { ev.stopPropagation(); sMenu.classList.toggle("hidden"); if (!sMenu.classList.contains("hidden")) loadSessions(); };
    document.addEventListener("click", ev => { if (!ev.target.closest("#sessionSwitcher")) sMenu.classList.add("hidden"); });
  }
  try {
    for (const r of (await api("/api/runs")).reverse())
      LASTRUN[r.source] = { state: r.status, message: r.message, finished: r.finished, running: false, can_continue: !!r.can_continue, run_id: r.id };
  } catch (e) { /* нет прогонов */ }
  renderSources({});
  restoreFilters();
  renderPresets();
  setView("dashboard");
  await loadData();
  initAuto();
  initSound();
  updateChangesBadge();
  const impInp = $("#impFileInput");
  if (impInp) impInp.onchange = async () => {
    const file = impInp.files && impInp.files[0];
    if (!file) return;
    try {
      const res = await api(`/api/imports/upload?name=${encodeURIComponent(file.name)}`, {
        method: "POST",
        headers: { "Content-Type": "application/octet-stream", "X-Filename": encodeURIComponent(file.name) },
        body: file,
      });
      openImportPreviewModal(res.path, res.preview);
    } catch (e) {
      toast("warn", "Не удалось открыть пакет", e.message || String(e));
    } finally {
      impInp.value = "";
    }
  };
  poll();
});

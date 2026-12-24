"use strict";
// Дашборд, экран «Изменения», окно объекта с графиком цен, автообновление, всплывающие подсказки.
// Использует общие функции и данные из app.js (ALL, OBJS, SRC, fmt, mln, esc, api, post, …).

const KIND = {
  new: { label: "новое", cls: "k-new", tip: "Объявление появилось на сайте" },
  removed: { label: "снято", cls: "k-removed", tip: "Объявление снято с продажи" },
  returned: { label: "вернулось", cls: "k-ret", tip: "Объявление снова в продаже" },
  down: { label: "подешевело", cls: "k-down", tip: "Цена снижена" },
  up: { label: "подорожало", cls: "k-up", tip: "Цена повышена" },
};
const isDark = () => document.documentElement.dataset.theme === "dark" ||
  (!document.documentElement.dataset.theme && matchMedia("(prefers-color-scheme: dark)").matches);
// Категориальная палитра (12 различимых цветов; первые 3 сохраняют привычные цвета графиков событий)
const SERIES = () => isDark()
  ? ["#3987e5", "#d95926", "#199e70", "#c98500", "#a855f7", "#06b6d4", "#ec4899", "#84cc16", "#f97316", "#6366f1", "#14b8a6", "#eab308"]
  : ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#7c3aed", "#0891b2", "#db2777", "#65a30d", "#ea580c", "#4f46e5", "#0d9488", "#ca8a04"];
const ALL_LINE_COLOR = () => isDark() ? "#f1f5f9" : "#111827";
const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const charts = {};

const GROUP_META = {
  "flat:0": { label: "Студии", short: "Студии", order: 0 },
  "flat:1": { label: "1-комнатные", short: "1-комн.", order: 1 },
  "flat:2": { label: "2-комнатные", short: "2-комн.", order: 2 },
  "flat:3": { label: "3-комнатные", short: "3-комн.", order: 3 },
  "flat:4": { label: "4-комнатные", short: "4-комн.", order: 4 },
  "flat:5+": { label: "5+ комнатные", short: "5+ комн.", order: 5 },
  "flat:other": { label: "Квартиры (без комн.)", short: "Квартиры", order: 6 },
  "house": { label: "Дома", short: "Дома", order: 10 },
  "townhouse": { label: "Таунхаусы", short: "Таунхаусы", order: 11 },
  "dacha": { label: "Дачи", short: "Дачи", order: 12 },
  "land": { label: "Участки", short: "Участки", order: 13 },
  "other": { label: "Прочее", short: "Прочее", order: 20 },
};
function objGroupKey(o) {
  const pt = String((o && o.property_type) || "flat").trim().toLowerCase();
  if (pt === "flat") {
    const r = o && o.rooms;
    if (r == null || r === "") return "flat:other";
    const rn = +r;
    if (rn === 0) return "flat:0";
    if (rn >= 1 && rn <= 4) return `flat:${rn}`;
    if (rn >= 5) return "flat:5+";
    return "flat:other";
  }
  return ["house", "townhouse", "dacha", "land"].includes(pt) ? pt : "other";
}
function groupLabel(gk, short = false) {
  const m = GROUP_META[gk];
  if (m) return short ? m.short : m.label;
  return gk;
}

function chartBase() {
  return {
    responsive: true, maintainAspectRatio: false, animation: false,
    interaction: { mode: "index", intersect: false },
    plugins: {
      legend: { position: "top", align: "start", labels: { boxWidth: 10, boxHeight: 10, usePointStyle: true, color: css("--ink-2"), font: { family: "Manrope", weight: 600 } } },
      tooltip: { backgroundColor: css("--surface"), titleColor: css("--ink"), bodyColor: css("--ink-2"), borderColor: css("--line-2"), borderWidth: 1,
        padding: 10, titleFont: { family: "Manrope", weight: 700 }, bodyFont: { family: "Manrope" }, usePointStyle: true },
    },
    scales: {
      x: { grid: { display: false }, ticks: { color: css("--muted"), font: { family: "Manrope" }, maxRotation: 0, autoSkipPadding: 16 }, border: { color: css("--line-2") } },
      y: { grid: { color: css("--line") }, ticks: { color: css("--muted"), font: { family: "Manrope" } }, border: { display: false } },
    },
  };
}

// Табличный вид графика: те же значения цифрами (обязателен, т.к. часть цветов ниже 3:1 на светлом фоне)
function chartTable(id, labels, series, yFmt, head = "Проверка") {
  const box = document.getElementById(`${id}-tbl`);
  if (!box) return;
  box.innerHTML = `<table class="grid compact"><thead><tr><th>${esc(head)}</th>${series.map(s => `<th class="num">${esc(s.label)}</th>`).join("")}</tr></thead>
    <tbody>${labels.map((l, k) => `<tr><td>${esc(l)}</td>${series.map(s => `<td class="num">${s.data[k] == null ? "—" : yFmt(s.data[k])}</td>`).join("")}</tr>`).reverse().join("")}</tbody></table>`;
}

// xs — время каждой точки: ось становится настоящей шкалой времени, и проверки стоят там, когда они были
function lineChart(id, labels, series, yFmt, xs = null) {
  chartTable(id, labels, series, yFmt);
  if (charts[id]) charts[id].destroy();
  const el = document.getElementById(id);
  if (!el) return;
  const colors = SERIES();
  const opt = chartBase();
  opt.scales.y.ticks.callback = yFmt;
  opt.plugins.tooltip.callbacks = { label: c => ` ${c.dataset.label}: ${yFmt(c.parsed.y)}` };
  if (xs && xs.length) {
    const a = xs[0], b = xs[xs.length - 1], pad = Math.max((b - a) * 0.02, 9e5);  // воздух по краям: крайние точки не липнут к оси
    const tk = timeTicks(a, b);
    Object.assign(opt.scales.x, { type: "linear", min: a - pad, max: b + pad,
      afterBuildTicks: ax => { ax.ticks = tk.ticks.map(value => ({ value })); } });
    Object.assign(opt.scales.x.ticks, { callback: tk.fmt, autoSkip: false, includeBounds: false });
    opt.plugins.tooltip.callbacks.title = it => tsLabel(it[0].parsed.x);
  }
  charts[id] = new Chart(el, {
    type: "line",
    data: { labels: xs ? undefined : labels, datasets: series.map((s, i) => {
      const col = s.color || colors[i % colors.length];
      return {
        label: s.label,
        data: xs ? s.data.map((y, k) => ({ x: xs[k], y })) : s.data,
        borderColor: col,
        backgroundColor: col,
        borderWidth: 2,
        pointRadius: labels.length < 12 ? 3 : 0,
        pointHoverRadius: 5,
        tension: .25,
        spanGaps: true,
        ...(s.ds || {}),
      };
    }) },
    options: opt,
  });
}

// Столбики одной проверки стоят друг на друге: проверок бывают десятки, и рядом они выходили бы
// в пару пикселей шириной. Зазор между столбиками — за счёт ширины самого столбика (barPercentage),
// а не рамки его же цветом фона: такая рамка на узком столбике съедала всю заливку, и цвета не было видно.
function barChart(id, labels, series, yFmt, o = {}) {
  chartTable(id, labels, series, yFmt, o.head);
  if (charts[id]) charts[id].destroy();
  const el = document.getElementById(id);
  if (!el) return;
  const colors = SERIES();
  const opt = chartBase();
  opt.scales.y.ticks.callback = yFmt;
  opt.scales.y.ticks.precision = 0;
  opt.scales.x.stacked = opt.scales.y.stacked = true;
  opt.plugins.tooltip.callbacks = { label: c => ` ${c.dataset.label}: ${yFmt(c.parsed.y)}` };
  if (o.titles) opt.plugins.tooltip.callbacks.title = it => o.titles[it[0].dataIndex];
  const slot = Math.max(1, el.clientWidth - 48) / Math.max(1, labels.length);  // место под один столбик
  charts[id] = new Chart(el, {
    type: "bar",
    data: { labels, datasets: series.map((s, i) => ({ label: s.label, data: s.data, backgroundColor: colors[i],
      borderRadius: slot >= 8 ? 3 : 0, maxBarThickness: 26, categoryPercentage: 0.82, barPercentage: 0.96 })) },
    options: opt,
  });
}

const DF_DASH_TS = new Intl.DateTimeFormat("ru-RU", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
const DF_DASH_DAY = new Intl.DateTimeFormat("ru-RU", { day: "numeric", month: "short" });
const DF_DASH_MON = new Intl.DateTimeFormat("ru-RU", { month: "short", year: "2-digit" });
const DF_DASH_HR = new Intl.DateTimeFormat("ru-RU", { hour: "2-digit", minute: "2-digit" });
const tsLabel = t => DF_DASH_TS.format(new Date(t));
const pct = (a, b) => (a && b ? (100 * (a - b) / b) : null);

// ---------- шкала времени ----------
// Время на графиках идёт равномерно: точка стоит там, когда проверка случилась на самом деле.
// Пока промежутки были равными, десять проверок за день занимали больше места, чем неделя без них.
const HOUR = 36e5, DAY = 864e5, WEEK = 7 * DAY;
const TICK_STEPS = [HOUR, 2 * HOUR, 3 * HOUR, 6 * HOUR, 12 * HOUR, DAY, 2 * DAY, WEEK, 2 * WEEK];
const midnight = t => { const d = new Date(t); d.setHours(0, 0, 0, 0); return +d; };
const weekStart = t => { const d = new Date(midnight(t)); d.setDate(d.getDate() - ((d.getDay() + 6) % 7)); return +d; };
const monthStart = t => { const d = new Date(midnight(t)); d.setDate(1); return +d; };
const addMonths = (t, n) => { const d = new Date(t); d.setMonth(d.getMonth() + n); return +d; };
const dayLabel = t => DF_DASH_DAY.format(new Date(t));
const monthLabel = t => DF_DASH_MON.format(new Date(t)).replace(" г.", "");
const hourLabel = t => DF_DASH_HR.format(new Date(t));

// Подписи оси: круглые часы, дни или месяцы — столько, чтобы читались (не больше восьми)
function timeTicks(min, max) {
  const span = Math.max(max - min, HOUR);
  const out = [];
  if (span > 100 * DAY) {
    const step = Math.max(1, Math.round(span / DAY / 30 / 7));
    for (let t = monthStart(min); t <= max; t = addMonths(t, step)) if (t >= min) out.push(t);
    if (!out.length) out.push(min);
    return { ticks: out, fmt: monthLabel };
  }
  const step = TICK_STEPS.find(s => span / s <= 7) || 30 * DAY;
  for (let t = midnight(min); t <= max; t += step) if (t >= min) out.push(t);
  if (!out.length) out.push(min);
  return { ticks: out, fmt: step >= DAY ? dayLabel : t => (new Date(t).getHours() ? hourLabel(t) : dayLabel(t)) };
}
const signed = (v, d = 1) => v == null ? "" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(d)}%`;

// ---------- дашборд ----------
// Период, за который графики показывают проверки рынка (число дней или «всё время»)
const DASH_PERIODS = [["3", "3 дня"], ["7", "Неделя"], ["30", "Месяц"], ["182", "Полгода"], ["365", "Год"], ["all", "Всё время"]];
let DASH_PERIOD = store.get("rw.dashPeriod", "all"), DASH_S = [], DASH_D = null;
// Только внутри зоны A: все блоки пересчитываются по объектам в зоне A
let DASH_ZONE = store.get("rw.dashZone", "0") === "1";
// Скрытые объекты (👎) не попадают в списки дашборда — «Подешевели» и «Самые выгодные».
// Медианы и графики рынка считаются по всем: рынок от того, что объект вам не понравился, не меняется
let DASH_NODIS = store.get("rw.dashNoDis", "1") === "1";
// Движение рынка: по умолчанию столбик — день (неделя, месяц на длинном периоде), по кнопке — проверка
let DASH_EV_SCANS = store.get("rw.dashEvScans", "0") === "1";

// Динамические подписи текущего региона и зон (для любого города/территории)
const regShort = () => (SETTINGS && SETTINGS.region && SETTINGS.region.short_name) || "Город";
const regIn = () => (SETTINGS && SETTINGS.region && SETTINGS.region.in_name) || regShort();
const zoneAShort = () => (ZONE_SHORT && ZONE_SHORT.A) || "Зона A";
const zoneBShort = () => (ZONE_SHORT && ZONE_SHORT.B) || regShort();
const onlyFlats = () => { const pts = (SETTINGS && SETTINGS.filters && SETTINGS.filters.property_types) || ["flat"]; return pts.length === 1 && pts[0] === "flat"; };

// Что показывает каждый блок и как его читать (подсказка на заголовке блока)
const DASH_TIP = {
  rooms: z => `Как меняется типичная цена объекта ${z ? `в зоне A (${zoneAShort()})` : `в ${regIn()} (зоны A и B)`}.
Каждая точка — одна проверка рынка после сбора. Тонкие линии — медиана по каждому найденному типу и комнатности. Выделенная толстая линия «Все» — общая медиана по всем подходящим объектам.
Рост линии — недвижимость дорожает. Резкий скачок одной точки обычно значит, что в выборку пришло или из неё ушло несколько дорогих или дешёвых объектов, — смотрите на общий наклон, а не на отдельную точку.`,
  ppm: z => z ? `Медианная цена квадратного метра в зоне A (${zoneAShort()}): для всех объектов с площадью и отдельно по найденным типам/комнатностям (участки в ₽/сот. сюда не входят).
Цена м² сравнивает объекты разной площади честнее, чем цена целиком.`
    : `Медианная цена квадратного метра: по всей территории ${regShort()} (A+B), в зоне A (${zoneAShort()}) и в зоне B (${zoneBShort()}).
Расстояние между линиями A и B — надбавка за расположение в зоне A. Цена м² сравнивает объекты разной площади честнее, чем цена целиком.`,
  events: z => `Что произошло на рынке ${z ? "в зоне A " : ""}между соседними проверками:
• новые — появились новые объявления;
• снятые — сайт подтвердил, что объявление снято (статус на странице или страница удалена);
• смена цены — продавец изменил цену (чаще снижает).
Много новых — предложение растёт; много снятых — объекты продаются или уходят с рынка; много смен цены — продавцы торгуются. Первичная загрузка сайта не считается.
Столбик — день целиком (на длинном периоде — неделя или месяц): все проверки за него сложены, и пустые дни видно как пустые. Кнопка «по проверкам» разбирает их обратно по сборам.`,
  count: z => z ? `Сколько подходящих объектов в продаже в зоне A (${zoneAShort()}) в момент каждой проверки: всего (жирная линия) и по найденным типам/комнатностям.
Дубли с разных сайтов считаются одним объектом. Падение — предложение сокращается, рост — новых больше, чем уходит.`
    : `Сколько подходящих объектов в продаже в момент каждой проверки: по всей территории ${regShort()} (A+B) и в зоне A (${zoneAShort()}).
Дубли с разных сайтов считаются одним объектом. Падение — предложение сокращается (объекты продаются), рост — новых больше, чем уходит.`,
  drops: z => `Объекты ${z ? "в зоне A " : ""}, которые сильнее всего подешевели за выбранный период графиков (если объявление появилось позже начала периода — с момента появления).
Снижение цены — признак продавца, готового торговаться: здесь стоит звонить первыми. «на рынке» — сколько дней объект в базе. Клик — карточка в подборке.`,
  slice: z => `Текущие медианы по подходящим объектам ${z ? `в зоне A (${zoneAShort()})` : `в ${regIn()} (A+B)`} для каждого найденного типа и комнатности: сколько объектов в продаже, типичная цена, цена за м² (для участков — за сотку) и площадь.${z ? "" : `\nПоследние две колонки — медиана ₽/м² (или ₽/сот. для участков) в зоне A (${zoneAShort()}) и в зоне B (${zoneBShort()}).`}
Строка «Все» — по всем объектам вместе.`,
  sources: z => `Сколько объявлений собрано с каждого сайта${z ? " в зоне A" : ""}: активных, подходящих под параметры поиска, сколько объектов ${z ? "в зоне A" : `в ${regIn()}`} есть на этом сайте, сколько снято за всё время, и как прошёл последний сбор.
Один объект может быть на нескольких сайтах, поэтому сумма по сайтам больше числа объектов.`,
  deals: z => `Объекты ${z ? "в зоне A " : ""}с ценой м² (для участков — ценой сотки) ниже медианы для такого же типа (и комнатности для квартир) в той же зоне — сравнение минимум с тремя похожими.
«к рынку» — на сколько процентов дешевле. Сильно дешевле рынка бывает из-за состояния, этажа, расположения или ошибки в объявлении — проверьте карточку. Клик — карточка в подборке.`,
  likes: z => `Объекты, отмеченные ♥${z ? " (только в зоне A)" : ""}: сколько ещё в продаже и сколько снято, как изменилась цена с момента появления в базе и насколько цена м² (или сотки для участков) отличается от рынка того же типа и зоны.`,
};

const dcHead = (title, meta, tip, tbl, extra = "") => `<div class="dc-head" title="${esc(tip)}"><h3>${title}<i class="info" aria-hidden="true">i</i></h3>
  <span class="meta">${meta}${extra}${tbl ? ` <button class="link sm" data-tbl="${tbl}" title="Показать значения таблицей">таблица</button>` : ""}</span></div>`;
const chartCard = (id, cls, title, meta, tip, extra = "") => `<div class="panel dash-card ${cls}">${dcHead(title, meta, tip, id, extra)}
  <div class="chart-box"><canvas id="${id}"></canvas></div><div class="chart-tbl hidden" id="${id}-tbl"></div></div>`;

// Срез снимка рынка в текущем режиме: территория (A+B) или только зона A
const part = s => DASH_ZONE ? (s && s.a) || {} : { all: s && s.city, rooms: s && s.rooms, groups: s && s.groups, sources: s && s.sources, multi: s && s.multi };
const partAll = s => part(s).all || {};
const partRooms = (s, n) => (part(s).rooms || {})[n] || {};
function partGroups(s) {
  const p = part(s);
  if (p.groups && typeof p.groups === "object" && Object.keys(p.groups).length) return p.groups;
  const out = {};
  const rm = p.rooms || {};
  for (const k of Object.keys(rm)) {
    if (rm[k] && rm[k].count) out[`flat:${k}`] = rm[k];
  }
  return out;
}
function activeGroupKeys(S, last) {
  const set = new Set();
  for (const s of [...(S || []), last].filter(Boolean)) {
    const g = partGroups(s);
    for (const [k, v] of Object.entries(g)) {
      if (v && v.count > 0) set.add(k);
    }
  }
  return [...set].sort((a, b) => ((GROUP_META[a]?.order ?? 99) - (GROUP_META[b]?.order ?? 99)) || a.localeCompare(b));
}
const partEvents = s => (DASH_ZONE ? s.events_a : s.events) || {};

async function renderDashboard() {
  const el = $("#view-dashboard");
  try { DASH_D = await api(`/api/dashboard?days=${DASH_PERIOD === "all" ? 0 : DASH_PERIOD}`); } catch (e) { el.innerHTML = `<div class="empty"><b>Не удалось загрузить сводку</b>${esc(e.message)}</div>`; return; }
  if (view !== "dashboard") return;
  paintDashboard();
}

// Первый запуск: в базе нет ни одного объявления — вместо пустого дашборда краткая инструкция
function startScreen(el) {
  const f = (SETTINGS && SETTINGS.filters) || {};
  const pts = Array.isArray(f.property_types) && f.property_types.length ? f.property_types : ["flat"];
  const ptDesc = pts.length === 1 && pts[0] === "flat"
    ? ((f.rooms || []).length ? `${f.rooms.join(", ")}-комнатные` : "любые квартиры")
    : pts.map(p => (PROP_TYPES[p]?.label || p).toLowerCase()).join(", ");
  const what = [ptDesc,
                f.price_min || f.price_max ? `${mln(f.price_min)}–${mln(f.price_max)} млн ₽` : "любая цена",
                f.area_min ? `от ${f.area_min} м²` : null].filter(Boolean).join(", ");
  el.innerHTML = `
    <div class="start">
      <div class="panel start-hero">
        <img src="/static/icon.png" alt="">
        <div>
          <h2>С чего начать</h2>
          <p>RealtyWatch следит за ${onlyFlats() ? "квартирами" : "недвижимостью"} в ${esc(regIn())} на ЦИАН, Авито и Яндекс Недвижимости: собирает объявления,
            сводит один и тот же объект с разных сайтов в единую карточку, хранит историю цен и показывает, что изменилось
            с прошлой проверки. База пока пуста — вот три шага до первых цифр.</p>
        </div>
      </div>
      <ol class="start-steps">
        <li class="panel"><span class="n">1</span>
          <h3>Проверьте, что ищем</h3>
          <p>Типы, комнаты, цена, площадь, ремонт и границы зон A/B/C на карте — в настройках.
            Сейчас: <b>${esc(what)}</b>.</p>
          <button class="btn-sec" data-go="settings">Открыть настройки</button></li>
        <li class="panel"><span class="n">2</span>
          <h3>Запустите сбор</h3>
          <p>Отметьте сайты слева и нажмите «Запустить» — или прямо отсюда. Первый сбор идёт 10–30 минут: программа
            читает выдачу и открывает каждое объявление. Авито иногда показывает проверку — пазл программа проходит
            сама, а если попросят другое, позовёт вас звуком.</p>
          <button class="btn-run" data-run><svg viewBox="0 0 24 24"><path d="M8 5.5v13l10.5-6.5z"/></svg>Запустить сбор</button></li>
        <li class="panel"><span class="n">3</span>
          <h3>Смотрите, что нашлось</h3>
          <p>«Подборка» — карточки с фото и картой, «Таблица» — всё списком, «Карта» — точки по зонам,
            «Изменения» — новое, снятое и смена цены. Клик по карточке открывает историю цен по каждому сайту.</p></li>
      </ol>
      <div class="panel start-more">
        <h3>Что дальше</h3>
        <ul>
          <li><b>Автообновление</b> слева повторяет сбор по таймеру — даже когда окно свёрнуто в трей.</li>
          <li><b>Графики</b> этого экрана строятся по проверкам: после первого сбора появятся цифры, после второго — линии.</li>
          <li><b>♥ Избранное</b>: отметьте объект в подборке — его цена и динамика будут здесь, на виду.</li>
          <li><b>Зона A</b> на карте — ваш район (круг или полигон): по ней считается отдельный срез рынка.</li>
          <li><b>Вся база</b> лежит в папке программы; в настройках есть экспорт и импорт одним файлом.</li>
        </ul>
      </div>
    </div>`;
  el.querySelector("[data-go]").onclick = () => setView("settings");
  el.querySelector("[data-run]").onclick = () => $("#btnRun").click();
}

function paintDashboard() {
  const el = $("#view-dashboard"), d = DASH_D, Z = DASH_ZONE;
  if (!Object.keys(d.sources || {}).length) return startScreen(el);  // в базе ни одного объявления
  const S = d.snapshots, R = d.recent || S, last = R[R.length - 1], prev = R[R.length - 2];
  const cur = partAll(last), pcur = partAll(prev);
  const e24 = Z ? d.events_24h_a : d.events_24h, e7 = Z ? d.events_7d_a : d.events_7d;
  const where = Z ? "в зоне A" : `в ${regIn()}`;
  const kpi = (val, label, tip, delta, cls = "") => `<div class="kpi ${cls}" title="${esc(tip)}"><b>${val}</b><span>${label}</span>${delta ? `<em class="${delta.startsWith("−") ? "neg" : "pos"}">${delta}</em>` : ""}</div>`;
  const delta = (a, b) => (a != null && b ? signed(pct(a, b)) : "");
  const srcRows = ["cian", "avito", "yandex"].map(s => {
    const x = d.sources[s] || {}, r = d.last_runs[s] || {};
    return `<tr title="${esc(`${SRC[s]}: последний сбор ${r.started ? tsLabel(r.started) : "—"} — ${r.message || "ещё не было"}`)}">
      <td><i class="sdot ${s}"></i> ${SRC[s]}</td><td class="num">${(Z ? x.active_a : x.active) ?? 0}</td><td class="num">${(Z ? x.passing_a : x.passing) ?? 0}</td>
      <td class="num">${(part(last).sources || {})[s] ?? "—"}</td><td class="num">${(Z ? x.removed_a : x.removed) ?? 0}</td>
      <td class="last-run"><span class="st-badge ${r.status || ""}" title="${esc(STATE_TIP[r.status] || "")}">${STATE[r.status] || r.status || "—"}</span><small>${r.finished ? tsLabel(r.finished) : ""}</small></td></tr>`;
  }).join("");
  const rz = (z, k) => (last && last.zones && last.zones[z]) ? last.zones[z][k] : null;
  const lastGroups = partGroups(last);
  const gKeys = activeGroupKeys(S, last);
  const onlyFlatGroups = gKeys.length > 0 && gKeys.every(k => k.startsWith("flat:"));
  const chRoomsTitle = (onlyFlats() && onlyFlatGroups) || (onlyFlatGroups && gKeys.length <= 3)
    ? "Медианная цена по комнатности"
    : "Медианная цена по типам и комнатам";
  const sliceRows = gKeys.length ? gKeys.map(gk => {
    const g = lastGroups[gk] || {};
    const isLand = gk === "land";
    const ppmVal = isLand ? (g.median_pps != null ? `${fmt(g.median_pps)} ₽/сот.` : "—") : fmt(g.median_ppm);
    const sizeVal = isLand ? (g.median_plot_area != null ? `${fmtSot(g.median_plot_area)} сот.` : "—") : (g.median_area ?? "—");
    const zaVal = isLand ? (groupZoneMetric(gk, "A") != null ? `${fmt(groupZoneMetric(gk, "A"))} ₽/сот.` : "—") : fmt(groupZoneMetric(gk, "A"));
    const zbVal = isLand ? (groupZoneMetric(gk, "B") != null ? `${fmt(groupZoneMetric(gk, "B"))} ₽/сот.` : "—") : fmt(groupZoneMetric(gk, "B"));
    return `<tr><td>${esc(groupLabel(gk, false))}</td><td class="num">${g.count ?? 0}</td><td class="num">${mln(g.median_price)}</td>
      <td class="num">${ppmVal}</td><td class="num">${sizeVal}</td>
      ${Z ? "" : `<td class="num">${zaVal}</td><td class="num">${zbVal}</td>`}</tr>`;
  }).join("") : `<tr><td colspan="${Z ? 5 : 7}" class="meta">Пока нет данных</td></tr>`;
  const scope = Z ? `только зона A (${zoneAShort()})` : `${regShort()} (зоны A+B)`;
  el.innerHTML = `
    <div class="dash-grid">
      <div class="kpis wide">
        ${kpi(cur.count ?? "—", `объектов ${where}`, `Объектов ${Z ? "в зоне A" : "в зонах A и B"}, подходящих под параметры поиска (дубли с разных сайтов объединены). Изменение — к предыдущей проверке`, delta(cur.count, pcur.count))}
        ${kpi(mln(cur.median_price), "медиана цены, млн ₽", "Медианная цена: половина объектов дешевле, половина дороже. Изменение — к предыдущей проверке", delta(cur.median_price, pcur.median_price))}
        ${kpi(fmt(cur.median_ppm), "медиана, ₽/м²", "Медианная цена квадратного метра общей площади (без участков). Изменение — к предыдущей проверке", delta(cur.median_ppm, pcur.median_ppm), "gold")}
        ${kpi(`+${e24.new}`, "новых за сутки", `Новых объявлений ${Z ? "в зоне A " : ""}за последние 24 часа (за 7 дней: ${e7.new}). Первичная загрузка сайта не считается`)}
        ${kpi(e7.removed, "снято за неделю", `Объявлений ${Z ? "в зоне A " : ""}, снятых с продажи за 7 дней (снятие подтверждено на странице объявления: статус «снято/закрыто» или страница не найдена)`)}
        ${kpi(`↓${e7.price_down} ↑${e7.price_up}`, "цены за неделю", `Сколько объявлений ${Z ? "в зоне A " : ""}подешевело (↓) и подорожало (↑) за 7 дней`)}
        ${kpi(part(last).multi ?? "—", "на 2+ сайтах", `Объектов ${Z ? "в зоне A" : `в ${regIn()}`}, найденных сразу на нескольких сайтах`)}
      </div>

      <div class="dash-period">
        <span class="lbl" title="Какой отрезок истории показывают графики, их таблицы и блок «Подешевели». Показатели вверху и таблицы ниже — всегда на текущий момент">Период графиков</span>
        <div class="seg small">${DASH_PERIODS.map(([v, l]) => `<label><input type="radio" name="dashPeriod" value="${v}" ${v === DASH_PERIOD ? "checked" : ""}><span>${l}</span></label>`).join("")}</div>
        <span class="meta" id="dashPeriodNote"></span>
        <label class="zone-only ${Z ? "on" : ""}" title="Пересчитать весь дашборд только по объектам внутри зоны A. Выключено — вся территория ${esc(regShort())} (зоны A и B)">
          <input type="checkbox" id="dashZone" ${Z ? "checked" : ""}><span class="sw-mini"></span><span>Только зона A</span></label>
        <label class="zone-only ${DASH_NODIS ? "on" : ""}" title="Не показывать в списках «Подешевели» и «Самые выгодные» объекты, отмеченные «не нравится» (👎). Медианы, графики и срез рынка считаются по всем объектам: рынок от ваших отметок не меняется">
          <input type="checkbox" id="dashNoDis" ${DASH_NODIS ? "checked" : ""}><span class="sw-mini"></span><span>Исключить дизлайки</span></label>
      </div>

      ${chartCard("chRooms", "span2", chRoomsTitle, `${scope}, каждая точка — одна проверка рынка`, DASH_TIP.rooms(Z))}
      ${chartCard("chPpm", "", Z ? "Цена м² в зоне A" : "Цена м² по зонам", Z ? "медиана по типам и комнатам, ₽/м²" : "медиана, ₽/м²", DASH_TIP.ppm(Z))}
      ${chartCard("chEvents", "", "Движение рынка", `<span id="evMeta"></span>`, DASH_TIP.events(Z),
        ` <button class="link sm" id="evMode" title="Переключить вид: сложить все проверки каждого дня в один столбик — или показать каждую проверку отдельно, с её временем под курсором"></button>`)}
      ${chartCard("chCount", "", Z ? "Предложение в зоне A" : "Предложение", "объектов в продаже", DASH_TIP.count(Z))}
      <div class="panel dash-card drops-card">${dcHead("Подешевели", "сильнее всего за период", DASH_TIP.drops(Z))}<div id="dropsBox"></div></div>

      <div class="panel dash-card span2">${dcHead("Срез рынка сейчас", `медианы по подходящим объектам; ${Z ? "только зона A" : "«все» — зоны A+B"}`, DASH_TIP.slice(Z))}
        <table class="grid compact"><thead><tr><th title="Тип недвижимости и число комнат">Тип / комнаты</th><th class="num" title="Объектов в продаже">Объектов</th>
          <th class="num" title="Медианная цена">Цена, млн</th><th class="num" title="Медианная цена за м² (для участков — за сотку)">₽/м²</th><th class="num" title="Медианная общая площадь (для участков — сотки)">м²</th>
          ${Z ? "" : `<th class="num" title="Медиана ₽/м² (или ₽/сот.) в зоне A">₽/м² ${esc(zoneAShort())}</th><th class="num" title="Медиана ₽/м² (или ₽/сот.) в зоне B">₽/м² ${esc(zoneBShort())}</th>`}</tr></thead><tbody>
          ${sliceRows}
          <tr class="total"><td>Все</td><td class="num">${cur.count ?? "—"}</td><td class="num">${mln(cur.median_price)}</td><td class="num">${fmt(cur.median_ppm)}</td>
            <td class="num">${cur.median_area ?? "—"}</td>${Z ? "" : `<td class="num">${fmt(rz("A", "median_ppm"))}</td><td class="num">${fmt(rz("B", "median_ppm"))}</td>`}</tr>
        </tbody></table></div>
      <div class="panel dash-card">${dcHead("Источники", `объявлений по сайтам${Z ? " в зоне A" : ""}`, DASH_TIP.sources(Z))}
        <table class="grid compact"><thead><tr><th>Сайт</th><th class="num" title="Активных объявлений">Активно</th><th class="num" title="Подходят под параметры поиска">Подходят</th>
          <th class="num" title="${Z ? "Объектов в зоне A" : `Объектов в ${regIn()}`}, у которых есть объявление на этом сайте">${Z ? "Зона A" : esc(regShort())}</th><th class="num" title="Снято с продажи за всё время">Снято</th><th>Последний сбор</th></tr></thead>
          <tbody>${srcRows}</tbody></table></div>

      <div class="panel dash-card span3">${dcHead("Самые выгодные сейчас", `цена м² (для участков — сотки) ниже медианы для такого же типа и зоны${Z ? ", только зона A" : ""}`, DASH_TIP.deals(Z))}
        ${dealsTable()}</div>

      <div class="panel dash-card span3 likes-card">${dcHead("♥ Избранное", `отмеченные объекты: цена, динамика, сравнение с рынком${Z ? " — только в зоне A" : ""}`, DASH_TIP.likes(Z))}
        ${likesBlock()}</div>
    </div>`;
  el.querySelectorAll("[data-open]").forEach(a => a.onclick = () => openObject(a.dataset.open));
  el.querySelectorAll("[data-card]").forEach(a => a.onclick = () => goToCard(a.dataset.card));
  el.querySelectorAll("[data-tbl]").forEach(b => b.onclick = () => {
    const t = $(`#${b.dataset.tbl}-tbl`), on = t.classList.toggle("hidden");
    b.textContent = on ? "таблица" : "график";
    $(`#${b.dataset.tbl}`).parentNode.classList.toggle("hidden", !on);
  });
  el.querySelectorAll("input[name=dashPeriod]").forEach(r => r.onchange = async () => {
    DASH_PERIOD = r.value;
    store.set("rw.dashPeriod", r.value);
    const y = $(".main").scrollTop;
    await renderDashboard();  // сервер отдаёт проверки только за период (не больше 500 точек)
    $(".main").scrollTop = y;
  });
  $("#evMode").onclick = () => {
    DASH_EV_SCANS = !DASH_EV_SCANS;
    store.set("rw.dashEvScans", DASH_EV_SCANS ? "1" : "0");
    drawDashCharts();
  };
  $("#dashZone").onchange = () => {
    DASH_ZONE = $("#dashZone").checked;
    store.set("rw.dashZone", DASH_ZONE ? "1" : "0");
    const y = $(".main").scrollTop;
    paintDashboard();
    $(".main").scrollTop = y;
  };
  $("#dashNoDis").onchange = () => {
    DASH_NODIS = $("#dashNoDis").checked;
    store.set("rw.dashNoDis", DASH_NODIS ? "1" : "0");
    const y = $(".main").scrollTop;
    paintDashboard();
    $(".main").scrollTop = y;
  };
  DASH_S = S;
  drawDashCharts();
}

function periodStart() {
  return DASH_PERIOD === "all" ? 0 : Date.now() - +DASH_PERIOD * 864e5;
}

function drawDashCharts() {
  const from = periodStart();
  const S = DASH_S.filter(s => new Date(s.ts).getTime() >= from);
  const name = (DASH_PERIODS.find(p => p[0] === DASH_PERIOD) || [, ""])[1].toLowerCase();
  const note = $("#dashPeriodNote");
  const recent = (DASH_D && DASH_D.recent) || [];
  const checks = (DASH_D && DASH_D.checks) || S.length;
  if (note) note.textContent = S.length ? `${checks} ${plural(checks, "проверка", "проверки", "проверок")}${checks > S.length ? ` (на графике ${S.length} точек)` : ""} · с ${tsLabel(S[0].ts)}`
    : recent.length ? `за ${DASH_PERIOD === "7" ? "неделю" : DASH_PERIOD === "30" ? "месяц" : name} проверок не было — последняя ${tsLabel(recent[recent.length - 1].ts)}`
    : "проверок ещё не было";
  // Нет проверок за период — вместо пустых осей пояснение
  const empty = !S.length ? (recent.length ? "За выбранный период проверок не было — выберите период длиннее" : "Графики появятся после первого сбора: каждая точка — одна проверка рынка") : "";
  for (const id of ["chRooms", "chPpm", "chEvents", "chCount"]) {
    const box = document.getElementById(id) && document.getElementById(id).parentNode;
    if (!box) continue;
    box.classList.toggle("no-data", !!empty);
    box.dataset.empty = empty;
    if (empty && charts[id]) { charts[id].destroy(); delete charts[id]; }
  }
  const labels = S.map(s => tsLabel(s.ts));
  const xs = S.map(s => new Date(s.ts).getTime());  // настоящее время каждой проверки — ось времени
  const gKeys = activeGroupKeys(S, recent[recent.length - 1]);
  const allBold = { borderWidth: 4, order: -1, pointHoverRadius: 7, pointRadius: labels.length < 12 ? 4 : 0 };
  const byGroups = (key, { excludeLand = false, allLabel = "Все" } = {}) => {
    const keys = excludeLand ? gKeys.filter(k => k !== "land") : gKeys;
    return [
      { label: allLabel, data: S.map(s => partAll(s)[key] ?? null), color: ALL_LINE_COLOR(), ds: allBold },
      ...keys.map(gk => ({
        label: groupLabel(gk, true),
        data: S.map(s => (partGroups(s)[gk] || {})[key] ?? null),
      })),
    ];
  };
  const box = $("#dropsBox");
  if (box) {
    box.innerHTML = dropsBlock();
    box.querySelectorAll("[data-card]").forEach(a => a.onclick = () => goToCard(a.dataset.card));
  }
  if (empty) return;
  lineChart("chRooms", labels, byGroups("median_price"), v => `${mln(v)} млн`, xs);
  if (DASH_ZONE) {
    lineChart("chPpm", labels, byGroups("median_ppm", { excludeLand: true }), v => fmt(v), xs);
    lineChart("chCount", labels, byGroups("count", { allLabel: `${zoneAShort()} (A)` }), v => fmt(v), xs);
  } else {
    lineChart("chPpm", labels, [
      { label: `${regShort()} A+B`, data: S.map(s => s.city.median_ppm), color: ALL_LINE_COLOR(), ds: allBold },
      { label: `${zoneAShort()} (A)`, data: S.map(s => s.zones.A.median_ppm) },
      { label: `${zoneBShort()} (B)`, data: S.map(s => s.zones.B.median_ppm) },
    ], v => fmt(v), xs);
    lineChart("chCount", labels, [
      { label: `${regShort()} A+B`, data: S.map(s => s.city.count), color: ALL_LINE_COLOR(), ds: allBold },
      { label: `${zoneAShort()} (A)`, data: S.map(s => s.zones.A.count) },
    ], v => fmt(v), xs);
  }
  drawEvents(S, Math.max(from, xs[0]), Date.now());
}

// Движение рынка. Столбик — календарный день (на длинном периоде неделя или месяц): за день бывает
// десяток проверок, и каждая отдельным столбиком ничего не говорит, а дни без проверок в таком ряду
// не видны вовсе. Кнопка в шапке карточки возвращает подробный вид — столбик на проверку.
const EV_UNIT = { day: ["дням", "День"], week: ["неделям", "Неделя"], month: ["месяцам", "Месяц"] };

function evBuckets(S, from, to) {
  const span = to - from;
  const kind = span <= 45 * DAY ? "day" : span <= 220 * DAY ? "week" : "month";
  const start = kind === "day" ? midnight : kind === "week" ? weekStart : monthStart;
  const next = kind === "month" ? (t => addMonths(t, 1)) : (t => t + (kind === "week" ? WEEK : DAY));
  const sum = new Map();
  for (const s of S) {
    const k = start(new Date(s.ts).getTime()), e = partEvents(s);
    const b = sum.get(k) || { new: 0, removed: 0, price: 0, checks: 0 };
    b.new += e.new || 0;
    b.removed += e.removed || 0;
    b.price += (e.price_down || 0) + (e.price_up || 0);
    b.checks++;
    sum.set(k, b);
  }
  const rows = [];
  for (let t = start(from); t <= to; t = next(t)) rows.push({ t, end: next(t), ...(sum.get(t) || { new: 0, removed: 0, price: 0, checks: 0 }) });
  return { kind, rows };
}

function drawEvents(S, from, to) {
  const meta = $("#evMeta"), btn = $("#evMode");
  if (btn) btn.textContent = DASH_EV_SCANS ? "по дням" : "по проверкам";
  const series = take => [
    { label: "новые", data: take("new") },
    { label: "снятые", data: take("removed") },
    { label: "смена цены", data: take("price") },
  ];
  if (DASH_EV_SCANS) {
    if (meta) meta.textContent = "событий между проверками";
    barChart("chEvents", S.map(s => tsLabel(s.ts)), series(k => S.map(s => {
      const e = partEvents(s);
      return k === "price" ? (e.price_down || 0) + (e.price_up || 0) : e[k] || 0;
    })), v => fmt(v));
    return;
  }
  const { kind, rows } = evBuckets(S, from, to);
  const unit = EV_UNIT[kind];
  if (meta) meta.textContent = `событий по ${unit[0]}`;
  const axis = r => kind === "month" ? monthLabel(r.t) : dayLabel(r.t);
  const full = r => kind === "week" ? `${dayLabel(r.t)} — ${dayLabel(r.end - DAY)}` : axis(r);
  barChart("chEvents", rows.map(axis), series(k => rows.map(r => r[k])), v => fmt(v), {
    head: unit[1],
    titles: rows.map(r => `${full(r)} · ${r.checks ? `${r.checks} ${plural(r.checks, "проверка", "проверки", "проверок")}` : "проверок не было"}`),
  });
}

// Подешевели за период графиков: цена на начало периода (или при появлении) → сейчас, по каждому сайту объекта
function dropsBlock() {
  const from = periodStart(), now = Date.now();
  const rows = [];
  for (const o of scopeObjs()) {
    let best = null;
    for (const i of o.items) {
      if (!i.active || !i.price) continue;
      const h = (i.history || []).filter(x => x[1]);
      if (!h.length) continue;
      const before = h.filter(x => new Date(x[0]).getTime() <= from);
      const p0 = before.length ? before[before.length - 1][1] : h[0][1];
      const d = pct(i.price, p0);
      if (d < 0 && (!best || d < best.d)) best = { d, p0, p1: i.price, src: i.source, relisted: false };
    }
    if (o.relisted && o.relisted.diff < 0 && new Date(o.relisted.newFirst || 0).getTime() >= from) {
      if (!best || o.relisted.pct < best.d)
        best = { d: o.relisted.pct, p0: o.relisted.old, p1: o.relisted.now, src: o.relisted.oldSrc, relisted: true };
    }
    if (best) rows.push({ o, ...best });
  }
  rows.sort((a, b) => a.d - b.d);
  if (!rows.length) return `<div class="empty small"><b>Снижений цены пока нет</b>За выбранный период ни один подходящий объект${DASH_ZONE ? " в зоне A" : ""} не подешевел. Как только продавцы начнут снижать цены, самые сильные снижения появятся здесь — с этими продавцами проще торговаться.</div>`;
  const days = o => Math.max(0, Math.round((now - new Date(o.first_seen).getTime()) / 864e5));
  return `<div class="drops">${rows.slice(0, 8).map(({ o, d, p0, p1, src, relisted }) => `<button class="drop" data-card="${esc(o.id)}" title="${esc(`${o.address || ""}\n${relisted ? `Перевыставлено дешевле (ранее ${SRC[src]}): ` : `${SRC[src]}: `}${fmt(p0)} → ${fmt(p1)} ₽ (${signed(d)}). Клик — карточка в подборке`)}">
      <span class="d-main"><b>${esc(objShort(o))}</b> <span class="meta">${esc(shortAddr(o.address))}</span></span>
      <span class="d-price">${mln(p0)} → <b>${mln(p1)}</b> млн</span>
      <span class="d-pct">${relisted ? "↻ " : ""}${signed(d)}</span>
      <span class="d-age">${days(o)} дн.</span></button>`).join("")}
    ${rows.length > 8 ? `<div class="meta d-more">ещё ${rows.length - 8} ${plural(rows.length - 8, "объект подешевел", "объекта подешевели", "объектов подешевели")}</div>` : ""}</div>`;
}

const shortAddr = a => {
  let s = String(a || "");
  const terms = (SETTINGS && SETTINGS.region && Array.isArray(SETTINGS.region.address_strip_terms) && SETTINGS.region.address_strip_terms.length)
    ? SETTINGS.region.address_strip_terms
    : ["Россия"];
  for (const t of terms) {
    if (!t) continue;
    const escT = String(t).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    s = s.replace(new RegExp(`^\\s*${escT}\\s*,\\s*`, "i"), "");
  }
  return s.slice(0, 40);
};

// Объекты для списков дашборда: зоны A+B или только зона A; скрытые (👎) — по галочке
function scopeObjs() {
  return cityObjs().filter(o => (!DASH_ZONE || o.zone === "A") && !(DASH_NODIS && o.disliked));
}

function cityObjs() {
  return OBJS.filter(o => o.active && !o.excluded && (o.zone === "A" || o.zone === "B") && (o.price_m2 || o.price_sot || o.price));
}

function objMetricVal(o) {
  if (!o) return null;
  return (o.property_type === "land") ? (o.price_sot || null) : (o.price_m2 || null);
}

function objMetricFmt(o) {
  if (!o) return "—";
  if (o.property_type === "land") return o.price_sot ? `${fmt(o.price_sot)} ₽/сот.` : "—";
  return fmt(o.price_m2);
}

function groupZoneMetric(gk, z) {
  const isLand = gk === "land";
  const vals = cityObjs()
    .filter(o => objGroupKey(o) === gk && o.zone === z)
    .map(o => isLand ? o.price_sot : o.price_m2)
    .filter(Boolean);
  return median(vals);
}

function marketMetric(o) {
  const pt = o.property_type || "flat";
  const isLand = pt === "land";
  const peers = OBJS.filter(x => {
    if (!x.active || x.excluded || x.zone !== o.zone) return false;
    if ((x.property_type || "flat") !== pt) return false;
    if (pt === "flat" && x.rooms !== o.rooms) return false;
    return isLand ? !!x.price_sot : !!x.price_m2;
  }).map(x => isLand ? x.price_sot : x.price_m2);
  return peers.length >= 3 ? median(peers) : null;
}
const marketPpm = marketMetric;

function dealsTable() {
  const rows = scopeObjs()
    .map(o => {
      const val = objMetricVal(o);
      const m = val ? marketMetric(o) : null;
      return { o, val, m };
    })
    .filter(x => x.m && x.val)
    .map(x => ({ ...x, d: pct(x.val, x.m) }))
    .filter(x => x.d < 0).sort((a, b) => a.d - b.d).slice(0, 10);
  if (!rows.length) return `<div class="empty small">Пока недостаточно данных</div>`;
  return `<table class="grid compact clickable"><thead><tr><th></th><th>Объект</th><th>Адрес</th><th>Зона</th><th class="num">Цена</th><th class="num" title="Цена за м² (для участков — ₽/сот.)">₽/м²</th>
    <th class="num" title="Насколько цена м² (или сотки для участков) ниже медианы для такого же типа и комнатности в той же зоне">к рынку</th><th>Сайты</th></tr></thead><tbody>
    ${rows.map(({ o, d }) => `<tr data-card="${esc(o.id)}" title="Клик — открыть карточку">
      <td>${o.liked ? '<span class="lk">♥</span>' : ""}</td><td>${esc(objTitle(o))}</td>
      <td class="addr-cell">${esc(o.address)}</td><td><i class="zdot ${o.zone}"></i> ${ZONE_SHORT[o.zone]}</td>
      <td class="num">${mln(o.price)} млн</td><td class="num">${objMetricFmt(o)}</td><td class="num good">${signed(d)}</td>
      <td>${o.sources.map(s => `<i class="sdot ${s}" title="${SRC[s]}"></i>`).join(" ")}</td></tr>`).join("")}</tbody></table>`;
}

function likesBlock() {
  const L = OBJS.filter(o => o.liked && (!DASH_ZONE || o.zone === "A"));
  if (!L.length) return `<div class="empty small"><b>${DASH_ZONE && OBJS.some(o => o.liked) ? "В зоне A избранных нет" : "Пока пусто"}</b>${DASH_ZONE && OBJS.some(o => o.liked) ? "Отмеченные объекты находятся вне зоны A — выключите «Только зона A», чтобы их увидеть" : "Отмечайте объекты сердечком на карточке — здесь появится их сводка"}</div>`;
  const rows = L.map(o => {
    const firsts = o.items.map(i => (i.history || [])[0]).filter(Boolean).map(h => h[1]);
    const start = firsts.length ? Math.min(...firsts) : o.price;
    const val = objMetricVal(o);
    const m = val ? marketMetric(o) : null;
    return { o, start, ch: pct(o.price, start), mk: (m && val) ? pct(val, m) : null };
  });
  const active = rows.filter(r => r.o.active);
  const avgMk = active.filter(r => r.mk != null);
  const sum = `<div class="likes-sum">
    <div title="Всего в избранном"><b>${L.length}</b><span>в избранном</span></div>
    <div title="Из них в продаже хотя бы на одном сайте"><b>${active.length}</b><span>в продаже</span></div>
    <div title="Сняты со всех сайтов"><b>${rows.length - active.length}</b><span>сняты</span></div>
    <div title="Сколько избранных подешевело с момента появления в базе"><b>${rows.filter(r => r.ch < 0).length}</b><span>подешевели</span></div>
    <div title="Средняя разница цены м² (или сотки) избранных с медианой рынка того же типа и зоны"><b>${avgMk.length ? signed(avgMk.reduce((a, r) => a + r.mk, 0) / avgMk.length) : "—"}</b><span>к рынку</span></div>
  </div>`;
  return sum + `<table class="grid compact clickable"><thead><tr><th>Объект</th><th>Адрес</th><th>Зона</th><th class="num">Цена</th>
    <th class="num" title="Изменение цены с момента первого появления в базе">с начала</th><th class="num" title="Цена за м² (для участков — ₽/сот.)">₽/м²</th>
    <th class="num" title="Цена м² (или сотки) относительно медианы рынка того же типа и зоны">к рынку</th><th>Статус</th><th></th></tr></thead><tbody>
    ${rows.sort((a, b) => (b.o.active - a.o.active) || (a.mk ?? 99) - (b.mk ?? 99)).map(({ o, ch, mk }) => `<tr>
      <td data-card="${esc(o.id)}" class="lnk" title="Открыть карточку в подборке">${esc(objTitle(o))}</td>
      <td class="addr-cell">${esc(o.address)}</td><td><i class="zdot ${o.zone}"></i> ${ZONE_SHORT[o.zone]}</td>
      <td class="num">${mln(o.price)} млн</td><td class="num ${ch < 0 ? "good" : ch > 0 ? "bad" : ""}">${ch ? signed(ch) : "без изменений"}</td>
      <td class="num">${objMetricFmt(o)}</td><td class="num ${mk < 0 ? "good" : mk > 0 ? "bad" : ""}">${mk == null ? "—" : signed(mk)}</td>
      <td>${o.active ? `в продаже · ${o.sources.map(s => `<i class="sdot ${s}" title="${SRC[s]}"></i>`).join(" ")}` : `<span class="tag bad" title="${esc(o.items.map(i => `${SRC[i.source]}: ${goneTip(i)}`).join("\n"))}">снято</span>`}</td>
      <td><button class="icon-btn" data-open="${esc(o.id)}" title="История цен">${ICON.chart}</button></td></tr>`).join("")}</tbody></table>`;
}

// ---------- изменения ----------
// Период экрана «Изменения»: последнее обновление (последний сбор каждого сайта), часы или дни
const CH_PERIODS = [
  ["last", "последнее обновление", "Что нашёл последний законченный сбор каждого сайта"],
  ["6h", "6 часов", "Изменения за последние 6 часов"], ["1", "сутки", "Изменения за последние 24 часа"],
  ["3", "3 дня", "Изменения за 3 дня"], ["7", "неделя", "Изменения за 7 дней"], ["30", "месяц", "Изменения за 30 дней"],
];
let CH_PERIOD = store.get("rw.chPeriod", "last");
if (!CH_PERIODS.some(p => p[0] === CH_PERIOD)) CH_PERIOD = "last";
const chQuery = p => p === "last" ? "last=1" : p.endsWith("h") ? `hours=${parseFloat(p)}` : `days=${p}`;

// Открыть экран, в т.ч. из уведомления Windows: "changes:last" — «Изменения» за последнее обновление
function openView(v) {
  const [name, arg] = String(v).split(":");
  if (name === "changes" && arg) { CH_PERIOD = arg; store.set("rw.chPeriod", arg); }
  if (name === "cards" && arg === "hidden") {
    // уведомление «в скрытые квартиры добавились объявления» — сразу «Скрытые»
    const h = $("#fHidden");
    if (!h.checked) { h.checked = true; h.dispatchEvent(new Event("input", { bubbles: true })); }
  }
  setView(name);
}

let CH_DATA = null;

async function renderChanges() {
  const reqPeriod = CH_PERIOD;
  const [ev, lastRuns] = await Promise.all([api(`/api/changes?${chQuery(reqPeriod)}`), reqPeriod === "last" ? api("/api/last_update") : null]);
  if (CH_PERIOD !== reqPeriod) return;
  CH_DATA = { period: reqPeriod, ev, lastRuns };
  if (view !== "changes") return;
  paintChanges();
}

function paintChanges() {
  const el = $("#view-changes");
  if (!CH_DATA) return;
  const { ev, lastRuns } = CH_DATA;
  const kinds = JSON.parse(store.get("rw.chKinds", '["new","down","up","removed","returned"]'));
  const kindOf = e => e.kind === "price" ? ((e.new_value || 0) < (e.old_value || 0) ? "down" : "up") : e.kind;
  const f = readFilters();
  const objById = new Map(OBJS.map(o => [o.id, o]));
  const remObjs = new Set();
  for (const e of ev) {
    if (e.kind === "removed") remObjs.add(e.object_id || `${e.source}:${e.source_id}`);
  }
  const counts = { new: 0, down: 0, up: 0, removed: 0, returned: 0 };
  const groups = new Map();
  const zoneMap = new Map();
  for (const e of ev) {
    const k = kindOf(e);
    const oid = e.object_id || `${e.source}:${e.source_id}`;
    const o = objById.get(oid);
    const allowRemoved = k === "removed" || (kinds.includes("removed") && remObjs.has(oid));
    if (matchObject(o, f, { ignoreZone: true, allowRemoved })) {
      if (f.zones.includes(o.zone) && k in counts) counts[k]++;
      if (kinds.includes(k) && o && !zoneMap.has(oid)) zoneMap.set(oid, o);
    }
    if (!kinds.includes(k)) continue;
    if (!groups.has(oid)) groups.set(oid, []);
    groups.get(oid).push({ ...e, k });
  }
  const tiles = [];
  for (const [oid, list] of groups) {
    const o = objById.get(oid);
    if (!matchObject(o, f, { allowRemoved: list.some(e => e.k === "removed") })) continue;
    const lastTs = list.reduce((m, e) => (e.ts > m ? e.ts : m), "");
    tiles.push({ oid, list, o, lastTs });
  }
  if (f.sort === "new") {
    tiles.sort((a, b) => (b.lastTs > a.lastTs ? 1 : b.lastTs < a.lastTs ? -1 : 0));
  } else {
    const dir = f.sort.startsWith("-") ? -1 : 1;
    tiles.sort((a, b) => ((sortKey(a.o, f.sort) > sortKey(b.o, f.sort)) ? 1 : (sortKey(a.o, f.sort) < sortKey(b.o, f.sort)) ? -1 : 0) * dir);
  }
  if (f.hiddenOnly) tiles.sort((a, b) => (b.o.fresh.length > 0) - (a.o.fresh.length > 0));
  renderHeader([], [...zoneMap.values()]);
  fitToolbar();
  const emptyMsg = ev.length
    ? `<div class="empty"><b>По выбранным фильтрам изменений нет</b>Всего за период событий: ${ev.length} — измените фильтры сверху (зону, комнаты, статус, цену или типы изменений).</div>`
    : `<div class="empty"><b>Изменений нет</b>${CH_PERIOD === "last" ? "Последнее обновление ничего не изменило" : "За выбранный период"} по выбранным типам. Первичная загрузка сайта изменениями не считается.</div>${aboutTab("changes")}`;
  el.innerHTML = `<div class="ch-bar panel">
      <div class="seg small">${CH_PERIODS.map(([v, l, tip]) => `<label title="${tip}"><input type="radio" name="chPeriod" value="${v}" ${v === CH_PERIOD ? "checked" : ""}><span>${l}</span></label>`).join("")}</div>
      <div class="seg small">${Object.entries(KIND).map(([k, v]) => `<label title="${v.tip}"><input type="checkbox" name="chKind" value="${k}" ${kinds.includes(k) ? "checked" : ""}><span><i class="kdot ${v.cls}"></i>${v.label} <em>${counts[k] || 0}</em></span></label>`).join("")}</div>
      <span class="meta">${tiles.length} ${plural(tiles.length, "объект", "объекта", "объектов")} с изменениями</span>
      ${lastRuns ? `<div class="ch-last" title="Последний законченный сбор каждого сайта: изменения выше найдены именно им">${lastRuns.length
        ? "Последнее обновление: " + lastRuns.map(r => `<span><i class="sdot ${r.source}"></i>${SRC[r.source]} ${dtt(r.finished)}${r.status !== "done" ? ` <em class="st-badge ${r.status}">${STATE[r.status] || r.status}</em>` : ""}</span>`).join("")
        : "Сборов ещё не было"}</div>` : ""}
    </div>
    ${mergeBannerHtml()}
    ${exportBannerHtml()}
    ${tiles.length ? `<div class="ch-grid">${tiles.map(changeTile).join("")}</div>` : emptyMsg}`;
  el.querySelectorAll("input[name=chPeriod]").forEach(r => r.onchange = () => { CH_PERIOD = r.value; store.set("rw.chPeriod", r.value); renderChanges(); });
  el.querySelectorAll("input[name=chKind]").forEach(c => c.onchange = () => {
    store.set("rw.chKinds", JSON.stringify([...el.querySelectorAll("input[name=chKind]:checked")].map(x => x.value)));
    paintChanges();
  });
  el.querySelectorAll("[data-card]").forEach(b => b.onclick = () => goToCard(b.dataset.card));
  el.querySelectorAll("[data-open]").forEach(b => b.onclick = () => openObject(b.dataset.open));
  el.querySelectorAll("[data-export]").forEach(b => b.onclick = () => toggleExportPick(b.dataset.export));
  el.querySelectorAll("[data-unmerge]").forEach(b => b.onclick = () => unmergeObject(b.dataset.unmerge, b));
  el.querySelectorAll("[data-merge]").forEach(b => b.onclick = () => toggleMerge(b.dataset.merge, b));
  el.querySelectorAll("[data-spot]").forEach(b => b.onclick = () => spotlightObject(b.dataset.spot));
  el.querySelectorAll(".merge-cancel").forEach(b => b.onclick = cancelMerge);
  bindExportBarActions(el);
}

function eventText(e, o) {
  if (e.k === "down" || e.k === "up") {
    const d = e.new_value - e.old_value;
    return `цена ${mln(e.old_value)} → <b>${mln(e.new_value)} млн</b> <span class="${d < 0 ? "good" : "bad"}">(${d > 0 ? "+" : "−"}${fmt(Math.abs(d))} ₽, ${signed(pct(e.new_value, e.old_value))})</span>`;
  }
  if (e.k === "new") {
    let tail = "";
    const it = o && o.items.find(i => i.source === e.source && i.source_id === e.source_id);
    if (o && o.relisted && (!it || it.active) && e.new_value && Math.abs(e.new_value - o.relisted.old) >= 50000) {
      const d = e.new_value - o.relisted.old;
      tail = ` · <span class="${d < 0 ? "good" : "bad"}" title="${esc(`Ранее этот же объект продавался на ${SRC[o.relisted.oldSrc]} за ${fmt(o.relisted.old)} ₽`)}">↻ перевыставлено (${d > 0 ? "+" : "−"}${fmt(Math.abs(d))} ₽ к прежним ${mln(o.relisted.old)} млн)</span>`;
    }
    return `новое объявление, ${fmt(e.new_value)} ₽${tail}`;
  }
  if (e.k === "removed") return `снято с продажи: ${esc(e.note || "")}`;
  if (e.k === "returned") return `снова в продаже${e.new_value ? `, ${fmt(e.new_value)} ₽` : ""}`;
  return e.kind;
}

function changeTile(t) {
  const o = t.o, e0 = t.list[0], picking = !!(o && MERGE_PICK === o.id), expOn = !!(o && EXPORT_PICK.has(o.id));
  const spOn = typeof canSpotlight === "function" && canSpotlight();
  const isSpot = !!(o && typeof SPOTLIGHT !== "undefined" && SPOTLIGHT && SPOTLIGHT.id === o.id);
  const head = esc(objTitle(o || e0) || e0.title || "");
  const img = o && o.img ? `<img src="/img/${encodeURIComponent(o.img.source)}/${encodeURIComponent(o.img.source_id)}" loading="lazy" alt="" onerror="this.remove()">` : "";
  const sites = [...new Set(t.list.map(e => e.source))];
  return `<article class="ch-tile ${o && o.liked ? "liked" : ""} ${picking ? "merging" : ""} ${expOn ? "exporting" : ""} ${isSpot ? "spotlighted" : ""}" ${o ? `data-id="${esc(o.id)}"` : ""}>
    <div class="ch-img">${img}${o ? `<span class="pill zone-${o.zone}" title="${esc(ZONE_TIP[o.zone])}">${ZONE_SHORT[o.zone]}</span>` : ""}</div>
    <div class="ch-body">
      ${picking ? `<div class="merge-note ch" title="Нажмите значок объединения на второй карточке — она вольётся в эту. Повторный клик сюда или Esc — отмена">${ICON.merge}<span>Выберите вторую карточку (Esc — отмена)</span></div>` : ""}
      ${isSpot ? `<div class="spot-note ch"><span>👁 ${esc(SPOTLIGHT.from)} показывает этот объект</span></div>` : ""}
      <div class="ch-title"><b>${head}</b>${o && o.liked ? ' <span class="lk" title="В избранном">♥</span>' : ""}
        <span class="ch-price" title="Текущая цена объекта (минимальная среди активных объявлений)">${o ? `${fmt(o.price)} ₽` : ""}</span></div>
      <div class="addr" title="${o && o.manual_merged ? "Адрес основной карточки" : "Адрес"}">${ICON.pin}<span>${esc((o && o.address) || e0.address || "")}</span></div>
      <div class="ch-sum" title="На каких сайтах были изменения">${sites.length > 1 ? `изменения на ${sites.length} сайтах: ` : ""}${sites.map(s => `<i class="sdot ${s}"></i> ${SRC[s]}`).join(", ")}${o && o.manual_merged ? ` <span class="tag manual" title="${esc(manualTip(o))}">${ICON.merge}объединено вручную</span>` : ""}</div>
      <ul class="ch-list">${t.list.map(e => {
        const it = o && o.items.find(i => i.source === e.source && i.source_id === e.source_id);
        const link = it && it.off_site
          ? `<span class="off-link" title="${esc(offTip(it, o.active))}">${ICON.noext}</span>`
          : `<a href="${esc(e.url)}" target="_blank" rel="noopener" title="Открыть объявление на ${SRC[e.source]}">${ICON.ext}</a>`;
        return `<li title="${esc(KIND[e.k].tip + " — " + tsLabel(e.ts))}"><span class="kbadge ${KIND[e.k].cls}">${KIND[e.k].label}</span>
        <span class="ch-when">${tsLabel(e.ts)}</span><i class="sdot ${e.source}" title="${SRC[e.source]}"></i> <span>${SRC[e.source]}: ${eventText(e, o)}</span>
        ${link}</li>`;
      }).join("")}</ul>
      ${o ? `<div class="ch-acts"><button class="btn-sec sm" data-card="${esc(o.id)}" title="Открыть этот объект в подборке">В подборке</button>
        <button class="btn-sec sm" data-open="${esc(o.id)}" title="Окно с историей цен по каждому сайту">${ICON.chart}История цен</button>
        <span class="ch-acts-r">${spOn ? `<button class="icon-btn sm spotlight-btn" data-spot="${esc(o.id)}" title="Подсветить партнёру по локальной сети">${ICON.spot}</button>` : ""}<button class="icon-btn sm export-btn ${expOn ? "on" : ""}" data-export="${esc(o.id)}" title="${esc(exportBtnTip(o))}">${ICON.share}</button>${o.manual_merged ? `<button class="icon-btn sm unmerge-btn" data-unmerge="${esc(o.id)}" title="${esc(unmergeBtnTip(o))}">${ICON.unmerge}</button>` : ""}<button class="icon-btn sm merge-btn ${picking ? "on" : ""}" data-merge="${esc(o.id)}" title="${esc(mergeBtnTip(o))}">${ICON.merge}</button></span></div>` : ""}
    </div></article>`;
}

async function updateChangesBadge() {
  try {
    const ev = await api("/api/changes?days=30");
    const seen = store.get("rw.chSeen", "");
    const n = ev.filter(e => !seen || e.ts > seen).length;
    const b = $("#chBadge");
    b.textContent = n > 99 ? "99+" : n;
    b.classList.toggle("hidden", !n || view === "changes");
    b.title = `${n} ${plural(n, "изменение", "изменения", "изменений")} с последнего просмотра`;
  } catch (e) { /* нет данных */ }
}

function markChangesSeen() {
  store.set("rw.chSeen", localIso(Date.now() + 60000));
  $("#chBadge").classList.add("hidden");
}

// ---------- звук: колокольчик у кнопки «Запустить» ----------
const SOUND_TIP = {
  on: "Звук включён: когда сайт попросит пройти капчу, программа подаст сигнал и будет повторять его каждые 30 секунд, пока капча на экране; уведомления Windows — со звуком.\nНажмите, чтобы выключить все звуки (например, на ночь)",
  off: "Без звука: ни сигналов капчи, ни звука уведомлений Windows — чтобы не мешать спать. Капча по-прежнему появляется в окне браузера.\nНажмите, чтобы включить звук",
};
async function initSound() {
  const b = $("#btnSound");
  const paint = m => {
    b.classList.toggle("muted", m);
    b.innerHTML = m ? ICON.bellOff : ICON.bell;
    b.title = m ? SOUND_TIP.off : SOUND_TIP.on;
    b.dataset.muted = m ? "1" : "0";
  };
  try { paint((await api("/api/sound")).muted); } catch (e) { paint(false); }
  b.onclick = async () => {
    const r = await post("/api/sound", { muted: b.dataset.muted !== "1" });
    paint(r.muted);
    toast("ok", r.muted ? "Звук выключен" : "Звук включён", r.muted ? "Сигналов капчи и звука уведомлений не будет" : "При капче прозвучит сигнал");
  };
}

// ---------- окно объекта: история цен и личная заметка ----------
async function saveObjectNote(o, rawText) {
  const btn = $("#noteSave"), del = $("#noteDel");
  if (btn) btn.disabled = true;
  if (del) del.disabled = true;
  try {
    const r = await post("/api/note", { keys: o.items.map(key), text: rawText });
    o.note = r.text;
    o.note_ts = r.ts;
    o.items.forEach(i => { i.note = r.text; i.note_ts = r.ts; });
    o.text = [...o.items.map(i => `${i.title} ${i.address} ${i.description}`), o.note, o._impText || ""].join(" ").toLowerCase();
    const ta = $("#objNote");
    if (ta) ta.value = r.text;
    const st = $("#noteStatus");
    if (st) st.textContent = r.ts ? `сохранено ${tsLabel(r.ts)}` : "хранится только у вас, в базе";
    if (del) del.classList.toggle("hidden", !r.text);
    if (["cards", "table", "map", "changes"].includes(view)) render();
    else if (view === "imports" && IMP_BATCH_ID) openImportBatch(IMP_BATCH_ID);
    toast("ok", r.text ? "Заметка сохранена" : "Заметка удалена", r.text ? "Она видна на карточке и в выгрузке избранного" : "");
  } catch (e) {
    toast("warn", "Не удалось сохранить заметку", e.message);
  } finally {
    if (btn) btn.disabled = false;
    if (del) del.disabled = false;
  }
}

const FULL_DESC_CACHE = new Map();

function _bestDesc(o) {
  const getD = i => {
    const k = `${i.source}:${i.source_id}`;
    return FULL_DESC_CACHE.has(k) ? FULL_DESC_CACHE.get(k) : (i.description || "");
  };
  return o.manual_merged
    ? (getD(o.p) || o.items.map(getD).find(Boolean) || "")
    : (o.items.map(getD).sort((a, b) => b.length - a.length)[0] || "");
}

function openObject(id, focusNote = false) {
  const o = OBJS.find(x => x.id === id);
  if (!o) return;
  const changed = o.items.some(i => lastChange(i));
  const desc = _bestDesc(o);
  $("#modalBody").dataset.oid = o.id;
  $("#modalBody").innerHTML = `
    <div class="m-head">
      <div class="m-img">${o.img ? `<img src="/img/${encodeURIComponent(o.img.source)}/${encodeURIComponent(o.img.source_id)}" alt="">` : ""}</div>
      <div class="m-info">
        <div class="m-title">${esc(objTitle(o, { full: true }))}</div>
        <div class="addr">${ICON.pin}<span>${esc(o.address)}</span></div>
        <div class="m-price" title="Минимальная цена среди активных объявлений">${fmt(o.price)} ₽ <span class="meta">${o.property_type === "land" ? (o.price_sot ? `${fmt(o.price_sot)} ₽/сот.` : "—") : `${fmt(o.price_m2)} ₽/м²`}</span> ${oldPrice(o)}</div>
        <div class="tags">${tags(o)}</div>
        ${(typeof canSpotlight === "function" && canSpotlight()) ? `<div class="m-lan-acts" id="mLanActs">
          <button type="button" class="btn-sec sm spotlight-btn" id="mSpotBtn" data-spot="${esc(o.id)}">${ICON.spot}Подсветить партнёру</button>
          <button type="button" class="btn-sec sm" id="mSendPeer">${ICON.share}Отправить партнёру</button>
        </div>` : ""}
        ${offers(o, true)}
        <div class="m-note">
          <label for="objNote">Личная заметка</label>
          <textarea id="objNote" rows="2" maxlength="2000" placeholder="Впечатления от объекта, контакты, итог звонка, условия торга…">${esc(o.note || "")}</textarea>
          <div class="m-note-acts">
            <span class="meta" id="noteStatus">${o.note_ts ? `сохранено ${tsLabel(o.note_ts)}` : "хранится только у вас, в базе"}</span>
            <span class="m-note-btns">
              <button type="button" class="btn-sec sm ${o.note ? "" : "hidden"}" id="noteDel">Очистить</button>
              <button type="button" class="btn-pri sm" id="noteSave">${ICON.ok}Сохранить заметку</button>
            </span>
          </div>
        </div>
        ${(o.imported_notes && o.imported_notes.length) ? `<details class="m-imp-notes" open>
          <summary>Импортированные заметки (${o.imported_notes.length})</summary>
          <div class="min-list">${o.imported_notes.map(n => `<div class="min-item">
            <div class="min-head"><b>💬 ${esc(n.origin_name || "Импорт")}</b>${n.ts ? `<span>${tsLabel(n.ts)}</span>` : ""}</div>
            <div class="min-text">${esc(n.text)}</div></div>`).join("")}</div>
        </details>` : ""}
      </div>
    </div>
    <div class="m-chart-head"><h3>История цен по сайтам</h3><span class="meta">${changed ? "ступенька — изменение цены" : "цена не менялась с момента появления в базе"}</span>
      <button class="link sm" id="chObjScale"></button></div>
    <div class="chart-box tall"><canvas id="chObj"></canvas></div>
    <div class="m-hist">${priceTable(o)}</div>
    ${desc ? `<details class="m-desc"><summary>Описание</summary><p id="objFullDesc">${esc(desc)}</p></details>` : ""}`;
  $("#modal").classList.remove("hidden");
  const needFull = o.items.filter(i => i.desc_truncated && !FULL_DESC_CACHE.has(`${i.source}:${i.source_id}`));
  if (needFull.length) {
    const keysParam = needFull.map(i => `${i.source}:${i.source_id}`).join(",");
    api(`/api/listings/details?keys=${encodeURIComponent(keysParam)}`).then(res => {
      const items = (res && res.items) || {};
      for (const [k, v] of Object.entries(items)) {
        FULL_DESC_CACHE.set(k, (v && v.description) || "");
      }
      if ($("#modalBody")?.dataset?.oid !== o.id) return;
      const pEl = $("#objFullDesc");
      if (pEl) pEl.textContent = _bestDesc(o);
    }).catch(() => {});
  }
  drawObjectChart(o);
  const ta = $("#objNote");
  $("#noteSave").onclick = () => saveObjectNote(o, ta.value);
  $("#noteDel").onclick = () => saveObjectNote(o, "");
  ta.onkeydown = e => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); saveObjectNote(o, ta.value); } };
  if ($("#mSpotBtn")) $("#mSpotBtn").onclick = () => spotlightObject(o.id);
  if ($("#mSendPeer")) $("#mSendPeer").onclick = () => sendCardToPeersFlow(o.id);
  if (focusNote) requestAnimationFrame(() => ta.focus());
}

function priceTable(o) {
  const rows = [];
  o.items.forEach(i => {
    const h = i.history || [];
    h.forEach((p, k) => rows.push({ ts: p[0], i, price: p[1], prev: k ? h[k - 1][1] : null }));
    if (!i.active) rows.push({ ts: i.removed_at || i.last_seen, i, gone: true });
  });
  rows.sort((a, b) => (a.ts < b.ts ? 1 : -1));
  return `<table class="grid compact"><thead><tr><th>Когда</th><th>Сайт</th><th>Событие</th><th class="num">Цена</th></tr></thead><tbody>${rows.map(r => `<tr>
    <td>${tsLabel(r.ts)}</td><td><i class="sdot ${r.i.source}"></i> ${SRC[r.i.source]}</td>
    <td>${r.gone ? `<span class="kbadge k-removed">снято</span> ${esc(r.i.removed_reason || "")}` : r.prev == null ? '<span class="kbadge k-new">появилось</span>'
      : `<span class="kbadge ${r.price < r.prev ? "k-down" : "k-up"}">${r.price < r.prev ? "подешевело" : "подорожало"}</span> было ${fmt(r.prev)} ₽`}</td>
    <td class="num">${r.gone ? "" : fmt(r.price) + " ₽"}</td></tr>`).join("")}</tbody></table>`;
}

// Шкала графика цен: от нуля (по умолчанию) — изменение цены видно в настоящем масштабе: снижение на 300 тысяч
// при цене 10 млн выглядит как 3%, а не как обрыв. «По ценам» — ось от меньшей цены до большей, как раньше:
// видна каждая ступенька. Переключается кликом по графику или кнопкой над ним; выбор запоминается
let OBJ_ABS = store.get("rw.objChartAbs", "1") !== "0";
const SCALE_TIP = {
  abs: ["шкала от нуля", "Шкала от нуля: изменения цены видны в настоящем масштабе. Клик по графику — шкала по ценам, крупнее"],
  rel: ["шкала по ценам", "Шкала от меньшей цены до большей: видна каждая ступенька, но изменение выглядит крупнее, чем есть. Клик по графику — шкала от нуля"],
};

function drawObjectChart(o) {
  if (charts.chObj) charts.chObj.destroy();
  const btn = $("#chObjScale"), [lbl, tip] = SCALE_TIP[OBJ_ABS ? "abs" : "rel"];
  if (btn) {
    btn.textContent = lbl;
    btn.title = tip;
    btn.onclick = () => { OBJ_ABS = !OBJ_ABS; store.set("rw.objChartAbs", OBJ_ABS ? "1" : "0"); drawObjectChart(o); };
  }
  const now = Date.now();
  const per = {};
  const ds = o.items.map(i => {
    per[i.source] = (per[i.source] || 0) + 1;
    const pts = (i.history || []).map(h => ({ x: new Date(h[0]).getTime(), y: h[1] }));
    const end = i.active ? now : new Date(i.removed_at || i.last_seen).getTime();
    if (pts.length) pts.push({ x: end, y: pts[pts.length - 1].y });
    return { label: SRC[i.source] + (per[i.source] > 1 ? ` (${per[i.source]})` : "") + (i.active ? "" : " — снято"), data: pts, stepped: "before",
      borderColor: COLOR[i.source], backgroundColor: COLOR[i.source], borderWidth: 2, pointRadius: 3, pointHoverRadius: 6,
      borderDash: per[i.source] > 1 ? [6, 4] : undefined };
  });
  const xs = ds.flatMap(s => s.data.map(p => p.x));
  const short = xs.length && Math.max(...xs) - Math.min(...xs) < 3 * 864e5;  // короче трёх дней — подписи с часами
  const opt = chartBase();
  opt.scales.x = { type: "linear", grid: { display: false }, border: { color: css("--line-2") },
    ticks: { color: css("--muted"), font: { family: "Manrope" }, maxTicksLimit: 6, callback: v => short ? tsLabel(v) : new Date(v).toLocaleDateString("ru-RU", { day: "numeric", month: "short" }) } };
  opt.scales.y.ticks.callback = v => `${mln(v)} млн`;
  if (OBJ_ABS) opt.scales.y.min = 0;
  opt.interaction = { mode: "nearest", intersect: false };
  opt.plugins.tooltip.callbacks = { title: c => tsLabel(c[0].parsed.x), label: c => ` ${c.dataset.label}: ${fmt(c.parsed.y)} ₽` };
  // клик по полю графика (не по легенде: она прячет линию сайта) переключает шкалу
  const inPlot = (e, ch) => { const a = ch.chartArea; return e.x >= a.left && e.x <= a.right && e.y >= a.top && e.y <= a.bottom; };
  // пересоздать график — уже после того, как Chart.js закончит разбирать этот клик: внутри его обработчика
  // уничтоженный график роняет плагины («reading 'handleEvent'»)
  opt.onClick = (e, els, ch) => { if (btn && inPlot(e, ch)) setTimeout(() => btn.click(), 0); };
  opt.onHover = (e, els, ch) => { ch.canvas.style.cursor = inPlot(e, ch) ? "pointer" : "default"; };
  charts.chObj = new Chart($("#chObj"), { type: "line", data: { datasets: ds }, options: opt });
}

function closeModal() {
  if (typeof _ACTIVE_MODAL_BEFORE_CLOSE === "function") {
    try { _ACTIVE_MODAL_BEFORE_CLOSE(); } catch {}
    _ACTIVE_MODAL_BEFORE_CLOSE = null;
  }
  $("#modal").classList.add("hidden");
  $("#tip")?.classList.remove("on");
  if (charts.chObj) { charts.chObj.destroy(); delete charts.chObj; }
  if (typeof stopLanTimers === "function") stopLanTimers();
  if (typeof _cleanupMze === "function") _cleanupMze();
}
$("#modalX").onclick = closeModal;
let _modalDownOnBackdrop = false;
$("#modal").addEventListener("mousedown", e => { _modalDownOnBackdrop = (e.target.id === "modal"); });
$("#modal").addEventListener("click", e => {
  const ok = _modalDownOnBackdrop && e.target.id === "modal";
  _modalDownOnBackdrop = false;
  if (ok) closeModal();
});
document.addEventListener("keydown", e => {
  if (e.key !== "Escape") return;
  if (!$("#expMenu")?.classList.contains("hidden")) closeExportMenu();
  else if (!$("#modal").classList.contains("hidden")) closeModal();
  else if (ZE) endZoneEdit();  // Esc — отменить изменение круга
  else if (MERGE_PICK && (view === "cards" || view === "changes")) cancelMerge();
  else if (EXPORT_PICK.size && (view === "cards" || view === "changes" || view === "imports")) clearExportPick();
});
async function excludeOfferFromMerge(objectId, source, sourceId, triggerEl) {
  if (!objectId || !source || !sourceId || mergeBusy) return;
  $("#tip")?.classList.remove("on");
  mergeBusy = true;
  const busyOffer = (triggerEl || $(`#modalBody .offer-excl[data-src="${CSS.escape(source)}"][data-sid="${CSS.escape(sourceId)}"]`))?.closest(".offer");
  if (busyOffer) busyOffer.classList.add("is-busy");
  try {
    const r = await post("/api/objects/exclude", { object_id: objectId, source, source_id: sourceId, defer_snapshots: true });
    if (MERGE_PICK === objectId) MERGE_PICK = r.still_merged ? r.remaining_object_id : null;
    if (PICK === objectId) PICK = r.still_merged ? r.remaining_object_id : null;
    if (r.updated) applyListingUpdates(r.updated);
    else await loadData();
    if (view === "settings") renderDbInfo();
    if (r.still_merged && OBJS.some(x => x.id === r.remaining_object_id)) {
      openObject(r.remaining_object_id);
      toast("ok", "Исключено из объединения", `Отделено ${r.excluded_count} ${plural(r.excluded_count, "объявление", "объявления", "объявлений")} в самостоятельную карточку`);
    } else {
      closeModal();
      toast("ok", "Карточки разделены", "В объединении оставалась одна группа — все карточки вернулись к обычному виду");
    }
  } catch (e) {
    if (busyOffer) busyOffer.classList.remove("is-busy");
    toast("warn", "Не удалось исключить", e.message || String(e));
  } finally {
    mergeBusy = false;
  }
}

const hlOfferGroup = ag => $$("#modalBody .offer[data-ag]").forEach(el => el.classList.toggle("excl-hl", !!ag && el.dataset.ag === ag));
$("#modalBody").addEventListener("mouseover", e => {
  const b = e.target.closest(".offer-excl");
  if (b) hlOfferGroup(b.closest(".offer")?.dataset.ag || "");
});
$("#modalBody").addEventListener("mouseout", e => {
  const b = e.target.closest(".offer-excl");
  if (b && !b.contains(e.relatedTarget)) hlOfferGroup("");
});
$("#modalBody").addEventListener("focusin", e => {
  const b = e.target.closest(".offer-excl");
  if (b) hlOfferGroup(b.closest(".offer")?.dataset.ag || "");
});
$("#modalBody").addEventListener("focusout", e => {
  const b = e.target.closest(".offer-excl");
  if (b && !b.contains(e.relatedTarget)) hlOfferGroup("");
});
$("#modalBody").addEventListener("click", e => {
  const ex = e.target.closest(".offer-excl");
  if (ex) {
    e.preventDefault();
    e.stopPropagation();
    excludeOfferFromMerge($("#modalBody").dataset.oid, ex.dataset.src, ex.dataset.sid, ex);
    return;
  }
  const h = e.target.closest(".heart");
  if (h) toggleLike(h.closest("[data-id]")?.dataset.id, h);
});

// ---------- автообновление ----------
let AUTO = null;
const DAYS = ["пн", "вт", "ср", "чт", "пт", "сб", "вс"];
async function initAuto() {
  try { AUTO = await api("/api/schedule"); } catch (e) { return; }
  const sel = $("#autoHours"), custom = $("#autoCustom"), mode = $("#autoMode");
  const preset = ["1", "3", "6", "8", "12"].includes(String(AUTO.hours));
  sel.value = preset ? String(AUTO.hours) : "custom";
  custom.value = AUTO.hours;
  custom.classList.toggle("hidden", preset);
  $("#autoOn").checked = AUTO.enabled;
  mode.value = AUTO.mode === "weekly" ? "weekly" : "timer";
  $$(".src-run").forEach(c => { c.checked = AUTO.sources.includes(c.value); });
  const save = async patch => { AUTO = await post("/api/schedule", patch); tick(); };
  $("#autoOn").onchange = () => save({ enabled: $("#autoOn").checked, hours: currentHours(), sources: $$(".src-run:checked").map(i => i.value) });
  sel.onchange = () => {
    custom.classList.toggle("hidden", sel.value !== "custom");
    if (sel.value === "custom") { custom.focus(); return; }
    save({ hours: +sel.value });
  };
  custom.onchange = () => { if (+custom.value > 0) save({ hours: +custom.value }); };
  mode.onchange = async () => {
    await save({ mode: mode.value });
    if (mode.value === "weekly" && !(AUTO.slots || []).length) schedBox();  // расписания ещё нет — сразу его и зададим
  };
  $("#autoPlan").onclick = schedBox;
  $("#sources").addEventListener("change", () => save({ sources: $$(".src-run:checked").map(i => i.value) }));
  setInterval(tick, 1000);
  // пропуски запуска и идущие сборы меняются со временем — обновляем расписание раз в 20 с
  setInterval(() => api("/api/schedule").then(a => { AUTO = a; }).catch(() => {}), 20000);
  tick();
}
function currentHours() { return $("#autoHours").value === "custom" ? +$("#autoCustom").value || 6 : +$("#autoHours").value; }

// «пн–пт», «сб, вс», «каждый день» — подряд идущие дни сворачиваются в промежуток
function daysLabel(days) {
  const s = [...new Set(days)].sort((a, b) => a - b);
  if (s.length === 7) return "каждый день";
  const parts = [];
  for (let i = 0; i < s.length;) {
    let j = i;
    while (j + 1 < s.length && s[j + 1] === s[j] + 1) j++;
    parts.push(j - i >= 2 ? `${DAYS[s[i] - 1]}–${DAYS[s[j] - 1]}` : s.slice(i, j + 1).map(x => DAYS[x - 1]).join(", "));
    i = j + 1;
  }
  return parts.join(", ");
}
const slotsLabel = slots => (slots || []).map(s => `${daysLabel(s.days)} в ${s.time}`).join(" · ");

// Окно расписания: время запуска + дни недели у каждого пункта, плюс догонять ли пропущенное
function schedBox() {
  const slots = JSON.parse(JSON.stringify(AUTO.slots || []));
  // время — двумя списками: у input[type=time] формат берётся из языка браузера, и в окне
  // появлялось «09:00 AM», которое не влезало в поле
  const opts = (n, step, v) => {
    const vals = Array.from({ length: Math.ceil(n / step) }, (_, i) => i * step);
    if (!vals.includes(+v)) vals.push(+v);   // время из файла могло быть не кратно шагу
    return vals.sort((a, b) => a - b).map(x => `<option value="${String(x).padStart(2, "0")}"${+v === x ? " selected" : ""}>${String(x).padStart(2, "0")}</option>`).join("");
  };
  const row = (s, i) => `<div class="sch-slot" data-i="${i}">
    <span class="sch-time" title="Время запуска, местное, 24 часа">
      <select class="sch-h">${opts(24, 1, s.time.slice(0, 2))}</select><i>:</i><select class="sch-m">${opts(60, 5, s.time.slice(3))}</select></span>
    <span class="sch-days">${DAYS.map((d, n) => `<button class="sch-day ${s.days.includes(n + 1) ? "on" : ""}" data-d="${n + 1}" title="${d}">${d}</button>`).join("")}</span>
    <button class="icon-btn" data-del title="Убрать это время">${ICON.trash}</button></div>`;
  $("#modalBody").innerHTML = `<div class="sched"><h3>Расписание автообновления</h3>
    <p class="meta">Сбор выбранных сайтов запускается в это время в отмеченные дни. Время местное, по часам компьютера.
      Сайт, который в этот момент ещё собирает с прошлого раза, пропустит запуск — остальные запустятся.</p>
    <div class="sch-list" id="schList">${slots.map(row).join("")}</div>
    <div class="sch-tools"><button class="chip" id="schAdd">+ Добавить время</button><span class="sch-note" id="schNote"></span></div>
    <label class="sch-catch"><input type="checkbox" id="schCatch" ${AUTO.catch_up ? "checked" : ""}>
      <span>Догонять пропущенный запуск при старте программы
        <i>Программа не работала в назначенное время — тогда при следующем её запуске сбор начнётся сам, через полторы минуты.
          Выключено: пропущенное время просто пропускается, программа ждёт следующего по расписанию.</i></span></label>
    <div class="confirm-acts"><button class="btn-sec" data-c="no">Отмена</button><button class="btn-pri" id="schSave">Сохранить</button></div></div>`;
  $("#modal").classList.remove("hidden");
  const list = $("#schList"), note = $("#schNote"), save = $("#schSave");
  const read = () => $$(".sch-slot", list).map(el => ({
    time: `${el.querySelector(".sch-h").value}:${el.querySelector(".sch-m").value}`,
    days: $$(".sch-day.on", el).map(b => +b.dataset.d),
  }));
  const upd = () => {
    const cur = read();
    const bad = cur.some(s => !s.days.length || !s.time);
    $$(".sch-slot", list).forEach((el, i) => el.classList.toggle("bad", !cur[i].days.length || !cur[i].time));
    note.textContent = bad ? "у каждого времени нужен хотя бы один день недели" : cur.length ? slotsLabel(cur) : "расписание пустое — автообновление ничего не запустит";
    note.classList.toggle("warn", bad);
    save.disabled = bad;
  };
  list.onclick = e => {
    const day = e.target.closest(".sch-day"), del = e.target.closest("[data-del]");
    if (day) { day.classList.toggle("on"); upd(); }
    if (del) { del.closest(".sch-slot").remove(); upd(); }
  };
  list.onchange = upd;
  $("#schAdd").onclick = () => {
    const cur = read(), last = cur[cur.length - 1];
    const h = last ? (+last.time.slice(0, 2) + 3) % 24 : 9;   // новое время — через три часа от последнего
    list.insertAdjacentHTML("beforeend", row({ time: `${String(h).padStart(2, "0")}:00`, days: [1, 2, 3, 4, 5, 6, 7] }, cur.length));
    upd();
  };
  $('#modalBody [data-c="no"]').onclick = closeModal;
  save.onclick = async () => {
    save.disabled = true;
    try {
      AUTO = await post("/api/schedule", { mode: "weekly", slots: read(), catch_up: $("#schCatch").checked });
      $("#autoMode").value = "weekly";
      closeModal();
      tick();
      toast("ok", "Расписание сохранено", AUTO.slots.length
        ? `${slotsLabel(AUTO.slots)}${AUTO.enabled ? "" : " — включите автообновление, чтобы оно заработало"}`
        : "Пусто: автообновление ничего не запустит");
    } catch (e) {
      save.disabled = false;
      toast("warn", "Не получилось", e.message);
    }
  };
  upd();
}
let autoSkew = 0;
const hhmm = t => new Date(t).toLocaleTimeString("ru-RU", { hour: "2-digit", minute: "2-digit" });
// «сегодня в 21:00», «завтра в 09:00», «в пн, 09:00» — когда до запуска больше часа, часы с секундами не нужны
const whenJs = iso => {
  const d = new Date(iso), n = new Date(), day = x => new Date(x.getFullYear(), x.getMonth(), x.getDate());
  const days = Math.round((day(d) - day(n)) / 864e5), hm = hhmm(iso);
  return days === 0 ? `сегодня в ${hm}` : days === 1 ? `завтра в ${hm}`
    : days < 7 ? `в ${DAYS[(d.getDay() + 6) % 7]}, ${hm}` : `${d.toLocaleDateString("ru-RU", { day: "numeric", month: "short" })} в ${hm}`;
};
function tick() {
  const t = $("#autoTimer");
  if (!AUTO) return;
  $("#autoRow").classList.toggle("on", AUTO.enabled);
  const weekly = AUTO.mode === "weekly", sum = $("#autoPlanSum");
  $("#autoTimerCfg").classList.toggle("hidden", weekly);
  $("#autoPlan").classList.toggle("hidden", !weekly);
  sum.classList.toggle("hidden", !weekly);
  if (weekly) {
    sum.innerHTML = (AUTO.slots || []).length
      ? esc(slotsLabel(AUTO.slots)) + (AUTO.catch_up ? " · <b>догоняет пропущенное</b>" : "")
      : "расписание пустое — задайте время";
  }
  const skip = $("#autoSkip"), sk = AUTO.enabled ? Object.entries(AUTO.skipped || {}) : [];
  const ov = AUTO.enabled ? Object.entries(AUTO.overrun || {}) : [];
  skip.classList.toggle("hidden", !sk.length && !ov.length);
  skip.innerHTML = [...sk.map(([s, v]) => `${SRC[s]} ещё собирает${v.since ? ` с ${hhmm(v.since)}` : ""} — пропустил запуск ${hhmm(v.tick)}`),
    ...ov.map(([s, v]) => `⚠ ${SRC[s]}: ${v.streak} сбора подряд не уложились в шаг${v.avg_hours ? ` (сбор ~${v.avg_hours.toFixed(1)} ч)` : ""} — увеличьте шаг`)].join("<br>");
  if (!AUTO.enabled || !AUTO.next_run) {
    t.textContent = AUTO.enabled && weekly ? "расписание пустое" : "выключено";
    return;
  }
  const left = Math.max(0, (new Date(AUTO.next_run) - new Date()) / 1000);
  if (weekly && left > 3600) { t.innerHTML = `следующий запуск <b>${whenJs(AUTO.next_run)}</b>`; return; }
  const h = Math.floor(left / 3600), m = Math.floor(left % 3600 / 60), s = Math.floor(left % 60);
  t.innerHTML = left > 0 ? `следующий запуск через <b>${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}</b>` : "запускаю…";
  if (left <= 0 && Date.now() - autoSkew > 15000) { autoSkew = Date.now(); api("/api/schedule").then(a => { AUTO = a; }); }
}

// ---------- всплывающие подсказки ----------
// Любой элемент с title получает оформленную подсказку (многострочную, в стиле приложения)
function initTips() {
  const tip = $("#tip");
  let cur = null, timer = null;
  const show = (el, x, y) => {
    tip.textContent = el.dataset.tip;
    tip.classList.add("on");
    place(x, y);
  };
  const place = (x, y) => {
    const r = tip.getBoundingClientRect();
    let left = x + 14, top = y + 18;
    if (left + r.width > innerWidth - 8) left = x - r.width - 14;
    if (top + r.height > innerHeight - 8) top = y - r.height - 12;
    tip.style.left = `${Math.max(8, left)}px`;
    tip.style.top = `${Math.max(8, top)}px`;
  };
  document.addEventListener("mouseover", e => {
    const el = e.target.closest("[title], [data-tip]");
    if (!el || el === cur) return;
    if (el.hasAttribute("title")) { el.dataset.tip = el.getAttribute("title"); el.removeAttribute("title"); }
    if (!el.dataset.tip) return;
    cur = el;
    clearTimeout(timer);
    timer = setTimeout(() => show(el, e.clientX, e.clientY), 350);
  });
  document.addEventListener("mousemove", e => { if (tip.classList.contains("on")) place(e.clientX, e.clientY); });
  document.addEventListener("mouseout", e => {
    if (cur && !cur.contains(e.relatedTarget)) { cur = null; clearTimeout(timer); tip.classList.remove("on"); }
  });
  document.addEventListener("mousedown", () => { clearTimeout(timer); tip.classList.remove("on"); });
}

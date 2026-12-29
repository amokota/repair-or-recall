const $ = id => document.getElementById(id), num = n => n.toLocaleString("en-US");
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const oneIn = pct => Math.round(100 / pct), many = (n, one, more) => `${num(n)} ${n === 1 ? one : more}`;
const month = s => new Date(s + "T12:00").toLocaleDateString("en-US", { month: "short", year: "numeric" });
const niceModel = s => s.split(" ").map(w => w.length < 4 || /\d/.test(w) ? w : w[0] + w.slice(1).toLowerCase()).join(" ");
const B = INFO.bands, LOW = .05, HIGH = .15;
const TEXT = { high: "A new recall is much more likely than usual", raised: "A new recall is more likely than usual", low: "A new recall is unlikely" };
let all = false;

function fill(id, items, want) {
  $(id).innerHTML = items.map(([v, t]) => `<option value="${esc(v)}">${esc(t)}</option>`).join("");
  if (items.some(i => i[0] === want)) $(id).value = want;
}
const cars = () => CARS[$("make").value].cars;
function pickMake(model, year, part) {
  const m = $("make").value;
  if (CARS[m]) return pickModel(model, year, part);
  $("r").innerHTML = "<p>Loading...</p>";
  const s = document.createElement("script");
  s.src = `cars/${INFO.makes[m][1]}.js`;
  s.onload = () => { if ($("make").value === m) pickModel(model, year, part); };
  s.onerror = () => { $("r").innerHTML = "<p>This make could not be loaded. Check your connection and choose it again.</p>"; };
  document.head.append(s);
}
function pickModel(model, year, part) { fill("model", Object.keys(cars()).sort().map(x => [x, niceModel(x)]), model); pickYear(year, part); }
function pickYear(year, part) { fill("year", Object.keys(cars()[$("model").value]).sort().reverse().map(x => [x, x]), year); pickPart(part); }
function pickPart(part) {
  const has = cars()[$("model").value][$("year").value];
  fill("part", Object.entries(INFO.parts).map(([k, n]) => [k, n + (has[k] ? "" : " (no records)")]).sort((a, b) => a[1].localeCompare(b[1])), part);
  all = false; show();
}

function show() {
  const m = $("make").value, model = $("model").value, year = $("year").value, part = $("part").value, name = INFO.parts[part].toLowerCase();
  const [p, n, before, open, ids] = (cars()[model][year][part]) || [null, 0, 0, 0, []];
  const car = `${year} ${INFO.makes[m][0]} ${niceModel(model)}`, list = ids.map(i => [i, ...CARS[m].recalls[i]]);
  const past = list.length ? `<h2>${many(list.length, "recall already involves", "recalls already involve")} this part on some ${esc(car)} vehicles</h2>
    <p>If your car is included, the dealer fixes it for free. <a href="https://www.nhtsa.gov/recalls">Check your VIN</a>.</p>
    <ul class="recalls">${list.slice(0, all ? 99 : 3).map(([i, d, t]) => `<li>${esc(t)}<br><span>${month(d)}, <a href="https://www.nhtsa.gov/recalls?nhtsaId=${i}">${i}</a></span></li>`).join("")}</ul>
    ${list.length > 3 && !all ? `<button type="button" id="more">Show all ${list.length}</button>` : ""}`
    : `<h2>No recall found for this part on the ${esc(car)}</h2><p>Recalls change. <a href="https://www.nhtsa.gov/recalls">Check your VIN</a> to be sure.</p>`;
  const b = p === null ? null : p > HIGH ? "high" : p > LOW ? "raised" : "low";
  const why = [`${many(n, "owner complaint", "owner complaints")} about this part on this car in the last 12 months`,
    `${many(before, "recall", "recalls")} for this part on any ${esc(niceModel(model))} in the last 2 years`, open ? `${many(open, "open government investigation", "open government investigations")} into this part on this car` : ""].filter(Boolean);
  const next = b === null ? `<h2>No estimate for a new recall</h2><p>No owner complained to NHTSA about the ${esc(name)} of this car in the last 12 months. That is usually a good sign.</p>`
    : `<h2>${TEXT[b]}</h2><p class="odds ${b}">About 1 in ${oneIn(B[b].recalled_pct)}</p>
    <p>That is how often cars and parts with this rating got a new recall within a year. The average is 1 in ${oneIn(B.all.recalled_pct)}.</p>
    <h3>What we looked at</h3><ul>${why.map(x => `<li>${x}</li>`).join("")}</ul>
    <p class="soft" style="margin-top:12px">A new recall may be about a different fault in the same part, and may not include your car.</p>`;
  $("r").innerHTML = `<section>${past}</section><section>${next}</section>
    <section class="wide"><h2>Before you pay</h2><ol>
    <li><b>Do not wait with a safety repair.</b> Brakes, steering, air bags, fuel leaks and stalling come first.</li>
    <li>Ask the dealer if a recall or extended warranty covers the fault.</li>
    <li>Ask the shop to write the fault, the part and the price on the receipt. Keep it.</li>
    <li><a href="https://www.nhtsa.gov/report-a-safety-problem">Report the fault to NHTSA</a>. Complaints help start recalls.</li>
    <li>If a recall for the same fault comes later, ask the maker for your money back. Refund plans must reach back at least one year before the maker reported the defect. Conditions apply, for example if a warranty would have paid.</li></ol></section>`;
  if ($("more")) $("more").onclick = () => { all = true; show(); };
}

const c = INFO.check;
$("how").innerHTML = `<h2>How well does it work?</h2>
<p>We went back to December 2023, 2024 and 2025, rated every car and part with only what was known then, and looked at the next 12 months. Of those rated high, ${Math.round(B.high.recalled_pct)}% got a new recall, against ${B.all.recalled_pct.toFixed(1)}% overall. Raised: ${Math.round(B.raised.recalled_pct)}%. Low: ${B.low.recalled_pct.toFixed(1)}%.</p>
<p>A low rating is not a promise. In the last check, ${Math.round(c.bands.low.share_of_recalls_caught_pct)}% of the new recalls came from the low group, because most cars are in it and many recalls start inside the factory, without complaints.</p>`;
$("day").textContent = new Date(INFO.day + "T12:00").toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric" });
fill("make", Object.entries(INFO.makes).map(([k, v]) => [k, v[0]]).sort((a, b) => a[1].localeCompare(b[1])), "RAM");
$("make").onchange = () => pickMake(); $("model").onchange = () => pickYear($("year").value, $("part").value);
$("year").onchange = () => pickPart($("part").value); $("part").onchange = () => { all = false; show(); };
$("f").addEventListener("submit", e => e.preventDefault());
pickMake("2500", "2018", "SERVICE");

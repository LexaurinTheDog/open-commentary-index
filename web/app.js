const q = document.querySelector("#q"),
  results = document.querySelector("#results"),
  status = document.querySelector("#status"),
  filterButtons = [...document.querySelectorAll("#filters button")];
const fold = (s) =>
  String(s || "")
    .toLowerCase()
    .normalize("NFD")
    .replace(/\p{M}/gu, "")
    .trim();
const el = (tag, text, parent, href) => {
  const item = document.createElement(tag);
  item.textContent = text;
  if (href) item.href = href;
  parent.append(item);
  return item;
};
async function load(path) {
  const res = await fetch(path);
  if (!res.ok) throw Error(path);
  return res.json();
}
let catalog,
  activeJurisdiction = "ALL",
  serial = 0;

function syncFilterButtons() {
  for (const btn of filterButtons) {
    btn.setAttribute("aria-pressed", String(btn.dataset.jur === activeJurisdiction));
  }
}

function search(value) {
  const rawFolded = fold(value)
    .replace(/\s*\/\s*/g, "/")
    .replace(/\blistiny\b/, "listina")
    .replace(/\bustavy\b/, "ustava");
  const jurHint = /\b(sk|z\.?\s*z\.?|zb\.?)\b/.test(rawFolded)
    ? "SK"
    : /\b(cz|cr|sb\.?)\b/.test(rawFolded)
      ? "CZ"
      : null;
  const provision = rawFolded.match(/(§|cl\.?|clanek|clanok)\s*(\d+[a-z]*)\b/);
  const roman = rawFolded.match(/cl\.?\s+(i{1,3})\b/);
  const term = rawFolded
    .replace(provision?.[0] || "", "")
    .replace(roman?.[0] || "", "")
    .replace(/\b(sb\.?|z\.?\s*z\.?|zb\.?|cz|sk)\b/g, " ")
    .replace(/\s+/g, " ")
    .trim();

  const effectiveJur = jurHint || (activeJurisdiction === "ALL" ? null : activeJurisdiction);
  const pool = effectiveJur
    ? catalog.filter((d) => (d.jurisdiction || "CZ") === effectiveJur)
    : catalog;
  const exact = term
    ? pool.filter((d) => term === fold(d.abbreviation) || term === d.law)
    : [];
  const laws = exact.length
    ? exact
    : term
      ? pool.filter((d) =>
          fold(`${d.description} ${d.law} ${d.abbreviation} ${d.jurisdiction || "CZ"}`).includes(term),
        )
      : pool;
  return { laws, provision, roman };
}

function display(d, e, parent) {
  const article = el("article", "", parent);
  const row = el("div", "", article);
  row.className = "row";
  const path = e.path.slice(1);
  el(
    "a",
    e.coverage === "individual"
      ? e.heading
      : (e.type === "article" ? "Čl. " : "§ ") + e.number + " · " + e.heading,
    row,
    path,
  );
  const copy = el("button", "Kopírovat odkaz", row);
  copy.onclick = async () => {
    const url = new URL(path, location.href).href;
    try {
      await navigator.clipboard.writeText(url);
      copy.textContent = "Zkopírováno";
    } catch {
      window.prompt("Odkaz", url);
    }
  };
  const msg = {
    individual: d.jurisdiction === "SK" ? "Samostatný výklad" : "Samostatný výklad",
    shared: d.jurisdiction === "SK" ? "Spoločný výklad" : "Společný výklad",
    context: d.jurisdiction === "SK" ? "Iba širší oddiel" : "Pouze širší oddíl",
  }[e.coverage];
  const foot = el("small", `${d.jurisdiction || "CZ"} · ${msg} · `, article);
  el("a", "Zdroj na GitHubu", foot, e.source);
  for (const a of e.alternatives)
    el(
      "a",
      " · " + a.repository.split("/")[1] + " / " + a.heading,
      foot,
      a.url,
    );
}

function list(items, render) {
  let count = 0;
  function page() {
    for (const item of items.slice(count, count + 40)) render(item);
    count += 40;
    if (count < items.length) {
      const more = el("button", "Zobrazit další", results);
      more.onclick = () => {
        more.remove();
        page();
      };
    }
  }
  page();
}

async function draw() {
  const request = ++serial;
  results.replaceChildren();
  const { laws, provision, roman } = search(q.value);
  status.textContent =
    laws.length +
    " předpisů" +
    (provision && laws.length > 1 ? " · Vyberte předpis" : "");
  if (!laws.length) status.textContent = "Předpis nebyl nalezen.";
  if (laws.length !== 1) {
    list(laws, (d) => {
      const a = el("article", "", results);
      const jur = d.jurisdiction || "CZ";
      const sb = jur === "SK" ? "Z. z." : "Sb.";
      el(
        "a",
        `[${jur}] ${d.abbreviation} · ${d.law} ${sb}`,
        a,
        "?q=" +
          encodeURIComponent(
            [d.law, jur, roman?.[0], provision?.[0]].filter(Boolean).join(" "),
          ),
      );
      el("p", d.description, a);
      el("small", d.total + " odkazů", a);
    });
    return;
  }
  const d = laws[0];
  const jur = d.jurisdiction || "CZ";
  const sb = jur === "SK" ? "Z. z." : "Sb.";
  status.textContent = `[${jur}] ${d.abbreviation} · ${d.law} ${sb}`;
  const law = await load(d.json);
  if (request !== serial) return;
  const details = el("details", "", results);
  el("summary", "Pokrytí a zdroje · " + d.total + " odkazů", details);
  el("p", d.description, details);
  el(
    "p",
    "Samostatně " +
      (d.counts.individual || 0) +
      " · Společně " +
      (d.counts.shared || 0) +
      " · Pouze širší oddíl " +
      (d.counts.context || 0) +
      " · Více cílů " +
      d.duplicates +
      " · Ke kontrole " +
      d.issues.length,
    details,
  );
  for (const [repo, source] of Object.entries(d.sources))
    el(
      "a",
      repo +
        " @ " +
        source.commit.slice(0, 8) +
        (source.stale ? " · starší verze" : "") +
        " ",
      details,
      "https://github.com/" + repo + "/tree/" + source.commit,
    );
  el("a", " JSON ", details, d.json);
  const mdPath = jur === "SK" ? `sk/${d.law}/index.md` : `${d.law}/index.md`;
  el("a", " Markdown", details, mdPath);
  const entries = law.entries.filter(
    (e) =>
      !provision ||
      (e.number === provision[2] &&
        (provision[1] === "§"
          ? e.type.startsWith("section")
          : e.type === "article") &&
        (!roman || e.type === "section-" + roman[1].toUpperCase())),
  );
  if (!entries.length)
    el("p", "Ustanovení není v rejstříku. Podrobnosti jsou v přehledu.", results);
  list(entries, (e) => display(d, e, results));
}

try {
  try {
    catalog = await load("catalog-all.json");
  } catch {
    catalog = await load("catalog.json");
  }
  const start = new URLSearchParams(location.search).get("q");
  if (start) q.value = start;
  q.oninput = () => {
    history.replaceState(
      null,
      "",
      q.value ? "?q=" + encodeURIComponent(q.value) : location.pathname,
    );
    draw();
  };
  for (const btn of filterButtons) {
    btn.onclick = () => {
      activeJurisdiction = btn.dataset.jur || "ALL";
      syncFilterButtons();
      draw();
    };
  }
  for (const button of document.querySelectorAll("#examples button"))
    button.onclick = () => {
      q.value = button.textContent;
      q.dispatchEvent(new Event("input"));
    };
  draw();
} catch (error) {
  status.textContent = "Rejstřík se nepodařilo načíst.";
  console.error(error);
}

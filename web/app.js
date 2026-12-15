const q = document.querySelector("#q"),
  results = document.querySelector("#results"),
  status = document.querySelector("#status");
const fold = (s) =>
  s.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "").trim();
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
  serial = 0;
function search(value) {
  const text = fold(value)
    .replace(/\s*\/\s*/g, "/")
    .replace(/\blistiny\b/, "listina")
    .replace(/\bustavy\b/, "ustava");
  const provision = text.match(/(§|cl\.?|clanek)\s*(\d+[a-z]*)\b/);
  const roman = text.match(/cl\.?\s+(i{1,3})\b/);
  const term = text
    .replace(provision?.[0] || "", "")
    .replace(roman?.[0] || "", "")
    .replace(/\bsb\.?$/, "")
    .trim();
  const exact = catalog.filter(
    (d) => term === fold(d.abbreviation) || term === d.law,
  );
  const laws = exact.length
    ? exact
    : catalog.filter((d) =>
        fold(d.description + " " + d.law + " " + d.abbreviation).includes(term),
      );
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
    individual: "Samostatný výklad",
    shared: "Společný výklad",
    context: "Pouze širší oddíl",
  }[e.coverage];
  const foot = el("small", msg + " · ", article);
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
      el(
        "a",
        d.abbreviation + " · " + d.law + " Sb.",
        a,
        "?q=" +
          encodeURIComponent(
            [d.law, roman?.[0], provision?.[0]].filter(Boolean).join(" "),
          ),
      );
      el("p", d.description, a);
      el("small", d.total + " odkazů", a);
    });
    return;
  }
  const d = laws[0];
  status.textContent = d.abbreviation + " · " + d.law + " Sb.";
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
  el("a", " Markdown", details, d.law + "/index.md");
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
    el("p", "Pro toto ustanovení není v rejstříku dostupný odkaz.", results);
  list(entries, (e) => display(d, e, results));
}
function update() {
  draw().catch(() => {
    status.textContent = "Rejstřík nelze načíst. Obnovte stránku.";
  });
}
q.value = new URLSearchParams(location.search).get("q") || "";
load("catalog.json")
  .then((data) => {
    catalog = data;
    q.oninput = () => {
      history.replaceState(null, "", "?q=" + encodeURIComponent(q.value));
      update();
    };
    document.querySelectorAll("#examples button").forEach(
      (b) =>
        (b.onclick = () => {
          q.value = b.textContent;
          q.oninput();
        }),
    );
    update();
  })
  .catch(() => {
    status.textContent = "Katalog nelze načíst.";
  });

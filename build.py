from indexer import collect, candidates, pilot
from collections import defaultdict, Counter
from html import escape
from pathlib import Path
import json, shutil, sys, re

out = Path("dist")


def write(file, text):
    target = out / file
    target.parent.mkdir(exist_ok=True, parents=True)
    target.write_text(text, encoding="utf8")


def save(file, value):
    write(file, json.dumps(value, ensure_ascii=False, separators=(",", ":")))


def rank(e):
    return (
        e["coverage"] == "context",
        e["width"],
        e["repository"].split("/")[1].startswith("komentar-"),
    )


def key(e):
    n = e["number"]
    return e["type"], int(re.match(r"\d+", n)[0]), n


def publish(data):
    groups = defaultdict(list)
    for entry in data["entries"]:
        groups[entry["path"]].append(entry)
    selected = []
    for path, options in groups.items():
        first, *others = sorted(options, key=rank)
        first["alternatives"] = [o for o in others if o["coverage"] != "context"]
        selected.append(first)
        url = escape(first["url"])
        message = {
            "context": "Pouze odkaz na širší oddíl",
            "shared": "Společný výklad",
            "individual": "Komentář",
        }[first["coverage"]]
        redirect = (
            ""
            if first["coverage"] == "context"
            else f'<meta http-equiv="refresh" content="0;url={url}">'
        )
        write(
            path.strip("/") + "/index.html",
            f'<!doctype html><html lang="cs"><meta charset="utf-8">{redirect}<title>{escape(first["heading"])}</title><p>{message} · <a href="{url}">{escape(first["heading"])}</a></p><a href="{escape(first["source"])}">Zdroj</a></html>',
        )
    data["entries"] = sorted(selected, key=key)
    counts = Counter(e["coverage"] for e in selected)
    gaps = {}
    for kind in sorted({e["type"] for e in selected}):
        nums = {
            int(e["number"])
            for e in selected
            if e["type"] == kind and e["number"].isdigit()
        }
        if nums and max(nums) < 10000:
            gaps[kind] = sorted(set(range(1, max(nums) + 1)) - nums)
    id = data["law"]
    data.update(
        gaps=gaps,
        counts=counts,
        duplicates=sum(bool(e["alternatives"]) for e in selected),
    )
    save(id + "/index.json", data)
    md = [f"# {data['abbreviation']} · {id} Sb.", "", data["description"], ""]
    for e in data["entries"]:
        label = e["heading"].replace("[", "\\[").replace("]", "\\]")
        md.append(
            f"- [{'§' if e['type'].startswith('section') else 'Čl.'} {e['number']} · {label}]({e['url']})"
            + (" (širší oddíl)" if e["coverage"] == "context" else "")
        )
    write(id + "/index.md", "\n".join(md))
    return {k: v for k, v in data.items() if k != "entries"} | {
        "total": len(selected),
        "json": id + "/index.json",
    }


def main():
    rows = [r for r in candidates() if "--pilot" not in sys.argv or r[0] in pilot]
    laws = collect(rows)
    missing = {r[0] for r in rows} - {
        s.split("/")[1] for l in laws.values() for s in l["sources"]
    }
    if missing or not laws:
        raise ValueError(f"No indexed chapters: {missing}")
    if out.exists():
        shutil.rmtree(out)
    catalog = [publish(data) for data in laws.values()]
    save("catalog.json", catalog)
    report = [
        "# Kontrola pokrytí",
        "",
        "Mezery v číslování jsou podnětem ke kontrole. Samy o sobě nedokládají chybějící komentář. Rozsahy s písmeny a kapitoly bez ustanovení včetně příloh se uvádějí k ruční kontrole.",
        "",
    ]
    for d in catalog:
        report.extend(
            [
                f"## {d['abbreviation']} · {d['law']}",
                "",
                f"Počet odkazů {d['total']} · Více cílů {d['duplicates']}",
                "",
            ]
        )
        for repo, src in d["sources"].items():
            report.append(
                f"- [{repo}](https://github.com/{repo}/tree/{src['commit']}) · {src['commit']}"
                + (" · starší záznam" if src["stale"] else "")
            )
        for kind, gaps in d["gaps"].items():
            if gaps:
                report.append("- Mezery (" + kind + ") " + ", ".join(map(str, gaps)))
        for file, line, title in d["issues"]:
            report.append(f"- `{file}` L{line} · {escape(title)}")
        report.append("")
    write("coverage.md", "\n".join(report))
    write(
        "index.md",
        "# Open Commentary\n\n"
        + "\n".join(
            f"- [{d['abbreviation']} · {d['law']}]({d['law']}/index.md)"
            for d in catalog
        ),
    )
    for file in Path("web").glob("*"):
        shutil.copy(file, out)
    print(
        len(rows),
        "repositories",
        len(catalog),
        "laws",
        sum(d["total"] for d in catalog),
        "paths",
    )
    print("Empty:", [d["law"] for d in catalog if not d["total"]])
    print("Review:", sum(len(d["issues"]) for d in catalog), "issues")


if __name__ == "__main__":
    main()

from collections import Counter, defaultdict
from html import escape
from pathlib import Path
import json, re, shutil, sys

from fetch import candidates, pilot_all
from indexer import collect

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
    jur = data["jurisdiction"]
    is_sk = jur == "SK"
    groups = defaultdict(list)
    for entry in data["entries"]:
        groups[entry["path"]].append(entry)
    selected = []
    for path, options in groups.items():
        first, *others = sorted(options, key=rank)
        first["alternatives"] = [o for o in others if o["coverage"] != "context"]
        selected.append(first)
        url = escape(first["url"])
        message = (
            {
                "context": "Iba odkaz na širší oddiel",
                "shared": "Spoločný výklad",
                "individual": "Komentár",
            }
            if is_sk
            else {
                "context": "Pouze odkaz na širší oddíl",
                "shared": "Společný výklad",
                "individual": "Komentář",
            }
        )[first["coverage"]]
        redirect = (
            ""
            if first["coverage"] == "context"
            else f'<meta http-equiv="refresh" content="0;url={url}">'
        )
        lang = "sk" if is_sk else "cs"
        source_label = "Zdroj"
        write(
            path.strip("/") + "/index.html",
            f'<!doctype html><html lang="{lang}"><meta charset="utf-8">{redirect}<title>{escape(first["heading"])}</title><p>{message} · <a href="{url}">{escape(first["heading"])}</a></p><a href="{escape(first["source"])}">{source_label}</a></html>',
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
    json_rel = f"sk/{id}/index.json" if is_sk else f"{id}/index.json"
    md_rel = f"sk/{id}/index.md" if is_sk else f"{id}/index.md"
    sb_label = "Z. z." if is_sk else "Sb."
    wider_label = " (širší oddiel)" if is_sk else " (širší oddíl)"
    save(json_rel, data)
    md = [f"# {data['abbreviation']} · {id} {sb_label}", "", data["description"], ""]
    for e in data["entries"]:
        label = e["heading"].replace("[", "\\[").replace("]", "\\]")
        md.append(
            f"- [{'§' if e['type'].startswith('section') else 'Čl.'} {e['number']} · {label}]({e['url']})"
            + (wider_label if e["coverage"] == "context" else "")
        )
    write(md_rel, "\n".join(md))
    return {k: v for k, v in data.items() if k != "entries"} | {
        "total": len(selected),
        "json": json_rel,
    }


def write_reports(prefix, catalog, title_suffix):
    report = [
        f"# Kontrola pokrytí · {title_suffix}" if not prefix else f"# Kontrola pokrytia · {title_suffix}",
        "",
        "Medzery v číslovaní sú podnetom na kontrolu." if prefix else "Mezery v číslování jsou podnětem ke kontrole. Samy o sobě nedokládají chybějící komentář. Rozsahy s písmeny a kapitoly bez ustanovení včetně příloh se uvádějí k ruční kontrole.",
        "",
    ]
    for d in catalog:
        report.extend(
            [
                f"## {d['abbreviation']} · {d['law']}",
                "",
                f"Počet odkazov {d['total']} · Viac cieľov {d['duplicates']}" if prefix else f"Počet odkazů {d['total']} · Více cílů {d['duplicates']}",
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
                label = "Medzery" if prefix else "Mezery"
                report.append(f"- {label} (" + kind + ") " + ", ".join(map(str, gaps)))
        for file, line, title in d["issues"]:
            report.append(f"- `{file}` L{line} · {escape(title)}")
        report.append("")
    write(f"{prefix}coverage.md", "\n".join(report))
    write(
        f"{prefix}index.md",
        f"# Open Commentary · {title_suffix}\n\n"
        + "\n".join(
            f"- [{d['abbreviation']} · {d['law']}]({d['law']}/index.md)"
            for d in catalog
        ),
    )


def main():
    rows = [r for r in candidates() if "--pilot" not in sys.argv or r[1] in pilot_all]
    laws, skipped = collect(rows)
    indexed_repos = {s.split("/")[1] for l in laws.values() for s in l["sources"]}
    missing_pilot = ({r[1] for r in rows} & pilot_all) - indexed_repos
    if missing_pilot or not laws:
        raise ValueError(f"No indexed chapters: {missing_pilot or skipped}")
    if out.exists():
        shutil.rmtree(out)

    cz_catalog = []
    sk_catalog = []
    for data in laws.values():
        summary = publish(data)
        if data["jurisdiction"] == "SK":
            sk_catalog.append(summary)
        else:
            cz_catalog.append(summary)

    save("catalog.json", cz_catalog)
    save("sk/catalog.json", sk_catalog)
    save("catalog-all.json", cz_catalog + sk_catalog)
    write_reports("", cz_catalog, "České právo")
    write_reports("sk/", sk_catalog, "Slovenské právo")

    for file in Path("web").glob("*"):
        shutil.copy(file, out)
    all_catalog = cz_catalog + sk_catalog
    print(
        len(rows),
        "repositories,",
        len(cz_catalog),
        "CZ laws,",
        len(sk_catalog),
        "SK laws,",
        sum(d["total"] for d in all_catalog),
        "paths",
        f"(skipped {len(skipped)})" if skipped else "",
    )
    print("Empty:", [f"{d['jurisdiction']}:{d['law']}" for d in all_catalog if not d["total"]])
    print("Review:", sum(len(d["issues"]) for d in all_catalog), "issues")


if __name__ == "__main__":
    main()

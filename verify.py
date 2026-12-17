import json, subprocess, sys
from pathlib import Path
from urllib.parse import unquote
from indexer import parse, headings

assert parse("§ 104a, b, c — Test")[1] == ["104a", "104b", "104c"]
assert parse("§ 1245—1246 — Test")[1] == ["1245", "1246"]
assert parse("§ 110zzc–110zze")[1] == ["110zzc", "110zzd", "110zze"]
assert parse("Čl. II § 1")[0] == "section-II"
assert parse("Článok 1 — Základné princípy")[1] == ["1"]
assert parse("§ 420 — Zodpovednosť za škodu")[1] == ["420"]
assert not parse("Viz § 22")
assert not list(headings("```\n## § 4\n```"))

root = Path("dist")
cz_catalog = json.loads((root / "catalog.json").read_text())
sk_catalog = json.loads((root / "sk" / "catalog.json").read_text())
all_catalog = json.loads((root / "catalog-all.json").read_text())
assert len(all_catalog) == len(cz_catalog) + len(sk_catalog)
assert all(d["jurisdiction"] == "CZ" for d in cz_catalog)
assert all(d["jurisdiction"] == "SK" for d in sk_catalog)

samples = {
    "89/2012/2",
    "89/2012/2910",
    "89/2012/1245",
    "89/2012/1246",
    "99/1963/142a",
    "1/1993/cl/1",
    "2/1993/cl/36",
    "sk/40/1964/420",
    "sk/160/2015/cl/1",
    "sk/160/2015/137",
    "sk/300/2005/1",
}
checked = {}
for d in all_catalog:
    data = json.loads((root / d["json"]).read_text())
    assert data["entries"], f"{d['jurisdiction']}:{d['law']}"
    paths = set()
    for e in data["entries"]:
        path = e["path"].strip("/")
        expected_prefix = f"sk/{d['law']}/" if d["jurisdiction"] == "SK" else f"{d['law']}/"
        assert path not in paths and path.startswith(expected_prefix), (path, expected_prefix)
        paths.add(path)
        assert e["url"] in (root / path / "index.html").read_text()
        assert e["source"].startswith(
            "https://github.com/"
            + e["repository"]
            + "/blob/"
            + d["sources"][e["repository"]]["commit"]
        )
        if path in samples:
            assert e["coverage"] != "context"
            checked[path] = e["url"]

assert checked.keys() == samples, (set(samples) - set(checked.keys()))
assert checked["89/2012/1245"] == checked["89/2012/1246"]
if "--live" in sys.argv:
    for url in sorted(set(checked.values())):
        page, anchor = url.split("#")
        html = subprocess.check_output(["curl", "-fsSL", "--retry", "2", page]).decode()
        assert '"anchor":"' + unquote(anchor) + '"' in html, url
        print("Verified", url)
print("Index checks passed:", len(cz_catalog), "CZ laws +", len(sk_catalog), "SK laws")

import json, re, sys, subprocess
from pathlib import Path
from urllib.parse import unquote
from indexer import parse, headings

assert parse("§ 104a, b, c — Test")[1] == ["104a", "104b", "104c"]
assert parse("§ 1245—1246 — Test")[1] == ["1245", "1246"]
assert parse("§ 110zzc–110zze")[1] == ["110zzc", "110zzd", "110zze"]
assert parse("Čl. II § 1")[0] == "section-II"
assert not parse("Viz § 22")
assert not list(headings("```\n## § 4\n```"))
root = Path("dist")
catalog = json.loads((root / "catalog.json").read_text())
samples = {
    "89/2012/2",
    "89/2012/2910",
    "89/2012/1245",
    "89/2012/1246",
    "99/1963/142a",
    "1/1993/cl/1",
    "2/1993/cl/36",
}
checked = {}
for d in catalog:
    data = json.loads((root / d["json"]).read_text())
    assert data["entries"], d["law"]
    paths = set()
    for e in data["entries"]:
        path = e["path"].strip("/")
        assert path not in paths and path.startswith(d["law"] + "/")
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
assert checked.keys() == samples and checked["89/2012/1245"] == checked["89/2012/1246"]
if "--live" in sys.argv:
    for url in sorted(set(checked.values())):
        page, anchor = url.split("#")
        html = subprocess.check_output(["curl", "-fsSL", "--retry", "2", page]).decode()
        assert '"anchor":"' + unquote(anchor) + '"' in html, url
        print("Verified", url)
print("Index checks passed")

import concurrent.futures, pathlib, re, subprocess, sys, tarfile, time

cache = pathlib.Path(".cache")
cache.mkdir(exist_ok=True)
owner = "LexaurinTheDog"
pilot = {
    "Komentar-OZ-89-2012",
    "Komentar-OSR-99-1963",
    "Komentar-Ustava-Listina-1-2-1993",
}
pilot_sk = {
    "Komentar-SK-OZ-40-1964",
    "Komentar-SK-CSP-160-2015",
    "Komentar-SK-TZ-300-2005",
}
pilot_all = pilot | pilot_sk


def discover():
    result = subprocess.check_output(
        [
            "gh",
            "api",
            "--paginate",
            f"users/{owner}/repos?per_page=100&type=owner",
            "--jq",
            r'.[]|[.name,((.description // "") | gsub("[\r\n\t]+"; " ")),.default_branch,.size,.pushed_at]|@tsv',
        ],
        text=True,
    )
    (cache / "repos").write_text(result, encoding="utf8")


def candidates():
    for line in (cache / "repos").read_text(encoding="utf8").splitlines():
        parts = line.split("\t")
        if len(parts) < 5:
            continue
        name, desc, branch, _, stamp = parts[:5]
        lower = name.lower()
        if lower.startswith("komentar-sk-"):
            yield "SK", name, desc, branch, stamp
        elif lower.startswith("komentar-") and ("Sb." in desc or name in pilot):
            yield "CZ", name, desc, branch, stamp


def download(row):
    _, name, _, branch, stamp = row
    archive = cache / (name + ".tgz")
    version = cache / (name + ".stamp")
    if archive.exists() and version.exists() and version.read_text() == stamp:
        return
    temp = archive.with_suffix(".tmp")
    try:
        subprocess.run(
            [
                "curl",
                "-fsSL",
                "--max-time",
                "90",
                "--retry",
                "3",
                "-o",
                str(temp),
                f"https://codeload.github.com/{owner}/{name}/tar.gz/refs/heads/{branch}",
            ],
            check=True,
        )
        with tarfile.open(temp) as t:
            assert re.fullmatch("[a-f0-9]{40}", t.pax_headers["comment"])
            assert any(m.name.endswith(".md") for m in t)
        temp.replace(archive)
        version.write_text(stamp)
    except Exception as e:
        print(name, e, flush=True)
    time.sleep(0.25)


if __name__ == "__main__":
    if "--cached" not in sys.argv:
        discover()
    rows = list(candidates())
    for selected in (True, False):
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            list(pool.map(download, [r for r in rows if (r[1] in pilot_all) == selected]))
        print("Pilot downloaded" if selected else f"{len(rows)} candidates", flush=True)
        if "--pilot" in sys.argv:
            break

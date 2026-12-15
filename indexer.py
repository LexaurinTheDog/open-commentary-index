import re, json, tarfile, subprocess, hashlib

from urllib.parse import quote
from pathlib import Path
from fetch import candidates, cache, owner, pilot


def law(name, desc, file):
    if "Ustava-Listina" in name:
        return ("2/1993", "Listina") if "listina" in file else ("1/1993", "Ústava")
    if "JRPS-" in name and "senatu" in file:
        return "107/1999", "JŘS"
    if "GDPR-" in name:
        return None if "gdpr-" in file else ("110/2019", "ZZOÚ")
    if "EnSt-" in name and "vyhlaska" not in file:
        return None
    if "Volby-" in name:
        return elections(file)
    number = re.search(r"(\d+/\d{4})\s*Sb\.", desc)[1]
    abbrev = {"182/2006": "InsZ", "40/2009": "TZ", "99/1963": "OSŘ"}.get(
        number, name.split("-")[1]
    )
    return number, abbrev


def headings(markdown):
    fence = None
    for n, line in enumerate(markdown.splitlines(), 1):
        if fence:
            if re.fullmatch(
                r" {0,3}" + fence[0] + "{" + str(len(fence)) + r",}\s*", line
            ):
                fence = None
        elif m := re.match(r" {0,3}(`{3,}|~{3,})", line):
            fence = m[1]
        elif m := re.match(r"^ {0,3}#{1,6}\s+(.+)", line):
            yield n, re.sub(r"\s+#+\s*$", "", m[1]).strip()


start = re.compile(r"^(§{1,2}|čl\.?|článek|články)\s*(\d+[a-z]{0,4})\b", re.I)
more = re.compile(
    r"^\s*(–|—|-|až|,|a|;)\s*(?:§{1,2}|čl\.?)?\s*(\d+[a-z]{0,4}|[a-z])\b", re.I
)


def parse(title):
    if nested := re.match(r"^Čl\. (I{1,3}) (§.*)", title):
        kind, nums, label = parse(nested[2])
        return "section-" + nested[1], nums, label
    m = start.match(title)
    if not m:
        return
    kind = "section" if m[1].startswith("§") else "article"
    nums = [m[2].lower()]
    rest = title[m.end() :]
    while m := more.match(rest):
        prev = nums[-1]
        end = m[2].lower()
        if end.isalpha():
            if not re.search("[a-z]$", prev):
                break
            end = re.match(r"\d+", prev)[0] + end
        if m[1] in ("–", "—", "-", "až"):
            if prev.isdigit() and end.isdigit() and 0 < int(end) - int(prev) <= 4000:
                nums.extend(str(i) for i in range(int(prev) + 1, int(end) + 1))
            elif (
                prev[:-1] == end[:-1]
                and prev[-1].isalpha()
                and end[-1].isalpha()
                and prev[-1] < end[-1]
            ):
                nums.extend(
                    prev[:-1] + chr(i)
                    for i in range(ord(prev[-1]) + 1, ord(end[-1]) + 1)
                )
            else:
                a, b = int(re.match(r"\d+", prev)[0]), int(re.match(r"\d+", end)[0])
                if not 0 <= b - a <= 4000:
                    raise ValueError(title)
                nums.extend(str(i) for i in range(a + 1, b + 1))
                if end != str(b):
                    if a == b and end.startswith(prev) and len(end) == len(prev) + 1:
                        nums.extend(prev + chr(i) for i in range(97, ord(end[-1]) + 1))
                    else:
                        nums.append(end)
        else:
            nums.append(end)
        rest = rest[m.end() :]
    return kind, list(dict.fromkeys(nums)), re.sub(r"^[\s.:–—-]+", "", rest)


def scan(row, node):
    name, desc, branch, stamp = row
    archive = cache / (name + ".tgz")
    version = hashlib.sha256(
        Path(__file__).read_bytes() + Path("anchors.mjs").read_bytes() + desc.encode()
    ).hexdigest()
    with tarfile.open(archive) as t:
        sha = t.pax_headers["comment"]
        saved = cache / (name + ".json")
        if saved.exists():
            old = json.loads(saved.read_text())
            if old["key"] == version + sha:
                return old
        result = dict(
            key=version + sha, commit=sha, chapters=[], issues=[], metadata=[]
        )
        for f in t:
            path = f.name.partition("/")[2]
            if path in ("README.md", "INDEX.md"):
                result["metadata"].append(
                    t.extractfile(f).read().decode().splitlines()[0]
                )
            if not re.fullmatch(r"(?!00)\d+[^/]*\.md", path):
                continue
            identity = law(name, desc, path)
            if not identity:
                continue
            rows = list(headings(t.extractfile(f).read().decode()))
            print(json.dumps(rows), file=node.stdin, flush=True)
            entries = []
            for n, title, anchor in json.loads(node.stdout.readline()):
                suffix = re.search(r"\(((?:§{1,2}|Čl\.)\s*\d[^()]*)\)\s*$", title, re.I)
                context = False
                try:
                    parsed = parse(title)
                    if (
                        not parsed
                        and suffix
                        and not re.search(
                            r"vazb|vztah|srovn|odkaz|souvis|judikatur|rozdíl|proti |kazuistika|synoptická|shrnutí|přehled",
                            title,
                            re.I,
                        )
                    ):
                        parsed = parse(suffix[1])
                        if parsed and not parsed[2]:
                            parsed = (*parsed[:2], title[: suffix.start()].strip())
                            context = bool(
                                re.match(
                                    r"^(?:Kapitola|Část|Hlav[ay]|Díl|Oddíl|Pododdíl|§)",
                                    title,
                                    re.I,
                                )
                            )
                        else:
                            parsed = None
                except ValueError:
                    parsed = None
                if parsed:
                    if "priloh" in path and parsed[0] == "article":
                        result["issues"].append([path, n, title])
                        continue
                    if (
                        re.search(r"\d[a-z]*\s*[–—-]\s*(?:§\s*)?\d+[a-z]", title)
                        and len(parsed[1]) > 1
                    ):
                        result["issues"].append([path, n, title])
                    entries.append([n, title, anchor, *parsed, context])
                elif re.match(r"^(?:§|čl\.|článek\b)", title, re.I):
                    result["issues"].append([path, n, title])
            if not entries:
                result["issues"].append([path, 0, "Bez rozpoznaného ustanovení"])
            result["chapters"].append([identity, path, entries])
    saved.write_text(json.dumps(result, ensure_ascii=False))
    return result


def collect(rows):
    laws = {}
    with subprocess.Popen(
        ["node", "anchors.mjs"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as node:
        for row in rows:
            name, desc, branch, stamp = row
            result = scan(row, node)
            stale = (cache / (name + ".stamp")).read_text() != stamp
            repo = owner + "/" + name
            for (id, abbr), file, entries in result["chapters"]:
                data = laws.setdefault(
                    id,
                    dict(
                        law=id,
                        abbreviation=abbr,
                        description=desc,
                        sources={},
                        issues=[],
                        entries=[],
                    ),
                )
                if repo not in data["sources"]:
                    data["sources"][repo] = dict(
                        commit=result["commit"],
                        stale=stale,
                        metadata=result["metadata"],
                    )
                data["issues"].extend(i for i in result["issues"] if i[0] == file)
                base = "https://github.com/" + repo + "/blob/"
                for line, title, anchor, kind, nums, label, context in entries:
                    for num in nums:
                        prefix = (
                            "/cl/"
                            if kind == "article"
                            else "/cl/" + kind.split("-")[1].lower() + "/"
                            if "-" in kind
                            else "/"
                        )
                        path = "/" + id + prefix + num + "/"
                        data["entries"].append(
                            dict(
                                jurisdiction="CZ",
                                law=id,
                                abbreviation=abbr,
                                type=kind,
                                number=num,
                                title=label,
                                heading=title,
                                repository=repo,
                                file=file,
                                anchor=anchor,
                                path=path,
                                width=len(nums),
                                coverage="context"
                                if context
                                else "shared"
                                if len(nums) > 1
                                else "individual",
                                url=base
                                + quote(branch, safe="")
                                + "/"
                                + quote(file)
                                + "#"
                                + quote(anchor),
                                source=base
                                + result["commit"]
                                + "/"
                                + quote(file)
                                + "?plain=1#L"
                                + str(line),
                            )
                        )
        node.stdin.close()
    if node.returncode:
        raise RuntimeError("Anchor generator failed")
    return laws


def elections(file):
    return {
        "01-parlament.md": ("247/1995", "Volby PČR"),
        "02-prezident.md": ("275/2012", "Volba prezidenta"),
        "03-obce.md": ("491/2001", "Volby obce"),
        "04-evropsky-parlament.md": ("62/2003", "Volby EP"),
    }[file]

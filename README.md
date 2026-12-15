# Open Commentary · České právo

[Vyhledávání](https://lexaurinthedog.github.io/open-commentary-index/) · [Katalog JSON](https://lexaurinthedog.github.io/open-commentary-index/catalog.json) · [Markdown](https://lexaurinthedog.github.io/open-commentary-index/index.md) · [Kontrola pokrytí](https://lexaurinthedog.github.io/open-commentary-index/coverage.md)

Rejstřík propojuje citace českých předpisů s nadpisy ve veřejných komentářích účtu LexaurinTheDog. Vychází z členění komentářů. Právní stav, účinnost ani úplnost výkladu neověřuje.

| Citace | Odkaz |
|---|---|
| § 2910 OZ | [89/2012/2910/](https://lexaurinthedog.github.io/open-commentary-index/89/2012/2910/) |
| § 142a OSŘ | [99/1963/142a/](https://lexaurinthedog.github.io/open-commentary-index/99/1963/142a/) |
| čl. 36 Listiny | [2/1993/cl/36/](https://lexaurinthedog.github.io/open-commentary-index/2/1993/cl/36/) |
| čl. II § 1 zákona směnečného a šekového | [191/1950/cl/ii/1/](https://lexaurinthedog.github.io/open-commentary-index/191/1950/cl/ii/1/) |

## Využití dat

V souboru `catalog.json` má každý předpis relativní cestu `json` k podrobnému rejstříku, například [89/2012/index.json](https://lexaurinthedog.github.io/open-commentary-index/89/2012/index.json). Hodnotu `entries[].path` připojte za základní adresu `https://lexaurinthedog.github.io/open-commentary-index`. Pro přímý přechod na GitHub použijte `url`. Pole `source` odkazuje na řádek konkrétní revize.

- `individual` označuje nadpis pro jediné ustanovení.
- `shared` označuje společný výklad. Čísla uvnitř výslovně uvedených rozsahů se odvozují z nadpisu.
- `context` nabízí širší oddíl s ručním přechodem. Samostatný výklad se nepodařilo rozpoznat.

Přednost má konkrétní výklad, poté užší rozsah. Další výklady jsou v `alternatives`. Při shodě má přednost řada Komentar- před starší řadou komentar-. U rozsahů s různými písmennými příponami mohou chybět vložená ustanovení. Záznamy `issues` zahrnují i přílohy bez samostatných paragrafů. Pole `gaps` ukazuje mezery v celých číslech po nejvyšší nalezené číslo.

## Sestavení

Použijte Python 3.11+, Node.js 22+, npm, curl a přihlášené GitHub CLI. Z kořene repozitáře spusťte

```sh
npm ci --ignore-scripts
python3 fetch.py
python3 build.py
python3 verify.py --live
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Pro pilotní sestavení přidejte k fetch.py i build.py parametr `--pilot`. Kontrola bez `--live` ověřuje místní cesty. Přepínač `--live` navíc ověří vzorek kotev na GitHubu.

GitHub Actions denně v 03.37 UTC a při změně hlavní větve prochází veřejné repozitáře s předponou Komentar- a údajem Sb. v popisu včetně výjimek v souboru fetch.py. Změny sleduje podle pushed_at a zpracovává číslované kapitoly v kořeni mimo úvod 00. Sdružené předpisy vyžadují přiřazení kapitol ve funkci law. Při chybě stažení se použije poslední dostupná kopie s příznakem stale. Bez kopie se publikace zastaví. Změna formátu zdrojů může vyžadovat úpravu pravidel.

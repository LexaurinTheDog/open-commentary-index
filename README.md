# Open Commentary · České a slovenské právo

[Vyhledávání](https://lexaurinthedog.github.io/open-commentary-index/) · [Katalog CZ + SK JSON](https://lexaurinthedog.github.io/open-commentary-index/catalog-all.json) · [Katalog CZ JSON](https://lexaurinthedog.github.io/open-commentary-index/catalog.json) · [Katalog SK JSON](https://lexaurinthedog.github.io/open-commentary-index/sk/catalog.json) · [Kontrola pokrytí CZ](https://lexaurinthedog.github.io/open-commentary-index/coverage.md) · [Kontrola pokrytia SK](https://lexaurinthedog.github.io/open-commentary-index/sk/coverage.md)

Rejstřík propojuje citace českých a slovenských právních předpisů s nadpisy ve veřejných komentářích účtu LexaurinTheDog. Vychází z členění komentářů. Právní stav, účinnost ani úplnost výkladu neověřuje.

| Jurisdikce | Citace | Odkaz |
|---|---|---|
| CZ | § 2910 OZ | [89/2012/2910/](https://lexaurinthedog.github.io/open-commentary-index/89/2012/2910/) |
| CZ | § 142a OSŘ | [99/1963/142a/](https://lexaurinthedog.github.io/open-commentary-index/99/1963/142a/) |
| CZ | čl. 36 Listiny | [2/1993/cl/36/](https://lexaurinthedog.github.io/open-commentary-index/2/1993/cl/36/) |
| CZ | čl. II § 1 zákona směnečného a šekového | [191/1950/cl/ii/1/](https://lexaurinthedog.github.io/open-commentary-index/191/1950/cl/ii/1/) |
| SK | § 420 OZ | [sk/40/1964/420/](https://lexaurinthedog.github.io/open-commentary-index/sk/40/1964/420/) |
| SK | § 137 CSP | [sk/160/2015/137/](https://lexaurinthedog.github.io/open-commentary-index/sk/160/2015/137/) |
| SK | čl. 1 CSP | [sk/160/2015/cl/1/](https://lexaurinthedog.github.io/open-commentary-index/sk/160/2015/cl/1/) |

## Využití dat

- `catalog-all.json` obsahuje sjednocený seznam českých (`jurisdiction: "CZ"`) i slovenských (`jurisdiction: "SK"`) předpisů. Samostatně jsou zachovány i `catalog.json` (CZ) a `sk/catalog.json` (SK).
- Každý předpis nese relativní cestu `json` k podrobnému rejstříku (např. [89/2012/index.json](https://lexaurinthedog.github.io/open-commentary-index/89/2012/index.json), resp. [sk/160/2015/index.json](https://lexaurinthedog.github.io/open-commentary-index/sk/160/2015/index.json)).

- `individual` označuje nadpis pro jediné ustanovení.
- `shared` označuje společný výklad. Čísla uvnitř výslovně uvedených rozsahů se odvozují z nadpisu.
- `context` nabízí širší oddíl s ručním přechodem. Samostatný výklad se nepodařilo rozpoznat.

## Sestavení

```sh
npm ci --ignore-scripts
python3 fetch.py
python3 build.py
python3 verify.py --live
```

Pro pilotní sestavení (3 CZ + 3 SK kódexy) přidejte parametr `--pilot` ke skriptům `fetch.py` a `build.py`. GitHub Actions denně v 03.37 UTC a při změně `main` prochází veřejné české repozitáře (`Komentar-*` se `Sb.`) i slovenské repozitáře (`Komentar-SK-*`).

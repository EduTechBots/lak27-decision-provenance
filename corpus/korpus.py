#!/usr/bin/env python3
"""
korpus.py — pozyskiwanie i kontrola kompletnosci korpusu do przegladu systematycznego
Projekt: "When Was the Design Decided?" — LAK27, protokol v1.1

Co robi:
  harvest  — pobiera rekordy z OpenAlex dla zadanego zrodla i zakresu lat
  enrich   — uzupelnia metadane (zwlaszcza abstrakty) dla pliku RIS z ACM DL
  report   — sprawdza kompletnosc i wypisuje, czego brakuje
  screening— generuje CSV gotowe do wklejenia w zakladke "Screening"
  upload   — wysyla rekordy do Zotero przez Web API (opcjonalnie)

Czego NIE robi:
  Nie koduje. Nie ocenia trafnosci. Nie decyduje o wlaczeniu ani wykluczeniu.
  Bloki B i G protokolu koduje czlowiek — patrz uzasadnienie w protokole i w rozmowie.

Wymagania:
  python 3.9+
  pip install requests

Konfiguracja:
  Przy pierwszym uruchomieniu skrypt tworzy obok siebie plik korpus_config.json.
  Wpisz tam swoj adres e-mail (pole 'mailto') — OpenAlex i Crossref o niego prosza.
  Klucz Zotero i liste ISBN-ow tomow tez mozna tam zapisac raz na zawsze.
  Podmiana samego korpus.py NIE kasuje tego pliku.
  Podglad: python korpus.py config

Uzycie (kolejnosc typowa):
  python korpus.py harvest --source jla --from 2019 --to 2026 --out jla.json
  python korpus.py harvest --source lak --from 2019 --to 2026 --out lak.json
  python korpus.py enrich  --ris acm_export.ris --out acm_enriched.json
  python korpus.py report  --in lak.json jla.json acm_enriched.json --out raport.csv
  python korpus.py screening --in lak.json jla.json acm_enriched.json --out screening.csv
  python korpus.py upload  --in lak.json --library-id 123456 --api-key XXXX

WAZNE: przed kazdym uruchomieniem 'harvest' zapisz w zakladce "Wyszukiwanie"
date, baze, dokladny ciag i liczbe trafien. Skrypt wypisuje liczbe trafien na koncu.
"""

import argparse
import csv
import html
import json
import os
import re
import sys
import time
from typing import Dict, List, Optional

try:
    import requests
except ImportError:
    sys.exit("Brak biblioteki requests. Uruchom: pip install requests")

# ----------------------------------------------------------------- konfiguracja

# Ustawienia trzymamy w osobnym pliku korpus_config.json, obok skryptu.
# Dzieki temu podmiana samego korpus.py nie kasuje Twoich danych.
CONFIG_NAME = "korpus_config.json"
CONFIG_TEMPLATE = {
    "mailto": "TWOJ.EMAIL@uczelnia.pl",
    "zotero_api_key": "",
    "zotero_library_id": "",
    "zotero_library_type": "users",
    "zotero_collection": "",
    "lak_isbn": [],
    "_uwaga": "Nie wysylaj tego pliku nikomu — zawiera klucz Zotero."
}

CONFIG: Dict = {}
MAILTO = ""

OPENALEX = "https://api.openalex.org/works"
OPENALEX_SOURCES = "https://api.openalex.org/sources"
CROSSREF = "https://api.crossref.org/works"
CACHE_DIR = ".cache_korpus"
SLEEP = 0.15  # sekundy miedzy zapytaniami


def _config_path() -> str:
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), CONFIG_NAME)


def load_config(require_mail: bool = True) -> Dict:
    """Wczytuje konfiguracje. Przy pierwszym uruchomieniu tworzy szablon i konczy."""
    global CONFIG, MAILTO
    path = _config_path()
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(CONFIG_TEMPLATE, f, ensure_ascii=False, indent=2)
        print(f"Utworzylam plik konfiguracyjny:\n  {path}\n")
        print("Otworz go, wpisz swoj adres e-mail w polu 'mailto' i uruchom komende ponownie.")
        print("Klucz Zotero uzupelnij tylko, jesli bedziesz uzywac komendy 'upload'.")
        sys.exit(0)
    with open(path, encoding="utf-8") as f:
        try:
            CONFIG = json.load(f)
        except ValueError as e:
            sys.exit(f"Blad skladni w {CONFIG_NAME}: {e}\n"
                     f"Sprawdz przecinki i cudzyslowy albo skasuj plik — utworze go od nowa.")
    MAILTO = os.environ.get("OPENALEX_MAILTO") or CONFIG.get("mailto", "")
    if require_mail and (not MAILTO or "TWOJ.EMAIL" in MAILTO or "@" not in MAILTO):
        sys.exit(f"Uzupelnij pole 'mailto' w pliku {CONFIG_NAME} swoim adresem e-mail.\n"
                 f"  {path}")
    return CONFIG


def show_config() -> None:
    cfg = load_config(require_mail=False)
    print(f"Plik: {_config_path()}\n")
    for k, v in cfg.items():
        if k.startswith("_"):
            continue
        if "key" in k and v:
            v = v[:4] + "…" + v[-3:]  # klucza nie wypisujemy w calosci
        if isinstance(v, list):
            v = f"{len(v)} pozycji" if v else "(pusto)"
        print(f"  {k:22}: {v or '(pusto)'}")


# Zrodla.
# JLA ma stabilny ISSN, wiec filtrujemy po nim.
# LAK nie ma ISSN i kazdy rocznik bywa osobnym "source" w OpenAlex — najpierw
# trzeba znalezc identyfikatory poleceniem 'findsource', potem podac je przez --source-id.
SOURCES = {
    "jla": {
        "label": "Journal of Learning Analytics",
        "filter": "primary_location.source.issn:1929-7750",
    },
    "lak": {
        "label": "LAK conference proceedings (ACM)",
        "filter": None,  # wymaga --source-id, patrz: python korpus.py findsource
    },
}

REQUIRED_FIELDS = ["doi", "title", "authors", "year", "venue", "abstract"]


# ----------------------------------------------------------------- narzedzia

def _cache_path(key: str) -> str:
    os.makedirs(CACHE_DIR, exist_ok=True)
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", key)[:180]
    return os.path.join(CACHE_DIR, safe + ".json")


def _get(url: str, params: Dict, cache_key: Optional[str] = None) -> Optional[Dict]:
    """GET z prostym cache na dysku i ponowieniami."""
    if cache_key:
        p = _cache_path(cache_key)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                return json.load(f)
    for attempt in range(4):
        try:
            r = requests.get(url, params=params, timeout=45,
                             headers={"User-Agent": f"korpus.py (mailto:{MAILTO})"})
            if r.status_code == 200:
                data = r.json()
                if cache_key:
                    with open(_cache_path(cache_key), "w", encoding="utf-8") as f:
                        json.dump(data, f)
                return data
            if r.status_code in (429, 500, 502, 503):
                time.sleep(2 ** attempt)
                continue
            print(f"  ! HTTP {r.status_code} dla {url}", file=sys.stderr)
            try:
                msg = r.json().get("message") or r.text[:300]
            except ValueError:
                msg = r.text[:300]
            print(f"    OpenAlex mowi: {msg}", file=sys.stderr)
            return None
        except requests.RequestException as e:
            print(f"  ! blad sieci ({e}), proba {attempt + 1}/4", file=sys.stderr)
            time.sleep(3 * (attempt + 1))
    return None


def reconstruct_abstract(inverted: Optional[Dict]) -> str:
    """OpenAlex trzyma abstrakty jako indeks odwrocony. Odtwarzamy kolejnosc slow."""
    if not inverted:
        return ""
    positions = []
    for word, idxs in inverted.items():
        for i in idxs:
            positions.append((i, word))
    positions.sort()
    return " ".join(w for _, w in positions)


def norm_doi(doi: Optional[str]) -> str:
    if not doi:
        return ""
    d = doi.strip().lower()
    d = re.sub(r"^https?://(dx\.)?doi\.org/", "", d)
    return d


def openalex_to_record(w: Dict) -> Dict:
    loc = w.get("primary_location") or {}
    src = loc.get("source") or {}
    biblio = w.get("biblio") or {}
    authors = [
        (a.get("author") or {}).get("display_name", "")
        for a in (w.get("authorships") or [])
    ]
    return {
        "doi": norm_doi(w.get("doi")),
        "title": w.get("title") or "",
        "authors": [a for a in authors if a],
        "year": w.get("publication_year"),
        "venue": src.get("display_name") or "",
        "abstract": reconstruct_abstract(w.get("abstract_inverted_index")),
        "type": w.get("type") or "",
        "first_page": biblio.get("first_page") or "",
        "last_page": biblio.get("last_page") or "",
        "url": (loc.get("landing_page_url") or w.get("id") or ""),
        "openalex_id": w.get("id") or "",
        "cited_by": w.get("cited_by_count"),
        "source": "openalex",
    }


# ----------------------------------------------------------------- harvest

def findsource(name: str) -> None:
    """Znajduje identyfikatory zrodel w OpenAlex. Krok konieczny dla LAK."""
    data = _get(OPENALEX_SOURCES, {"search": name, "per-page": 25, "mailto": MAILTO},
                cache_key=f"src_{name}")
    if not data:
        sys.exit("Nie udalo sie pobrac listy zrodel.")
    results = data.get("results", [])
    if not results:
        print("Brak trafien. Sprobuj innej frazy.")
        return
    print(f"{'ID':<14} {'prac':>7}  nazwa")
    print("-" * 80)
    ids = []
    for s in results:
        sid = (s.get("id") or "").rsplit("/", 1)[-1]
        ids.append(sid)
        print(f"{sid:<14} {s.get('works_count', 0):>7}  {s.get('display_name', '')[:58]}")
    print("\nSkopiuj identyfikatory rocznikow LAK (te z nazwa zawierajaca "
          "'Learning Analytics and Knowledge') i podaj je razem, rozdzielone znakiem |, np.:")
    print(f"  python korpus.py harvest --source lak --source-id {ids[0]}|{ids[1] if len(ids) > 1 else 'S...'} "
          f"--from 2019 --to 2026 --out lak.json")


def whichsource(doi: str) -> None:
    """Sprawdza, do jakiego zrodla OpenAlex przypisany jest artykul o danym DOI.
    Najpewniejszy sposob ustalenia identyfikatorow rocznikow LAK."""
    d = norm_doi(doi)
    data = _get(f"{OPENALEX}/https://doi.org/{d}", {"mailto": MAILTO},
                cache_key=f"which_{d}")
    if not data:
        sys.exit("Nie znaleziono tego DOI w OpenAlex.")
    loc = data.get("primary_location") or {}
    src = loc.get("source") or {}
    sid = (src.get("id") or "").rsplit("/", 1)[-1]
    print(f"Tytul   : {data.get('title', '')[:70]}")
    print(f"Rok     : {data.get('publication_year')}")
    print(f"Typ     : {data.get('type')}")
    print(f"Zrodlo  : {src.get('display_name') or '(brak)'}")
    print(f"ID      : {sid or '(brak)'}")
    print(f"Abstrakt: {'jest' if data.get('abstract_inverted_index') else 'BRAK'}")
    if sid:
        print(f"\nSprawdz, ile prac ma to zrodlo:")
        print(f"  python korpus.py harvest --source lak --source-id {sid} "
              f"--from 2019 --to 2026 --out probny.json")
    else:
        print("\nTen rekord nie ma przypisanego zrodla — OpenAlex nie nadaje sie "
              "do zebrania LAK. Uzyj eksportu RIS z ACM DL i polecenia 'enrich'.")


def harvest(source_key: str, year_from: int, year_to: int, out_path: str,
            extra_query: Optional[str] = None, source_id: Optional[str] = None) -> None:
    if source_key not in SOURCES:
        sys.exit(f"Nieznane zrodlo: {source_key}. Dostepne: {', '.join(SOURCES)}")
    cfg = SOURCES[source_key]

    if source_id:
        base_filter = f"primary_location.source.id:{source_id}"
    elif cfg["filter"]:
        base_filter = cfg["filter"]
    else:
        sys.exit(
            f"Zrodlo '{source_key}' wymaga podania --source-id.\n"
            f"Najpierw uruchom:\n"
            f"  python korpus.py findsource --name \"learning analytics and knowledge\""
        )

    # OpenAlex nie przyjmuje zakresu 'publication_year:2019-2026'.
    # Poprawne sa filtry from_publication_date / to_publication_date.
    filters = [
        base_filter,
        f"from_publication_date:{year_from}-01-01",
        f"to_publication_date:{year_to}-12-31",
    ]
    if extra_query:
        filters.append(f"title_and_abstract.search:{extra_query}")

    records, cursor, page = [], "*", 0
    print(f"Pobieram: {cfg['label']} ({year_from}-{year_to})")
    print(f"Filtr: {','.join(filters)}")
    while cursor:
        page += 1
        data = _get(OPENALEX, {
            "filter": ",".join(filters),
            "per-page": 200,
            "cursor": cursor,
            "mailto": MAILTO,
        }, cache_key=f"harvest_{source_key}_{source_id or 'def'}_{year_from}_{year_to}_{page}")
        if not data:
            break
        for w in data.get("results", []):
            records.append(openalex_to_record(w))
        cursor = (data.get("meta") or {}).get("next_cursor")
        print(f"  strona {page}: razem {len(records)}")
        time.sleep(SLEEP)

    _write_json(records, out_path)
    print(f"\nZAPISZ W LOGU WYSZUKIWANIA:")
    print(f"  baza: OpenAlex | zrodlo: {cfg['label']}")
    print(f"  filtr: {','.join(filters)}")
    print(f"  liczba trafien: {len(records)}")
    print(f"\nSprawdz te liczbe recznie wobec spisu tresci rocznikow. "
          f"OpenAlex bywa niekompletny dla materialow konferencyjnych.")


# ----------------------------------------------------------------- RIS

def ris_parse(path: str) -> List[Dict]:
    """Minimalny parser RIS — wystarczajacy dla eksportu z ACM DL i OJS."""
    recs, cur = [], {}
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        for line in f:
            line = line.rstrip("\n\r")
            m = re.match(r"^([A-Z][A-Z0-9])  - ?(.*)$", line)
            if not m:
                if cur and line.strip() and "_last" in cur:
                    cur[cur["_last"]] = (cur.get(cur["_last"], "") + " " + line.strip()).strip()
                continue
            tag, val = m.group(1), m.group(2).strip()
            if tag == "TY":
                cur = {"_type": val}
            elif tag == "ER":
                if cur:
                    recs.append(cur)
                cur = {}
            else:
                if tag in ("AU", "A1", "A2", "KW"):
                    cur.setdefault(tag, []).append(val)
                else:
                    cur[tag] = val
                cur["_last"] = tag
    return recs


def ris_to_record(r: Dict) -> Dict:
    year = r.get("PY") or r.get("Y1") or ""
    ym = re.search(r"(19|20)\d{2}", str(year))
    return {
        "doi": norm_doi(r.get("DO") or r.get("DI")),
        "title": r.get("TI") or r.get("T1") or "",
        "authors": r.get("AU") or r.get("A1") or [],
        "year": int(ym.group(0)) if ym else None,
        "venue": r.get("JO") or r.get("T2") or r.get("JF") or "",
        "abstract": r.get("AB") or r.get("N2") or "",
        "type": r.get("_type", ""),
        "first_page": r.get("SP", ""),
        "last_page": r.get("EP", ""),
        "url": r.get("UR", ""),
        "openalex_id": "",
        "cited_by": None,
        "source": "ris",
    }


def enw_parse(path: str) -> List[Dict]:
    """Parser formatu EndNote tagged (%0, %T, %A...) — tak eksportuje ACM DL."""
    recs, cur = [], {}
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        for line in f:
            line = line.rstrip("\n\r")
            m = re.match(r"^%(.) ?(.*)$", line)
            if m:
                tag, val = m.group(1), m.group(2).strip()
                if tag == "0":
                    if cur:
                        recs.append(cur)
                    cur = {"_type": val}
                elif tag in ("A", "E", "K"):
                    cur.setdefault(tag, []).append(val)
                else:
                    cur[tag] = (cur.get(tag, "") + " " + val).strip() if tag in cur else val
                cur["_last"] = tag
            elif line.strip() and cur and "_last" in cur:
                last = cur["_last"]
                if isinstance(cur.get(last), list):
                    cur[last][-1] = (cur[last][-1] + " " + line.strip()).strip()
                else:
                    cur[last] = (cur.get(last, "") + " " + line.strip()).strip()
    if cur:
        recs.append(cur)
    return recs


def enw_to_record(r: Dict) -> Dict:
    pages = r.get("P", "")
    # ACM uzywa myslnika typograficznego (–), nie zwyklego (-)
    parts = re.split(r"[-–—]", pages) if pages else []
    sp = parts[0].strip() if parts else ""
    ep = parts[1].strip() if len(parts) > 1 else ""
    ym = re.search(r"(19|20)\d{2}", str(r.get("D", "")))
    return {
        "doi": norm_doi(r.get("R") or r.get("U")),
        "title": r.get("T", ""),
        "authors": r.get("A", []),
        "year": int(ym.group(0)) if ym else None,
        "venue": r.get("B") or r.get("J") or "",
        "abstract": r.get("X", ""),
        "type": r.get("_type", ""),
        "first_page": sp,
        "last_page": ep,
        "url": r.get("U", ""),
        "openalex_id": "",
        "cited_by": None,
        "source": "endnote",
    }


def detect_and_parse(path: str) -> List[Dict]:
    """Rozpoznaje format pliku i zwraca rekordy w jednolitej postaci."""
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        head = f.read(4000)
    if re.search(r"^%0", head, re.M):
        print(f"  format: EndNote tagged (ACM DL)")
        return [enw_to_record(r) for r in enw_parse(path)]
    if re.search(r"^TY {2}-", head, re.M):
        print(f"  format: RIS")
        return [ris_to_record(r) for r in ris_parse(path)]
    sys.exit(f"Nie rozpoznaje formatu pliku {path}. "
             f"Obslugiwane: RIS (TY  - ) i EndNote tagged (%0). BibTeX nie jest obslugiwany.")


def _fill_abstracts(records: List[Dict], tag: str = "") -> None:
    """Uzupelnia brakujace abstrakty: najpierw OpenAlex (partiami po DOI), potem Crossref."""
    missing = [r for r in records if not (r.get("abstract") or "").strip() and r.get("doi")]
    print(f"Bez abstraktu, z DOI: {len(missing)} — probuje OpenAlex")

    by_doi = {r["doi"]: r for r in missing}
    dois = list(by_doi)
    for i in range(0, len(dois), 50):
        chunk = dois[i:i + 50]
        data = _get(OPENALEX, {
            "filter": "doi:" + "|".join(chunk),
            "per-page": 50,
            "mailto": MAILTO,
        }, cache_key=f"enrich_{tag}_{i}_{hash(tuple(chunk)) & 0xffffffff}")
        if not data:
            continue
        for w in data.get("results", []):
            rec = openalex_to_record(w)
            target = by_doi.get(rec["doi"])
            if target:
                for field in ("abstract", "venue", "year", "type", "cited_by", "openalex_id"):
                    if not target.get(field) and rec.get(field):
                        target[field] = rec[field]
                target["source"] = target.get("source", "") + "+openalex"
        print(f"  partia {i // 50 + 1}/{(len(dois) - 1) // 50 + 1}")
        time.sleep(SLEEP)

    still = [r for r in records if not (r.get("abstract") or "").strip() and r.get("doi")]
    print(f"Nadal bez abstraktu: {len(still)} — probuje Crossref")
    for r in still:
        data = _get(f"{CROSSREF}/{r['doi']}", {"mailto": MAILTO}, cache_key=f"cr_{r['doi']}")
        ab = ((data or {}).get("message") or {}).get("abstract")
        if ab:
            r["abstract"] = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", ab)).strip()
            r["source"] = r.get("source", "") + "+crossref"
        time.sleep(SLEEP)


def _norm_venue(s: str) -> str:
    """Normalizuje nazwe tomu: '&' -> 'and', usuwa interpunkcje i nadmiar spacji.
    LAK19 ma w tytule '&', pozniejsze roczniki 'and' — bez tego rocznik wypada."""
    s = (s or "").lower().replace("&", " and ")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", s)).strip()


def findisbn(name: str = "learning analytics and knowledge") -> None:
    """Znajduje ISBN-y tomow konferencyjnych w Crossref.
    ISBN to jedyny pewny filtr — 'query.container-title' jest tylko rankingiem trafnosci."""
    data = _get(CROSSREF, {
        "filter": "type:proceedings",
        "query.bibliographic": name,
        "rows": 60,
        "mailto": MAILTO,
    }, cache_key=f"findisbn_{name}")
    items = ((data or {}).get("message") or {}).get("items") or []
    hits = []
    for it in items:
        title = (it.get("title") or [""])[0]
        if "learning analytics" not in _norm_venue(title):
            continue
        year = None
        for key in ("published", "published-print", "issued"):
            parts = (it.get(key) or {}).get("date-parts") or []
            if parts and parts[0] and parts[0][0]:
                year = parts[0][0]
                break
        for isbn in (it.get("ISBN") or [None]):
            hits.append((year, (isbn or "").replace("-", ""), title))
    hits.sort(key=lambda x: (x[0] or 0))
    if not hits:
        print("Brak trafien. Sprobuj innej frazy, np. 'learning analytics knowledge conference'.")
        return
    print(f"{'rok':<6} {'ISBN':<16} tom")
    print("-" * 88)
    for year, isbn, title in hits:
        print(f"{year or '?':<6} {isbn or '(brak)':<16} {title[:64]}")
    isbns = ",".join(i for _, i, _ in hits if i)
    print("\nPobierz wszystkie tomy naraz:")
    print(f'  python korpus.py crossref --isbn "{isbns}" --from 2019 --to 2026 --out lak.json')


def crossref_to_record(it: Dict) -> Dict:
    authors = []
    for a in it.get("author") or []:
        nm = " ".join(x for x in [a.get("given"), a.get("family")] if x) or a.get("name", "")
        if nm:
            authors.append(nm)
    year = None
    for key in ("published", "published-print", "published-online", "issued"):
        parts = (it.get(key) or {}).get("date-parts") or []
        if parts and parts[0] and parts[0][0]:
            year = parts[0][0]
            break
    pages = it.get("page", "")
    seg = re.split(r"[-–—]", pages) if pages else []
    ab = it.get("abstract") or ""
    if ab:
        ab = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", ab)).strip()
    ct = it.get("container-title") or []
    return {
        "doi": norm_doi(it.get("DOI")),
        "title": (it.get("title") or [""])[0],
        "authors": authors,
        "year": year,
        "venue": ct[0] if ct else "",
        "abstract": ab,
        "type": it.get("type", ""),
        "first_page": seg[0].strip() if seg else "",
        "last_page": seg[1].strip() if len(seg) > 1 else "",
        "url": it.get("URL", ""),
        "openalex_id": "",
        "cited_by": it.get("is-referenced-by-count"),
        "source": "crossref",
    }


DBLP = "https://dblp.org/search/publ/api"
DBLP_SLEEP = 3.0  # DBLP zrywa polaczenie przy szybkich zapytaniach — nie zmniejszaj


def _dblp_query(q: str, label: str) -> List[Dict]:
    data = _get(DBLP, {"q": q, "h": 1000, "format": "json"}, cache_key=f"dblp_{label}")
    hits = (((data or {}).get("result") or {}).get("hits") or {}).get("hit") or []
    time.sleep(DBLP_SLEEP)
    return hits


def _dblp_authors(info: Dict) -> List[str]:
    a = (info.get("authors") or {}).get("author")
    if not a:
        return []
    if isinstance(a, dict):
        a = [a]
    out = []
    for x in a:
        nm = x.get("text") if isinstance(x, dict) else str(x)
        if nm:
            out.append(re.sub(r"\s+\d{4}$", "", nm).strip())  # DBLP dokleja numer ujednoznaczniajacy
    return out


def dblp_to_record(info: Dict) -> Dict:
    doi = info.get("doi") or ""
    if not doi:
        ee = info.get("ee") or ""
        if "doi.org/" in ee:
            doi = ee
    pages = info.get("pages", "")
    seg = re.split(r"[-–—]", pages) if pages else []
    try:
        year = int(info.get("year"))
    except (TypeError, ValueError):
        year = None
    return {
        "doi": norm_doi(doi),
        "title": html.unescape(info.get("title") or "").rstrip("."),
        "authors": [html.unescape(a) for a in _dblp_authors(info)],
        "year": year,
        "venue": info.get("venue") or "LAK",
        "abstract": "",
        "type": info.get("type", ""),
        "first_page": seg[0].strip() if seg else "",
        "last_page": seg[1].strip() if len(seg) > 1 else "",
        "url": info.get("ee", ""),
        "openalex_id": "",
        "cited_by": None,
        "source": "dblp",
    }


def dblp_harvest(out_path: str, year_from: int = 2019, year_to: int = 2026,
                 stream: str = "conf/lak", no_abstracts: bool = False) -> None:
    """Pobiera pelne spisy tresci rocznikow z DBLP.
    DBLP indeksuje kazdy artykul konferencyjny osobno — inaczej niz filtr ISBN w Crossref,
    ktory zwraca tylko rekord calego tomu."""
    records: List[Dict] = []
    krotka = stream.rsplit("/", 1)[-1]  # 'lak'
    print(f"Pobieram spisy tresci z DBLP: {stream} ({year_from}-{year_to})")
    print(f"Odstep miedzy zapytaniami: {DBLP_SLEEP}s — DBLP inaczej zrywa polaczenie.\n")

    for year in range(year_from, year_to + 1):
        got: List[Dict] = []
        # DBLP wymaga rozszerzenia .bht w adresie tomu; czesc konferencji dzieli
        # rocznik na kilka tomow (-1, -2)
        warianty = [f"toc:db/{stream}/{krotka}{year}.bht:",
                    f"toc:db/{stream}/{krotka}{year}-1.bht:",
                    f"toc:db/{stream}/{krotka}{year}-2.bht:"]
        for i, q in enumerate(warianty):
            hits = _dblp_query(q, f"{krotka}{year}_{i}")
            for h in hits:
                info = h.get("info") or {}
                if (info.get("type") or "").lower().startswith("editor"):
                    continue
                got.append(dblp_to_record(info))
            if i == 0 and not hits:
                break  # glowny tom nie istnieje — nie ma sensu probowac -1 i -2

        if not got:
            # awaryjnie: wyszukiwanie po nazwie konferencji i roku
            hits = _dblp_query(f"venue:{krotka.upper()}: year:{year}:", f"v_{krotka}{year}")
            for h in hits:
                info = h.get("info") or {}
                if str(info.get("year")) != str(year):
                    continue
                if (info.get("type") or "").lower().startswith("editor"):
                    continue
                got.append(dblp_to_record(info))
            if got:
                print(f"  {year}: {len(got)}  (przez wyszukiwanie po nazwie konferencji)")
            else:
                print(f"  {year}: 0  <-- sprawdz nazwe tomu na https://dblp.org/db/{stream}/")
        else:
            print(f"  {year}: {len(got)}")

        records.extend(got)

    records = dedupe(records)
    bez_doi = [r for r in records if not r["doi"]]
    if bez_doi:
        print(f"\nUWAGA: {len(bez_doi)} rekordow bez DOI — dla nich abstraktu nie dociagne.")

    if not no_abstracts:
        _fill_abstracts(records, tag="dblp")

    _write_json(records, out_path)
    print(f"\nZAPISZ W LOGU WYSZUKIWANIA:")
    print(f"  baza: DBLP | strumien: {stream}")
    print(f"  zakres: {year_from}-{year_to}")
    print(f"  liczba trafien po deduplikacji: {len(records)}")
    lata: Dict = {}
    for r in records:
        lata[r.get("year")] = lata.get(r.get("year"), 0) + 1
    print("\nRozklad na roczniki:")
    for y in sorted(lata, key=lambda x: (x is None, x)):
        print(f"  {y}: {lata[y]}")
    z_abs = sum(1 for r in records if (r.get("abstract") or "").strip())
    print(f"\nZ abstraktem: {z_abs}/{len(records)}")


def _cr_fetch(base_filters: List[str], extra_params: Dict, label: str) -> List[Dict]:
    """Jedno zapytanie do Crossref z paginacja kursorowa."""
    out, page = [], 0
    params = {"rows": 200, "mailto": MAILTO, "cursor": "*",
              "filter": ",".join(base_filters)}
    params.update(extra_params)
    while True:
        page += 1
        data = _get(CROSSREF, params, cache_key=f"crh_{label}_{page}")
        msg = (data or {}).get("message") or {}
        items = msg.get("items") or []
        if not items:
            break
        out.extend(crossref_to_record(it) for it in items)
        nxt = msg.get("next-cursor")
        if not nxt or len(items) < 200:
            break
        params["cursor"] = nxt
        time.sleep(SLEEP)
    return out


def crossref_harvest(out_path: str, container: Optional[str] = None,
                     isbn: Optional[str] = None, year_from: int = 2019,
                     year_to: int = 2026, no_abstracts: bool = False) -> None:
    """Pobiera artykuly z Crossref. Droga awaryjna, gdy ACM DL blokuje eksport.

    UWAGA: Crossref laczy powtorzone filtry o tej samej nazwie przez AND, nie OR.
    Dlatego przy wielu ISBN-ach odpytujemy tom po tomie i sumujemy wyniki."""
    date_filters = [f"from-pub-date:{year_from}-01-01",
                    f"until-pub-date:{year_to}-12-31"]
    records: List[Dict] = []

    if isbn:
        isbns = [x.strip().replace("-", "") for x in isbn.split(",") if x.strip()]
        print(f"Pobieram z Crossref: {len(isbns)} tomow, po jednym zapytaniu na tom "
              f"({year_from}-{year_to})")
        puste = []
        for i, one in enumerate(isbns, start=1):
            got = _cr_fetch(["type:proceedings-article", f"isbn:{one}"] + date_filters,
                            {}, f"isbn_{one}_{year_from}_{year_to}")
            if not got:
                # niektore tomy maja artykuly opisane bez typu proceedings-article
                got = _cr_fetch([f"isbn:{one}"] + date_filters, {},
                                f"isbn_any_{one}_{year_from}_{year_to}")
            if got:
                print(f"  [{i}/{len(isbns)}] {one}: {len(got)}")
            else:
                puste.append(one)
                print(f"  [{i}/{len(isbns)}] {one}: 0")
            records.extend(got)
            time.sleep(SLEEP)
        opis = f"{len(isbns)} ISBN-ow, zapytania osobne"
        if puste:
            print(f"\nBez trafien ({len(puste)}): {', '.join(puste)}")
            print("Czesc z nich to zapewne tomy sprzed {}, odfiltrowane przez zakres dat "
                  "— to normalne.".format(year_from))
    elif container:
        print(f"Pobieram z Crossref: seria \"{container}\" ({year_from}-{year_to})")
        print("UWAGA: to ranking trafnosci, nie filtr — moze gubic roczniki. "
              "Pewniejsze jest --isbn.")
        got = _cr_fetch(["type:proceedings-article"] + date_filters,
                        {"query.container-title": container}, f"ct_{container[:20]}")
        records = [r for r in got if "learning analytics" in _norm_venue(r["venue"])]
        opis = f'seria "{container}"'
    else:
        sys.exit("Podaj --isbn albo --container. Najpierw: python korpus.py findisbn")

    records = dedupe(records)

    if not no_abstracts:
        _fill_abstracts(records, tag="cr")

    _write_json(records, out_path)
    print(f"\nZAPISZ W LOGU WYSZUKIWANIA:")
    print(f"  baza: Crossref | zapytanie: {opis}")
    print(f"  zakres: {year_from}-{year_to}")
    print(f"  liczba trafien po deduplikacji: {len(records)}")
    lata: Dict = {}
    for r in records:
        lata[r.get("year")] = lata.get(r.get("year"), 0) + 1
    print("\nRozklad na roczniki (sprawdz, czy zaden nie jest pusty):")
    for y in sorted(lata, key=lambda x: (x is None, x)):
        print(f"  {y}: {lata[y]}")


# ----------------------------------------------------------------- enrich

def enrich(ris_path: str, out_path: str) -> None:
    print(f"Wczytuje {ris_path}")
    records = detect_and_parse(ris_path)
    print(f"Wczytano {len(records)} rekordow")
    bez_doi = [r for r in records if not r["doi"]]
    if bez_doi:
        print(f"UWAGA: {len(bez_doi)} rekordow bez DOI — dla nich abstraktu nie dociagne.")

    _fill_abstracts(records, tag="enr")

    _write_json(records, out_path)


# ----------------------------------------------------------------- report

def completeness(r: Dict) -> List[str]:
    problems = []
    if not r.get("doi"):
        problems.append("brak DOI")
    if not r.get("title"):
        problems.append("brak tytulu")
    if not r.get("authors"):
        problems.append("brak autorow")
    if not r.get("year"):
        problems.append("brak roku")
    if not r.get("venue"):
        problems.append("brak zrodla")
    ab = (r.get("abstract") or "").strip()
    if not ab:
        problems.append("BRAK ABSTRAKTU")
    elif len(ab.split()) < 40:
        problems.append(f"abstrakt podejrzanie krotki ({len(ab.split())} slow)")
    try:
        sp, ep = int(r.get("first_page") or 0), int(r.get("last_page") or 0)
        if sp and ep and (ep - sp + 1) < 4:
            problems.append(f"krotki tekst ({ep - sp + 1} s.) — sprawdz kryterium E1")
    except (ValueError, TypeError):
        pass
    return problems


def report(in_paths: List[str], out_path: str) -> None:
    records = _load_many(in_paths)
    records = dedupe(records)
    rows, n_ok = [], 0
    for r in records:
        probs = completeness(r)
        if not probs:
            n_ok += 1
        rows.append({
            "doi": r.get("doi", ""),
            "rok": r.get("year") or "",
            "zrodlo": r.get("venue", ""),
            "tytul": r.get("title", ""),
            "autorzy": "; ".join(r.get("authors") or []),
            "slow_w_abstrakcie": len((r.get("abstract") or "").split()),
            "pochodzenie": r.get("source", ""),
            "problemy": "; ".join(probs),
        })
    with open(out_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["doi"])
        w.writeheader()
        w.writerows(rows)

    print(f"\n=== KOMPLETNOSC ===")
    print(f"Rekordow po deduplikacji : {len(records)}")
    print(f"Kompletnych              : {n_ok}")
    print(f"Z problemami             : {len(records) - n_ok}")
    counts = {}
    for row in rows:
        for p in row["problemy"].split("; "):
            if p:
                key = p.split(" (")[0]
                counts[key] = counts.get(key, 0) + 1
    for k, v in sorted(counts.items(), key=lambda x: -x[1]):
        print(f"  {v:4d}  {k}")
    print(f"\nSzczegoly: {out_path}")
    print("Rekordy bez abstraktu uzupelnij recznie ze strony wydawcy — "
          "screening bez abstraktu jest nierzetelny.")


# ----------------------------------------------------------------- screening csv

CLAIM_TERMS = [
    r"human[- ]cent(?:red|ered)",
    r"participatory design", r"participatory",
    r"co[- ]?design", r"co[- ]?creat",
    r"value[- ]sensitive",
    r"learner[- ]cent(?:red|ered)",
    r"student[- ]cent(?:red|ered)",
    r"user[- ]cent(?:red|ered)",
    r"stakeholder (?:involve|engage|participat)",
]


S2_BATCH = "https://api.semanticscholar.org/graph/v1/paper/batch"


def _s2_abstracts(records: List[Dict]) -> int:
    """Semantic Scholar czesto ma abstrakty tam, gdzie OpenAlex jeszcze nie zaindeksowal.
    Endpoint batch przyjmuje do 500 identyfikatorow naraz, bez klucza."""
    brak = [r for r in records if not (r.get("abstract") or "").strip() and r.get("doi")]
    if not brak:
        return 0
    by_doi = {r["doi"]: r for r in brak}
    dois = list(by_doi)
    uzupelnione = 0
    for i in range(0, len(dois), 100):
        chunk = dois[i:i + 100]
        payload = {"ids": [f"DOI:{d}" for d in chunk]}
        for attempt in range(4):
            try:
                resp = requests.post(
                    S2_BATCH, params={"fields": "abstract,title,year"},
                    json=payload, timeout=60,
                    headers={"User-Agent": f"korpus.py (mailto:{MAILTO})"})
            except requests.RequestException as e:
                print(f"  ! blad sieci S2 ({e}), proba {attempt + 1}/4", file=sys.stderr)
                time.sleep(5 * (attempt + 1))
                continue
            if resp.status_code == 200:
                for d, item in zip(chunk, resp.json() or []):
                    if item and item.get("abstract"):
                        t = by_doi.get(d)
                        if t and not (t.get("abstract") or "").strip():
                            t["abstract"] = item["abstract"].strip()
                            t["source"] = t.get("source", "") + "+s2"
                            uzupelnione += 1
                break
            if resp.status_code in (429, 500, 502, 503):
                czekaj = 10 * (attempt + 1)
                print(f"  ! S2 ogranicza tempo, czekam {czekaj}s", file=sys.stderr)
                time.sleep(czekaj)
                continue
            print(f"  ! S2 HTTP {resp.status_code}", file=sys.stderr)
            break
        print(f"  partia {i // 100 + 1}/{(len(dois) - 1) // 100 + 1}: uzupelniono lacznie {uzupelnione}")
        time.sleep(3)
    return uzupelnione


def abstracts(in_paths: List[str], braki_csv: str, import_csv: Optional[str] = None) -> None:
    """Uzupelnia brakujace abstrakty i eksportuje reszte do recznego wypelnienia."""
    per_file = {}
    for p in in_paths:
        with open(p, encoding="utf-8") as f:
            per_file[p] = json.load(f)
    wszystkie = [r for recs in per_file.values() for r in recs]
    print(f"Wczytano {len(wszystkie)} rekordow z {len(per_file)} plikow")

    if import_csv:
        with open(import_csv, encoding="utf-8-sig") as f:
            wpisane = {norm_doi(row["doi"]): (row.get("abstrakt") or "").strip()
                       for row in csv.DictReader(f)}
        n = 0
        for r in wszystkie:
            ab = wpisane.get(r.get("doi", ""))
            if ab and not (r.get("abstract") or "").strip():
                r["abstract"] = ab
                r["source"] = r.get("source", "") + "+recznie"
                n += 1
        print(f"Wczytano recznie uzupelnionych abstraktow: {n}")
    else:
        brak0 = sum(1 for r in wszystkie if not (r.get("abstract") or "").strip())
        print(f"Bez abstraktu: {brak0}\n")
        print("Probuje Semantic Scholar…")
        n1 = _s2_abstracts(wszystkie)
        print(f"  uzupelniono: {n1}\n")
        print("Probuje ponownie OpenAlex i Crossref…")
        _fill_abstracts(wszystkie, tag="retry")

    for p, recs in per_file.items():
        with open(p, "w", encoding="utf-8") as f:
            json.dump(recs, f, ensure_ascii=False, indent=1)
        print(f"Zaktualizowano {p}")

    nadal = [r for r in wszystkie if not (r.get("abstract") or "").strip()]
    if nadal:
        with open(braki_csv, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["doi", "rok", "zrodlo", "tytul", "link", "abstrakt"])
            for r in sorted(nadal, key=lambda x: (x.get("year") or 0)):
                d = r.get("doi", "")
                w.writerow([d, r.get("year") or "", _venue_code(r.get("venue", "")),
                            r.get("title", ""),
                            f"https://doi.org/{d}" if d else r.get("url", ""), ""])
        print(f"\nNadal bez abstraktu: {len(nadal)} -> {braki_csv}")
        print("Otworz ten plik, wklej abstrakty w kolumnie 'abstrakt', zapisz jako CSV, potem:")
        print(f"  python korpus.py abstracts --in {' '.join(in_paths)} --import {braki_csv}")
    else:
        print("\nWszystkie rekordy maja abstrakt.")


def prefilter(in_paths: List[str], out_candidates: str, out_control: str,
              control_n: int = 100, seed: int = 20260828,
              out_json: Optional[str] = None) -> None:
    """Stosuje kryterium I3 (jawna deklaracja) jako powtarzalny filtr tekstowy.

    NIE zastepuje screeningu. Dzieli korpus na:
      - kandydatow, ktorych czlowiek przesiewa w calosci,
      - losowa probke odrzuconych, ktora czlowiek przesiewa dla oszacowania czulosci filtra.
    Oba pliki i uzyty wzorzec trzeba opisac w metodzie."""
    import random

    records = dedupe(_load_many(in_paths))
    rx = re.compile("|".join(CLAIM_TERMS), re.I)

    trafione, odrzucone = [], []
    for r in records:
        tekst = f"{r.get('title', '')} {r.get('abstract', '')}"
        hits = sorted({m.group(0).lower() for m in rx.finditer(tekst)})
        if hits:
            r["_dopasowanie"] = "; ".join(hits)
            trafione.append(r)
        else:
            odrzucone.append(r)

    rnd = random.Random(seed)
    probka = rnd.sample(odrzucone, min(control_n, len(odrzucone)))

    _write_screening_csv(trafione, out_candidates, "LAK27")
    _write_screening_csv(probka, out_control, "KTRL")

    if out_json:
        for r in trafione:
            r["_grupa"] = "kandydat"
        _write_json(trafione, out_json)

    bez_abs = sum(1 for r in records if not (r.get("abstract") or "").strip())
    print(f"\n=== FILTR WSTEPNY (kryterium I3) ===")
    print(f"Rekordow ogolem        : {len(records)}")
    print(f"Trafionych (kandydaci) : {len(trafione)}  -> {out_candidates}")
    print(f"Odrzuconych            : {len(odrzucone)}")
    print(f"Probka kontrolna       : {len(probka)}  -> {out_control}")
    print(f"Bez abstraktu          : {bez_abs}  <-- te filtr ocenia tylko po tytule")
    print(f"\nWzorzec (do opisania w metodzie):")
    print(f"  {rx.pattern}")
    print(f"Ziarno losowania probki: {seed}")
    print("\nCO DALEJ:")
    print("  1. Przesiej WSZYSTKICH kandydatow recznie wg I1-I4 i E1-E5.")
    print("  2. Przesiej probke kontrolna tak samo, na slepo.")
    print("  3. Jesli w probce znajdziesz prace spelniajace I3, filtr gubi rekordy —")
    print("     policz odsetek, podaj go w metodzie i rozwaz poszerzenie wzorca.")
    print("  4. Rekordy bez abstraktu przesiej recznie w calosci, niezaleznie od filtra.")


def _write_screening_csv(records: List[Dict], out_path: str, prefix: str) -> None:
    cols = ["Record ID", "Autorzy (rok)", "Tytul", "Venue", "DOI / URL",
            "Etap 1: decyzja", "Etap 1: koder", "Etap 2: decyzja", "Etap 2: koder",
            "Powod wykluczenia", "Project ID (deduplikacja E4)", "Uwagi", "Abstrakt"]
    recs = sorted(records, key=lambda r: (r.get("year") or 0, r.get("title") or ""))
    with open(out_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for i, r in enumerate(recs, start=1):
            auth = r.get("authors") or []
            if len(auth) == 1:
                a = auth[0]
            elif len(auth) == 2:
                a = f"{auth[0]} & {auth[1]}"
            elif auth:
                a = f"{auth[0]} et al."
            else:
                a = ""
            uwagi = []
            ab = (r.get("abstract") or "").strip()
            if not ab:
                uwagi.append("BRAK ABSTRAKTU")
            if r.get("_dopasowanie"):
                uwagi.append("dopasowanie: " + r["_dopasowanie"])
            w.writerow([
                f"{prefix}-{i:03d}", f"{a} ({r.get('year') or 'b.d.'})",
                r.get("title", ""), _venue_code(r.get("venue", "")),
                r.get("doi") or r.get("url", ""),
                "", "", "", "", "", "", "; ".join(uwagi),
                ab[:30000],  # limit komorki Excela
            ])
    print(f"Zapisano {len(recs)} wierszy do {out_path}")


def screening(in_paths: List[str], out_path: str, prefix: str = "LAK27") -> None:
    """Eksportuje caly korpus do arkusza screeningowego (bez filtra wstepnego)."""
    records = dedupe(_load_many(in_paths))
    _write_screening_csv(records, out_path, prefix)
    print("Wklej do zakladki 'Screening' od wiersza 6 (pod wierszem przykladowym).")


def _venue_code(v: str) -> str:
    vl = v.lower()
    if "learning analytics and knowledge" in vl or vl.startswith("lak"):
        return "LAK"
    if "journal of learning analytics" in vl:
        return "JLA"
    if "british journal of educational technology" in vl:
        return "BJET"
    if "computers & education" in vl or "computers and education" in vl:
        return "C&E"
    return "inne"


# ----------------------------------------------------------------- dedupe / io

def dedupe(records: List[Dict]) -> List[Dict]:
    """Deduplikacja po DOI, a przy jego braku po znormalizowanym tytule."""
    seen, out = {}, []
    for r in records:
        key = r.get("doi") or "t:" + re.sub(r"[^a-z0-9]", "", (r.get("title") or "").lower())[:90]
        if not key or key == "t:":
            out.append(r)
            continue
        if key in seen:
            old = seen[key]
            for field, val in r.items():
                if not old.get(field) and val:
                    old[field] = val
            continue
        seen[key] = r
        out.append(r)
    return out


def _load_many(paths: List[str]) -> List[Dict]:
    recs = []
    for p in paths:
        with open(p, encoding="utf-8") as f:
            recs.extend(json.load(f))
    return recs


def _write_json(records: List[Dict], path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=1)
    print(f"Zapisano {len(records)} rekordow do {path}")


# ----------------------------------------------------------------- zotero

def upload(in_paths: List[str], library_id: str, api_key: str,
           library_type: str = "users", collection: Optional[str] = None,
           tag: str = "LAK27-korpus") -> None:
    records = dedupe(_load_many(in_paths))
    base = f"https://api.zotero.org/{library_type}/{library_id}/items"
    headers = {"Zotero-API-Key": api_key, "Content-Type": "application/json",
               "Zotero-API-Version": "3"}
    print(f"Wysylam {len(records)} rekordow, tag: {tag}"
          + (f", kolekcja: {collection}" if collection else ""))
    sent = 0
    for i in range(0, len(records), 50):  # Zotero przyjmuje max 50 na raz
        payload = []
        for r in records[i:i + 50]:
            is_conf = _venue_code(r.get("venue", "")) == "LAK"
            item = {
                "itemType": "conferencePaper" if is_conf else "journalArticle",
                "title": r.get("title", ""),
                "creators": [
                    {"creatorType": "author", "name": a} for a in (r.get("authors") or [])
                ],
                "abstractNote": r.get("abstract", ""),
                "date": str(r.get("year") or ""),
                "DOI": r.get("doi", ""),
                "url": r.get("url", ""),
                "pages": "-".join(x for x in [r.get("first_page"), r.get("last_page")] if x),
                "tags": [{"tag": tag}],
            }
            if is_conf:
                item["proceedingsTitle"] = r.get("venue", "")
            else:
                item["publicationTitle"] = r.get("venue", "")
            if collection:
                item["collections"] = [collection]
            payload.append(item)
        resp = requests.post(base, headers=headers, data=json.dumps(payload), timeout=60)
        if resp.status_code in (200, 201):
            body = resp.json()
            ok = len(body.get("successful", {}))
            failed = body.get("failed", {})
            sent += ok
            print(f"  partia {i // 50 + 1}: wyslano {ok}, bledow {len(failed)}")
            for k, v in list(failed.items())[:3]:
                print(f"    ! {v.get('message')}")
        else:
            print(f"  ! HTTP {resp.status_code}: {resp.text[:300]}", file=sys.stderr)
        time.sleep(1)
    print(f"\nWyslano do Zotero: {sent}/{len(records)}")
    print("Sprawdz w Zotero, czy pole Abstract jest wypelnione w losowych 10 rekordach.")


# ----------------------------------------------------------------- cli

def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    h = sub.add_parser("harvest", help="pobierz rekordy z OpenAlex")
    h.add_argument("--source", required=True, choices=list(SOURCES))
    h.add_argument("--source-id", dest="source_id", default=None,
                   help="identyfikator(y) zrodla OpenAlex, np. S4306419644 lub S1|S2")
    h.add_argument("--from", dest="year_from", type=int, default=2019)
    h.add_argument("--to", dest="year_to", type=int, default=2026)
    h.add_argument("--query", default=None, help="opcjonalny filtr slowny")
    h.add_argument("--out", required=True)

    fs = sub.add_parser("findsource", help="znajdz identyfikatory zrodel w OpenAlex")
    fs.add_argument("--name", required=True, help='np. "learning analytics and knowledge"')

    wsrc = sub.add_parser("whichsource", help="sprawdz zrodlo artykulu po DOI")
    wsrc.add_argument("--doi", required=True, help="np. 10.1145/3576050.3576099")

    e = sub.add_parser("enrich", help="uzupelnij abstrakty w pliku RIS/EndNote")
    e.add_argument("--ris", required=True, help="plik .ris lub .enw z ACM DL")
    e.add_argument("--out", required=True)

    fi = sub.add_parser("findisbn", help="znajdz ISBN-y tomow LAK w Crossref")
    fi.add_argument("--name", default="learning analytics and knowledge")

    cr = sub.add_parser("crossref", help="pobierz tom z Crossref (gdy ACM DL blokuje)")
    cr.add_argument("--isbn", default=None,
                    help="ISBN tomu lub kilka po przecinku, np. 9781450362566,9781450377126")
    cr.add_argument("--container", default=None,
                    help='nazwa serii, np. "Learning Analytics and Knowledge"')
    cr.add_argument("--from", dest="year_from", type=int, default=2019)
    cr.add_argument("--to", dest="year_to", type=int, default=2026)
    cr.add_argument("--no-abstracts", action="store_true",
                    help="pomin dociaganie abstraktow (szybciej)")
    cr.add_argument("--out", required=True)

    db = sub.add_parser("dblp", help="pobierz spisy tresci rocznikow z DBLP (zalecane dla LAK)")
    db.add_argument("--from", dest="year_from", type=int, default=2019)
    db.add_argument("--to", dest="year_to", type=int, default=2026)
    db.add_argument("--stream", default="conf/lak",
                    help="strumien DBLP, domyslnie conf/lak")
    db.add_argument("--no-abstracts", action="store_true")
    db.add_argument("--out", required=True)

    r = sub.add_parser("report", help="kontrola kompletnosci")
    r.add_argument("--in", dest="inputs", nargs="+", required=True)
    r.add_argument("--out", default="raport_kompletnosci.csv")

    s = sub.add_parser("screening", help="CSV do zakladki Screening")
    s.add_argument("--in", dest="inputs", nargs="+", required=True)
    s.add_argument("--out", default="screening.csv")
    s.add_argument("--prefix", default="LAK27")

    ab = sub.add_parser("abstracts", help="dociagnij brakujace abstrakty (S2, OpenAlex, Crossref)")
    ab.add_argument("--in", dest="inputs", nargs="+", required=True,
                    help="pliki json — beda nadpisane uzupelnionymi danymi")
    ab.add_argument("--braki", default="braki_abstraktow.csv",
                    help="plik CSV z rekordami do recznego uzupelnienia")
    ab.add_argument("--import", dest="import_csv", default=None,
                    help="wczytaj recznie uzupelnione abstrakty z tego CSV")

    pf = sub.add_parser("prefilter", help="filtr wstepny wg kryterium I3 + probka kontrolna")
    pf.add_argument("--in", dest="inputs", nargs="+", required=True)
    pf.add_argument("--out", default="kandydaci.csv")
    pf.add_argument("--control-out", dest="control_out", default="kontrola.csv")
    pf.add_argument("--control-n", dest="control_n", type=int, default=100)
    pf.add_argument("--seed", type=int, default=20260828)
    pf.add_argument("--out-json", dest="out_json", default=None,
                    help="zapisz samych kandydatow jako json (np. do wyslania do Zotero)")

    u = sub.add_parser("upload", help="wyslij do Zotero")
    u.add_argument("--in", dest="inputs", nargs="+", required=True)
    u.add_argument("--library-id", default=None, help="domyslnie z korpus_config.json")
    u.add_argument("--api-key", default=None, help="domyslnie z korpus_config.json")
    u.add_argument("--library-type", default=None, choices=["users", "groups"])
    u.add_argument("--collection", default=None)
    u.add_argument("--tag", default="LAK27-korpus",
                   help="etykieta nadawana rekordom w Zotero")

    sub.add_parser("config", help="pokaz aktualna konfiguracje")

    a = ap.parse_args()

    if a.cmd == "config":
        show_config()
        return

    cfg = load_config()

    if a.cmd == "harvest":
        harvest(a.source, a.year_from, a.year_to, a.out, a.query, a.source_id)
    elif a.cmd == "findsource":
        findsource(a.name)
    elif a.cmd == "whichsource":
        whichsource(a.doi)
    elif a.cmd == "enrich":
        enrich(a.ris, a.out)
    elif a.cmd == "findisbn":
        findisbn(a.name)
    elif a.cmd == "crossref":
        isbn = a.isbn
        if not isbn and not a.container:
            lista = cfg.get("lak_isbn") or []
            if lista:
                isbn = ",".join(lista)
                print(f"Uzywam {len(lista)} ISBN-ow z {CONFIG_NAME}")
        crossref_harvest(a.out, a.container, isbn, a.year_from, a.year_to, a.no_abstracts)
    elif a.cmd == "dblp":
        dblp_harvest(a.out, a.year_from, a.year_to, a.stream, a.no_abstracts)
    elif a.cmd == "report":
        report(a.inputs, a.out)
    elif a.cmd == "screening":
        screening(a.inputs, a.out, a.prefix)
    elif a.cmd == "abstracts":
        abstracts(a.inputs, a.braki, a.import_csv)
    elif a.cmd == "prefilter":
        prefilter(a.inputs, a.out, a.control_out, a.control_n, a.seed, a.out_json)
    elif a.cmd == "upload":
        lib = a.library_id or cfg.get("zotero_library_id")
        key = a.api_key or cfg.get("zotero_api_key")
        typ = a.library_type or cfg.get("zotero_library_type") or "users"
        coll = a.collection or cfg.get("zotero_collection") or None
        if not lib or not key:
            sys.exit(f"Brak danych Zotero. Uzupelnij 'zotero_library_id' i "
                     f"'zotero_api_key' w {CONFIG_NAME} albo podaj je w komendzie.")
        upload(a.inputs, lib, key, typ, coll, a.tag)


if __name__ == "__main__":
    main()

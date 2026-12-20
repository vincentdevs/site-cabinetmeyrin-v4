"""Build version 5 of the site from version 4.

Version 5 keeps every page, text, link, photo and colour of version 4 and changes only
the presentation: a new stylesheet (v5/styles.css), a leaner script (v5/script.js) and a
few structural wrappers so the new layout can work:

  * the home and team openings become a split card (text left, photo card right), and
    the home gets a row of three tiles built from content already on the page
    (opening hours, emergency number, online booking);
  * the interior photo headers lose the prolonged-wall technique of version 4 and show
    their photo in a rounded card, beside the text when the people fit in a near-square
    frame, or as a wide banner under the text when they need a wider one.

Text is never rewritten. Run from the repository root:  python3 tools/build_v5.py
"""
import re, shutil, sys
from pathlib import Path
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
SRC, DST = ROOT / "v4", ROOT / "v5"
BASE = "/site-cabinetmeyrin-v4"
VER = "5.0.1"

if DST.exists():
    # keep the hand-written v5 stylesheet and script, rebuild everything else
    keep = {p.name: p.read_bytes() for p in (DST / "styles.css", DST / "script.js") if p.exists()}
    shutil.rmtree(DST)
else:
    keep = {}
shutil.copytree(SRC, DST, ignore=shutil.ignore_patterns("styles.css", "script.js"))
for name, data in keep.items():
    (DST / name).write_bytes(data)


def rewrite_text(s: str) -> str:
    s = s.replace(f"{BASE}/v4/", f"{BASE}/v5/")
    s = s.replace("cabinetdentairemeyrin.com/v4/", "cabinetdentairemeyrin.com/v5/")
    s = re.sub(rf'{BASE}/v5/styles\.css\?v=[0-9A-Za-z.]+', f"{BASE}/v5/styles.css?v={VER}", s)
    s = re.sub(rf'{BASE}/v5/script\.js\?v=[0-9A-Za-z.]+', f"{BASE}/v5/script.js?v={VER}", s)
    s = s.replace("PlusJakartaSans-normal-700.woff2", "Sora-normal-700.woff2")
    s = s.replace("DMSans-normal-400.woff2", "Figtree-normal-400.woff2")
    return s


def ar_side(scene):
    # near-square card beside the text; wide enough that the people stay whole
    return round(min(1.3, max(1.0, scene * 1.2)), 3)


def ar_wide(scene):
    return round(max(2.3, scene * 1.12), 3)


def ar_phone(scene, side):
    return round(max(1.25, scene * 1.15), 3) if side else round(max(1.5, scene * 1.08), 3)


def photo_header(soup, h):
    """ph-wall header -> ph ph-photo (side or wide), picture moved into a card."""
    style = h.get("style", "")
    m = re.search(r"--scene:\s*([0-9.]+);\s*--ratio:\s*([0-9.]+)", style)
    if not m:
        return
    scene, ratio = float(m.group(1)), float(m.group(2))
    pic = h.select_one(".ph-art picture")
    art = h.select_one(".ph-art")
    if pic is None or art is None:
        return
    pic = pic.extract()
    art.decompose()
    side = scene < 1.3
    cls = [c for c in h.get("class", []) if c not in ("ph-wall", "ph-zoom", "ph-dark")]
    cls += ["ph-photo", "ph-side" if side else "ph-wide"]
    h["class"] = cls
    h["style"] = (f"--ar: {ar_side(scene) if side else ar_wide(scene)}; "
                  f"--ar-m: {ar_phone(scene, side)}; --photo-ratio: {ratio}")
    sizes = "(min-width: 1100px) 600px, 100vw" if side else "(min-width: 1280px) 1240px, 100vw"
    for el in pic.find_all(["source", "img"]):
        if el.get("sizes"):
            el["sizes"] = sizes
    card = soup.new_tag("div", attrs={"class": "ph-pic"})
    card.append(pic)
    inner = h.select_one(".ph-in")
    inner.append(card)


def cover_hero(soup, hero, lang):
    """hero-cover -> hero5: text and photo card side by side, tiles on the home."""
    is_team = "team-cover" in hero.get("class", [])
    txt = hero.select_one(".hero-txt").extract()
    pic = hero.select_one(".hero-bg picture").extract()
    for el in pic.find_all(["source", "img"]):
        if el.get("sizes"):
            el["sizes"] = "(min-width: 1100px) 720px, 100vw"
    hero.clear()
    hero["class"] = ["hero", "hero5"] + (["hero5-team"] if is_team else ["hero5-home"])
    wrap = soup.new_tag("div", attrs={"class": "wrap hero5-in"})
    hero.append(wrap)
    main = soup.new_tag("div", attrs={"class": "hero5-main"})
    wrap.append(main)
    txt["class"] = ["hero5-txt"]
    main.append(txt)
    card = soup.new_tag("div", attrs={"class": "hero5-pic"})
    card.append(pic)
    main.append(card)
    if is_team:
        return
    # Tiles, from content already on the page: the hours line of the closing band,
    # the emergency line of the top bar, and the booking link of the opening buttons.
    hours = soup.select_one(".close .acts-note")
    addr = None
    for li in soup.select(".foot-grid li"):
        if "1217 Meyrin" in li.get_text():
            addr = li.get_text(" ", strip=True)
            break
    urg = soup.select_one(".urgbar-in a[href^='tel:']")
    urg_p = soup.select_one(".urgbar-p")
    book = txt.select_one(".acts a.btn")
    t = {"fr": ("Horaires", "Urgence dentaire"), "en": ("Opening hours", "Dental emergency")}[lang]
    tiles = soup.new_tag("div", attrs={"class": "hero5-tiles"})
    if hours:
        a = soup.new_tag("div", attrs={"class": "tile tile-hours"})
        k = soup.new_tag("p", attrs={"class": "tile-k"}); k.string = t[0]; a.append(k)
        v = soup.new_tag("p", attrs={"class": "tile-v"}); v.string = hours.get_text(strip=True); a.append(v)
        if addr:
            s = soup.new_tag("p", attrs={"class": "tile-s"}); s.string = addr; a.append(s)
        tiles.append(a)
    if urg:
        a = soup.new_tag("a", attrs={"class": "tile tile-urg", "href": urg["href"]})
        k = soup.new_tag("span", attrs={"class": "tile-k"}); k.string = t[1]; a.append(k)
        num = re.sub(r"^\D+", "", urg.get_text(" ", strip=True))
        v = soup.new_tag("span", attrs={"class": "tile-v"}); v.string = num; a.append(v)
        if urg_p:
            s = soup.new_tag("span", attrs={"class": "tile-s"}); s.string = urg_p.get_text(strip=True); a.append(s)
        tiles.append(a)
    if book:
        attrs = {"class": "tile tile-book", "href": book["href"]}
        if book.get("target"):
            attrs.update(target=book["target"], rel=book.get("rel", "noopener"))
        a = soup.new_tag("a", attrs=attrs)
        ico = soup.new_tag("span", attrs={"class": "tile-ico", "aria-hidden": "true"})
        ico.append(BeautifulSoup('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
                                 'stroke-linecap="round" stroke-linejoin="round"><path d="M7 17 17 7M8 7h9v9"/></svg>',
                                 "html.parser"))
        a.append(ico)
        v = soup.new_tag("span", attrs={"class": "tile-t"}); v.string = book.get_text(strip=True); a.append(v)
        tiles.append(a)
    wrap.append(tiles)


count = {"pages": 0, "photo": 0, "cover": 0}
for f in sorted(DST.rglob("*")):
    if f.suffix not in (".html", ".json", ".txt", ".xml") or not f.is_file():
        continue
    s = rewrite_text(f.read_text(encoding="utf-8"))
    if f.suffix == ".html":
        doctype = s[: s.find("<html")] if s.lstrip().lower().startswith("<!doctype") else ""
        soup = BeautifulSoup(s, "html.parser")
        lang = (soup.html.get("lang", "fr") if soup.html else "fr")[:2]
        for h in soup.select("header.ph.ph-wall"):
            photo_header(soup, h); count["photo"] += 1
        for hero in soup.select(".hero.hero-cover"):
            cover_hero(soup, hero, "en" if lang == "en" else "fr"); count["cover"] += 1
        out = str(soup)
        if doctype and not out.lstrip().lower().startswith("<!doctype"):
            out = doctype + out
        s = out
        count["pages"] += 1
    f.write_text(s, encoding="utf-8")

print(count)

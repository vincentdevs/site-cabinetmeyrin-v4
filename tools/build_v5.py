"""Build version 5 of the site from version 4.

Version 5 keeps every page, text, link, photo and colour of version 4 and changes only
the presentation: a new stylesheet (v5/styles.css), a leaner script (v5/script.js) and a
few structural wrappers so the new layout can work:

  * every photo header (home, team and interior pages) shows its photo in full across
    the rounded header panel, with the text on the open wall and a per-photo zoom and
    framing; the home gets a row of three tiles built from content already on the page
    (opening hours, emergency number, online booking).

Text is never rewritten. Run from the repository root:  python3 tools/build_v5.py
"""
import re, shutil, sys
from pathlib import Path
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
SRC, DST = ROOT / "v4", ROOT / "v5"
BASE = "/site-cabinetmeyrin-v4"
VER = "5.1.0"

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


# Header framing, per photo (client, 2026-12-20: full photo in the header, well zoomed
# and framed). zoom enlarges the photo from its right edge so small, far people come in
# from the edge; zoom_y is the height that stays put, chosen so heads are never cut.
FRAMING = {
    "hygieniste-large": (1.25, 0.40),
    "attente-dessins-large": (1.25, 0.75),
    "salle-vide-large": (1.15, 0.60),
    "basket-panier-wall": (1.10, 0.30),
}


def fit_class(width):
    # how wide the people are, in header heights: decides from which screen width the
    # text can sit beside them with the people still large (see styles.css, photo headers)
    return "f1" if width <= 1.0 else "f2" if width <= 1.3 else "f3" if width <= 1.6 else "f4"


def ar_tablet(width, ratio):
    # stacked header on a tablet or small laptop: a wide banner, never wider than the photo
    return round(min(ratio, max(2.4, width * 1.05)), 3)


def ar_phone(scene):
    # phone frame: the people stay whole, without a thin strip for the wide scenes
    return round(min(1.9, max(1.3, scene * 1.05)), 3)


def photo_header(soup, h):
    """ph-wall header -> ph ph-full: the photo fills the header, text on the open wall."""
    style = h.get("style", "")
    m = re.search(r"--scene:\s*([0-9.]+);\s*--ratio:\s*([0-9.]+);\s*--edge:\s*url\(([^)]*)\);\s*--top:\s*(#[0-9a-fA-F]{6})", style)
    if not m:
        return
    scene, ratio, edge, top = float(m.group(1)), float(m.group(2)), m.group(3), m.group(4)
    photo = re.search(r"/head/([^/]*)-edge\.png", edge).group(1)
    z, zy = FRAMING.get(photo, (1.0, 0.5))
    cls = [c for c in h.get("class", []) if c not in ("ph-wall", "ph-zoom")]
    h["class"] = cls + ["ph-full", fit_class(scene * z)]
    h["style"] = (f"--scene: {scene}; --ratio: {ratio}; --edge: url({edge}); --top: {top}; "
                  f"--z: {z}; --zy: {zy}; --ar-t: {ar_tablet(scene * z, ratio)}; --ar-m: {ar_phone(scene * z)}")
    for el in h.select(".ph-art source, .ph-art img"):
        if el.get("sizes"):
            el["sizes"] = "(min-width: 900px) 80vw, 100vw"


def cover_hero(soup, hero, lang):
    """hero-cover -> the same full-photo header, on the team panorama."""
    is_team = "team-cover" in hero.get("class", [])
    txt = hero.select_one(".hero-txt").extract()
    pic = hero.select_one(".hero-bg picture").extract()
    for el in pic.find_all(["source", "img"]):
        if el.get("sizes"):
            el["sizes"] = "(min-width: 900px) 90vw, 100vw"
    hero.clear()
    hero["class"] = ["hero", "hero5", "ph", "ph-full", "ph-pano", fit_class(1.488)] + (["hero5-team"] if is_team else ["hero5-home"])
    # the group stands from 40.5% of the photo to its right edge
    hero["style"] = "--scene: 1.488; --ratio: 2.5; --top: #F9F7F5; --z: 1; --zy: 0.5; --ar-t: 2.4; --ar-m: 1.5"
    art = soup.new_tag("div", attrs={"class": "ph-art"})
    art.append(pic)
    hero.append(art)
    wrap = soup.new_tag("div", attrs={"class": "wrap ph-in"})
    txt["class"] = ["ph-txt", "hero5-txt"]
    wrap.append(txt)
    hero.append(wrap)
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
    sec = soup.new_tag("div", attrs={"class": "tiles-sec"})
    tiles = soup.new_tag("div", attrs={"class": "wrap hero5-tiles"})
    sec.append(tiles)
    if hours:
        a = soup.new_tag("div", attrs={"class": "tile tile-hours"})
        k = soup.new_tag("p", attrs={"class": "tile-k"}); k.string = t[0]; a.append(k)
        v = soup.new_tag("p", attrs={"class": "tile-v"}); v.string = hours.get_text(strip=True); a.append(v)
        if addr:
            s_ = soup.new_tag("p", attrs={"class": "tile-s"}); s_.string = addr; a.append(s_)
        tiles.append(a)
    if urg:
        a = soup.new_tag("a", attrs={"class": "tile tile-urg", "href": urg["href"]})
        k = soup.new_tag("span", attrs={"class": "tile-k"}); k.string = t[1]; a.append(k)
        num = re.sub(r"^\D+", "", urg.get_text(" ", strip=True))
        v = soup.new_tag("span", attrs={"class": "tile-v"}); v.string = num; a.append(v)
        if urg_p:
            s_ = soup.new_tag("span", attrs={"class": "tile-s"}); s_.string = urg_p.get_text(strip=True); a.append(s_)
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
    hero.insert_after(sec)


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

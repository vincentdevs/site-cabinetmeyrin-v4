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
# src-v4 holds the version 4 pages the build starts from (it was /v4/ until 2026-12-21,
# when the client asked for the new version at the address already in use).
SRC, DST = ROOT / "src-v4", ROOT / "v5"
BASE = "/site-cabinetmeyrin-v4"
VER = "5.5.0"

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
    s = s.replace("PlusJakartaSans-normal-700.woff2", "Geist-heading-bold.woff2")
    s = s.replace("DMSans-normal-400.woff2", "Figtree-normal-400.woff2")
    return s


# Header framing, per photo (client, 2026-12-20: full photo in the header, well zoomed
# and framed). zoom enlarges the photo from its right edge so small, far people come in
# from the edge; zoom_y is the height that stays put, chosen so heads are never cut.
FRAMING = {
    "hygieniste-large": (1.25, 0.40),
    "attente-dessins-large": (1.08, 0.10),   # frames on the wall stay whole at the top
    "salle-vide-large": (1.10, 0.0),        # the painting stays whole at the top
    "basket-panier-wall": (1.10, 0.30),
}

# Phone crop wide enough to keep a wall object whole (client, 2026-12-21).
PHONE_AR = {"salle-vide-large": 1.5}
TABLET_AR = {"salle-vide-large": 1.9}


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
                  f"--z: {z}; --zy: {zy}; --ar-t: {TABLET_AR.get(photo) or ar_tablet(scene * z, ratio)}; --ar-m: {PHONE_AR.get(photo) or ar_phone(scene * z)}")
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
    hero["style"] = "--scene: 1.488; --ratio: 2.5; --top: #F9F7F5; --z: 1.1; --zy: 0.5; --ar-t: 2.4; --ar-m: 1.5"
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


# ---------------------------------------------------------------------------------
# SEO structure (client, 2026-12-21). One page per keyword:
#   * the home targets the region ("dentiste Genève"): a short H1 with the keyword
#     above the welcome headline, which becomes the large H2;
#   * the practice page moves to /meyrin/ ("dentiste Meyrin") and takes the home photo;
#     /cabinets/ redirects there while Meyrin is the only practice;
#   * care URLs lose "-meyrin" (they will serve several practices) and the four
#     treatments that had two pages on one keyword are merged into one;
#   * old addresses keep a redirect page; sitemap.xml lists the final pages.
# No clinical wording is written here: merged pages keep their own sections.
MERGE = {  # detail page -> page that keeps the keyword
    "soins/urgence-dentaire-meyrin": "urgences",
    "soins/implant-dentaire-meyrin": "soins/implants-dentaires",
    "soins/dentiste-enfant-meyrin": "soins/dentiste-enfants",
    "soins/chirurgie-orale-meyrin": "soins/chirurgie-orale",
}
MOVE = {"cabinets/meyrin": "meyrin"}
for d in sorted((DST / "soins").iterdir()):
    key = f"soins/{d.name}"
    if d.is_dir() and d.name.endswith("-meyrin") and key not in MERGE:
        MOVE[key] = f"soins/{d.name[:-len('-meyrin')]}"
REDIRECT = {**MERGE, **MOVE, "cabinets": "meyrin"}
LANGS = ("", "en/")
LOCS = {}  # the practice cards of the old /cabinets/ page, reused on the home


def load(path):
    return BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")


def save(path, soup):
    out = str(soup)
    if not out.lstrip().lower().startswith("<!doctype"):
        out = "<!DOCTYPE html>\n" + out
    path.write_text(out, encoding="utf-8")


for pre in LANGS:
    for detail, hub in MERGE.items():
        dp, hp = DST / pre / detail / "index.html", DST / pre / hub / "index.html"
        ds, hs = load(dp), load(hp)
        anchor = hs.main.select_one(":scope > .others, :scope > .faq, :scope > .close")
        for sec in ds.main.select(":scope > section.article, :scope > section.faq"):
            if "faq" in sec.get("class", []) and hs.main.select_one(":scope > .faq"):
                continue
            sec = sec.extract()
            anchor.insert_before(sec) if anchor else hs.main.append(sec)
        for a in hs.main.select(".care-row a"):
            if a.get("href", "").rstrip("/").endswith(detail):
                a.find_parent("li").decompose()
        save(hp, hs)
        shutil.rmtree(DST / pre / detail)
    for old, new in MOVE.items():
        (DST / pre / new).parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(DST / pre / old), str(DST / pre / new))
    LOCS[pre] = str(load(DST / pre / "cabinets" / "index.html").main.select_one(":scope > section.locs"))
    shutil.rmtree(DST / pre / "cabinets")

# every link, canonical, hreflang and search entry follows the new addresses
pairs = sorted(((f"/v5/{pre}{o}/", f"/v5/{pre}{n}/") for pre in LANGS for o, n in REDIRECT.items()),
               key=lambda t: -len(t[0]))
for f in DST.rglob("*"):
    if f.is_file() and f.suffix in (".html", ".json"):
        t = f.read_text(encoding="utf-8")
        for o, n in pairs:
            t = t.replace(o, n)
        f.write_text(t, encoding="utf-8")

SITE = "https://www.cabinetdentairemeyrin.com"
for pre in LANGS:
    for old, new in REDIRECT.items():
        d = DST / pre / old
        d.mkdir(parents=True, exist_ok=True)
        to = f"{BASE}/v5/{pre}{new}/"
        (d / "index.html").write_text(
            f'<!DOCTYPE html>\n<html lang="{"en" if pre else "fr"}"><head><meta charset="utf-8">'
            f'<title>Redirection</title><meta name="robots" content="noindex">'
            f'<link rel="canonical" href="{SITE}/v5/{pre}{new}/">'
            f'<meta http-equiv="refresh" content="0; url={to}"></head>'
            f'<body><p><a href="{to}">{to}</a></p></body></html>\n', encoding="utf-8")

# The home is the regional page (client, 2026-12-21): it names Geneva, not one practice,
# and sends visitors on to the practice pages through the "Nos cabinets" section.
HOME = {
    "": dict(title="Dentiste à Genève | Cabinet dentaire et urgences dentaires",
             h1="Dentiste à Genève, cabinet dentaire et urgences dentaires",
             big="Votre santé dentaire sur le long terme",
             desc="Cabinet dentaire dans le canton de Genève : contrôles, soins et urgences dentaires, par une "
                  "équipe qui vous suit sur le long terme. Rendez-vous en ligne.",
             lead="Nous vous accueillons dans le canton de Genève. Nos médecins-dentistes et toute l’équipe "
                  "prennent le temps de vous écouter, de vous expliquer chaque soin et de vous suivre sur "
                  "le long terme.",
             locs="Nos cabinets"),
    "en/": dict(title="Dentist in Geneva | Dental practice and dental emergencies",
                h1="Dentist in Geneva, dental practice and dental emergencies",
                big="Your dental health for the long term",
                desc="Dental practice in the canton of Geneva: check-ups, care and dental emergencies, by a team "
                     "that follows you for the long term. Book online.",
                lead="We welcome you in the canton of Geneva. Our dentists and the whole team take the time to "
                     "listen, to explain each treatment and to follow you for the long term.",
                locs="Our practices"),
}
MEYRIN = {
    "": dict(title="Dentiste à Meyrin | Cabinet médico-dentaire"),
    "en/": dict(title="Dentist in Meyrin | Medical-dental practice"),
}
PLACE = {"": (" à Meyrin", " à Genève (Meyrin)"), "en/": (" in Meyrin", " in Geneva (Meyrin)")}


def set_meta(soup, title=None, desc=None):
    if title:
        soup.title.string = title
        og = soup.find("meta", attrs={"property": "og:title"})
        if og:
            og["content"] = title
    if desc:
        for sel in ({"name": "description"}, {"property": "og:description"}):
            m = soup.find("meta", attrs=sel)
            if m:
                m["content"] = desc


sitemap = []
for pre in LANGS:
    # home: keyword H1 above the welcome headline, which becomes the large H2
    hp = DST / pre / "index.html"
    hs = load(hp)
    h = HOME[pre]
    set_meta(hs, h["title"], h["desc"])
    big = hs.select_one(".hero-head h1")
    big.name = "h2"
    big["class"] = ["hero-title"]
    big.string = h["big"]
    kw = hs.new_tag("h1", attrs={"class": "kw"})
    kw.string = h["h1"]
    big.insert_before(kw)
    hs.select_one(".hero-head .lead").string = h["lead"]
    locs = LOCS[pre]
    for o, n in pairs:
        locs = locs.replace(o, n)
    locs = BeautifulSoup(locs, "html.parser").section
    if not locs.find("h2"):
        t = hs.new_tag("h2"); t.string = h["locs"]
        locs.select_one(".wrap").insert(0, t)
    hs.main.select_one(":scope > .tiles-sec").insert_after(locs)
    home_art = hs.select_one(".hero5 .ph-art")
    home_style = hs.select_one(".hero5")["style"]
    save(hp, hs)

    # practice page: its keyword title and the home photo
    mp = DST / pre / "meyrin" / "index.html"
    ms = load(mp)
    set_meta(ms, MEYRIN[pre]["title"])
    head = ms.main.select_one(":scope > header.ph")
    head.select_one(".ph-art").replace_with(BeautifulSoup(str(home_art), "html.parser"))
    head["class"] = ["ph", "ph-full", "ph-pano", "f3"]
    head["style"] = home_style
    save(mp, ms)

    # care and emergency pages: the region in the title and the H1, Meyrin kept beside it
    a, b = PLACE[pre]
    for f in sorted(list((DST / pre / "soins").rglob("index.html")) + [DST / pre / "urgences" / "index.html"]):
        t = f.read_text(encoding="utf-8")
        if 'http-equiv="refresh"' in t:
            continue
        cs = BeautifulSoup(t, "html.parser")
        if a in cs.title.get_text():
            set_meta(cs, cs.title.get_text().replace(a, b, 1))
        h1 = cs.find("h1")
        if h1 and a in h1.get_text() and not h1.find(True):
            h1.string = h1.get_text().replace(a, b, 1)
        save(f, cs)

    for f in sorted((DST / pre).rglob("index.html")):
        if pre == "" and f.relative_to(DST).parts[0] == "en":
            continue
        if 'http-equiv="refresh"' in f.read_text(encoding="utf-8"):
            continue
        rel = f.parent.relative_to(DST).as_posix()
        sitemap.append(f"{SITE}/v5/" + ("" if rel == "." else rel + "/"))

(DST / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"  <url><loc>{u}</loc></url>\n" for u in sorted(set(sitemap))) + "</urlset>\n", encoding="utf-8")
count["sitemap"] = len(set(sitemap))
print(count)

# Warmer opening lines on the practice-level pages (client, 2026-12-21: "pas hyper dry",
# "Nous vous accueillons dans notre cabinet de Meyrin"). Every statement already stands on
# the site: the location, listening and explaining, the same team from one check-up to the
# next, the specialties under one roof. Care pages keep their clinical opening lines.
LEADS = {
    "meyrin": "Nous vous accueillons dans notre cabinet de Meyrin, entre l’Hôpital de La Tour et l’école des Vergers. "
              "Notre équipe prend le temps de vous écouter et de vous expliquer chaque soin, puis vous suit d’un contrôle à l’autre.",
    "en/meyrin": "We welcome you to our practice in Meyrin, between the Hôpital de La Tour and the Vergers school. "
                 "Our team takes the time to listen and to explain each treatment, then follows you from one check-up to the next.",
    "equipe": "Nous sommes une équipe de médecins-dentistes, avec un spécialiste fédéral en chirurgie orale, l’orthodontie, "
              "l’hygiène dentaire et nos assistantes. Vous n’avez pas besoin de choisir vous-même : dites-nous ce qui vous "
              "amène et nous vous orientons vers la personne qui pratique ce soin.",
    "en/equipe": "We are a team of dentists, with a federally certified oral surgeon, orthodontics, dental hygiene and our "
                 "assistants. You do not have to choose yourself: tell us what brings you in and we direct you to the person "
                 "who provides that care.",
    "soins": "Du contrôle régulier à la chirurgie orale, nous réunissons les soins sous un même toit. Ils sont regroupés ici "
             "selon ce qui vous amène : un contrôle ou une dent à soigner, un enfant, une chirurgie, une dent à remplacer, "
             "l’alignement des dents ou le sport.",
    "en/soins": "From the regular check-up to oral surgery, we bring treatments together under one roof. They are grouped here "
                "by what brings you in: a check-up or a tooth to treat, a child, surgery, a tooth to replace, straightening "
                "teeth or sport. You do not need to know the name of the treatment to book.",
    "contact": "Nous répondons volontiers à vos questions. Pour un rendez-vous, l’agenda en ligne et le téléphone sont les plus "
               "rapides, et le formulaire sert aux questions qui peuvent attendre une réponse par courriel.",
    "en/contact": "We are glad to answer your questions. For an appointment, the online diary and the phone are the quickest, "
                  "and the form is for questions that can wait for an answer by email.",
}
for rel, text in LEADS.items():
    f = DST / rel / "index.html"
    sp = BeautifulSoup(f.read_text(encoding="utf-8"), "html.parser")
    lead = sp.select_one("main .lead")
    assert lead is not None, rel
    lead.string = text
    f.write_text(str(sp), encoding="utf-8")

# Slogan in the footer of every page (client, 2026-12-21): "Le soin qui vous suit".
SLOGAN = {"fr": "Le soin qui vous suit", "en": "Care that follows you"}
for f in DST.rglob("*.html"):
    t = f.read_text(encoding="utf-8")
    if '<p class="foot-hook">' not in t:
        continue
    lang = "en" if "/en/" in f.as_posix().replace(DST.as_posix(), "") + "/" else "fr"
    t = t.replace('<p class="foot-hook">', f'<p class="foot-slogan">{SLOGAN[lang]}</p>\n<p class="foot-hook">', 1)
    f.write_text(t, encoding="utf-8")

# The new version is also served at /v4/, the address the client already uses and has
# shared: the same pages with /v5/ paths rewritten to /v4/.
OLD = ROOT / "v4"
if OLD.exists():
    shutil.rmtree(OLD)
shutil.copytree(DST, OLD)
for f in OLD.rglob("*"):
    if f.is_file() and f.suffix in (".html", ".json", ".xml", ".txt", ".js", ".css"):
        f.write_text(f.read_text(encoding="utf-8").replace("/v5/", "/v4/"), encoding="utf-8")
print("also published at /v4/")

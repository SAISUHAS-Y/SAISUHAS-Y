"""Builds the profile panels in assets/ (desktop and phone versions).

Text is drawn as outlines so it looks the same on every device.
Setup: pip install fonttools uharfbuzz
Run:   python tools/build_assets.py [cache folder for fonts and logos]
"""
import re, sys, tempfile, urllib.request
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

OUT = Path(__file__).resolve().parent.parent / "assets"
CACHE = Path(sys.argv[1] if len(sys.argv) > 1 else Path(tempfile.gettempdir()) / "profile-assets")
GF = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
DEV = "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/"
SRC = {"archivo.ttf": GF + "archivo/Archivo%5Bwdth,wght%5D.ttf",
       "jbmono.ttf": GF + "jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf",
       "si_springboot.svg": "https://cdn.simpleicons.org/springboot",
       "si_mysql.svg": "https://cdn.simpleicons.org/mysql"}
for n in "csharp dotnetcore react typescript tailwindcss java spring hibernate maven".split():
    SRC[n + ".svg"] = f"{DEV}{n}/{n}-original.svg"
STYLES = {"display": ("archivo.ttf", dict(wght=800, wdth=118)), "bold": ("archivo.ttf", dict(wght=700, wdth=104)),
          "body": ("archivo.ttf", dict(wght=440, wdth=100)), "mono": ("jbmono.ttf", dict(wght=500))}

BG, CARD, LINE, SOFT = "#0C1222", "#151D33", "#2A3554", "#26304C"
TEXT, MUTED = "#F6F2E9", "#AEB7CE"
AMBER, BLUE, MINT = "#FFB547", "#74A9FF", "#52D9AC"


def fetch():
    CACHE.mkdir(parents=True, exist_ok=True)
    def one(kv):
        p = CACHE / kv[0]
        if not p.exists():
            req = urllib.request.Request(kv[1], headers={"User-Agent": "Mozilla/5.0"})
            p.write_bytes(urllib.request.urlopen(req, timeout=30).read())
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(one, SRC.items()))


FONTS = {}
def font(style):
    if style not in FONTS:
        src, axes = STYLES[style]
        p = CACHE / f"inst_{style}_{'_'.join(str(v) for v in axes.values())}.ttf"
        if not p.exists():
            instantiateVariableFont(TTFont(CACHE / src), axes).save(p)
        face = hb.Face(p.read_bytes())
        FONTS[style] = (hb.Font(face), face.upem)
    return FONTS[style]


def shape(s, style):
    f, upem = font(style)
    b = hb.Buffer(); b.add_str(s); b.guess_segment_properties(); hb.shape(f, b)
    return f, upem, b


def width(s, size, style="body"):
    _, upem, b = shape(s, style)
    return sum(p.x_advance for p in b.glyph_positions) * size / upem


def outline(s, x, y, size, style):
    f, upem, b = shape(s, style)
    k, d = size / upem, []
    n = lambda v: f"{v:.1f}".rstrip("0").rstrip(".")
    fn = hb.DrawFuncs()
    P = lambda *a: " ".join(n(x + v * k) if i % 2 == 0 else n(y - v * k) for i, v in enumerate(a))
    off = [0, 0]
    sh = lambda a: [v + off[i % 2] for i, v in enumerate(a)]
    fn.set_move_to_func(lambda a, c, u: d.append("M" + P(*sh((a, c)))))
    fn.set_line_to_func(lambda a, c, u: d.append("L" + P(*sh((a, c)))))
    fn.set_quadratic_to_func(lambda a, c, e, g, u: d.append("Q" + P(*sh((a, c, e, g)))))
    fn.set_cubic_to_func(lambda a, c, e, g, h, i, u: d.append("C" + P(*sh((a, c, e, g, h, i)))))
    fn.set_close_path_func(lambda u: d.append("Z"))
    cx = 0
    for info, pos in zip(b.glyph_infos, b.glyph_positions):
        off[:] = [cx + pos.x_offset, pos.y_offset]
        f.draw_glyph(info.codepoint, fn, None)
        cx += pos.x_advance
    return "".join(d)


class Panel:
    def __init__(self, w, h, label):
        self.w, self.h, self.label, self.o = w, h, label, []
    def add(self, s): self.o.append(s); return self
    def rect(self, x, y, w, h, r=0, fill=CARD, stroke=None, extra=""):
        st = f' stroke="{stroke}"' if stroke else ""
        return self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"{st} {extra}/>')
    def text(self, x, y, s, size=15, style="body", fill=TEXT, anchor="start"):
        if anchor != "start":
            x -= width(s, size, style) * (0.5 if anchor == "middle" else 1)
        return self.add(f'<path fill="{fill}" d="{outline(s, x, y, size, style)}"/>')
    def para(self, x, y, s, maxw, size=15, style="body", fill=MUTED, lead=1.5):
        lines, cur = [], ""
        for w in s.split():
            t = f"{cur} {w}".strip()
            if cur and width(t, size, style) > maxw: lines.append(cur); cur = w
            else: cur = t
        for l in lines + [cur]:
            self.text(x, y, l, size, style, fill); y += size * lead
        return y - size * lead
    def logo(self, name, x, y, s):
        raw = (CACHE / f"{name}.svg").read_text(encoding="utf-8")
        vb = re.search(r'viewBox="([^"]+)"', raw)[1]
        root = re.search(r"<svg[^>]*>", raw)[0]
        inner = re.sub(r"<title>.*?</title>", "", raw[raw.index(root) + len(root):raw.rindex("</svg>")])
        pre = name + "-"
        inner = re.sub(r'\bid="', f'id="{pre}', inner)
        inner = re.sub(r"url\(#", f"url(#{pre}", inner)
        inner = re.sub(r'href="#', f'href="#{pre}', inner)
        fill = {"si_springboot": ' fill="#6DB33F"', "si_mysql": ' fill="#6FB3E0"'}.get(name, "")
        return self.add(f'<svg x="{x}" y="{y}" width="{s}" height="{s}" viewBox="{vb}"{fill}>{inner}</svg>')
    def save(self, name):
        body = "\n".join(self.o)
        OUT.mkdir(exist_ok=True)
        (OUT / name).write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{self.w}" height="{self.h}" '
            f'viewBox="0 0 {self.w} {self.h}" role="img"><title>{escape(self.label)}</title>\n{body}\n</svg>\n',
            encoding="utf-8", newline="\n")


# ---- Banner: the three products as app windows -------------------------------
def window(p, x, y, k, name, accent, draw):
    p.add(f'<g transform="matrix({.95*k:.3f} {-.17*k:.3f} 0 {k} {x} {y})">')
    p.rect(7, 10, 236, 176, 12, "#0C1222", extra='fill-opacity=".28"')
    p.rect(0, 0, 236, 176, 12, "#111930", "#334064")
    p.rect(14, 13, 9, 9, 3, accent).text(30, 22, name, 12, "bold")
    p.add('<path d="M0 34H236" stroke="#2A3554"/>')
    draw(p); p.add("</g>")

def pos_ui(p):
    for i in range(6):
        x, y = 14 + i % 3 * 42, 48 + i // 3 * 58
        on = i in (0, 4)
        p.rect(x, y, 36, 50, 7, AMBER if on else SOFT)
        p.rect(x + 7, y + 34, 22, 4, 2, "#7A4B00" if on else "#4A577C")
        p.add(f'<circle cx="{x+18}" cy="{y+18}" r="8" fill="{"#FFE0AE" if on else "#3A4668"}"/>')
    p.rect(146, 48, 76, 108, 7, "#F6F2E9")
    for i, w in enumerate((34, 26, 38, 22)):
        p.rect(154, 59 + i * 13, w, 4, 2, "#8B8778").rect(204, 59 + i * 13, 10, 4, 2, "#B9B4A3")
    p.add('<path d="M154 113H214" stroke="#B9B4A3" stroke-dasharray="3 3"/>').rect(154, 125, 60, 20, 5, AMBER)

def crm_ui(p):
    for c, n in enumerate((3, 2, 1)):
        x = 14 + c * 71
        p.rect(x, 47, 66, 116, 7, "#1A2340").rect(x + 8, 55, 24 + c * 6, 4, 2, "#6D7BA3")
        for i in range(n):
            hot = (c, i) in ((1, 0), (2, 0))
            p.rect(x + 6, 67 + i * 31, 54, 26, 5, BLUE if hot else "#2C3860")
            p.rect(x + 12, 74 + i * 31, 30, 4, 2, "#123063" if hot else "#7E8DB8").rect(x + 12, 82 + i * 31, 18, 4, 2, "#2F5CA6" if hot else "#53618C")

def hr_ui(p):
    off = {(0, 4), (1, 1), (2, 5), (3, 2), (3, 3)}
    for r in range(4):
        y = 49 + r * 29
        p.add(f'<circle cx="24" cy="{y+9}" r="9" fill="#3A4668"/>').rect(40, y + 3, 38 - r % 2 * 8, 4, 2, "#8492BA").rect(40, y + 11, 24, 4, 2, "#4A577C")
        for d in range(6):
            p.rect(92 + d * 22, y, 17, 18, 4, SOFT if (r, d) in off else MINT)

TAG = "I build the software that restaurants, sales teams and HR departments run on."
NAME = "SAI SUHAS Y"
def banner():
    L = "SAI SUHAS Y, Software Engineer at Dhruv Technology & System Solutions"
    p = Panel(860, 340, L)
    p.add('<clipPath id="c"><rect width="860" height="340" rx="18"/></clipPath><g clip-path="url(#c)">')
    p.rect(0, 0, 860, 340, 0, BG).add(f'<path d="M560 0H860V340H470Z" fill="{AMBER}"/>')
    window(p, 638, 62, .88, "HRMS", MINT, hr_ui); window(p, 553, 112, .88, "CRM", BLUE, crm_ui); window(p, 468, 162, .88, "POS", AMBER, pos_ui)
    p.add("</g>")
    p.text(44, 92, "Software Engineer", 19, "bold", AMBER)
    p.text(42, 148, NAME, 398 / width(NAME, 1, "display"), "display")
    p.para(44, 190, TAG, 375, 18.5, fill="#D5DAE8", lead=1.5)
    p.text(44, 296, "Dhruv Technology & System Solutions, India", 14, fill=MUTED)
    p.save("banner.svg")
    p = Panel(380, 500, L)
    p.add('<clipPath id="c"><rect width="380" height="500" rx="16"/></clipPath><g clip-path="url(#c)">')
    p.rect(0, 0, 380, 500, 0, BG).add(f'<path d="M0 306L380 242V500H0Z" fill="{AMBER}"/>')
    window(p, 172, 254, .8, "HRMS", MINT, hr_ui); window(p, 95, 294, .8, "CRM", BLUE, crm_ui); window(p, 18, 334, .8, "POS", AMBER, pos_ui)
    p.add("</g>")
    p.text(24, 48, "Software Engineer", 16, "bold", AMBER)
    p.text(23, 93, NAME, 332 / width(NAME, 1, "display"), "display")
    p.para(24, 126, TAG, 330, 16, fill="#D5DAE8")
    p.text(24, 196, "Dhruv Technology & System Solutions, India", 13, fill=MUTED)
    p.save("banner-phone.svg")


# ---- Experience ---------------------------------------------------------------
ICON = {
 "POS": '<path d="M5 3h18v23l-3-2-3 2-3-2-3 2-3-2-3 2z"/><path d="M10 9h8M10 14h8"/>',
 "CRM": '<path d="M3 4h22l-8.500 10v9l-5 3V14z"/>',
 "HRMS": '<circle cx="10" cy="9" r="4.500"/><path d="M2 24c0-5 3-8 8-8s8 3 8 8M18 5a4.500 4.500 0 0 1 0 8M21.500 16.500c3 1 4.500 3.500 4.500 7.500"/>'}
PRODUCTS = [
 ("POS", AMBER, "#3A2C16", "Point of sale", "Billing, kitchen orders, inventory and reports for restaurants, across dine-in, takeaway and delivery."),
 ("CRM", BLUE, "#1B2C50", "Customer relationships", "Customer relationships and the day-to-day workflows of the sales teams who look after them."),
 ("HRMS", MINT, "#163B37", "Human resources", "Employee records, attendance, leave and everyday workforce operations, connected in one system.")]
def product(p, x, y, w, h, item):
    k, col, tint, sub, desc = item
    p.rect(x, y, w, h, 14, CARD, LINE).rect(x + 20, y + 20, 48, 48, 12, tint)
    p.add(f'<g transform="translate({x+30} {y+30})" fill="none" stroke="{col}" stroke-width="2.200" stroke-linejoin="round" stroke-linecap="round">{ICON[k]}</g>')
    p.text(x + 82, y + 41, f"INNTRYX {k}", 17, "bold").text(x + 82, y + 62, sub, 13.5, fill=col)
    p.para(x + 20, y + 102, desc, w - 40, 15)
def experience():
    L = "INNTRYX POS, CRM and HRMS: the three products I work on"
    p = Panel(860, 192, L)
    for i, it in enumerate(PRODUCTS): product(p, .5 + i * 291, .5, 277, 191, it)
    p.save("products.svg")
    p = Panel(380, 540, L)
    for i, it in enumerate(PRODUCTS): product(p, .5, .5 + i * 184, 379, 170, it)
    p.save("products-phone.svg")


# ---- Tech stack ----------------------------------------------------------------
STACK = [
 ("Backend", "At work", AMBER, [("csharp", "C#"), ("dotnetcore", ".NET 10"), ("si_mysql", "MySQL")]),
 ("Frontend", "At work", BLUE, [("react", "React"), ("typescript", "TypeScript"), ("tailwindcss", "Tailwind CSS")]),
 ("Java", "My own projects", MINT, [("java", "Java"), ("si_springboot", "Spring Boot"), ("spring", "Spring"), ("hibernate", "Hibernate"), ("maven", "Maven")])]
def tile(p, x, y, w, h, ic, name):
    p.rect(x, y, w, h, 12, CARD, LINE)
    if ic == "dotnetcore": p.add(f'<circle cx="{x + w / 2}" cy="{y + 33}" r="14" fill="#fff"/>')
    s = 46 if ic == "si_mysql" else 34
    p.logo(ic, x + w / 2 - s / 2, y + 33 - s / 2, s); p.text(x + w / 2, y + h - 15, name, 13.5, "bold", anchor="middle")
def stack():
    L = "Tech stack"
    p = Panel(860, 342, L).rect(.5, .5, 859, 341, 16, BG, LINE)
    for r, (t, sub, col, items) in enumerate(STACK):
        y = 24 + r * 101
        p.rect(24, y + 22, 4, 44, 2, col).text(42, y + 42, t, 19, "bold").text(42, y + 63, sub, 13.5, fill=MUTED)
        gap, x0 = 12, 190
        w = (836 - x0 - gap * (len(items) - 1)) / len(items)
        for i, (ic, n) in enumerate(items): tile(p, round(x0 + i * (w + gap), 1), y, round(w, 1), 89, ic, n)
    p.save("stack.svg")
    p = Panel(380, 608, L).rect(.5, .5, 379, 607, 16, BG, LINE); y = 20
    for t, sub, col, items in STACK:
        p.rect(18, y + 2, 4, 38, 2, col).text(34, y + 18, t, 18, "bold").text(34, y + 37, sub, 13, fill=MUTED); y += 54
        for i, (ic, n) in enumerate(items):
            tile(p, 18 + i % 3 * 116, y + i // 3 * 100, 108, 90, ic, n)
        y += (len(items) + 2) // 3 * 100 + 12
    p.save("stack-phone.svg")


# ---- Projects --------------------------------------------------------------------
API = [("POST", "/users"), ("GET", "/users"), ("GET", "/users/{userId}"), ("PUT", "/users/{userId}"), ("DELETE", "/users/{userId}"), ("GET", "/users/marks/{marks1}/{marks2}")]
VERB = {"GET": BLUE, "POST": MINT, "PUT": AMBER, "DELETE": "#FF8A7A"}
def head(p, x, y, w, title, tech, desc, col):
    p.text(x, y, title, 20, "bold").text(x, y + 23, tech, 13.5, fill=col)
    return p.para(x, y + 54, desc, w, 15)
def users(p, x, y, w, h):
    p.rect(x, y, w, h, 16, BG, LINE)
    e = head(p, x + 24, y + 40, w - 48, "User Profile Management", "Java 21, Spring Boot 3.4, Spring Data JPA, MySQL", "A REST API for creating, finding, updating and deleting user records.", MINT)
    ty = e + 22; p.rect(x + 24, ty, w - 48, len(API) * 28 + 20, 10, CARD, LINE)
    for i, (v, path) in enumerate(API):
        p.text(x + 40, ty + 29 + i * 28, v, 13, "mono", VERB[v]).text(x + 104, ty + 29 + i * 28, path, 13, "mono", "#D5DAE8")
def vehicle(p, x, y, w, h):
    p.rect(x, y, w, h, 16, BG, LINE)
    e = head(p, x + 24, y + 40, w - 48, "Vehicle Management Portal", "Java, Spring MVC, Hibernate, JSP, MySQL", "A web app for keeping vehicle records, with pages rendered on the server.", AMBER)
    steps, bx, gap = ["JSP", "Controller", "Service", "Repository"], x + 24, 16
    pad = (w - 48 - gap * 3 - sum(width(s, 12.5, "bold") for s in steps)) / 8
    for i, s in enumerate(steps):
        bw = width(s, 12.5, "bold") + pad * 2
        p.rect(round(bx, 1), e + 20, round(bw, 1), 32, 8, CARD, LINE).text(bx + pad, e + 40.5, s, 12.5, "bold", "#D5DAE8")
        if i < 3: p.add(f'<path d="M{bx+bw+3:.1f} {e+36}h{gap-6}m-4 -3.500l4 3.500l-4 3.500" fill="none" stroke="{AMBER}" stroke-width="1.500"/>')
        bx += bw + gap
def blood(p, x, y, w, h):
    p.rect(x, y, w, h, 16, BG, LINE)
    head(p, x + 24, y + 40, w - 48, "BloodFlow", "Personal project, private repository", "A full-stack platform for managing a blood bank.", "#FF8A7A")
def projects():
    L = "Projects: User Profile Management, Vehicle Management Portal and BloodFlow"
    p = Panel(860, 352, L); users(p, .5, .5, 423, 351); vehicle(p, 437, .5, 422, 206); blood(p, 437, 221, 422, 130.5); p.save("projects.svg")
    p = Panel(380, 706, L); users(p, .5, .5, 379, 351); vehicle(p, .5, 366, 379, 200); blood(p, .5, 580, 379, 125); p.save("projects-phone.svg")


# ---- Practice repositories -----------------------------------------------------------
REPOS = [("Servlets-and-JSP", "6 projects", "#FF8A7A", "Servlet lifecycle, a calculator, a car database using JDBC, and a student management system."),
         ("Hibernate", "13 projects", AMBER, "Every relationship type, HQL, native SQL and Criteria queries, two levels of caching, and a shopping cart."),
         ("Spring-Core", "7 projects", MINT, "Dependency injection, autowiring, XML and annotation setup, and a player database with search and updates."),
         ("Spring-MVC", "10 projects", BLUE, "From a first container example to a student app that adds, lists, finds, updates and deletes records.")]
def repo(p, x, y, w, h, item):
    name, count, col, desc = item
    p.rect(x, y, w, h, 14, CARD, LINE)
    p.add(f'<g transform="translate({x+22} {y+22})" fill="none" stroke="{col}" stroke-width="2" stroke-linejoin="round"><path d="M1 3a2 2 0 0 1 2-2h5l3 3h8a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2z"/></g>')
    p.text(x + 54, y + 38, name, 17.5, "bold").text(x + w - 22, y + 38, count, 13.5, "bold", col, "end")
    p.para(x + 22, y + 72, desc, w - 44, 15)
def repos():
    L = "Practice repositories: Servlets-and-JSP, Hibernate, Spring-Core and Spring-MVC"
    p = Panel(860, 266, L)
    for i, it in enumerate(REPOS): repo(p, .5 + i % 2 * 437, .5 + i // 2 * 140, 422, 125, it)
    p.save("repos.svg")
    p = Panel(380, 592, L)
    for i, it in enumerate(REPOS): repo(p, .5, .5 + i * 150, 379, 137, it)
    p.save("repos-phone.svg")


# ---- Java full stack journey ------------------------------------------------------
CORAL = "#FF8A7A"
PATH = [("Foundations", AMBER, [
            ("Core Java", "Classes, inheritance, interfaces, collections and exceptions"),
            ("SQL and MySQL", "Tables, and queries to add, find, update and delete data"),
            ("JDBC", "Connecting Java to MySQL with prepared statements")]),
        ("Java on the web", CORAL, [
            ("HTML and CSS", "Pages and forms that send data to a Java backend"),
            ("Servlets and JSP", "Request lifecycle, forms and a student management system")]),
        ("Frameworks", MINT, [
            ("Hibernate and JPA", "Entity relationships, HQL, caching and a shopping cart"),
            ("Spring Core", "Dependency injection, autowiring and layered applications"),
            ("Spring MVC", "Controllers, views and a database-backed student app"),
            ("Spring Boot", "REST APIs, Spring Data JPA and central error handling")]),
        ("Full stack", BLUE, [
            ("React", "Interfaces with TypeScript and Tailwind CSS, used at work")])]
STEPS = [(phase if i == 0 else None, col, t, d) for phase, col, items in PATH for i, (t, d) in enumerate(items)]
def node(p, cx, cy, n, col):
    p.add(f'<circle cx="{cx}" cy="{cy}" r="13" fill="{col}"/>').text(cx, cy + 4.6, str(n), 13, "bold", BG, "middle")
def path():
    L = "My Java full stack journey, from core Java to React"
    p = Panel(860, 414, L).rect(.5, .5, 859, 413, 16, BG, LINE)
    x0, step, y1, y2 = 45, 161, 64, 272
    p.add(f'<path d="M{x0} {y1}H824q14 0 14 14V194q0 14-14 14H32q-14 0-14 14V{y2-14}q0 14 14 14H{x0+4*step}" fill="none" stroke="#3A4870" stroke-width="2"/>')
    for i, (phase, col, t, d) in enumerate(STEPS):
        cx, cy = x0 + i % 5 * step, y1 if i < 5 else y2
        if phase: p.text(cx - 13, cy - 26, phase, 13.5, "bold", col)
        node(p, cx, cy, i + 1, col)
        p.text(cx - 13, cy + 42, t, 15.5, "bold"); p.para(cx - 13, cy + 65, d, 142, 13.5, lead=1.42)
    p.save("java-path.svg")
    H = 30 + 88 * len(STEPS) + 34 * len(PATH)
    p = Panel(380, H, L).rect(.5, .5, 379, H - 1, 16, BG, LINE)
    y, ys = 32, []
    for phase, *_ in STEPS:
        y += 34 if phase else 0; ys.append(y); y += 88
    p.add(f'<path d="M34 {ys[0]}V{ys[-1]}" stroke="#3A4870" stroke-width="2"/>')
    for i, ((phase, col, t, d), y) in enumerate(zip(STEPS, ys)):
        if phase: p.text(62, y - 25, phase, 14, "bold", col)
        node(p, 34, y, i + 1, col)
        p.text(62, y + 6, t, 17, "bold"); p.para(62, y + 30, d, 296, 15, lead=1.4)
    p.save("java-path-phone.svg")


def buttons():
    for f, label, fill, ink, stroke in (("linkedin", "Connect on LinkedIn", AMBER, "#1D1503", None), ("email", "Send me an email", BG, TEXT, LINE)):
        w = round(width(label, 15, "bold")) + 44
        Panel(w, 44, label).rect(.5, .5, w - 1, 43, 10, fill, stroke).text(w / 2, 27.3, label, 15, "bold", ink, "middle").save(f"button-{f}.svg")


if __name__ == "__main__":
    fetch()
    for build in (banner, experience, stack, projects, repos, path, buttons): build()

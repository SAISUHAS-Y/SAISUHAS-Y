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


# ---- Banner: name on the left, info cards on the right ----------------------------
INFO = [("Experience", "Building POS, CRM and HRMS products since October 2025", AMBER, "#3A2C16",
         '<rect x="2" y="7" width="20" height="14" rx="2.500"/><path d="M8 7V4.500A1.500 1.500 0 0 1 9.500 3h5A1.500 1.500 0 0 1 16 4.500V7M2 13h20"/>'),
        ("Professional skills", "C#, .NET 10, MySQL, React, TypeScript and Tailwind CSS", BLUE, "#1B2C50",
         '<path d="M12 3l10 5-10 5L2 8zM2 12.500l10 5 10-5M2 17l10 5 10-5"/>'),
        ("Personal Java projects", "38 projects, from first servlets to a Spring Boot REST API", MINT, "#163B37",
         '<path d="M8 7l-6 5 6 5M16 7l6 5-6 5M13.500 4l-3 16"/>')]
TAG = "Building frontend and backend features for business applications with .NET and React."
NAME = "SAI SUHAS Y"
def info(p, x, y, w, h, item):
    title, body, col, tint, icon = item
    p.rect(x + 5, y + 7, w, h, 14, "#7A4B00", extra='fill-opacity=".35"').rect(x, y, w, h, 14, "#111930")
    p.rect(x + 16, y + h / 2 - 22, 44, 44, 11, tint)
    p.add(f'<g transform="translate({x+26} {y+h/2-12})" fill="none" stroke="{col}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round">{icon}</g>')
    p.text(x + 74, y + h / 2 - 15, title, 16, "bold")
    p.para(x + 74, y + h / 2 + 6, body, w - 88, 13.5, fill="#C3CADC", lead=1.4)
def banner():
    L = "SAI SUHAS Y, Software Engineer at Dhruv Technology & System Solutions"
    p = Panel(860, 340, L)
    p.add('<clipPath id="c"><rect width="860" height="340" rx="18"/></clipPath><g clip-path="url(#c)">')
    p.rect(0, 0, 860, 340, 0, BG).add(f'<path d="M540 0H860V340H450Z" fill="{AMBER}"/></g>')
    for i, it in enumerate(INFO): info(p, 558 - i * 25, 28 + i * 97, 278, 86, it)
    p.text(44, 86, "Software Engineer", 19, "bold", AMBER)
    p.text(42, 142, NAME, 398 / width(NAME, 1, "display"), "display")
    p.para(44, 184, TAG, 385, 18.5, fill="#D5DAE8", lead=1.5)
    p.text(44, 298, "Dhruv Technology & System Solutions, India", 14, fill=MUTED)
    p.save("banner.svg")
    p = Panel(380, 552, L)
    p.add('<clipPath id="c"><rect width="380" height="552" rx="16"/></clipPath><g clip-path="url(#c)">')
    p.rect(0, 0, 380, 552, 0, BG).add(f'<path d="M0 268L380 226V552H0Z" fill="{AMBER}"/></g>')
    for i, it in enumerate(INFO): info(p, 20, 284 + i * 84, 340, 74, it)
    p.text(24, 48, "Software Engineer", 16, "bold", AMBER)
    p.text(23, 93, NAME, 332 / width(NAME, 1, "display"), "display")
    p.para(24, 126, TAG, 330, 16, fill="#D5DAE8")
    p.text(24, 208, "Dhruv Technology & System Solutions, India", 13, fill=MUTED)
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


# ---- Technology panels: professional, then personal ------------------------------
STACK = [("Backend", AMBER, [("csharp", "C#"), ("dotnetcore", ".NET 10"), ("si_mysql", "MySQL")]),
         ("Frontend", BLUE, [("react", "React"), ("typescript", "TypeScript"), ("tailwindcss", "Tailwind CSS")])]
JAVA = [("java", "Java"), ("si_springboot", "Spring Boot"), ("spring", "Spring MVC"), ("hibernate", "Hibernate"), ("maven", "Maven")]
JAVA_MORE = ["Spring Data JPA", "JDBC", "Servlets & JSP"]
def tile(p, x, y, w, h, ic, name):
    p.rect(x, y, w, h, 12, CARD, LINE)
    if ic == "dotnetcore": p.add(f'<circle cx="{x + w / 2}" cy="{y + 33}" r="14" fill="#fff"/>')
    s = 46 if ic == "si_mysql" else 34
    p.logo(ic, x + w / 2 - s / 2, y + 33 - s / 2, s); p.text(x + w / 2, y + h - 15, name, 13.5, "bold", anchor="middle")
def stack():
    L = "Professional tech stack"
    p = Panel(860, 238, L).rect(.5, .5, 859, 237, 16, BG, LINE)
    for r, (t, col, items) in enumerate(STACK):
        y = 24 + r * 101
        p.rect(24, y + 26, 4, 36, 2, col).text(42, y + 51, t, 19, "bold")
        for i, (ic, n) in enumerate(items): tile(p, 176 + i * 224, y, 212, 89, ic, n)
    p.save("stack.svg")
    p = Panel(380, 302, L).rect(.5, .5, 379, 301, 16, BG, LINE)
    for r, (t, col, items) in enumerate(STACK):
        y = 20 + r * 140
        p.rect(18, y, 4, 22, 2, col).text(34, y + 17, t, 18, "bold")
        for i, (ic, n) in enumerate(items): tile(p, 18 + i * 118, y + 34, 108, 90, ic, n)
    p.save("stack-phone.svg")
def java():
    L = "Personal Java backend technologies"
    p = Panel(860, 180, L).rect(.5, .5, 859, 179, 16, BG, LINE)
    for i, (ic, n) in enumerate(JAVA): tile(p, 24 + i * 164.500, 24, 154, 89, ic, n)
    chips(p, 24, 132, JAVA_MORE, 800); p.save("java.svg")
    p = Panel(380, 268, L).rect(.5, .5, 379, 267, 16, BG, LINE)
    for i, (ic, n) in enumerate(JAVA): tile(p, 18 + i % 3 * 118, 20 + i // 3 * 100, 108, 90, ic, n)
    chips(p, 18, 224, JAVA_MORE, 344); p.save("java-phone.svg")


# ---- Projects: one feature card and three smaller ones ----------------------------
INK, CREAM, RED = "#111930", "#F6F2E9", "#FF7F6E"
def art_blood(p):   # 300 x 150
    p.rect(118, 18, 164, 116, 12, INK)
    for i, (g, w) in enumerate((("A+", 78), ("O+", 98), ("B+", 54), ("AB+", 34))):
        p.text(132, 45 + i * 24, g, 11.5, "bold", "#C3CADC").rect(166, 36 + i * 24, 102, 10, 5, SOFT).rect(166, 36 + i * 24, w, 10, 5, RED)
    p.add(f'<path d="M72 14C96 50 116 72 116 96a44 44 0 0 1-88 0C28 72 48 50 72 14Z" fill="{CREAM}"/>')
    p.add(f'<path d="M40 98h16l8-20 13 38 9-18h18" fill="none" stroke="#D9402E" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/>')
def art_user(p):
    p.rect(92, 14, 150, 100, 12, "#0C1222", extra='fill-opacity=".35"').rect(58, 32, 170, 104, 12, INK)
    p.add(f'<circle cx="92" cy="70" r="20" fill="{MINT}"/><circle cx="92" cy="64" r="7" fill="{INK}"/><path d="M79 82a13 11 0 0 1 26 0z" fill="{INK}"/>')
    p.rect(124, 56, 84, 8, 4, CREAM).rect(124, 72, 58, 7, 3.5, "#5C6A92")
    p.rect(74, 106, 62, 14, 7, SOFT).rect(144, 106, 42, 14, 7, SOFT)
    p.add(f'<circle cx="228" cy="38" r="17" fill="{CREAM}"/><path d="M220 38l6 6 11-12" fill="none" stroke="#14805E" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>')
def art_car(p):
    p.rect(30, 121, 240, 5, 2.5, "#7A4B00", extra='fill-opacity=".45"')
    p.add(f'<path d="M44 114V92c0-9 6-14 15-16l28-6 26-29c5-5 10-7 17-7h52c8 0 13 3 18 9l22 27 26 6c9 2 14 8 14 17v15c0 4-3 6-6 6H50c-4 0-6-2-6-6z" fill="{INK}"/>')
    p.add(f'<path d="M104 70l20-22c3-3 5-4 9-4h17v26zM160 44h20c5 0 8 2 11 5l17 21h-48z" fill="{CREAM}"/><path d="M160 84h16" stroke="#5C6A92" stroke-width="4" stroke-linecap="round"/><rect x="246" y="84" width="16" height="9" rx="4" fill="{CREAM}"/>')
    for x in (92, 212): p.add(f'<circle cx="{x}" cy="116" r="20" fill="{AMBER}"/><circle cx="{x}" cy="116" r="16" fill="#0C1222"/><circle cx="{x}" cy="116" r="7" fill="{CREAM}"/>')
def art_cart(p):
    p.rect(118, 26, 34, 40, 5, CREAM).rect(156, 14, 36, 52, 5, "#FFD08A").rect(196, 34, 28, 32, 5, "#BFF0DF")
    p.add(f'<path d="M62 30h22l24 74h112" fill="none" stroke="{INK}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/><path d="M96 58h142l-14 38H108z" fill="{INK}"/>')
    p.add('<path d="M132 66l4 22M160 66l1 22M188 66l-2 22M214 66l-6 22" stroke="#5C6A92" stroke-width="4" stroke-linecap="round"/>')
    for x in (126, 206): p.add(f'<circle cx="{x}" cy="124" r="12" fill="{INK}"/><circle cx="{x}" cy="124" r="4.500" fill="{CREAM}"/>')

FEATURE = ("BloodFlow", "In progress", RED, art_blood,
    "A system for the daily work of a blood bank, from donors and testing to stock and hospital requests. The platform is in place, and the business features come next.",
    ["Java and Spring Boot backend, split into clear modules and services", "Angular frontend, designed first as a clickable mockup", "Automated builds, containers and monitoring, all running locally"],
    ["Java", "Spring Boot", "Angular", "PostgreSQL", "Kafka", "Docker", "Kubernetes"])
WORK = [("User Profile Management", None, MINT, art_user,
    "The backend for an app that stores people's details, ready for other apps to use.",
    ["Add, find, update and delete users", "Search by a range of marks", "Clear error when a user isn't found"], ["Java 21", "Spring Boot", "Spring Data JPA", "MySQL"]),
  ("Vehicle Management Portal", None, AMBER, art_car,
    "A web app for keeping a list of vehicles, with brand, model, type and cost.",
    ["Pages to add, list and update vehicles", "Find a vehicle by its ID", "Records saved with Hibernate"], ["Java", "Spring MVC", "Hibernate", "JSP", "MySQL"]),
  ("Shopping Cart", None, BLUE, art_cart,
    "A console app that models how an online shop links customers, carts and products.",
    ["A cart for every customer", "Add, view and remove products", "Linked tables mapped in Java"], ["Java", "Hibernate", "MySQL", "Maven"])]
def chips(p, x, y, items, maxw):
    cx = x
    for c in items:
        w = width(c, 12, "bold") + 18
        if cx > x and cx + w > x + maxw: cx, y = x, y + 30
        p.rect(round(cx, 1), y, round(w, 1), 24, 12, SOFT).text(cx + 9, y + 16.3, c, 12, "bold", "#DCE2F0"); cx += w + 6
    return y + 24
def points(p, x, y, items, maxw, col):
    for it in items:
        p.add(f'<path d="M{x} {y-4.500}l3.500 3.500 6.500-7.500" fill="none" stroke="{col}" stroke-width="2.200" stroke-linecap="round" stroke-linejoin="round"/>')
        y = p.para(x + 18, y, it, maxw - 18, 14, fill="#D5DAE8", lead=1.4) + 24
    return y
def card(p, i, x, y, w, h, item, ah, k):
    title, status, col, art, about, pts, tech = item
    p.add(f'<clipPath id="k{i}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16"/></clipPath><g clip-path="url(#k{i})">')
    p.rect(x, y, w, h, 0, BG).rect(x, y, w, ah, 0, col)
    p.add(f'<g transform="translate({x + w/2 - 150*k:.1f} {y + ah/2 - 75*k:.1f}) scale({k})">'); art(p); p.add("</g></g>")
    p.rect(x, y, w, h, 16, "none", LINE)
    tx, tw, size = x + 20, w - 40, 19
    size = min(size, tw / width(title, 1, "bold"))
    p.text(tx, y + ah + 34, title, size, "bold")
    ty = y + ah + 58
    if status: p.text(tx, ty, status, 13.5, "bold", col); ty += 24
    ty = p.para(tx, ty, about, tw, 14, lead=1.45) + 30
    ty = points(p, tx, ty, pts, tw, col)
    end = chips(p, tx, ty - 6, tech, tw)
    assert end <= y + h - 14, (title, end, y + h)
    return end + 20 - y
def projects():
    L = "Projects: BloodFlow, User Profile Management, Vehicle Management Portal and Shopping Cart"
    p = Panel(860, 730, L)
    title, status, col, art, about, pts, tech = FEATURE
    p.add('<clipPath id="f"><rect x=".5" y=".5" width="859" height="291" rx="16"/></clipPath><g clip-path="url(#f)">')
    p.rect(0, 0, 860, 292, 0, BG).rect(0, 0, 316, 292, 0, col).add('<g transform="translate(5 69) scale(1.020)">'); art(p); p.add("</g></g>")
    p.rect(.5, .5, 859, 291, 16, "none", LINE)
    p.text(344, 48, title, 25, "bold"); sw = width(status, 12.5, "bold") + 22; tx = 344 + width(title, 25, "bold") + 14
    p.rect(round(tx, 1), 29, round(sw, 1), 25, 12.5, "#46211F").text(tx + 11, 46, status, 12.5, "bold", "#FFA99C")
    y = p.para(344, 78, about, 488, 15) + 32
    y = points(p, 344, y, pts, 488, col); end = chips(p, 344, y - 4, tech, 490); assert end <= 280, end
    for i, it in enumerate(WORK): card(p, i, .5 + i * 291, 307, 277, 422, it, 138, .84)
    p.save("projects.svg")
    probe = Panel(380, 9999, L); hs = [round(card(probe, i, .5, 0, 379, 9000, it, 160, 1)) for i, it in enumerate([FEATURE] + WORK)]
    p = Panel(380, sum(hs) + 14 * 3 + 1, L); y = .5
    for i, (it, h) in enumerate(zip([FEATURE] + WORK, hs)): card(p, i, .5, y, 379, h, it, 160, 1); y += h + 14
    p.save("projects-phone.svg")


# ---- BloodFlow: the journey of a donation -------------------------------------------
FLOW = [("Appointment", "A donor books a time to give blood"), ("Screening", "Staff check that the donor is fit to donate"),
        ("Donation", "The donation is linked to the donor"), ("Testing", "The lab tests the blood for safety"),
        ("Stock", "Safe blood is stored by group and expiry date"), ("Request", "A hospital asks for blood and receives a match")]
def flow():
    L = "The journey of a blood donation in BloodFlow"
    p = Panel(860, 176, L).rect(.5, .5, 859, 175, 16, BG, LINE)
    p.add('<path d="M42 46H737" stroke="#5A3340" stroke-width="2"/>')
    for i, (t, d) in enumerate(FLOW):
        x = 42 + i * 139; node(p, x, 46, i + 1, RED)
        p.text(x - 13, 88, t, 15.5, "bold"); p.para(x - 13, 111, d, 122, 13.5, lead=1.42)
    p.save("bloodflow.svg")
    p = Panel(380, 516, L).rect(.5, .5, 379, 515, 16, BG, LINE).add('<path d="M34 38V438" stroke="#5A3340" stroke-width="2"/>')
    for i, (t, d) in enumerate(FLOW):
        y = 38 + i * 80; node(p, 34, y, i + 1, RED)
        p.text(62, y + 6, t, 17, "bold"); p.para(62, y + 30, d, 296, 15, lead=1.4)
    p.save("bloodflow-phone.svg")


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


# ---- Contact cards (each one is a separate, clickable image) ---------------------------
EMAIL = "saisuhaskampli@gmail.com"
def contact():
    envelope = f'<g transform="translate(35 39)" fill="none" stroke="{AMBER}" stroke-width="2.600" stroke-linejoin="round" stroke-linecap="round"><rect x="1" y="3" width="32" height="24" rx="4"/><path d="M2 6l15 12L32 6"/></g>'
    for name, col, title, sub in (("linkedin", BLUE, "Message me on LinkedIn", "linkedin.com/in/saisuhas-y"), ("email", AMBER, "Send me an email", EMAIL)):
        p = Panel(412, 108, f"{title}: {sub}").rect(0, 0, 412, 108, 16, col).rect(22, 24, 60, 60, 14, INK)
        if name == "linkedin": p.text(52, 65, "in", 32, "bold", BLUE, "middle")
        else: p.add(envelope)
        p.text(100, 51, title, 19, "bold", "#0C1222").text(100, 76, sub, 15, fill="#1C2540")
        p.add('<path d="M368 54h20m-8-8l8 8-8 8" fill="none" stroke="#0C1222" stroke-width="2.800" stroke-linecap="round" stroke-linejoin="round"/>')
        p.save(f"contact-{name}.svg")


def buttons():
    for f, label, fill, ink, stroke in (("linkedin", "Connect on LinkedIn", AMBER, "#1D1503", None), ("email", "Send me an email", BG, TEXT, LINE)):
        w = round(width(label, 15, "bold")) + 44
        Panel(w, 44, label).rect(.5, .5, w - 1, 43, 10, fill, stroke).text(w / 2, 27.3, label, 15, "bold", ink, "middle").save(f"button-{f}.svg")


if __name__ == "__main__":
    fetch()
    for build in (banner, experience, stack, java, projects, flow, repos, path, contact, buttons): build()

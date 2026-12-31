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
       "si_springboot.svg": "https://cdn.simpleicons.org/springboot",
       "si_mysql.svg": "https://cdn.simpleicons.org/mysql"}
for n in "csharp dotnetcore react typescript tailwindcss java spring hibernate maven".split():
    SRC[n + ".svg"] = f"{DEV}{n}/{n}-original.svg"
STYLES = {"display": ("archivo.ttf", dict(wght=800, wdth=118)), "bold": ("archivo.ttf", dict(wght=700, wdth=104)),
          "body": ("archivo.ttf", dict(wght=440, wdth=100))}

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
INFO = [("Experience", "Frontend and backend for POS, CRM and HRMS", AMBER, "#3A2C16",
         '<rect x="2" y="7" width="20" height="14" rx="2.500"/><path d="M8 7V4.500A1.500 1.500 0 0 1 9.500 3h5A1.500 1.500 0 0 1 16 4.500V7M2 13h20"/>'),
        ("Skills", "C#, .NET 10, MySQL, React, TypeScript and Tailwind CSS", BLUE, "#1B2C50",
         '<path d="M12 3l10 5-10 5L2 8zM2 12.500l10 5 10-5M2 17l10 5 10-5"/>'),
        ("Personal learning", "Backend development with Java and Spring Boot", MINT, "#163B37",
         '<path d="M8 7l-6 5 6 5M16 7l6 5-6 5M13.500 4l-3 16"/>')]
TAG = "Building frontend and backend features for business applications with .NET and React."
NAME = "SAI SUHAS Y"
def info(p, x, y, w, h, item):
    title, body, col, tint, icon = item
    p.rect(x + 5, y + 7, w, h, 14, "#7A4B00", extra='fill-opacity=".35"').rect(x, y, w, h, 14, "#111930")
    p.rect(x + 16, y + h / 2 - 22, 44, 44, 11, tint)
    p.add(f'<g transform="translate({x+26} {y+h/2-12})" fill="none" stroke="{col}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round">{icon}</g>')
    p.text(x + 74, y + h / 2 - 15, title, 16, "bold")
    end = p.para(x + 74, y + h / 2 + 6, body, w - 88, 13.5, fill="#C3CADC", lead=1.4)
    assert end <= y + h - 8, f"banner card text too long: {title}"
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
 ("POS", AMBER, "#3A2C16", "Point of sale", "Restaurant billing, orders and daily operations."),
 ("CRM", BLUE, "#1B2C50", "Customer relationships", "Customer relationships and sales workflows."),
 ("HRMS", MINT, "#163B37", "Human resources", "Employee records, attendance and leave.")]
def product(p, x, y, w, h, item):
    k, col, tint, sub, desc = item
    p.rect(x, y, w, h, 14, CARD, LINE).rect(x + 20, y + 20, 48, 48, 12, tint)
    p.add(f'<g transform="translate({x+30} {y+30})" fill="none" stroke="{col}" stroke-width="2.200" stroke-linejoin="round" stroke-linecap="round">{ICON[k]}</g>')
    p.text(x + 82, y + 41, f"INNTRYX {k}", 17, "bold").text(x + 82, y + 62, sub, 13.5, fill=col)
    p.para(x + 20, y + 102, desc, w - 40, 15)
def experience():
    L = "INNTRYX POS, CRM and HRMS: the three products I work on"
    p = Panel(860, 146, L)
    for i, it in enumerate(PRODUCTS): product(p, .5 + i * 291, .5, 277, 145, it)
    p.save("products.svg")
    p = Panel(380, 400, L)
    for i, it in enumerate(PRODUCTS): product(p, .5, .5 + i * 136, 379, 124, it)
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
def chips(p, x, y, items):
    for c in items:
        w = width(c, 13, "bold") + 24
        p.rect(round(x, 1), y, round(w, 1), 28, 14, SOFT).text(x + 12, y + 18.800, c, 13, "bold", "#DCE2F0"); x += w + 8
def java():
    L = "Personal Java backend technologies"
    p = Panel(860, 180, L).rect(.5, .5, 859, 179, 16, BG, LINE)
    for i, (ic, n) in enumerate(JAVA): tile(p, 24 + i * 164.500, 24, 154, 89, ic, n)
    chips(p, 24, 130, JAVA_MORE); p.save("java.svg")
    p = Panel(380, 268, L).rect(.5, .5, 379, 267, 16, BG, LINE)
    for i, (ic, n) in enumerate(JAVA): tile(p, 18 + i % 3 * 118, 20 + i // 3 * 100, 108, 90, ic, n)
    chips(p, 18, 222, JAVA_MORE); p.save("java-phone.svg")


# ---- Personal project ---------------------------------------------------------------
INK, CREAM, RED = "#111930", "#F6F2E9", "#FF7F6E"
BLOOD = "A blood bank management platform I'm building in my own time. It's still in progress."
def drop(p, x, y, k):
    p.add(f'<g transform="translate({x} {y}) scale({k})"><path d="M44 0C68 36 88 58 88 82a44 44 0 0 1-88 0C0 58 20 36 44 0Z" fill="{CREAM}"/>'
          f'<path d="M12 84h16l8-20 13 38 9-18h18" fill="none" stroke="#D9402E" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/></g>')
def project():
    L = "BloodFlow, a private personal project"
    p = Panel(860, 150, L)
    p.add('<clipPath id="f"><rect x=".5" y=".5" width="859" height="149" rx="16"/></clipPath><g clip-path="url(#f)">')
    p.rect(0, 0, 860, 150, 0, BG).rect(0, 0, 200, 150, 0, RED).add("</g>"); drop(p, 64, 24, .82)
    p.rect(.5, .5, 859, 149, 16, "none", LINE)
    p.text(228, 50, "BloodFlow", 23, "bold").text(228, 75, "Private personal project", 14, "bold", "#FFA99C"); p.para(228, 106, BLOOD, 600, 15.5)
    p.save("bloodflow.svg")
    p = Panel(380, 268, L)
    p.add('<clipPath id="f"><rect x=".5" y=".5" width="379" height="267" rx="16"/></clipPath><g clip-path="url(#f)">')
    p.rect(0, 0, 380, 268, 0, BG).rect(0, 0, 380, 118, 0, RED).add("</g>"); drop(p, 157, 14, .74)
    p.rect(.5, .5, 379, 267, 16, "none", LINE)
    p.text(20, 154, "BloodFlow", 21, "bold").text(20, 178, "Private personal project", 14, "bold", "#FFA99C"); p.para(20, 206, BLOOD, 340, 15.5)
    p.save("bloodflow-phone.svg")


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
    for build in (banner, experience, stack, java, project, contact, buttons): build()

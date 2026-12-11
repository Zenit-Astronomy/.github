#!/usr/bin/env python3
"""Draws the profile page's pictures: the header and the link cards.

Every text is turned into outlines, so a picture looks the same in each
browser and needs no web font. The colours and fonts follow
zenit-astronomy.com: night #231910, card #1C1410, gold #D8A500, Inter for
text and Barlow Condensed for headings.

Needs: pip install fonttools uharfbuzz
Run:   python3 tools/draw.py --fonts DIR
DIR holds Inter-Regular.ttf, Inter-SemiBold.ttf and
BarlowCondensed-SemiBold.ttf (both families are under the SIL Open Font
License). The pictures are written to profile/assets/.
"""

import argparse
import random
import re
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "profile" / "assets"
LOGO = Path(__file__).resolve().parent / "logo.svg"

NIGHT = "#231910"
CARD = "#1C1410"
GOLD = "#D8A500"
WHITE = "#FFFFFF"
DIM = "rgba(255,255,255,0.64)"
EDGE = "rgba(255,255,255,0.12)"
SPACE = 4  # clear margin around each card


def num(value):
    """Short number text for path data: two decimals at most."""
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


class Type:
    """One font file: shapes a line of text and gives its outline."""

    def __init__(self, path):
        self.file = TTFont(path)
        self.shapes = self.file.getGlyphSet()
        self.names = self.file.getGlyphOrder()
        self.em = self.file["head"].unitsPerEm
        self.caps = self.file["OS/2"].sCapHeight
        self.shaper = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))

    def lay(self, text, size, spacing=0.0):
        """Glyph names with their x/y offsets in px, and the line's width."""
        line = hb.Buffer()
        line.add_str(text)
        line.guess_segment_properties()
        hb.shape(self.shaper, line, {"kern": True, "liga": True})
        k = size / self.em
        glyphs, pen_x = [], 0.0
        for info, step in zip(line.glyph_infos, line.glyph_positions):
            glyphs.append((self.names[info.codepoint],
                           pen_x + step.x_offset * k, step.y_offset * k))
            pen_x += step.x_advance * k + spacing
        return glyphs, (pen_x - spacing if glyphs else 0.0)

    def width(self, text, size, spacing=0.0):
        return self.lay(text, size, spacing)[1]

    def cap_height(self, size):
        return self.caps * size / self.em

    def path(self, text, size, x, baseline, fill, align="left", spacing=0.0):
        """A <path> drawing the text; x is its left, centre or right."""
        glyphs, wide = self.lay(text, size, spacing)
        x -= {"left": 0.0, "centre": wide / 2, "right": wide}[align]
        k = size / self.em
        out = SVGPathPen(self.shapes, ntos=num)
        for name, gx, gy in glyphs:
            self.shapes[name].draw(
                TransformPen(out, (k, 0, 0, -k, x + gx, baseline - gy)))
        return f'<path fill="{fill}" d="{out.getCommands()}"/>'


# Line icons on a 24 px grid, drawn for this page.
ICONS = {
    "bug": (
        '<ellipse cx="12" cy="14.5" rx="5" ry="6"/>'
        '<path d="M9 9a3 3 0 0 1 6 0M12 9.5V20.5M7 13H3.5M7 17l-3 2'
        'M7.6 10.2 5 7.5M17 13h3.5M17 17l3 2M16.4 10.2 19 7.5"/>'),
    "help": (
        '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3.8"/>'
        '<path d="M14.7 9.3l3.6-3.6M9.3 9.3 5.7 5.7M9.3 14.7l-3.6 3.6'
        'M14.7 14.7l3.6 3.6"/>'),
    "chat": (
        '<path d="M5.5 4.5h13a2.5 2.5 0 0 1 2.5 2.5v7.5a2.5 2.5 0 0 1-2.5 '
        '2.5H12l-5 4v-4H5.5A2.5 2.5 0 0 1 3 14.5V7a2.5 2.5 0 0 1 2.5-2.5z"/>'
        '<g stroke="none" fill="currentColor"><circle cx="8" cy="10.8" r="1.2"/>'
        '<circle cx="12" cy="10.8" r="1.2"/><circle cx="16" cy="10.8" r="1.2"/></g>'),
    "download": (
        '<path d="M12 3.5v11.5M7.5 10.5 12 15l4.5-4.5M4 15.5v3A1.5 1.5 0 0 0 '
        '5.5 20h13a1.5 1.5 0 0 0 1.5-1.5v-3"/>'),
    "star": (
        '<path stroke="none" fill="currentColor" d="M12 2.5 13.5 10.5 21.5 12 '
        '13.5 13.5 12 21.5 10.5 13.5 2.5 12 10.5 10.5z"/>'),
    "mail": (
        '<rect x="3" y="5" width="18" height="14" rx="2.5"/>'
        '<path d="M3.8 6.8 12 13l8.2-6.2"/>'),
}


def icon(name, x, y, size, colour):
    k = size / 24
    return (f'<g transform="translate({num(x)} {num(y)}) scale({num(k)})" '
            f'fill="none" stroke="{colour}" color="{colour}" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</g>')


def logo(x, y, width, tag):
    """The website's logo, placed at x/y with the given width."""
    source = LOGO.read_text()
    inner = re.search(r"<svg[^>]*>(.*)</svg>", source, re.S).group(1)
    inner = re.sub(r'id="([^"]+)"', lambda m: f'id="{tag}{m.group(1)}"', inner)
    inner = re.sub(r"url\(#([^)]+)\)", lambda m: f"url(#{tag}{m.group(1)})", inner)
    inner = re.sub(r">\s+<", "><", inner).strip()
    height = width * 975 / 2003
    return (f'<svg x="{num(x)}" y="{num(y)}" width="{num(width)}" '
            f'height="{num(height)}" viewBox="0 0 2003 975" fill="none">'
            f'{inner}</svg>')


def sky(width, height, count, seed, keep_clear=()):
    """Faint stars and a warm glow along the bottom edge."""
    dice = random.Random(seed)
    dots = []
    for _ in range(count):
        x, y = dice.uniform(8, width - 8), dice.uniform(8, height - 8)
        quiet = any(l <= x <= r and t <= y <= b for l, t, r, b in keep_clear)
        r = dice.choice((0.7, 0.9, 1.1, 1.4, 1.8))
        alpha = dice.uniform(0.12, 0.3 if quiet else 0.7)
        dots.append(f'<circle cx="{num(x)}" cy="{num(y)}" r="{r}" '
                    f'fill="#FFF3DA" fill-opacity="{num(alpha)}"/>')
    return (
        f'<defs><radialGradient id="glow" cx="50%" cy="100%" r="70%">'
        f'<stop offset="0" stop-color="{GOLD}" stop-opacity="0.22"/>'
        f'<stop offset="1" stop-color="{GOLD}" stop-opacity="0"/>'
        f'</radialGradient><clipPath id="frame"><rect width="{width}" '
        f'height="{height}" rx="28"/></clipPath></defs>'
        f'<rect width="{width}" height="{height}" rx="28" fill="{NIGHT}"/>'
        f'<g clip-path="url(#frame)"><rect width="{width}" height="{height}" '
        f'fill="url(#glow)"/>{"".join(dots)}</g>')


def picture(width, height, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{num(width)}" '
            f'height="{num(height)}" viewBox="0 0 {num(width)} {num(height)}" '
            f'role="img" aria-label="{title}"><title>{title}</title>'
            f'{body}</svg>\n')


def header(fonts):
    """The header: the logo beside the tagline."""
    w, h = 1600, 380
    head = fonts["heading"]
    size, step = 80, 84  # the tagline's two lines, centred top to bottom
    first = (h - head.cap_height(size) - step) / 2 + head.cap_height(size)
    body = sky(w, h, 120, 11, keep_clear=((40, 30, 1560, 350),))
    body += logo(64, (h - 580 * 975 / 2003) / 2, 580, "b")
    body += f'<rect x="720" y="88" width="2" height="204" fill="{EDGE}"/>'
    body += head.path("PRECISION TOOLS FOR", size, 782, first, WHITE, spacing=2)
    body += head.path("PEOPLE WHO LOOK UP.", size, 782, first + step, WHITE,
                      spacing=2)
    return picture(w, h, "Zenit Astronomy. Precision tools for people who "
                   "look up.", body)


def header_phone(fonts):
    """The header on a phone: the logo above the tagline, larger type."""
    w, h, mark, top = 800, 470, 480, 34  # mark: the logo's width
    head = fonts["heading"]
    size, step = 68, 74
    first = top + mark * 975 / 2003 + 40 + head.cap_height(size)
    body = sky(w, h, 60, 5, keep_clear=((30, 20, 770, 450),))
    body += logo((w - mark) / 2, top, mark, "p")
    body += head.path("PRECISION TOOLS FOR", size, w / 2, first, WHITE,
                      "centre", 2)
    body += head.path("PEOPLE WHO LOOK UP.", size, w / 2, first + step, WHITE,
                      "centre", 2)
    return picture(w, h, "Zenit Astronomy. Precision tools for people who "
                   "look up.", body)


def card(fonts, title, line, glyph):
    """A link card like the website's: night card, gold mark, arrow.

    A clear margin of SPACE px around it keeps the gaps between cards
    the same across and down, however the row wraps.
    """
    w, h = 396, 112
    strong, plain = fonts["label"], fonts["text"]
    room = w - 92 - 46
    for words, face, size in ((title, strong, 19), (line, plain, 14.5)):
        if face.width(words, size) > room:
            raise SystemExit(f"card text too long: {words!r}")
    body = (f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="16" '
            f'fill="{CARD}" stroke="{EDGE}"/>'
            f'<rect x="20" y="30" width="52" height="52" rx="14" fill="{GOLD}" '
            f'fill-opacity="0.14"/>')
    body += icon(glyph, 33, 43, 26, GOLD)
    body += strong.path(title, 19, 92, 50, WHITE)
    body += plain.path(line, 14.5, 92, 76, DIM)
    body += (f'<path d="M{w - 38} 47l9 9-9 9" fill="none" stroke="{GOLD}" '
             f'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>')
    return picture(w + 2 * SPACE, h + 2 * SPACE, f"{title}: {line}",
                   f'<g transform="translate({SPACE} {SPACE})">{body}</g>')


CARDS = (
    ("card-bug.svg", "Report a bug", "Search or open an issue", "bug"),
    ("card-support.svg", "Get support", "Manuals, downloads and help", "help"),
    ("card-discord.svg", "Discord", "Questions, tips and news", "chat"),
    ("card-firmware.svg", "Firmware", "Every published release", "download"),
    ("card-product.svg", "Zenit Align Mini", "Polar alignment in one push", "star"),
    ("card-email.svg", "Email us", "support@zenit-astronomy.com", "mail"),
)


def main():
    ask = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ask.add_argument("--fonts", required=True, type=Path,
                     help="folder with the Inter and Barlow Condensed files")
    fonts_dir = ask.parse_args().fonts
    fonts = {
        "text": Type(fonts_dir / "Inter-Regular.ttf"),
        "label": Type(fonts_dir / "Inter-SemiBold.ttf"),
        "heading": Type(fonts_dir / "BarlowCondensed-SemiBold.ttf"),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    pictures = {"header.svg": header(fonts),
                "header-phone.svg": header_phone(fonts)}
    for name, title, line, glyph in CARDS:
        pictures[name] = card(fonts, title, line, glyph)
    for name, svg in pictures.items():
        (OUT / name).write_text(svg)
        print(f"{name:22} {len(svg) / 1024:6.1f} KiB")


if __name__ == "__main__":
    main()

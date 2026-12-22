# -*- coding: utf-8 -*-
"""Builds assets/header.svg: a wanted poster and a terminal that types, in one self-contained animated SVG.

Fonts (subsets of Archivo Flex, Archivo and Spline Sans Mono) and the portrait are embedded as data URIs,
so the picture looks the same for every visitor. The animation is SMIL: it runs inside an <img> on GitHub.

    python tools/gen_header.py
"""
import base64
import html
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "tools", "fonts")
OUT = os.path.join(ROOT, "assets", "header.svg")

W, H = 1280, 440
LOOP = 18.0                      # seconds, one full cycle
CHAR_MS = 0.055                  # typing speed
MINT, INK, SOFT, DIM = "#43E6B5", "#E6EDF3", "#9DA7B3", "#6E7681"

LINES = [
    ("cmd", "whoami"),
    ("out", "Nass Barbossa. I build AI agents and the data they run on."),
    ("cmd", "cat bounty.txt"),
    ("out", "13,822 One Piece cards \u00b7 4 languages \u00b7 served from the edge"),
    ("cmd", "ls ships/"),
    ("out", "bountypedia \u00b7 bounty-skill \u00b7 quorum \u00b7 content-machine"),
    ("cmd", "run tests"),
    ("out", "971 passed \u00b7 windows \u00b7 macos \u00b7 linux \u00b7 python 3.8+"),
]


def data_uri(name, mime):
    with open(os.path.join(SRC, name), "rb") as f:
        return "data:%s;base64,%s" % (mime, base64.b64encode(f.read()).decode("ascii"))


def kt(t):
    return "%.4f" % (t / LOOP)


def main():
    af, sm, ar = (data_uri(n, "font/woff2") for n in ("af.woff2", "sm.woff2", "ar.woff2"))
    portrait = "data:image/jpeg;base64," + base64.b64encode(open(os.path.join(ROOT, "tools", "portrait.jpg"), "rb").read()).decode("ascii")

    # terminal geometry
    tx, ty, tw, th = 470, 52, 760, 336
    lx, ly0, lh, fs = tx + 26, ty + 74, 31, 17
    cw = fs * 0.6                                   # Spline Sans Mono advance

    clips, texts = [], []
    t = 0.6
    reset = LOOP - 1.4
    for i, (kind, s) in enumerate(LINES):
        y = ly0 + i * lh
        cid = "c%d" % i
        if kind == "cmd":
            prefix = 2                               # "$ "
            full = (len(s) + prefix) * cw
            times, widths = [0.0], [0.0]
            times.append(t); widths.append(prefix * cw)
            for k in range(1, len(s) + 1):
                times.append(t + k * CHAR_MS); widths.append((prefix + k) * cw)
            times.append(reset); widths.append(0.0)
            t = t + len(s) * CHAR_MS + 0.35
            body = '<tspan fill="%s">$</tspan> <tspan fill="%s">%s</tspan>' % (MINT, INK, html.escape(s))
        else:
            full = len(s) * cw + 10
            times, widths = [0.0, t, reset], [0.0, full, 0.0]
            t = t + 0.55
            body = '<tspan fill="%s">%s</tspan>' % (SOFT if i < 7 else MINT, html.escape(s))
        values = ";".join("%.1f" % w for w in widths)
        keys = ";".join(kt(x) for x in times)
        clips.append('<clipPath id="%s"><rect x="%d" y="%d" width="0" height="%d">'
                     '<animate attributeName="width" dur="%ss" repeatCount="indefinite" calcMode="discrete" '
                     'values="%s" keyTimes="%s"/></rect></clipPath>' % (cid, lx - 2, y - fs - 4, lh, LOOP, values, keys))
        texts.append('<text x="%d" y="%d" clip-path="url(#%s)" class="mono">%s</text>' % (lx, y, cid, body))

    # final prompt with a blinking caret, shown once the last line is printed
    y = ly0 + len(LINES) * lh
    show = t
    clips.append('<clipPath id="cf"><rect x="%d" y="%d" width="0" height="%d"><animate attributeName="width" '
                 'dur="%ss" repeatCount="indefinite" calcMode="discrete" values="0;200;0" keyTimes="0;%s;%s"/>'
                 '</rect></clipPath>' % (lx - 2, y - fs - 4, lh, LOOP, kt(show), kt(reset)))
    texts.append('<g clip-path="url(#cf)"><text x="%d" y="%d" class="mono"><tspan fill="%s">$</tspan></text>'
                 '<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="%s"><animate attributeName="opacity" '
                 'values="1;1;0;0" keyTimes="0;0.5;0.5;1" dur="1.05s" repeatCount="indefinite"/></rect></g>'
                 % (lx, y, MINT, lx + 2 * cw, y - fs + 2, cw, fs + 3, MINT))

    # the poster
    px, py, pw, ph = 70, 22, 340, 396
    poster = """
<g transform="translate(%d %d)">
  <g>
    <animateTransform attributeName="transform" type="rotate" values="-3.2 170 0;-1.6 170 0;-3.2 170 0" dur="7s" repeatCount="indefinite"/>
    <rect x="6" y="10" width="%d" height="%d" rx="6" fill="#000" opacity=".45" filter="url(#blur)"/>
    <rect width="%d" height="%d" rx="6" fill="url(#paper)"/>
    <rect x="12" y="12" width="%d" height="%d" rx="3" fill="none" stroke="#7A5C34" stroke-width="2" opacity=".55"/>
    <text x="%d" y="84" class="poster" font-size="80" text-anchor="middle" fill="#3A2715">WANTED</text>
    <rect x="73" y="98" width="194" height="194" fill="#3A2715"/>
    <image x="75" y="100" width="190" height="190" href="%s" preserveAspectRatio="xMidYMid slice"/>
    <text x="%d" y="334" class="poster" font-size="40" text-anchor="middle" fill="#3A2715">NASS BARBOSSA</text>
    <text x="%d" y="354" class="mono" font-size="12" text-anchor="middle" fill="#7A5C34" letter-spacing="3">BOUNTY</text>
    <text x="%d" y="379" class="poster" font-size="28" text-anchor="middle" fill="#B4471F">13,822 CARDS</text>
  </g>
</g>""" % (px, py, pw, ph, pw, ph, pw - 24, ph - 24, pw // 2, portrait, pw // 2, pw // 2, pw // 2)

    waves = []
    for k, (op, yy, amp, dur) in enumerate(((0.10, 400, 7, 9), (0.06, 416, 9, 13))):
        d = "M-200 %d " % yy + " ".join("q 40 %d 80 0 t 80 0" % (-amp) for _ in range(22))
        waves.append('<path d="%s" fill="none" stroke="%s" stroke-width="2" opacity="%s">'
                     '<animateTransform attributeName="transform" type="translate" values="0 0;-160 0" dur="%ss" '
                     'repeatCount="indefinite"/></path>' % (d, MINT, op, dur))

    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" role="img" aria-labelledby="t">
<title id="t">Nass Barbossa: a wanted poster with a bounty of 13,822 cards, next to a terminal that types: I build AI agents and the data they run on.</title>
<defs>
<style>
@font-face{font-family:"AF";src:url(%s) format("woff2");font-weight:100 900;font-stretch:62%% 125%%}
@font-face{font-family:"SM";src:url(%s) format("woff2");font-weight:500}
@font-face{font-family:"AR";src:url(%s) format("woff2");font-weight:800}
.poster{font-family:"AF",Impact,sans-serif;font-weight:900;font-stretch:70%%}
.mono{font-family:"SM",ui-monospace,Menlo,Consolas,monospace;font-weight:500;font-size:%dpx}
.ttl{font-family:"SM",ui-monospace,monospace;font-size:13px;fill:%s}
</style>
<radialGradient id="glow" cx="72%%" cy="50%%" r="55%%"><stop offset="0" stop-color="%s" stop-opacity=".18"/><stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient>
<linearGradient id="paper" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F3E6C6"/><stop offset=".55" stop-color="#E9D7AE"/><stop offset="1" stop-color="#D9C08E"/></linearGradient>
<filter id="blur" x="-20%%" y="-20%%" width="140%%" height="140%%"><feGaussianBlur stdDeviation="9"/></filter>
%s
</defs>
<rect width="%d" height="%d" rx="18" fill="#0D1117"/>
<rect width="%d" height="%d" rx="18" fill="url(#glow)"/>
%s
%s
<g>
  <rect x="%d" y="%d" width="%d" height="%d" rx="12" fill="#161B22" stroke="#30363D"/>
  <path d="M%d %d h%d" stroke="#30363D"/>
  <circle cx="%d" cy="%d" r="6" fill="#30363D"/><circle cx="%d" cy="%d" r="6" fill="#30363D"/><circle cx="%d" cy="%d" r="6" fill="#30363D"/>
  <text x="%d" y="%d" class="ttl" text-anchor="middle">barbossa@bounty: ~</text>
  %s
</g>
</svg>
""" % (W, H, W, H, af, sm, ar, fs, DIM, MINT, MINT, "\n".join(clips), W, H, W, H, "\n".join(waves), poster,
       tx, ty, tw, th, tx, ty + 38, tw, tx + 22, ty + 19, tx + 42, ty + 19, tx + 62, ty + 19,
       tx + tw // 2, ty + 24, "\n  ".join(texts))
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(svg)
    print("header.svg %d KB, loop %.1fs, typing ends at %.1fs" % (os.path.getsize(OUT) // 1024, LOOP, t))


if __name__ == "__main__":
    main()

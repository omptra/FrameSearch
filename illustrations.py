"""Deterministic synthetic catalogue illustrations, separate from product photos."""
from functools import lru_cache
import cairosvg
from catalogue import PALETTE

COLORS = dict(black="#212121", brown="#693c24", gold="#bc863e", green="#1b5148",
              grey="#667079", blue="#3383be", pink="#e48194", silver="#859598", red="#922233")
COLORS = {**PALETTE, **COLORS}
LENSES = {
    "octagonal": '<path d="M40 120L100 64H202L260 118V189L201 243H96L40 188Z"/>',
    "geometric": '<path d="M23 106L136 54L260 114L232 216L110 242L47 190Z"/>',
    "butterfly": '<path d="M24 68 Q150 20 258 125 Q272 263 103 240 Q22 212 24 68Z"/>',
    "browline": '<path d="M34 102 Q138 42 258 99 Q269 227 154 236 Q32 238 34 102Z"/>',
    "round": '<circle cx="157" cy="153" r="103"/>',
    "oval": '<ellipse cx="147" cy="155" rx="112" ry="78"/>',
    "square": '<rect x="45" y="54" width="215" height="196" rx="20"/>',
    "rectangle": '<rect x="34" y="81" width="226" height="144" rx="24"/>',
    "rounded_square": '<rect x="40" y="62" width="220" height="184" rx="57"/>',
    "hexagonal": '<path d="M35 140 L92 62 H210 L260 135 L217 234 H84 Z"/>',
    "cat_eye": '<path d="M21 54 Q155 63 260 111 Q257 241 154 237 Q51 240 21 54Z"/>',
    "aviator": '<path d="M259 104 Q270 195 143 252 C40 295 1 161 59 88 Q95 47 230 75 Q255 80 259 104Z"/>',
}


@lru_cache(maxsize=64)
def render(shape: str, color: str, accent: str, rim: str, material: str,
           shade: str, transparency: str, thickness="", height_pct=100, finish="") -> bytes:
    ink = "#ae774c" if color == "brown" and shade == "light" else COLORS[color]
    if thickness and shade:
        rgb = bytes.fromhex(COLORS[color][1:])
        ink = "#" + bytes(int(.72*c + (70 if shade == "light" else 0)) for c in rgb).hex()
    side = COLORS[accent] if accent else ink
    width = 5 if material in {"metal", "titanium"} else 15
    if thickness:
        width = {"slim":4, "regular":9, "bold":16}[thickness]
        if material in {"titanium","metal","steel"}:
            width *= .72
    alpha = {"opaque": 1, "translucent": .72, "transparent": .48}[transparency]
    lens = LENSES[shape]
    upper = "" if rim == "rimless" else f'<g clip-path="url(#rim)" stroke="{ink}" stroke-width="{width}" opacity="{alpha}">{lens}</g>'
    if finish in ("glossy","satin") and rim != "rimless":
        upper += f'<g clip-path="url(#rim)" stroke="white" stroke-width="1.3" opacity=".45" transform="translate(0 -1)">{lens}</g>'
    height = 145 if rim == "half_rim" else 310
    bridge = '<path d="M219 74 H341"/>' if shape == 'aviator' else ''
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="640" height="360" viewBox="-40 -25 640 360">
    <defs><linearGradient id="glass" x2="0.5" y2="1">
    <stop stop-color="#bdd6df" stop-opacity=".32"/><stop offset="0.5" stop-color="white" stop-opacity=".1"/>
    <stop offset="1" stop-color="#94b1c1" stop-opacity=".18"/></linearGradient>
    <clipPath id="rim"><rect width="290" height="{height}"/></clipPath>
    <g id="half" stroke-linejoin="round" stroke-linecap="round" fill="none">
    <path d="M36 114 L210 157 Q230 161 243 185" opacity=".54" stroke="{side}" stroke-width="7"/>
    <g fill="url(#glass)" stroke="#91a4a9" stroke-width="2">{lens}</g>
    {upper}
    <path d="M27 112 H60" stroke="{side}" stroke-width="12"/>
    <path d="M33 112 H40" stroke="#efdbb3" stroke-width="3"/>
    </g></defs>
    <g transform="translate(0 150) scale(1 {height_pct/100}) translate(0 -150)">
    <g stroke="{ink}" fill="none" stroke-width="{min(width,9)}">
    <path d="M252 124 Q280 98 308 124"/>{bridge}</g>
    <use href="#half"/><use href="#half" transform="translate(560 0) scale(-1 1)"/>
    </g></svg>"""
    return cairosvg.svg2png(bytestring=svg.encode())


def illustration(p: dict) -> bytes:
    return render(p["shape"], p["primary_color"], p["secondary_color"], p["rim_type"],
                  p["material"], p["color_shade"], p["transparency"], p.get("thickness",""),
                  p.get("aspect_percent",100), p.get("finish",""))

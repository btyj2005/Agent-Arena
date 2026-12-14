"""Original board pieces, shared by the map, player portraits and the title illustration."""
from base64 import b64encode
from functools import lru_cache

COLORS = ("#b69bff", "#58e3d1")


def svg_url(box: str, body: str) -> str:
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}">{body}</svg>'
    return "data:image/svg+xml;base64," + b64encode(svg.encode()).decode()


def motion_image(src: str, still: str | None, alt: str, css_class: str = "") -> str:
    """Choose static SVGs in the page, even when an embedded SVG ignores device preferences."""
    if not still:
        return f'<img class="{css_class}" src="{src}" alt="{alt}">'
    # Streamlit filters data URLs out of srcset. Only the visible alternative
    # participates in layout and the accessibility tree.
    return (f'<img class="{css_class} with-motion" src="{src}" alt="{alt}">'
            f'<img class="{css_class} without-motion" src="{still}" alt="{alt}">')


# Each piece occupies a 64-unit square. The lower rim and contact shadows give
# the pieces depth while keeping every square readable from directly above.
CORE = """
<ellipse cx="32" cy="53" rx="17" ry="5" fill="#171626"/>
<circle cx="32" cy="32" r="30" fill="url(#sun)"/>
<path d="M32 8 49 25 44 43 32 54 19 42 15 25Z" fill="#ffae32" stroke="#71432a" stroke-width="3"/>
<path d="M32 8 15 25 27 24Z" fill="#fff6ae"/>
<path d="M32 8 27 24 40 24Z" fill="#ffda4b"/>
<path d="M32 8 40 24 49 25Z" fill="#fff598"/>
<path d="M15 25 27 24 32 54 19 42Z" fill="#ff9a23"/>
<path d="M27 24 40 24 32 54Z" fill="#ffe55f"/>
<path d="M40 24 49 25 44 43 32 54Z" fill="#ed771a"/>
<path d="m47 7 1.6 5.4L54 14l-5.4 1.6L47 21l-1.6-5.4L40 14l5.4-1.6Z" fill="#fffadb"/>
<path d="M14 34v9m-4-4h8" stroke="#ffdf64" stroke-width="2" stroke-linecap="round"/>
"""

WALL = """
<rect x="4" y="10" width="56" height="52" rx="9" fill="#101327"/>
<path d="M6 16h52v31l-8 10H14L6 47Z" fill="#464e69" stroke="#252a43" stroke-width="2"/>
<path d="M6 14 14 5h36l8 9v27l-8 9H14l-8-9Z" fill="url(#steel)" stroke="#a3afc9" stroke-width="1.5"/>
<path d="M19 15h26l5 6v13l-5 6H19l-5-6V21Z" fill="#545f7d" stroke="#929fbd" stroke-width="2"/>
<path d="m23 22 18 11m0-11L23 33" stroke="#3d465f" stroke-width="4" stroke-linecap="round"/>
<path d="M15 8h32M9 16v22" fill="none" stroke="#c6d2ea" stroke-width="2" opacity=".65"/>
"""

HAZARD = """
<rect x="3" y="3" width="58" height="58" rx="9" fill="#46252c" stroke="#934238" stroke-width="2"/>
<path d="m10 18 6-9m7 5 4-5m10 5 4-5m6 5 4-5M13 55l5-7m5 7 4-5m10 5 4-5m6 5 6-9"
      stroke="#f48054" stroke-width="4" opacity=".65"/>
<path d="M29 15q3-5 6 0l15 26q3 5-4 5H18q-7 0-4-5Z" fill="#ff8957" stroke="#ffb693" stroke-width="2"/>
<path d="M32 23v10m0 6v.2" stroke="#5b241e" stroke-width="4.5" stroke-linecap="round"/>
"""

EXIT = """
<rect x="3" y="3" width="58" height="58" rx="9" fill="#124439"/>
<path d="M8 22V12q0-4 4-4h10m20 0h10q4 0 4 4v10m0 20v10q0 4-4 4H42m-20 0H12q-4 0-4-4V42"
      fill="none" stroke="#70f2a8" stroke-width="3" stroke-linecap="round"/>
<circle cx="32" cy="32" r="19" fill="#23795c"/>
<path d="M32 43V22m-10 9 10-10 10 10" stroke="#97ffbd" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
"""

PAINT = """
<defs>
  <linearGradient id="steel" x2=".2" y2="1">
    <stop stop-color="#909dbb"/><stop offset="1" stop-color="#667391"/>
  </linearGradient>
  <linearGradient id="deck" x2=".24" y2="1">
    <stop stop-color="#30364f"/><stop offset="1" stop-color="#23283f"/>
  </linearGradient>
  <radialGradient id="sun">
    <stop stop-color="#ffcd47" stop-opacity=".46"/><stop offset="1" stop-color="#ffcb35" stop-opacity="0"/>
  </radialGradient>
</defs>
"""


def robot(team: int) -> str:
    """Alpha's antenna and Beta's twin fins distinguish the silhouettes."""
    color = COLORS[team]
    shadow = ("#6845c7", "#128686")[team]
    light = ("#e7deff", "#c1fff9")[team]
    ears = (
        '<path d="M32 17V7" stroke="#cab9ff" stroke-width="3"/>'
        '<circle cx="32" cy="6" r="4" fill="#ffdb70" stroke="#6845c7" stroke-width="1.5"/>'
        if team == 0 else
        f'<path d="M10 22 15 4 27 14h10L49 4l5 18" fill="{color}" stroke="{shadow}" stroke-width="3" stroke-linejoin="round"/>'
    )
    shell = ('<rect x="8" y="13" width="48" height="33" rx="15"'
             if team == 0 else '<path d="M8 23 16 13H48l8 10v14l-8 9H16l-8-9Z"')
    eyes = (
        '<path d="M24 27v6m16-6v6" stroke-width="4.5"/>'
        if team == 0 else '<path d="m21 32 3-4 3 4m10 0 3-4 3 4" stroke-width="3.5"/>'
    )
    return f"""
    <ellipse class="shadow" cx="32" cy="57" rx="24" ry="5" fill="#0a0e1c" opacity=".8"/>
    <g class="bot">
    <g stroke="#10152e" stroke-width="2">
      <rect x="17" y="44" width="12" height="15" rx="5" fill="{shadow}"/>
      <rect x="35" y="44" width="12" height="15" rx="5" fill="{shadow}"/>
      <rect x="17" y="36" width="30" height="18" rx="7" fill="{color}"/>
      <rect x="8" y="38" width="10" height="14" rx="5" fill="{color}" transform="rotate(18 13 45)"/>
      <rect x="46" y="38" width="10" height="14" rx="5" fill="{color}" transform="rotate(-18 51 45)"/>
      <rect x="3" y="24" width="58" height="13" rx="5" fill="{shadow}"/>
    </g>
    {ears}
    {shell} fill="{shadow}" stroke="#141631" stroke-width="2.4" transform="translate(0 2)"/>
    {shell} fill="{color}" stroke="{light}" stroke-width="1.3"/>
    <path d="M19 16h20" stroke="{light}" stroke-width="2" stroke-linecap="round"/>
    <rect x="13" y="20" width="38" height="20" rx="10" fill="#111531" stroke="{shadow}" stroke-width="2"/>
    <path d="M18 26q3-4 11-4h10" fill="none" stroke="#434970" stroke-width="1.5"/>
    <g class="eyes" fill="none" stroke="{color}" stroke-linecap="round" stroke-linejoin="round">{eyes}</g>
    <path d="M30 34q2 2 4 0" stroke="{light}" fill="none" stroke-linecap="round" stroke-width="1.5"/>
    <rect x="28" y="48" width="8" height="3" rx="1.5" fill="#ffffff"/>
    </g>
    """


@lru_cache
def agent_avatar(team: int) -> str:
    return svg_url("0 0 64 64", robot(team))


PIECES = {"wall": WALL, "core": CORE, "hazard": HAZARD, "exit": EXIT}


@lru_cache
def piece_url(name: str) -> str:
    return svg_url("0 0 64 64", PAINT + PIECES[name])


@lru_cache
def scene(animated: bool = True) -> str:
    """A dimetric miniature of the game for the overview."""
    motion = """
    <style>
    @media (prefers-reduced-motion:no-preference) {
      .bot { animation:drift 2.9s ease-in-out infinite; }
      .shadow { animation:shade 2.9s ease-in-out infinite; }
      .eyes { transform-origin:32px 30px; animation:blink 4.4s ease infinite; }
      .beta .bot,.beta .shadow,.beta .eyes { animation-delay:-1.25s; }
      .star { animation:shine 2.6s ease-in-out infinite alternate; }
      .meteor { animation:shoot 5s ease-out infinite; }
      @keyframes drift { 50% { transform:translateY(-5px); } }
      @keyframes shade { 50% { opacity:.34; } }
      @keyframes blink { 46%,51% { transform:scaleY(1); } 48% { transform:scaleY(.12); } }
      @keyframes shine { from { opacity:.35; } to { opacity:1; } }
      @keyframes shoot {
        0%,84% { opacity:0; transform:translate(64px,-33px); }
        88% { opacity:.85; }
        99%,100% { opacity:0; transform:translate(-103px,54px); }
      }
    }
    </style>
    """ if animated else ""
    stars = "".join(
        f'<circle cx="{(i * 37) % 620}" cy="{(i * i * 41) % 444}" r="{.6 + i % 4 * .3}" opacity=".{i % 6 + 2}"/>'
        for i in range(90)
    )
    sky = f"""
    <defs>
      <linearGradient id="planet" x2=".5" y2="1">
        <stop stop-color="#bfa1ff"/><stop offset=".5" stop-color="#6345b5"/><stop offset="1" stop-color="#26204c"/>
      </linearGradient>
      <linearGradient id="rim" x2="1" y2="0">
        <stop stop-color="#6a51bd"/><stop offset=".5" stop-color="#32286f"/><stop offset="1" stop-color="#247884"/>
      </linearGradient>
    </defs>
    <g class="star" fill="#e2defe">{stars}</g>
    <path class="meteor" d="m155 80 62-32" opacity="0" stroke="#ece2ff" stroke-width="2.6" stroke-linecap="round"/>
    <g transform="translate(490 85) rotate(-20)">
      <circle r="56" fill="url(#planet)"/>
      <path d="M-56-15Q-140 17 0 17T56-15" fill="none" stroke="#9281ec" stroke-width="7"/>
      <path d="M-56-15Q-140 20 0 20T56-15" fill="none" stroke="#faafc9" stroke-width="2"/>
    </g>
    <path d="m66 136 90-47m-56 32 22-11M451 404l71-37" fill="none" stroke="#c1b7fc" opacity=".48" stroke-width="2"/>
    <path d="M49 246 311 105l264 141v25L311 413 49 271Z" fill="url(#rim)"/>
    <path d="m49 257 262 141 264-141" stroke="#a7a7ff" fill="none" stroke-width="2"/>
    <path d="m49 246 262-142 264 142-264 142Z" fill="#13172e" stroke="#8993df" stroke-width="3"/>
    """
    tiles = []
    pieces = []
    occupants = {(1, 3): CORE, (0, 2): WALL, (3, 3): WALL, (3, 1): CORE, (1, 0): WALL,
                 (2, 4): HAZARD, (4, 2): EXIT, (4, 4): CORE}
    for x in range(5):
        for y in range(5):
            cx, cy = 311 + (x - y) * 51, 246 + (x + y - 4) * 27.5
            tiles.append(f'<path d="M{cx} {cy-26}l48 26-48 26-48-26Z" fill="url(#deck)" stroke="#505a81"/>')
            occupant = occupants.get((x, y))
            if occupant:
                pieces.append(f'<g transform="translate({cx-30} {cy-47}) scale(.94)">{occupant}</g>')
    heroes = f"""
    <g transform="translate(135 95) rotate(-10 64 64) scale(2.05)">{robot(0)}</g>
    <g class="beta" transform="translate(251 170) rotate(8 64 64) scale(2)">{robot(1)}</g>
    <g transform="translate(454 130) scale(.7)">{CORE}</g>
    """
    return svg_url("0 0 620 444", motion + PAINT + sky + "".join(tiles + pieces) + heroes)

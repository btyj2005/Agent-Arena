"""Original SVG arena art and lightweight Streamlit presentation helpers."""
from base64 import b64encode
from html import escape

import streamlit as st

from game.engine import Snapshot, TILE_NAMES
from game.maps import CORE_COUNT, ArenaMap, Difficulty, Position

COLORS = ("#50e6ae", "#76b9ff")
TILE_COLORS = {"#": "#293f50", "~": "#322c29", "X": "#143f40", "S": "#182b39",
               ".": "#152532", "C": "#182b35"}
LEGEND = (
    '<div class="arena-legend"><span><b style="color:#ffd376">◆</b>Energy core</span>'
    '<span><b style="color:#f6a378">▧</b>Hazard</span><span><b style="color:#91a5b8">■</b>Wall</span>'
    '<span><b style="color:#58f3ca">◉</b>Extraction</span></div>'
)


def card(title: str, description: str) -> None:
    st.html(f'<div class="arena-card"><h3>{escape(title)}</h3><p>{escape(description)}</p></div>')


def _tile(x: int, y: int, tile: str, collected: bool) -> str:
    current = "." if collected else tile
    rect = f'<rect width="42" height="42" rx="6" fill="{TILE_COLORS[current]}"/>'
    marks = {
        "#": '<path d="M10 16h22v12H10z M10 22h22m-10-6v6m-6 0v6" stroke="#597082" fill="none" opacity=".65"/>',
        "~": '<path d="m10 29 8-17m1 17 8-17m1 17 8-17" stroke="#f6a378" stroke-width="2" opacity=".75"/>',
        "X": '<circle cx="21" cy="21" r="12" stroke="#58f3ca" fill="none" stroke-width="2"/>'
             '<circle cx="21" cy="21" r="4" fill="#58f3ca"/>',
        "S": '<path d="M15 21h12m-6-6v12" stroke="#7892a7" opacity=".6"/>',
        "C": '<path d="m21 9 10 12-10 12-10-12z" fill="#ffd376"/>'
             '<path d="m21 9 10 12H21z" fill="#fff1ba"/>',
        ".": '<circle cx="21" cy="21" r="1.25" fill="#395164"/>',
    }
    text = "collected tile" if collected else TILE_NAMES[tile]
    return (f'<g transform="translate({x * 46} {y * 46})"><title>{x}, {y}: {text}</title>'
            f'{rect}{marks[current]}</g>')


def _character(position: Position, color: str, team: int, previous: Position | None) -> str:
    x, y = (v * 46 + 21 for v in position)
    motion = ""
    moving = ""
    if previous is not None and previous != position:
        px, py = (v * 46 + 21 for v in previous)
        moving = ' class="moving"'
        motion = (
            '<style>@media(prefers-reduced-motion:no-preference){'
            '.moving{animation:travel .22s ease-out both}'
            f'@keyframes travel{{from{{transform:translate({px}px,{py}px)}}'
            f'to{{transform:translate({x}px,{y}px)}}}}'
            '}</style>'
        )
    head = ('<rect x="-11" y="-9" width="22" height="17" rx="4" fill="#152532"/>'
            if team == 0 else '<path d="m0-11 11 7v9l-11 7-11-7v-9z" fill="#152532"/>')
    return (f'{motion}<g{moving} transform="translate({x} {y})"><circle r="18" fill="{color}" '
            f'stroke="#0c1721" stroke-width="2.5"/>{head}'
            f'<path d="M-5 0h2m6 0h2" stroke="{color}" stroke-width="2.5" stroke-linecap="round"/></g>')


def _svg_url(view_box: str, content: str) -> str:
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view_box}">{content}</svg>'
    return "data:image/svg+xml;base64," + b64encode(svg.encode()).decode()


def agent_avatar(team: int) -> str:
    return _svg_url("0 0 42 42", _character((0, 0), COLORS[team], team, None))


def board(arena: ArenaMap, state: Snapshot, team: int, previous: Position | None = None,
          *, hero: bool = False, animate: bool = True) -> str:
    label = "Alpha" if team == 0 else "Beta"
    tiles = "".join(_tile(x, y, tile, (x, y) in state.collected)
                    for y, row in enumerate(arena.rows) for x, tile in enumerate(row))
    dots = _character(state.position, COLORS[team], team, previous if animate else None)
    if hero:
        dots += _character((4, 4), COLORS[1], 1, None)
        dots += '<path d="M21 67v46h46v93h138" stroke="#50e6ae" stroke-width="1.5" fill="none" stroke-dasharray="4 5" opacity=".55"/>'
    desc = f"{arena.name} spectator map. {label} at {state.position}. {len(state.collected)} of 3 cores collected."
    return f'<img src="{_svg_url("-2 -2 322 322", tiles + dots)}" alt="{escape(desc)}">'


def agent_panel(label: str, team: int, strategy: str, status: str, state: Snapshot,
                difficulty: Difficulty, map_image: str) -> None:
    energy = 100 * state.energy / difficulty.energy
    cores = len(state.collected)
    diamonds = "".join(f'<i class="{"is-filled" if index < cores else ""}"></i>' for index in range(CORE_COUNT))
    st.html(
        f'<article class="arena-competitor" style="--team:{COLORS[team]};--fill:{energy:.3f}%">'
        '<header class="arena-competitor-head">'
        f'<img src="{agent_avatar(team)}" alt=""><div><h3>{escape(label)}</h3>'
        f'<p>{escape(strategy)}</p></div></header>'
        f'<p class="arena-competitor-status" data-status="{state.status}">{escape(status)}</p>'
        '<dl class="arena-competitor-stats">'
        f'<div><dt>Cores</dt><dd>{cores} <small>/ {CORE_COUNT}</small></dd>'
        f'<div class="arena-core-pips" aria-hidden="true">{diamonds}</div></div>'
        f'<div><dt>Energy</dt><dd>{state.energy} <small>/ {difficulty.energy}</small></dd>'
        f'<div class="arena-energy-track" role="progressbar" aria-label="{escape(label)} energy reserve" '
        f'aria-valuenow="{state.energy}" aria-valuemin="0" aria-valuemax="{difficulty.energy}"><i></i></div></div>'
        f'<div><dt>Actions</dt><dd>{difficulty.actions - state.actions} <small>left</small></dd></div></dl>'
        f'<div class="arena-board">{map_image}</div></article>'
    )

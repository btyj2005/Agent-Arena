"""Spectator-only maps and player identity. Reading a board never advances a turn."""
from functools import lru_cache
from html import escape

import streamlit as st

from game.engine import Snapshot, Trace
from game.maps import ArenaMap, CORE_COUNT, Difficulty, HAZARD_COST
from views.art import COLORS, PAINT, PIECES, agent_avatar, motion_image, piece_url, robot, svg_url

TILES = {
    "C": ("core", "Energy core", "Collect all three. Picking one up costs 1 energy."),
    "#": ("wall", "Wall", "A solid barrier. Find another way around."),
    "~": ("hazard", "Hazard", f"Crossing this tile costs {HAZARD_COST} energy."),
    "X": ("exit", "Exit", "Reach this pad with all three cores, then extract."),
    "S": ("start", "Start", "Both agents begin here on separate maps."),
    ".": ("floor", "Open path", "Moving here costs 1 energy."),
}
LEGEND = '<div class="arena-legend">' + "".join(
    f'<span title="{tip}"><img src="{piece_url(name)}" alt="">{label}</span>'
    for name, label, tip in list(TILES.values())[:4]
) + "</div>"


def card(title: str, description: str) -> None:
    st.html(f'<div class="arena-card"><h3>{escape(title)}</h3><p>{escape(description)}</p></div>')


def _tile(arena: ArenaMap, point: tuple[int, int], state: Snapshot) -> str:
    return "." if point in state.collected else arena.at(point)


@lru_cache(maxsize=128)
def _terrain(arena: ArenaMap, collected: tuple) -> str:
    """Share the static playing surface across both agents until a core disappears."""
    pieces = "".join(f'<g id="{key}">{art}</g>' for key, art in PIECES.items())
    deck = """
    <g id="floor">
      <rect width="60" height="60" x="2" y="2" rx="8" fill="#393e59"/>
      <rect width="60" height="59" x="2" y="3" rx="8" fill="url(#deck)"/>
      <circle cx="32" cy="32" r="2.2" fill="#535b77"/>
    </g>
    <g id="start">
      <circle cx="32" cy="32" r="18" fill="none" stroke="#8991ac" stroke-width="2" stroke-dasharray="4 5"/>
      <path d="M32 23v18m-9-9h18" stroke="#8991ac" stroke-width="3"/>
    </g>
    """
    tiles = []
    for y, row in enumerate(arena.rows):
        for x, tile in enumerate(row):
            name = TILES["." if (x, y) in collected else tile][0]
            surface = "" if name == "floor" else '<use href="#floor"/>'
            tiles.append(f'<g transform="translate({x*64} {y*64})">{surface}<use href="#{name}"/></g>')
    return PAINT + f'<defs>{pieces}{deck}</defs>' + "".join(tiles)


def _actor(state: Snapshot, team: int, event: Trace | None) -> str:
    x, y = (coordinate * 64 for coordinate in state.position)
    cls, effect, shift = "", "", ""
    if event:
        if not event.result["ok"]:
            cls = "bump"
        elif event.tool == "move":
            dx, dy = (a * 64 - b for a, b in zip(event.before.position, (x, y)))
            shift = f'from{{transform:translate({dx}px,{dy}px)}}to{{transform:translate(0,0)}}'
            cls = "step"
        elif event.tool == "scan_environment":
            effect = f'<circle class="scan" cx="32" cy="32" r="23" stroke="{COLORS[team]}" stroke-width="2" fill="none"/>'
        elif event.tool in {"collect_resource", "extract"}:
            effect = '<g class="burst">' + "".join(
                f'<path d="M32 0v-10" stroke="#ffdf70" stroke-width="4" stroke-linecap="round" transform="rotate({angle} 32 32)"/>'
                for angle in range(0, 360, 45)
            ) + "</g>"
    return f"""
    <style>
      .scan,.burst {{ opacity:0; transform-origin:32px 32px; }}
      @media (prefers-reduced-motion:no-preference) {{
        .step {{ animation:walk .32s cubic-bezier(.2,.7,.3,1); }}
        .bump {{ animation:blocked .28s; }}
        .scan,.burst {{ animation:signal .62s ease-out; }}
        @keyframes walk {{{shift}}}
        @keyframes blocked {{25%{{transform:translateX(-6px)}}65%{{transform:translateX(5px)}}}}
        @keyframes signal {{from{{transform:scale(.45); opacity:1}}to{{transform:scale(3); opacity:0}}}}
      }}
    </style>
    <g transform="translate({x} {y})"><g class="{cls}">{robot(team)}</g>{effect}</g>"""


def board(arena: ArenaMap, state: Snapshot, team: int, events: list[Trace], *,
          animate: bool, trail: bool, vision: bool) -> str:
    size = 64 * arena.size
    contents = _terrain(arena, state.collected)
    if trail:
        route = [arena.start] + [e.after.position for e in events if e.before.position != e.after.position]
        coords = " ".join(f"{x*64+32},{y*64+32}" for x, y in route)
        contents += (f'<polyline points="{coords}" stroke="{COLORS[team]}" stroke-width="5" '
                     'stroke-dasharray="2 11" stroke-linecap="round" opacity=".85" fill="none"/>')
    visible = None
    if vision:
        # Use the latest observation available at this exact replay frame.
        scan = next((e.result for e in reversed(events) if "visible_tiles" in e.result), None)
        if scan is None:
            from game.engine import Mission
            scan = Mission(arena, Difficulty(state.energy, 1)).scan()
        visible = {tuple(entry["position"]) for entry in scan["visible_tiles"]}
    targets = []
    for y in range(arena.size):
        for x in range(arena.size):
            point = (x, y)
            name, label, tip = TILES[_tile(arena, point, state)]
            if visible is not None and point not in visible:
                contents += (f'<rect x="{x*64}" y="{y*64}" width="64" height="64" fill="#161929"/>'
                             f'<circle cx="{x*64+32}" cy="{y*64+32}" r="2" fill="#414562"/>')
                label, tip = "Out of view", "The agent cannot see this tile right now."
            if point == state.position:
                label = f'{"Alpha" if team == 0 else "Beta"} · {label}'
            # Only special tiles need keyboard stops. Tap or hover any tile to inspect it.
            focus = 0 if (name != "floor" and label != "Out of view") or point == state.position else -1
            kind = name if label != "Out of view" else "hidden"
            targets.append(f'<span tabindex="{focus}" data-tile="{kind}" aria-label="{label}. {tip}" '
                           f'data-tip="{label} · {tip}"></span>')
    event = events[-1] if events and animate else None
    box = f"0 0 {size} {size}"
    src = svg_url(box, contents + _actor(state, team, event))
    still = svg_url(box, contents + _actor(state, team, None)) if event else None
    image = motion_image(src, still, f"{arena.name} map. Agent at {state.position}.")
    return (
        f'<div class="arena-board">{image}'
        f'<div class="tile-inspector" style="--size:{arena.size}">{"".join(targets)}</div></div>'
    )


def agent_panel(label: str, team: int, identity: str, status: str, state: Snapshot,
                difficulty: Difficulty, map_image: str) -> None:
    energy = 100 * state.energy / difficulty.energy
    cores = len(state.collected)
    diamonds = "".join(f'<i class="{"filled" if n < cores else ""}"></i>' for n in range(CORE_COUNT))
    st.html(
        f'<article class="arena-competitor" style="--team:{COLORS[team]};--fill:{energy:.3f}%">'
        '<div class="competitor-head">'
        f'<img src="{agent_avatar(team)}" alt=""><h3>{escape(label)}</h3>'
        f'<span data-status="{state.status}">{escape(status)}</span></div>'
        f'<div class="model-name">{escape(identity)}</div>'
        '<div class="stats">'
        f'<div>Energy <strong>{state.energy}<small> / {difficulty.energy}</small></strong>'
        f'<div class="energy-track" role="progressbar" aria-label="{escape(label)} energy" '
        f'aria-valuenow="{state.energy}" aria-valuemin="0" aria-valuemax="{difficulty.energy}"><i></i></div></div>'
        f'<div>Cores <strong>{cores}<small> / {CORE_COUNT}</small></strong>'
        f'<div class="core-pips" aria-hidden="true">{diamonds}</div></div>'
        f'<div>Actions <strong>{state.actions}<small> / {difficulty.actions}</small></strong></div></div>'
        f'{map_image}</article>'
    )

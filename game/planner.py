"""Search used for map validation and the explicitly rule-based demo."""
from heapq import heappop, heappush
from itertools import count

from game.maps import DIRECTIONS, HAZARD_COST, ArenaMap, Difficulty, Position, neighbor

Command = tuple[str, dict[str, str]]


def find_route(
    arena: ArenaMap, limits: Difficulty, *, prefer_steps: bool = False
) -> list[Command] | None:
    """Find a legal route within both budgets, including collection and extraction."""
    serial = count()
    queue = []
    seen: dict[tuple[Position, frozenset[Position], int], int] = {}

    def add(position, collected, energy, route):
        steps = len(route)
        if energy >= limits.energy or steps >= limits.actions:
            return
        state = (position, collected, steps)
        if energy >= seen.get(state, limits.energy):
            return
        seen[state] = energy
        priority = (steps, 0) if prefer_steps else (energy, steps)
        heappush(queue, (priority, next(serial), position, collected, energy, route))

    add(arena.start, frozenset(), 0, [])
    while queue:
        _, _, position, collected, energy, route = heappop(queue)
        if position == arena.extraction and collected == arena.cores:
            return [*route, ("extract", {})]
        if position in arena.cores and position not in collected:
            add(position, collected | {position}, energy + 1, [*route, ("collect_resource", {})])
        for direction in DIRECTIONS:
            destination = neighbor(position, direction)
            tile = arena.at(destination)
            if tile != "#":
                cost = HAZARD_COST if tile == "~" else 1
                add(destination, collected, energy + cost, [*route, ("move", {"direction": direction})])
    return None

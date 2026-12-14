"""Small, immutable arenas and deterministic seeded map variants."""
from dataclasses import dataclass
from random import Random
from typing import Literal

Direction = Literal["north", "south", "east", "west"]
Position = tuple[int, int]  # zero-based (x, y), from the top left
DIRECTIONS: dict[Direction, Position] = {
    "north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)
}
LAYOUTS = {
    "Crosswind": (
        "S..#..C", ".#.~...", "C#..#..", "...~.#.",
        ".##....", "....#~.", ".C....X",
    ),
    "Circuit": (
        "S....C.", ".###.#.", "...~.#.", "C#.#...",
        ".#.~##.", ".#...C.", "...~..X",
    ),
    "Faultline": (
        "S..~..C", ".#...#.", "C.#~.#.", "...~...",
        ".##~##.", "...~..C", ".~....X",
    ),
}
CORE_COUNT = 3
HAZARD_COST = 3


@dataclass(frozen=True)
class Difficulty:
    energy: int
    actions: int


DIFFICULTIES = {
    "Easy": Difficulty(44, 52),
    "Normal": Difficulty(35, 44),
    "Hard": Difficulty(29, 36),
}


def difficulty_name(name: str) -> str:
    """Accept names in historical exports and CLI commands without listing duplicates."""
    return {"Survey": "Easy", "Standard": "Normal", "Critical": "Hard"}.get(name, name)


@dataclass(frozen=True)
class ArenaMap:
    name: str
    seed: int
    rows: tuple[str, ...]
    start: Position
    extraction: Position
    cores: frozenset[Position]

    @property
    def size(self) -> int:
        return len(self.rows)

    def at(self, position: Position) -> str:
        x, y = position
        if 0 <= x < self.size and 0 <= y < self.size:
            return self.rows[y][x]
        return "#"


def make_map(name: str, seed: int) -> ArenaMap:
    """Reflect and rotate a hand-authored layout without changing its feasibility."""
    if type(seed) is not int or not 0 <= seed <= 999_999:
        raise ValueError("Use an integer seed from 0 to 999999.")
    if name not in LAYOUTS:
        raise ValueError("Choose a supported map.")
    rows = LAYOUTS[name]
    variant = Random(seed).randrange(8)
    if variant >= 4:
        rows = tuple(row[::-1] for row in rows)
    for _ in range(variant % 4):
        rows = tuple("".join(column) for column in zip(*rows[::-1]))
    points = {tile: [] for tile in "SXC"}
    for y, row in enumerate(rows):
        for x, tile in enumerate(row):
            if tile in points:
                points[tile].append((x, y))
    return ArenaMap(name, seed, rows, points["S"][0], points["X"][0], frozenset(points["C"]))


def neighbor(position: Position, direction: Direction) -> Position:
    x, y = position
    dx, dy = DIRECTIONS[direction]
    return x + dx, y + dy

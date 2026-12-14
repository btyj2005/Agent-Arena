"""Rules, observations, and traces for one isolated mission."""
from collections import deque
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import StrEnum
from typing import Any

from game.maps import CORE_COUNT, DIRECTIONS, HAZARD_COST, ArenaMap, Difficulty, Position, neighbor

TILE_NAMES = {"#": "wall", "~": "hazard", "S": "start", "X": "extraction", "C": "core", ".": "floor"}
CHANGING_TOOLS = {"move", "collect_resource", "extract"}
READ_TOOLS = {"scan_environment", "inspect_inventory", "check_status"}


class ActionPurpose(StrEnum):
    EXPLORE = "explore"
    FIND_CORE = "find_core"
    COLLECT_CORE = "collect_core"
    EXTRACT = "extract"
    SAVE_ENERGY = "save_energy"
    CHECK_PROGRESS = "check_progress"
    BACKTRACK = "backtrack"


@dataclass(frozen=True)
class Snapshot:
    position: Position
    energy: int
    actions: int
    collected: tuple[Position, ...]
    status: str = "running"
    reason: str = ""


@dataclass(frozen=True)
class Trace:
    tool: str
    arguments: dict
    result: dict
    before: Snapshot
    after: Snapshot
    timestamp: str


class Mission:
    def __init__(self, arena: ArenaMap, difficulty: Difficulty):
        self.arena = arena
        self.difficulty = difficulty
        self.state = Snapshot(arena.start, difficulty.energy, 0, ())
        self.initial = self.state
        self.events: list[Trace] = []

    def end(self, status: str, reason: str) -> None:
        if self.state.status == "running":
            current = self.state
            self.state = Snapshot(current.position, current.energy, current.actions, current.collected, status, reason)

    def status(self) -> dict:
        return {
            "position": self.state.position,
            "energy": self.state.energy,
            "actions_remaining": self.difficulty.actions - self.state.actions,
            "cores": len(self.state.collected),
            "required_cores": CORE_COUNT,
            "extraction": self.arena.extraction,
            "mission_status": self.state.status,
            "reason": self.state.reason,
        }

    def scan(self) -> dict:
        visible: dict[Position, str] = {}
        pending = deque([(self.state.position, 0)])
        while pending:
            point, distance = pending.popleft()
            if point in visible:
                continue
            x, y = point
            if not (0 <= x < self.arena.size and 0 <= y < self.arena.size):
                continue
            tile = self.arena.at(point)
            visible[point] = "floor" if tile == "C" and point in self.state.collected else TILE_NAMES[tile]
            if distance < 2 and tile != "#":
                pending.extend((neighbor(point, direction), distance + 1) for direction in DIRECTIONS)
        return {
            **self.status(),
            "grid_size": self.arena.size,
            "visible_tiles": [
                {"position": point, "tile": tile} for point, tile in sorted(visible.items())
            ],
        }

    def execute(
        self, name: str, arguments: dict[str, Any] | None = None, *, purpose: ActionPurpose | None = None
    ) -> dict:
        arguments = {} if arguments is None else arguments
        direction = arguments.get("direction")
        valid_direction = isinstance(direction, str) and direction in DIRECTIONS
        safe_args = {"direction": direction if valid_direction else "[invalid]"} if "direction" in arguments else {}
        if isinstance(purpose, ActionPurpose):
            safe_args["purpose"] = purpose.value
        before = self.state
        if before.status != "running":
            return {"ok": False, "message": "This mission has ended.", **self.status()}
        if (name == "move" and (set(arguments) != {"direction"} or not valid_direction)) or (
            name != "move" and arguments
        ):
            return self.record_invalid(name, "Invalid arguments for this tool.", safe_args)
        if name in READ_TOOLS:
            payload = self.scan() if name == "scan_environment" else self.status()
            if name == "inspect_inventory":
                payload["collected_positions"] = before.collected
            return self._record(name, safe_args, before, True, "Observation recorded.", payload)
        if name not in CHANGING_TOOLS:
            return self.record_invalid(name, "Tool is outside the mission interface.", safe_args)

        position = before.position
        cores = before.collected
        cost = 1
        success = False
        ok = True
        if name == "move":
            destination = neighbor(position, direction)
            tile = self.arena.at(destination)
            if tile == "#":
                ok, message = False, "Move blocked by a wall or the map boundary."
            else:
                position = destination
                cost = HAZARD_COST if tile == "~" else 1
                message = f"Moved {direction}. Energy spent: {cost}."
        elif name == "collect_resource":
            if position in self.arena.cores and position not in cores:
                cores = (*cores, position)
                message = f"Collected energy core {len(cores)} of {CORE_COUNT}."
            else:
                ok, message = False, "There is no uncollected core on this tile."
        elif position == self.arena.extraction and len(cores) == CORE_COUNT:
            cost, success, message = 0, True, "Extracted with all three energy cores."
        else:
            ok, message = False, "Extraction requires all three cores and standing on the extraction tile."

        self.state = Snapshot(position, max(0, before.energy - cost), before.actions + 1, cores)
        if success:
            self.end("success", "extracted")
        elif self.state.energy == 0:
            self.end("game_failure", "energy_depleted")
        elif self.state.actions >= self.difficulty.actions:
            self.end("game_failure", "action_budget")
        return self._record(name, safe_args, before, ok, message, self.scan())

    def record_invalid(self, name: str, message: str, safe_args: dict | None = None) -> dict:
        safe_name = name if name in CHANGING_TOOLS | READ_TOOLS else "[unknown tool]"
        return self._record(safe_name, safe_args or {}, self.state, False, message, self.status())

    def _record(self, tool: str, arguments: dict, before: Snapshot, ok: bool, message: str, result: dict) -> dict:
        payload = {"ok": ok, "message": message, **result}
        stamp = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
        self.events.append(Trace(tool, arguments, payload, before, self.state, stamp))
        return payload

    def trace(self) -> list[dict]:
        return [asdict(event) for event in self.events]

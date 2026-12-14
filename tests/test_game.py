from itertools import product

import pytest

from game.engine import Mission
from game.maps import DIFFICULTIES, LAYOUTS, Difficulty, make_map
from game.planner import find_route


@pytest.mark.parametrize("name,difficulty", tuple(product(LAYOUTS, DIFFICULTIES)))
def test_every_layout_and_difficulty_is_feasible_under_all_transforms(name, difficulty):
    variants = set()
    limits = DIFFICULTIES[difficulty]
    for seed in range(50):
        arena = make_map(name, seed)
        assert arena == make_map(name, seed)
        if arena.rows in variants:
            continue
        variants.add(arena.rows)
        route = find_route(arena, limits)
        assert route is not None
        mission = Mission(arena, limits)
        for tool, arguments in route:
            assert mission.execute(tool, arguments)["ok"]
        assert mission.state.status == "success"
        assert mission.state.energy > 0
        assert mission.state.actions <= limits.actions
    assert len(variants) == 8


def test_engine_enforces_rules_and_isolates_state():
    arena = make_map("Crosswind", 2)  # unrotated
    mission = Mission(arena, Difficulty(20, 20))
    other = Mission(arena, Difficulty(20, 20))
    assert mission.state.position == (0, 0)
    assert not mission.execute("move", {"direction": "north"})["ok"]
    assert not mission.execute("move", {"direction": [1, 2]})["ok"]
    assert mission.state.actions == 1
    assert mission.execute("move", {"direction": "east"})["ok"]
    assert not mission.execute("move", {"direction": "south"})["ok"]
    assert not mission.execute("collect_resource")["ok"]
    assert not mission.execute("extract")["ok"]
    assert mission.state.energy == 15
    assert len(mission.events) == 6
    assert other.state == other.initial and not other.events
    assert "T" in mission.events[0].timestamp


def test_hazard_collection_and_terminal_conditions():
    mission = Mission(make_map("Faultline", 2), Difficulty(8, 20))
    for _ in range(3):
        assert mission.execute("move", {"direction": "east"})["ok"]
    assert mission.state.energy == 3
    mission.execute("move", {"direction": "east"})
    mission.execute("move", {"direction": "east"})
    mission.execute("move", {"direction": "east"})
    assert mission.state.reason == "energy_depleted"
    assert not mission.execute("collect_resource")["ok"]
    assert mission.state.collected == ()
    mission = Mission(make_map("Crosswind", 2), Difficulty(20, 3))
    mission.execute("move", {"direction": "south"})
    mission.execute("move", {"direction": "south"})
    assert mission.execute("collect_resource")["ok"]
    assert mission.state.collected == ((0, 2),)
    assert mission.state.reason == "action_budget"


def test_scan_hides_distant_information_and_read_tools_cost_no_actions():
    mission = Mission(make_map("Crosswind", 2), DIFFICULTIES["Standard"])
    observation = mission.execute("scan_environment")
    assert observation["extraction"] == (6, 6)
    assert {"position": (6, 0), "tile": "core"} not in observation["visible_tiles"]
    assert mission.execute("inspect_inventory")["collected_positions"] == ()
    assert mission.state == mission.initial


@pytest.mark.parametrize("seed", [-1, 1.5, True, 1_000_000])
def test_seed_validation(seed):
    with pytest.raises(ValueError):
        make_map("Circuit", seed)

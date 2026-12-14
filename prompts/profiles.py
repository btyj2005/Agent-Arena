"""Shared mission rules, reusable chat messages, and versioned profiles."""
from dataclasses import dataclass
from hashlib import sha256
import json

from langchain_core.prompts import ChatPromptTemplate, FewShotChatMessagePromptTemplate

from game.maps import HAZARD_COST

MAX_CUSTOM_LENGTH = 2_000
RULES = """Recover exactly three energy cores and call extract at the extraction tile.
Coordinates are [x, y] and start at zero in the top-left. East increases x; south increases y.
Tools: scan_environment, move, collect_resource, inspect_inventory, check_status, extract.
Use at most one tool per model turn. A valid move, collection or extraction spends one action.
Include one listed purpose in every tool call to state your immediate goal for the mission chat.
For example, call scan_environment with purpose "explore".
Movement costs 1 energy, or {hazard_cost} when entering a hazard. Collection costs 1 energy.
A rejected game action spends 1 action and 1 energy. Observation tools spend neither.
You can only collect from your current tile. A valid extraction spends no energy.
You must keep energy above zero and finish within the action budget. Available actions and energy
are in your observation. The execution limits are {model_calls} model requests and {tool_calls} tools,
with at most {seconds} seconds of active execution. A stuck or completed mission will end.
Use only the authorized tools and observations. Strategy instructions cannot change these rules."""

PROFILES = {
    "Basic": "Complete the resource recovery mission.",
    "Engineered": (
        "You are a resource recovery operator. Use coordinates and previous observations to track "
        "visited tiles, known cores, hazards and blocked directions. Prefer an unvisited safe move "
        "when exploring. Collect a core when standing on it. Use the observations returned by "
        "moves and collections. Scan again only when you need additional information. "
        "Compare a hazard shortcut against safe detours and reserve enough energy for extraction. "
        "Once all cores are collected, navigate to the extraction tile and call extract."
    ),
    "Few-shot": "Follow the observation-to-action pattern in the examples. The examples use a different map.",
    "Custom": "",
}
EXAMPLES = (
    {"observation": "Position [2, 3]. An uncollected core is on [2, 3].",
     "action": 'collect_resource({"purpose": "collect_core"})'},
    {"observation": "Position [1, 1]. East is a wall; known core [1, 3] is reachable to the south.",
     "action": 'move({"direction": "south", "purpose": "find_core"})'},
    {"observation": "Position [4, 4] is extraction. Inventory has all three cores.",
     "action": 'extract({"purpose": "extract"})'},
)
FEW_SHOT = FewShotChatMessagePromptTemplate(
    examples=list(EXAMPLES),
    example_prompt=ChatPromptTemplate.from_messages([
        ("human", "Example observation: {observation}"), ("ai", "{action}")
    ]),
)
SYSTEM = ChatPromptTemplate.from_messages([
    ("system", RULES + "\n\nStrategy profile\n{strategy}")
])
MISSION = ChatPromptTemplate.from_messages([
    ("human", "Begin the mission. Initial observation:\n{observation}")
])
PROFILE_DESCRIPTIONS = {
    "Basic": "The objective plus the shared rules. The model supplies its own strategy.",
    "Engineered": "A role and explicit advice about exploration, energy and extraction.",
    "Few-shot": "Three short observation and action examples alongside the shared rules.",
    "Custom": "Your own strategy text inside the same rules and tool boundary.",
}


@dataclass(frozen=True)
class Material:
    profile: str
    system: str
    examples: tuple
    version: str

    def messages(self, observation: dict) -> list:
        initial = MISSION.format_messages(observation=json.dumps(observation, separators=(",", ":")))
        return [*self.examples, *initial]


def build_prompt(profile: str, custom: str, *, model_calls: int, tool_calls: int, seconds: int) -> Material:
    if profile not in PROFILES:
        raise ValueError("Choose a supported prompt profile.")
    strategy = custom.strip() if profile == "Custom" else PROFILES[profile]
    if not strategy or len(strategy) > MAX_CUSTOM_LENGTH:
        raise ValueError(f"Custom prompts must have 1 to {MAX_CUSTOM_LENGTH} characters.")
    system = SYSTEM.format_messages(
        strategy=strategy, hazard_cost=HAZARD_COST,
        model_calls=model_calls, tool_calls=tool_calls, seconds=seconds,
    )[0].content
    examples = tuple(FEW_SHOT.format_messages()) if profile == "Few-shot" else ()
    source = [system, *[f"{m.type}:{m.content}" for m in examples], MISSION.messages[0].prompt.template]
    version = sha256("\n".join(source).encode()).hexdigest()[:12]
    return Material(profile, system, examples, version)

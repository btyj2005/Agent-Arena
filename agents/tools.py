"""The six LangChain tools share the Python rule boundary."""
from langchain_core.tools import tool
from pydantic import BaseModel, ConfigDict, Field

from game.engine import Mission
from game.maps import Direction


class NoArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")


class MoveArguments(NoArguments):
    direction: Direction = Field(description="One tile north, south, east or west.")


def mission_tools(mission: Mission) -> list:
    @tool(args_schema=NoArguments)
    def scan_environment() -> dict:
        """See nearby reachable tiles, walls, current status and the extraction coordinates."""
        return mission.execute("scan_environment")

    @tool(args_schema=MoveArguments)
    def move(direction: Direction) -> dict:
        """Move exactly one tile and observe the result and nearby tiles."""
        return mission.execute("move", {"direction": direction})

    @tool(args_schema=NoArguments)
    def collect_resource() -> dict:
        """Pick up the uncollected energy core under your current position."""
        return mission.execute("collect_resource")

    @tool(args_schema=NoArguments)
    def inspect_inventory() -> dict:
        """Read the number and positions of cores already collected."""
        return mission.execute("inspect_inventory")

    @tool(args_schema=NoArguments)
    def check_status() -> dict:
        """Read your current position, energy, actions remaining and mission status."""
        return mission.execute("check_status")

    @tool(args_schema=NoArguments)
    def extract() -> dict:
        """Complete the mission from the extraction tile with all three cores."""
        return mission.execute("extract")

    return [scan_environment, move, collect_resource, inspect_inventory, check_status, extract]

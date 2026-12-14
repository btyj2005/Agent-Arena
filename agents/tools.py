"""The six LangChain tools share the Python rule boundary."""
from langchain_core.tools import tool
from pydantic import BaseModel, ConfigDict, Field, model_validator

from game.engine import ActionPurpose, Mission
from game.maps import Direction


class ToolArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")
    purpose: ActionPurpose | None = Field(
        description="Choose the immediate goal of this action from the listed values. This appears in the mission chat."
    )

    @model_validator(mode="before")
    @classmethod
    def allow_omitted_purpose(cls, arguments):
        if isinstance(arguments, dict) and "purpose" not in arguments:
            return {"purpose": None, **arguments}
        return arguments


class MoveArguments(ToolArguments):
    direction: Direction = Field(description="One tile north, south, east or west.")


def mission_tools(mission: Mission) -> list:
    @tool(args_schema=ToolArguments)
    def scan_environment(purpose: ActionPurpose | None = None) -> dict:
        """See nearby reachable tiles, walls, current status and the extraction coordinates."""
        return mission.execute("scan_environment", purpose=purpose)

    @tool(args_schema=MoveArguments)
    def move(direction: Direction, purpose: ActionPurpose | None = None) -> dict:
        """Move exactly one tile and observe the result and nearby tiles."""
        return mission.execute("move", {"direction": direction}, purpose=purpose)

    @tool(args_schema=ToolArguments)
    def collect_resource(purpose: ActionPurpose | None = None) -> dict:
        """Pick up the uncollected energy core under your current position."""
        return mission.execute("collect_resource", purpose=purpose)

    @tool(args_schema=ToolArguments)
    def inspect_inventory(purpose: ActionPurpose | None = None) -> dict:
        """Read the number and positions of cores already collected."""
        return mission.execute("inspect_inventory", purpose=purpose)

    @tool(args_schema=ToolArguments)
    def check_status(purpose: ActionPurpose | None = None) -> dict:
        """Read your current position, energy, actions remaining and mission status."""
        return mission.execute("check_status", purpose=purpose)

    @tool(args_schema=ToolArguments)
    def extract(purpose: ActionPurpose | None = None) -> dict:
        """Complete the mission from the extraction tile with all three cores."""
        return mission.execute("extract", purpose=purpose)

    return [scan_environment, move, collect_resource, inspect_inventory, check_status, extract]

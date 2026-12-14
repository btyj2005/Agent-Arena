# Agent tools

| Tool | Input | Effect |
| --- | --- | --- |
| scan_environment | None | Report status and tiles within two steps of the current position. Walls stop the scan expanding through them |
| move | direction | Move one orthogonal tile and return an updated local observation |
| collect_resource | None | Collect one unclaimed core under the agent and return an updated observation |
| inspect_inventory | None | Report mission status and the positions of retrieved cores |
| check_status | None | Report position, energy, actions left and known extraction coordinates |
| extract | None | End the mission successfully when current position and all three cores satisfy the rule |

The engine checks each action. A direction must be north, south, east or west. Invalid argument schemas and unknown tool names produce a trace and no game-state change. Validly formed but rejected game actions, such as walking into a wall, spend one action and one energy. Scans, checks and inventory reads use a tool call without spending game energy.

Live tools accept an optional `purpose` from a fixed list of mission goals. The app renders a valid choice in English and labels it **Agent’s stated goal**. Other explanations describe the Python route policy, the selected tool’s purpose or a rejected call.

Each trace includes the UTC execution timestamp, tool name, validated arguments, explanation, observation or outcome, and before/after state. Unknown names and raw malformed text are sanitized in exported traces.

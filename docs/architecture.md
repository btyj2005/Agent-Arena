# Architecture

Each experiment creates one immutable map and two new Mission objects. An agent cannot read or mutate the other mission. Both live agents start with the same observation, game budgets and tools. Model duel gives two different NVIDIA-hosted models the same Engineered prompt. Prompt test gives one model two selectable instruction sets. Each agent has its own message history and its own model ID in the export.

Each live UI turn starts a LangChain agent invocation, uses the current message history and pauses after one tools node. Python enforces one accepted tool selection per model turn. A model request that returns only text gets a bounded second chance to use a tool. Internal messages remain private. The spectator trace holds only structured calls, sanitized arguments and executed tool results.

Demo turns use a full-map route planner. The shortest-route policy orders by action count and breaks ties using direction order. The energy-aware policy plans within the mission constraints and orders by energy use. Both invoke the same Python mission methods. The full-map visibility of the scripted demo is a teaching convenience.

The live controller caps model and tool calls, applies a provider request timeout, allows one retry on transient model errors when the turn time permits and limits cumulative active time. Pause does not consume mission or active-time budget. Live model and tool execution stay bounded even when a custom prompt conflicts with the game. The optional report chain reads completed measurements and uses one additional model request per generated report. It cannot issue tools or change results.

Streamlit stores active state and up to 24 paired result records in each browser session. The spectator UI polls through a fragment while automatic mode is active. Each replay frame keeps the state and trace cutoff from that turn. Reloading a browser session may discard state. Download files to keep results.

The game board renders the engine’s latest state as SVG. The previous position and executed action determine the movement, scan, pickup or blocked-move effect. Inspection, hover and animation never request a model decision. Reduced motion uses the same end state with static artwork. Mission chat displays the public goal selected with the tool call when available, with a separate description of the action and its outcome.

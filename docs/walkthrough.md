# Beginner walkthrough

## Study the source in this order

1. [game/maps.py](../game/maps.py) shows how a small grid is stored as strings. A seed picks a rotation or reflection, and both sides get that exact map.
2. [game/engine.py](../game/engine.py) holds the mission state. Follow `execute` from a move request to a checked destination, new energy total and trace entry.
3. [agents/tools.py](../agents/tools.py) shows the six adapters. The LangChain decorator gives the model a named tool, a description and a Pydantic argument schema.
4. [prompts/profiles.py](../prompts/profiles.py) builds the actual messages. Shared rules set the task. Strategy adds instructions or examples. An observation tells the model what it can see.
5. [agents/nvidia.py](../agents/nvidia.py) creates ChatNVIDIA. It submits messages to the configured endpoint and receives assistant messages with content, tool requests and sometimes token usage.
6. [agents/run.py](../agents/run.py) drives one bounded turn. `create_agent` binds tools, the model chooses one, Python executes it and returns a ToolMessage. The next turn uses that result in its conversation history.
7. [evaluation/experiment.py](../evaluation/experiment.py) creates two mission instances with matched conditions. The export records what the engine measured.
8. [evaluation/report.py](../evaluation/report.py) pipes the result through runnable branches, a prompt, a model and a parser. Think of LCEL's pipe as handing the output of one step to the next. Pydantic checks the report fields.

## Try it yourself

- **Compare two models.** In Model duel, both players use the same Engineered prompt. Use Next turn to spot the first different action. Check each robot’s visible tiles, energy cost and goal in Mission chat. A single match illustrates a decision, and repeated trials help measure a pattern.
- **Modify a prompt.** In the lab, add “When the current tile has an uncollected core, collect it before moving.” Compare it with Basic on the same live seed. Verify that observed behavior supports any conclusion.
- **Add a read-only tool locally.** Write a small tool that returns remaining energy and actions from `mission.status()`. Register it in the tool list, update the rule text and test it. Its result should come from the engine.
- **Run an experiment.** Run the demo CLI for two seeds on Critical difficulty. In the CSV, check that both rows in each pair share a map and seed. Use the trace to explain the first energy difference.
- **Validate a report.** Change a local test's mock response to omit a required field. See how the parser rejects incomplete JSON.

## Explain it in a demonstration

“Each agent sees a nearby part of the map. In live mode, NVIDIA NIM returns the model’s requested action. LangChain passes the request to a named tool. Python checks it, applies the rules, and sends back the result. We compare prompts with identical starting conditions and measure the outcome from the game state. The same pattern can be used when an assistant requests authorized operations in a warehouse or support workflow.”

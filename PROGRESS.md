# Development progress

## Course and environment review

- Reviewed the provided extracted course directory, including all 20 requested notebooks and the 22-slide deck. The original ZIP was not located in the initial search. The extracted files were available directly.
- Lessons 51 and 52 use `nvidia/nemotron-3-super-120b-a12b` with `bind_tools` and `create_agent`. Lesson 13 and several prompting lessons use Nemotron 3.5 Lightning. The NVIDIA catalogue lists Lightning as tool-capable and available via the hosted API.
- Verified the authenticated GitHub account as `btyj2005`. The CLI did not find an existing `Agent-Arena` repository. No NVIDIA API key was present in the environment during inspection.

## Decisions

- Keep all project files in a new standalone repository directory.
- Validate state and calculate metrics in Python. Keep deterministic demo data separate from NVIDIA results.
- Use Python 3.12 for CI and Community Cloud. Local compatibility is checked against the installed interpreter.

## Build and verification

- Built the isolated mission engine, three layouts, three difficulty settings and all eight geometric variants. The feasibility suite replays a legal route for each of the 72 combinations.
- Implemented six Streamlit pages, both execution modes, trace replay, CSV and JSON exports, a paired CLI and the LCEL report.
- Python 3.12.16 passed all 27 tests and the dependency integrity check. GitHub Actions passed on the initial release source.
- Ran four deterministic paired trials. The shortest-route policy succeeded in one of four runs, and the energy-aware policy succeeded in four of four.
- Verified real NVIDIA tool selection and actual Python tool results. Two initial Basic missions were rate-limited after 18 tools each. Two paced follow-up pairs reached a game outcome with zero provider failures. Basic made 17 invalid calls and the revision made 32. Neither profile extracted in those two trials.
- Confirmed a real NVIDIA report passed the Pydantic schema using the first paced comparison.
- Chrome passed all six pages on desktop, the demo workflow and exports, pause, replay, reset, stop, prompt editing, missing-key feedback and a 390 px viewport check. The mode-switch regression found during this pass is covered by the automated tests. Seven real screenshots are in the showcase.
- Published the source to [GitHub](https://github.com/btyj2005/Agent-Arena) after checking tracked history and local exclusions. Deployed Python 3.12 on [Streamlit Community Cloud](https://btyj-agent-arena.streamlit.app/). The requested initial subdomain was unavailable.

## Arena chat and comparison

- Added a chronological Mission chat with distinct Alpha and Beta avatars, English updates, and a short goal or demo-policy explanation. Replay and JSON exports retain the same records.
- Aligned the team maps and progress indicators. Moved prompts and raw tool logs into Technical details.
- Verified that both live NVIDIA agents supplied a stated goal on their first tested turn. The Python suite passed 29 tests.

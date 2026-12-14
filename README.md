# Agent Arena

**Interactive Agentic AI Playground**

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B)
![LangChain](https://img.shields.io/badge/Agents-LangChain-1C3C3C)
![NVIDIA NIM](https://img.shields.io/badge/Inference-NVIDIA%20NIM-76B900)
![MIT license](https://img.shields.io/badge/License-MIT-50A083)
[![Tests](https://github.com/btyj2005/Agent-Arena/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/btyj2005/Agent-Arena/actions/workflows/tests.yml)

**[Launch Agent Arena on Streamlit](https://btyj-agent-arena.streamlit.app/)** · **[Run locally](#install-and-run)**

Agent Arena is an educational playground for exploring how language models act through tools. Two agents start on identical 7×7 maps. Each must find and collect three energy cores and reach extraction before it runs out of energy or actions. You can follow the tools they call, change the live agent prompts and compare their measured results.

I built this project to apply lessons from NVIDIA’s *Building LLM Applications With Prompt Engineering* course as a Diploma in Applied AI & Analytics student at Republic Polytechnic. Agent Arena is an independent student project. NVIDIA neither produces nor endorses this application.

## Quick start

1. Open the [public Streamlit application](https://btyj-agent-arena.streamlit.app/). Select **How to play** for a guided tour or **Enter Arena** to jump straight in.
2. Choose **Practice** to play without a key. Pick a map and difficulty, then select **Start match** for the first turn. **Shuffle** changes the map orientation. Easy gives you 44 energy and 52 actions, Normal starts with 35 and 44, and Hard starts with 29 and 36.
3. Use **Next turn** or **Auto play**. Follow purple Alpha and teal Beta in **Mission chat**. Tap or hover over tiles for details. **Agent view** limits the map to each robot’s current observation. Open **Technical details** to inspect tool arguments and results.
4. After the match, use **Replay** to revisit turns from this session. Open **Results** for charts and CSV or JSON exports. Practice matches appear under **Deterministic demo**.
5. Select **Model duel** to compare two live models, or apply profiles in **Prompt Lab** and use **Prompt test**. The public demo includes live requests while shared capacity is available. No sign-up or personal API key is needed. Live decisions begin when you start a match. Both live modes appear under **NVIDIA live** in Results.

Open **How to play** during a match to pause automatic turns. Use Back, Next or the arrow keys to move through the tour. Choose **Skip tutorial** or press Escape to exit. **Learn → How It Works** explains prompts, tools, memory and evaluation with examples from the game. Use **Settings → Reduce motion** to turn off movement effects across the app. Device preferences for reduced motion also apply.

![Agent comparison and Mission chat](showcase/screenshots/08-action-explanations.png)

## What is Agentic AI?

A language model can request an action through a tool. An application executes the action and returns the result. The model uses that result to choose what to do next. Agent Arena makes that loop observable. For a real task, a similar loop might help find warehouse stock, plan a route within a fuel budget, run an approved diagnostic or process a support request.

| Mode | Decision source | What it demonstrates |
| --- | --- | --- |
| Practice | Shortest-route and energy-aware Python policies | How route choices affect energy and actions |
| Model duel | NVIDIA Nemotron 3.5 Lightning vs MiniMax M3.1 Flash by default, with Mistral Large 4 as an alternate opponent | Different models get the same Engineered prompt, map, tools and limits |
| Prompt test | One model served through NVIDIA NIM | Two sets of instructions guide the same model |

Model duel is available on the default NVIDIA Build endpoint. Each live robot makes its own requests. Availability and response times vary by model. A failed request is labelled on the board and in Results. The app never switches to a simulated player during a live match.

## Mission and architecture

Normal moves and collecting a core cost one energy. Entering a hazard costs three. Reading observations is free in game energy and actions but consumes a tool call. A rejected game action spends an action and one energy. Successful extraction consumes one action and no energy. The engine enforces walls, map boundaries, core availability, budgets and extraction conditions.

```mermaid
flowchart LR
    P[Prompt and observation] --> M[ChatNVIDIA model]
    M --> A[LangChain create_agent]
    A --> T[One declared tool]
    T --> G[Python game engine]
    G --> R[Structured tool result]
    R --> M
    G --> E[Trace and metrics]
    E --> S[Streamlit and replay]
    E --> L[Optional LCEL report]
```

The six tools are `scan_environment`, `move`, `collect_resource`, `inspect_inventory`, `check_status`, and `extract`. A tool gives the model the current mission status and, where appropriate, nearby tiles. Spectators can see the full map. Live agents can include a short structured goal with each tool call. The app renders that goal in English alongside the actual result, with a tool-purpose explanation as a fallback.

The Basic profile gives the mission objective. Engineered adds strategy guidance. Few-shot provides three observation and action examples. Custom accepts a visitor's own strategy. Every profile receives identical game rules, available tools and limits.

## Course and implementation

| Course lessons | Applied concept |
| --- | --- |
| 11, 13 | NVIDIA NIM and `ChatNVIDIA` |
| 14–16 | Turn-by-turn inspection, controlled prompt iteration and `ChatPromptTemplate` |
| 21–24 | LCEL, `RunnableLambda`, composition and `RunnableParallel` |
| 31–36 | Human, AI and system messages, few-shot examples and useful conversation history |
| 41–43 | Pydantic validation and a structured report with `PydanticOutputParser` |
| 51–52 | `@tool`, model tool binding in `create_agent`, structured tool results and an autonomous loop |

The project uses Python, Streamlit, Plotly, LangChain, Pydantic, NVIDIA NIM, and pytest. Start with the [beginner walkthrough](docs/walkthrough.md) or see the [course mapping](docs/nvidia-learning-mapping.md).

| Path | Purpose |
| --- | --- |
| [app.py](app.py), [views](views) | Navigation, six pages and session interaction |
| [game](game) | Immutable maps, mission state and route validation |
| [agents](agents) | NVIDIA configuration and the tool/agent boundary |
| [prompts](prompts) | Versioned prompt materials and few-shot examples |
| [evaluation](evaluation) | Paired runs, metrics, CLI exports and LCEL reports |
| [tests](tests) | Engine, configurations, mocked live flow and session tests |
| [docs](docs), [showcase](showcase) | Technical explanations and portfolio material |

## Install and run

Python 3.12 is the target for CI and Streamlit Community Cloud. The examples use PowerShell.

```powershell
git clone https://github.com/btyj2005/Agent-Arena.git
cd Agent-Arena
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

On macOS or Linux, create the environment with `python3.12 -m venv .venv` and use `.venv/bin/python` in the last two commands. Navigate to the Streamlit address printed by the command.

### NVIDIA API configuration

To provide hosted live play, set `ARENA_HOSTED_KEY` in the deployment’s private Streamlit Secrets editor. Never put its value in version control. Remove that secret and restart the app to disable shared access. Use a dedicated development key with provider-side controls where available.

Hosted requests use the approved NVIDIA Build models at the default endpoint. The app reserves both opening requests together, then counts subsequent attempts, retries and optional reports. Each server process allows up to 30 requests per rolling minute and 480 per rolling day, with up to 128 per browser session per hour. These in-memory limits reset on process restart and apply independently to each replica. They cannot enforce a provider billing limit. Practice always runs locally on the server without model requests.

On deployments without hosted access, visitors can enter their own key in **Settings**. For CLI trials, copy [.env.example](.env.example) to `.env` and set `NVIDIA_API_KEY`. For a private local UI, `ARENA_ALLOW_SERVER_KEY=1` enables the same guarded access with the local key. Model and trusted endpoint are operator settings through `ARENA_NVIDIA_MODEL` and `ARENA_NVIDIA_BASE_URL`. The default is [Nemotron 3.5 Lightning](https://build.nvidia.com/nvidia/nemotron-3.5-lightning-30b-a3b).

### Reproduce an experiment

```powershell
.\.venv\Scripts\python.exe -m evaluation.runner --mode demo --map Crosswind --difficulty Hard --seeds 2 42 108 315 --out runs/demo.json
.\.venv\Scripts\python.exe -m evaluation.runner --mode live --map Crosswind --alpha Basic --beta Engineered --seeds 42 108 315 --out runs/live.json
.\.venv\Scripts\python.exe -m pytest -q
```

The demo is reproducible for a given seed. A seed controls the map, even in live mode. NVIDIA model responses can vary between calls. For prompt iteration, use a baseline trace to identify one weakness, then pass an edited prompt with `--beta Custom --beta-file path/to/strategy.txt`, leaving the other settings fixed. The [experiment guide](docs/experiments.md) explains the measures and reporting rules.

### Observed demo results

On Crosswind, Hard difficulty (originally called Critical), across seeds 2, 42, 108 and 315, the shortest-route policy extracted in **1 of 4** missions and the energy-aware policy extracted in **4 of 4**. These runs used Python policies. [Demo trace excerpt](showcase/demo-tool-trace.json)

### Observed NVIDIA results

Two paced live pairs compared Basic and a Custom revision aimed at reducing repeated blocked moves. Both profiles extracted in **0 of 2** missions. Basic recorded **17** invalid calls and the revision recorded **32**. An initial rate-limited pair is reported separately. The sample is small, and it shows why a prompt change deserves measurement. [Method and results](docs/experiments.md) · [Live tool evidence](showcase/live-iteration-evidence.json)

## Limitations and next steps

The simulator uses three small maps with eight seeded geometric variations each. Sessions and history are temporary. A model can miss a core, exhaust a budget or fail to return a usable tool call. The dashboard shows API failures and incomplete runs separately from mission success rates. Useful follow-ups include more authored maps, repeated live trials with agent labels swapped, and an opt-in import for exported results.

For details, see [Architecture](docs/architecture.md), [Tool reference](docs/agent-tools.md) and [Real-world applications](docs/real-world-applications.md). Project code and original artwork are available under the [MIT license](LICENSE). The NVIDIA course is credited as a learning resource. Its materials and assessment files are kept private.
